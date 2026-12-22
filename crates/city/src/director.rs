//! Weather, events, storylines, problem junctions and the pace at which they come (C40, C40a).
use crate::game::{Tally, Topic};
use crate::incident::Kind;
use crate::rules::Temp;
use crate::*;
use lwr_core::*;
use lwr_people::{Leg, Place, Purpose, person};
use lwr_traffic::{Agent, Driver, Mode};
use lwr_world::{Control, Owner, RoadClass};
use serde::{Deserialize, Serialize};

/// What the sky is doing. The name keeps it apart from the weather type in the core library.
pub type Weather2 = Sky;
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Sky {
    pub now: Weather,
    pub left: i32,
    /// Held by an event.
    pub forced: Option<Weather>,
    /// 0 dry to 1 streaming, for the picture and the grip.
    pub wet: f32,
}
impl Sky {
    pub fn advance(&mut self, r: &mut Rng, hour: i32) {
        self.wet = (self.wet + if self.now == Weather::Rain { 0.4 } else { -0.12 }).clamp(0.0, 1.0);
        if let Some(w) = self.forced {
            self.now = w;
            return;
        }
        self.left -= 1;
        if self.left <= 0 {
            let fog = if (3..8).contains(&hour) { 0.12 } else { 0.0 };
            self.now = [Weather::Clear, Weather::Overcast, Weather::Rain, Weather::Fog][r.weighted(&match self.now {
                Weather::Clear => [0.62, 0.3, 0.02, fog],
                Weather::Overcast => [0.45, 0.2, 0.33, fog],
                Weather::Rain => [0.25, 0.65, 0.1, 0.0],
                Weather::Fog => [0.6, 0.4, 0.0, 0.0],
            })];
            self.left = match self.now {
                Weather::Clear => r.int(8, 26),
                Weather::Overcast => r.int(4, 12),
                Weather::Rain => r.int(3, 9),
                Weather::Fog => r.int(2, 5),
            };
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Planned {
    pub id: String,
    /// Calendar times.
    pub start: f64,
    pub end: f64,
    pub at: Vec2,
    pub place: String,
    pub shut: Vec<SegId>,
    pub people: u32,
    pub before: f32,
    pub tally: Tally,
}
impl Planned {
    pub fn def(&self) -> &'static EventDef {
        events().iter().find(|e| e.id == self.id).unwrap()
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Telling {
    pub id: String,
    pub beat: usize,
    pub next: f64,
}
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Mayor {
    pub name: String,
    pub agenda: Option<Agenda>,
    pub until: u32,
}
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Director {
    pub mayor: Mayor,
    pub planned: Vec<Planned>,
    pub running: Vec<Planned>,
    pub temps: Vec<Temp>,
    pub telling: Option<Telling>,
    pub told: Vec<String>,
    /// Recent event and problem names, to keep variety.
    pub used: Vec<String>,
    pub next_rule: f64,
    pub next_event: f64,
    pub next_problem: f64,
    pub rule_no: u32,
    rng: Option<Rng>,
}

const MAYORS: [(&str, Agenda); 6] = [("Lweendo Hamalala", Agenda::Safety), ("Natasha Kabwe", Agenda::Green), ("Joseph Mbewe", Agenda::Business), ("Thandiwe Siame", Agenda::Green), ("Peter Lungwana", Agenda::Safety), ("Monde Sikota", Agenda::Business)];

impl Director {
    pub fn new(seed: u64) -> Self {
        let mut r = Rng::new(seed ^ 0xd12ec);
        let m = r.pick(&MAYORS);
        Self { mayor: Mayor { name: m.0.into(), agenda: Some(m.1), until: 58 + LEAD as u32 }, next_rule: LEAD as f64 + 14.0 + r.range(0.0, 4.0) as f64, next_event: LEAD as f64 + 3.0, next_problem: LEAD as f64 + 6.0, rng: Some(r), ..Default::default() }
    }
    /// 0 quiet to 1 peak, on a slow wave.
    pub fn mood(&self, month: f64) -> f32 {
        let t = (month / 9.0).fract() as f32;
        // Quiet, building, peak, recovery.
        if t < 0.25 { 0.1 } else if t < 0.6 { 0.1 + (t - 0.25) / 0.35 * 0.8 } else if t < 0.78 { 0.9 } else { 0.9 - (t - 0.78) / 0.22 * 0.8 }
    }
}

impl Game {
    /// A large demand is already on the player's plate.
    pub(crate) fn hands_full(&self) -> bool {
        let soon = self.now() + 1.5;
        self.story.active.iter().filter(|a| a.mandatory || a.fix).count() >= 2 || self.director.running.iter().any(|e| e.def().large) || self.director.planned.iter().any(|e| e.def().large && e.start < soon) || self.rules.iter().any(|r| r.state == crate::rules::RuleState::Announced && r.def().effect.needs_work())
    }

    pub(crate) fn month_director(&mut self) {
        let now = self.now();
        let month = now.floor() as u32;
        let mut r = self.director.rng.take().unwrap_or(Rng::new(self.seed));
        if month >= self.director.mayor.until && self.is_term() {
            self.elect(&mut r);
        }
        if self.is_term() {
            self.tell_story();
        }
        let busy = self.hands_full();
        // Rules.
        if now >= self.director.next_rule && !busy && self.is_term() {
            let agenda = self.director.mayor.agenda;
            let free: Vec<&'static RuleDef> = rules().iter().filter(|d| !self.rules.iter().any(|x| x.id == d.id)).filter(|d| !matches!(d.effect, Effect::TollCap { .. }) || self.world.net.segs().values().any(|s| s.toll.is_some())).collect();
            let fits: Vec<&'static RuleDef> = free.iter().copied().filter(|d| Some(d.agenda) == agenda || d.agenda == Agenda::Any).collect();
            let from = if fits.is_empty() { &free } else { &fits };
            if !from.is_empty() && self.rules.len() < 9 {
                let d = *r.pick(from);
                self.announce_rule(d);
            }
            self.director.next_rule = now + r.range(9.0, 17.0) as f64 / self.difficulty.events as f64;
        }
        // Events.
        if now >= self.director.next_event {
            let mood = self.director.mood(now);
            let first = now < LEAD as f64 + 12.0;
            let list: Vec<&'static EventDef> = events().iter().filter(|e| e.random && !self.director.used.contains(&e.id) && !(busy && e.large) && !(first && (e.large || e.notice == 0)) && (mood > 0.35 || !e.large)).collect();
            if !list.is_empty() {
                let d = *r.pick(&list);
                self.plan_event(d, &mut r);
                self.director.used.push(d.id.clone());
                if self.director.used.len() > 12 {
                    self.director.used.remove(0);
                }
            }
            self.director.next_event = now + (r.range(2.0, 5.0) * (1.7 - mood)) as f64 / self.difficulty.events as f64;
        }
        if self.extra.way == Way::Short("knots".into()) {
            // One after another, up to three at a time.
            while self.extra.result.is_none() && self.story.active.len() < 3 && self.find_problem(&mut r) {}
            self.director.next_problem = now + 1.0;
        }
        // Problem junctions.
        if now >= self.director.next_problem && !busy && self.is_term() && !self.story.active.iter().any(|a| a.fix) {
            if self.find_problem(&mut r) {
                self.director.next_problem = now + r.range(5.0, 11.0) as f64 / self.difficulty.events as f64;
            } else {
                self.director.next_problem = now + 1.0;
            }
        }
        self.director.rng = Some(r);
        self.end_temps();
    }

    fn elect(&mut self, r: &mut Rng) {
        let old = self.director.mayor.clone();
        let next: Vec<_> = MAYORS.iter().filter(|m| m.0 != old.name && Some(m.1) != old.agenda).collect();
        let m = *r.pick(&next);
        let kept = self.reputation.score > 70.0 && r.chance(0.4);
        if kept {
            self.director.mayor.until += 60;
            self.tell(Topic::Rule, format!("Mayor {} re-elected", old.name), "Voters are content, and the council's priorities stay as they are.", None, true);
            return;
        }
        self.director.mayor = Mayor { name: m.0.into(), agenda: Some(m.1), until: old.until + 60 };
        self.tell(Topic::Rule, format!("{} elected mayor", m.0), format!("The new council's priority is {}. Expect different rules, and perhaps the end of some old ones.", m.1.name()), None, true);
        if let Some(i) = self.rules.iter().position(|x| Some(x.def().agenda) == old.agenda && x.state == crate::rules::RuleState::Active) {
            self.repeal(i);
        }
    }

    // ------------------------------------------------------------------ events
    pub fn plan_event(&mut self, d: &'static EventDef, r: &mut Rng) {
        let lead = (d.notice as f32 * self.difficulty.notice).round() as f64;
        let day = (self.now() + lead).floor() + if d.notice == 0 { 0.0 } else { 0.0 };
        let mut start = day + d.hour as f64 / 24.0;
        if start < self.now() {
            start = self.now() + 0.02;
        }
        let (at, place, mut shut) = self.event_place(d, r);
        if d.closed > 0.0 {
            shut = self.segs_near(at, d.closed).into_iter().filter(|s| !matches!(self.world.net.road(*s).class, RoadClass::Motorway | RoadClass::Ramp | RoadClass::Path)).collect();
        }
        let grow = self.dir.population as f32 / self.traffic.start_people.max(1) as f32;
        let people = (d.people as f32 * self.difficulty.events * grow.min(1.8)) as u32;
        let hours = (d.days.max(1) - 1) as f64 + d.hours as f64 / 24.0;
        let e = Planned { id: d.id.clone(), start, end: start + hours, at, place: place.clone(), shut, people, before: 0.0, tally: Default::default() };
        if d.notice > 0 {
            let when = Clock { t: start };
            self.tell(Topic::Event, format!("{}, {}", d.title, text::date(when)), format!("{} It begins at {} near {place}. {}", d.text, text::time(when), self.impact(&e)), Some(at), d.large);
        }
        self.director.planned.push(e);
    }
    fn event_place(&self, d: &EventDef, r: &mut Rng) -> (Vec2, String, Vec<SegId>) {
        let named = |s: SegId| {
            let p = self.world.net.seg(s).curve.at(0.5);
            (p, self.world.road_name(s), vec![s])
        };
        match d.at.as_str() {
            "bridge" => self.busiest_bridge().map(named),
            "busiest" => {
                // One of the busiest dozen streets that has a way round it.
                let mut v: Vec<(f32, SegId)> = self.world.net.segs().iter().filter(|(id, s)| s.structure == Structure::Ground && s.owner != Owner::Authority && matches!(self.world.net.road(*id).class, RoadClass::Arterial | RoadClass::Collector)).map(|(id, _)| (self.seg_flow(id), id)).collect();
                v.sort_by(|a, b| b.0.total_cmp(&a.0));
                v.truncate(12);
                (!v.is_empty()).then(|| named(r.pick(&v).1))
            }
            "low road" => self.world.net.segs().iter().filter(|(id, s)| s.structure == Structure::Ground && self.world.net.road(*id).class >= RoadClass::Rural && self.world.terrain.height(s.curve.at(0.5)) < 6.0).min_by(|a, b| self.world.terrain.height(a.1.curve.at(0.5)).total_cmp(&self.world.terrain.height(b.1.curve.at(0.5)))).map(|s| named(s.0)),
            _ => None,
        }
        .unwrap_or_else(|| {
            let (_, p) = self.find_place(&d.at).unwrap_or((Place::Gateway(NodeId::NONE), Vec2::ZERO));
            let name = d.at.strip_prefix("gateway:").map_or(d.at.clone(), |s| format!("the {s}ern edge of the region"));
            (p, name, vec![])
        })
    }
    pub fn seg_flow(&self, s: SegId) -> f32 {
        self.graph.seg(s).map_or(0.0, |q| q.links.iter().filter(|l| **l != NO_IX).map(|l| self.traffic.flow.hourly(self.traffic.flow.stats.link_flow[*l as usize])).sum())
    }
    /// What the change is likely to do, with its uncertainty.
    pub fn impact(&self, e: &Planned) -> String {
        let d = e.def();
        let mut v = vec![];
        let usual = self.traffic.modes[1].iter().sum::<u32>().max(500);
        if e.people > 0 {
            v.push(format!("Expect about {:.0} percent more journeys that day, give or take a third, most of them to {}.", e.people as f32 * 2.0 / usual as f32 * 100.0, e.place));
        }
        if !e.shut.is_empty() {
            v.push(format!("{} will be closed.", text::plural(e.shut.len(), "road section", "road sections")));
        }
        if d.freight > 1.0 {
            v.push(format!("Lorry journeys may rise by {:.0} percent.", (d.freight - 1.0) * 100.0));
        }
        if d.no_buses {
            v.push("No buses will run.".into());
        }
        v.join(" ")
    }

    pub(crate) fn run_events(&mut self) {
        let now = self.now();
        if let Some(i) = self.director.planned.iter().position(|e| e.start - 0.3 <= now) {
            let e = self.director.planned.remove(i);
            self.start_event(e);
        }
        if let Some(i) = self.director.running.iter().position(|e| e.end <= now) {
            let e = self.director.running.remove(i);
            self.end_event(e);
        }
    }
    fn start_event(&mut self, mut e: Planned) {
        let d = e.def();
        e.before = self.city_ratio();
        e.tally = std::mem::take(&mut self.tally);
        self.tell(Topic::Event, if d.notice == 0 { d.title.clone() } else { format!("{} today", d.title) }, format!("{} {}", d.text, if d.notice == 0 { self.impact(&e) } else { String::new() }), Some(e.at), d.notice == 0 || d.large);
        let mut r = Rng::new(hash2(self.seed, (e.start * 1000.0) as u64));
        let target = self.world.buildings.iter().filter(|(_, b)| b.jobs + b.visits > 0 || b.site.is_some()).min_by(|a, b| a.1.obb.c.distance(e.at).total_cmp(&b.1.obb.c.distance(e.at))).map(|b| Place::Building(b.0));
        let gate = d.at.starts_with("gateway:").then(|| self.world.gateways.iter().copied().filter(|n| self.world.net.nodes().contains(*n)).min_by(|a, b| self.world.net.node(*a).pos.distance(e.at).total_cmp(&self.world.net.node(*b).pos.distance(e.at)))).flatten();
        let site = gate.map(Place::Gateway).or(target);
        if let Some(site) = site {
            let day = e.start.floor() as i64;
            for _ in 0..e.people {
                let outside = match d.crowd {
                    Crowd::Homes => false,
                    Crowd::Gateways => true,
                    Crowd::Both => r.chance(0.5),
                };
                let from_h = (((e.start.fract() * 24.0) as f32) - r.range(0.4, 6.5)).max(0.0);
                let back_h = ((e.start.fract() * 24.0) as f32 + ((e.end - e.start) * 24.0) as f32 * r.range(0.8, 1.1)).min(47.0);
                let agent = if outside || gate.is_some() && r.chance(0.3) {
                    let gates: Vec<NodeId> = self.world.gateways.iter().copied().filter(|g| Some(*g) != gate).collect();
                    if gates.is_empty() {
                        continue;
                    }
                    let from = Place::Gateway(*r.pick(&gates));
                    let class = if r.chance(0.12) { VehClass::Bus } else if d.freight > 1.0 && r.chance(0.6) { VehClass::Lorry } else { VehClass::Car };
                    let purpose = if class == VehClass::Lorry { Purpose::Delivery } else if d.id == "tour_surge" { Purpose::Tour } else { Purpose::Event };
                    Agent { driver: Driver::Hired(r.u64()), class, may_drive: true, rider: false, traits: lwr_people::traits(&mut r, 1, 40.0, 0.2), legs: vec![Leg { purpose, from, to: site, hour: from_h }, Leg { purpose, from: site, to: from, hour: back_h }], next: 0, mode: Mode::Car, vehicle: None, parked: None }
                } else {
                    let Some(id) = self.dir.random_person(&self.world, &mut r) else { continue };
                    let p = person(&self.world, id);
                    let home = Place::Building(id.home);
                    Agent { driver: Driver::Resident(id), class: VehClass::Car, may_drive: p.licence && p.household.cars > 0, rider: false, traits: p.traits, legs: vec![Leg { purpose: Purpose::Event, from: home, to: site, hour: from_h }, Leg { purpose: Purpose::Home, from: site, to: home, hour: back_h }], next: 0, mode: Mode::Walk, vehicle: None, parked: None }
                };
                self.traffic.add_agent(agent, day);
            }
        }
        if d.rain {
            self.sky.forced = Some(Weather::Rain);
        }
        if d.fog {
            self.sky.forced = Some(Weather::Fog);
        }
        if let Some(f) = self.sky.forced {
            self.sky.now = f;
        }
        let shut = !e.shut.is_empty();
        self.director.running.push(e);
        self.set_factors();
        if shut {
            self.rebuild();
        }
    }
    /// Demand, freight and buses follow whatever is going on today.
    pub(crate) fn set_factors(&mut self) {
        let (mut demand, mut freight, mut strike) = (1.0, 1.0, false);
        for e in &self.director.running {
            let d = e.def();
            demand *= d.demand;
            freight *= d.freight;
            strike |= d.no_buses;
        }
        self.traffic.demand = self.difficulty.demand * demand * self.growth.stay;
        self.tuning.freight_share = Tuning::default().freight_share * freight;
        self.traffic.transit.strike = strike;
    }
    fn end_event(&mut self, e: Planned) {
        let d = e.def();
        let t = std::mem::take(&mut self.tally);
        if d.rain || d.fog {
            self.sky.forced = None;
            self.sky.left = 0;
        }
        self.set_factors();
        if !e.shut.is_empty() {
            self.rebuild();
        }
        // A fair review: what happened, who was delayed and why.
        let mut top: Vec<(f32, DelayCause)> = DelayCause::ALL.iter().map(|c| (t.causes[*c as usize], *c)).collect();
        top.sort_by(|a, b| b.0.total_cmp(&a.0));
        let mut s = d.after.clone();
        if t.trips > 20 {
            s += &format!(" While it lasted, {} journeys ended and took {:.2} times as long as on empty roads, against {:.2} before. The main causes were {} and {}.", t.trips, t.ratio, e.before, top[0].1.name().to_lowercase(), top[1].1.name().to_lowercase());
            if let Some((who, lost)) = &t.worst {
                s += &format!(" {who}, lost the most time: {}.", text::duration(*lost));
            }
        }
        if d.large && t.trips > 20 {
            let points = if t.ratio < e.before * 1.12 { 1.5 } else if t.ratio > e.before * 1.5 { -1.0 } else { 0.0 };
            if points != 0.0 {
                self.reputation.add(self.traffic.clock, points, format!("{}: traffic {}", d.title, if points > 0.0 { "coped well" } else { "broke down" }));
            }
            self.growth.disturb(e.at, 350.0, 0.05);
        }
        self.tell(Topic::Event, format!("{}: review", d.title), s, Some(e.at), false);
    }

    // ------------------------------------------------------------------ storylines
    fn tell_story(&mut self) {
        let now = self.now();
        if self.director.telling.is_none()
            && let Some(s) = storylines().iter().find(|s| s.month as f64 <= now - LEAD as f64 && !self.director.told.contains(&s.id))
            && !self.hands_full()
        {
            self.director.told.push(s.id.clone());
            self.director.telling = Some(Telling { id: s.id.clone(), beat: 0, next: now });
            self.play_beat();
            return;
        }
        let Some(t) = &self.director.telling else { return };
        if now + 0.01 < t.next {
            return;
        }
        let s = storylines().iter().find(|s| s.id == t.id).unwrap();
        let b = &s.beats[t.beat];
        let ok = b.test.as_ref().is_none_or(|g| self.progress(g, 0, &Baseline::default(), None).done);
        let to = if ok { b.good } else { b.bad };
        if to >= s.beats.len() {
            self.director.telling = None;
            return;
        }
        self.director.telling.as_mut().unwrap().beat = to;
        self.play_beat();
    }
    fn play_beat(&mut self) {
        let t = self.director.telling.clone().unwrap();
        let s = storylines().iter().find(|s| s.id == t.id).unwrap();
        let b = &s.beats[t.beat];
        self.director.telling.as_mut().unwrap().next = self.now().floor() + b.wait as f64;
        if b.points != 0.0 {
            self.reputation.add(self.traffic.clock, b.points, format!("{}: {}", s.title, b.title));
        }
        self.tell(Topic::Event, format!("{}: {}", s.title, b.title), b.text.clone(), None, true);
        if let Some(e) = &b.event {
            let d = events().iter().find(|d| &d.id == e).unwrap();
            let mut r = Rng::new(hash2(self.seed, t.beat as u64 + self.now() as u64));
            self.plan_event(d, &mut r);
            // The beat itself was the notice.
            let today = self.now().floor();
            if let Some(p) = self.director.planned.last_mut() {
                let long = p.end - p.start;
                p.start = today + d.hour as f64 / 24.0;
                p.end = p.start + long;
            }
        }
    }

    // ------------------------------------------------------------------ problem junctions
    /// Looks through the network for a junction that has the trouble a template describes.
    fn find_problem(&mut self, r: &mut Rng) -> bool {
        let mut list: Vec<&'static Problem> = problems().iter().filter(|p| !self.director.used.contains(&p.id)).collect();
        r.shuffle(&mut list);
        let worst = self.worst_junctions(140);
        for p in list {
            let found = worst.iter().map(|x| x.0).find(|n| self.usual_delay(*n) > 10.0 && self.fits(&p.pick, *n) && !self.story.active.iter().any(|a| a.base.node == Some(*n)));
            if let Some(n) = found {
                self.director.used.push(p.id.clone());
                if self.director.used.len() > 12 {
                    self.director.used.remove(0);
                }
                self.open_problem(p, n);
                return true;
            }
        }
        false
    }
    fn fits(&self, p: &Pick, n: NodeId) -> bool {
        let node = self.world.net.node(n);
        let segs = node.segs();
        // The player must be allowed to change it.
        if segs.iter().filter(|s| self.world.net.seg(**s).owner != Owner::Authority).count() == 0 {
            return false;
        }
        let control = match &node.control {
            Control::Auto => "auto",
            Control::AllWayStop => "stop",
            Control::Signals(_) => "signals",
        };
        let class = segs.iter().map(|s| self.world.net.road(*s).class).max().unwrap_or(RoadClass::Path);
        let cause = || {
            let mut d = [0.0f32; DelayCause::COUNT];
            for (i, _) in self.graph.links.iter().enumerate().filter(|(_, l)| l.to == n) {
                d.iter_mut().zip(&self.traffic.flow.stats.delay[i]).for_each(|(a, b)| *a += b);
            }
            let sum: f32 = d.iter().sum();
            p.cause.iter().any(|c| d[*c as usize] > sum * 0.25)
        };
        let near = |kind: &str| self.sites().any(|s| format!("{:?}", s.1) == kind && s.3.distance(node.pos) < 300.0);
        p.control.as_ref().is_none_or(|c| c == control)
            && p.arms.is_none_or(|[a, b]| (a..=b).contains(&segs.len()))
            && (p.class.is_empty() || p.class.iter().any(|c| class_named(c) == Some(class)))
            && (p.cause.is_empty() || cause())
            && p.near.as_ref().is_none_or(|k| near(k))
            && (p.crashes == 0 || self.crashes_at(n, 12.0) >= p.crashes as usize)
            && (!p.bus || self.traffic.flow.veh.values().any(|v| v.class == VehClass::Bus && v.route.links.iter().any(|l| self.graph.links[*l as usize].to == n)))
    }
    /// For tests and the tutorial.
    pub fn stage_incident(&mut self) -> Option<IncidentId> {
        let f = self.focus.unwrap_or(Vec2::ZERO);
        let id = self.traffic.flow.veh.iter().filter(|(_, v)| (v.track as usize) < self.graph.lanes.len() && v.s > 20.0).min_by(|a, b| self.traffic.flow.pos(&self.graph, a.1).0.truncate().distance(f).total_cmp(&self.traffic.flow.pos(&self.graph, b.1).0.truncate().distance(f)))?.0;
        self.start_incident(id, Kind::Crash, "a moment's distraction");
        self.incidents.keys().last()
    }
}
