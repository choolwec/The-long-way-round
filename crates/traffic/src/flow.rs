//! Traffic dynamics: following, lane changing, junction conflicts, signals (C25-C30, C35, C36 driving half).
use crate::route::Costs;
use crate::vehicle::*;
use lwr_core::grid::Aabb;
use lwr_core::slab::Key;
use lwr_core::*;
use lwr_world::graph::ConflictKind;
use lwr_world::{Conn, Control, LaneGraph, LinkIx, Network, RoadClass};
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// Where a plan with fixed times is in its cycle: the stage, and whether its green is over.
pub fn on_clock(p: &lwr_world::SignalPlan, time: f64, t: &Tuning) -> (u8, bool) {
    let mut x = (time - p.offset as f64).rem_euclid(p.cycle(t).max(1.0) as f64) as f32;
    for (i, s) in p.stages.iter().enumerate() {
        let whole = s.green + t.amber + t.all_red;
        if x < whole {
            return (i as u8, x >= s.green);
        }
        x -= whole;
    }
    (0, false)
}

/// Seconds of green the clock still gives the present stage.
fn left_on_clock(p: &lwr_world::SignalPlan, time: f64, t: &Tuning) -> f32 {
    let mut x = (time - p.offset as f64).rem_euclid(p.cycle(t).max(1.0) as f64) as f32;
    for s in &p.stages {
        let whole = s.green + t.amber + t.all_red;
        if x < whole {
            return (s.green - x).max(0.0);
        }
        x -= whole;
    }
    0.0
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Phase {
    Green,
    Amber,
    Red,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Light {
    pub stage: u8,
    pub phase: Phase,
    /// Seconds in this phase.
    pub t: f32,
    pub next: u8,
    /// Seconds since traffic was last seen on the present stage.
    idle: f32,
}

/// Part of a lane that cannot be used.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Block {
    pub lane: LaneIx,
    pub from: f32,
    pub to: f32,
    pub cause: DelayCause,
    /// Incident or works number.
    pub source: u32,
}

#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize)]
pub struct Crossing {
    /// People arriving to cross, per second.
    pub rate: f32,
    until: f64,
    pub waiting: f32,
}

/// Measurements the inspectors, overlays and diagnosis read.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Stats {
    /// Vehicles an hour per connector, smoothed.
    pub conn_flow: Vec<f32>,
    pub link_flow: Vec<f32>,
    /// Mean speed on each link, m/s, smoothed.
    pub link_speed: Vec<f32>,
    /// Vehicles standing or crawling on each link.
    pub queue: Vec<u16>,
    /// Seconds lost per link by cause; halves every ten minutes of drive time.
    pub delay: Vec<[f32; DelayCause::COUNT]>,
    pub arrived: u64,
    pub started: u64,
    pub failed: u64,
    pub crowded_out: u64,
    pub vehicle_metres: f64,
    pub delay_seconds: f64,
    pub drive_seconds: f64,
}

#[derive(Clone, Debug)]
pub enum Event {
    Arrived(VehId),
    /// Kwacha.
    Toll { seg: SegId, class: VehClass, price: f32 },
    /// Ran out of lane for its turn.
    Lost(VehId),
    Reroute(VehId),
}

#[derive(Clone, Copy, Debug)]
pub struct Env {
    pub hour: f32,
    pub weather: Weather,
    /// Where the player is looking.
    pub focus: Option<Vec2>,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Flow {
    pub veh: Slab<VehId, Vehicle>,
    /// Vehicles per track, front first.
    pub on: Vec<Vec<VehId>>,
    pub lights: BTreeMap<NodeId, Light>,
    pub crossings: BTreeMap<NodeId, Crossing>,
    pub blocks: Vec<Block>,
    pub stats: Stats,
    pub costs: Costs,
    pub tick: u32,
    /// Seconds of drive time since the game began.
    pub time: f64,
    /// Junctions simulated in detail wherever the camera is.
    pub pinned: Vec<NodeId>,
    meters: Vec<f64>,
    rng: Option<Rng>,
    #[serde(skip)]
    aux: Aux,
}

/// Tables derived from the graph.
#[derive(Clone, Debug, Default)]
struct Aux {
    /// Per lane: for each onward link, lane changes needed (positive left) for general and for bus traffic.
    turns: Vec<Vec<(LinkIx, i8, i8)>>,
    trivial: Vec<bool>,
    detail: Vec<bool>,
    node_detail: Vec<bool>,
    lane_blocks: BTreeMap<LaneIx, Vec<Block>>,
    in_lanes: Vec<Vec<LaneIx>>,
    /// Which roundabout each lane circulates on, and how many metres of vehicles each can hold.
    ring_of: Vec<u32>,
    ring_room: Vec<f32>,
    ring_used: Vec<f32>,
    /// Metres of vehicles on roundabouts that will leave by each link.
    bound: BTreeMap<LinkIx, f32>,
}

/// An obstacle ahead: gap, its speed, and why it is there.
type Ahead = (f32, f32, DelayCause);

#[derive(Clone, Copy)]
struct Move {
    id: VehId,
    a: f32,
    cause: DelayCause,
    v_free: f32,
    want: i8,
    hold: f32,
}

const MESO: u32 = 5;
const NEVER: i8 = 100;

/// Seconds of memory in the flow counters.
const MEMORY: f32 = 300.0;

fn eta(d: f32, v: f32, vmax: f32, a: f32) -> f32 {
    if d <= 0.0 {
        return 0.0;
    }
    let vmax = vmax.max(1.0);
    if v >= vmax {
        return d / v;
    }
    let ta = (vmax - v) / a;
    let da = (v + vmax) * 0.5 * ta;
    if d < da { (-v + (v * v + 2.0 * a * d).sqrt()) / a } else { ta + (d - da) / vmax }
}

/// The farthest that work on a road may carry somebody along, in metres.
const REACH: f32 = 45.0;
/// Whether a path runs just as it did.
fn same(a: &Path, b: &Path) -> bool {
    (a.len() - b.len()).abs() < 0.05 && a.start().distance(b.start()) < 0.05 && a.end().distance(b.end()) < 0.05 && a.at(a.len() * 0.5).distance(b.at(b.len() * 0.5)) < 0.05
}
/// Whether a lane can be what became of another: cut short it keeps one end, and moved or bent it does not go far. A road that is
/// gone may leave its number to one somewhere else.
fn kin(a: &Path, b: &Path) -> bool {
    let (d, e) = (a.end().truncate() - a.start().truncate(), b.end().truncate() - b.start().truncate());
    let met = |x: Vec3, y: Vec3| x.distance(y) < 1.0;
    d.dot(e) > 0.0 && (met(a.start(), b.start()) || met(a.end(), b.end()) || a.at(a.len() * 0.5).distance(b.at(b.len() * 0.5)) < REACH)
}
/// The way across a junction that runs just as this one did.
fn turn(g: &LaneGraph, was: &Path) -> Option<ConnIx> {
    let mut segs = g.grid.query(&Aabb::around(was.start().truncate(), 3.0));
    segs.sort_unstable();
    segs.into_iter().filter_map(|s| g.seg(s)).flat_map(|q| q.links).filter(|l| *l != NO_IX).flat_map(|l| g.links[l as usize].lanes.clone()).flat_map(|l| g.lanes[l as usize].conns.iter().copied()).find(|c| same(was, &g.conns[*c as usize].path))
}
/// The lane of a rebuilt network that runs under a vehicle where it stands, and how far along it is. `own` is the lane its road has
/// become, which may lie further to the side than another road may.
fn settle(g: &LaneGraph, p: Vec3, dir: Vec2, own: Option<LaneIx>) -> Option<(LaneIx, f32)> {
    let on = |l: LaneIx, aside: f32| {
        let k = &g.lanes[l as usize];
        let (s, off) = k.path.nearest(p.truncate());
        // Past either end only a small step is allowed.
        let most = if s < 0.01 || s > k.len - 0.01 { 6.0f32.min(aside) } else { aside };
        (off < most && k.path.dir(s).dot(dir) > 0.7 && (k.path.at(s).z - p.z).abs() < 2.5).then(|| (l, s.clamp(0.0, (k.len - 0.5).max(0.0)), off))
    };
    if let Some((l, s, _)) = own.and_then(|l| on(l, 8.0)) {
        return Some((l, s));
    }
    let mut segs = g.grid.query(&Aabb::around(p.truncate(), 3.0));
    segs.sort_unstable();
    segs.into_iter().filter_map(|s| g.seg(s)).flat_map(|q| q.links).filter(|l| *l != NO_IX).flat_map(|l| g.links[l as usize].lanes.clone()).filter_map(|l| on(l, 2.5)).min_by(|a, b| a.2.total_cmp(&b.2).then(a.0.cmp(&b.0))).map(|x| (x.0, x.1))
}

impl Flow {
    pub fn new(g: &LaneGraph, net: &Network, seed: u64) -> Self {
        let mut f = Self { rng: Some(Rng::new(seed ^ 0xf10)), ..Default::default() };
        f.costs = Costs::new(g, net);
        f.size(g);
        f.attach(g, net);
        f
    }
    fn size(&mut self, g: &LaneGraph) {
        self.on = vec![vec![]; g.lanes.len() + g.conns.len()];
        self.stats.conn_flow = vec![0.0; g.conns.len()];
        self.stats.link_flow = vec![0.0; g.links.len()];
        self.stats.link_speed = g.links.iter().map(|l| l.speed).collect();
        self.stats.queue = vec![0; g.links.len()];
        self.stats.delay = vec![[0.0; DelayCause::COUNT]; g.links.len()];
        self.meters = vec![0.0; g.conns.len()];
    }
    /// Rebuilds derived tables. Call after loading, after a rebuild and when lane hours change.
    pub fn attach(&mut self, g: &LaneGraph, net: &Network) {
        let a = &mut self.aux;
        a.turns = g
            .lanes
            .iter()
            .enumerate()
            .map(|(i, l)| {
                let link = &g.links[l.link as usize];
                let steps = |next: LinkIx, class: VehClass| -> i8 {
                    link.lanes
                        .clone()
                        .filter(|k| g.lanes[*k as usize].conns.iter().any(|c| g.lanes[g.conns[*c as usize].to as usize].link == next))
                        .filter(|k| g.open[*k as usize].has(class) && Self::path_between(g, i as u32, *k))
                        .map(|k| i as i32 - k as i32)
                        .min_by_key(|d| d.abs())
                        .map_or(NEVER, |d| d as i8)
                };
                link.outs.iter().map(|o| (o.0, steps(o.0, VehClass::Car), steps(o.0, VehClass::Bus))).collect()
            })
            .collect();
        a.in_lanes = vec![vec![]; net.nodes().capacity()];
        for (i, l) in g.lanes.iter().enumerate() {
            a.in_lanes[g.links[l.link as usize].to.slot()].push(i as u32);
        }
        // Lanes of a roundabout that lead into one another.
        a.ring_of = vec![NO_IX; g.lanes.len()];
        a.ring_room.clear();
        let ring = |l: LaneIx| g.links[g.lanes[l as usize].link as usize].class == RoadClass::Ring;
        for i in 0..g.lanes.len() as u32 {
            if !ring(i) || a.ring_of[i as usize] != NO_IX {
                continue;
            }
            let id = a.ring_room.len() as u32;
            let (mut todo, mut len) = (vec![i], 0.0);
            a.ring_of[i as usize] = id;
            while let Some(l) = todo.pop() {
                len += g.lanes[l as usize].len + g.lanes[l as usize].conns.iter().map(|c| &g.conns[*c as usize]).find(|c| ring(c.to)).map_or(0.0, |c| c.len);
                let link = &g.links[g.lanes[l as usize].link as usize];
                let near = link.lanes.clone().chain(g.lanes[l as usize].conns.iter().map(|c| g.conns[*c as usize].to)).chain(g.lanes[l as usize].arrivals.iter().map(|c| g.conns[*c as usize].from));
                for n in near {
                    if ring(n) && a.ring_of[n as usize] == NO_IX {
                        a.ring_of[n as usize] = id;
                        todo.push(n);
                    }
                }
            }
            a.ring_room.push((len * 0.55).max(7.0));
        }
        a.ring_used = vec![0.0; a.ring_room.len()];
        a.trivial = g.conns.iter().map(|c| c.conflicts.is_empty() && c.green == u32::MAX && !c.stop && c.metered == 0.0 && !net.node(c.node).crossing).collect();
        a.detail = vec![true; g.lanes.len() + g.conns.len()];
        a.node_detail = vec![true; net.nodes().capacity()];
        self.lights.retain(|n, _| net.nodes().get(*n).is_some_and(|n| matches!(n.control, Control::Signals(_))));
        for (id, n) in net.nodes().iter() {
            if let Control::Signals(p) = &n.control
                && !p.stages.is_empty()
            {
                let start = 0;
                let l = self.lights.entry(id).or_insert(Light { stage: start, phase: Phase::Green, t: 0.0, next: 0, idle: 0.0 });
                l.stage = l.stage.min(p.stages.len() as u8 - 1);
                l.next = l.next.min(p.stages.len() as u8 - 1);
            } else {
                self.lights.remove(&id);
            }
        }
        self.crossings.retain(|n, _| net.nodes().get(*n).is_some_and(|n| n.crossing));
        for (id, _) in net.nodes().iter().filter(|(_, n)| n.crossing) {
            self.crossings.entry(id).or_default();
        }
        self.index_blocks();
    }
    pub fn index_blocks(&mut self) {
        self.aux.lane_blocks.clear();
        for b in &self.blocks {
            self.aux.lane_blocks.entry(b.lane).or_default().push(*b);
        }
    }
    /// No barrier between two lanes of a link.
    fn path_between(g: &LaneGraph, a: LaneIx, b: LaneIx) -> bool {
        let (lo, hi) = (a.min(b), a.max(b));
        (lo..hi).all(|i| g.lanes[i as usize].right != NO_IX)
    }

    /// Moves everything to a rebuilt graph. Vehicles whose road has gone are returned so their trips can be re-planned.
    pub fn migrate(&mut self, old: &LaneGraph, new: &LaneGraph, net: &Network) -> Vec<VehId> {
        let nl = old.lanes.len() as u32;
        let link_to: Vec<Option<LinkIx>> = old
            .links
            .iter()
            .map(|l| new.link_of(l.seg, l.forward).filter(|k| kin(&old.lanes[l.lanes.start as usize].path, &new.lanes[new.links[*k as usize].lanes.start as usize].path)))
            .collect();
        let lane_to = |l: LaneIx, s: f32| -> Option<(LaneIx, f32)> {
            let o = &old.lanes[l as usize];
            let k = &new.links[link_to[o.link as usize]? as usize];
            let t = k.lanes.start + (o.idx as u32).min(k.lanes.len() as u32 - 1);
            Some((t, (s / o.len * new.lanes[t as usize].len).min(new.lanes[t as usize].len - 0.5)))
        };
        let old_stats = std::mem::take(&mut self.stats);
        let old_time = std::mem::take(&mut self.costs.time);
        self.size(new);
        let cordons = std::mem::take(&mut self.costs.cordons);
        self.costs = Costs::new(new, net);
        self.costs.cordons = cordons;
        self.costs.refresh(new, net);
        for (i, t) in link_to.iter().enumerate() {
            if let Some(t) = t {
                let t = *t as usize;
                self.stats.link_flow[t] = old_stats.link_flow[i];
                self.stats.link_speed[t] = old_stats.link_speed[i];
                self.stats.delay[t] = old_stats.delay[i];
                self.costs.time[t] = old_time[i].min(self.costs.time[t] * 6.0);
            }
        }
        let keep = |f: fn(&mut Stats) -> &mut u64, s: &mut Stats, o: &Stats| *f(s) = *f(&mut o.clone());
        keep(|s| &mut s.arrived, &mut self.stats, &old_stats);
        keep(|s| &mut s.started, &mut self.stats, &old_stats);
        keep(|s| &mut s.failed, &mut self.stats, &old_stats);
        keep(|s| &mut s.crowded_out, &mut self.stats, &old_stats);
        (self.stats.vehicle_metres, self.stats.delay_seconds, self.stats.drive_seconds) = (old_stats.vehicle_metres, old_stats.delay_seconds, old_stats.drive_seconds);
        self.blocks = std::mem::take(&mut self.blocks)
            .into_iter()
            .filter_map(|b| {
                let was = &old.lanes[b.lane as usize].path;
                settle(new, was.at(b.from), was.dir(b.from), lane_to(b.lane, b.from).map(|x| x.0)).map(|(lane, from)| Block { lane, from, to: from + b.to - b.from, ..b })
            })
            .collect();
        self.attach(new, net);

        let mut lost = vec![];
        // Lanes where somebody stands who was not there just so before. All others are left alone.
        let mut stirred = vec![false; new.lanes.len()];
        let ids: Vec<VehId> = self.veh.keys().collect();
        for id in ids {
            let v = &mut self.veh[id];
            v.pass = NO_IX;
            v.want = 0;
            let mut kept = false;
            let place = if v.track == TRACK_NONE {
                None
            } else if v.track < nl {
                let o = &old.lanes[v.track as usize];
                let moved = lane_to(v.track, v.s);
                match moved {
                    Some((t, _)) if same(&o.path, &new.lanes[t as usize].path) => {
                        kept = true;
                        Some((t, v.s))
                    }
                    _ => settle(new, o.path.at(v.s), o.path.dir(v.s), moved.map(|m| m.0)).or_else(|| {
                        // The road itself was shifted or bent, so everybody on it goes along. Where it was only cut short they cannot.
                        moved.filter(|(t, s)| new.lanes[*t as usize].len > o.len * 0.7 && new.lanes[*t as usize].path.nearest(o.path.pos(o.len * 0.5)).1 > 3.0 && new.lanes[*t as usize].path.at(*s).distance(o.path.at(v.s)) < REACH)
                    }),
                }
            } else {
                let c = &old.conns[(v.track - nl) as usize];
                let to = lane_to(c.to, 0.0);
                match turn(new, &c.path) {
                    // Another junction was changed, not this one.
                    Some(k) => Some((new.lanes.len() as u32 + k, v.s)),
                    None => settle(new, c.path.at(v.s), c.path.dir(v.s), None).or_else(|| to.filter(|(l, _)| new.lanes[*l as usize].path.start().distance(c.path.at(v.s)) < REACH).map(|(l, _)| (l, 0.0)).inspect(|_| v.at += 1)),
                }
            };
            let links: Option<Vec<LinkIx>> = v.route.links.iter().skip(v.at as usize).map(|l| link_to[*l as usize]).collect();
            let goal = link_to.get(v.goal.link as usize).copied().flatten();
            let joined = |r: &[LinkIx]| r.windows(2).all(|w| new.links[w[0] as usize].outs.iter().any(|o| o.0 == w[1]));
            match (place, links, goal) {
                (Some((lane, s)), links, goal) => {
                    (v.track, v.s) = (lane, s);
                    let from = if (lane as usize) < new.lanes.len() { lane } else { new.conns[lane as usize - new.lanes.len()].from };
                    let here = new.lanes[from as usize].link;
                    let ok = links.filter(|r| r.first() == Some(&here) && joined(r));
                    v.at = 0;
                    if let (Some(r), Some(gl)) = (ok, goal) {
                        v.route.links = r;
                        v.goal = crate::Spot { link: gl, s: v.goal.s.min(new.links[gl as usize].len - 1.0) };
                    } else {
                        v.route.links = vec![here];
                        lost.push(id);
                    }
                    self.on[lane as usize].push(id);
                    if !kept && let Some(x) = stirred.get_mut(lane as usize) {
                        *x = true;
                    }
                }
                _ => lost.push(id),
            }
        }
        // Put each queue back in order and push apart anything the new shape squeezed together. Whoever would have to be pushed far,
        // or to before the start of the road, has no place left: behind it lie the junction and its grass.
        for t in 0..self.on.len() {
            let mut list = std::mem::take(&mut self.on[t]);
            list.sort_by(|a, b| self.veh[*b].s.total_cmp(&self.veh[*a].s).then(a.cmp(b)));
            if stirred.get(t) == Some(&true) {
                let mut front = f32::MAX;
                list.retain(|id| {
                    let v = &mut self.veh[*id];
                    let s = v.s.min(front - 0.6);
                    if s < 0.0 || v.s - s > 8.0 {
                        v.track = TRACK_NONE;
                        if !lost.contains(id) {
                            lost.push(*id);
                        }
                        return false;
                    }
                    v.s = s;
                    front = v.s - v.len;
                    true
                });
            }
            self.on[t] = list;
        }
        lost
    }

    pub fn track_len(&self, g: &LaneGraph, t: u32) -> f32 {
        let nl = g.lanes.len() as u32;
        if t < nl { g.lanes[t as usize].len } else { g.conns[(t - nl) as usize].len }
    }
    pub fn count(&self) -> usize {
        self.veh.len()
    }
    fn steps_to(&self, lane: LaneIx, next: LinkIx, c: VehClass) -> i8 {
        let bus = ClassMask::TRANSIT.has(c);
        self.aux.turns[lane as usize].iter().find(|t| t.0 == next).map_or(NEVER, |t| if bus { t.2 } else { t.1 })
    }
    /// Trouble a vehicle in `lane` on route position `at` has in keeping to its route: lane changes
    /// needed over the next few links, dearer on short links and impossible across barriers.
    fn lane_cost(&self, g: &LaneGraph, v: &Vehicle, lane: LaneIx, at: u32, depth: u8) -> i32 {
        let Some(&next) = v.route.links.get(at as usize + 1) else { return 0 };
        let link = &g.links[g.lanes[lane as usize].link as usize];
        let step = if link.len < 25.0 { 12 } else if link.len < 60.0 { 5 } else { 2 };
        let mut best = 400;
        for k in link.lanes.clone() {
            let d = (k as i32 - lane as i32).abs();
            let near = d * step;
            if near >= best || d > 0 && !Self::path_between(g, lane, k) || !g.open[k as usize].has(v.class) && !v.siren {
                continue;
            }
            for &c in &g.lanes[k as usize].conns {
                let to = g.conns[c as usize].to;
                if g.lanes[to as usize].link == next && (g.open[to as usize].has(v.class) || v.siren) {
                    best = best.min(near + if depth > 0 { self.lane_cost(g, v, to, at + 1, depth - 1) } else { 0 });
                    if best == 0 {
                        return 0;
                    }
                }
            }
        }
        best
    }
    /// Lane changes that put the vehicle in its best lane for the coming turns, positive left.
    fn best_shift(&self, g: &LaneGraph, v: &Vehicle, lane: LaneIx) -> i8 {
        let link = &g.links[g.lanes[lane as usize].link as usize];
        // On the last road, make for the kerb.
        let Some(next) = v.next_link() else { return if v.link() == v.goal.link && g.lanes[lane as usize].left != NO_IX { g.lanes[lane as usize].idx as i8 } else { 0 } };
        let mut best = (i32::MAX, 0i8);
        for k in link.lanes.clone() {
            if !Self::path_between(g, lane, k) || !g.open[k as usize].has(v.class) && !v.siren {
                continue;
            }
            // Cost of the turn made straight from this lane.
            let c = g.lanes[k as usize].conns.iter().map(|c| g.conns[*c as usize].to).filter(|t| g.lanes[*t as usize].link == next && (g.open[*t as usize].has(v.class) || v.siren)).map(|t| self.lane_cost(g, v, t, v.at + 1, 2)).min();
            let Some(c) = c else { continue };
            let d = lane as i32 - k as i32;
            let key = c * 8 + d.abs();
            if key < best.0 {
                best = (key, d as i8);
            }
        }
        best.1
    }
    /// Connector a vehicle in `lane` would take to stay on its route, choosing the best lane to arrive in.
    /// The turn a vehicle will make at the end of its lane.
    pub fn turn_of(&self, g: &LaneGraph, v: &Vehicle) -> Option<Turn> {
        let next = *v.route.links.get(v.at as usize + 1)?;
        g.lanes[v.track as usize].conns.iter().map(|c| &g.conns[*c as usize]).find(|c| g.lanes[c.to as usize].link == next).map(|c| c.turn)
    }
    fn next_conn(&self, g: &LaneGraph, v: &Vehicle, lane: LaneIx, at: u32) -> Option<ConnIx> {
        let next = *v.route.links.get(at as usize + 1)?;
        let fits = |c: &&ConnIx| {
            let to = g.conns[**c as usize].to as usize;
            g.lanes[to].link == next && (g.open[to].has(v.class) || v.siren)
        };
        let mut all = g.lanes[lane as usize].conns.iter().filter(fits);
        let first = *all.next()?;
        if all.next().is_none() {
            return Some(first);
        }
        g.lanes[lane as usize].conns.iter().filter(fits).copied().min_by_key(|c| {
            let to = g.conns[*c as usize].to;
            self.lane_cost(g, v, to, at + 1, 2) * 4 + (g.lanes[to as usize].idx as i32 - g.lanes[lane as usize].idx as i32).abs()
        })
    }

    // ---------------------------------------------------------------- insertion and removal
    /// Whether `len` metres are free around `s`, with room for the follower to react.
    pub fn has_gap(&self, lane: LaneIx, s: f32, len: f32) -> bool {
        self.on[lane as usize].iter().all(|o| {
            let o = &self.veh[*o];
            s < o.s - o.len - 2.0 || s - len > o.s + 1.5 + o.v * 1.1
        }) && !self.aux.lane_blocks.get(&lane).is_some_and(|b| b.iter().any(|b| s > b.from - 2.0 && s - len < b.to + 2.0))
    }
    pub fn insert(&mut self, v: Vehicle) -> VehId {
        let (t, s) = (v.track, v.s);
        let id = self.veh.insert(v);
        if t != TRACK_NONE {
            self.join(id, t, s);
        }
        id
    }
    fn join(&mut self, id: VehId, t: u32, s: f32) {
        let i = self.on[t as usize].partition_point(|o| self.veh[*o].s >= s);
        self.on[t as usize].insert(i, id);
        let v = &mut self.veh[id];
        v.track = t;
        v.s = s;
    }
    fn leave(&mut self, id: VehId) {
        let t = self.veh[id].track;
        if t != TRACK_NONE {
            self.on[t as usize].retain(|x| *x != id);
            self.veh[id].track = TRACK_NONE;
        }
    }
    pub fn remove(&mut self, id: VehId) -> Option<Vehicle> {
        self.veh.get(id)?;
        let t = self.veh[id].track;
        self.leave(id);
        let mut v = self.veh.remove(id)?;
        v.track = t;
        Some(v)
    }
    pub fn pos(&self, g: &LaneGraph, v: &Vehicle) -> (Vec3, Vec2) {
        let nl = g.lanes.len() as u32;
        if v.track == TRACK_NONE {
            return (Vec3::ZERO, Vec2::X);
        }
        let p = if v.track < nl { &g.lanes[v.track as usize].path } else { &g.conns[(v.track - nl) as usize].path };
        let mid = v.s - v.len * 0.5;
        // Rear half may still be on the previous piece; extend backwards in a straight line.
        let (q, d) = if mid >= 0.0 { (p.at(mid), p.dir(mid)) } else { (p.start() + (p.start_dir() * mid).extend(0.0), p.start_dir()) };
        (q + (lwr_core::geom::left_of(d) * v.lat).extend(0.0), d)
    }

    // ---------------------------------------------------------------- signals
    fn wanted(&self, g: &LaneGraph, n: NodeId, stage: u8, reach: f32) -> bool {
        self.aux.in_lanes[n.slot()].iter().any(|l| {
            let lane = &g.lanes[*l as usize];
            self.on[*l as usize].iter().take_while(|v| lane.len - self.veh[**v].s < reach).any(|v| {
                let v = &self.veh[*v];
                self.next_conn(g, v, *l, v.at).is_some_and(|c| g.conns[c as usize].green & 1 << stage != 0)
            })
        })
    }
    fn run_lights(&mut self, g: &LaneGraph, net: &Network, t: &Tuning, dt: f32) {
        let mut lights = std::mem::take(&mut self.lights);
        for (n, l) in &mut lights {
            let Control::Signals(p) = &net.node(*n).control else { continue };
            let k = p.stages.len();
            l.t += dt;
            // An emergency vehicle calls its own green.
            let siren = self.aux.in_lanes[n.slot()].iter().find_map(|i| {
                let lane = &g.lanes[*i as usize];
                self.on[*i as usize].iter().map(|v| &self.veh[*v]).find(|v| v.siren && lane.len - v.s < 140.0).and_then(|v| self.next_conn(g, v, *i, v.at)).and_then(|c| (0..k as u8).find(|s| g.conns[c as usize].green & 1 << s != 0))
            });
            match l.phase {
                Phase::Green => {
                    let st = &p.stages[l.stage as usize];
                    let mut end = false;
                    if let Some(s) = siren {
                        end = s != l.stage;
                        l.next = s;
                    } else if k > 1 {
                        l.next = ((l.stage as usize + 1) % k) as u8;
                        if !p.actuated {
                            // Fixed times follow the clock, so that neighbours with the same cycle keep in step.
                            let (now, over) = on_clock(p, self.time, t);
                            if now != l.stage {
                                end = true;
                                l.next = now;
                            } else if over {
                                end = true;
                            }
                        } else if p.offset > 0.0 {
                            // On a green wave with detectors: the first stage is the street and keeps its place on the
                            // clock; the others are given up as soon as nobody wants them.
                            let (now, over) = on_clock(p, self.time, t);
                            let asked = |s: u8| {
                                let st = &p.stages[s as usize];
                                if st.walk { self.crossings.get(n).is_some_and(|c| c.waiting >= 1.0) } else { self.wanted(g, *n, s, 45.0) }
                            };
                            if l.stage == 0 {
                                if now > 0 && !over && asked(now) && left_on_clock(p, self.time, t) >= p.stages[now as usize].min.min(8.0) {
                                    (end, l.next) = (true, now);
                                } else if now == 0 && over && asked(1) {
                                    (end, l.next) = (true, 1);
                                }
                            } else {
                                l.idle = if st.walk || self.wanted(g, *n, l.stage, 35.0) { 0.0 } else { l.idle + dt };
                                let done = st.walk && l.t >= st.green || l.t >= st.min && l.idle > 2.0;
                                if done || now != l.stage || over {
                                    end = true;
                                    let after = l.stage + 1;
                                    l.next = if (after as usize) < k && asked(after) && now <= after && now > 0 { after } else { 0 };
                                }
                            }
                        } else if st.walk {
                            end = l.t >= st.green;
                        } else {
                            l.idle = if self.wanted(g, *n, l.stage, 35.0) { 0.0 } else { l.idle + dt };
                            if l.t >= st.min && (l.idle > 2.0 || l.t >= st.max) {
                                // Skip stages nobody is waiting for.
                                let called = (1..k).map(|i| ((l.stage as usize + i) % k) as u8).find(|s| {
                                    let st = &p.stages[*s as usize];
                                    if st.walk { self.crossings.get(n).is_some_and(|c| c.waiting >= 1.0) } else { self.wanted(g, *n, *s, 60.0) }
                                });
                                if let Some(s) = called {
                                    l.next = s;
                                    end = true;
                                }
                            }
                        }
                        if end && p.bus_priority && l.t < st.max + 10.0 {
                            let bus = self.aux.in_lanes[n.slot()].iter().any(|i| {
                                let lane = &g.lanes[*i as usize];
                                self.on[*i as usize].iter().map(|v| &self.veh[*v]).any(|v| v.class == VehClass::Bus && v.hold <= 0.0 && lane.len - v.s < 70.0 && self.next_conn(g, v, *i, v.at).is_some_and(|c| g.conns[c as usize].green & 1 << l.stage != 0))
                            });
                            end = !bus;
                        }
                    }
                    if end && l.t >= t.min_green.min(st.green) {
                        (l.phase, l.t) = (Phase::Amber, 0.0);
                    }
                }
                Phase::Amber if l.t >= t.amber => (l.phase, l.t) = (Phase::Red, 0.0),
                Phase::Red if l.t >= t.all_red => {
                    *l = Light { stage: l.next, phase: Phase::Green, t: 0.0, next: l.next, idle: 0.0 };
                    if p.stages[l.stage as usize].walk
                        && let Some(c) = self.crossings.get_mut(n)
                    {
                        c.waiting = 0.0;
                    }
                }
                _ => {}
            }
        }
        self.lights = lights;
    }

    fn run_crossings(&mut self, net: &Network, dt: f32) {
        let mut r = self.rng.take().unwrap_or(Rng::new(1));
        for (n, c) in &mut self.crossings {
            if !r.chance(c.rate * dt) {
                continue;
            }
            c.waiting += 1.0;
            // Without lights, people step out once traffic has had a turn.
            if !matches!(net.node(*n).control, Control::Signals(_)) && self.time > c.until + 7.0 {
                c.until = self.time + 5.5;
                c.waiting = 0.0;
            }
        }
        self.rng = Some(r);
    }

    // ---------------------------------------------------------------- junctions
    /// Decides which waiting vehicles may enter one junction. Pure: returns (vehicle, connector or NO_IX, cause).
    fn admit(&self, g: &LaneGraph, net: &Network, n: NodeId, t: &Tuning, env: &Env) -> Vec<(VehId, ConnIx, DelayCause)> {
        let nl = g.lanes.len();
        let node = net.node(n);
        let light = self.lights.get(&n);
        let conns = &g.junction(n).unwrap().conns;
        if conns.is_empty() {
            return vec![];
        }
        let base = conns[0];
        let mut out = vec![];
        // Everyone inside or already allowed in: (position on the connector, negative before it; speed; length).
        let mut inside: Vec<Vec<(f32, f32, f32)>> = vec![vec![]; conns.len()];
        for c in conns {
            inside[(c - base) as usize].extend(self.on[nl + *c as usize].iter().map(|v| (self.veh[*v].s, self.veh[*v].v, self.veh[*v].len)));
        }
        struct Queue {
            list: Vec<(VehId, ConnIx, f32)>,
            i: usize,
        }
        let slick = if env.weather == Weather::Rain { 1.25 } else { 1.0 };
        let mut queues: Vec<Queue> = vec![];
        for &l in &self.aux.in_lanes[n.slot()] {
            let lane = &g.lanes[l as usize];
            let mut list = vec![];
            let mut add = |id: VehId, at: u32, dist: f32| -> bool {
                let v = &self.veh[id];
                let look = v.v * v.v / 4.0 * slick + v.v + 9.0;
                if dist > look.max(14.0) {
                    return false;
                }
                let Some(c) = self.next_conn(g, v, l, at) else { return false };
                if v.pass == c {
                    let conn = &g.conns[c as usize];
                    // A light that has changed takes back a permission not yet needed.
                    let red = light.is_some_and(|x| x.phase != Phase::Green || conn.green & 1 << x.stage == 0);
                    if red && dist > v.v * v.v / 6.0 + 0.5 && !v.siren {
                        out.push((id, NO_IX, DelayCause::Signal));
                        return false;
                    }
                    inside[(c - base) as usize].push((-dist, v.v, v.len));
                } else {
                    list.push((id, c, dist));
                }
                true
            };
            let mut open = true;
            for id in &self.on[l as usize] {
                let v = &self.veh[*id];
                if v.hold > 0.0 || matches!(v.task, Task::Broken | Task::OnScene { .. }) || v.route.links.len() <= v.at as usize + 1 {
                    // Standing traffic: nobody behind it can enter either, except by going round.
                    open = false;
                    break;
                }
                if !add(*id, v.at, lane.len - v.s) {
                    open = false;
                    break;
                }
            }
            if open && lane.len < 32.0 {
                // Short approach: vehicles still in the previous junction count too.
                let mut near: Vec<(f32, VehId)> = lane.arrivals.iter().flat_map(|c| self.on[nl + *c as usize].iter().map(move |v| (g.conns[*c as usize].len, *v))).map(|(cl, v)| (lane.len + cl - self.veh[v].s, v)).collect();
                near.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
                for (d, id) in near {
                    if !add(id, self.veh[id].at + 1, d) {
                        break;
                    }
                }
            }
            if !list.is_empty() {
                queues.push(Queue { list, i: 0 });
            }
        }
        // Take lane heads in order of rank, then arrival.
        loop {
            let Some(q) = queues
                .iter_mut()
                .filter(|q| q.i < q.list.len())
                .min_by_key(|q| {
                    let (id, c, _) = q.list[q.i];
                    let v = &self.veh[id];
                    (!v.siren, g.conns[c as usize].rank, v.arrive, id)
                })
            else {
                break;
            };
            let (id, c, dist) = q.list[q.i];
            let v = &self.veh[id];
            match self.may_enter(g, node, n, v, c, dist, light, &inside, base, t) {
                Ok(()) => {
                    out.push((id, c, v.cause));
                    inside[(c - base) as usize].push((-dist, v.v, v.len));
                    q.i += 1;
                }
                Err(cause) => {
                    out.push((id, NO_IX, cause));
                    q.i = usize::MAX;
                }
            }
        }
        out
    }

    /// First link after the roundabout on the vehicle's route, looking from `at`.
    fn ring_exit(&self, g: &LaneGraph, v: &Vehicle, at: u32) -> Option<LinkIx> {
        v.route.links.iter().skip(at as usize).copied().find(|l| g.links[*l as usize].class != RoadClass::Ring)
    }
    #[allow(clippy::too_many_arguments)]
    fn may_enter(&self, g: &LaneGraph, node: &lwr_world::Node, n: NodeId, v: &Vehicle, c: ConnIx, dist: f32, light: Option<&Light>, inside: &[Vec<(f32, f32, f32)>], base: ConnIx, t: &Tuning) -> Result<(), DelayCause> {
        let conn: &Conn = &g.conns[c as usize];
        let signalled = light.is_some();
        if let Some(l) = light
            && !(v.siren && v.v < 6.0)
        {
            let green = conn.green & 1 << l.stage != 0;
            let go = match l.phase {
                Phase::Green => green,
                // Too close to stop comfortably.
                Phase::Amber => green && dist < v.v * v.v / 6.0,
                Phase::Red => false,
            };
            if !go {
                return Err(DelayCause::Signal);
            }
            if let Some(x) = self.crossings.get(&n)
                && l.phase == Phase::Green
                && conn.turn != Turn::Ahead
                && l.t < (x.rate * 40.0).min(6.0)
                && !node_has_walk(node)
            {
                return Err(DelayCause::Pedestrians);
            }
        } else if let Some(x) = self.crossings.get(&n)
            && self.time < x.until
            && !v.siren
        {
            return Err(DelayCause::Pedestrians);
        }
        // A full roundabout cannot empty itself, so drivers hold back before that.
        let round = self.aux.ring_of[conn.to as usize];
        if round != NO_IX && self.aux.ring_of[conn.from as usize] == NO_IX && self.aux.ring_used[round as usize] + v.len > self.aux.ring_room[round as usize] && self.aux.ring_used[round as usize] > 0.0 {
            return Err(DelayCause::Queue);
        }
        if round != NO_IX
            && self.aux.ring_of[conn.from as usize] == NO_IX
            && let Some(exit) = self.ring_exit(g, v, v.at + 1)
            && let Some(b) = self.aux.bound.get(&exit)
        {
            // Nor do they enter when the road they leave by is full.
            let link = &g.links[exit as usize];
            let used: f32 = link.lanes.clone().flat_map(|l| self.on[l as usize].iter()).map(|x| self.veh[*x].len + 2.0).sum();
            if link.len * (link.lanes.len() as f32) < used + b + v.len {
                return Err(DelayCause::Queue);
            }
        }
        if conn.stop && v.wait < 0.8 && !v.siren {
            return Err(DelayCause::GiveWay);
        }
        if conn.metered > 0.0 && self.time < self.meters[c as usize] + conn.metered as f64 {
            return Err(DelayCause::Signal);
        }
        // Never block the box unless the driver is the pushy kind and the junction is not marked.
        let to = &self.on[conn.to as usize];
        let circulating = round != NO_IX && self.aux.ring_of[conn.from as usize] == round;
        if !circulating
            && let Some(last) = to.last().map(|x| &self.veh[*x])
        {
            let coming: f32 = g.lanes[conn.to as usize].arrivals.iter().map(|a| if *a >= base && ((*a - base) as usize) < inside.len() { inside[(*a - base) as usize].iter().map(|x| x.2 + 2.0).sum::<f32>() } else { 0.0 }).sum();
            // Where it would come to rest if the queue ahead stopped now.
            let room = (last.s + last.v * last.v / 5.0).min(g.lanes[conn.to as usize].len) - last.len - coming;
            let careful = conn.keep_clear || v.traits.risk < 0.93 || g.links[g.lanes[conn.to as usize].link as usize].class == RoadClass::Ring;
            if room < v.len + 1.5 && careful && !conn.conflicts.is_empty() {
                return Err(DelayCause::Queue);
            }
        }
        let accel = t.idm_accel * v.accel();
        let vc = conn.speed.min(g.lanes[conn.from as usize].speed);
        let stuck = v.wait > t.deadlock_seconds;
        for k in &conn.conflicts {
            let other = &g.conns[k.other as usize];
            let arrive = eta(dist + (k.at - 2.0).max(0.0), v.v, vc, accel);
            let clear = eta(dist + k.at + v.len + 1.5, v.v, vc, accel);
            for &(p, ov, ol) in &inside[(k.other - base) as usize] {
                let left = k.other_at - p;
                match k.kind {
                    ConflictKind::Cross => {
                        // Past us already; or both have been stuck so long that people squeeze round.
                        if left < -ol - 1.0 || stuck && ov < 0.3 && p > 0.0 {
                            continue;
                        }
                        let gone = if ov < 0.8 && p > 0.0 { 1e3 } else { eta(left + ol + 1.0, ov, other.speed, 1.5) };
                        let reach = eta(left - 2.0, ov, other.speed, 1.8);
                        if arrive < gone + 0.2 && clear + 0.6 > reach {
                            return Err(if signalled { DelayCause::Queue } else { DelayCause::GiveWay });
                        }
                    }
                    ConflictKind::Merge => {
                        let theirs = eta(left, ov, other.speed, 1.5);
                        let mine = eta(dist + k.at, v.v, vc, accel);
                        if (mine - theirs).abs() < 0.8 + ol / 14.0 {
                            return Err(DelayCause::Merge);
                        }
                    }
                }
            }
            // Give way to approaching traffic with priority.
            if other.rank < conn.rank && !stuck && !v.siren {
                if let Some(l) = light
                    && (other.green & 1 << l.stage == 0 || l.phase != Phase::Green)
                {
                    continue;
                }
                let ring = g.links[g.lanes[other.from as usize].link as usize].class == RoadClass::Ring;
                let straight = conn.path.end_dir().dot(g.lanes[conn.from as usize].path.end_dir()) > 0.8;
                let gap = if ring { t.gap_roundabout } else if k.kind == ConflictKind::Merge && straight { t.gap_merge } else { t.gap_giveway };
                // Bold drivers and drivers who have waited long take shorter gaps.
                let gap = gap * (1.2 - 0.4 * v.traits.risk) * (1.0 - 0.35 * (v.wait / (20.0 + 40.0 * v.traits.patience)).min(1.0));
                let from = &g.lanes[other.from as usize];
                let near = self.on[other.from as usize].iter().map(|x| (from.len, *x)).chain(if from.len < 40.0 { from.arrivals.iter().flat_map(|a| self.on[g.lanes.len() + *a as usize].iter().map(|x| (from.len + g.conns[*a as usize].len, *x))).collect::<Vec<_>>() } else { vec![] });
                for (line, id) in near {
                    let o = &self.veh[id];
                    let d = line - o.s;
                    if d > 110.0 {
                        break;
                    }
                    let at = if o.track < g.lanes.len() as u32 { o.at } else { o.at + 1 };
                    if o.pass == k.other || self.next_conn(g, o, other.from, at) != Some(k.other) {
                        continue;
                    }
                    // Standing at the line without permission: it is waiting too.
                    if o.v < 0.5 && (o.wait > 1.0 || d > 14.0) {
                        continue;
                    }
                    let theirs = eta(d + k.other_at, o.v, other.speed, 1.8);
                    if theirs < arrive + gap && theirs + (o.len + 2.0) / o.v.max(2.0) > arrive - 0.5 {
                        return Err(if k.kind == ConflictKind::Merge { DelayCause::Merge } else { DelayCause::GiveWay });
                    }
                }
            }
        }
        Ok(())
    }

    // ---------------------------------------------------------------- acceleration
    fn plan_track(&self, g: &LaneGraph, track: u32, t: &Tuning, env: &Env, wanted: &BTreeMap<LaneIx, Vec<VehId>>, detail: bool) -> Vec<Move> {
        let nl = g.lanes.len() as u32;
        let list = &self.on[track as usize];
        let grip = match env.weather {
            Weather::Rain => 0.86,
            Weather::Fog => 0.78,
            _ => 1.0,
        };
        let (len, limit) = if track < nl { (g.lanes[track as usize].len, g.lanes[track as usize].speed) } else { (g.conns[(track - nl) as usize].len, g.conns[(track - nl) as usize].speed) };
        let blocks = (track < nl).then(|| self.aux.lane_blocks.get(&track)).flatten();
        let mut out = Vec::with_capacity(list.len());
        for (i, id) in list.iter().enumerate() {
            let v = &self.veh[*id];
            let vf = limit * v.haste() * grip;
            let mut v0 = vf;
            let mut near: Ahead = (f32::MAX, 0.0, DelayCause::Queue);
            let mut worst = f32::MAX;
            let headway = t.idm_headway * (0.65 + 0.5 * v.traits.patience) / grip;
            let amax = t.idm_accel * v.accel();
            let mut see = |gap: f32, vl: f32, cause: DelayCause, soft: bool| {
                let dv = v.v - vl;
                let want = t.idm_min_gap + (v.v * headway + v.v * dv / (2.0 * (amax * t.idm_decel).sqrt())).max(0.0);
                let mut a = -amax * (want / gap.max(0.15)).powi(2);
                if soft {
                    a = a.max(-1.4);
                }
                if a < worst {
                    worst = a;
                    near = (gap, vl, cause);
                }
            };
            let rest = len - v.s;
            let mut limit_ahead = |d: f32, vmax: f32| v0 = v0.min((vmax * vmax + 2.0 * 1.7 * d.max(0.0)).sqrt());
            let queue_cause = |l: &Vehicle| if l.v < 1.5 { l.cause } else { DelayCause::Queue };

            // The vehicle in front. Motorbikes slip past slow traffic; sirens pass those who pull over.
            let mut k = i;
            while k > 0 {
                k -= 1;
                let l = &self.veh[list[k]];
                if v.slim() && l.v < 4.0 && (l.yielding || !v.siren) && l.hold <= 0.0 && track < nl {
                    limit_ahead(0.0, if v.siren { 7.0 } else { 4.5 });
                    continue;
                }
                see(l.s - l.len - v.s, l.v, queue_cause(l), false);
                break;
            }
            let blocked_by = blocks.and_then(|b| b.iter().filter(|b| b.to > v.s - v.len && !matches!(v.task, Task::OnScene { .. })).min_by(|a, b| a.from.total_cmp(&b.from)));
            if let Some(b) = blocked_by {
                if v.siren || matches!(v.task, Task::Respond { .. }) {
                    limit_ahead((b.from - v.s).max(0.0), 3.0);
                } else {
                    see(b.from - 3.0 - v.s, 0.0, b.cause, false);
                }
            }
            let front = k == 0 || i == 0;
            let last_link = v.at as usize + 1 >= v.route.links.len();
            let mut hold = 0.0;
            if track < nl {
                let lane = &g.lanes[track as usize];
                if last_link && v.link() == v.goal.link {
                    let d = v.goal.s - v.s;
                    if d > -3.0 {
                        limit_ahead(d, 2.5);
                    }
                }
                // Toll booth half-way along the link.
                if v.paid != lane.link && self.costs.booths[lane.link as usize] && !v.siren {
                    let d = len * 0.5 - v.s;
                    if d > -2.0 {
                        see(d + 1.0, 0.0, DelayCause::Toll, false);
                        if d < 3.0 && v.v < 0.8 {
                            hold = 3.5 + 2.5 * v.traits.patience;
                        }
                    }
                }
                if front || rest < 60.0 {
                    if last_link {
                        if v.link() != v.goal.link {
                            see(rest, 0.0, DelayCause::Queue, false);
                        }
                    } else if let Some(c) = self.next_conn(g, v, track, v.at) {
                        self.look_through(g, v, c, rest, v.at, &mut see, &mut limit_ahead);
                    } else {
                        // Wrong lane for the turn: stop at the line and hope for a gap.
                        see(rest + 1.0, 0.0, DelayCause::Merge, false);
                    }
                }
                if detail && let Some(w) = wanted.get(&track) {
                    // Let someone in who is signalling, unless in a hurry.
                    for id in w {
                        let o = &self.veh[*id];
                        let gap = o.s - o.len - v.s;
                        if gap > 0.5 && gap < 22.0 && v.v < 15.0 && v.traits.patience > 0.25 {
                            see(gap, o.v, DelayCause::Merge, true);
                        }
                    }
                }
            } else {
                let c = &g.conns[(track - nl) as usize];
                let tolane = &g.lanes[c.to as usize];
                limit_ahead(rest, tolane.speed);
                for x in &c.conflicts {
                    let o = &g.conns[x.other as usize];
                    for id in &self.on[(nl + x.other) as usize] {
                        let q = &self.veh[*id];
                        if x.kind == ConflictKind::Merge {
                            let theirs = o.len - q.s;
                            if theirs < rest || theirs == rest && *id < list[i] {
                                see(rest - theirs - q.len, q.v, DelayCause::Merge, false);
                            }
                        } else if q.v < 1.0 && q.s > x.other_at - 1.5 && q.s - q.len < x.other_at + 1.0 && v.s < x.at - 2.5 && v.wait < 8.0 {
                            see(x.at - 2.0 - v.s, 0.0, DelayCause::Queue, false);
                        }
                    }
                }
                if let Some(l) = self.on[c.to as usize].last() {
                    let l = &self.veh[*l];
                    see(rest + l.s - l.len, l.v, queue_cause(l), false);
                } else if tolane.len < 60.0 && v.at as usize + 2 < v.route.links.len() {
                    if let Some(n) = self.next_conn(g, v, c.to, v.at + 1) {
                        self.look_through(g, v, n, rest + tolane.len, v.at + 1, &mut see, &mut limit_ahead);
                    } else {
                        see(rest + tolane.len + 1.0, 0.0, DelayCause::Merge, false);
                    }
                }
            }
            if v.yielding {
                v0 = v0.min(3.0);
            }
            let v0 = v0.max(0.5);
            let a = if v.hold > 0.0 || hold > 0.0 || matches!(v.task, Task::Broken | Task::OnScene { .. }) {
                -v.v.max(0.0) / t.dt - 0.1
            } else if detail {
                let free = if v.v <= v0 { amax * (1.0 - (v.v / v0).powi(4)) } else { -(v.v - v0).min(3.0) * 1.2 };
                (free + if worst == f32::MAX { 0.0 } else { worst }).clamp(-t.hard_brake * 1.5, amax)
            } else {
                // Queue and flow: speed set by the space ahead.
                let target = if near.0 == f32::MAX { v0 } else { v0.min(((near.0 - 1.5) / t.meso_headway).max(0.0)) };
                ((target - v.v) / (t.dt * MESO as f32)).clamp(-t.hard_brake, amax * 1.2)
            };
            let cause = if v.hold > 0.0 {
                v.hold_cause
            } else if v.yielding {
                DelayCause::Emergency
            } else if worst < -0.35 * amax || near.0 < 6.0 {
                near.2
            } else if grip < 1.0 {
                DelayCause::Weather
            } else {
                DelayCause::Queue
            };
            let want = if track < nl && (detail || self.tick / MESO % 2 == 0) { self.wish(g, v, track, i, vf) } else { 0 };
            out.push(Move { id: *id, a, cause, v_free: vf, want, hold });
        }
        out
    }

    /// Adds what lies beyond the stop line: the line itself, or traffic in the junction and after it.
    #[allow(clippy::too_many_arguments)]
    fn look_through(&self, g: &LaneGraph, v: &Vehicle, mut c: ConnIx, mut dist: f32, mut at: u32, see: &mut dyn FnMut(f32, f32, DelayCause, bool), limit: &mut dyn FnMut(f32, f32)) {
        let nl = g.lanes.len();
        for hop in 0..4 {
            let conn = &g.conns[c as usize];
            limit(dist, conn.speed);
            if dist > 130.0 {
                return;
            }
            if !self.aux.trivial[c as usize] && !(v.pass == c && hop == 0) {
                see(dist + 0.6, 0.0, if hop == 0 { v.cause } else { DelayCause::GiveWay }, false);
                return;
            }
            // Vehicles that have just turned off from the same lane still have their tails in the way.
            for s in &g.lanes[conn.from as usize].conns {
                if let Some(l) = self.on[nl + *s as usize].last().map(|x| &self.veh[*x])
                    && (*s == c || l.s - l.len < 5.0)
                {
                    see(dist + l.s - l.len, l.v, if l.v < 1.5 { l.cause } else { DelayCause::Queue }, false);
                }
            }
            if !self.on[nl + c as usize].is_empty() {
                return;
            }
            let lane = &g.lanes[conn.to as usize];
            dist += conn.len;
            limit(dist, lane.speed);
            if let Some(l) = self.on[conn.to as usize].last().map(|x| &self.veh[*x]) {
                see(dist + l.s - l.len, l.v, if l.v < 1.5 { l.cause } else { DelayCause::Queue }, false);
                return;
            }
            dist += lane.len;
            at += 1;
            if at as usize + 1 >= v.route.links.len() {
                return;
            }
            match self.next_conn(g, v, conn.to, at) {
                Some(n) => c = n,
                None => return,
            }
        }
    }

    /// Which way the driver would like to move: 1 left, -1 right, 0 stay.
    fn wish(&self, g: &LaneGraph, v: &Vehicle, lane: LaneIx, i: usize, vf: f32) -> i8 {
        let l = &g.lanes[lane as usize];
        let rest = if v.next_link().is_none() { (v.goal.s - v.s).max(0.0) } else { l.len - v.s };
        if v.hold > 0.0 || l.left == NO_IX && l.right == NO_IX {
            return 0;
        }
        let link = &g.links[l.link as usize];
        let need = self.best_shift(g, v, lane);
        // Drivers who know the road, or who can read a gantry, choose in good time.
        let early = if link.gantry { 1.35 } else { 1.0 } * (0.55 + 0.75 * v.traits.knowledge);
        let must = need != 0 && rest < link.choice * early * need.abs() as f32 + 25.0;
        if must {
            return need.signum();
        }
        // Get out of a lane this vehicle may not use, or that is blocked ahead.
        let bad = |x: LaneIx| !g.open[x as usize].has(v.class) || self.aux.lane_blocks.get(&x).is_some_and(|b| b.iter().any(|b| b.to > v.s - v.len && b.from - v.s < 160.0));
        if bad(lane) {
            return [(1, l.left), (-1, l.right)].into_iter().find(|(_, x)| *x != NO_IX && !bad(*x)).map_or(if l.right != NO_IX { -1 } else { 1 }, |x| x.0);
        }
        if v.cool > 0.0 || matches!(v.task, Task::Minibus { .. }) || v.class == VehClass::Bus {
            // Service vehicles keep to the kerb.
            return if v.cool <= 0.0 && l.left != NO_IX && !bad(l.left) && need == 0 && rest > 60.0 { 1 } else { 0 };
        }
        // Gain: compare the speed on offer here and next door.
        let offer = |x: LaneIx| -> f32 {
            let ahead = self.on[x as usize].iter().map(|o| &self.veh[*o]).filter(|o| o.s > v.s + 0.1).min_by(|a, b| a.s.total_cmp(&b.s));
            match ahead {
                Some(o) => {
                    let gap = o.s - o.len - v.s;
                    if gap > 70.0 { vf } else { (o.v + gap * 0.08).min(vf) }
                }
                None => vf,
            }
        };
        let here = if i == 0 { vf } else { offer(lane) };
        let keep = v.next_link();
        let mut best = (1.2 + 1.2 * v.traits.patience, 0i8);
        for (d, x) in [(1i8, l.left), (-1, l.right)] {
            if x == NO_IX || bad(x) {
                continue;
            }
            // Do not leave the lane needed soon.
            let cost = keep.map_or(0, |n| self.steps_to(x, n, v.class).abs() as i32 - need.abs() as i32);
            if cost > 0 && rest < link.choice * 1.6 * (1.0 + cost as f32) {
                continue;
            }
            // Slight pull to the left lane when the road is clear: keep left unless overtaking.
            let gain = offer(x) - here + if d == 1 && here > vf * 0.9 { 1.3 } else { 0.0 };
            if gain > best.0 {
                best = (gain, d);
            }
        }
        best.1
    }

    // ---------------------------------------------------------------- the step
    pub fn step(&mut self, g: &LaneGraph, net: &Network, t: &Tuning, env: &Env) -> Vec<Event> {
        let nl = g.lanes.len();
        let dt = t.dt;
        self.tick = self.tick.wrapping_add(1);
        self.time += dt as f64;
        let mut events = vec![];
        self.run_lights(g, net, t, dt);
        self.run_crossings(net, dt);
        if self.tick % 10 == 1 {
            self.choose_detail(g, net, t, env);
            self.sirens(g);
        }
        let tick = self.tick;
        let now = |i: u32, detail: bool| detail || (tick + i) % MESO == 0;

        // How full each roundabout is, counting those about to enter.
        self.aux.ring_used.fill(0.0);
        let mut bound: BTreeMap<LinkIx, f32> = BTreeMap::new();
        for v in self.veh.values().filter(|v| v.track != TRACK_NONE) {
            let lane = if v.track < nl as u32 { if v.pass != NO_IX { g.conns[v.pass as usize].to } else { v.track } } else { g.conns[v.track as usize - nl].to };
            if let Some(u) = self.aux.ring_used.get_mut(self.aux.ring_of[lane as usize] as usize) {
                *u += v.len + 1.5;
                if let Some(e) = self.ring_exit(g, v, v.at) {
                    *bound.entry(e).or_default() += v.len + 2.0;
                }
            }
        }
        self.aux.bound = bound;
        // Junctions.
        let mut nodes: Vec<NodeId> = vec![];
        for (n, j) in g.nodes.iter().enumerate() {
            if let Some(j) = j
                && !j.conns.is_empty()
                && now(n as u32, self.aux.node_detail[n])
                && j.conns.iter().any(|c| !self.aux.trivial[*c as usize])
                && self.aux.in_lanes[n].iter().any(|l| {
                    let lane = &g.lanes[*l as usize];
                    self.on[*l as usize].first().is_some_and(|v| lane.len - self.veh[*v].s < 160.0) || lane.len < 32.0
                })
            {
                nodes.push(g.conns[j.conns[0] as usize].node);
            }
        }
        let decisions: Vec<(VehId, ConnIx, DelayCause)> = nodes.par_iter().with_min_len(16).map(|n| self.admit(g, net, *n, t, env)).collect::<Vec<_>>().into_iter().flatten().collect();
        for (id, c, cause) in decisions {
            let v = &mut self.veh[id];
            v.pass = c;
            if c == NO_IX {
                v.cause = cause;
                if v.arrive == 0 {
                    v.arrive = tick;
                }
            } else if g.conns[c as usize].metered > 0.0 {
                self.meters[c as usize] = self.time;
            }
        }

        // Accelerations.
        let mut wanted: BTreeMap<LaneIx, Vec<VehId>> = BTreeMap::new();
        for l in 0..nl {
            for id in &self.on[l] {
                let v = &self.veh[*id];
                if v.want != 0 && v.v < 14.0 {
                    let x = if v.want > 0 { g.lanes[l].left } else { g.lanes[l].right };
                    if x != NO_IX {
                        wanted.entry(x).or_default().push(*id);
                    }
                }
            }
        }
        let tracks: Vec<u32> = (0..self.on.len() as u32).filter(|t| !self.on[*t as usize].is_empty() && now(*t, self.aux.detail[*t as usize])).collect();
        let moves: Vec<(u32, Vec<Move>)> = tracks.par_iter().with_min_len(32).map(|k| (*k, self.plan_track(g, *k, t, env, &wanted, self.aux.detail[*k as usize]))).collect();

        // Move.
        let mut crossing: Vec<(VehId, u32)> = vec![];
        let mut done: Vec<VehId> = vec![];
        for (track, list) in moves {
            let detail = self.aux.detail[track as usize];
            let h = if detail { dt } else { dt * MESO as f32 };
            let is_lane = (track as usize) < nl;
            let len = self.track_len(g, track);
            let link = if is_lane { g.lanes[track as usize].link } else { NO_IX };
            let mut front = f32::MAX;
            let mut messy = false;
            for m in list {
                let v = &mut self.veh[m.id];
                let nv = (v.v + m.a * h).max(0.0);
                let mut s = v.s + (v.v + nv) * 0.5 * h;
                v.a = m.a;
                v.v = nv;
                if v.slim() {
                    messy = true;
                } else {
                    if s > front - 0.4 && front < f32::MAX {
                        s = (front - 0.4).max(v.s);
                        v.v = v.v.min(((s - v.s) / h).max(0.0));
                    }
                }
                // Nobody rolls over the line without permission.
                if is_lane && s >= len {
                    let trivial = v.route.links.len() > v.at as usize + 1 && {
                        let (id, at) = (m.id, v.at);
                        let c = self.next_conn(g, &self.veh[id], track, at);
                        c.is_some_and(|c| self.aux.trivial[c as usize] || self.veh[id].pass == c)
                    };
                    if !trivial {
                        s = s.min(len - 0.05).max(self.veh[m.id].s.min(len - 0.05));
                        self.veh[m.id].v = 0.0;
                    }
                }
                let v = &mut self.veh[m.id];
                let moved = s - v.s;
                v.s = s;
                if !v.slim() {
                    front = s - v.len;
                }
                v.trip.distance += moved;
                v.trip.elapsed += h;
                v.on_link += h;
                v.want = m.want;
                v.cause = if v.pass == NO_IX && is_lane && len - s < 3.0 && v.v < 0.5 { v.cause } else { m.cause };
                v.cool = (v.cool - h).max(0.0);
                v.lat -= v.lat.signum() * (v.lat.abs()).min(3.4 / t.change_time * h);
                if v.yielding && v.lat.abs() < 1.0 {
                    v.lat += 0.8 * h;
                }
                if v.hold > 0.0 {
                    v.hold -= h;
                } else if m.hold > 0.0 {
                    v.hold = m.hold;
                    v.hold_cause = DelayCause::Toll;
                    v.paid = link;
                }
                if v.v < 0.5 {
                    v.wait += h;
                } else if v.v > 2.0 {
                    v.wait = 0.0;
                }
                let lost = h * (1.0 - v.v / m.v_free.max(1.0)).max(0.0);
                if lost > 0.12 * h {
                    v.trip.delays[v.cause as usize] += lost;
                    self.stats.delay_seconds += lost as f64;
                    if is_lane {
                        self.stats.delay[link as usize][v.cause as usize] += lost;
                    }
                }
                self.stats.vehicle_metres += moved as f64;
                self.stats.drive_seconds += h as f64;
                if v.s >= len {
                    crossing.push((m.id, track));
                } else if is_lane && v.at as usize + 1 >= v.route.links.len() && link == v.goal.link && v.s >= v.goal.s - 1.0 {
                    done.push(m.id);
                }
            }
            if messy {
                let mut l = std::mem::take(&mut self.on[track as usize]);
                l.sort_by(|a, b| self.veh[*b].s.total_cmp(&self.veh[*a].s));
                self.on[track as usize] = l;
            }
        }
        // Change track, furthest over the line first so queues keep their order.
        crossing.sort_by(|a, b| (self.veh[b.0].s - self.track_len(g, b.1)).total_cmp(&(self.veh[a.0].s - self.track_len(g, a.1))).then(a.0.cmp(&b.0)));
        for (id, track) in crossing {
            self.cross(g, net, id, track, &mut events);
        }
        self.change_lanes(g, t, &mut events);
        events.extend(done.into_iter().map(Event::Arrived));
        if self.tick.is_multiple_of(25) {
            self.measure(g, 25.0 * dt);
        }
        events
    }

    fn cross(&mut self, g: &LaneGraph, net: &Network, id: VehId, track: u32, events: &mut Vec<Event>) {
        let nl = g.lanes.len() as u32;
        let over = self.veh[id].s - self.track_len(g, track);
        self.on[track as usize].retain(|x| *x != id);
        let to = if track < nl {
            let v = &self.veh[id];
            let c = self.next_conn(g, v, track, v.at).expect("a way on");
            let link = g.lanes[track as usize].link as usize;
            self.stats.conn_flow[c as usize] += 1.0;
            self.stats.link_flow[link] += 1.0;
            let v = &mut self.veh[id];
            let took = v.on_link;
            // Learn the time for the whole link, queue included.
            if v.at > 0 {
                self.costs.time[link] += (took - self.costs.time[link]) * 0.12;
                let mean = g.links[link].len / took.max(0.5);
                self.stats.link_speed[link] += (mean - self.stats.link_speed[link]) * 0.12;
            }
            let lost = took - g.links[link].len / g.links[link].speed;
            if lost > v.trip.worst.1 {
                v.trip.worst = (g.links[link].to.slot() as u32, lost);
            }
            v.on_link = 0.0;
            v.pass = NO_IX;
            v.arrive = 0;
            v.wait = 0.0;
            nl + c
        } else {
            let to = g.conns[(track - nl) as usize].to;
            let link = g.lanes[to as usize].link;
            let v = &mut self.veh[id];
            v.at += 1;
            let seg = g.links[link as usize].seg;
            if let Some(gate) = net.seg(seg).toll {
                let price = gate.price[v.class as usize];
                if price > 0.0 && !v.siren {
                    v.trip.toll_paid += price;
                    events.push(Event::Toll { seg, class: v.class, price });
                }
            }
            to
        };
        let s = over.clamp(0.0, 3.0);
        // Never land on the tail of the vehicle in front.
        let tail = self.on[to as usize].last().map(|x| self.veh[*x].s - self.veh[*x].len);
        let slim = self.veh[id].slim();
        let s = if let (Some(t), false) = (tail, slim) { s.min(t - 0.3) } else { s };
        self.on[to as usize].push(id);
        let v = &mut self.veh[id];
        v.track = to;
        v.s = s;
        if slim {
            let mut l = std::mem::take(&mut self.on[to as usize]);
            l.sort_by(|a, b| self.veh[*b].s.total_cmp(&self.veh[*a].s));
            self.on[to as usize] = l;
        }
    }

    fn change_lanes(&mut self, g: &LaneGraph, t: &Tuning, events: &mut Vec<Event>) {
        let nl = g.lanes.len();
        for l in 0..nl as u32 {
            let lane = &g.lanes[l as usize];
            let mut i = 0;
            while i < self.on[l as usize].len() {
                let id = self.on[l as usize][i];
                i += 1;
                if (self.tick + id.slot() as u32) % 4 != 0 {
                    continue;
                }
                let v = &self.veh[id];
                let rest = lane.len - v.s;
                let need = v.next_link().map_or(0, |n| self.steps_to(l, n, v.class));
                // Boxed in at the line in the wrong lane: go where the lane goes and find another way.
                if (need != 0 || self.next_conn(g, v, l, v.at).is_none()) && v.next_link().is_some() && rest < 4.0 && v.v < 0.5 && v.wait > 5.0 + 9.0 * v.traits.patience {
                    events.push(Event::Lost(id));
                    self.veh[id].wait = 0.0;
                    continue;
                }
                if v.want == 0 {
                    continue;
                }
                let (to, solid) = if v.want > 0 { (lane.left, lane.solid_left) } else { (lane.right, lane.solid_right) };
                if to == NO_IX || rest < solid && !v.siren || v.pass != NO_IX || !g.open[to as usize].has(v.class) && !v.siren && g.open[l as usize].has(v.class) {
                    continue;
                }
                let urgent = need != 0 && need != NEVER && need.signum() == v.want;
                let detail = self.aux.detail[l as usize];
                let s = v.s * g.lanes[to as usize].len / lane.len;
                let list = &self.on[to as usize];
                let k = list.partition_point(|o| self.veh[*o].s >= s);
                let press = if urgent { (1.0 - rest / 80.0).clamp(0.0, 1.0) } else { 0.0 };
                let ok_front = k == 0 || {
                    let o = &self.veh[list[k - 1]];
                    let gap = o.s - o.len - s;
                    gap > t.change_gap_front * (1.0 - 0.4 * press) + (v.v - o.v).max(0.0) * 1.6
                };
                let ok_back = k == list.len() || {
                    let o = &self.veh[list[k]];
                    let gap = s - v.len - o.s;
                    let safe = if detail { t.change_gap_back * (1.0 - 0.7 * press) + (o.v - v.v).max(0.0) * (2.4 - 1.2 * press) + o.v * 0.25 * (1.0 - press) } else { 0.8 };
                    gap > safe
                };
                let clear = !self.aux.lane_blocks.get(&to).is_some_and(|b| b.iter().any(|b| s > b.from - 6.0 && s - v.len < b.to + 1.0));
                if ok_front && ok_back && clear {
                    self.on[l as usize].remove(i - 1);
                    i -= 1;
                    self.on[to as usize].insert(k, id);
                    let shift = (lane.width + g.lanes[to as usize].width) * 0.5;
                    let v = &mut self.veh[id];
                    v.lat -= shift * v.want as f32;
                    v.track = to;
                    v.s = s;
                    v.cool = 4.0;
                    v.want = 0;
                }
            }
        }
    }

    /// Links near the camera, pinned junctions and sirens run in full detail.
    fn choose_detail(&mut self, g: &LaneGraph, net: &Network, t: &Tuning, env: &Env) {
        let nl = g.lanes.len();
        let Some(f) = env.focus else {
            // Headless with no focus: everything uses the simplified level except pinned junctions.
            self.aux.detail.fill(false);
            self.aux.node_detail.fill(false);
            for n in self.pinned.clone().into_iter().filter(|n| net.nodes().contains(*n)) {
                self.detail_node(g, n);
            }
            return;
        };
        let r = t.detail_radius;
        for (i, l) in g.lanes.iter().enumerate() {
            self.aux.detail[i] = l.path.pos(l.len * 0.5).distance(f) < r + l.len * 0.5;
        }
        for (n, j) in g.nodes.iter().enumerate() {
            let Some(j) = j else { continue };
            let near = self.aux.in_lanes[n].iter().any(|l| self.aux.detail[*l as usize]);
            self.aux.node_detail[n] = near;
            for c in &j.conns {
                self.aux.detail[nl + *c as usize] = near;
            }
        }
        for n in self.pinned.clone().into_iter().filter(|n| net.nodes().contains(*n)) {
            self.detail_node(g, n);
        }
    }
    fn detail_node(&mut self, g: &LaneGraph, n: NodeId) {
        self.aux.node_detail[n.slot()] = true;
        for l in self.aux.in_lanes[n.slot()].clone() {
            for k in g.links[g.lanes[l as usize].link as usize].lanes.clone() {
                self.aux.detail[k as usize] = true;
            }
        }
        for c in &g.junction(n).map(|j| j.conns.clone()).unwrap_or_default() {
            self.aux.detail[g.lanes.len() + *c as usize] = true;
        }
    }
    /// Lane changes the driver plans before the next junction, positive left.
    pub fn lane_plan(&self, g: &LaneGraph, v: &Vehicle) -> i8 {
        if (v.track as usize) < g.lanes.len() { self.best_shift(g, v, v.track) } else { 0 }
    }
    pub fn is_detailed(&self, track: u32) -> bool {
        self.aux.detail.get(track as usize).copied().unwrap_or(true)
    }

    /// Traffic ahead of a siren on the same link slows and pulls over.
    fn sirens(&mut self, g: &LaneGraph) {
        let list: Vec<(LinkIx, f32)> = self.veh.values().filter(|v| v.siren && (v.track as usize) < g.lanes.len()).map(|v| (g.lanes[v.track as usize].link, v.s)).collect();
        for v in self.veh.values_mut() {
            v.yielding = !list.is_empty() && !v.siren && (v.track as usize) < g.lanes.len() && list.iter().any(|(l, s)| *l == g.lanes[v.track as usize].link && v.s > *s - 5.0 && v.s < s + 90.0);
        }
    }

    fn measure(&mut self, g: &LaneGraph, span: f32) {
        self.stats.queue.fill(0);
        let mut oldest = vec![0.0f32; g.links.len()];
        for v in self.veh.values().filter(|v| (v.track as usize) < g.lanes.len()) {
            let l = g.lanes[v.track as usize].link as usize;
            if v.v < 1.5 {
                self.stats.queue[l] += 1;
            }
            oldest[l] = oldest[l].max(v.on_link);
        }
        // Counters decay so they read as vehicles an hour over about five minutes.
        let keep = (-span / MEMORY).exp();
        self.stats.conn_flow.iter_mut().chain(&mut self.stats.link_flow).for_each(|f| *f *= keep);
        let half = 0.5f32.powf(span / 600.0);
        for (i, l) in g.links.iter().enumerate() {
            self.stats.delay[i].iter_mut().for_each(|d| *d *= half);
            let free = l.len / l.speed + 1.0;
            let t = &mut self.costs.time[i];
            // Empty roads drift back to free flow; standing traffic is noticed before it clears.
            if oldest[i] == 0.0 {
                *t += (free - *t) * 0.03;
                self.stats.link_speed[i] += (l.speed - self.stats.link_speed[i]) * 0.03;
            } else if oldest[i] > *t * 1.5 {
                *t += (oldest[i] - *t) * 0.2;
                self.stats.link_speed[i] += (l.len / oldest[i] - self.stats.link_speed[i]) * 0.2;
            }
        }
    }
    /// Vehicles an hour.
    pub fn hourly(&self, counter: f32) -> f32 {
        counter * 3600.0 / MEMORY
    }

    /// Takes a vehicle off the carriageway into a bay.
    pub fn pull_in(&mut self, id: VehId) {
        self.leave(id);
        self.veh[id].v = 0.0;
    }
    pub fn pull_out(&mut self, id: VehId, lane: LaneIx, s: f32) -> bool {
        if !self.has_gap(lane, s, self.veh[id].len) {
            return false;
        }
        self.join(id, lane, s);
        true
    }
    /// Finds a new way to the goal from where the vehicle is now. In a lane that cannot reach the
    /// turn it wanted, it follows the lane. False when there is no way.
    pub fn reroute(&mut self, g: &LaneGraph, id: VehId, fuel: f32, follow_lane: bool) -> bool {
        let nl = g.lanes.len() as u32;
        let v = &self.veh[id];
        if v.track == TRACK_NONE {
            return false;
        }
        let p = v.profile(fuel);
        let goal = [v.goal];
        let (keep, starts): (Vec<LinkIx>, Vec<crate::Spot>) = if v.track >= nl {
            let to = g.lanes[g.conns[(v.track - nl) as usize].to as usize].link;
            (vec![v.link()], vec![crate::Spot { link: to, s: 0.0 }])
        } else {
            let here = g.lanes[v.track as usize].link;
            if follow_lane || v.pass != NO_IX {
                let next = |c: &ConnIx| g.lanes[g.conns[*c as usize].to as usize].link;
                let outs: Vec<LinkIx> = if v.pass != NO_IX { vec![next(&v.pass)] } else { g.lanes[v.track as usize].conns.iter().filter(|c| g.open[g.conns[**c as usize].to as usize].has(v.class)).map(next).collect() };
                (vec![here], outs.into_iter().map(|link| crate::Spot { link, s: 0.0 }).collect())
            } else {
                (vec![], vec![crate::Spot { link: here, s: v.s }])
            }
        };
        let Some(r) = self.costs.find(g, &starts, &goal, &p, None) else { return false };
        let v = &mut self.veh[id];
        let mut links = keep;
        links.extend(&r.links);
        if links != v.route.links[v.at as usize..] {
            v.trip.reroutes = v.trip.reroutes.saturating_add(1);
        }
        v.route = crate::Route { links, ..r };
        v.at = 0;
        true
    }
    /// A repeatable fingerprint of the moving state.
    pub fn hash(&self) -> u64 {
        self.veh.iter().fold(self.tick as u64, |h, (k, v)| hash3(h, k.slot() as u64 ^ (v.track as u64) << 32, (v.s.to_bits() as u64) << 32 | v.v.to_bits() as u64))
    }
}

fn node_has_walk(n: &lwr_world::Node) -> bool {
    matches!(&n.control, Control::Signals(p) if p.stages.iter().any(|s| s.walk))
}
