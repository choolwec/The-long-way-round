//! Journeys: who sets out when, how, where they park, and what became of the trip (C17, C22, C23, C34-C36).
use crate::*;
use lwr_core::grid::Aabb;
use lwr_core::slab::Key;
use lwr_core::*;
use lwr_people::{Directory, Leg, PersonId, Place, Purpose, Role, Traits, person, place_pos};
use lwr_world::{AreaMap, LaneGraph, World};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// Side of the square grid of zones used for accessibility.
pub const ZONES: usize = 10;
/// Calendar days per second of drive time.
pub const DAY: f64 = 1.0 / 240.0;

pub fn zone_of(p: Vec2) -> usize {
    let f = |x: f32| ((x + 3000.0) / 600.0).clamp(0.0, ZONES as f32 - 1.0) as usize;
    f(p.y) * ZONES + f(p.x)
}

/// What the simulation reads but does not change.
pub struct Ctx<'a> {
    pub w: &'a World,
    pub g: &'a LaneGraph,
    pub t: &'a Tuning,
    pub dir: &'a Directory,
    pub hour: f32,
    pub weather: Weather,
    pub focus: Option<Vec2>,
}

/// A finished or abandoned journey.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Report {
    pub trip: Trip,
    pub class: VehClass,
    pub mode: Mode,
    /// Gave up before getting there.
    pub failed: bool,
    pub from: Vec2,
    pub to: Vec2,
}

#[derive(Clone, Debug)]
pub enum Note {
    Report(Report),
    Toll { seg: SegId, class: VehClass, price: f32 },
    /// A service vehicle reached its incident.
    OnScene { vehicle: VehId, incident: IncidentId },
}

/// Journey quality around a zone, smoothed over roughly a month.
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize)]
pub struct Access {
    /// Actual time over free-flow time.
    pub ratio: f32,
    /// Mean journey seconds.
    pub time: f32,
    /// Share of trips abandoned.
    pub failed: f32,
    pub trips: f32,
}
impl Access {
    fn add(&mut self, ratio: f32, time: f32, failed: bool) {
        if self.trips == 0.0 {
            (self.ratio, self.time) = (ratio.min(6.0), time);
        }
        self.trips += 1.0;
        let k = (1.0 / self.trips).max(0.02);
        self.ratio += (ratio.min(6.0) - self.ratio) * k;
        self.time += (time - self.time) * k;
        self.failed += (failed as u8 as f32 - self.failed) * k;
    }
}

/// What the city's programmes change about how people travel.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Policy {
    /// Two workers in three start an hour earlier or later.
    pub stagger: bool,
    /// One commute in eight does not happen.
    pub work_at_home: bool,
    pub walk_to_school: bool,
    /// Multiplies bus fares.
    pub fares: f32,
    pub night_freight: bool,
    /// Drivers know more about the queues ahead.
    pub news: bool,
}
impl Default for Policy {
    fn default() -> Self {
        Self { stagger: false, work_at_home: false, walk_to_school: false, fares: 1.0, night_freight: false, news: false }
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Traffic {
    pub flow: Flow,
    pub transit: Transit,
    pub agents: Slab<AgentId, Agent>,
    /// Calendar, in days.
    pub clock: f64,
    due: BTreeMap<(u64, u32), AgentId>,
    seq: u32,
    /// Cars waiting for a gap to join the road, with seconds waited.
    joining: Vec<(Vehicle, Spot, f32)>,
    /// Simulated cars parked per area cell, and the room there is.
    pub parked: Vec<u16>,
    pub spaces: Vec<u16>,
    rng: Option<Rng>,
    /// People still to be drawn for tomorrow.
    draw: f32,
    /// Multiplies the number of journeys: difficulty and growth.
    pub demand: f32,
    pub start_people: u32,
    pub access: Vec<Access>,
    /// Freight journeys, by destination zone.
    pub freight: Vec<Access>,
    /// Journeys by mode this month and last.
    pub modes: [[u32; 5]; 2],
    /// Seconds per metre walked and ridden by minibus, learnt from road speeds.
    pub road_speed: f32,
    pub gave_up: u32,
    #[serde(skip)]
    notes: Vec<Note>,
    /// Set again by the city after loading.
    #[serde(skip)]
    pub policy: Policy,
}

fn key(day: f64) -> u64 {
    (day.max(0.0) * 1e6) as u64
}

impl Traffic {
    pub fn new(w: &World, g: &LaneGraph, t: &Tuning, dir: &Directory, seed: u64) -> Self {
        let mut s = Self { flow: Flow::new(g, &w.net, seed), rng: Some(Rng::new(seed ^ 0x51)), demand: 1.0, start_people: dir.population, access: vec![Access::default(); ZONES * ZONES], freight: vec![Access::default(); ZONES * ZONES], road_speed: 9.0, ..Default::default() };
        s.parked = vec![0; w.areas.cells.len()];
        s.count_spaces(w, g, t, dir);
        s.set_crossings(w, g);
        let x = Ctx { w, g, t, dir, hour: 0.0, weather: Weather::Clear, focus: None };
        let n = s.people_a_day(&x);
        for _ in 0..n as u32 {
            s.draw_someone(&x, 0);
        }
        s
    }
    /// After loading: rebuild what is derived.
    pub fn attach(&mut self, w: &World, g: &LaneGraph) {
        self.flow.attach(g, &w.net);
    }
    fn people_a_day(&self, x: &Ctx) -> f32 {
        x.t.max_vehicles as f32 * x.t.active_share * self.demand * x.dir.population as f32 / self.start_people.max(1) as f32
    }
    /// Residents each simulated person stands for.
    pub fn weight(&self, x: &Ctx) -> f32 {
        x.dir.population as f32 / self.people_a_day(x).max(1.0)
    }

    pub fn count_spaces(&mut self, w: &World, g: &LaneGraph, t: &Tuning, dir: &Directory) {
        let mut room = vec![0.0f32; w.areas.cells.len()];
        for (id, _) in w.net.segs().iter() {
            let Some(q) = g.seg(id) else { continue };
            let n = lwr_world::graph::parking_spaces(&w.net, id, q.centre.len());
            room[AreaMap::index(q.centre.pos(q.centre.len() * 0.5))] += n as f32;
        }
        for b in w.buildings.values() {
            // Off-street: driveways, yards and car parks.
            room[b.cell as usize] += b.homes as f32 * 1.1 + b.jobs as f32 * 0.42 + b.visits as f32 * 0.12;
        }
        // The simulated residents are a sample, so they get the same sample of the spaces.
        let share = t.max_vehicles as f32 * t.active_share * self.demand / dir.population.max(1) as f32 * 1.35;
        self.spaces = room.iter().map(|r| (r * share).round() as u16 + 1).collect();
    }
    /// People crossing depend on what stands near each crossing.
    pub fn set_crossings(&mut self, w: &World, g: &LaneGraph) {
        let _ = g;
        for (n, c) in &mut self.flow.crossings {
            let p = w.net.node(*n).pos;
            let near: f32 = w.grid.query(&Aabb::around(p, 90.0)).into_iter().filter_map(|b| w.buildings.get(b)).map(|b| b.visits as f32 + b.jobs as f32 * 0.5 + b.homes as f32).sum();
            c.rate = (near / 9000.0).clamp(0.01, 0.22);
        }
    }

    // ------------------------------------------------------------------ agents
    pub(crate) fn schedule(&mut self, a: AgentId, day: f64) {
        self.seq = self.seq.wrapping_add(1);
        self.due.insert((key(day), self.seq), a);
    }
    pub fn add_agent(&mut self, a: Agent, day: i64) -> AgentId {
        let first = day as f64 + a.legs.first().map_or(0.0, |l| l.hour as f64 / 24.0);
        let id = self.agents.insert(a);
        self.schedule(id, first.max(self.clock));
        id
    }
    fn draw_someone(&mut self, x: &Ctx, day: i64) {
        let mut r = self.rng.take().unwrap();
        let freight = x.t.freight_share;
        let through = x.t.through_share;
        let u = r.f32();
        if u < freight {
            if let Some((class, mut legs)) = x.dir.freight(x.w, &mut r, &x.w.gateways) {
                if self.policy.night_freight && r.chance(0.55) {
                    let by = r.range(0.3, 3.2) - legs[0].hour;
                    legs.iter_mut().for_each(|l| l.hour += by);
                }
                let traits = lwr_people::traits(&mut r, 1, 42.0, 0.7);
                let driver = Driver::Hired(r.u64());
                self.add_agent(Agent { driver, class, may_drive: true, rider: false, traits, legs, next: 0, mode: Mode::Car, vehicle: None, parked: None }, day);
            }
        } else if u < freight + through && x.w.gateways.len() > 1 {
            let a = *r.pick(&x.w.gateways);
            let b = *r.pick(&x.w.gateways);
            if a != b {
                let class = [VehClass::Car, VehClass::Lorry, VehClass::Bus, VehClass::Van][r.weighted(&[0.62, 0.24, 0.02, 0.12])];
                let traits = lwr_people::traits(&mut r, 1, 40.0, 0.15);
                let hour = if r.chance(0.7) { r.range(6.0, 20.0) } else { r.range(0.0, 24.0) };
                let legs = vec![Leg { purpose: if class == VehClass::Bus { Purpose::Service } else { Purpose::Through }, from: Place::Gateway(a), to: Place::Gateway(b), hour }];
                let driver = Driver::Hired(r.u64());
                self.add_agent(Agent { driver, class, may_drive: true, rider: false, traits, legs, next: 0, mode: Mode::Car, vehicle: None, parked: None }, day);
            }
        } else if let Some(id) = x.dir.random_person(x.w, &mut r) {
            self.rng = Some(r);
            self.add_person(x, id, day);
            return;
        }
        self.rng = Some(r);
    }
    /// Gives one resident their ordinary day.
    pub fn add_person(&mut self, x: &Ctx, id: PersonId, day: i64) -> Option<AgentId> {
        self.add_person_to(x, id, day, None)
    }
    /// The same for someone whose place of work is already known.
    pub fn add_person_to(&mut self, x: &Ctx, id: PersonId, day: i64, work: Option<Place>) -> Option<AgentId> {
        let p = person(x.w, id);
        let mut legs = x.dir.plan(x.w, &p, day);
        if let Some(w) = work
            && let Some(i) = legs.iter().position(|l| matches!(l.purpose, Purpose::Work | Purpose::School))
        {
            legs[i].to = w;
            if let Some(l) = legs.get_mut(i + 1) {
                l.from = w;
            }
        }
        self.apply_policy(&mut legs, id, day);
        if legs.is_empty() {
            return None;
        }
        // One car goes to whoever needs it first; the household's own rule.
        let own = p.licence && p.role != Role::Student && (p.household.cars as u16 > id.slot % 4 || p.household.motorbike && id.slot % 4 == 0);
        let class = if p.household.cars > 0 { VehClass::Car } else { VehClass::Motorbike };
        Some(self.add_agent(Agent { driver: Driver::Resident(id), class, may_drive: own, rider: false, traits: p.traits, legs, next: 0, mode: Mode::Walk, vehicle: None, parked: None }, day))
    }
    fn apply_policy(&self, legs: &mut Vec<Leg>, id: PersonId, day: i64) {
        let who = hash2(id.home.slot() as u64, id.slot as u64);
        if self.policy.walk_to_school && legs.len() > 1 && legs[0].purpose == Purpose::DropOff && who % 10 < 7 {
            legs[1].from = legs[0].from;
            legs.remove(0);
        }
        if legs.first().is_none_or(|l| l.purpose != Purpose::Work) {
            return;
        }
        if self.policy.work_at_home && hash2(who, day as u64) % 8 == 0 {
            legs.clear();
            return;
        }
        if self.policy.stagger {
            let by = [-1.1, 0.0, 1.1][(who >> 8) as usize % 3];
            legs.iter_mut().for_each(|l| l.hour = (l.hour + by).clamp(0.0, 23.9));
        }
    }
    /// Drivers are drawn from the whole city, but a bus line fills up from the streets it serves.
    /// Looks at one more resident and keeps them only if they would take the bus.
    fn draw_rider(&mut self, x: &Ctx, day: i64) {
        let mut r = self.rng.take().unwrap();
        let id = x.dir.random_person(x.w, &mut r);
        let choice = r.f32();
        self.rng = Some(r);
        let Some(id) = id else { return };
        let p = person(x.w, id);
        let home = place_pos(x.w, Place::Building(id.home));
        if !self.transit.stops.values().any(|s| s.pos.distance(home) < 550.0) {
            return;
        }
        let legs = x.dir.plan(x.w, &p, day);
        let Some(first) = legs.first() else { return };
        let a = Agent { driver: Driver::Resident(id), class: VehClass::Car, may_drive: p.licence && p.household.cars as u16 > id.slot % 4, rider: true, traits: p.traits, next: 0, mode: Mode::Bus, vehicle: None, parked: None, legs: vec![] };
        let to = place_pos(x.w, first.to);
        let w = Self::weights(&self.options(&a, home, to, x.weather));
        let sum: f32 = w.iter().map(|o| o.1).sum();
        if w.iter().any(|o| o.0 == Mode::Bus && o.1 / sum > choice) {
            self.add_agent(Agent { legs, ..a }, day);
        }
    }
    fn weights(o: &[(Mode, f32, f32)]) -> Vec<(Mode, f32)> {
        let least = o.iter().map(|o| o.2).fold(f32::MAX, f32::min);
        o.iter().map(|o| (o.0, (-(o.2 - least) / (1.5 + least * 0.12)).exp())).collect()
    }
    /// The present leg is over; plan the next or go off duty.
    pub(crate) fn arrive(&mut self, id: AgentId, x: &Ctx) {
        let _ = x;
        let Some(a) = self.agents.get_mut(id) else { return };
        a.vehicle = None;
        a.next += 1;
        let Some(leg) = a.legs.get(a.next as usize) else {
            self.finish(id);
            return;
        };
        // Times are hours of the plan's own day; a late arrival simply pushes the rest back.
        let day = (self.clock - 0.25).floor();
        let planned = day + leg.hour as f64 / 24.0;
        let at = planned.max(self.clock + 5.0 * DAY);
        self.schedule(id, if at > self.clock + 0.9 { self.clock + 10.0 * DAY } else { at });
    }
    fn finish(&mut self, id: AgentId) {
        if let Some(a) = self.agents.remove(id)
            && let Some(c) = a.parked
        {
            self.parked[c as usize] = self.parked[c as usize].saturating_sub(1);
        }
    }

    // ------------------------------------------------------------------ places on the road
    /// Where a vehicle joins or leaves the road for a place: one spot per usable side.
    pub fn spots(w: &World, g: &LaneGraph, p: Place, leaving: bool) -> Vec<Spot> {
        match p {
            Place::Gateway(n) => {
                let Some(node) = w.net.nodes().get(n) else { return vec![] };
                node.segs()
                    .iter()
                    .filter_map(|s| {
                        let fwd = (w.net.seg(*s).a == n) == leaving;
                        let l = g.link_of(*s, fwd)?;
                        Some(Spot { link: l, s: if leaving { 14.0f32.min(g.links[l as usize].len * 0.5) } else { g.links[l as usize].len - 2.0 } })
                    })
                    .collect()
            }
            Place::Building(b) => {
                let Some(b) = w.buildings.get(b) else { return vec![] };
                let Some(q) = g.seg(b.seg) else { return vec![] };
                let near = b.left;
                let one_side = w.net.road(b.seg).has_median();
                let mut v: Vec<Spot> = [near, !near].into_iter().enumerate().filter(|(i, f)| g.link_of(b.seg, *f).is_some() && (*i == 0 || !one_side || g.link_of(b.seg, near).is_none())).map(|(_, f)| place_on(g, b.seg, f, b.t * q.centre.len())).collect();
                v.dedup();
                v
            }
        }
    }

    /// Straight-line guess of seconds by road.
    fn guess(&self, d: f32) -> f32 {
        d * 1.35 / self.road_speed + 20.0
    }

    /// Weighs up the ways to make a journey. Kwacha, money and time together.
    pub fn options(&self, a: &Agent, from: Vec2, to: Vec2, weather: Weather) -> Vec<(Mode, f32, f32)> {
        let d = from.distance(to);
        let per_s = a.traits.value_of_time / 3600.0;
        let ride = self.guess(d);
        let wet = if weather == Weather::Rain { 1.5 } else { 1.0 };
        let mut v = vec![];
        let walk = d * 1.25 / 1.3;
        if d < 2600.0 {
            // The clock runs fast, so a long walk is felt more than its seconds suggest.
            v.push((Mode::Walk, walk, walk * per_s * 1.6 * wet));
        }
        if a.may_drive {
            v.push((Mode::Car, ride, ride * per_s + d * 1.35 / 1000.0 * 3.0 + 1.5));
        }
        if let Some(r) = self.transit.plan(from, to, a.traits.value_of_time) {
            v.push((Mode::Bus, r.time, r.time * per_s + r.fare * self.policy.fares));
        }
        let mini = ride * 1.2 + 75.0;
        v.push((Mode::Minibus, mini, mini * per_s * 1.3 + 9.0 + d / 1000.0 * 2.0));
        let taxi = ride + 40.0;
        v.push((Mode::Taxi, taxi, taxi * per_s + 28.0 + d / 1000.0 * 11.0));
        v
    }

    fn set_out(&mut self, id: AgentId, x: &Ctx) {
        let Some(a) = self.agents.get(id) else { return };
        let Some(leg) = a.legs.get(a.next as usize).copied() else {
            self.finish(id);
            return;
        };
        let (from, to) = (place_pos(x.w, leg.from), place_pos(x.w, leg.to));
        let hired = matches!(a.driver, Driver::Hired(_));
        let gone = |p: Place| matches!(p, Place::Building(b) if !x.w.buildings.contains(b));
        if gone(leg.to) || gone(leg.from) {
            self.arrive(id, x);
            return;
        }
        // A car taken out must come home; otherwise choose afresh.
        let mode = if a.rider {
            Mode::Bus
        } else if hired {
            Mode::Car
        } else if a.next > 0 && a.mode == Mode::Car {
            Mode::Car
        } else {
            let opts = self.options(a, from, to, x.weather);
            let opts: Vec<_> = opts.into_iter().filter(|o| a.next == 0 || o.0 != Mode::Car).collect();
            let w: Vec<f32> = Self::weights(&opts).iter().map(|o| o.1).collect();
            opts[self.rng.as_mut().unwrap().weighted(&w)].0
        };
        self.agents[id].mode = mode;
        if !hired {
            self.modes[0][mode as usize] += 1;
        }
        let d = from.distance(to);
        match mode {
            Mode::Walk => self.wait_then_arrive(id, d * 1.25 / 1.3),
            Mode::Minibus => {
                // One minibus carries several passengers; every eighth brings a vehicle of its own onto the road.
                let t = self.guess(d) * 1.2 + 75.0;
                let r = self.rng.as_mut().unwrap();
                if r.chance(0.13) {
                    let seed = r.u64();
                    let traits = Traits { patience: 0.2, risk: 0.85, knowledge: 0.95, value_of_time: x.t.value_of_time };
                    let trip = Trip::new(Driver::Hired(seed), Purpose::Service, leg.from, leg.to, x.hour);
                    self.launch(x, VehClass::Minibus, seed, traits, trip, Task::Minibus { next_stop: 90.0 }, None);
                }
                self.wait_then_arrive(id, t);
            }
            Mode::Taxi => {
                let r = self.rng.as_mut().unwrap();
                let seed = r.u64();
                let traits = lwr_people::traits(r, 1, 38.0, 0.85);
                let mut trip = Trip::new(Driver::Hired(seed), leg.purpose, leg.from, leg.to, x.hour);
                trip.agent = Some(id);
                if !self.launch(x, VehClass::Taxi, seed, traits, trip, Task::Drive, Some(id)) {
                    self.wait_then_arrive(id, 60.0);
                }
            }
            Mode::Bus => {
                let vot = self.agents[id].traits.value_of_time;
                match self.transit.plan(from, to, vot) {
                    Some(r) => self.transit.stops[r.from].waiting.push(Waiting { who: id, line: r.line, to: r.to, since: self.flow.time }),
                    None => self.wait_then_arrive(id, self.guess(d) * 1.6),
                }
            }
            Mode::Car => {
                let a = &self.agents[id];
                let (class, traits, driver) = (a.class, a.traits, a.driver);
                let seed = match driver {
                    Driver::Resident(p) => hash3(x.w.seed, p.home.slot() as u64, p.slot as u64 / 4),
                    Driver::Hired(s) => s,
                };
                let mut trip = Trip::new(driver, leg.purpose, leg.from, leg.to, x.hour);
                trip.agent = Some(id);
                if let Some(c) = self.agents[id].parked.take() {
                    self.parked[c as usize] = self.parked[c as usize].saturating_sub(1);
                }
                if !self.launch(x, class, seed, traits, trip, Task::Drive, Some(id)) {
                    // No way through by road.
                    let trip = Trip { agent: Some(id), ..Trip::new(driver, leg.purpose, leg.from, leg.to, x.hour) };
                    self.record(x, trip, class, true);
                    self.arrive(id, x);
                }
            }
        }
    }
    pub(crate) fn wait_then_arrive(&mut self, id: AgentId, secs: f32) {
        // Arrival is handled when the time comes; mark the leg as under way by moving on now.
        let Some(a) = self.agents.get_mut(id) else { return };
        a.next += 1;
        let then = self.clock + secs as f64 * DAY;
        match a.legs.get(a.next as usize) {
            Some(l) => {
                let at = (self.clock - 0.25).floor() + l.hour as f64 / 24.0;
                let at = if at > self.clock + 0.9 { then } else { at.max(then) };
                self.schedule(id, at);
            }
            None => self.schedule(id, then),
        }
    }

    /// Puts a vehicle in line to join the road. False when no route exists or the road network is full.
    #[allow(clippy::too_many_arguments)]
    pub fn launch(&mut self, x: &Ctx, class: VehClass, seed: u64, mut traits: Traits, mut trip: Trip, task: Task, agent: Option<AgentId>) -> bool {
        if self.flow.count() + self.joining.len() >= x.t.max_vehicles as usize && !matches!(task, Task::Respond { .. }) {
            self.flow.stats.crowded_out += 1;
            return false;
        }
        if self.policy.news {
            traits.knowledge = 0.5 + traits.knowledge * 0.5;
        }
        let starts = Self::spots(x.w, x.g, trip.from, true);
        let goals = Self::spots(x.w, x.g, trip.to, false);
        let p = Profile { class, value_of_time: traits.value_of_time, knowledge: traits.knowledge, seed, fuel_per_km: x.t.fuel_per_km };
        let Some(route) = self.flow.costs.find(x.g, &starts, &goals, &p, None) else {
            self.flow.stats.failed += 1;
            return false;
        };
        let start = *starts.iter().find(|s| s.link == route.links[0]).unwrap();
        let goal = *goals.iter().find(|s| Some(&s.link) == route.links.last()).unwrap();
        trip.free_time = route.links.iter().map(|l| x.g.links[*l as usize].len / x.g.links[*l as usize].speed + 2.0).sum::<f32>();
        trip.agent = agent;
        let mut v = Vehicle::new(class, seed, traits, route, (TRACK_NONE, start.s), goal, trip);
        v.task = task;
        v.siren = matches!(task, Task::Respond { .. }) && class == VehClass::Emergency;
        self.flow.stats.started += 1;
        self.joining.push((v, start, 0.0));
        true
    }
    fn join_road(&mut self, x: &Ctx, dt: f32) {
        let list = std::mem::take(&mut self.joining);
        for (mut v, at, mut waited) in list {
            let lanes = x.g.links[at.link as usize].lanes.clone();
            // Out of a gateway, spread over the lanes; out of a drive, take the kerb lane.
            let gate = matches!(v.trip.from, Place::Gateway(_));
            let lane = lanes.clone().map(|l| if gate { lanes.start + (l - lanes.start + v.seed as u32 % lanes.len() as u32) % lanes.len() as u32 } else { l }).find(|l| x.g.open[*l as usize].has(v.class)).unwrap_or(lanes.start);
            let s = at.s.max(if gate { v.len + 1.0 } else { 1.0 }).min(x.g.lanes[lane as usize].len - 0.5);
            if self.flow.has_gap(lane, s, v.len) {
                (v.track, v.s) = (lane, s);
                v.v = if gate { x.g.lanes[lane as usize].speed * 0.5 } else { 1.0 };
                v.trip.delays[DelayCause::Queue as usize] += waited;
                v.trip.elapsed += waited;
                let agent = v.trip.agent;
                let id = self.flow.insert(v);
                if let Some(a) = agent.and_then(|a| self.agents.get_mut(a)) {
                    a.vehicle = Some(id);
                }
            } else {
                waited += dt;
                if waited > 150.0 {
                    let (agent, class) = (v.trip.agent, v.class);
                    self.record(x, v.trip, class, true);
                    self.flow.stats.failed += 1;
                    if let Some(a) = agent {
                        self.arrive(a, x);
                    }
                } else {
                    self.joining.push((v, at, waited));
                }
            }
        }
    }
    pub fn joining(&self) -> usize {
        self.joining.len()
    }

    fn record(&mut self, x: &Ctx, trip: Trip, class: VehClass, failed: bool) {
        let (from, to) = (place_pos(x.w, trip.from), place_pos(x.w, trip.to));
        let time = trip.elapsed.max(1.0);
        let ratio = if failed { 5.0 } else { time / trip.free_time.max(10.0) };
        if trip.purpose == Purpose::Delivery {
            self.freight[zone_of(to)].add(ratio, time, failed);
            self.freight[zone_of(from)].add(ratio, time, failed);
        } else if !matches!(trip.purpose, Purpose::Through | Purpose::Service | Purpose::Emergency | Purpose::Recovery) {
            self.access[zone_of(from)].add(ratio, time, failed);
            self.access[zone_of(to)].add(ratio, time, failed);
        }
        if !failed && trip.distance > 200.0 {
            self.road_speed += (trip.distance / time - self.road_speed).clamp(-4.0, 4.0) * 0.01;
        }
        let mode = match class {
            VehClass::Bus => Mode::Bus,
            VehClass::Minibus => Mode::Minibus,
            VehClass::Taxi => Mode::Taxi,
            _ => Mode::Car,
        };
        self.notes.push(Note::Report(Report { trip, class, mode, failed, from, to }));
    }

    /// Sends a service vehicle to an incident.
    pub fn dispatch(&mut self, x: &Ctx, class: VehClass, from: Place, to: Spot, incident: IncidentId, seed: u64) -> bool {
        let starts = Self::spots(x.w, x.g, from, true);
        let traits = Traits { patience: 0.1, risk: 0.8, knowledge: 1.0, value_of_time: 600.0 };
        let p = Profile { class, value_of_time: 600.0, knowledge: 1.0, seed, fuel_per_km: 0.0 };
        let goal = Spot { link: to.link, s: (to.s - 4.0).max(1.0) };
        let Some(route) = self.flow.costs.find(x.g, &starts, &[goal], &p, None) else { return false };
        let start = *starts.iter().find(|s| s.link == route.links[0]).unwrap();
        let purpose = if class == VehClass::Emergency { Purpose::Emergency } else { Purpose::Recovery };
        let mut v = Vehicle::new(class, seed, traits, route, (TRACK_NONE, start.s), goal, Trip::new(Driver::Hired(seed), purpose, from, from, x.hour));
        v.task = Task::Respond { incident };
        v.siren = class == VehClass::Emergency;
        self.joining.push((v, start, 0.0));
        true
    }
    /// The scene is clear: service vehicles drive back.
    pub fn stand_down(&mut self, x: &Ctx, incident: IncidentId) {
        let ids: Vec<VehId> = self.flow.veh.iter().filter(|(_, v)| matches!(v.task, Task::OnScene { incident: i } | Task::Respond { incident: i } if i == incident)).map(|v| v.0).collect();
        for id in ids {
            let v = &mut self.flow.veh[id];
            v.siren = false;
            v.task = Task::Drive;
            let home = Self::spots(x.w, x.g, v.trip.to, false);
            let ok = home.first().is_some_and(|h| {
                self.flow.veh[id].goal = *h;
                self.flow.reroute(x.g, id, 0.0, false)
            });
            if !ok {
                self.flow.remove(id);
            }
        }
        self.joining.retain(|j| !matches!(j.0.task, Task::Respond { incident: i } if i == incident));
    }

    // ------------------------------------------------------------------ the step
    /// One step of drive time.
    pub fn step(&mut self, x: &Ctx) -> Vec<Note> {
        let dt = x.t.dt;
        let before = self.clock;
        self.clock += dt as f64 * DAY;
        // Tomorrow's people are drawn little by little through today.
        self.draw += self.people_a_day(x) * dt * DAY as f32;
        while self.draw >= 1.0 {
            self.draw -= 1.0;
            let day = self.clock.floor() as i64 + 1;
            self.draw_someone(x, day);
            if self.transit.lines.values().any(|l| l.buses > 0) {
                (0..12).for_each(|_| self.draw_rider(x, day));
            }
        }
        if self.clock.floor() > before.floor() {
            self.modes = [[0; 5], self.modes[0]];
            for l in self.transit.lines.values_mut() {
                l.riders_last = std::mem::take(&mut l.riders_month);
            }
        }
        let now = key(self.clock);
        for _ in 0..x.t.route_budget {
            let Some((&k, &a)) = self.due.first_key_value() else { break };
            if k.0 > now {
                break;
            }
            self.due.remove(&k);
            self.set_out(a, x);
        }
        let tick = self.flow.tick;
        if tick.is_multiple_of(5) {
            self.join_road(x, 5.0 * dt);
            self.run_buses(x);
        }
        let env = Env { hour: x.hour, weather: x.weather, focus: x.focus };
        for e in self.flow.step(x.g, &x.w.net, x.t, &env) {
            match e {
                Event::Arrived(id) => self.arrived(id, x),
                Event::Lost(id) => {
                    if let Some(v) = self.flow.veh.get_mut(id) {
                        v.trip.missed_turns = v.trip.missed_turns.saturating_add(1);
                        if !self.flow.reroute(x.g, id, x.t.fuel_per_km, true) {
                            self.abandon(id, x);
                        }
                    }
                }
                Event::Reroute(id) => {
                    self.flow.reroute(x.g, id, x.t.fuel_per_km, false);
                }
                Event::Toll { seg, class, price } => self.notes.push(Note::Toll { seg, class, price }),
            }
        }
        if tick.is_multiple_of(10) {
            self.rethink(x);
        }
        std::mem::take(&mut self.notes)
    }

    fn arrived(&mut self, id: VehId, x: &Ctx) {
        let Some(v) = self.flow.veh.get(id) else { return };
        match v.task {
            Task::Bus { .. } => self.bus_at_stop(id, x),
            Task::Respond { incident } => {
                let v = &mut self.flow.veh[id];
                v.task = Task::OnScene { incident };
                v.v = 0.0;
                self.notes.push(Note::OnScene { vehicle: id, incident });
            }
            Task::OnScene { .. } | Task::Broken => {}
            Task::Drive | Task::Search | Task::Minibus { .. } => {
                let parks = matches!(v.class, VehClass::Car | VehClass::Motorbike | VehClass::Van) && matches!(v.trip.to, Place::Building(_));
                if parks {
                    let cell = AreaMap::index(self.flow.pos(x.g, v).0.truncate());
                    let full = self.parked[cell] >= self.spaces[cell] && v.class != VehClass::Motorbike;
                    if full && v.search < x.t.park_search_tries && self.look_further(id, cell, x) {
                        return;
                    }
                    self.parked[cell] += 1;
                    let agent = self.flow.veh[id].trip.agent;
                    match agent.and_then(|a| self.agents.get_mut(a)) {
                        Some(a) => a.parked = Some(cell as u32),
                        None => self.parked[cell] -= 1,
                    }
                }
                self.complete(id, x);
            }
        }
    }
    fn complete(&mut self, id: VehId, x: &Ctx) {
        let Some(v) = self.flow.remove(id) else { return };
        self.flow.stats.arrived += 1;
        let (agent, class) = (v.trip.agent, v.class);
        self.record(x, v.trip, class, false);
        if let Some(a) = agent {
            self.arrive(a, x);
        }
    }
    /// Drives on to a nearby street in the hope of a space.
    fn look_further(&mut self, id: VehId, cell: usize, x: &Ctx) -> bool {
        let tries = self.flow.veh[id].search;
        let mut r = Rng::new(hash2(self.flow.veh[id].seed, tries as u64));
        let options: Vec<usize> = AreaMap::neighbours(cell).filter(|c| self.parked[*c] < self.spaces[*c]).collect();
        let near: Vec<usize> = if options.is_empty() { AreaMap::neighbours(cell).collect() } else { options };
        for _ in 0..4 {
            let c = AreaMap::centre(*r.pick(&near));
            let Some((seg, d, _)) = x.g.nearest_seg(c, 60.0, |s| matches!(x.w.net.road(s).class, lwr_world::RoadClass::Local | lwr_world::RoadClass::Collector)) else { continue };
            let Some(fwd) = [true, false].into_iter().find(|f| x.g.link_of(seg, *f).is_some()) else { continue };
            let goal = place_on(x.g, seg, fwd, d);
            let old = self.flow.veh[id].goal;
            self.flow.veh[id].goal = goal;
            if self.flow.reroute(x.g, id, x.t.fuel_per_km, false) {
                let v = &mut self.flow.veh[id];
                v.task = Task::Search;
                v.search += 1;
                let far: f32 = v.route.links.iter().map(|l| self.flow.costs.time[*l as usize]).sum();
                self.flow.veh[id].trip.delays[DelayCause::Parking as usize] += far;
                return true;
            }
            self.flow.veh[id].goal = old;
        }
        false
    }
    fn abandon(&mut self, id: VehId, x: &Ctx) {
        if matches!(self.flow.veh.get(id).map(|v| v.task), Some(Task::Bus { .. })) {
            self.end_bus(id);
            return;
        }
        let Some(v) = self.flow.remove(id) else { return };
        self.gave_up += 1;
        self.flow.stats.failed += 1;
        let (agent, class) = (v.trip.agent, v.class);
        self.record(x, v.trip, class, true);
        if let Some(a) = agent {
            self.arrive(a, x);
        }
    }

    /// Drivers held up beyond their patience look for another way; after minutes at a standstill they give up.
    fn rethink(&mut self, x: &Ctx) {
        let phase = self.flow.tick / 10 % 20;
        let list: Vec<(VehId, bool)> = self
            .flow
            .veh
            .iter()
            .filter(|(id, v)| id.slot() as u32 % 20 == phase && !matches!(v.task, Task::Broken | Task::OnScene { .. }) && v.track != TRACK_NONE)
            .filter_map(|(id, v)| {
                if v.wait > 240.0 && !v.siren || v.on_link > 900.0 {
                    return Some((id, true));
                }
                let slow = v.trip.lost() - 0.15 * v.trip.free_time > x.t.reroute_patience * (0.5 + v.traits.patience) * (1.0 + 2.0 * v.trip.reroutes as f32);
                (slow && v.at as usize + 2 < v.route.links.len() && v.trip.reroutes < 5).then_some((id, false))
            })
            .take(24)
            .collect();
        for (id, quit) in list {
            if quit {
                self.abandon(id, x);
            } else {
                let had = self.flow.veh[id].trip.reroutes;
                self.flow.reroute(x.g, id, x.t.fuel_per_km, false);
                self.flow.veh[id].trip.reroutes = had + 1;
            }
        }
        // People left at a stop too long find another way.
        if phase == 0 {
            let now = self.flow.time;
            let mut fed_up = vec![];
            for s in self.transit.stops.values_mut() {
                s.waiting.retain(|w| {
                    let ok = now - w.since < 260.0;
                    if !ok {
                        fed_up.push(w.who);
                    }
                    ok
                });
            }
            for a in fed_up {
                self.wait_then_arrive(a, 120.0);
            }
        }
    }

    /// Carries everything over to a rebuilt road network.
    pub fn rebuild(&mut self, old: &LaneGraph, x: &Ctx) -> Vec<String> {
        for id in self.flow.migrate(old, x.g, &x.w.net) {
            let Some(v) = self.flow.veh.get(id) else { continue };
            let bus = matches!(v.task, Task::Bus { .. });
            let goals = match v.task {
                Task::Respond { .. } | Task::OnScene { .. } | Task::Broken => vec![],
                Task::Bus { .. } => vec![],
                _ => Self::spots(x.w, x.g, v.trip.to, false),
            };
            let on_road = v.track != TRACK_NONE && self.flow.on.get(v.track as usize).is_some_and(|l| l.contains(&id));
            let ok = on_road
                && goals.iter().any(|q| {
                    self.flow.veh[id].goal = *q;
                    self.flow.reroute(x.g, id, x.t.fuel_per_km, false)
                });
            if !ok {
                if !on_road {
                    self.flow.veh[id].track = TRACK_NONE;
                }
                if bus { self.end_bus(id) } else { self.drop_quietly(id, x) }
            }
        }
        let list = std::mem::take(&mut self.joining);
        for (v, _, _) in list {
            let (agent, class) = (v.trip.agent, v.class);
            if matches!(v.task, Task::Respond { .. }) || !self.launch(x, class, v.seed, v.traits, v.trip, v.task, agent) {
                if let Some(a) = agent {
                    self.arrive(a, x);
                }
            }
        }
        let notes = self.transit.attach(x.g, &x.w.net);
        self.retry_lines();
        let bays: Vec<VehId> = self.transit.in_bay.keys().copied().collect();
        for b in bays {
            self.end_bus(b);
        }
        self.count_spaces(x.w, x.g, x.t, x.dir);
        self.set_crossings(x.w, x.g);
        notes
    }
    /// The road went from under them; no fault of the traffic.
    fn drop_quietly(&mut self, id: VehId, x: &Ctx) {
        if let Some(v) = self.flow.remove(id)
            && let Some(a) = v.trip.agent
        {
            self.arrive(a, x);
        }
    }
    /// Takes a wreck or a broken-down vehicle off the road; its driver gets there some other way.
    pub fn tow(&mut self, id: VehId, x: &Ctx) {
        if self.flow.veh.get(id).is_some_and(|v| matches!(v.task, Task::Bus { .. })) || self.transit.lines.values().any(|l| l.running.contains(&id)) {
            self.end_bus(id);
        } else {
            self.drop_quietly(id, x);
        }
    }
    /// Old journeys count for less in the accessibility figures.
    pub fn month_end(&mut self) {
        for a in self.access.iter_mut().chain(&mut self.freight) {
            a.trips *= 0.6;
        }
    }
    /// Restrictions and prices changed with the hour or a rule.
    pub fn refresh(&mut self, w: &World, g: &LaneGraph) {
        self.flow.costs.refresh(g, &w.net);
        self.flow.attach(g, &w.net);
    }
}
