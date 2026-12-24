//! Turning goals into numbers (C45, C46).
use crate::*;
use lwr_core::grid::Aabb;
use lwr_core::slab::Key;
use lwr_core::*;
use lwr_people::Place;
use lwr_traffic::{Profile, Traffic, zone_of};
use lwr_world::{AreaMap, RoadClass};
use serde::{Deserialize, Serialize};

/// Progress towards one goal.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Progress {
    pub text: String,
    /// The number now and the number wanted, ready to show.
    pub now: String,
    pub want: String,
    pub done: bool,
    /// 0 to 1.
    pub share: f32,
}

/// What a goal was measured against when it was set.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Baseline {
    pub values: Vec<f32>,
    pub node: Option<NodeId>,
    /// Name of the marked junction.
    pub node_name: String,
    pub node_pos: Vec2,
    pub month: f64,
}

pub fn class_named(s: &str) -> Option<RoadClass> {
    serde_json::from_value(serde_json::Value::String(s.into())).ok()
}

impl Game {
    /// A named site, gateway or area as a position.
    pub fn find_place(&self, name: &str) -> Option<(Place, Vec2)> {
        if let Some(side) = name.strip_prefix("gateway:") {
            let score = |p: Vec2| match side {
                "north" => p.y,
                "south" => -p.y,
                "east" => p.x,
                _ => -p.x,
            };
            let n = *self.world.gateways.iter().filter(|n| self.world.net.nodes().contains(**n)).max_by(|a, b| score(self.world.net.node(**a).pos).total_cmp(&score(self.world.net.node(**b).pos)))?;
            return Some((Place::Gateway(n), self.world.net.node(n).pos));
        }
        if let Some((id, b)) = self.world.buildings.iter().find(|(_, b)| b.site.as_ref().is_some_and(|s| s.1 == name)) {
            return Some((Place::Building(id), b.obb.c));
        }
        let a = self.world.area_seeds.iter().find(|a| a.name == name)?;
        let c = Vec2::from(a.centre);
        let b = self.world.buildings.iter().min_by(|x, y| x.1.obb.c.distance(c).total_cmp(&y.1.obb.c.distance(c)))?.0;
        Some((Place::Building(b), c))
    }
    /// Centre and radius for a place or area name.
    pub fn circle(&self, name: &str) -> (Vec2, f32) {
        if let Some(a) = self.world.area_seeds.iter().find(|a| a.name == name) {
            return (Vec2::from(a.centre), (a.radius[0] + a.radius[1]) * 0.4);
        }
        (self.find_place(name).map_or(Vec2::ZERO, |p| p.1), 300.0)
    }
    /// Seconds to drive between two places as traffic is now.
    pub fn travel(&self, a: Place, b: Place, lorry: bool) -> Option<f32> {
        let p = Profile { class: if lorry { VehClass::Lorry } else { VehClass::Car }, value_of_time: 120.0, knowledge: 1.0, seed: 1, fuel_per_km: 1.0 };
        let r = self.traffic.flow.costs.find(&self.graph, &Traffic::spots(&self.world, &self.graph, a, true), &Traffic::spots(&self.world, &self.graph, b, false), &p, None)?;
        Some(r.time)
    }
    /// Mean seconds each vehicle loses on the way into a junction.
    pub fn junction_delay(&self, n: NodeId) -> f32 {
        let (mut sum, mut flow) = (0.0, 0.0);
        for (i, l) in self.graph.links.iter().enumerate().filter(|(_, l)| l.to == n) {
            let f = self.traffic.flow.stats.link_flow[i].max(0.05);
            sum += (self.traffic.flow.costs.time[i] - l.len / l.speed - 1.0).max(0.0) * f;
            flow += f;
        }
        if flow > 0.0 { sum / flow } else { 0.0 }
    }
    /// The junction a goal is about, even if it has since been rebuilt as something larger.
    pub(crate) fn site_delay(&self, base: &Baseline) -> f32 {
        if let Some(n) = base.node
            && self.world.net.nodes().get(n).is_some_and(|x| x.group.is_none())
        {
            return self.junction_delay(n);
        }
        // Replaced: add up what a vehicle loses on the way in and inside the new layout.
        let near: Vec<NodeId> = self.world.net.nodes().iter().filter(|(_, x)| x.pos.distance(base.node_pos) < 90.0).map(|x| x.0).collect();
        let (mut lost, mut entering) = (0.0, 0.0);
        for (i, l) in self.graph.links.iter().enumerate().filter(|(_, l)| near.contains(&l.to)) {
            let f = self.traffic.flow.stats.link_flow[i];
            lost += (self.traffic.flow.costs.time[i] - l.len / l.speed - 1.0).max(0.0) * f;
            if !near.contains(&l.from) {
                entering += f;
            }
        }
        lost / f32::max(entering, 0.5)
    }
    /// Journey quality around a circle: trips take this many times their empty-road time.
    pub fn access_ratio(&self, name: &str, freight: bool) -> f32 {
        let (c, r) = self.circle(name);
        let table = if freight { &self.traffic.freight } else { &self.traffic.access };
        let mut zones = vec![zone_of(c)];
        for i in 0..8 {
            let z = zone_of(c + Vec2::from_angle(i as f32 * 0.785) * r * 0.8);
            if !zones.contains(&z) {
                zones.push(z);
            }
        }
        let (mut s, mut w) = (0.0, 0.0);
        for z in zones {
            let a = &table[z];
            let k = a.trips.min(50.0);
            s += a.ratio * k;
            w += k;
        }
        if w > 0.0 { s / w } else { 1.0 }
    }
    pub fn city_ratio(&self) -> f32 {
        let (mut s, mut w) = (0.0, 0.0);
        for a in &self.traffic.access {
            let k = a.trips.min(200.0);
            s += a.ratio * k;
            w += k;
        }
        if w > 0.0 { s / w } else { 1.0 }
    }
    pub fn lorries_near(&self, c: Vec2, r: f32) -> u32 {
        self.traffic.flow.veh.values().filter(|v| v.class == VehClass::Lorry && self.traffic.flow.pos(&self.graph, v).0.truncate().distance(c) < r).count() as u32
    }
    pub fn mean_content(&self, name: &str) -> f32 {
        let (c, r) = self.circle(name);
        let (mut s, mut n) = (0.0, 0.0);
        for (i, v) in self.growth.content.iter().enumerate() {
            if *v > 0.0 && AreaMap::centre(i).distance(c) < r {
                s += v;
                n += 1.0;
            }
        }
        if n > 0.0 { s / n } else { 1.0 }
    }
    pub fn foot_crossings(&self, c: Vec2, r: f32) -> u32 {
        let on_nodes = self.world.net.nodes().values().filter(|n| n.crossing && n.pos.distance(c) < r).count();
        let paths = self.world.net.segs().iter().filter(|(s, x)| self.world.net.road(*s).class == RoadClass::Path && x.curve.at(0.5).distance(c) < r).count();
        (on_nodes + paths) as u32
    }
    pub fn measure_crossings(&self) -> u32 {
        self.water_crossings()
    }
    fn water_crossings(&self) -> u32 {
        self.world.net.segs().values().filter(|s| s.owner == lwr_world::Owner::Player && s.structure != Structure::Ground && s.curve.length() > 12.0).count() as u32
    }
    fn road_km(&self, class: RoadClass) -> f32 {
        self.world.net.segs().iter().filter(|(id, s)| s.owner == lwr_world::Owner::Player && self.world.net.road(*id).class >= class && self.world.net.road(*id).class != RoadClass::Ring).map(|(_, s)| s.curve.length()).sum::<f32>() / 1000.0
    }

    /// Values that swing with the time of day are followed as a running mean over about a month.
    pub(crate) fn swings(g: &Goal) -> bool {
        matches!(g, Goal::Travel { .. } | Goal::Junction { .. } | Goal::LorriesOut { .. })
    }
    /// Hourly: brings the running means up to date.
    pub(crate) fn follow(&mut self) {
        const SHARE: f32 = 1.0 / 20.0;
        let mean = |old: f32, new: f32| if old < 0.0 { new } else { old + (new - old) * SHARE };
        let mut sums = vec![(0.0f32, 0.0f32); self.world.net.nodes().capacity()];
        for (i, l) in self.graph.links.iter().enumerate() {
            let f = self.traffic.flow.stats.link_flow[i].max(0.05);
            let s = &mut sums[l.to.slot()];
            s.0 += (self.traffic.flow.costs.time[i] - l.len / l.speed - 1.0).max(0.0) * f;
            s.1 += f;
        }
        self.extra.node_flow.resize(sums.len(), 0.0);
        for (f, s) in self.extra.node_flow.iter_mut().zip(&sums) {
            *f += (s.1 - *f) * SHARE;
        }
        self.node_delay.resize(sums.len(), -1.0);
        for (d, s) in self.node_delay.iter_mut().zip(sums) {
            *d = if s.1 > 0.0 { mean(*d, s.0 / s.1) } else { -1.0 };
        }
        if let Some(c) = challenges().get(self.story.next) {
            let none = Baseline::default();
            let v: Vec<f32> = c.goals.iter().map(|g| if matches!(g, Goal::Travel { .. }) { self.raw(g, &none) } else { 0.0 }).collect();
            self.story.ahead.resize(v.len(), -1.0);
            self.story.ahead.iter_mut().zip(v).for_each(|(a, b)| *a = mean(*a, b));
        }
        for k in 0..self.story.active.len() {
            let a = &self.story.active[k];
            let v: Vec<f32> = a.goals.iter().map(|g| self.raw(g, &a.base)).collect();
            let a = &mut self.story.active[k];
            a.level.resize(v.len(), -1.0);
            for ((l, v), g) in a.level.iter_mut().zip(v).zip(&a.goals) {
                *l = if Self::swings(g) { mean(*l, v) } else { v };
            }
        }
    }
    /// Mean delay at a junction over about a month.
    pub fn usual_delay(&self, n: NodeId) -> f32 {
        self.node_delay.get(n.slot()).copied().filter(|d| *d >= 0.0).unwrap_or_else(|| self.junction_delay(n))
    }

    pub(crate) fn raw(&self, g: &Goal, base: &Baseline) -> f32 {
        match g {
            Goal::Travel { from, to, lorry, .. } => match (self.find_place(from), self.find_place(to)) {
                (Some(a), Some(b)) => self.travel(a.0, b.0, *lorry).unwrap_or(9999.0),
                _ => 9999.0,
            },
            Goal::Junction { .. } => self.site_delay(base),
            Goal::Access { area, .. } => self.access_ratio(area, false),
            Goal::Freight { area, .. } => self.access_ratio(area, true),
            Goal::City { .. } => self.city_ratio(),
            Goal::LorriesOut { area, .. } => self.lorries_near(self.circle(area).0, 260.0) as f32,
            Goal::Content { area, .. } => self.mean_content(area),
            Goal::Riders { .. } => self.traffic.transit.lines.values().map(|l| l.riders_last.max(l.riders_month)).sum::<u32>() as f32,
            Goal::LineServes { sites } => {
                let at: Vec<Vec2> = sites.iter().filter_map(|s| self.find_place(s)).map(|p| p.1).collect();
                let t = &self.traffic.transit;
                t.lines.values().filter(|l| l.buses > 0).map(|l| at.iter().filter(|p| l.stops.iter().any(|s| t.stops[*s].pos.distance(**p) < 300.0)).count()).max().unwrap_or(0) as f32
            }
            Goal::TollIncome { .. } => self.money.months.iter().take(2).map(|m| m[Item::Tolls as usize].as_f64()).fold(0.0, f64::max) as f32,
            Goal::Crossings { .. } => self.water_crossings() as f32,
            Goal::NewRoad { class, .. } => class_named(class).map_or(0.0, |c| self.road_km(c)),
            Goal::NoCrash { area, .. } => {
                let c = self.circle(area).0;
                let last = self.crashes.iter().filter(|x| x.pos.distance(c) < 400.0).map(|x| x.when).fold(base.month, f64::max);
                (self.now() - last) as f32
            }
            Goal::FootCrossings { area, .. } => self.foot_crossings(self.circle(area).0, 250.0) as f32,
        }
    }
    /// Records where things stand when a brief arrives.
    pub fn baseline(&self, goals: &[Goal], node: Option<NodeId>) -> Baseline {
        let mut b = Baseline { month: self.now(), node, node_name: node.map_or(String::new(), |n| self.world.node_name(n)), node_pos: node.map_or(Vec2::ZERO, |n| self.world.net.node(n).pos), values: vec![] };
        // The running means belong to the next brief of the story, not to requests.
        let ahead = challenges().get(self.story.next).is_some_and(|c| c.goals.iter().zip(goals).any(|(a, b)| a == b));
        b.values = goals
            .iter()
            .enumerate()
            .map(|(i, g)| match (g, node) {
                (Goal::Junction { .. }, Some(n)) => self.usual_delay(n),
                (Goal::Travel { .. }, _) if ahead => self.story.ahead.get(i).copied().filter(|v| *v > 0.0).unwrap_or_else(|| self.raw(g, &b)),
                _ => self.raw(g, &b),
            })
            .collect();
        b
    }
    /// `level` is the running mean, for goals that have one.
    pub fn progress(&self, g: &Goal, i: usize, base: &Baseline, level: Option<f32>) -> Progress {
        let now = level.filter(|l| *l >= 0.0 && Self::swings(g)).unwrap_or_else(|| self.raw(g, base));
        let was = base.values.get(i).copied().unwrap_or(now);
        // Lower is better: share runs from where it began to the target.
        let less = |want: f32| (now <= want, if was > want { ((was - now) / (was - want)).clamp(0.0, 1.0) } else { (want / now.max(1e-3)).min(1.0) });
        let more = |want: f32| (now >= want, (now / want.max(1e-3)).clamp(0.0, 1.0));
        let place = |s: &str| if let Some(d) = s.strip_prefix("gateway:") { format!("the {d}ern edge") } else { s.to_string() };
        let times = |x: f32| format!("{x:.2} times");
        let (text, n, w, (done, share)) = match g {
            Goal::Travel { from, to, cut, lorry } => {
                let want = was * (1.0 - cut);
                (format!("{} from {} to {}", if *lorry { "Lorry journey" } else { "Drive" }, place(from), place(to)), if now > 9000.0 { "no way through".into() } else { text::duration(now) }, format!("{} or less", text::duration(want)), less(want))
            }
            Goal::Junction { cut } => {
                // A junction that already runs this well has nothing left to prove.
                let want = (was * (1.0 - cut)).max(12.0);
                (format!("Average delay at {}", base.node_name), format!("{now:.0} s"), format!("{want:.0} s or less"), less(want))
            }
            Goal::Access { area, ratio } => (format!("Journeys around {area}, against empty roads"), times(now), format!("{ratio:.2} or less"), less(*ratio)),
            Goal::Freight { area, ratio } => (format!("Deliveries around {area}, against empty roads"), times(now), format!("{ratio:.2} or less"), less(*ratio)),
            Goal::City { ratio } => ("Journeys citywide, against empty roads".into(), times(now), format!("{ratio:.2} or less"), less(*ratio)),
            Goal::LorriesOut { area, max } => (format!("Lorries near {area}"), format!("{now:.0}"), format!("{max} or fewer"), less(*max as f32)),
            Goal::Content { area, min } => (format!("Satisfaction in {area}"), format!("{:.0}%", now * 100.0), format!("{:.0}% or more", min * 100.0), more(*min)),
            Goal::Riders { month } => ("Bus riders in a month".into(), format!("{now:.0}"), format!("{month} or more"), more(*month as f32)),
            Goal::LineServes { sites } => (format!("One line stops near {}", sites.join(", ")), format!("{now:.0} of {}", sites.len()), "all of them".into(), more(sites.len() as f32)),
            Goal::TollIncome { month } => ("Toll income in a month".into(), text::money(Money::from_f64(now as f64)), text::money(Money::from_f64(*month)), more(*month as f32)),
            Goal::Crossings { count } => {
                let made = (now - was).max(0.0);
                ("New bridges or tunnels".into(), format!("{made:.0}"), format!("{count} or more"), (made >= *count as f32, (made / *count as f32).min(1.0)))
            }
            Goal::NewRoad { class, km } => {
                let made = (now - was).max(0.0);
                (format!("New {} road", class.to_lowercase()), format!("{made:.1} km"), format!("{km:.1} km or more"), (made >= *km, (made / km).min(1.0)))
            }
            Goal::NoCrash { area, months } => (format!("Months without a crash near {area}"), format!("{now:.1}"), format!("{months}"), more(*months as f32)),
            Goal::FootCrossings { area, count } => (format!("Crossings on foot near {area}"), format!("{now:.0}"), format!("{count} or more"), more(*count as f32)),
        };
        Progress { text, now: n, want: w, done, share: if done { 1.0 } else { share.min(0.99) } }
    }
    /// The worst ordinary junctions, by total time lost.
    pub fn worst_junctions(&self, n: usize) -> Vec<(NodeId, f32)> {
        let mut lost: Vec<f32> = vec![0.0; self.world.net.nodes().capacity()];
        for (i, l) in self.graph.links.iter().enumerate() {
            lost[l.to.slot()] += self.traffic.flow.stats.delay[i].iter().sum::<f32>();
        }
        let mut v: Vec<(NodeId, f32)> = self.world.net.nodes().iter().filter(|(_, x)| x.segs().len() > 2).map(|(k, _)| (k, lost[k.slot()])).filter(|x| x.1 > 1.0).collect();
        v.sort_by(|a, b| b.1.total_cmp(&a.1).then(a.0.cmp(&b.0)));
        v.truncate(n);
        v
    }
    pub fn segs_near(&self, c: Vec2, r: f32) -> Vec<SegId> {
        self.graph.grid.query(&Aabb::around(c, r)).into_iter().filter(|s| self.graph.seg(*s).is_some_and(|q| q.centre.nearest(c).1 < r)).collect()
    }
}
