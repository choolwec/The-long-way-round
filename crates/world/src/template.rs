//! Junction template engine (C11). Recipes are data (C11a, `data/templates.json`).
use crate::graph::LaneGraph;
use crate::net::*;
use crate::roads::RoadIx;
use crate::signals::{PlanStyle, plan_for};
use crate::terrain::Terrain;
use lwr_core::geom::{rotate, turn_angle};
use lwr_core::*;
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Deserialize)]
pub enum Family {
    Priority,
    Roundabout,
    Signals,
    Interchange,
    Crossing,
}
impl Family {
    pub const ALL: [Self; 5] = [Self::Priority, Self::Roundabout, Self::Signals, Self::Interchange, Self::Crossing];
    pub fn name(self) -> &'static str {
        ["Priority junctions", "Roundabouts", "Signal junctions", "Interchanges", "Crossings"][self as usize]
    }
}

#[derive(Clone, Debug, Deserialize)]
#[serde(tag = "op", rename_all = "lowercase", deny_unknown_fields)]
enum Op {
    Node { id: String, at: [f32; 2], #[serde(default)] z: f32 },
    Port { id: String, at: [f32; 2], #[serde(default)] z: f32 },
    Road { #[serde(default)] id: String, from: String, to: String, #[serde(rename = "type")] ty: String, #[serde(default)] via: Vec<Vec<f32>>, d0: Option<f32>, d1: Option<f32> },
    Ring { id: String, r: f32, ry: Option<f32>, #[serde(rename = "type")] ty: String, #[serde(default)] at: [f32; 2], #[serde(default)] z: f32, #[serde(default)] angles: Vec<f32> },
    Arms { to: String, len: f32, #[serde(rename = "type")] ty: String, #[serde(default)] angles: Vec<f32>, pocket: Option<f32> },
    Rep { n: usize, ops: Vec<Op> },
    Control { node: String, kind: String },
    Ban { node: String, turn: Turn, #[serde(default)] from: Vec<String> },
    Flag { node: String, flag: String },
    Turbo { ring: String },
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Template {
    pub id: String,
    pub name: String,
    pub family: Family,
    pub text: String,
    /// Default, smallest and largest scale.
    pub size: [f32; 3],
    /// Role to road type id.
    pub roads: BTreeMap<String, String>,
    /// Default, fewest and most arms, for templates that allow a choice.
    pub arms: Option<[usize; 3]>,
    /// Can replace an existing junction and take on its arms.
    #[serde(default)]
    pub adaptive: bool,
    /// Does not join every arm to every other arm, by design.
    #[serde(default)]
    pub partial: bool,
    ops: Vec<Op>,
}

pub fn library() -> &'static [Template] {
    static L: std::sync::OnceLock<Vec<Template>> = std::sync::OnceLock::new();
    L.get_or_init(|| serde_json::from_str(include_str!("../data/templates.json")).expect("templates.json"))
}
pub fn find(id: &str) -> Option<&'static Template> {
    library().iter().find(|t| t.id == id)
}

#[derive(Clone, Debug)]
pub struct Params {
    pub scale: f32,
    pub angle: f32,
    pub arms: usize,
    /// Road type chosen per role; the recipe's own when missing.
    pub roads: BTreeMap<String, RoadIx>,
    /// Extra height for the whole junction.
    pub elev: f32,
}

impl Default for Params {
    fn default() -> Self {
        Self { scale: 1.0, angle: 0.0, arms: 4, roads: Default::default(), elev: 0.0 }
    }
}

#[derive(Clone, Debug)]
pub struct Placed {
    pub group: GroupId,
    /// Open ends that other roads can join.
    pub ports: Vec<NodeId>,
    pub segs: Vec<SegId>,
    pub cost: f64,
}

struct Ctx<'a> {
    net: &'a mut Network,
    p: &'a Params,
    t: &'a Template,
    centre: Vec2,
    group: GroupId,
    nodes: BTreeMap<String, NodeId>,
    segs: BTreeMap<String, SegId>,
    all: Vec<SegId>,
    ports: Vec<NodeId>,
    /// Arms taken from an existing junction: (angle, segment, end at the junction).
    adopt: Vec<(f32, SegId)>,
    controls: Vec<(NodeId, String)>,
    bans: Vec<(NodeId, Turn, Vec<SegId>)>,
    rings: BTreeMap<String, Vec<(f32, String)>>,
    /// Current repeat: (index, count).
    rep: Option<(usize, usize)>,
}

fn key(name: &str, rep: Option<(usize, usize)>) -> String {
    let Some((k, n)) = rep else { return name.into() };
    // "m+1:235" is node 235 of ring m in the next copy.
    let (head, tail) = name.split_once(':').map_or((name, None), |(a, b)| (a, Some(b)));
    let (base, step) = head.split_once('+').map_or((head, 0), |(a, b)| (a, b.parse::<usize>().expect("copy number")));
    let k = (k + step) % n;
    match tail {
        Some(t) => format!("{base}.{k}:{t}"),
        None => format!("{base}.{k}"),
    }
}

impl Ctx<'_> {
    fn spin(&self) -> f32 {
        self.p.angle + self.rep.map_or(0.0, |(k, n)| k as f32 / n as f32 * std::f32::consts::TAU)
    }
    fn place(&self, at: Vec2) -> Vec2 {
        self.centre + rotate(at * self.p.scale, self.spin())
    }
    fn lookup(&self, name: &str) -> NodeId {
        let k = key(name, self.rep);
        *self.nodes.get(&k).or_else(|| self.nodes.get(name)).unwrap_or_else(|| panic!("{}: no node {name}", self.t.id))
    }
    fn road(&self, ty: &str) -> RoadIx {
        self.p.roads.get(ty).copied().unwrap_or_else(|| self.net.lib.ix(self.t.roads.get(ty).map_or(ty, |s| s.as_str())))
    }
    fn node(&mut self, name: String, pos: Vec2, z: f32) -> NodeId {
        let n = self.net.add_node(pos, z + self.p.elev);
        self.net.edit_node(n).group = Some(self.group);
        self.nodes.insert(name, n);
        n
    }
    fn seg(&mut self, a: NodeId, b: NodeId, da: Vec2, db: Vec2, road: RoadIx) -> SegId {
        let (pa, pb) = (self.net.node(a).pos, self.net.node(b).pos);
        let s = self.net.add_seg(a, b, Bezier::smooth(pa, da, pb, db), road, Owner::Player);
        let (za, zb) = (self.net.node(a).elev, self.net.node(b).elev);
        self.net.edit_seg(s).structure = if za.max(zb) > 3.0 {
            Structure::Bridge
        } else if za.min(zb) < -3.0 {
            Structure::Tunnel
        } else {
            Structure::Ground
        };
        self.all.push(s);
        s
    }
    fn run(&mut self, ops: &[Op]) {
        for op in ops {
            self.step(op);
        }
    }
    fn step(&mut self, op: &Op) {
        match op {
            Op::Node { id, at, z } => {
                let p = self.place(Vec2::from(*at));
                self.node(key(id, self.rep), p, *z);
            }
            Op::Port { id, at, z } => {
                let p = self.place(Vec2::from(*at));
                let n = self.node(key(id, self.rep), p, *z);
                self.ports.push(n);
            }
            Op::Rep { n, ops } => {
                // Nodes of every copy first, so copies can refer to each other.
                for pass in 0..2 {
                    for k in 0..*n {
                        self.rep = Some((k, *n));
                        for op in ops {
                            let makes = matches!(op, Op::Node { .. } | Op::Port { .. } | Op::Ring { .. });
                            if makes == (pass == 0) {
                                self.step(op);
                            }
                        }
                    }
                }
                self.rep = None;
            }
            Op::Road { id, from, to, ty, via, d0, d1 } => {
                let (a, b, road) = (self.lookup(from), self.lookup(to), self.road(ty));
                let (pa, pb) = (self.net.node(a).pos, self.net.node(b).pos);
                let (za, zb) = (self.net.node(a).elev - self.p.elev, self.net.node(b).elev - self.p.elev);
                let pts: Vec<Vec2> = std::iter::once(pa).chain(via.iter().map(|v| self.place(vec2(v[0], v[1])))).chain([pb]).collect();
                let head = |d: f32| Vec2::from_angle(d.to_radians() + self.spin());
                let k = pts.len();
                let total: f32 = pts.windows(2).map(|w| w[0].distance(w[1])).sum();
                let dirs: Vec<Vec2> = (0..k)
                    .map(|i| {
                        if i == 0 {
                            d0.map_or((pts[1] - pts[0]).normalize(), head)
                        } else if i == k - 1 {
                            d1.map_or((pts[k - 1] - pts[k - 2]).normalize(), head)
                        } else {
                            // Tangent of the circle through three points.
                            let (u, v) = (pts[i] - pts[i - 1], pts[i + 1] - pts[i]);
                            (u.normalize() * v.length() + v.normalize() * u.length()).normalize()
                        }
                    })
                    .collect();
                let mut prev = a;
                let mut run = 0.0;
                for i in 1..k {
                    run += pts[i].distance(pts[i - 1]);
                    let next = if i == k - 1 {
                        b
                    } else {
                        let z = via[i - 1].get(2).copied().unwrap_or(za + (zb - za) * run / total);
                        self.node(format!("{from}>{to}.{i}.{:?}", self.rep), pts[i], z)
                    };
                    let s = self.seg(prev, next, dirs[i - 1], dirs[i], road);
                    if !id.is_empty() {
                        self.segs.insert(key(id, self.rep), s);
                    }
                    prev = next;
                }
            }
            Op::Ring { id, r, ry, ty, at, z, angles } => {
                let name = key(id, self.rep);
                let angles = if angles.is_empty() { self.arm_angles() } else { angles.clone() };
                let ry = ry.unwrap_or(*r);
                // Traffic circulates clockwise when driving on the left. Long gaps get extra nodes for shape.
                let mut stops: Vec<(f32, bool)> = Vec::new();
                for (i, a) in angles.iter().enumerate() {
                    stops.push((*a, true));
                    let next = if i + 1 < angles.len() { angles[i + 1] } else { angles[0] + 360.0 };
                    let gap = next - a;
                    let parts = (gap / 100.0).ceil() as usize;
                    stops.extend((1..parts).map(|k| (a + gap * k as f32 / parts as f32, false)));
                }
                let on = |a: f32| vec2(a.to_radians().cos() * r, a.to_radians().sin() * ry);
                let mut ids = Vec::new();
                for (a, arm) in &stops {
                    let p = self.place(Vec2::from(*at) + on(*a));
                    let k = if *arm { format!("{name}:{}", a.rem_euclid(360.0).round()) } else { format!("{name}~{a}") };
                    let n = self.node(k.clone(), p, *z);
                    ids.push(n);
                    if *arm {
                        self.rings.entry(name.clone()).or_default().push((*a, k));
                    }
                }
                let road = self.road(ty);
                let k = ids.len();
                for i in (0..k).rev() {
                    let (a, b) = ((i + 1) % k, i);
                    let tan = |i: usize| {
                        let t = stops[i].0.to_radians();
                        rotate(vec2(t.sin() * r, -t.cos() * ry).normalize(), self.spin())
                    };
                    let (ta, tb) = (tan(a), tan(b));
                    self.seg(ids[a], ids[b], ta, tb, road);
                }
            }
            Op::Arms { to, len, ty, angles, pocket } => {
                let ring = self.rings.contains_key(to);
                let angles = if self.adopt.is_empty() && !angles.is_empty() { angles.clone() } else { self.arm_angles() };
                for (i, a) in angles.iter().enumerate() {
                    let hub = if ring { self.nodes[&format!("{to}:{}", a.rem_euclid(360.0).round())] } else { self.nodes[to] };
                    let dir = rotate(Vec2::from_angle(a.to_radians()), self.p.angle);
                    let start = self.net.node(hub).pos;
                    if let Some(&(_, s)) = self.adopt.get(i) {
                        // Pull the existing road back to the ring or the pocket, then join it up.
                        let outer = self.net.road(s).clone();
                        let own_pocket = pocket.filter(|_| !outer.one_way() || self.net.seg(s).b == self.nodes["old"]);
                        self.join_existing(s, hub, dir, own_pocket.map(|p| p * self.p.scale));
                        continue;
                    }
                    let road = self.road(ty);
                    let end = start + dir * *len * self.p.scale;
                    let port = self.node(format!("arm{i}{to}{a}"), end, 0.0);
                    self.ports.push(port);
                    let near = if let Some(d) = pocket {
                        let mid = self.node(format!("pocket{i}"), start + dir * *d * self.p.scale, 0.0);
                        self.seg(port, mid, -dir, -dir, road);
                        let wide = self.net.lib.pocket(road);
                        self.seg(mid, hub, -dir, -dir, wide)
                    } else {
                        self.seg(port, hub, -dir, -dir, road)
                    };
                    self.segs.insert(format!("arm{i}"), near);
                }
            }
            Op::Control { node, kind } => {
                if let Some(r) = self.rings.get(node) {
                    let v: Vec<NodeId> = r.iter().map(|x| self.nodes[&x.1]).collect();
                    self.controls.extend(v.into_iter().map(|n| (n, kind.clone())));
                } else {
                    let n = self.lookup(node);
                    self.controls.push((n, kind.clone()));
                }
            }
            Op::Ban { node, turn, from } => {
                let n = self.lookup(node);
                let from = from.iter().map(|f| self.segs[f]).collect();
                self.bans.push((n, *turn, from));
            }
            Op::Flag { node, flag } => {
                let n = self.lookup(node);
                let e = self.net.edit_node(n);
                match flag.as_str() {
                    "crossing" => e.crossing = true,
                    "uturn" => e.allow_uturn = true,
                    "footbridge" => {}
                    f => panic!("{}: unknown flag {f}", self.t.id),
                }
            }
            Op::Turbo { ring } => {
                let hubs: Vec<NodeId> = self.rings[ring].iter().map(|x| self.nodes[&x.1]).collect();
                for h in hubs {
                    for s in self.net.node(h).segs().to_vec() {
                        let g = self.net.seg(s);
                        if self.net.road(s).class == crate::RoadClass::Ring && g.b == h && self.net.road(s).count(true) == 2 {
                            // Outer lane leaves, inner lane carries on or leaves by the second exit lane.
                            let rule = |arrows: Turn, more: Option<Turn>| LaneRule { arrows: Some(arrows.bit() | more.map_or(0, |m| m.bit())), solid: Some(999.0), ..Default::default() };
                            self.net.edit_seg(s).rules = vec![rule(Turn::Left, None), rule(Turn::Ahead, Some(Turn::Left))];
                        }
                    }
                }
            }
        }
    }
    fn arm_angles(&self) -> Vec<f32> {
        if self.adopt.is_empty() {
            let n = self.p.arms.max(3);
            (0..n).map(|i| i as f32 * 360.0 / n as f32).collect()
        } else {
            self.adopt.iter().map(|a| (a.0 - self.p.angle).to_degrees()).collect()
        }
    }
    /// Shortens segment `s`, which ran into the old junction, and ends it at `hub`.
    fn join_existing(&mut self, s: SegId, hub: NodeId, dir: Vec2, pocket: Option<f32>) {
        let old = self.nodes["old"];
        let hub_pos = self.net.node(hub).pos;
        let reach = hub_pos.distance(self.centre);
        let seg = self.net.seg(s).clone();
        let len = seg.curve.length();
        let toward = seg.b == old;
        // Where the road is cut: past the ring with room for a straight entry, or at the start of the pocket.
        let back = (reach + pocket.unwrap_or(if reach > 1.0 { 18.0 } else { 0.0 })).min(len * 0.7);
        if back < 2.0 {
            // Plain node: simply move the end across.
            let (a, b, mut c) = if toward { (seg.a, hub, seg.curve) } else { (hub, seg.b, seg.curve) };
            if toward { c.0[3] = hub_pos } else { c.0[0] = hub_pos }
            let n = self.net.add_seg(a, b, c, seg.road, seg.owner);
            self.copy(&seg, n);
            self.net.remove_seg(s);
            self.all.push(n);
            return;
        }
        let t = if toward { 1.0 - back / len } else { back / len };
        let (mid, second) = self.net.split(s, t);
        self.net.edit_node(mid).group = Some(self.group);
        let inner = if toward { second } else { s };
        let mid_pos = self.net.node(mid).pos;
        let mid_dir = self.net.seg(inner).dir_from(mid);
        self.net.remove_seg(inner);
        let wide = if pocket.is_some() { self.net.lib.pocket(seg.road) } else { seg.road };
        let c = Bezier::smooth(mid_pos, mid_dir, hub_pos, -dir);
        let n = if toward || pocket.is_some() && !self.net.lib.get(seg.road).one_way() {
            self.net.add_seg(mid, hub, c, wide, seg.owner)
        } else {
            self.net.add_seg(hub, mid, c.reversed(), seg.road, seg.owner)
        };
        self.copy(&seg, n);
        self.all.push(n);
    }
    fn copy(&mut self, from: &Segment, to: SegId) {
        let e = self.net.edit_seg(to);
        e.limit = from.limit;
        e.bans = from.bans.clone();
        e.name = from.name;
        e.structure = from.structure;
    }
}

impl Template {
    /// How many roads a layout without a ring is drawn for.
    pub fn sides(&self) -> Option<usize> {
        if self.ops.iter().any(|o| matches!(o, Op::Ring { .. })) {
            return None;
        }
        self.ops.iter().find_map(|o| if let Op::Arms { angles, .. } = o { Some(angles.len()) } else { None }).filter(|k| *k > 0)
    }
    /// Half the width of a close picture of the layout, metres; None when all of it matters.
    pub fn close_up(&self) -> Option<f32> {
        if self.family == Family::Interchange {
            return None;
        }
        let ring = self.ops.iter().filter_map(|o| if let Op::Ring { r, .. } = o { Some(*r) } else { None }).fold(0.0, f32::max);
        if ring == 0.0 && self.sides().is_none() {
            return None;
        }
        Some(if ring > 0.0 { ring * self.size[0] * 1.6 + 14.0 } else { 48.0 })
    }
}

pub fn ring_of(t: &Template) -> Option<f32> {
    t.ops.iter().find_map(|o| if let Op::Ring { r, .. } = o { Some(*r) } else { None })
}
/// The smallest size at which a ring has room between neighbouring roads at junction `n`, whatever their width. None when the chosen size will do.
pub fn least_scale(net: &Network, t: &Template, p: &Params, n: NodeId) -> Option<f32> {
    let r = ring_of(t)? * p.scale;
    let mut arms: Vec<(f32, f32)> = net
        .node(n)
        .segs()
        .iter()
        .map(|s| {
            let d = net.seg(*s).dir_from(n);
            (d.y.atan2(d.x).rem_euclid(std::f32::consts::TAU), net.road(*s).half())
        })
        .collect();
    let k = arms.len();
    arms.sort_by(|a, b| a.0.total_cmp(&b.0));
    let tight = (0..k).map(|i| (arms[i], arms[(i + 1) % k])).map(|(a, b)| (6.0 + a.1 + b.1) / (b.0 - a.0).rem_euclid(std::f32::consts::TAU).max(0.01)).fold(0.0, f32::max);
    // Rounded up to the step the size slider shows.
    (r < tight).then(|| (tight / r * p.scale * 20.0).ceil() / 20.0)
}
/// Whether the roads at junction `n` reach past the ring.
pub fn long_enough(net: &Network, t: &Template, p: &Params, n: NodeId) -> bool {
    let Some(r) = ring_of(t) else { return true };
    net.node(n).segs().iter().all(|s| net.seg(*s).curve.length() * 0.7 >= r * p.scale + 8.0)
}

/// Places a template with its centre at `centre`. With `replace`, an adaptive template takes the place of that junction.
pub fn place(net: &mut Network, terrain: &Terrain, tuning: &Tuning, t: &Template, p: &Params, centre: Vec2, replace: Option<NodeId>) -> Result<Placed, String> {
    if let Some(n) = replace {
        if !t.adaptive {
            return Err("This template is placed on open ground, then joined to roads at its ends.".into());
        }
        let k = net.node(n).segs().len();
        if k < 3 {
            return Err("There is no junction here to replace.".into());
        }
        if let Some([_, lo, hi]) = t.arms
            && !(lo..=hi).contains(&k)
        {
            return Err(format!("This template takes {lo} to {hi} roads; this junction has {k}."));
        }
        if let Some(need) = least_scale(net, t, p, n).filter(|s| *s > p.scale) {
            return Err(if need <= t.size[2] {
                format!("The roads here are too wide or too close together for this ring. Set the size to {need:.2}× or more.")
            } else {
                "The roads here are too wide or too close together for this ring. Choose a larger roundabout.".into()
            });
        }
        if !long_enough(net, t, p, n) {
            return Err("The roads here are too short for this size. Make it smaller or choose another junction.".into());
        }
    }
    let group = net.new_group();
    let centre = replace.map_or(centre, |n| net.node(n).pos);
    let mut c = Ctx { net, p, t, centre, group, nodes: Default::default(), segs: Default::default(), all: vec![], ports: vec![], adopt: vec![], controls: vec![], bans: vec![], rings: Default::default(), rep: None };
    let mut elev = p.clone();
    if let Some(n) = replace {
        let mut v: Vec<(f32, SegId)> = c
            .net
            .node(n)
            .segs()
            .iter()
            .map(|s| {
                let d = c.net.seg(*s).dir_from(n);
                (d.y.atan2(d.x).rem_euclid(std::f32::consts::TAU), *s)
            })
            .collect();
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        if t.ops.iter().any(|o| matches!(o, Op::Ring { .. })) {
            let k = v.len();
            if (0..k).any(|i| (v[(i + 1) % k].0 - v[i].0).rem_euclid(std::f32::consts::TAU) < 0.6) {
                return Err("Two roads here meet too sharply for a roundabout.".into());
            }
        }
        c.adopt = v;
        elev.elev = c.net.node(n).elev;
        elev.angle = 0.0;
        c.p = &elev;
        c.nodes.insert("old".into(), n);
    }
    c.run(&t.ops);
    let (controls, bans, ports, all) = (std::mem::take(&mut c.controls), std::mem::take(&mut c.bans), std::mem::take(&mut c.ports), std::mem::take(&mut c.all));
    for (n, turn, from) in bans {
        let arms: Vec<(SegId, Vec2)> = net.node(n).segs().iter().map(|s| (*s, net.seg(*s).dir_from(n))).collect();
        for f in &from {
            let d = -arms.iter().find(|a| a.0 == *f).ok_or("template arm missing")?.1;
            for (s, o) in arms.iter().filter(|a| a.0 != *f) {
                let a = turn_angle(d, *o);
                let kind = if a.abs() < 0.8 { Turn::Ahead } else if a > 0.0 { Turn::Left } else { Turn::Right };
                if kind == turn {
                    net.edit_node(n).bans.push((*f, *s));
                }
            }
        }
    }
    if !controls.is_empty() {
        let g = LaneGraph::build(net, terrain, tuning);
        for (n, kind) in controls {
            if !net.nodes().contains(n) {
                continue;
            }
            net.edit_node(n).control = if kind == "all_stop" {
                Control::AllWayStop
            } else {
                let style = match kind.as_str() {
                    "signals_protected" => PlanStyle::ProtectedRight,
                    "signals_split" => PlanStyle::Split,
                    _ => PlanStyle::Simple,
                };
                let mut plan = plan_for(&g, n, style, kind == "signals_walk");
                plan.bus_priority = kind == "signals_bus";
                plan.actuated = true;
                Control::Signals(plan)
            };
        }
    }
    let segs: Vec<SegId> = all.into_iter().filter(|s| net.segs().contains(*s)).collect();
    let cost = segs.iter().map(|s| cost_of(net, *s)).sum();
    Ok(Placed { group, ports, segs, cost })
}

/// Building cost in kwacha.
pub fn cost_of(net: &Network, s: SegId) -> f64 {
    let g = net.seg(s);
    let k = match g.structure {
        Structure::Ground => 1.0,
        Structure::Bridge => 4.0,
        Structure::Tunnel => 7.0,
    };
    (g.curve.length() * net.road(s).cost * k) as f64
}
