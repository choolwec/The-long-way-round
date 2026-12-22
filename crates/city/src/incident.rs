//! Crashes, breakdowns and their clearance (C37).
use crate::game::ctx;
use crate::*;
use lwr_core::*;
use lwr_people::Place;
use lwr_traffic::{Block, Spot, TRACK_NONE, Task};
use lwr_world::{Control, RoadClass, SiteKind};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Kind {
    Crash,
    Breakdown,
    Spill,
}
impl Kind {
    pub fn name(self) -> &'static str {
        ["Crash", "Breakdown", "Spilled load"][self as usize]
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Incident {
    pub kind: Kind,
    pub pos: Vec2,
    pub seg: SegId,
    pub place: String,
    pub vehicles: Vec<VehId>,
    pub since: f64,
    pub why: String,
    /// Help has been sent, and seconds of work left once it arrives.
    pub sent: bool,
    pub helpers: u8,
    pub work: f32,
    /// Seconds before the first call-out.
    pub delay: f32,
}
/// The permanent record of a crash.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Crash {
    pub when: f64,
    pub pos: Vec2,
    pub node: Option<NodeId>,
    pub why: String,
}

impl Game {
    pub(crate) fn run_incidents(&mut self, dt: f32) {
        self.maybe_crash(dt);
        let ids: Vec<IncidentId> = self.incidents.keys().collect();
        for id in ids {
            let i = &mut self.incidents[id];
            if !i.sent {
                i.delay -= dt;
                if i.delay <= 0.0 {
                    i.sent = true;
                    self.send_help(id);
                }
            } else if i.helpers > 0 {
                i.work -= dt;
                if i.work <= 0.0 {
                    self.clear(id);
                }
            } else if (self.traffic.clock - i.since) * 240.0 > 420.0 {
                // Help cannot get through: police clear it by hand in the end.
                self.clear(id);
            }
        }
    }

    /// Chance follows exposure: kilometres driven, speed, junction type, weather and driver.
    fn maybe_crash(&mut self, dt: f32) {
        let n = self.traffic.flow.count();
        if n == 0 || self.incidents.len() >= 6 || self.now() < LEAD as f64 + 0.4 {
            return;
        }
        let (crash, stop) = (self.tuning.crash_rate, self.tuning.breakdown_rate);
        // Look at a handful of vehicles and scale up, rather than rolling for every one.
        let tries = 24.min(n);
        let ids: Vec<VehId> = (0..tries).filter_map(|_| self.traffic.flow.veh.key_at(self.rng.below(self.traffic.flow.veh.capacity()))).collect();
        for id in ids {
            let v = &self.traffic.flow.veh[id];
            if v.track == TRACK_NONE || !matches!(v.task, Task::Drive | Task::Search | Task::Minibus { .. }) {
                continue;
            }
            let km = v.v * dt / 1000.0 * n as f32 / tries as f32 * self.difficulty.incidents;
            let mut risk = crash * if self.has("safety") { 0.65 } else { 1.0 } * (v.v / 14.0).powi(2) * (0.5 + 1.4 * v.traits.risk);
            risk *= match self.sky.now {
                Weather::Rain => 1.9,
                Weather::Fog => 2.2,
                _ => 1.0,
            };
            let nl = self.graph.lanes.len() as u32;
            let mut why = "driving too fast for the road";
            if v.track >= nl {
                let c = &self.graph.conns[(v.track - nl) as usize];
                let node = self.world.net.node(c.node);
                let ring = self.graph.links[self.graph.lanes[c.from as usize].link as usize].class == RoadClass::Ring;
                let k = c.conflicts.len() as f32;
                risk *= match (&node.control, ring) {
                    (_, true) => 1.0 + k * 0.2,
                    (Control::Signals(_), _) => 1.0 + k * 0.35,
                    (Control::AllWayStop, _) => 1.0 + k * 0.2,
                    _ => 1.0 + k * 0.7,
                };
                if k > 0.0 {
                    why = "misjudging a gap at the junction";
                }
            } else if v.want != 0 {
                risk *= 2.0;
                why = "changing lane at the last moment";
            }
            if self.sky.now == Weather::Rain {
                why = "losing grip in the rain";
            }
            if self.sky.now == Weather::Fog {
                why = "not seeing the traffic ahead in fog";
            }
            if self.rng.chance(risk * km) {
                self.start_incident(id, Kind::Crash, why);
            } else if self.rng.chance(stop * km) {
                let kind = if self.traffic.flow.veh[id].class == VehClass::Lorry && self.rng.chance(0.4) { Kind::Spill } else { Kind::Breakdown };
                self.start_incident(id, kind, if kind == Kind::Spill { "a badly tied load" } else { "engine trouble" });
            }
        }
    }

    pub fn start_incident(&mut self, id: VehId, kind: Kind, why: &str) {
        let f = &self.traffic.flow;
        let v = &f.veh[id];
        let nl = self.graph.lanes.len() as u32;
        let track = v.track;
        let pos = f.pos(&self.graph, v).0.truncate();
        let mut vehicles = vec![id];
        if kind == Kind::Crash {
            // The nearest other vehicle is part of it.
            let other = f.on[track as usize].iter().find(|o| **o != id && (f.veh[**o].s - v.s).abs() < 30.0).copied();
            vehicles.extend(other);
        }
        let node = (track >= nl).then(|| self.graph.conns[(track - nl) as usize].node).or_else(|| {
            let l = &self.graph.links[self.graph.lanes[track as usize].link as usize];
            (l.len - v.s < 30.0).then_some(l.to)
        });
        let lane = if track < nl { track } else { self.graph.conns[(track - nl) as usize].from };
        let seg = self.graph.lanes[lane as usize].seg;
        let place = node.map_or_else(|| self.world.road_name(seg), |n| self.world.node_name(n));
        for v in &vehicles {
            let v = &mut self.traffic.flow.veh[*v];
            v.task = Task::Broken;
            v.cause = DelayCause::Incident;
        }
        let quick = self.has("recovery");
        let work = self.rng.range(14.0, 32.0) * if kind == Kind::Spill { 1.8 } else { 1.0 } * if quick { 0.6 } else { 1.0 };
        let delay = self.rng.range(4.0, 10.0) * if quick { 0.3 } else { 1.0 };
        let i = Incident { kind, pos, seg, place: place.clone(), vehicles, since: self.now(), why: why.into(), sent: false, helpers: 0, work, delay };
        let id = self.incidents.insert(i);
        if kind != Kind::Breakdown && track < nl {
            // Debris across the neighbouring lane too.
            let s = self.traffic.flow.veh[self.incidents[id].vehicles[0]].s;
            let l = &self.graph.lanes[track as usize];
            for x in [l.left, l.right].into_iter().filter(|x| *x != NO_IX).take(1) {
                self.traffic.flow.blocks.push(Block { lane: x, from: (s - 8.0).max(0.0), to: s + 2.0, cause: DelayCause::Incident, source: source_of(id) });
            }
            self.traffic.flow.index_blocks();
        }
        if kind == Kind::Crash {
            self.crashes.push(Crash { when: self.now(), pos, node, why: why.into() });
            self.reputation.add(self.traffic.clock, -0.12, format!("Crash at {place}"));
        }
        self.tell(Topic::Incident, format!("{} at {place}", kind.name()), format!("Caused by {why}. Help is on its way."), Some(pos), false);
    }

    fn send_help(&mut self, id: IncidentId) {
        let i = &self.incidents[id];
        let Some(v) = i.vehicles.iter().find_map(|v| self.traffic.flow.veh.get(*v)) else {
            self.incidents[id].helpers = 1;
            return;
        };
        let nl = self.graph.lanes.len() as u32;
        let to = if v.track == TRACK_NONE {
            None
        } else if v.track < nl {
            Some(Spot { link: self.graph.lanes[v.track as usize].link, s: v.s - v.len })
        } else {
            let from = &self.graph.lanes[self.graph.conns[(v.track - nl) as usize].from as usize];
            Some(Spot { link: from.link, s: from.len - 3.0 })
        };
        let (pos, kind) = (i.pos, i.kind);
        let near = |ok: &dyn Fn(SiteKind) -> bool| {
            self.world.buildings.iter().filter(|(_, b)| b.site.as_ref().is_some_and(|s| ok(s.0))).min_by(|a, b| a.1.obb.c.distance(pos).total_cmp(&b.1.obb.c.distance(pos))).map(|b| Place::Building(b.0))
        };
        let aid = near(&|k| matches!(k, SiteKind::Hospital | SiteKind::FireStation));
        let tow = near(&|k| matches!(k, SiteKind::FireStation | SiteKind::Depot));
        let mut sent = false;
        if let Some(to) = to {
            let seed = self.rng.u64();
            let x = ctx!(self);
            if kind == Kind::Crash
                && let Some(p) = aid
            {
                sent |= self.traffic.dispatch(&x, VehClass::Emergency, p, to, id, seed);
            }
            if let Some(p) = tow {
                sent |= self.traffic.dispatch(&x, VehClass::Recovery, p, to, id, seed ^ 7);
            }
        }
        if !sent {
            self.incidents[id].work += 60.0;
            self.incidents[id].helpers = 1;
        }
    }
    pub(crate) fn help_arrived(&mut self, id: IncidentId) {
        if let Some(i) = self.incidents.get_mut(id) {
            i.helpers += 1;
        }
    }
    pub fn clear(&mut self, id: IncidentId) {
        let Some(i) = self.incidents.remove(id) else { return };
        for v in i.vehicles {
            self.traffic.tow(v, &ctx!(self));
        }
        self.traffic.flow.blocks.retain(|b| b.source != source_of(id));
        self.traffic.flow.index_blocks();
        self.traffic.stand_down(&ctx!(self), id);
    }
    /// After a rebuild some vehicles may have gone.
    pub(crate) fn settle_incidents(&mut self) {
        let gone: Vec<IncidentId> = self.incidents.iter().filter(|(_, i)| !i.vehicles.iter().any(|v| self.traffic.flow.veh.contains(*v))).map(|i| i.0).collect();
        for id in gone {
            self.clear(id);
        }
    }
    pub fn crashes_at(&self, n: NodeId, months: f64) -> usize {
        let p = self.world.net.nodes().get(n).map_or(Vec2::splat(1e9), |n| n.pos);
        self.crashes.iter().filter(|c| self.now() - c.when <= months && (c.node == Some(n) || c.pos.distance(p) < 25.0)).count()
    }
}
fn source_of(id: IncidentId) -> u32 {
    use lwr_core::slab::Key;
    id.slot() as u32
}
