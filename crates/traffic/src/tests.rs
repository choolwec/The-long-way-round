use crate::*;
use lwr_core::*;
use lwr_people::{Place, Purpose, Traits};
use lwr_world::graph::ConflictKind;
use lwr_world::{LaneGraph, Network, Owner, Terrain, template};

struct Rig {
    net: Network,
    g: LaneGraph,
    t: Tuning,
    f: Flow,
    ins: Vec<u32>,
    outs: Vec<u32>,
    r: Rng,
    pub done: u32,
    sent: u32,
    overlaps: u32,
    red: u32,
    touching: u32,
    longest: f32,
    lost: u32,
    detail: bool,
    classes: [f32; 4],
}
impl Rig {
    fn new(net: Network, seed: u64) -> Self {
        let t = Tuning::default();
        let g = LaneGraph::build(&net, &Terrain::flat(), &t);
        let f = Flow::new(&g, &net, seed);
        let dead = |n: NodeId| net.node(n).segs().len() == 1;
        let ins = (0..g.links.len() as u32).filter(|l| dead(g.links[*l as usize].from)).collect();
        let outs = (0..g.links.len() as u32).filter(|l| dead(g.links[*l as usize].to)).collect();
        Self { net, g, t, f, ins, outs, r: Rng::new(seed), done: 0, sent: 0, overlaps: 0, red: 0, touching: 0, longest: 0.0, lost: 0, detail: true, classes: [0.8, 0.1, 0.1, 0.0] }
    }
    fn template(id: &str, seed: u64) -> Self {
        let mut net = Network::default();
        let t = template::find(id).unwrap();
        let p = template::Params { scale: 1.0, angle: 0.0, arms: t.arms.map_or(4, |a| a[0]), roads: Default::default(), elev: 0.0 };
        template::place(&mut net, &Terrain::flat(), &Tuning::default(), t, &p, Vec2::ZERO, None).unwrap();
        Self::new(net, seed)
    }
    fn vehicle(&mut self, from: u32, to: u32) -> Option<VehId> {
        let class = [VehClass::Car, VehClass::Van, VehClass::Lorry, VehClass::Motorbike][self.r.weighted(&self.classes)];
        let traits = Traits { patience: self.r.f32(), risk: self.r.f32(), knowledge: self.r.f32(), value_of_time: 90.0 };
        let seed = self.r.u64();
        let goal = Spot { link: to, s: self.g.links[to as usize].len - 3.0 };
        let p = Profile { class, value_of_time: 90.0, knowledge: traits.knowledge, seed, fuel_per_km: 3.0 };
        let route = self.f.costs.find(&self.g, &[Spot { link: from, s: 1.0 }], &[goal], &p, None)?;
        let lanes = self.g.links[from as usize].lanes.clone();
        let lane = lanes.start + self.r.below(lanes.len()) as u32;
        let place = Place::Gateway(self.g.links[from as usize].from);
        let mut v = Vehicle::new(class, seed, traits, route, (lane, 0.0), goal, Trip::new(Driver::Hired(seed), Purpose::Through, place, place, 0.0));
        if !self.g.open[lane as usize].has(class) {
            return None;
        }
        v.s = v.len + 0.5;
        v.v = self.g.lanes[lane as usize].speed * 0.6;
        self.f.has_gap(lane, v.s, v.len + 6.0).then(|| {
            self.sent += 1;
            self.f.insert(v)
        })
    }
    /// `rate`: vehicles an hour on each road in.
    fn run(&mut self, seconds: f32, rate: f32) {
        let env = Env { hour: 12.0, weather: Weather::Clear, focus: self.detail.then_some(Vec2::ZERO) };
        for k in 0..(seconds / self.t.dt) as u32 {
            for i in 0..self.ins.len() {
                if self.r.chance(rate / 3600.0 * self.t.dt) {
                    let to = *self.r.pick(&self.outs.clone());
                    if self.g.links[to as usize].seg != self.g.links[self.ins[i] as usize].seg {
                        self.vehicle(self.ins[i], to);
                    }
                }
            }
            self.step(&env, k % 5 == 0);
        }
    }
    fn step(&mut self, env: &Env, look: bool) {
        let nl = self.g.lanes.len() as u32;
        let was: Vec<(VehId, u32)> = self.f.veh.iter().filter(|x| x.1.track < nl).map(|(k, v)| (k, v.track)).collect();
        for e in self.f.step(&self.g, &self.net, &self.t, env) {
            match e {
                Event::Arrived(id) => {
                    self.f.remove(id);
                    self.done += 1;
                }
                Event::Lost(id) => {
                    self.lost += 1;
                    assert!(self.f.reroute(&self.g, id, 3.0, true));
                }
                _ => {}
            }
        }
        for (id, _) in was {
            if let Some(v) = self.f.veh.get(id)
                && v.track >= nl
            {
                let c = &self.g.conns[(v.track - nl) as usize];
                if let Some(l) = self.f.lights.get(&c.node)
                    && (l.phase == Phase::Red || c.green & 1 << l.stage == 0)
                    && v.s < 3.0
                {
                    self.red += 1;
                }
            }
        }
        self.longest = self.f.veh.values().map(|v| v.wait).fold(self.longest, f32::max);
        if look {
            for list in &self.f.on {
                for w in list.windows(2) {
                    let (a, b) = (&self.f.veh[w[0]], &self.f.veh[w[1]]);
                    if !a.slim() && !b.slim() && b.s > a.s - a.len + 0.05 {
                        self.overlaps += 1;
                    }
                }
            }
            // Bodies touching inside junctions.
            for (i, c) in self.g.conns.iter().enumerate() {
                for k in c.conflicts.iter().filter(|k| k.other > i as u32 && k.kind == ConflictKind::Cross) {
                    for a in &self.f.on[nl as usize + i] {
                        for b in &self.f.on[(nl + k.other) as usize] {
                            let (a, b) = (&self.f.veh[*a], &self.f.veh[*b]);
                            let bx = |v: &Vehicle| {
                                let (p, d) = self.f.pos(&self.g, v);
                                lwr_core::geom::Obb { c: p.truncate(), dir: d, half: vec2(v.len * 0.5 - 0.3, v.class.size().1 * 0.5 - 0.2) }
                            };
                            if bx(a).overlaps(&bx(b)) {
                                self.touching += 1;
                            }
                        }
                    }
                }
            }
        }
        assert_eq!(self.sent as usize, self.done as usize + self.f.count());
        assert_eq!(self.f.on.iter().map(|l| l.len()).sum::<usize>(), self.f.count());
    }
    /// Prints who stands at each line and why.
    fn dump(&self) {
        let nl = self.g.lanes.len();
        for (i, on) in self.f.on.iter().enumerate() {
            let Some(v) = on.first().map(|v| &self.f.veh[*v]) else { continue };
            let what = if i < nl {
                let l = &self.g.lanes[i];
                format!("lane {i} link {} len {:.0} {:?}", l.link, l.len, self.g.links[l.link as usize].class)
            } else {
                let c = &self.g.conns[i - nl];
                format!("   conn {} {}->{} len {:.0} rank {} {:?}", i - nl, c.from, c.to, c.len, c.rank, c.turn)
            };
            println!("  {what}: {} on; s {:.1} v {:.1} wait {:.0} {:?} pass {} next {:?} risk {:.2} len {:.0}", on.len(), v.s, v.v, v.wait, v.cause, v.pass as i32, v.next_link(), v.traits.risk, v.len);
        }
    }
    fn report(&self) -> String {
        format!("sent {:4} done {:4} left {:3} overlaps {} red {} touching {:3} lost {:3} longest wait {:3.0} s, mean speed {:.1}", self.sent, self.done, self.f.count(), self.overlaps, self.red, self.touching, self.lost, self.longest, self.f.stats.vehicle_metres / self.f.stats.drive_seconds)
    }
}

#[test]
fn a_lane_carries_a_realistic_flow() {
    for detail in [true, false] {
        let mut net = Network::default();
        let r = net.lib.ix("local_2");
        let (a, b) = (net.add_node(vec2(-900.0, 0.0), 0.0), net.add_node(vec2(900.0, 0.0), 0.0));
        net.add_seg(a, b, Bezier::line(vec2(-900.0, 0.0), vec2(900.0, 0.0)), r, Owner::Player);
        let mut rig = Rig::new(net, 1);
        rig.t.detail_radius = 3000.0;
        rig.classes = [1.0, 0.0, 0.0, 0.0];
        rig.detail = detail;
        let (i, o) = (rig.ins[0], rig.g.links.iter().position(|l| l.to == b).unwrap() as u32);
        let i = if rig.g.links[i as usize].from == a { i } else { rig.ins[1] };
        let env = Env { hour: 12.0, weather: Weather::Clear, focus: detail.then_some(Vec2::ZERO) };
        // A standing queue set off by a green light: time vehicles 5 to 45 over a line.
        let mut s = 600.0;
        while rig.f.count() < 60 {
            if let Some(id) = rig.vehicle(i, o) {
                let v = &mut rig.f.veh[id];
                (v.s, v.v) = (s, 0.0);
                s -= v.len + 2.0;
            }
        }
        let track = rig.g.links[i as usize].lanes.start as usize;
        let (mut from, mut to, mut k) = (0, 0, 0);
        while to == 0 {
            rig.step(&env, k % 5 == 0);
            k += 1;
            let past = rig.f.on[track].iter().filter(|v| rig.f.veh[**v].s > 620.0).count() + rig.done as usize;
            if past >= 5 && from == 0 {
                from = k;
            }
            if past >= 45 {
                to = k;
            }
        }
        let flow = 40.0 * 3600.0 / ((to - from) as f32 * rig.t.dt);
        println!("detail {detail}: {flow:.0} vehicles an hour; {}", rig.report());
        assert!((1500.0..2200.0).contains(&flow) && rig.overlaps == 0);
    }
}

#[test]
fn templates_carry_moderate_traffic() {
    let mut bad = vec![];
    let which = std::env::var("T").ok();
    for t in template::library().iter().filter(|t| which.as_ref().is_none_or(|w| t.id.contains(w.as_str()))) {
        let mut rig = Rig::template(&t.id, 7);
        rig.run(900.0, std::env::var("RATE").map_or(330.0, |r| r.parse().unwrap()));
        let line = format!("{:24} {}", t.id, rig.report());
        println!("{line}");
        if std::env::var("DUMP").is_ok() {
            rig.dump();
        }
        if rig.overlaps + rig.red > 0 || rig.longest > 150.0 || rig.f.count() > rig.sent as usize / 3 || rig.touching > 20 {
            bad.push(line);
        }
    }
    assert!(bad.is_empty(), "\n{}", bad.join("\n"));
}

#[test]
fn same_seed_same_result() {
    let go = || {
        let mut r = Rig::template("s_x", 11);
        r.run(120.0, 500.0);
        r.f.hash()
    };
    assert_eq!(go(), go());
}

fn city(seed: u64) -> (lwr_world::World, LaneGraph, Tuning, lwr_people::Directory, Traffic) {
    static W: std::sync::OnceLock<lwr_world::World> = std::sync::OnceLock::new();
    let w = W.get_or_init(|| lwr_world::World::generate(3)).clone();
    let t = Tuning::default();
    let g = LaneGraph::build(&w.net, &w.terrain, &t);
    let d = lwr_people::Directory::new(&w, 0.0);
    let mut s = Traffic::new(&w, &g, &t, &d, seed);
    s.clock = 0.27;
    (w, g, t, d, s)
}
fn drive(s: &mut Traffic, w: &lwr_world::World, g: &LaneGraph, t: &Tuning, dir: &lwr_people::Directory, secs: f32) -> Vec<Note> {
    let mut v = vec![];
    for _ in 0..(secs / t.dt) as u32 {
        let hour = (s.clock.fract() * 24.0) as f32;
        v.extend(s.step(&Ctx { w, g, t, dir, hour, weather: Weather::Clear, focus: None }));
    }
    v
}

#[test]
fn a_bus_line_carries_people() {
    let (w, g, t, d, mut s) = city(1);
    let ids: Vec<StopId> = [(-700.0, 0.0), (-100.0, 50.0), (500.0, 0.0), (100.0, -600.0)].iter().map(|p: &(f32, f32)| {
        // The nearest street that will take a stop.
        (0..40).find_map(|k| s.transit.add_stop(&g, &w.net, "Stop".into(), vec2(p.0, p.1) + Vec2::from_angle(k as f32) * k as f32 * 5.0).ok()).unwrap()
    }).collect();
    let line = s.transit.add_line("Line 1".into(), [200, 40, 40], ids, 6, 6.0).unwrap();
    drive(&mut s, &w, &g, &t, &d, 700.0);
    println!("modes {:?} waiting {:?} aboard {:?}", s.modes, s.transit.stops.values().map(|x| x.waiting.len()).collect::<Vec<_>>(), s.transit.aboard);
    let l = &s.transit.lines[line];
    println!("{} riders, {:.0} ZMW, round {:.0} s, headway {:.0} s, {} buses, {:?}", l.riders_month + l.riders_last, l.income, l.round, l.headway, l.running.len(), l.trouble);
    assert!(l.running.len() == 6 && l.income > 0.0 && l.trouble.is_none());
}

#[test]
fn the_city_survives_a_rebuild_and_a_save() {
    let (mut w, g, t, d, mut s) = city(2);
    drive(&mut s, &w, &g, &t, &d, 150.0);
    let before = s.flow.count();
    assert!(before > 300, "{before}");
    // Take out a dozen busy streets while cars are on them.
    let gone: Vec<SegId> = w.net.segs().iter().filter(|(_, x)| x.owner != Owner::Authority).map(|x| x.0).filter(|s| w.net.road(*s).class == lwr_world::RoadClass::Local).step_by(90).take(12).collect();
    for x in &gone {
        w.net.remove_seg(*x);
    }
    w.after_edit(&[]);
    let g2 = LaneGraph::build(&w.net, &w.terrain, &t);
    let x = Ctx { w: &w, g: &g2, t: &t, dir: &d, hour: 9.0, weather: Weather::Clear, focus: None };
    s.rebuild(&g, &x);
    assert!(s.flow.count() > before * 8 / 10, "{} of {before}", s.flow.count());
    drive(&mut s, &w, &g2, &t, &d, 30.0);
    let file = lwr_core::save::encode(&s).unwrap();
    let mut copy: Traffic = lwr_core::save::decode(&file).unwrap();
    copy.attach(&w, &g2);
    println!("save {} kB for {} vehicles and {} people", file.len() / 1000, s.flow.count(), s.agents.len());
    drive(&mut s, &w, &g2, &t, &d, 30.0);
    drive(&mut copy, &w, &g2, &t, &d, 30.0);
    assert_eq!(s.flow.hash(), copy.flow.hash());
}

#[test]
fn an_ambulance_gets_there_and_goes_home() {
    let (w, g, t, d, mut s) = city(3);
    drive(&mut s, &w, &g, &t, &d, 60.0);
    let from = w.buildings.iter().find(|(_, b)| matches!(b.site, Some((lwr_world::SiteKind::Hospital, _)))).unwrap().0;
    let link = (0..g.links.len() as u32).find(|l| g.links[*l as usize].len > 80.0 && g.lanes[g.links[*l as usize].lanes.start as usize].path.pos(20.0).length() < 500.0).unwrap();
    let id = IncidentId::default();
    let x = Ctx { w: &w, g: &g, t: &t, dir: &d, hour: 9.0, weather: Weather::Clear, focus: None };
    assert!(s.dispatch(&x, VehClass::Emergency, Place::Building(from), Spot { link, s: 40.0 }, id, 4));
    let notes = drive(&mut s, &w, &g, &t, &d, 400.0);
    assert!(notes.iter().any(|n| matches!(n, Note::OnScene { .. })));
    s.stand_down(&x, id);
    drive(&mut s, &w, &g, &t, &d, 400.0);
    assert!(!s.flow.veh.values().any(|v| v.class == VehClass::Emergency));
}

/// Prints served traffic and delay for common junctions under rising load. Run by hand with `--ignored --nocapture`.
#[test]
#[ignore]
fn junction_capacities() {
    use lwr_world::signals::{PlanStyle, plan_for};
    use rayon::prelude::*;
    let kinds: [(&str, &str, PlanStyle); 9] = [
        ("s_x", "coll_2", PlanStyle::Simple),
        ("s_x", "coll_2_med", PlanStyle::Simple),
        ("s_x", "art_4_plain", PlanStyle::Simple),
        ("s_x", "art_4", PlanStyle::Simple),
        ("s_x", "art_6", PlanStyle::Simple),
        ("s_x", "art_6", PlanStyle::ProtectedRight),
        ("r_1", "coll_2", PlanStyle::Simple),
        ("r_2", "art_4", PlanStyle::Simple),
        ("r_3", "art_6", PlanStyle::Simple),
    ];
    let lines: Vec<String> = kinds
        .par_iter()
        .map(|(id, road, style)| {
            let mut s = format!("{id:5} {road:12} {style:?}: ");
            for rate in [300.0, 500.0, 700.0, 900.0, 1200.0] {
                let mut net = Network::default();
                let t = template::find(id).unwrap();
                let roads = [("arm".to_string(), net.lib.ix(road))].into();
                let p = template::Params { roads, ..Default::default() };
                template::place(&mut net, &Terrain::flat(), &Tuning::default(), t, &p, Vec2::ZERO, None).unwrap();
                let g = LaneGraph::build(&net, &Terrain::flat(), &Tuning::default());
                let hub: Vec<NodeId> = net.nodes().iter().filter(|n| matches!(n.1.control, lwr_world::Control::Signals(_))).map(|n| n.0).collect();
                for n in hub {
                    let mut plan = plan_for(&g, n, *style, false);
                    plan.actuated = true;
                    net.edit_node(n).control = lwr_world::Control::Signals(plan);
                }
                let mut r = Rig::new(net, 3);
                r.run(300.0, rate);
                let (d0, l0, m0) = (r.done, r.f.stats.delay_seconds, r.sent);
                r.run(600.0, rate);
                s += &format!("{:>4.0}: out {:4} in {:4} loss {:3.0}s | ", rate * 4.0, (r.done - d0) * 6, (r.sent - m0) * 6, (r.f.stats.delay_seconds - l0) as f32 / (r.done - d0).max(1) as f32);
            }
            s
        })
        .collect();
    println!("{}", lines.join("\n"));
}
