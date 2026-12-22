//! Bus lines, stops and passengers (C33).
use crate::*;
use lwr_core::*;
use lwr_people::{Place, Purpose, Traits};
use lwr_world::{LaneGraph, Network, RoadClass};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

/// Simulated passengers a bus holds. Each stands for several people, like every simulated resident.
pub const BUS_PLACES: usize = 20;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Waiting {
    pub who: AgentId,
    pub line: LineId,
    pub to: StopId,
    pub since: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Stop {
    pub name: String,
    /// Where the player put it, and the way traffic runs there. The road is looked up again after every change.
    pub pos: Vec2,
    pub dir: Vec2,
    pub seg: SegId,
    pub at: Spot,
    /// The bus leaves the lane to stop.
    pub bay: bool,
    pub waiting: Vec<Waiting>,
    pub boarded: u32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Line {
    pub name: String,
    pub colour: [u8; 3],
    /// Visited in order, then round again.
    pub stops: Vec<StopId>,
    pub buses: u16,
    /// Kwacha.
    pub fare: f32,
    pub running: Vec<VehId>,
    pub last_start: f64,
    /// Seconds for a full round, smoothed.
    pub round: f32,
    pub riders_month: u32,
    pub riders_last: u32,
    pub income: f64,
    /// Seconds between buses at a stop, smoothed.
    pub headway: f32,
    pub trouble: Option<String>,
}

#[derive(Clone, Debug, Default)]
pub struct Layout {
    stops: Vec<(StopId, Stop)>,
    lines: Vec<(LineId, Vec<StopId>, u16)>,
}
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Transit {
    pub stops: Slab<StopId, Stop>,
    pub lines: Slab<LineId, Line>,
    /// Passengers on each bus and where they get off.
    pub aboard: BTreeMap<VehId, Vec<(AgentId, StopId)>>,
    /// Buses standing in a bay, with the moment they are ready to leave.
    pub in_bay: BTreeMap<VehId, (StopId, f64)>,
    /// When each bus last left its first stop.
    pub lap: BTreeMap<VehId, f64>,
    pub depot: Option<Place>,
    /// Drivers are on strike: nothing runs.
    pub strike: bool,
    /// People who were waiting at a stop that has gone, and need another way.
    #[serde(skip)]
    pub stranded: Vec<AgentId>,
}

/// A way to make a journey by bus.
#[derive(Clone, Copy, Debug)]
pub struct Ride {
    pub line: LineId,
    pub from: StopId,
    pub to: StopId,
    /// Seconds, walking and waiting included.
    pub time: f32,
    pub fare: f32,
}

impl Transit {
    pub fn add_stop(&mut self, g: &LaneGraph, net: &Network, name: String, p: Vec2) -> Result<StopId, String> {
        let ok = |s: SegId| !matches!(net.road(s).class, RoadClass::Motorway | RoadClass::Ramp | RoadClass::Ring | RoadClass::Path);
        let (seg, d, _) = g.nearest_seg(p, 30.0, ok).ok_or("There is no suitable road here for a stop.")?;
        let c = &g.seg(seg).unwrap().centre;
        let (q, dir) = (c.pos(d), c.dir(d));
        let left = lwr_core::geom::turn_angle(dir, p - q) >= 0.0;
        // Buses stop on the left of the way they travel.
        let forward = if g.link_of(seg, left).is_some() { left } else { !left };
        let link = g.link_of(seg, forward).ok_or("No traffic runs here.")?;
        if g.links[link as usize].len < 30.0 {
            return Err("This stretch of road is too short for a bus stop.".into());
        }
        let way = if forward { dir } else { -dir };
        let mut s = Stop { name, pos: q + lwr_core::geom::left_of(way) * net.road(seg).half(), dir: way, seg, at: Spot { link, s: 0.0 }, bay: net.road(seg).bus_bays, waiting: vec![], boarded: 0 };
        s.at = place_on(g, seg, forward, d);
        s.at.s = s.at.s.clamp(16.0, (g.links[link as usize].len - 8.0).max(16.0));
        if self.stops.values().any(|o| o.at.link == s.at.link && (o.at.s - s.at.s).abs() < 25.0) {
            return Err("There is already a stop here.".into());
        }
        Ok(self.stops.insert(s))
    }
    pub fn add_line(&mut self, name: String, colour: [u8; 3], stops: Vec<StopId>, buses: u16, fare: f32) -> Result<LineId, String> {
        if stops.len() < 2 {
            return Err("A line needs at least two stops.".into());
        }
        Ok(self.lines.insert(Line { name, colour, stops, buses, fare, running: vec![], last_start: -1e9, round: 600.0, riders_month: 0, riders_last: 0, income: 0.0, headway: 120.0, trouble: None }))
    }
    /// Finds each stop's road again after the network changed. Stops whose road has gone are dropped.
    pub fn attach(&mut self, g: &LaneGraph, net: &Network) -> Vec<String> {
        let mut notes = vec![];
        let ids: Vec<StopId> = self.stops.keys().collect();
        for id in ids {
            let s = &self.stops[id];
            let ok = |x: SegId| g.seg(x).is_some_and(|q| q.links.iter().any(|l| *l != NO_IX && g.links[*l as usize].len > 24.0)) && !matches!(net.road(x).class, RoadClass::Motorway | RoadClass::Ramp | RoadClass::Ring | RoadClass::Path);
            let found = g.nearest_seg(s.pos, 22.0, ok).and_then(|(seg, d, _)| {
                let fwd = g.seg(seg)?.centre.dir(d).dot(s.dir) >= 0.0;
                g.link_of(seg, fwd)?;
                Some((seg, place_on(g, seg, fwd, d)))
            });
            match found {
                Some((seg, mut at)) => {
                    at.s = at.s.clamp(16.0, (g.links[at.link as usize].len - 8.0).max(16.0));
                    let s = &mut self.stops[id];
                    (s.seg, s.at, s.bay) = (seg, at, net.road(seg).bus_bays);
                }
                None => {
                    notes.push(format!("The stop {} was removed with its road.", s.name));
                    self.remove_stop(id);
                }
            }
        }
        notes
    }
    /// Every stop and the order of every line, to be put back with `restore`.
    pub fn layout(&self) -> Layout {
        Layout { stops: self.stops.iter().map(|(i, s)| (i, Stop { waiting: vec![], ..s.clone() })).collect(), lines: self.lines.iter().map(|(i, l)| (i, l.stops.clone(), l.buses)).collect() }
    }
    /// Puts back stops that went with their road, and returns them to lines that have not been changed since.
    pub fn restore(&mut self, was: &Layout) {
        let gone: Vec<StopId> = was.stops.iter().filter(|(i, _)| !self.stops.contains(*i)).map(|x| x.0).collect();
        let mut back = vec![];
        for (i, s) in was.stops.iter().filter(|x| gone.contains(&x.0)) {
            if self.stops.restore(*i, s.clone()) {
                back.push(*i);
            }
        }
        for (i, stops, buses) in &was.lines {
            let Some(l) = self.lines.get_mut(*i) else { continue };
            let left: Vec<StopId> = stops.iter().copied().filter(|s| !gone.contains(s)).collect();
            if left.len() < stops.len() && l.stops == left {
                l.stops = stops.iter().copied().filter(|s| left.contains(s) || back.contains(s)).collect();
                l.buses = l.buses.max(*buses);
            }
        }
    }
    pub fn remove_stop(&mut self, id: StopId) {
        if let Some(s) = self.stops.remove(id) {
            self.stranded.extend(s.waiting.into_iter().map(|w| w.who));
        }
        for l in self.lines.values_mut() {
            l.stops.retain(|s| *s != id);
            if l.stops.len() < 2 {
                l.trouble = Some("The line has fewer than two stops.".into());
            }
        }
    }
    /// Best ride between two points, or None when no line serves both.
    pub fn plan(&self, from: Vec2, to: Vec2, vot: f32) -> Option<Ride> {
        if self.strike {
            return None;
        }
        const WALK: f32 = 550.0;
        let mut best: Option<(f32, Ride)> = None;
        for (id, l) in self.lines.iter().filter(|(_, l)| l.buses > 0 && l.trouble.is_none() && l.stops.len() > 1) {
            let near = |p: Vec2| {
                let mut v: Vec<(usize, f32)> = l.stops.iter().enumerate().map(|(i, s)| (i, self.stops[*s].pos.distance(p))).filter(|x| x.1 < WALK).collect();
                v.sort_by(|a, b| a.1.total_cmp(&b.1));
                v.truncate(3);
                v
            };
            for (i, a) in near(from) {
                for (j, b) in near(to) {
                    let hops = (j + l.stops.len() - i) % l.stops.len();
                    if hops == 0 {
                        continue;
                    }
                    let time = (a + b) * 1.25 / 1.3 + l.headway * 0.5 + l.round * hops as f32 / l.stops.len() as f32;
                    let cost = time * vot / 3600.0 + l.fare;
                    if best.is_none_or(|x| cost < x.0) {
                        best = Some((cost, Ride { line: id, from: l.stops[i], to: l.stops[j], time, fare: l.fare }));
                    }
                }
            }
        }
        best.map(|b| b.1)
    }
}

/// A place on a link from a distance along the whole centre line.
pub fn place_on(g: &LaneGraph, seg: SegId, forward: bool, d: f32) -> Spot {
    let q = g.seg(seg).unwrap();
    let link = q.links[!forward as usize];
    let len = g.links[link as usize].len;
    let s = if forward { d - q.trim[0] } else { q.centre.len() - d - q.trim[1] };
    Spot { link, s: s.clamp(1.0f32.min(len * 0.5), (len - 1.5).max(len * 0.5)) }
}

impl Traffic {
    /// A bus has reached its stop: let people off and on, then set off for the next.
    pub(crate) fn bus_at_stop(&mut self, id: VehId, x: &Ctx) {
        let Task::Bus { line, next } = self.flow.veh[id].task else { return };
        let Some(l) = self.transit.lines.get(line).filter(|l| l.stops.len() > 1) else {
            self.end_bus(id);
            return;
        };
        let stop = l.stops[next as usize % l.stops.len()];
        let mut riders = self.transit.aboard.remove(&id).unwrap_or_default();
        let off: Vec<AgentId> = riders.iter().filter(|r| r.1 == stop).map(|r| r.0).collect();
        riders.retain(|r| r.1 != stop);
        // Their stop is no longer on the line, so they walk from here.
        let walk: Vec<AgentId> = riders.iter().filter(|r| !l.stops.contains(&r.1)).map(|r| r.0).collect();
        riders.retain(|r| l.stops.contains(&r.1));
        // A simulated day passes in minutes of driving, so buses run through the night rather than vanish half-way round.
        let retire = self.transit.strike || l.running.len() > l.buses as usize;
        let mut on = vec![];
        if !retire && let Some(s) = self.transit.stops.get_mut(stop) {
            s.waiting.retain(|w| {
                let take = w.line == line && riders.len() + on.len() < BUS_PLACES;
                if take {
                    on.push((w.who, w.to));
                }
                !take
            });
            s.boarded += on.len() as u32;
        }
        let l = &mut self.transit.lines[line];
        l.riders_month += on.len() as u32;
        l.income += on.len() as f64 * l.fare as f64;
        let n = l.stops.len() as u16;
        let then = (next + 1) % n;
        let to = l.stops[then as usize];
        // Keep buses apart: the first stop is where they wait for their turn.
        let mut hold = 6.0 + 1.6 * (on.len() as f32 + off.len() as f32);
        if next % n == 0 {
            let gap = (self.flow.time - l.last_start) as f32;
            // The very first bus follows no other.
            if l.last_start >= 0.0 {
                l.headway += (gap.min(900.0) - l.headway) * 0.2;
            }
            let want = l.round / l.buses.max(1) as f32 * 0.85;
            hold = hold.max((want - gap).min(40.0));
            l.last_start = self.flow.time + hold as f64;
            if let Some(t) = self.transit.lap.insert(id, self.flow.time)
                && self.flow.time - t > 30.0
            {
                l.round += ((self.flow.time - t) as f32 - l.round) * 0.3;
            }
        }
        riders.extend(on);
        for a in off {
            self.arrive(a, x);
        }
        for a in walk {
            self.wait_then_arrive(a, 180.0);
        }
        if retire {
            self.transit.aboard.insert(id, riders);
            self.end_bus(id);
            return;
        }
        let v = &mut self.flow.veh[id];
        v.load = riders.len() as u16;
        v.task = Task::Bus { line, next: then };
        v.trip.elapsed = 0.0;
        self.transit.aboard.insert(id, riders);
        let (goal, bay) = (self.transit.stops[to].at, self.transit.stops[stop].bay);
        self.flow.veh[id].goal = goal;
        if !self.flow.reroute(x.g, id, x.t.fuel_per_km, false) {
            self.transit.lines[line].trouble = Some(format!("Buses cannot get from {} to {}.", self.transit.stops[stop].name, self.transit.stops[to].name));
            self.end_bus(id);
            return;
        }
        let v = &mut self.flow.veh[id];
        v.v = 0.0;
        if bay {
            self.transit.in_bay.insert(id, (stop, self.flow.time + hold as f64));
            self.flow.pull_in(id);
        } else {
            v.hold = hold;
            v.hold_cause = DelayCause::BusStop;
        }
    }
    pub(crate) fn end_bus(&mut self, id: VehId) {
        // Anyone still aboard walks the rest.
        let left = self.transit.aboard.remove(&id).unwrap_or_default();
        self.transit.in_bay.remove(&id);
        self.transit.lap.remove(&id);
        for (a, _) in left {
            self.wait_then_arrive(a, 180.0);
        }
        for l in self.transit.lines.values_mut() {
            l.running.retain(|b| *b != id);
        }
        self.flow.remove(id);
    }
    /// Starts buses that are due and lets others out of their bays.
    pub(crate) fn run_buses(&mut self, x: &Ctx) {
        for a in std::mem::take(&mut self.transit.stranded) {
            self.schedule(a, self.clock);
        }
        let ready: Vec<(VehId, StopId)> = self.transit.in_bay.iter().filter(|b| b.1.1 <= self.flow.time).map(|(v, b)| (*v, b.0)).collect();
        for (id, stop) in ready {
            let out = self.flow.veh.get(id).map(|v| v.route.links[0]);
            let Some(at) = self.transit.stops.get(stop).map(|s| s.at).filter(|a| Some(a.link) == out) else {
                self.end_bus(id);
                continue;
            };
            let lane = x.g.links[at.link as usize].lanes.start;
            if self.flow.pull_out(id, lane, at.s) {
                self.transit.in_bay.remove(&id);
            } else {
                self.flow.veh[id].trip.delays[DelayCause::Queue as usize] += 1.0;
            }
        }
        if self.transit.strike {
            return;
        }
        let due: Vec<LineId> = self.transit.lines.iter().filter(|(_, l)| l.stops.len() > 1 && l.trouble.is_none() && l.running.len() < l.buses as usize && self.flow.time - l.last_start > (l.round / l.buses as f32).min(90.0) as f64).map(|l| l.0).collect();
        for line in due {
            let l = &self.transit.lines[line];
            let (a, b) = (l.stops[0], l.stops[1]);
            let (from, goal) = (self.transit.stops[a].at, self.transit.stops[b].at);
            let mut r = Rng::new(hash3(self.flow.tick as u64, line_key(line), 9));
            let seed = r.u64();
            let traits = Traits { patience: 0.7, risk: 0.25, knowledge: 0.95, value_of_time: x.t.value_of_time };
            let p = Profile { class: VehClass::Bus, value_of_time: x.t.value_of_time, knowledge: 1.0, seed, fuel_per_km: x.t.fuel_per_km };
            let Some(route) = self.flow.costs.find(x.g, &[from], &[goal], &p, None) else {
                self.transit.lines[line].trouble = Some(format!("Buses cannot get from {} to {}.", self.transit.stops[a].name, self.transit.stops[b].name));
                continue;
            };
            let lane = x.g.links[from.link as usize].lanes.start;
            let depot = self.transit.depot.unwrap_or(Place::Gateway(NodeId::NONE));
            let v = Vehicle { task: Task::Bus { line, next: 0 }, load: 0, ..Vehicle::new(VehClass::Bus, seed, traits, route, (lane, from.s), goal, Trip::new(Driver::Hired(seed), Purpose::Service, depot, depot, x.hour)) };
            if self.flow.has_gap(lane, from.s, v.len) {
                let id = self.flow.insert(v);
                let now = self.flow.time;
                self.transit.lines[line].running.push(id);
                self.transit.lap.insert(id, now);
                self.bus_at_stop(id, x);
            }
        }
    }
    /// The way buses would go round these stops: roads used, metres and seconds, or which stop cannot be reached.
    pub fn round_trip(&self, g: &LaneGraph, stops: &[StopId], t: &Tuning) -> Result<(Vec<lwr_world::LinkIx>, f32, f32), String> {
        let p = Profile { class: VehClass::Bus, value_of_time: t.value_of_time, knowledge: 1.0, seed: 1, fuel_per_km: t.fuel_per_km };
        let (mut all, mut far, mut time) = (vec![], 0.0, 0.0);
        for i in 0..stops.len() {
            let (Some(a), Some(b)) = (self.transit.stops.get(stops[i]), self.transit.stops.get(stops[(i + 1) % stops.len()])) else { continue };
            let r = self.flow.costs.find(g, &[a.at], &[b.at], &p, None).ok_or_else(|| format!("Buses cannot get from {} to {}.", a.name, b.name))?;
            for (k, l) in r.links.iter().enumerate() {
                let len = g.links[*l as usize].len;
                // Part of the first and of the last road only.
                let share = if r.links.len() == 1 { (b.at.s - a.at.s).abs() / len } else if k == 0 { 1.0 - a.at.s / len } else if k + 1 == r.links.len() { b.at.s / len } else { 1.0 };
                far += len * share;
                time += self.flow.costs.time[*l as usize] * share;
            }
            time += 14.0;
            all.extend(r.links.iter().copied());
        }
        Ok((all, far, time))
    }
    /// Clears a line's fault so it is tried again; call after network or line changes.
    pub fn retry_lines(&mut self) {
        for l in self.transit.lines.values_mut() {
            l.trouble = if l.stops.len() < 2 { Some("The line has fewer than two stops.".into()) } else { None };
        }
    }
    pub fn remove_line(&mut self, id: LineId) {
        if let Some(l) = self.transit.lines.remove(id) {
            for b in l.running {
                self.end_bus(b);
            }
        }
        let gone: BTreeSet<LineId> = [id].into();
        let mut stranded = vec![];
        for s in self.transit.stops.values_mut() {
            s.waiting.retain(|w| {
                let out = gone.contains(&w.line);
                if out {
                    stranded.push(w.who);
                }
                !out
            });
        }
        for a in stranded {
            self.schedule(a, self.clock);
        }
    }
}
fn line_key(l: LineId) -> u64 {
    use lwr_core::slab::Key;
    l.slot() as u64
}
