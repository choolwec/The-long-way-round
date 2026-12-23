//! Plain data for the inspector panels (C49). The interface only lays it out.
use crate::diagnose::Finding;
use crate::*;
use lwr_core::slab::Key;
use lwr_core::*;
use lwr_people::{Person, Place, Purpose, Role, names, person, place_name, place_pos};
use lwr_traffic::{Driver, Mode, Phase, Route, TRACK_NONE, Task, Traffic, Vehicle};
use lwr_world::{AreaMap, Control, LinkIx, RoadClass};

#[derive(Clone, Debug, Default)]
pub struct Section {
    pub name: String,
    pub rows: Vec<(String, String)>,
}
/// A share of something, for a bar.
#[derive(Clone, Debug)]
pub struct Bar {
    pub name: String,
    pub share: f32,
    pub value: String,
}
#[derive(Clone, Debug, Default)]
pub struct Sheet {
    pub title: String,
    pub subtitle: String,
    pub sections: Vec<Section>,
    pub bars_title: String,
    pub bars: Vec<Bar>,
    pub findings: Vec<Finding>,
}
impl Sheet {
    fn add(&mut self, name: &str, rows: Vec<(&str, String)>) {
        self.sections.push(Section { name: name.into(), rows: rows.into_iter().filter(|r| !r.1.is_empty()).map(|(a, b)| (a.into(), b)).collect() });
    }
}

/// One of the ways a driver could have gone.
#[derive(Clone, Debug)]
pub struct Option_ {
    pub links: Vec<LinkIx>,
    pub via: String,
    pub time: f32,
    pub toll: f32,
    pub cost: f32,
    pub chosen: bool,
    pub why: String,
}

pub fn hired_name(d: Driver) -> String {
    match d {
        Driver::Hired(s) => {
            let mut r = Rng::new(s ^ 0x4a);
            let f = names::first(&mut r);
            format!("{f} {}", names::last(&mut r))
        }
        Driver::Resident(_) => "A resident".into(),
    }
}
fn word(x: f32, low: &str, mid: &str, high: &str) -> String {
    if x < 0.35 { low } else if x < 0.65 { mid } else { high }.into()
}
fn cap(s: &str) -> String {
    let mut c = s.chars();
    c.next().map_or(String::new(), |f| f.to_uppercase().collect::<String>() + c.as_str())
}

impl Game {
    fn resident(&self, v: &Vehicle) -> Option<Person> {
        match v.trip.driver {
            Driver::Resident(p) if self.world.buildings.contains(p.home) => Some(person(&self.world, p)),
            _ => None,
        }
    }
    pub fn driver_name(&self, v: &Vehicle) -> String {
        self.resident(v).map_or_else(|| hired_name(v.trip.driver), |p| p.name())
    }
    fn road_here(&self, v: &Vehicle) -> String {
        let nl = self.graph.lanes.len() as u32;
        if v.track == TRACK_NONE {
            "in a bus bay".into()
        } else if v.track < nl {
            self.world.road_name(self.graph.lanes[v.track as usize].seg)
        } else {
            self.world.node_name(self.graph.conns[(v.track - nl) as usize].node)
        }
    }
    pub fn state_of(&self, v: &Vehicle) -> String {
        match v.task {
            Task::Broken => return "Stopped at an incident".into(),
            Task::OnScene { .. } => return "Working at an incident".into(),
            Task::Respond { .. } => return "Answering a call".into(),
            Task::Search => return "Looking for a parking space".into(),
            _ => {}
        }
        if v.hold > 0.0 {
            return v.hold_cause.name().into();
        }
        if v.track == TRACK_NONE {
            return "At a stop".into();
        }
        if v.want != 0 {
            return format!("Moving to the lane on the {}", if v.want > 0 { "left" } else { "right" });
        }
        if v.v < 1.0 { v.cause.name().into() } else if v.v < 4.0 { "Crawling".into() } else { "Driving freely".into() }
    }

    /// Everything about one vehicle: who, where from, where to, why, how, and what has gone wrong.
    pub fn vehicle_sheet(&self, id: VehId) -> Option<Sheet> {
        let v = self.traffic.flow.veh.get(id)?;
        let w = &self.world;
        let mut r = Rng::new(v.seed ^ 0x3d);
        let model = names::model(v.class, &mut r);
        let model = if v.class.tanker(v.seed) && model.ends_with("Tipper") { "Copperline Tanker" } else { model };
        let colour = names::COLOURS[names::colour(v.class, v.seed)].0;
        let year = self.clock().ymd().0 - r.int(0, 18).min(r.int(0, 18));
        let age = self.clock().ymd().0 - year;
        let who = self.resident(v);
        let name = self.driver_name(v);
        let mut s = Sheet { title: name.clone(), subtitle: format!("{} {model}, {}", cap(colour), v.trip.purpose.text()), ..Default::default() };

        if let Some(p) = &who {
            let h = &p.household;
            let income = ["Low", "Middle", "High"][h.income as usize];
            let job = match p.role {
                Role::Worker => {
                    let a = v.trip.agent.and_then(|a| self.traffic.agents.get(a));
                    a.and_then(|a| a.legs.iter().find(|l| l.purpose == Purpose::Work)).map_or("Works in the city".into(), |l| format!("Works at {}", place_name(w, l.to)))
                }
                r => r.name().into(),
            };
            s.add("Driver", vec![
                ("Age", p.age.to_string()),
                ("Role", job),
                ("Home", place_name(w, Place::Building(p.id.home))),
                ("Household", format!("The {} family, {} people, {}", h.surname, h.size, if h.cars == 1 { "1 car".into() } else { format!("{} cars", h.cars) })),
                ("Income", income.into()),
                ("Parks at home", h.parking.into()),
                ("Mobility", p.needs.unwrap_or("").into()),
            ]);
        } else {
            let what = match (v.class, v.trip.purpose) {
                (VehClass::Bus, _) => "Bus driver",
                (VehClass::Minibus, _) => "Minibus driver",
                (VehClass::Taxi, _) => "Taxi driver",
                (VehClass::Emergency, _) => "Emergency crew",
                (VehClass::Recovery, _) => "Recovery driver",
                (_, Purpose::Delivery) => "Delivery driver",
                _ => "Visitor from outside the region",
            };
            s.add("Driver", vec![("Work", what.into())]);
        }
        s.add("Character", vec![
            ("Patience", word(v.traits.patience, "Hurried", "Even-tempered", "Calm")),
            ("Risk", word(v.traits.risk, "Careful", "Ordinary", "Bold")),
            ("Knows the area", word(v.traits.knowledge, "A stranger here", "Fairly well", "Every short cut")),
            ("An hour is worth", text::money(Money::from_f64(v.traits.value_of_time as f64))),
        ]);
        let load = match v.class {
            VehClass::Lorry if v.class.tanker(v.seed) => cap(r.pick(&names::LIQUIDS)),
            VehClass::Lorry | VehClass::Van => {
                let from = if let Place::Building(b) = v.trip.from { w.buildings.get(b).map_or(AreaType::Industry, |b| b.kind) } else { AreaType::Industry };
                cap(names::load(from, &mut r))
            }
            VehClass::Bus => format!("{} of {} simulated passengers", v.load, lwr_traffic::BUS_PLACES),
            VehClass::Minibus => format!("{} passengers", 4 + v.seed % 12),
            VehClass::Taxi => v.trip.agent.and_then(|a| self.traffic.agents.get(a)).map_or("Empty".into(), |a| match a.driver {
                Driver::Resident(p) if w.buildings.contains(p.home) => format!("Carrying {}", person(w, p).name()),
                _ => "One passenger".into(),
            }),
            VehClass::Car if v.trip.purpose == Purpose::DropOff => "A child for school".into(),
            _ => String::new(),
        };
        s.add("Vehicle", vec![
            ("Type", v.class.name().into()),
            ("Age", if age == 0 { "New this year".into() } else { text::plural(age as usize, "year", "years") }),
            ("Condition", if age < 5 { "Very good" } else if age < 12 { "Fair" } else { "Worn" }.into()),
            ("Power", if r.chance(0.08) && age < 6 { "Electric" } else if v.class == VehClass::Lorry || r.chance(0.35) { "Diesel" } else { "Petrol" }.into()),
            ("Length", format!("{:.1} m", v.len)),
            ("Load", load),
        ]);
        let lost = v.trip.lost();
        let left: f32 = v.route.links.iter().skip(v.at as usize + 1).map(|l| self.traffic.flow.costs.time[*l as usize]).sum();
        let service = matches!(v.task, Task::Bus { .. });
        if let Task::Bus { line, next } = v.task {
            if let Some(l) = self.traffic.transit.lines.get(line) {
                let stop = l.stops.get(next as usize % l.stops.len().max(1)).and_then(|s| self.traffic.transit.stops.get(*s));
                s.subtitle = format!("{} bus, {}", cap(colour), l.name);
                s.add("Service", vec![("Line", l.name.clone()), ("Next stop", stop.map_or(String::new(), |s| s.name.clone())), ("Fare", text::money(Money::from_f64(l.fare as f64)))]);
            }
        } else {
            let was = match v.trip.agent.and_then(|a| self.traffic.agents.get(a)).filter(|a| a.next > 0).and_then(|a| a.legs.get(a.next as usize - 1)) {
                Some(l) => format!("{} ({})", place_name(w, v.trip.from), l.purpose.text()),
                None => place_name(w, v.trip.from),
            };
            s.add("Journey", vec![
                ("From", was),
                ("To", place_name(w, v.trip.to)),
                ("Why", cap(v.trip.purpose.text())),
                ("Set out", text::hour(v.trip.departed)),
                ("On the road", text::duration(v.trip.elapsed)),
                ("Still to go", text::duration(left)),
                ("Running late by", if lost > 20.0 { text::duration(lost) } else { "On time".into() }),
                ("Distance so far", text::distance(v.trip.distance)),
                ("Tolls paid", if v.trip.toll_paid > 0.0 { text::money(Money::from_f64(v.trip.toll_paid as f64)) } else { String::new() }),
            ]);
        }
        let nl = self.graph.lanes.len() as u32;
        let next = v.next_link().map(|n| {
            let l = &self.graph.links[v.link() as usize];
            let turn = l.outs.iter().find(|o| o.0 == n).map_or(Turn::Ahead, |o| o.1);
            let road = w.road_name(self.graph.links[n as usize].seg);
            match turn {
                Turn::Ahead => format!("Straight on along {road}"),
                Turn::UTurn => "Turn back".into(),
                t => format!("Turn {} into {road}", t.name()),
            }
        });
        let lane = if v.track < nl {
            let l = &self.graph.lanes[v.track as usize];
            let n = self.graph.links[l.link as usize].lanes.len();
            if n > 1 { format!("Lane {} of {n}, counted from the kerb", l.idx + 1) } else { "The only lane".into() }
        } else {
            String::new()
        };
        let plan = if v.track < nl && v.next_link().is_some() {
            let l = &self.graph.lanes[v.track as usize];
            let k = &self.graph.links[l.link as usize];
            match self.traffic.flow.lane_plan(&self.graph, v) {
                0 => "Already in the right lane".into(),
                d => format!("Will move {} to the {} about {} before the junction", text::plural(d.unsigned_abs() as usize, "lane", "lanes"), if d > 0 { "left" } else { "right" }, text::distance((k.choice * (0.55 + 0.75 * v.traits.knowledge) * d.unsigned_abs() as f32).min(k.len))),
            }
        } else {
            String::new()
        };
        let ahead = (v.track < u32::MAX)
            .then(|| self.traffic.flow.on[v.track as usize].iter().map(|o| (*o, &self.traffic.flow.veh[*o])).filter(|o| o.1.s > v.s).last())
            .flatten()
            .map(|(_, o)| format!("{} in a {} {}, {} ahead", self.driver_name(o), names::COLOURS[names::colour(o.class, o.seed)].0, o.class.name().to_lowercase(), text::distance((o.s - o.len - v.s).max(0.0))));
        s.add("Right now", vec![
            ("Doing", self.state_of(v)),
            ("Speed", text::speed(v.v)),
            ("On", self.road_here(v)),
            ("Lane", lane),
            ("Following", ahead.unwrap_or_default()),
            ("Next", next.unwrap_or_else(|| if service { "Its next stop".into() } else { "Arrives on this road".into() })),
            ("Lane plan", plan),
            ("Missed turns", if v.trip.missed_turns > 0 { v.trip.missed_turns.to_string() } else { String::new() }),
            ("Changed route", if v.trip.reroutes > 0 { text::plural(v.trip.reroutes as usize, "time", "times") } else { String::new() }),
        ]);
        // The rest of the day.
        if let Some(a) = v.trip.agent.and_then(|a| self.traffic.agents.get(a)).filter(|a| v.class != VehClass::Taxi || matches!(a.driver, Driver::Hired(_))) {
            let rows = a.legs.iter().enumerate().map(|(i, l)| {
                let tick = if (i as u16) < a.next { "done" } else if i as u16 == a.next { "now" } else { "planned" };
                (text::hour(l.hour), format!("{} to {} ({tick})", cap(l.purpose.text()), place_name(w, l.to)))
            });
            s.sections.push(Section { name: "Today's plan".into(), rows: rows.collect() });
        }
        s.bars_title = format!("Time lost: {}", text::duration(lost));
        let mut b: Vec<(f32, DelayCause)> = DelayCause::ALL.iter().map(|c| (v.trip.delays[*c as usize], *c)).filter(|x| x.0 >= 1.0).collect();
        b.sort_by(|a, b| b.0.total_cmp(&a.0));
        s.bars = b.iter().map(|(t, c)| Bar { name: c.name().into(), share: t / lost.max(1.0), value: text::duration(*t) }).collect();
        if v.trip.worst.1 > 8.0
            && let Some(n) = w.net.nodes().key_at(v.trip.worst.0 as usize)
        {
            s.add("Worst place", vec![("Where", w.node_name(n)), ("Lost there", text::duration(v.trip.worst.1))]);
        }
        Some(s)
    }

    /// The route in use and the ones turned down, each with its price and the reason.
    pub fn choices(&self, id: VehId) -> Vec<Option_> {
        let Some(v) = self.traffic.flow.veh.get(id).filter(|v| v.track != TRACK_NONE) else { return vec![] };
        let p = v.profile(self.tuning.fuel_per_km);
        let c = &self.traffic.flow.costs;
        let g = &self.graph;
        let from = lwr_traffic::Spot { link: v.link(), s: if v.track < g.lanes.len() as u32 { v.s } else { 0.0 } };
        let rest: Vec<LinkIx> = v.route.links[(v.at as usize).min(v.route.links.len() - 1)..].to_vec();
        let price = |links: &[LinkIx]| links.iter().map(|l| c.link(g, *l, &p)).sum::<f32>();
        let mine = Route { cost: price(&rest), time: rest.iter().map(|l| c.time[*l as usize]).sum(), toll: rest.iter().map(|l| c.toll[*l as usize][v.class as usize]).sum(), length: 0.0, links: rest };
        let same = |a: &[LinkIx], b: &[LinkIx]| a.iter().filter(|l| b.contains(l)).count() as f32 / a.len().max(1) as f32;
        let mut others: Vec<Route> = c.alternatives(g, &[from], &[v.goal], &p, 3).into_iter().filter(|r| same(&r.links, &mine.links) < 0.8).collect();
        others.truncate(3);
        // Name a route after its longest road that the others do not share.
        let via = |r: &Route| {
            let mut len: std::collections::BTreeMap<String, f32> = Default::default();
            for l in &r.links {
                let k = &g.links[*l as usize];
                *len.entry(self.world.road_name(k.seg)).or_default() += k.len * if k.class == RoadClass::Local { 0.4 } else { 1.0 };
            }
            len.into_iter().max_by(|a, b| a.1.total_cmp(&b.1)).map_or("this road".into(), |x| x.0)
        };
        let mut out = vec![Option_ { via: via(&mine), time: mine.time, toll: mine.toll, cost: mine.cost, chosen: true, why: "Cheapest once time, tolls and fuel are added up".into(), links: mine.links.clone() }];
        for r in others {
            let why = if r.toll > mine.toll + 0.5 && r.time < mine.time {
                "Quicker, but the toll is more than the time is worth"
            } else if r.toll > mine.toll + 0.5 {
                "Costs a toll and saves nothing"
            } else if r.time > mine.time + 8.0 {
                "Slower as traffic is now"
            } else if r.cost < mine.cost {
                "Looks better now, but was not when the choice was made"
            } else {
                "About as quick, but longer or less familiar"
            };
            out.push(Option_ { via: via(&r), time: r.time, toll: r.toll, cost: r.cost, chosen: false, why: why.into(), links: r.links });
        }
        out
    }

    pub fn junction_sheet(&self, n: NodeId) -> Option<Sheet> {
        let node = self.world.net.nodes().get(n)?;
        let j = self.graph.junction(n)?;
        let f = &self.traffic.flow;
        let mut s = Sheet { title: self.world.node_name(n), ..Default::default() };
        let control = match &node.control {
            Control::Auto if j.arms.len() < 3 => "Open road".to_string(),
            Control::Auto => "Priority: the minor roads give way".into(),
            Control::AllWayStop => "All-way stop".into(),
            Control::Signals(p) => format!("{} signals, {} stages", if p.actuated { "Vehicle-actuated" } else { "Fixed-time" }, p.stages.len()),
        };
        s.subtitle = format!("{control}, {} roads", j.arms.len());
        let into: Vec<usize> = (0..self.graph.links.len()).filter(|i| self.graph.links[*i].to == n).collect();
        let flow: f32 = into.iter().map(|l| f.hourly(f.stats.link_flow[*l])).sum();
        let queue: u16 = into.iter().map(|l| f.stats.queue[*l]).sum();
        let delay = self.junction_delay(n);
        let grade = match delay as u32 {
            0..=9 => "A, free-flowing",
            10..=19 => "B, slight delay",
            20..=34 => "C, acceptable",
            35..=54 => "D, busy",
            55..=79 => "E, near its limit",
            _ => "F, failing",
        };
        s.add("Performance", vec![
            ("Level of service", grade.into()),
            ("Average delay", format!("{delay:.0} s a vehicle")),
            ("Traffic", format!("{} vehicles an hour", text::number(flow as i64))),
            ("Waiting now", text::plural(queue as usize, "vehicle", "vehicles")),
            ("Crashes in a year", self.crashes_at(n, 12.0).to_string()),
        ]);
        if let (Control::Signals(p), Some(l)) = (&node.control, f.lights.get(&n)) {
            let phase = match l.phase {
                Phase::Green => "green",
                Phase::Amber => "amber",
                Phase::Red => "all red",
            };
            s.add("Signals", vec![("Now", format!("Stage {} of {}, {phase} for {:.0} s", l.stage + 1, p.stages.len(), l.t)), ("Cycle", format!("{:.0} s", p.cycle(&self.tuning)))]);
        }
        let arms = j.arms.iter().filter_map(|a| {
            let l = self.graph.seg(a.seg)?.links[(a.end == 0) as usize];
            (l != NO_IX).then(|| {
                let l = l as usize;
                let lost = (f.costs.time[l] - self.graph.links[l].len / self.graph.links[l].speed - 1.0).max(0.0);
                (self.world.road_name(a.seg), format!("{} an hour, {lost:.0} s delay, {} waiting", text::number(f.hourly(f.stats.link_flow[l]) as i64), f.stats.queue[l]))
            })
        });
        s.sections.push(Section { name: "Approaches".into(), rows: arms.collect() });
        s.bars_title = "Where the time goes".into();
        s.bars = bars(&self.causes_at(n));
        s.findings = self.diagnose(n);
        Some(s)
    }

    pub fn road_sheet(&self, id: SegId) -> Option<Sheet> {
        let seg = self.world.net.segs().get(id)?;
        let q = self.graph.seg(id)?;
        let r = self.world.net.road(id);
        let f = &self.traffic.flow;
        let mut s = Sheet { title: self.world.road_name(id), subtitle: format!("{}, {}", r.name, self.world.district(seg.curve.at(0.5))), ..Default::default() };
        let hours = |h: Option<(u8, u8)>| h.map_or("at all times".into(), |(a, b)| format!("{a:02}:00 to {b:02}:00"));
        s.add("Road", vec![
            ("Length", text::distance(q.centre.len())),
            ("Lanes", format!("{} one way, {} the other", r.count(true), r.count(false)).replace(", 0 the other", "")),
            ("Limit", format!("{:.0} km/h", self.world.net.limit(id))),
            ("Built by", match seg.owner { lwr_world::Owner::Authority => "The council; you cannot change it", lwr_world::Owner::Skeleton => "Part of the original network", lwr_world::Owner::Player => "You" }.into()),
            ("On", match seg.structure { Structure::Ground => "", Structure::Bridge => "A bridge", Structure::Tunnel => "In a tunnel" }.into()),
            ("Parking", match lwr_world::graph::parking_spaces(&self.world.net, id, q.centre.len()) { 0 => String::new(), n => text::plural(n as usize, "space", "spaces") }),
        ]);
        let mut rows = vec![];
        for (k, dir) in [(0, "Forward"), (1, "Back")] {
            let l = q.links[k];
            if l == NO_IX {
                continue;
            }
            let l = l as usize;
            rows.push((if r.one_way() { "Traffic".to_string() } else { format!("{dir} traffic") }, format!("{} an hour at {}, {} waiting", text::number(f.hourly(f.stats.link_flow[l]) as i64), text::speed(f.stats.link_speed[l]), f.stats.queue[l])));
        }
        s.sections.push(Section { name: "Traffic".into(), rows });
        if !seg.bans.is_empty() {
            let rows = seg.bans.iter().map(|b| {
                let who: Vec<&str> = VehClass::ALL.iter().filter(|c| b.deny.has(**c)).map(|c| c.name()).collect();
                (if b.source == 0 { "Your ban".to_string() } else { "Council rule or closure".into() }, format!("No {} {}", if who.len() > 6 { "general traffic".into() } else { who.join(", ").to_lowercase() }, hours(b.hours)))
            });
            s.sections.push(Section { name: "Restrictions".into(), rows: rows.collect() });
        }
        if let Some(t) = seg.toll {
            let (n, m) = self.toll_users.get(&id).copied().unwrap_or_default();
            s.add("Toll gate", vec![("Car", text::money(Money::from_f64(t.price[0] as f64))), ("Lorry", text::money(Money::from_f64(t.price[2] as f64))), ("Lanes", if t.booths { "Booths" } else { "Free-flow" }.into()), ("Lately", format!("{} vehicles, {}", text::number((n as f64 * self.toll_scale()) as i64), text::money(Money::from_f64(m))))]);
        }
        let mut d = [0.0; DelayCause::COUNT];
        for l in q.links.iter().filter(|l| **l != NO_IX) {
            d.iter_mut().zip(&f.stats.delay[*l as usize]).for_each(|(a, b)| *a += b);
        }
        s.bars_title = "Where the time goes".into();
        s.bars = bars(&d);
        Some(s)
    }

    pub fn stop_sheet(&self, id: StopId) -> Option<Sheet> {
        let t = &self.traffic.transit;
        let x = t.stops.get(id)?;
        let mut s = Sheet { title: x.name.clone(), subtitle: format!("Bus stop on {}", self.world.road_name(x.seg)), ..Default::default() };
        s.add("Stop", vec![
            ("Waiting", text::plural(x.waiting.len(), "simulated passenger", "simulated passengers")),
            ("Longest wait", x.waiting.iter().map(|w| (self.traffic.flow.time - w.since) as f32).reduce(f32::max).map_or(String::new(), text::duration)),
            ("Boarded in all", text::number(x.boarded as i64)),
            ("Layout", if x.bay { "Bay clear of the lane" } else { "Buses stop in the lane" }.into()),
        ]);
        let rows = t.lines.values().filter(|l| l.stops.contains(&id)).map(|l| (l.name.clone(), format!("{}, one about every {}", text::plural(l.running.len(), "bus", "buses"), text::duration(l.headway)))).collect();
        s.sections.push(Section { name: "Lines".into(), rows });
        let people = x.waiting.iter().take(6).filter_map(|w| {
            let a = self.traffic.agents.get(w.who)?;
            let Driver::Resident(p) = a.driver else { return None };
            self.world.buildings.contains(p.home).then(|| {
                let leg = a.legs.get(a.next as usize);
                (person(&self.world, p).name(), leg.map_or(String::new(), |l| format!("{} to {}", cap(l.purpose.text()), place_name(&self.world, l.to))))
            })
        });
        s.sections.push(Section { name: "Who is waiting".into(), rows: people.collect() });
        Some(s)
    }

    pub fn building_sheet(&self, id: BuildingId) -> Option<Sheet> {
        let b = self.world.buildings.get(id)?;
        let place = Place::Building(id);
        let mut s = Sheet { title: b.site.as_ref().map_or_else(|| if b.homes > 0 && b.jobs == 0 { place_name(&self.world, place) } else { names::business(b.kind, b.seed) }, |s| s.1.clone()), subtitle: format!("{}, {}", b.site.as_ref().map_or(b.kind.name(), |s| s.0.name()), self.world.district(b.obb.c)), ..Default::default() };
        let going = |to: bool| self.traffic.flow.veh.values().filter(|v| if to { v.trip.to == place } else { v.trip.from == place }).count();
        s.add("Building", vec![
            ("Homes", if b.homes > 0 { b.homes.to_string() } else { String::new() }),
            ("Jobs", if b.jobs > 0 { text::number(b.jobs as i64) } else { String::new() }),
            ("Visitors a day", if b.visits > 0 { text::number(b.visits as i64) } else { String::new() }),
            ("State", if b.ready > self.now() { format!("Under construction until {}", text::date(Clock { t: b.ready.ceil() })) } else { String::new() }),
            ("Entrance on", if self.world.net.segs().contains(b.seg) { self.world.road_name(b.seg) } else { String::new() }),
        ]);
        s.add("Traffic", vec![("On the way here", text::plural(going(true), "vehicle", "vehicles")), ("Left here", text::plural(going(false), "vehicle", "vehicles"))]);
        if b.homes > 0 {
            let rows = (0..b.homes.min(4)).map(|u| {
                let p = person(&self.world, lwr_people::PersonId { home: id, slot: u * lwr_people::PER_HOME });
                (format!("Home {}", u + 1), format!("The {} family; {}, {}", p.household.surname, p.first, p.role.name().to_lowercase()))
            });
            s.sections.push(Section { name: "Who lives here".into(), rows: rows.collect() });
        }
        let mut area = self.area_rows(AreaMap::index(b.obb.c));
        s.sections.append(&mut area);
        Some(s)
    }
    pub fn area_sheet(&self, p: Vec2) -> Sheet {
        let i = AreaMap::index(p);
        let c = self.world.areas.cells[i];
        Sheet { title: self.world.district(p).into(), subtitle: c.kind.name().into(), sections: self.area_rows(i), ..Default::default() }
    }
    fn area_rows(&self, i: usize) -> Vec<Section> {
        let c = self.world.areas.cells[i];
        let p = AreaMap::centre(i);
        let z = &self.traffic.access[lwr_traffic::zone_of(p)];
        let mut s = Sheet::default();
        let happy = self.growth.content[i];
        let zone = &self.growth.zones[lwr_traffic::zone_of(p)];
        let due = self.growth.drifts.iter().find(|d| d.announced && d.queue.iter().any(|q| q.0 as usize == i));
        s.add("Area", vec![
            ("Density", if c.kind == AreaType::Water { String::new() } else { format!("Level {} of {}", c.level, c.kind.max_level()) }),
            ("Satisfaction", if happy > 0.0 { format!("{:.0}%", happy * 100.0) } else { String::new() }),
            ("Noise and severance", if happy > 0.0 { word(self.growth.noise[i] * 1.6, "Low", "Noticeable", "High") } else { String::new() }),
            ("Journeys", if z.trips > 2.0 { format!("{:.2} times their empty-road time", z.ratio) } else { "Too few to judge".into() }),
            ("Growth pressure", if zone.pressure > self.tuning.growth_threshold { "Rising" } else if zone.pressure < 0.0 { "Falling" } else { "Steady" }.into()),
            ("Parking", format!("{} of {} simulated spaces taken", self.traffic.parked[i], self.traffic.spaces[i])),
            ("Pending", due.map_or(String::new(), |d| format!("{}, from {}", d.title, text::date(Clock { t: d.start as f64 })))),
            ("Latest change", self.growth.changed.iter().rev().find(|x| x.1 as usize == i).map_or(String::new(), |x| format!("{}, {}", cap(&x.2), text::date(Clock { t: x.0 })))),
        ]);
        s.sections
    }

    /// Everyone bound for the same place as this vehicle.
    pub fn same_goal(&self, id: VehId) -> Vec<VehId> {
        let Some(v) = self.traffic.flow.veh.get(id) else { return vec![] };
        let to = v.trip.to;
        self.traffic.flow.veh.iter().filter(|(_, o)| o.trip.to == to).map(|x| x.0).collect()
    }
    /// Line from the driver's day, for the map.
    pub fn day_points(&self, id: VehId) -> Vec<(Vec2, String)> {
        let Some(a) = self.traffic.flow.veh.get(id).and_then(|v| v.trip.agent).and_then(|a| self.traffic.agents.get(a)) else { return vec![] };
        let mut v: Vec<(Vec2, String)> = a.legs.first().map(|l| (place_pos(&self.world, l.from), "Start".to_string())).into_iter().collect();
        v.extend(a.legs.iter().map(|l| (place_pos(&self.world, l.to), format!("{} {}", text::hour(l.hour), l.purpose.text()))));
        v
    }
    /// Share of journeys by each way of travelling this month and last together.
    pub fn mode_shares(&self) -> Vec<(Mode, f32)> {
        let n: Vec<u32> = (0..5).map(|i| self.traffic.modes[0][i] + self.traffic.modes[1][i]).collect();
        let sum = n.iter().sum::<u32>().max(1) as f32;
        Mode::ALL.iter().map(|m| (*m, n[*m as usize] as f32 / sum)).collect()
    }
    /// A quick fingerprint of the vehicle list, for tests.
    pub fn fingerprint(&self) -> u64 {
        self.traffic.flow.veh.keys().fold(self.traffic.flow.hash(), |h, k| hash2(h, k.slot() as u64))
    }
    /// Better timings for a plan at a junction, which may be one still being drawn up.
    pub fn suggest_for(&self, n: NodeId, p: &lwr_world::SignalPlan) -> (lwr_world::SignalPlan, String) {
        lwr_world::signals::suggest(&self.graph, n, p, |c| self.wanted_flow(c), &self.tuning)
    }
    pub fn suggest_timings(&self, n: NodeId) -> Option<(lwr_world::SignalPlan, String)> {
        let Control::Signals(p) = &self.world.net.nodes().get(n)?.control else { return None };
        Some(lwr_world::signals::suggest(&self.graph, n, p, |c| self.wanted_flow(c), &self.tuning))
    }
    /// Streets through a junction that could have a green wave: a road to follow and how many signals it has.
    pub fn wave_streets(&self, n: NodeId) -> Vec<(SegId, usize)> {
        let net = &self.world.net;
        let mut v: Vec<(SegId, usize)> = vec![];
        for s in net.nodes().get(n).map(|n| n.segs().to_vec()).unwrap_or_default() {
            let name = net.seg(s).name;
            let k = lwr_world::signals::on_street(net, n, s);
            if k > 1 && !v.iter().any(|x| net.seg(x.0).name == name) {
                v.push((s, k));
            }
        }
        v
    }
    /// Sets every signal along a street to one cycle, in step with the drive between them.
    pub fn green_wave(&mut self, n: NodeId, s: SegId) -> Result<String, String> {
        let (plans, cycle) = lwr_world::signals::green_wave(&self.world.net, &self.graph, n, s, |c| self.wanted_flow(c), &self.tuning)?;
        let k = plans.len();
        let what = format!("Green wave on {}", self.world.road_name(s));
        self.build(&what, |net, _| {
            for (n, p) in plans {
                net.edit_node(n).control = Control::Signals(p);
            }
            Ok(Default::default())
        })?;
        Ok(format!("{k} signals now share a cycle of {cycle:.0} s, timed for the drive between them."))
    }
    /// Vehicles an hour that want to use a connector: those that got through plus a share of those still queueing.
    fn wanted_flow(&self, c: ConnIx) -> f32 {
        let f = &self.traffic.flow;
        let served = f.hourly(f.stats.conn_flow[c as usize]);
        let from = self.graph.conns[c as usize].from;
        let turns = self.graph.lanes[from as usize].conns.len().max(1) as f32;
        let standing = f.on[from as usize].iter().filter(|v| f.veh[**v].v < 2.0).count() as f32;
        served + f.hourly(standing) / turns
    }
    pub fn spots_of(&self, p: Place) -> Vec<lwr_traffic::Spot> {
        Traffic::spots(&self.world, &self.graph, p, true)
    }
}

fn bars(d: &[f32; DelayCause::COUNT]) -> Vec<Bar> {
    let sum: f32 = d.iter().sum();
    if sum < 5.0 {
        return vec![];
    }
    let mut v: Vec<(f32, DelayCause)> = DelayCause::ALL.iter().map(|c| (d[*c as usize], *c)).filter(|x| x.0 > sum * 0.02).collect();
    v.sort_by(|a, b| b.0.total_cmp(&a.0));
    v.iter().take(5).map(|(t, c)| Bar { name: c.name().into(), share: t / sum, value: format!("{:.0}%", t / sum * 100.0) }).collect()
}
