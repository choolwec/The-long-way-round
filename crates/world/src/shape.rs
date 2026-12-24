//! Changing the shape of roads that exist, and fitting new pieces to them.
use crate::clear;
use crate::edit::{Built, MIN_LEN, may_edit};
use crate::net::*;
use crate::roads::RoadClass;
use crate::template::{self, Params, Template, cost_of};
use crate::terrain::Terrain;
use lwr_core::geom::{rotate, seg_cross, turn_angle};
use lwr_core::grid::Aabb;
use lwr_core::*;

/// Least height between two roads that pass each other.
pub(crate) const CLEAR: f32 = 4.5;

pub fn max_grade(c: RoadClass) -> f32 {
    match c {
        RoadClass::Motorway => 0.09,
        RoadClass::Local | RoadClass::Rural => 0.16,
        _ => 0.12,
    }
}

/// The first other road that one of `segs` runs across at about the same height.
pub fn clash(net: &Network, segs: &[SegId]) -> Option<SegId> {
    for id in segs {
        let Some(s) = net.segs().get(*id) else { continue };
        let flat = s.curve.flatten(6.0);
        let bb = Aabb::of(flat.iter().copied());
        let (ea, eb) = (net.node(s.a).elev, net.node(s.b).elev);
        for (o, x) in net.segs().iter() {
            if o == *id || [x.a, x.b].iter().any(|n| *n == s.a || *n == s.b) || !Aabb::of(x.curve.0).overlaps(&bb) {
                continue;
            }
            if (s.structure == Structure::Tunnel) != (x.structure == Structure::Tunnel) {
                continue;
            }
            let other = x.curve.flatten(6.0);
            let (oa, ob) = (net.node(x.a).elev, net.node(x.b).elev);
            let (n, m) = ((flat.len() - 1) as f32, (other.len() - 1) as f32);
            for (i, w) in flat.windows(2).enumerate() {
                for (k, v) in other.windows(2).enumerate() {
                    if let Some((t, u)) = seg_cross(w[0], w[1], v[0], v[1]) {
                        let (t, u) = ((i as f32 + t) / n, (k as f32 + u) / m);
                        if ((ea + (eb - ea) * t) - (oa + (ob - oa) * u)).abs() < CLEAR {
                            return Some(o);
                        }
                    }
                }
            }
        }
    }
    None
}
fn no_clash(net: &Network, segs: &[SegId]) -> Result<(), String> {
    match clash(net, segs) {
        Some(_) => Err("This would lie across another road at the same height. Leave room, or pass over or under it.".into()),
        None => Ok(()),
    }
}

/// A road on the ground must not run into water or up a cliff.
pub fn on_land(net: &Network, terrain: &Terrain, s: SegId) -> Result<(), String> {
    let c = net.seg(s).curve;
    if (0..=10).any(|i| terrain.is_water(c.at(i as f32 / 10.0))) {
        return Err("This has to stand on dry land.".into());
    }
    let k = (c.length() / 20.0).ceil().max(1.0) as usize;
    let worst = (0..k).map(|i| (c.at(i as f32 / k as f32), c.at((i + 1) as f32 / k as f32))).map(|(p, q)| (terrain.road_height(p) - terrain.road_height(q)).abs() / p.distance(q).max(5.0)).fold(0.0, f32::max);
    let most = max_grade(net.road(s).class).max(0.12) * 2.2;
    if worst > most { Err(format!("The ground is too steep here: {:.0} %. Find a flatter place.", worst * 100.0)) } else { Ok(()) }
}
/// Looks again at whether a road is on the ground, on a bridge or in a tunnel, and whether that can be built.
fn settle(net: &mut Network, terrain: &Terrain, s: SegId) -> Result<(), String> {
    let g = net.seg(s).clone();
    let r = net.road(s).clone();
    let (len, tight) = (g.curve.length(), g.curve.min_radius());
    if len < MIN_LEN {
        return Err("A road here would become too short.".into());
    }
    if tight < r.half() + 3.0 {
        return Err(format!("A road here would bend too tightly: {tight:.0} m radius, and it needs {:.0} m.", r.half() + 3.0));
    }
    if (0..=8).any(|i| !Terrain::in_bounds(g.curve.at(i as f32 / 8.0))) {
        return Err("That is outside the map.".into());
    }
    let (ea, eb) = (net.node(g.a).elev, net.node(g.b).elev);
    let level = if ea.abs() > eb.abs() { ea } else { eb };
    let wet = (1..20).any(|i| terrain.is_water(g.curve.at(i as f32 / 20.0)));
    let now = if level > 3.0 || wet && level > -3.0 {
        Structure::Bridge
    } else if level < -3.0 {
        Structure::Tunnel
    } else if g.structure == Structure::Tunnel || g.structure == Structure::Bridge && ea.max(eb) > 0.5 {
        // Chosen by hand when it was built.
        g.structure
    } else {
        Structure::Ground
    };
    let allowed = max_grade(r.class);
    let rise = (net.node_z(terrain, g.a) - net.node_z(terrain, g.b)).abs() / len;
    if now != Structure::Ground && rise > allowed {
        return Err(format!("Too steep: {:.0} %, and this road allows {:.0} %.", rise * 100.0, allowed * 100.0));
    }
    if now != g.structure {
        net.edit_seg(s).structure = now;
    }
    Ok(())
}
/// Every pair of roads at a junction must leave it in clearly different directions.
fn fan(net: &Network, n: NodeId) -> Result<(), String> {
    let v = net.node(n).segs();
    for (i, a) in v.iter().enumerate() {
        for b in &v[i + 1..] {
            if turn_angle(net.seg(*a).dir_from(n), net.seg(*b).dir_from(n)).abs() < 0.16 {
                return Err("Two roads would meet at too sharp an angle.".into());
            }
        }
    }
    Ok(())
}
/// Does `f`, then checks every road it touched and charges for what became longer or needs a bridge.
fn reshape(net: &mut Network, terrain: &Terrain, segs: &[SegId], f: impl FnOnce(&mut Network)) -> Result<Built, String> {
    for s in segs {
        may_edit(net, *s)?;
    }
    let fan_was: Vec<(NodeId, bool)> = segs.iter().flat_map(|s| [net.seg(*s).a, net.seg(*s).b]).map(|n| (n, fan(net, n).is_ok())).collect();
    let was: Vec<f64> = segs.iter().map(|s| cost_of(net, *s)).collect();
    let crossed = clash(net, segs).is_some();
    f(net);
    let mut b = Built { segs: segs.to_vec(), ..Default::default() };
    for (s, was) in segs.iter().zip(was) {
        settle(net, terrain, *s)?;
        b.cost += (cost_of(net, *s) - was).max(0.0);
    }
    for (n, fine) in fan_was {
        if fine {
            fan(net, n)?;
        }
    }
    // A road that crossed before may still be put right.
    if !crossed {
        no_clash(net, segs)?;
    }
    Ok(b)
}

/// Moves a junction and bends its roads to follow. `elev` changes its height as well.
pub fn move_node(net: &mut Network, terrain: &Terrain, n: NodeId, to: Vec2, elev: Option<f32>) -> Result<Built, String> {
    let high = elev.unwrap_or(net.node(n).elev);
    if !Terrain::in_bounds(to) || terrain.is_water(to) && high < 3.0 {
        return Err("The junction cannot go there.".into());
    }
    let segs = net.node(n).segs().to_vec();
    if net.nodes().iter().any(|(o, x)| o != n && x.pos.distance(to) < MIN_LEN * 0.8 && (x.elev - high).abs() < CLEAR) {
        return Err("Another junction is too close to that place. To join two roads, draw a short road between them.".into());
    }
    reshape(net, terrain, &segs, |net| {
        for s in &segs {
            let g = net.edit_seg(*s);
            let c = &mut g.curve;
            let straight = c.is_straight();
            if g.a == n {
                let d = to - c.0[0];
                c.0[0] = to;
                c.0[1] += d;
            } else {
                let d = to - c.0[3];
                c.0[3] = to;
                c.0[2] += d;
            }
            if straight {
                *c = Bezier::line(c.0[0], c.0[3]);
            }
        }
        let e = net.edit_node(n);
        e.pos = to;
        e.elev = high;
    })
}

/// Pulls the middle of a road to `mid`. Close to the straight line it becomes straight.
pub fn bend(net: &mut Network, terrain: &Terrain, s: SegId, mid: Vec2) -> Result<Built, String> {
    let c = net.seg(s).curve;
    let (a, b) = (c.0[0], c.0[3]);
    let m = mid * 2.0 - (a + b) * 0.5;
    let line = Bezier::line(a, b);
    let new = if mid.distance(line.at(0.5)) < 2.5 { line } else { Bezier([a, a.lerp(m, 2.0 / 3.0), b.lerp(m, 2.0 / 3.0), b]) };
    reshape(net, terrain, &[s], |net| net.edit_seg(s).curve = new)
}

/// Ends of `segs` that lead nowhere, with the direction out of the piece.
pub(crate) fn loose(net: &Network, segs: &[SegId]) -> Vec<(NodeId, Vec2)> {
    let mut v: Vec<(NodeId, Vec2)> = vec![];
    for s in segs {
        let x = net.seg(*s);
        for n in [x.a, x.b] {
            if net.node(n).segs().len() == 1 {
                v.push((n, -x.dir_from(n)));
            }
        }
    }
    v
}

/// Joins the loose ends of a new piece to roads they touch. Returns how many were joined.
pub fn join_ends(net: &mut Network, segs: &mut Vec<SegId>) -> usize {
    let mut joined = 0;
    for (n, out) in loose(net, segs) {
        let (p, z) = (net.node(n).pos, net.node(n).elev);
        let s = net.node(n).segs()[0];
        let half = net.road(s).half();
        // The end of another road first, then anywhere along one.
        let own = |id: &SegId| segs.contains(id);
        let end = net
            .nodes()
            .iter()
            .filter(|(o, x)| *o != n && x.pos.distance(p) < 9.0f32.max(half) && (x.elev - z).abs() < 2.0 && !x.segs().iter().any(own) && x.segs().len() < 8)
            .min_by(|a, b| a.1.pos.distance(p).total_cmp(&b.1.pos.distance(p)))
            .map(|x| x.0);
        let target = end.or_else(|| {
            let (o, t, _) = net
                .segs()
                .iter()
                .filter(|(id, x)| !own(id) && x.structure == Structure::Ground && net.lib.get(x.road).class != RoadClass::Path && Aabb::of(x.curve.0).grow(20.0).overlaps(&Aabb::around(p, 1.0)))
                .map(|(id, x)| {
                    let k = (x.curve.length() / 2.0).ceil().max(2.0) as usize;
                    let (t, d) = (0..=k).map(|i| i as f32 / k as f32).map(|t| (t, x.curve.at(t).distance(p))).min_by(|a, b| a.1.total_cmp(&b.1)).unwrap();
                    (id, t, d)
                })
                .filter(|(id, _, d)| *d < net.road(*id).half() + 2.0)
                .min_by(|a, b| a.2.total_cmp(&b.2))?;
            let len = net.seg(o).curve.length();
            if z.abs() > 2.0 || net.road(o).class == RoadClass::Motorway || t * len < MIN_LEN || (1.0 - t) * len < MIN_LEN {
                return None;
            }
            Some(net.split(o, t).0)
        });
        let Some(m) = target else { continue };
        let to = net.node(m).pos;
        if net.node(m).segs().iter().any(|x| turn_angle(net.seg(*x).dir_from(m), -out).abs() < 0.3) {
            continue;
        }
        let g = net.seg(s).clone();
        let mut c = g.curve;
        let (a, b) = if g.a == n {
            let d = to - c.0[0];
            c.0[0] = to;
            c.0[1] += d;
            (m, g.b)
        } else {
            let d = to - c.0[3];
            c.0[3] = to;
            c.0[2] += d;
            (g.a, m)
        };
        if a == b {
            continue;
        }
        let new = net.add_seg(a, b, c, g.road, g.owner);
        let e = net.edit_seg(new);
        *e = Segment { a, b, curve: c, ..g };
        // Rules at the far junction speak of the old number.
        let far = if a == m { b } else { a };
        net.edit_node(far).swap_seg(s, new);
        net.remove_seg(s);
        for x in segs.iter_mut().filter(|x| **x == s) {
            *x = new;
        }
        joined += 1;
    }
    joined
}

/// Places a template and joins it to the roads its ends touch. Roads in its way make room for it.
pub fn place_joined(net: &mut Network, terrain: &Terrain, tuning: &Tuning, t: &Template, p: &Params, at: Vec2, replace: Option<NodeId>) -> Result<Built, String> {
    let mut before = vec![];
    let mut first = Built::default();
    let (mut p, mut at, mut replace) = (p.clone(), at, replace);
    if let Some(n) = replace {
        // A ring that is too small for the roads here grows until it fits, if it can.
        let mut grown = template::least_scale(net, t, &p, n);
        for _ in 0..2 {
            // Two roads almost side by side: the lesser joins the other further out, and the junction keeps the rest.
            let (true, Some(r)) = (grown.is_some_and(|s| s > t.size[2]), template::ring_of(t)) else { break };
            let (mut tried, mut b) = (net.clone(), Built::default());
            if !clear::part(&mut tried, terrain, n, r * p.scale + 45.0, &mut b) {
                break;
            }
            *net = tried;
            first.add(b);
            grown = template::least_scale(net, t, &p, n);
        }
        p.scale = p.scale.max(grown.filter(|s| *s <= t.size[2]).unwrap_or(0.0));
        if grown.is_some_and(|s| s > t.size[2]) || t.sides().is_none() && !template::long_enough(net, t, &p, n) {
            // The roads or the next junctions are too near to keep: it is laid over them, in line with the widest road.
            let widest = net.node(n).segs().iter().copied().max_by(|a, b| net.road(*a).half().total_cmp(&net.road(*b).half())).map_or(Vec2::X, |s| net.seg(s).dir_from(n));
            p.angle = widest.y.atan2(widest.x);
            p.elev = net.node(n).elev;
            if let Some([_, lo, hi]) = t.arms {
                p.arms = net.node(n).segs().len().clamp(lo, hi);
            }
            at = net.node(n).pos;
            replace = None;
        }
    }
    let p = &p;
    if let Some(n) = replace {
        let arms = net.node(n).segs().to_vec();
        if t.sides().is_some_and(|k| k == 3 && arms.len() != 3) {
            return Err(format!("This layout is for three roads; {} meet here.", arms.len()));
        }
        before = arms.iter().map(|s| (cost_of(net, *s), net.road(*s).cost as f64)).collect();
    }
    let placed = template::place(net, terrain, tuning, t, p, at, replace)?;
    let mut b = Built { segs: placed.segs, cost: placed.cost, ..Default::default() };
    if replace.is_some() {
        // The approaches are already there: only what is new is paid for, with some work on each of them.
        let had: f64 = before.iter().map(|x| x.0).sum();
        let ring = t.sides().is_none();
        let works: f64 = before.iter().map(|x| x.1 * if ring { 60.0 } else { 20.0 }).sum();
        b.cost = (b.cost - had).max(0.0) + works;
    }
    for s in &b.segs {
        let g = net.seg(*s);
        let c = g.curve;
        if (0..=8).any(|i| !Terrain::in_bounds(c.at(i as f32 / 8.0))) {
            return Err("Part of this would be outside the map.".into());
        }
        if g.structure == Structure::Ground && replace.is_none() {
            on_land(net, terrain, *s)?;
        }
    }
    if replace.is_none() {
        fit(net, terrain, &mut b);
    }
    first.segs.retain(|s| net.segs().contains(*s));
    b.add(first);
    Ok(b)
}
/// Clears the ground under something just placed and joins its ends to the roads they touch.
pub fn fit(net: &mut Network, terrain: &Terrain, b: &mut Built) {
    let mut arms = clear::approaches(net, &b.segs);
    let mut left = clear::under(net, b);
    left.extend(clear::cross_approaches(net, &mut arms, b));
    let n = join_ends(net, &mut b.segs);
    if n > 0 {
        b.notes.push(format!("Joined to {}.", text::plural(n, "road", "roads")));
    }
    left.extend(clear::sweep(net, terrain, b));
    left.sort();
    left.dedup();
    left.retain(|n| net.nodes().contains(*n));
    let left = clear::hook_up(net, terrain, left, b);
    // What is still open may join an approach at its side.
    let mut side = Built { segs: clear::plain(net, &b.segs), ..Default::default() };
    let open = clear::tie(net, terrain, left, &mut side);
    side.segs.retain(|s| !b.segs.contains(s));
    b.add(side);
    b.segs.retain(|s| net.segs().contains(*s));
    // Roads that were drawn across to an approach may now touch the rest.
    let more = clear::sweep(net, terrain, b).len();
    clear::tell(b, open + more);
}

/// The loose ends of a piece about its centre: place, direction out, height.
pub type Ports = Vec<(Vec2, Vec2, f32)>;
pub fn ports_of(net: &Network, segs: &[SegId]) -> Ports {
    loose(net, segs).into_iter().map(|(n, d)| (net.node(n).pos, d, net.node(n).elev)).collect()
}
/// Shifts and turns a piece so that one of its ends meets the end of a road nearby.
/// `angle` is the turn already chosen; the result replaces both.
pub fn dock(net: &Network, ports: &Ports, at: Vec2, angle: f32, reach: f32) -> Option<(Vec2, f32)> {
    let far = ports.iter().map(|p| p.0.length()).fold(0.0, f32::max) + reach;
    let ends: Vec<(Vec2, Vec2, f32)> = net.nodes().iter().filter(|(_, x)| x.segs().len() == 1 && x.pos.distance(at) < far).map(|(n, x)| (x.pos, net.seg(x.segs()[0]).dir_from(n), x.elev)).collect();
    let mut best: Option<(f32, Vec2, f32)> = None;
    for (p, d, z) in ports {
        let (q, out) = (at + rotate(*p, angle), rotate(*d, angle));
        for (e, back, ez) in &ends {
            // The end of a road points back along itself, which is where the piece must point too.
            let turn = turn_angle(out, *back);
            let away = q.distance(*e);
            if away > reach || turn.abs() > 0.8 || (z - ez).abs() > 2.0 {
                continue;
            }
            let score = away + turn.abs() * 30.0;
            if best.is_none_or(|b| score < b.0) {
                best = Some((score, *e - rotate(*p, angle + turn), angle + turn));
            }
        }
    }
    best.map(|b| (b.1, b.2))
}
