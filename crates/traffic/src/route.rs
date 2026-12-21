//! Generalised cost and A* route search (C19-C21, C24 charging).
use lwr_core::*;
use lwr_world::{LaneGraph, LinkIx, Network, RoadClass};
use serde::{Deserialize, Serialize};
use std::cell::RefCell;
use std::cmp::Reverse;
use std::collections::BinaryHeap;

/// What the search knows about the network right now. One entry per link.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Costs {
    /// Smoothed seconds to cross the link and get through the junction at its end.
    pub time: Vec<f32>,
    /// Kwacha to use the link, by class.
    pub toll: Vec<[f32; 9]>,
    /// Classes that may use at least one lane now.
    pub open: Vec<ClassMask>,
    /// Charge zones set by the council: centre, radius, kwacha to drive in.
    pub cordons: Vec<(Vec2, f32, f32)>,
    /// Links on which vehicles stop to pay.
    pub booths: Vec<bool>,
}

#[derive(Clone, Copy, Debug)]
pub struct Profile {
    pub class: VehClass,
    /// Kwacha per hour.
    pub value_of_time: f32,
    pub knowledge: f32,
    pub seed: u64,
    pub fuel_per_km: f32,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Route {
    pub links: Vec<LinkIx>,
    /// Kwacha, all told.
    pub cost: f32,
    pub time: f32,
    pub toll: f32,
    pub length: f32,
}

/// A place on a link: distance from its start.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Spot {
    pub link: LinkIx,
    pub s: f32,
}

#[derive(Default)]
struct Scratch {
    stamp: u32,
    seen: Vec<u32>,
    cost: Vec<f32>,
    from: Vec<LinkIx>,
}
thread_local!(static SCRATCH: RefCell<Scratch> = RefCell::default());

#[derive(PartialEq)]
struct F(f32);
impl Eq for F {}
impl PartialOrd for F {
    fn partial_cmp(&self, o: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(o))
    }
}
impl Ord for F {
    fn cmp(&self, o: &Self) -> std::cmp::Ordering {
        self.0.total_cmp(&o.0)
    }
}

/// Seconds a turn adds, before any learnt delay.
pub fn turn_seconds(t: Turn) -> f32 {
    [2.0, 1.0, 4.0, 14.0][t as usize]
}

impl Costs {
    pub fn new(g: &LaneGraph, net: &Network) -> Self {
        let mut c = Self { time: g.links.iter().map(|l| l.len / l.speed + 1.0).collect(), ..Default::default() };
        c.refresh(g, net);
        c
    }
    /// Re-reads tolls and lane restrictions; call when the hour or the network changes.
    pub fn refresh(&mut self, g: &LaneGraph, net: &Network) {
        self.toll = g.links.iter().map(|l| net.seg(l.seg).toll.map_or([0.0; 9], |t| t.price)).collect();
        for (c, r, price) in &self.cordons {
            for (t, l) in self.toll.iter_mut().zip(&g.links) {
                if net.node(l.from).pos.distance(*c) > *r && net.node(l.to).pos.distance(*c) <= *r {
                    VehClass::ALL.iter().filter(|c| !matches!(c, VehClass::Bus | VehClass::Minibus | VehClass::Emergency | VehClass::Recovery)).for_each(|c| t[*c as usize] += price);
                }
            }
        }
        self.booths = g.links.iter().map(|l| net.seg(l.seg).toll.is_some_and(|t| t.booths)).collect();
        self.open = g.links.iter().map(|l| l.lanes.clone().fold(ClassMask::NONE, |m, i| m.or(g.open[i as usize]))).collect();
    }
    /// Kwacha to use a whole link.
    pub fn link(&self, g: &LaneGraph, l: LinkIx, p: &Profile) -> f32 {
        let i = l as usize;
        let k = &g.links[i];
        // Strangers prefer main roads and misjudge times; locals use side streets.
        let side = if k.class <= RoadClass::Rural && k.class != RoadClass::Rural { 1.0 + 0.45 * (1.0 - p.knowledge) } else { 1.0 };
        let guess = 1.0 + (hash2(p.seed, l as u64) % 1000) as f32 / 1000.0 * 0.3 * (1.2 - p.knowledge);
        self.time[i] * side * guess * p.value_of_time / 3600.0 + k.len / 1000.0 * p.fuel_per_km + self.toll[i][p.class as usize]
    }
    pub fn usable(&self, l: LinkIx, c: VehClass) -> bool {
        self.open[l as usize].has(c)
    }

    pub fn find(&self, g: &LaneGraph, starts: &[Spot], goals: &[Spot], p: &Profile, avoid: Option<&dyn Fn(LinkIx) -> f32>) -> Option<Route> {
        let aim = goals.first()?;
        let aim = g.links[aim.link as usize].from;
        let target = g.junction(aim).map(|_| ()).and_then(|_| g.lanes.get(g.links[goals[0].link as usize].lanes.start as usize)).map(|l| l.path.start().truncate())?;
        // Lower bound: straight line at motorway speed.
        let per_m = p.value_of_time / 3600.0 / 34.0 + p.fuel_per_km / 1000.0;
        let h = |l: LinkIx| {
            let lane = &g.lanes[g.links[l as usize].lanes.start as usize];
            (lane.path.end().truncate().distance(target) - 30.0).max(0.0) * per_m
        };
        let scale = |l: LinkIx| avoid.map_or(1.0, |f| f(l));
        SCRATCH.with_borrow_mut(|x| {
            x.seen.resize(g.links.len(), 0);
            x.cost.resize(g.links.len(), 0.0);
            x.from.resize(g.links.len(), NO_IX);
            x.stamp = x.stamp.wrapping_add(1).max(1);
            if x.stamp == 1 {
                x.seen.fill(0);
            }
            let mut heap: BinaryHeap<Reverse<(F, LinkIx, bool)>> = BinaryHeap::new();
            // `cost` holds the price of having left the link; a finish inside a link is a separate entry.
            let mut best: Option<(f32, LinkIx)> = None;
            let part = |goal: &Spot, l: LinkIx| self.link(g, l, p) * scale(l) * (goal.s / g.links[l as usize].len).clamp(0.02, 1.0);
            for s in starts.iter().filter(|s| self.usable(s.link, p.class)) {
                let k = &g.links[s.link as usize];
                let frac = 1.0 - (s.s / k.len).clamp(0.0, 1.0);
                let full = self.link(g, s.link, p) * scale(s.link);
                for goal in goals.iter().filter(|q| q.link == s.link && q.s > s.s + 1.0) {
                    let c = full * (goal.s - s.s) / k.len;
                    if best.is_none_or(|b| c < b.0) {
                        best = Some((c, s.link));
                    }
                }
                let c = full * frac.max(0.05);
                if x.seen[s.link as usize] != x.stamp || c < x.cost[s.link as usize] {
                    x.seen[s.link as usize] = x.stamp;
                    x.cost[s.link as usize] = c;
                    x.from[s.link as usize] = NO_IX;
                    heap.push(Reverse((F(c + h(s.link)), s.link, false)));
                }
            }
            if let Some((c, l)) = best {
                return Some(self.finish(g, vec![l], c, p));
            }
            let mut end: Option<(f32, LinkIx, LinkIx)> = None;
            while let Some(Reverse((F(f), l, _))) = heap.pop() {
                if end.is_some_and(|e| e.0 <= f) {
                    break;
                }
                let c = x.cost[l as usize];
                if f > c + h(l) + 1e-3 {
                    continue;
                }
                for &(n, turn, mask) in &g.links[l as usize].outs {
                    if !mask.has(p.class) || !self.usable(n, p.class) {
                        continue;
                    }
                    let t = turn_seconds(turn) * p.value_of_time / 3600.0;
                    for q in goals.iter().filter(|q| q.link == n) {
                        let total = c + t + part(q, n);
                        if end.is_none_or(|e| total < e.0) {
                            end = Some((total, l, n));
                        }
                    }
                    let nc = c + t + self.link(g, n, p) * scale(n);
                    if x.seen[n as usize] != x.stamp || nc < x.cost[n as usize] - 1e-6 {
                        x.seen[n as usize] = x.stamp;
                        x.cost[n as usize] = nc;
                        x.from[n as usize] = l;
                        heap.push(Reverse((F(nc + h(n)), n, false)));
                    }
                }
            }
            let (total, mut l, last) = end?;
            let mut v = vec![last];
            while l != NO_IX {
                v.push(l);
                l = x.from[l as usize];
                if v.len() > 4000 {
                    return None;
                }
            }
            v.reverse();
            Some(self.finish(g, v, total, p))
        })
    }
    fn finish(&self, g: &LaneGraph, links: Vec<LinkIx>, cost: f32, p: &Profile) -> Route {
        let sum = |f: &dyn Fn(usize) -> f32| links.iter().map(|l| f(*l as usize)).sum::<f32>();
        Route { cost, time: sum(&|i| self.time[i]), toll: sum(&|i| self.toll[i][p.class as usize]), length: sum(&|i| g.links[i].len), links }
    }
    /// The best route plus up to `n` clearly different ones, for the inspector.
    pub fn alternatives(&self, g: &LaneGraph, starts: &[Spot], goals: &[Spot], p: &Profile, n: usize) -> Vec<Route> {
        let mut out: Vec<Route> = Vec::new();
        for _ in 0..n * 2 + 1 {
            let used = |l: LinkIx| 1.0 + out.iter().filter(|r| r.links.contains(&l)).count() as f32 * 0.6;
            let Some(mut r) = self.find(g, starts, goals, p, Some(&used)) else { break };
            let same = |o: &Route| r.links.iter().filter(|l| o.links.contains(l)).count() as f32 / r.links.len() as f32;
            if out.iter().all(|o| same(o) < 0.75) {
                r.cost = r.links.iter().map(|l| self.link(g, *l, p)).sum();
                out.push(r);
            }
            if out.len() > n {
                break;
            }
        }
        out
    }
}
