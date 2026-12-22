//! Building operations with validation and plain-English messages (C12).
use crate::graph::LaneGraph;
use crate::net::*;
use crate::roads::{RoadClass, RoadIx};
use crate::template::cost_of;
use crate::terrain::{HALF, Terrain};
use lwr_core::geom::{seg_cross, turn_angle};
use lwr_core::grid::Aabb;
use lwr_core::*;

/// Where a road end touches the world.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Anchor {
    Free(Vec2),
    Node(NodeId),
    /// Part-way along a road, by curve parameter.
    Seg(SegId, f32),
}

#[derive(Clone, Debug)]
pub struct RoadPlan {
    pub road: RoadIx,
    pub a: Anchor,
    pub b: Anchor,
    /// Bend point for curves.
    pub bend: Option<Vec2>,
    /// Metres above ground at each end, used for new nodes.
    pub elev: (f32, f32),
    pub structure: Option<Structure>,
}

#[derive(Clone, Debug, Default)]
pub struct Built {
    pub segs: Vec<SegId>,
    pub cost: f64,
    pub notes: Vec<String>,
}

pub const MIN_LEN: f32 = 9.0;

impl Anchor {
    pub fn pos(&self, net: &Network) -> Vec2 {
        match *self {
            Self::Free(p) => p,
            Self::Node(n) => net.node(n).pos,
            Self::Seg(s, t) => net.seg(s).curve.at(t),
        }
    }
    /// Snaps a point to a node, then a road, then nothing.
    pub fn snap(net: &Network, g: &LaneGraph, p: Vec2, r: f32) -> Self {
        let mut best: Option<(f32, Self)> = None;
        for s in g.grid.query(&Aabb::around(p, r + 20.0)) {
            let Some(seg) = net.segs().get(s) else { continue };
            for n in [seg.a, seg.b] {
                let d = net.node(n).pos.distance(p);
                let reach = r.max(net.road(s).half());
                if d < reach && best.is_none_or(|b| d < b.0) {
                    best = Some((d, Self::Node(n)));
                }
            }
        }
        if let Some((_, a)) = best {
            return a;
        }
        let near = g.nearest_seg(p, r + 20.0, |s| net.segs().contains(s) && net.road(s).class != RoadClass::Path);
        match near {
            Some((s, _, away)) if away < r.max(net.road(s).half()) => {
                Self::Seg(s, nearest_on(&net.seg(s).curve, p).0.clamp(0.02, 0.98))
            }
            _ => Self::Free(p),
        }
    }
}

/// The place on a curve nearest to `p`, with its parameter.
pub fn nearest_on(c: &Bezier, p: Vec2) -> (f32, Vec2) {
    let at = |t: f32| c.at(t).distance_squared(p);
    let near = |a: f32, b: f32, n: usize| (0..=n).map(|i| a + (b - a) * i as f32 / n as f32).min_by(|x, y| at(*x).total_cmp(&at(*y))).unwrap();
    let t = near(0.0, 1.0, 32);
    let t = near((t - 0.032).max(0.0), (t + 0.032).min(1.0), 32);
    (t, c.at(t))
}

fn resolve(net: &mut Network, a: Anchor, elev: f32) -> Result<NodeId, String> {
    Ok(match a {
        Anchor::Free(p) => net.add_node(p, elev),
        Anchor::Node(n) => n,
        Anchor::Seg(s, t) => {
            let len = net.seg(s).curve.length();
            if t * len < MIN_LEN {
                net.seg(s).a
            } else if (1.0 - t) * len < MIN_LEN {
                net.seg(s).b
            } else {
                net.split(s, t).0
            }
        }
    })
}

/// Builds a road, joining or bridging everything it meets. On error the network may be part-changed: call inside begin/rollback.
pub fn build_road(net: &mut Network, terrain: &Terrain, plan: &RoadPlan) -> Result<Built, String> {
    let (pa, pb) = (plan.a.pos(net), plan.b.pos(net));
    if !Terrain::in_bounds(pa) || !Terrain::in_bounds(pb) {
        return Err("That is outside the map.".into());
    }
    if pa.distance(pb) < MIN_LEN {
        return Err(format!("Too short: a road needs at least {MIN_LEN:.0} m."));
    }
    let curve = match plan.bend {
        Some(m) if m.distance(pa) > 4.0 && m.distance(pb) > 4.0 => Bezier([pa, pa.lerp(m, 2.0 / 3.0), pb.lerp(m, 2.0 / 3.0), pb]),
        _ => Bezier::line(pa, pb),
    };
    let rt = net.lib.get(plan.road).clone();
    let tightest = curve.min_radius();
    let need = rt.half() + 3.0;
    if tightest < need {
        return Err(format!("This bend is too tight: {tightest:.0} m radius, and this road needs at least {need:.0} m."));
    }
    let na = resolve(net, plan.a, plan.elev.0)?;
    // Splitting for the first end can move the second end to a new segment.
    let b = match plan.b {
        Anchor::Seg(s, _) if !net.segs().contains(s) || net.seg(s).curve.at(0.5).distance(pb) > 1e5 => Anchor::Free(pb),
        Anchor::Seg(s, _) if matches!(plan.a, Anchor::Seg(s2, _) if s2 == s) => {
            let hit = net.segs().iter().filter(|(_, x)| x.a == na || x.b == na).find_map(|(id, x)| {
                let t = (1..100).map(|i| i as f32 / 100.0).min_by(|p, q| x.curve.at(*p).distance(pb).total_cmp(&x.curve.at(*q).distance(pb)))?;
                (x.curve.at(t).distance(pb) < 2.0).then_some((id, t))
            });
            hit.map_or(Anchor::Free(pb), |(s, t)| Anchor::Seg(s, t))
        }
        x => x,
    };
    let nb = resolve(net, b, plan.elev.1)?;
    if na == nb {
        return Err("Both ends are at the same junction.".into());
    }
    let mut c = curve;
    c.0[0] = net.node(na).pos;
    c.0[3] = net.node(nb).pos;
    if plan.bend.is_none() {
        c = Bezier::line(c.0[0], c.0[3]);
    }
    for (n, d) in [(na, c.dir(0.0)), (nb, -c.dir(1.0))] {
        for s in net.node(n).segs() {
            if turn_angle(net.seg(*s).dir_from(n), d).abs() < 0.16 {
                return Err("This meets another road at too sharp an angle.".into());
            }
        }
        if net.node(n).segs().len() >= 8 {
            return Err("A junction can have at most eight roads.".into());
        }
    }
    let (ea, eb) = (net.node(na).elev, net.node(nb).elev);
    let raised = |e: f32| if e > 3.0 { 1 } else if e < -3.0 { -1 } else { 0 };
    let level = if ea.abs() > eb.abs() { raised(ea) } else { raised(eb) };
    let len = c.length();
    let rise = (net.node_z(terrain, na) - net.node_z(terrain, nb)).abs();
    let wet = (1..20).filter(|i| terrain.is_water(c.at(*i as f32 / 20.0))).count();
    let structure = plan.structure.unwrap_or(match level {
        1 => Structure::Bridge,
        -1 => Structure::Tunnel,
        _ if wet > 0 => Structure::Bridge,
        _ => Structure::Ground,
    });
    let max_grade = crate::shape::max_grade(rt.class);
    if structure != Structure::Ground && rise / len > max_grade {
        return Err(format!("Too steep: {:.0} %, and this road allows {:.0} %. Start further away.", rise / len * 100.0, max_grade * 100.0));
    }
    if structure == Structure::Ground {
        let steep = (0..10).map(|i| {
            let (p, q) = (c.at(i as f32 / 10.0), c.at((i + 1) as f32 / 10.0));
            (terrain.road_height(p) - terrain.road_height(q)).abs() / p.distance(q).max(1.0)
        });
        let worst = steep.fold(0.0, f32::max);
        if worst > max_grade * 1.6 {
            return Err(format!("The ground is too steep here: {:.0} %. Use a bridge, a tunnel or a gentler line.", worst * 100.0));
        }
    }

    // A curve can come back over a road that it starts or ends at.
    for (n, far) in [(na, nb), (nb, na)] {
        for s in net.node(n).segs() {
            let x = net.seg(*s);
            if x.a == far || x.b == far {
                continue;
            }
            let (f, o) = (c.flatten(6.0), x.curve.flatten(6.0));
            let hub = net.node(n).pos;
            let level = |e: f32| if x.a == n { net.node(x.b).elev } else { net.node(x.a).elev } - e;
            for w in f.windows(2) {
                for v in o.windows(2) {
                    if let Some((t, _)) = seg_cross(w[0], w[1], v[0], v[1])
                        && w[0].lerp(w[1], t).distance(hub) > 12.0
                        && level(ea).abs().min(level(eb).abs()) < 4.5
                    {
                        return Err("This would cross the road it starts from or ends at. Build it in shorter pieces.".into());
                    }
                }
            }
        }
    }

    // Cut or bridge everything crossed.
    let mut built = Built::default();
    let mut cuts: Vec<(f32, NodeId)> = vec![];
    let flat = c.flatten(6.0);
    let bb = Aabb::of(flat.iter().copied());
    let others: Vec<SegId> = net.segs().iter().filter(|(_, s)| s.a != na && s.b != na && s.a != nb && s.b != nb).filter(|(_, s)| Aabb::of(s.curve.0).overlaps(&bb)).map(|(id, _)| id).collect();
    for s in others {
        let other = net.seg(s).curve;
        let o = other.flatten(6.0);
        let mut hits = vec![];
        for (i, w) in flat.windows(2).enumerate() {
            for (k, v) in o.windows(2).enumerate() {
                if let Some((t, u)) = seg_cross(w[0], w[1], v[0], v[1]) {
                    hits.push(((i as f32 + t) / (flat.len() - 1) as f32, (k as f32 + u) / (o.len() - 1) as f32));
                }
            }
        }
        if hits.is_empty() {
            continue;
        }
        if hits.len() > 1 {
            return Err("This road crosses another road twice. Build it in shorter pieces.".into());
        }
        let (t, u) = hits[0];
        let seg = net.seg(s);
        let oe = net.node(seg.a).elev * (1.0 - u) + net.node(seg.b).elev * u;
        let me = ea * (1.0 - t) + eb * t;
        let gap = (me - oe).abs();
        let under = [structure, seg.structure].iter().filter(|s| **s == Structure::Tunnel).count();
        if under == 1 || gap > 4.5 {
            continue;
        }
        if under == 2 {
            return Err("Two tunnels would meet at the same depth. Make one of them at least 4.5 m deeper.".into());
        }
        if gap > 1.5 {
            return Err(format!("Not enough height to pass: {gap:.1} m, and 4.5 m is needed. Raise or lower the road."));
        }
        if net.road(s).class == RoadClass::Motorway || rt.class == RoadClass::Motorway {
            return Err("Motorways cannot have level crossings. Pass over or under, or place an interchange.".into());
        }
        let ol = other.length();
        let n = if u * ol < MIN_LEN { net.seg(s).a } else if (1.0 - u) * ol < MIN_LEN { net.seg(s).b } else { net.split(s, u).0 };
        if n != na && n != nb && !cuts.iter().any(|x| x.1 == n) {
            cuts.push((t, n));
            if net.seg(s).owner == Owner::Authority {
                built.notes.push("Joined a local street.".into());
            }
        }
    }
    cuts.sort_by(|a, b| a.0.total_cmp(&b.0));
    let mut stops = vec![(0.0, na)];
    stops.extend(cuts);
    stops.push((1.0, nb));
    let mut rest = c;
    let mut done = 0.0;
    for w in stops.windows(2) {
        let (t1, n1) = w[1];
        let piece = if t1 >= 1.0 {
            rest
        } else {
            let (l, r) = rest.split((t1 - done) / (1.0 - done));
            rest = r;
            done = t1;
            l
        };
        let mut piece = piece;
        let (p0, p1) = (net.node(w[0].1).pos, net.node(n1).pos);
        if p0.distance(p1) < MIN_LEN * 0.8 {
            return Err("Two junctions would be too close together.".into());
        }
        piece.0[0] = p0;
        piece.0[3] = p1;
        if c.is_straight() {
            piece = Bezier::line(p0, p1);
        }
        let s = net.add_seg(w[0].1, n1, piece, plan.road, Owner::Player);
        net.edit_seg(s).structure = structure;
        built.cost += cost_of(net, s);
        built.segs.push(s);
    }
    crate::shape::no_doubling(net, &built.segs)?;
    // One street keeps one name, however many clicks it took.
    let first = built.segs[0];
    let on = [(na, first), (nb, *built.segs.last().unwrap())].into_iter().find_map(|(n, s)| {
        let x = net.node(n).segs().iter().find(|o| **o != s && !built.segs.contains(o))?;
        let d = turn_angle(-net.seg(*x).dir_from(n), net.seg(s).dir_from(n)).abs();
        (net.node(n).segs().len() == 2 && d < 0.8 && net.seg(*x).road == plan.road && net.seg(*x).owner == Owner::Player).then(|| net.seg(*x).name)
    });
    let name = on.unwrap_or(net.seg(first).name);
    for s in &built.segs {
        net.edit_seg(*s).name = name;
    }
    Ok(built)
}

/// Lines parallel to an existing road at `offset` metres (positive left), joined end to end.
pub fn build_parallel(net: &mut Network, terrain: &Terrain, along: &[SegId], road: RoadIx, offset: f32, reverse: bool) -> Result<Built, String> {
    let mut all = Built::default();
    let mut last: Option<NodeId> = None;
    for &s in along {
        let g = net.seg(s).clone();
        let shift = |t: f32| g.curve.at(t) + lwr_core::geom::left_of(g.curve.dir(t)) * offset;
        let (p, q) = (shift(0.0), shift(1.0));
        if !Terrain::in_bounds(p) || !Terrain::in_bounds(q) {
            return Err("That is outside the map.".into());
        }
        let k = q.distance(p) / g.curve.0[0].distance(g.curve.0[3]).max(1.0);
        let c = Bezier([p, p + (g.curve.0[1] - g.curve.0[0]) * k, q + (g.curve.0[2] - g.curve.0[3]) * k, q]);
        if c.min_radius() < net.lib.get(road).half() + 3.0 {
            return Err("The parallel road would bend too tightly here.".into());
        }
        let a = last.filter(|n| net.node(*n).pos.distance(p) < 12.0).unwrap_or_else(|| net.add_node(p, net.node(g.a).elev));
        let b = net.add_node(q, net.node(g.b).elev);
        let mut c = c;
        c.0[0] = net.node(a).pos;
        let id = if reverse { net.add_seg(b, a, c.reversed(), road, Owner::Player) } else { net.add_seg(a, b, c, road, Owner::Player) };
        net.edit_seg(id).structure = if (1..10).any(|i| terrain.is_water(c.at(i as f32 / 10.0))) { Structure::Bridge } else { g.structure };
        all.cost += cost_of(net, id);
        all.segs.push(id);
        last = Some(b);
    }
    crate::shape::fit(net, &mut all)?;
    crate::shape::no_doubling(net, &all.segs)?;
    Ok(all)
}

/// A grid of streets inside a rectangle given by a corner, two side vectors and the number of blocks each way.
pub fn build_grid(net: &mut Network, terrain: &Terrain, corner: Vec2, u: Vec2, v: Vec2, blocks: (usize, usize), road: RoadIx) -> Result<Built, String> {
    let (nu, nv) = (blocks.0.clamp(1, 12), blocks.1.clamp(1, 12));
    if u.length() / (nu as f32) < 30.0 || v.length() / (nv as f32) < 30.0 {
        return Err("Blocks must be at least 30 m on each side.".into());
    }
    let mut all = Built::default();
    let at = |i: usize, j: usize| corner + u * (i as f32 / nu as f32) + v * (j as f32 / nv as f32);
    if (0..=nu).flat_map(|i| (0..=nv).map(move |j| (i, j))).any(|(i, j)| terrain.is_water(at(i, j)) || !Terrain::in_bounds(at(i, j))) {
        return Err("A grid must be on dry land inside the map.".into());
    }
    let ids: Vec<Vec<NodeId>> = (0..=nu).map(|i| (0..=nv).map(|j| net.add_node(at(i, j), 0.0)).collect()).collect();
    for i in 0..=nu {
        for j in 0..=nv {
            for (a, b) in [(i + 1, j), (i, j + 1)] {
                if a <= nu && b <= nv {
                    let plan = RoadPlan { road, a: Anchor::Node(ids[i][j]), b: Anchor::Node(ids[a][b]), bend: None, elev: (0.0, 0.0), structure: None };
                    let r = build_road(net, terrain, &plan)?;
                    all.cost += r.cost;
                    all.segs.extend(r.segs);
                }
            }
        }
    }
    Ok(all)
}

/// Whether the player may remove or change this road.
pub fn may_edit(net: &Network, s: SegId) -> Result<(), String> {
    if net.seg(s).owner == Owner::Authority { Err("The city authority looks after this local street, so you cannot change it.".into()) } else { Ok(()) }
}

pub fn upgrade(net: &mut Network, s: SegId, road: RoadIx) -> Result<f64, String> {
    may_edit(net, s)?;
    let (old, new) = (net.road(s).clone(), net.lib.get(road).clone());
    if net.seg(s).road == road {
        return Err("The road is already this type.".into());
    }
    if net.seg(s).curve.min_radius() < new.half() + 3.0 {
        return Err("The bends here are too tight for a road this wide.".into());
    }
    if new.class == RoadClass::Motorway && old.class != RoadClass::Motorway {
        let fast = |o: &SegId| matches!(net.road(*o).class, RoadClass::Motorway | RoadClass::Ramp);
        if [net.seg(s).a, net.seg(s).b].iter().any(|n| net.node(*n).segs().len() > 2 && !net.node(*n).segs().iter().filter(|o| **o != s).any(fast)) {
            return Err("Motorways cannot have crossroads. Give this road an interchange first, or choose another type.".into());
        }
    }
    let old_cost = cost_of(net, s);
    let e = net.edit_seg(s);
    e.road = road;
    if old.lanes().len() != new.lanes().len() {
        e.rules.clear();
    }
    // The old road's ground works are worth a quarter of its price.
    Ok((cost_of(net, s) - old_cost * 0.25).max(cost_of(net, s) * 0.3))
}

/// Turns a one-way road around, or swaps the ends of a two-way road.
pub fn reverse(net: &mut Network, s: SegId) -> Result<(), String> {
    may_edit(net, s)?;
    let e = net.edit_seg(s);
    std::mem::swap(&mut e.a, &mut e.b);
    e.curve = e.curve.reversed();
    e.ends.swap(0, 1);
    e.rules.clear();
    Ok(())
}

pub fn remove(net: &mut Network, s: SegId) -> Result<(), String> {
    remove_all(net, &[s])
}
/// Removes several roads. What is left is only joined up at the end, because joining changes which roads exist.
pub fn remove_all(net: &mut Network, segs: &[SegId]) -> Result<(), String> {
    let mut ends = vec![];
    for s in segs {
        if !net.segs().contains(*s) {
            return Err("That road is no longer there.".into());
        }
        may_edit(net, *s)?;
        ends.extend([net.seg(*s).a, net.seg(*s).b]);
        net.remove_seg(*s);
    }
    for n in ends {
        net.heal(n);
    }
    Ok(())
}

/// A saved design: a copy of part of the network that can be placed again (blueprints).
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Blueprint {
    pub name: String,
    pub version: u32,
    nodes: Vec<Node>,
    segs: Vec<Segment>,
    ids: Vec<(NodeId, SegIdList)>,
    seg_ids: Vec<SegId>,
    roads: Vec<crate::RoadType>,
}
type SegIdList = Vec<SegId>;

impl Blueprint {
    /// Copies the given segments; positions are kept relative to their centre.
    pub fn copy(net: &Network, name: &str, version: u32, segs: &[SegId]) -> Self {
        let mut ids: Vec<NodeId> = segs.iter().flat_map(|s| [net.seg(*s).a, net.seg(*s).b]).collect();
        ids.sort();
        ids.dedup();
        let c = ids.iter().map(|n| net.node(*n).pos).sum::<Vec2>() / ids.len().max(1) as f32;
        let nodes = ids.iter().map(|n| Node { pos: net.node(*n).pos - c, ..net.node(*n).clone() }).collect();
        let list = segs.iter().map(|s| {
            let mut g = net.seg(*s).clone();
            g.curve.0.iter_mut().for_each(|p| *p -= c);
            g
        });
        Self { name: name.into(), version, nodes, segs: list.collect(), ids: ids.iter().map(|n| (*n, net.node(*n).segs().to_vec())).collect(), seg_ids: segs.to_vec(), roads: segs.iter().map(|s| net.road(*s).clone()).collect() }
    }
    /// Whether all its parts belong together: files can be damaged or edited.
    pub fn sound(&self) -> bool {
        let n = self.segs.len();
        let fine = |p: Vec2| p.is_finite() && p.abs().max_element() < 2.0 * HALF;
        n > 0 && self.seg_ids.len() == n && self.roads.len() == n && self.ids.len() == self.nodes.len() && self.nodes.iter().all(|x| fine(x.pos) && x.elev.is_finite()) && self.roads.iter().all(|r| r.validate().is_ok()) && self.segs.iter().all(|s| s.curve.0.iter().all(|p| fine(*p)) && [s.a, s.b].iter().all(|k| self.ids.iter().any(|i| i.0 == *k)))
    }
    pub fn len(&self) -> usize {
        self.segs.len()
    }
    pub fn is_empty(&self) -> bool {
        self.segs.is_empty()
    }
    /// Ends that lead nowhere: place about the centre, direction out, height.
    pub fn ports(&self) -> crate::shape::Ports {
        let mut v = vec![];
        for (n, id) in self.nodes.iter().zip(&self.ids) {
            let mut at = self.segs.iter().filter(|s| s.a == id.0 || s.b == id.0);
            if let (Some(s), None) = (at.next(), at.next()) {
                v.push((n.pos, -s.dir_from(id.0), n.elev));
            }
        }
        v
    }
    pub fn outline(&self, at: Vec2, angle: f32) -> Vec<Vec<Vec2>> {
        self.segs.iter().map(|s| s.curve.flatten(8.0).into_iter().map(|p| at + lwr_core::geom::rotate(p, angle)).collect()).collect()
    }
    pub fn place(&self, net: &mut Network, terrain: &Terrain, at: Vec2, angle: f32) -> Result<Built, String> {
        let spin = |p: Vec2| at + lwr_core::geom::rotate(p, angle);
        if self.nodes.iter().any(|n| !Terrain::in_bounds(spin(n.pos))) || at.abs().max_element() > HALF {
            return Err("Part of the design is outside the map.".into());
        }
        let group = net.new_group();
        let map: Vec<NodeId> = self.nodes.iter().map(|n| net.add_node(spin(n.pos), n.elev)).collect();
        let find = |n: NodeId| map[self.ids.iter().position(|x| x.0 == n).unwrap()];
        let mut out = Built::default();
        let mut new_ids = vec![];
        for (s, r) in self.segs.iter().zip(&self.roads) {
            let road = net.lib.add(r.clone());
            let c = Bezier(s.curve.0.map(spin));
            let id = net.add_seg(find(s.a), find(s.b), c, road, Owner::Player);
            let e = net.edit_seg(id);
            let (a, b, name) = (e.a, e.b, e.name);
            *e = Segment { a, b, name, curve: c, road, owner: Owner::Player, toll: None, bans: vec![], ..s.clone() };
            out.cost += cost_of(net, id);
            out.segs.push(id);
            new_ids.push(id);
        }
        let seg = |s: SegId| self.seg_ids.iter().position(|x| *x == s).map(|i| new_ids[i]);
        for (n, id) in self.nodes.iter().zip(&map) {
            let e = net.edit_node(*id);
            e.group = Some(group);
            e.merge = n.merge;
            e.taper = n.taper;
            e.keep_clear = n.keep_clear;
            e.allow_uturn = n.allow_uturn;
            e.crossing = n.crossing;
            e.bans = n.bans.iter().filter_map(|(a, b)| Some((seg(*a)?, seg(*b)?))).collect();
            e.links = n.links.iter().filter_map(|l| Some(LaneLink { from: (seg(l.from.0)?, l.from.1), to: (seg(l.to.0)?, l.to.1) })).collect();
            e.control = match &n.control {
                Control::Signals(p) => {
                    let mut p = p.clone();
                    p.stages.iter_mut().for_each(|s| s.moves = s.moves.iter().filter_map(|(m, k)| Some((seg(*m)?, *k))).collect());
                    p.stages.retain(|s| s.walk || !s.moves.is_empty());
                    Control::Signals(p)
                }
                c => c.clone(),
            };
        }
        crate::shape::fit(net, &mut out)?;
        for s in out.segs.iter().filter(|s| net.segs().contains(**s) && net.seg(**s).structure == Structure::Ground) {
            crate::shape::on_land(net, terrain, *s)?;
        }
        Ok(out)
    }
}
