use crate::graph::*;
use crate::signals::*;
use crate::*;
use lwr_core::*;

fn star(net: &mut Network, roads: &[&str], len: f32) -> (NodeId, Vec<SegId>) {
    let c = net.add_node(vec2(0.0, 0.0), 0.0);
    let k = roads.len();
    let segs = (0..k)
        .map(|i| {
            let d = Vec2::from_angle(i as f32 / k as f32 * std::f32::consts::TAU) * len;
            let o = net.add_node(d, 0.0);
            let r = net.lib.ix(roads[i]);
            net.add_seg(o, c, Bezier::line(d, vec2(0.0, 0.0)), r, Owner::Player)
        })
        .collect();
    (c, segs)
}
fn graph(net: &Network) -> LaneGraph {
    net.check().unwrap();
    let g = LaneGraph::build(net, &Terrain::flat(), &Tuning::default());
    assert_eq!(faults(&g, net), Vec::<String>::new());
    g
}

#[test]
fn crossroads_has_every_turn_and_drives_on_the_left() {
    let mut net = Network::default();
    let (c, _) = star(&mut net, &["local_2"; 4], 100.0);
    let g = graph(&net);
    let j = g.junction(c).unwrap();
    assert_eq!(j.conns.len(), 12);
    for t in [Turn::Left, Turn::Ahead, Turn::Right] {
        assert_eq!(j.conns.iter().filter(|x| g.conns[**x as usize].turn == t).count(), 4);
    }
    // Left turns are the short ones when driving on the left.
    let mean = |t: Turn| g.conns.iter().filter(|x| x.node == c && x.turn == t).map(|x| x.len).sum::<f32>();
    assert!(mean(Turn::Left) < mean(Turn::Right));
    // Opposing right turn must give way to the vehicle going ahead.
    let right = g.conns.iter().find(|x| x.node == c && x.turn == Turn::Right && x.rank < 4).unwrap();
    assert!(right.conflicts.iter().any(|x| g.conns[x.other as usize].rank < right.rank));
    // The eastbound lane of a west-east road lies north of the centre line.
    let l = g.lanes.iter().find(|l| l.path.start_dir().x > 0.9).unwrap();
    assert!(l.path.pos(10.0).y > 0.5);
}

#[test]
fn major_road_goes_first() {
    let mut net = Network::default();
    let (c, s) = star(&mut net, &["art_4", "local_2", "art_4", "local_2"], 150.0);
    let g = graph(&net);
    for x in g.conns.iter().filter(|x| x.node == c) {
        let major = g.lanes[x.from as usize].seg == s[0] || g.lanes[x.from as usize].seg == s[2];
        assert_eq!(x.rank < 4, major);
    }
}

#[test]
fn split_heal_and_undo_restore_the_network() {
    let mut net = Network::default();
    let (_, s) = star(&mut net, &["local_2"; 3], 100.0);
    let before = lwr_core::save::encode(&net).unwrap();
    net.begin();
    let (n, _) = net.split(s[0], 0.4);
    let u = net.commit();
    net.check().unwrap();
    assert_eq!(net.segs().len(), 4);
    let redo = net.revert(u);
    net.check().unwrap();
    assert_eq!(net.segs().len(), 3);
    net.revert(redo);
    assert_eq!(net.segs().len(), 4);
    assert!(net.heal(n));
    net.check().unwrap();
    assert_eq!(net.segs().len(), 3);
    assert!(lwr_core::save::decode::<Network>(&before).unwrap().check().is_ok());
}

#[test]
fn ramp_merges_and_diverges() {
    let mut net = Network::default();
    let (m, r) = (net.lib.ix("mway_4"), net.lib.ix("ramp_1"));
    let w = net.add_node(vec2(-400.0, 0.0), 0.0);
    let c = net.add_node(vec2(0.0, 0.0), 0.0);
    let e = net.add_node(vec2(400.0, 0.0), 0.0);
    let on = net.add_node(vec2(-150.0, 80.0), 0.0);
    let off = net.add_node(vec2(150.0, 80.0), 0.0);
    net.add_seg(w, c, Bezier::line(vec2(-400.0, 0.0), vec2(0.0, 0.0)), m, Owner::Player);
    net.add_seg(c, e, Bezier::line(vec2(0.0, 0.0), vec2(400.0, 0.0)), m, Owner::Player);
    let ramp_on = net.add_seg(on, c, Bezier::line(vec2(-150.0, 80.0), vec2(0.0, 0.0)), r, Owner::Player);
    let ramp_off = net.add_seg(c, off, Bezier::line(vec2(0.0, 0.0), vec2(150.0, 80.0)), r, Owner::Player);
    let g = graph(&net);
    let lane = |c: &Conn, from: bool| &g.lanes[if from { c.from } else { c.to } as usize];
    dump(&g, c);
    // Joining traffic only goes east, into the kerb lane; westbound traffic never crosses to the ramp.
    let joins: Vec<_> = g.conns.iter().filter(|x| lane(x, true).seg == ramp_on).collect();
    assert!(joins.iter().all(|x| lane(x, false).path.start_dir().x > 0.5));
    assert!(joins.iter().filter(|x| lane(x, false).seg != ramp_off).all(|x| lane(x, false).idx == 0 && x.rank >= 8));
    for x in g.conns.iter().filter(|x| lane(x, false).seg == ramp_off) {
        assert!(lane(x, true).path.end_dir().x > 0.5 && lane(x, true).idx == 0);
    }
}

#[test]
fn lane_arrows_and_bans_are_obeyed() {
    let mut net = Network::default();
    let (c, s) = star(&mut net, &["art_4"; 4], 150.0);
    net.edit_seg(s[0]).rules = vec![LaneRule { arrows: Some(Turn::Left.bit()), ..Default::default() }, LaneRule { arrows: Some(Turn::Ahead.bit()), ..Default::default() }];
    net.edit_node(c).bans.push((s[1], s[3]));
    let g = graph(&net);
    for x in g.conns.iter().filter(|x| x.node == c) {
        let (f, t) = (&g.lanes[x.from as usize], &g.lanes[x.to as usize]);
        if f.seg == s[0] {
            assert_eq!(x.turn, if f.idx == 0 { Turn::Left } else { Turn::Ahead });
        }
        assert!(!(f.seg == s[1] && t.seg == s[3]));
    }
}

#[test]
fn bus_lanes_only_take_buses_and_hours_apply() {
    let mut net = Network::default();
    let (_, s) = star(&mut net, &["art_4_bus", "art_4_bus", "art_4_bus", "art_4_bus"], 150.0);
    net.edit_seg(s[0]).bans.push(Ban { deny: VehClass::Lorry.mask(), hours: Some((7, 19)), source: 0 });
    let mut g = graph(&net);
    let kerb = g.lanes.iter().position(|l| l.seg == s[0] && l.idx == 0).unwrap();
    assert!(g.open[kerb].has(VehClass::Bus) && !g.open[kerb].has(VehClass::Car));
    let mid = kerb + 1;
    g.set_hour(8.0);
    assert!(!g.open[mid].has(VehClass::Lorry) && g.open[mid].has(VehClass::Car));
    g.set_hour(22.0);
    assert!(g.open[mid].has(VehClass::Lorry));
}

#[test]
fn signal_plans_serve_every_movement() {
    for roads in [vec!["art_4"; 4], vec!["art_6"; 4], vec!["coll_2"; 3]] {
        for style in [PlanStyle::Simple, PlanStyle::ProtectedRight, PlanStyle::Split] {
            let mut net = Network::default();
            let (c, _) = star(&mut net, &roads, 200.0);
            let plan = plan_for(&graph(&net), c, style, true);
            net.edit_node(c).control = Control::Signals(plan.clone());
            let g = graph(&net);
            assert!(g.conns.iter().filter(|x| x.node == c).all(|x| x.green != 0), "{roads:?} {style:?}");
            let (p, why) = suggest(&g, c, &plan, |_| 300.0, &Tuning::default());
            assert!(p.stages.iter().all(|s| s.green >= 6.0) && why.contains("Cycle"));
        }
    }
}
pub fn dump(g: &LaneGraph, n: NodeId) {
    for x in g.conns.iter().filter(|x| x.node == n) {
        let (f, t) = (&g.lanes[x.from as usize], &g.lanes[x.to as usize]);
        println!("{:?}.{}{} -> {:?}.{} {:?} rank {} len {:.0} v {:.0} conflicts {}", f.seg, if f.forward { 'f' } else { 'b' }, f.idx, t.seg, t.idx, x.turn, x.rank, x.len, x.speed, x.conflicts.len());
    }
}

/// Links reachable from a link without turning back at an open end.
fn reach(g: &LaneGraph, from: u32, stop: &[NodeId]) -> Vec<bool> {
    let mut seen = vec![false; g.links.len()];
    let mut q = vec![from];
    while let Some(l) = q.pop() {
        if !std::mem::replace(&mut seen[l as usize], true) && !stop.contains(&g.links[l as usize].to) {
            q.extend(g.links[l as usize].outs.iter().filter(|o| o.2.has(VehClass::Car)).map(|o| o.0));
        }
    }
    seen
}
/// Roads that cross at the same height without a junction.
fn level_clashes(net: &Network, g: &LaneGraph) -> Vec<String> {
    closer_than(4.0, net, g).into_iter().map(|x| x.2).collect()
}
fn closer_than(apart: f32, net: &Network, g: &LaneGraph) -> Vec<(SegId, SegId, String)> {
    let mut bad = vec![];
    for (a, s) in net.segs().iter() {
        for b in g.grid.query(&lwr_core::grid::Aabb::of(s.curve.0)) {
            let o = net.seg(b);
            if b <= a || [o.a, o.b].iter().any(|n| *n == s.a || *n == s.b) {
                continue;
            }
            let (p, q) = (&g.seg(a).unwrap().centre, &g.seg(b).unwrap().centre);
            if let Some((x, y)) = p.crossing(q)
                && (p.at(x).z - q.at(y).z).abs() < apart
            {
                bad.push((a, b, format!("{} x {} at {:?} ({:.1} m apart)", net.road(a).id, net.road(b).id, p.pos(x).round(), p.at(x).z - q.at(y).z)));
            }
        }
    }
    bad
}
fn check_template(t: &template::Template, p: &template::Params) -> Result<(), String> {
    let mut net = Network::default();
    let ground = Terrain::flat();
    let tune = Tuning::default();
    let placed = template::place(&mut net, &ground, &tune, t, p, vec2(0.0, 0.0), None)?;
    net.check()?;
    let g = LaneGraph::build(&net, &ground, &tune);
    let f = faults(&g, &net);
    if !f.is_empty() {
        return Err(f[..f.len().min(3)].join("; "));
    }
    let clash = level_clashes(&net, &g);
    if !clash.is_empty() {
        return Err(clash.join("; "));
    }
    let ins: Vec<u32> = (0..g.links.len() as u32).filter(|l| placed.ports.contains(&g.links[*l as usize].from)).collect();
    let outs: Vec<u32> = (0..g.links.len() as u32).filter(|l| placed.ports.contains(&g.links[*l as usize].to)).collect();
    let mut missing = 0;
    let mut names = String::new();
    for i in &ins {
        let seen = reach(&g, *i, &placed.ports);
        for o in outs.iter().filter(|o| g.links[**o as usize].to != g.links[*i as usize].from) {
            if !seen[*o as usize] {
                missing += 1;
                let at = |n| net.node(n).pos.round();
                names += &format!(" {}->{}", at(g.links[*i as usize].from), at(g.links[*o as usize].to));
            }
        }
    }
    if (missing > 0) != t.partial {
        return Err(format!("{missing} journeys between arms are impossible:{names}"));
    }
    if let Some(c) = net.segs().iter().map(|(s, x)| (s, x.curve.min_radius())).find(|c| c.1 < 7.0) {
        return Err(format!("curve radius {:.1} m on {} at {:?}", c.1, net.road(c.0).id, net.seg(c.0).curve.at(0.5).round()));
    }
    Ok(())
}

#[test]
fn every_template_builds_and_joins_its_arms() {
    let lib = template::library();
    assert!(lib.len() >= 45, "{}", lib.len());
    let mut bad = vec![];
    for t in lib {
        let arms = t.arms.map_or(vec![4], |[_, a, b]| (a..=b).collect());
        for n in arms {
            for scale in t.size {
                let p = template::Params { scale, angle: 0.3, arms: n, ..Default::default() };
                if let Err(e) = check_template(t, &p) {
                    bad.push(format!("{} x{scale} arms {n}: {e}", t.id));
                    break;
                }
            }
        }
    }
    assert!(bad.is_empty(), "\n{}", bad.join("\n"));
}

#[test]
fn adaptive_templates_replace_a_live_junction() {
    let mut bad = vec![];
    for t in template::library().iter().filter(|t| t.adaptive) {
        let mut net = Network::default();
        let (c, _) = star(&mut net, &["coll_2"; 4], 160.0);
        let mut p = template::Params { scale: 1.0, arms: 4, ..Default::default() };
        net.begin();
        let mut r = template::place(&mut net, &Terrain::flat(), &Tuning::default(), t, &p, vec2(0.0, 0.0), Some(c));
        // A refusal that names a size must be right about it.
        if let Some(size) = r.as_ref().err().and_then(|e| e.split("size to ").nth(1)).and_then(|e| e.split('×').next()).and_then(|x| x.parse().ok()) {
            p.scale = size;
            r = template::place(&mut net, &Terrain::flat(), &Tuning::default(), t, &p, vec2(0.0, 0.0), Some(c));
        }
        let u = net.commit();
        if let Err(e) = r.map(|_| ()).and_then(|_| net.check()) {
            bad.push(format!("{}: {e}", t.id));
            continue;
        }
        let g = LaneGraph::build(&net, &Terrain::flat(), &Tuning::default());
        let ends: Vec<u32> = (0..g.links.len() as u32).filter(|l| net.node(g.links[*l as usize].from).segs().len() == 1).collect();
        if ends.len() != 4 || !faults(&g, &net).is_empty() {
            bad.push(format!("{}: {} ends, {:?}", t.id, ends.len(), faults(&g, &net).first()));
        }
        if ends.iter().any(|e| reach(&g, *e, &[]).iter().filter(|x| **x).count() < 6) {
            bad.push(format!("{}: arms not joined", t.id));
        }
        net.revert(u);
        net.check().unwrap();
        assert_eq!(net.segs().len(), 4, "{} undoes cleanly", t.id);
    }
    assert!(bad.is_empty(), "\n{}", bad.join("\n"));
}

fn plan(net: &Network, road: &str, a: Anchor, b: Anchor) -> RoadPlan {
    RoadPlan { road: net.lib.ix(road), a, b, bend: None, elev: (0.0, 0.0), structure: None }
}
use crate::edit::*;

#[test]
fn crossing_roads_join_and_bridges_do_not() {
    let t = Terrain::flat();
    let mut net = Network::default();
    let p = plan(&net, "coll_2", Anchor::Free(vec2(-200.0, 0.0)), Anchor::Free(vec2(200.0, 0.0)));
    build_road(&mut net, &t, &p).unwrap();
    let p = plan(&net, "local_2", Anchor::Free(vec2(0.0, -100.0)), Anchor::Free(vec2(0.0, 100.0)));
    let r = build_road(&mut net, &t, &p).unwrap();
    assert_eq!((r.segs.len(), net.segs().len()), (2, 4));
    let mut p = plan(&net, "local_2", Anchor::Free(vec2(80.0, -100.0)), Anchor::Free(vec2(80.0, 100.0)));
    p.elev = (7.0, 7.0);
    assert_eq!(build_road(&mut net, &t, &p).unwrap().segs.len(), 1);
    graph(&net);
    let m = plan(&net, "mway_4", Anchor::Free(vec2(-80.0, -100.0)), Anchor::Free(vec2(-80.0, 100.0)));
    // A motorway takes the crossing away: nothing joins it at its own level.
    let r = build_road(&mut net, &t, &m).unwrap();
    assert_eq!((r.segs.len(), r.taken.len()), (1, 1));
    graph(&net);
    assert!(r.notes[0].contains("roads end"));
}

#[test]
fn a_new_road_takes_the_place_of_the_old_one_under_it() {
    let t = Terrain::flat();
    let mut net = Network::default();
    let mut line = |road: &str, a: Vec2, b: Vec2| {
        let p = plan(&net, road, Anchor::Free(a), Anchor::Free(b));
        build_road(&mut net, &t, &p).unwrap()
    };
    // A street with two side streets, one on either side.
    line("local_2", vec2(-200.0, 0.0), vec2(200.0, 0.0));
    line("local_2", vec2(-60.0, 0.0), vec2(-60.0, 120.0));
    line("local_2", vec2(60.0, 0.0), vec2(60.0, -120.0));
    // A wider one drawn over it, a little out of line.
    let r = line("art_4", vec2(-200.0, 2.0), vec2(200.0, -2.0));
    assert!(!r.taken.is_empty());
    let g = graph(&net);
    let old = net.lib.ix("local_2");
    assert!(net.segs().values().filter(|s| s.road == old).all(|s| s.curve.dir(0.5).y.abs() > 0.9), "only the side streets are left");
    let from = |p: Vec2| g.links.iter().position(|l| net.node(l.from).pos.distance(p) < 3.0).unwrap() as u32;
    let seen = reach(&g, from(vec2(-60.0, 120.0)), &[]);
    assert!(seen.iter().all(|x| *x), "the side streets reach everything");
}

/// Roads and layouts put down anywhere in a real city: never refused because of what is there, and nothing is left broken.
fn put_anywhere(part: u64) {
    let mut w = World::generate(1);
    let mut r = Rng::new(40 + part);
    let kinds = ["local_2", "coll_2", "art_4", "art_6", "mway_4", "art_1way_3"];
    let mut said: std::collections::BTreeMap<String, usize> = Default::default();
    let (mut done, mut cut) = (0, 0);
    let mut own: Vec<SegId> = vec![];
    let was = closer_than(2.9, &w.net, &LaneGraph::build(&w.net, &w.terrain, &Tuning::default())).len();
    for i in 0..45 {
        let ids: Vec<SegId> = w.net.segs().keys().collect();
        let near = w.net.seg(*r.pick(&ids)).curve.at(0.5) + vec2(r.range(-60.0, 60.0), r.range(-60.0, 60.0));
        let far = near + Vec2::from_angle(r.range(0.0, 6.28)) * r.range(30.0, 420.0);
        w.net.begin();
        let what;
        let b = if r.chance(0.55) {
            let g = LaneGraph::build(&w.net, &w.terrain, &Tuning::default());
            let reach = if r.chance(0.5) { 9.0 } else { 0.5 };
            let mut p = plan(&w.net, *r.pick(&kinds), Anchor::snap(&w.net, &g, near, reach), Anchor::snap(&w.net, &g, far, reach));
            if r.chance(0.3) {
                p.bend = Some((near + far) * 0.5 + (far - near).perp() * r.range(-0.4, 0.4));
            }
            if r.chance(0.15) {
                p.elev = (r.range(-9.0, 9.0), r.range(-9.0, 9.0));
            }
            what = format!("{p:?}");
            build_road(&mut w.net, &w.terrain, &p)
        } else if r.chance(0.3) {
            let road = w.net.lib.ix(*r.pick(&["local_2", "coll_2", "art_4", "mway_4"]));
            let u = (far - near).normalize_or(Vec2::X);
            match r.below(3) {
                0 => {
                    what = format!("grid at {near}");
                    build_grid(&mut w.net, &w.terrain, near, u * 160.0, u.perp() * 130.0, (2, 2), road)
                }
                1 => {
                    let s = *r.pick(&ids);
                    let gap = w.net.road(s).half() + w.net.lib.get(road).half() + r.range(0.0, 40.0);
                    what = format!("beside {s:?} by {gap}");
                    build_parallel(&mut w.net, &w.terrain, &[s], road, if r.chance(0.5) { gap } else { -gap }, r.chance(0.5))
                }
                _ => {
                    let some: Vec<SegId> = w.net.node(w.net.seg(*r.pick(&ids)).a).segs().to_vec();
                    what = format!("design at {near}");
                    Blueprint::copy(&w.net, "Some", 1, &some).place(&mut w.net, &w.terrain, near, r.range(0.0, 6.0))
                }
            }
        } else {
            let t = &template::library()[r.below(template::library().len())];
            let p = template::Params { scale: t.size[0], arms: t.arms.map_or(4, |a| a[0]), angle: r.range(0.0, 6.0), ..Default::default() };
            let at = w.net.nodes().iter().filter(|x| x.1.segs().len() > 2 && x.1.pos.distance(near) < 40.0).map(|x| x.0).next().filter(|_| t.adaptive);
            what = format!("{} at {near} {at:?}", t.id);
            crate::shape::place_joined(&mut w.net, &w.terrain, &Tuning::default(), t, &p, near, at)
        };
        match b {
            Err(e) => {
                let key: String = e.chars().filter(|c| !c.is_ascii_digit()).collect();
                *said.entry(key).or_default() += 1;
                w.net.rollback();
            }
            Ok(b) => {
                w.net.light_all();
                done += 1;
                cut += b.taken.len();
                w.net.check().unwrap_or_else(|e| panic!("step {i}, {what}: {e}"));
                let g = LaneGraph::build(&w.net, &w.terrain, &Tuning::default());
                let f = faults(&g, &w.net);
                assert!(f.is_empty(), "step {i}, {what}: {f:?}");
                let mut bad = closer_than(2.9, &w.net, &g);
                // On a slope the levels of one large layout may come close to each other; that is not the clearing's doing.
                own.retain(|s| w.net.segs().contains(*s));
                own.extend(b.segs.iter().copied().filter(|s| w.net.segs().contains(*s) && matches!(w.net.road(*s).class, RoadClass::Ramp | RoadClass::Motorway)));
                bad.retain(|x| !(own.contains(&x.0) && own.contains(&x.1)));
                assert!(bad.len() <= was, "step {i}, {what}: {bad:?}");
                let u = w.net.commit();
                if r.chance(0.5) {
                    let before = w.net.segs().len();
                    let redo = w.net.revert(u);
                    w.net.check().unwrap();
                    w.net.revert(redo);
                    w.net.check().unwrap();
                    assert_eq!(w.net.segs().len(), before);
                }
            }
        }
    }
    println!("{done} done, {cut} stretches taken, refused {said:#?}");
    for e in said.keys() {
        assert!(!["on top of", "lie across", "too close", "Not enough height", "cannot have", "two tunnels"].iter().any(|x| e.contains(x)), "{e}");
    }
    assert!(done > 30);
}
#[test]
fn anything_can_be_put_anywhere_1() {
    put_anywhere(1);
}
#[test]
fn anything_can_be_put_anywhere_2() {
    put_anywhere(2);
}
#[test]
fn anything_can_be_put_anywhere_3() {
    put_anywhere(3);
}
#[test]
#[ignore = "a longer search, for when the clearing itself is changed"]
fn anything_can_be_put_anywhere_and_often() {
    std::thread::scope(|s| (0..4).for_each(|k| drop(s.spawn(move || (0..6).for_each(|i| put_anywhere(10 + k * 6 + i))))));
}

#[test]
fn bad_roads_are_refused_with_a_reason() {
    let t = Terrain::flat();
    let mut net = Network::default();
    let p = plan(&net, "local_2", Anchor::Free(vec2(0.0, 0.0)), Anchor::Free(vec2(4.0, 0.0)));
    assert!(build_road(&mut net, &t, &p).unwrap_err().contains("Too short"));
    let mut p = plan(&net, "art_6", Anchor::Free(vec2(0.0, 0.0)), Anchor::Free(vec2(40.0, 0.0)));
    p.bend = Some(vec2(20.0, 60.0));
    assert!(build_road(&mut net, &t, &p).unwrap_err().contains("too tight"));
    let p = plan(&net, "local_2", Anchor::Free(vec2(0.0, 0.0)), Anchor::Free(vec2(9000.0, 0.0)));
    assert!(build_road(&mut net, &t, &p).unwrap_err().contains("outside"));
}

#[test]
fn both_ends_on_one_road_make_a_loop() {
    let t = Terrain::flat();
    let mut net = Network::default();
    let p = plan(&net, "coll_2", Anchor::Free(vec2(-200.0, 0.0)), Anchor::Free(vec2(200.0, 0.0)));
    let s = build_road(&mut net, &t, &p).unwrap().segs[0];
    let mut p = plan(&net, "local_2", Anchor::Seg(s, 0.25), Anchor::Seg(s, 0.75));
    p.bend = Some(vec2(0.0, 180.0));
    build_road(&mut net, &t, &p).unwrap();
    net.check().unwrap();
    assert_eq!(net.segs().len(), 4);
}

#[test]
fn random_editing_never_breaks_the_network() {
    let t = Terrain::flat();
    let mut r = Rng::new(4);
    let mut net = Network::default();
    let mut undo = vec![];
    let start = lwr_core::save::encode(&net).unwrap();
    let kinds = ["local_2", "coll_2", "art_4", "art_1way_3", "rural_2"];
    for i in 0..250 {
        let g = LaneGraph::build(&net, &t, &Tuning::default());
        let f = faults(&g, &net);
        assert!(f.is_empty(), "step {i}: {f:?}");
        net.begin();
        let pt = |r: &mut Rng| vec2(r.range(-600.0, 600.0), r.range(-600.0, 600.0));
        let ids: Vec<SegId> = net.segs().keys().collect();
        let ok = if r.chance(0.7) || ids.is_empty() {
            let mut p = plan(&net, *r.pick(&kinds), Anchor::snap(&net, &g, pt(&mut r), 25.0), Anchor::snap(&net, &g, pt(&mut r), 25.0));
            if r.chance(0.3) {
                p.bend = Some(pt(&mut r));
            }
            build_road(&mut net, &t, &p).is_ok()
        } else if r.chance(0.5) {
            remove(&mut net, *r.pick(&ids)).is_ok()
        } else {
            let road = net.lib.ix(*r.pick(&kinds));
            upgrade(&mut net, *r.pick(&ids), road).is_ok()
        };
        if ok {
            undo.push(net.commit());
        } else {
            net.rollback();
        }
        net.check().unwrap_or_else(|e| panic!("step {i}: {e}"));
        if r.chance(0.15)
            && let Some(u) = undo.pop()
        {
            net.revert(u);
            net.check().unwrap();
        }
    }
    assert!(net.segs().len() > 30);
    while let Some(u) = undo.pop() {
        net.revert(u);
    }
    assert!(net.segs().is_empty() && net.nodes().is_empty() && !start.is_empty());
}

#[test]
fn blueprints_copy_junctions_with_their_signals() {
    let mut net = Network::default();
    let p = template::Params { scale: 1.0, arms: 4, ..Default::default() };
    let placed = template::place(&mut net, &Terrain::flat(), &Tuning::default(), template::find("s_protected").unwrap(), &p, vec2(0.0, 0.0), None).unwrap();
    let b = Blueprint::copy(&net, "Mine", 1, &placed.segs);
    let bytes = lwr_core::save::encode(&b).unwrap();
    let b: Blueprint = lwr_core::save::decode(&bytes).unwrap();
    b.place(&mut net, &Terrain::flat(), vec2(600.0, 300.0), 0.7).unwrap();
    let g = graph(&net);
    let signalled = net.nodes().values().filter(|n| matches!(n.control, Control::Signals(_))).count();
    assert_eq!(signalled, 2);
    assert!(g.conns.iter().all(|c| c.green != 0));
}

#[test]
fn the_map_is_whole_connected_and_repeatable() {
    let w = World::generate(1);
    w.net.check().unwrap();
    let g = LaneGraph::build(&w.net, &w.terrain, &Tuning::default());
    let f = faults(&g, &w.net);
    assert!(f.is_empty(), "{} faults: {:?}", f.len(), &f[..f.len().min(5)]);
    // Every link can be reached from the first gateway, and can reach it.
    let start = g.links.iter().position(|l| l.from == w.gateways[0]).unwrap() as u32;
    let seen = reach(&g, start, &[]);
    let missed: Vec<_> = (0..g.links.len()).filter(|i| !seen[*i]).map(|i| (w.road_name(g.links[i].seg), w.net.node(g.links[i].from).pos.round())).collect();
    assert!(missed.len() < 6, "{} of {} unreachable: {:?}", missed.len(), g.links.len(), &missed[..missed.len().min(8)]);
    let people: u32 = w.buildings.values().map(|b| b.homes as u32 * 4).sum();
    let jobs: u32 = w.buildings.values().map(|b| b.jobs as u32).sum();
    println!("{} segments, {} lanes, {} buildings, {people} people, {jobs} jobs, {} gateways", w.net.segs().len(), g.lanes.len(), w.buildings.len(), w.gateways.len());
    assert!(w.net.segs().len() > 900 && w.buildings.len() > 3000);
    assert_eq!(w.buildings.values().filter(|b| b.site.is_some()).count(), 17);
    let again = World::generate(1);
    assert_eq!(lwr_core::save::encode(&w.save()).unwrap(), lwr_core::save::encode(&again.save()).unwrap());
    let bad = level_clashes(&w.net, &g);
    assert!(bad.is_empty(), "{bad:#?}");
}

#[test]
fn areas_change_and_roads_clear_buildings() {
    let mut w = World::generate(1);
    // A countryside cell next to the city becomes housing.
    let i = (0..w.areas.cells.len()).find(|i| w.areas.cells[*i].kind == AreaType::Countryside && AreaMap::neighbours(*i).filter(|n| w.areas.cells[*n].urban()).count() >= 2).unwrap();
    let before = w.net.segs().len();
    let (_, added) = w.change_cell(i, AreaType::Residential, 2, 5.0);
    println!("cell {i}: {} streets and {added} buildings added", w.net.segs().len() - before);
    w.net.check().unwrap();
    let n = w.buildings.len();
    let r = build_road(&mut w.net, &w.terrain, &RoadPlan { road: 15, a: Anchor::Free(vec2(330.0, -330.0)), b: Anchor::Free(vec2(560.0, -120.0)), bend: None, elev: (0.0, 0.0), structure: None }).unwrap();
    let (gone, cost) = w.after_edit(&r.segs);
    assert!(gone > 0 && cost > 0.0 && w.buildings.len() <= n - gone);
    assert!(w.buildings.values().all(|b| w.net.segs().contains(b.seg)));
}

mod shapes {
    use super::*;
    use crate::shape::*;

    fn road(net: &mut Network, a: Vec2, b: Vec2) -> SegId {
        let ix = net.lib.ix("coll_2");
        build_road(net, &Terrain::flat(), &RoadPlan { road: ix, a: Anchor::Free(a), b: Anchor::Free(b), bend: None, elev: (0.0, 0.0), structure: None }).unwrap().segs[0]
    }
    #[test]
    fn a_road_bends_by_its_middle_and_straightens_again() {
        let mut net = Network::default();
        let s = road(&mut net, vec2(0.0, 0.0), vec2(200.0, 0.0));
        let b = bend(&mut net, &Terrain::flat(), s, vec2(100.0, 40.0)).unwrap();
        assert!(net.seg(s).curve.at(0.5).distance(vec2(100.0, 40.0)) < 0.5 && b.cost > 0.0);
        net.check().unwrap();
        assert!(bend(&mut net, &Terrain::flat(), s, vec2(100.0, 1500.0)).is_err());
        bend(&mut net, &Terrain::flat(), s, vec2(100.0, 1.0)).unwrap();
        assert!(net.seg(s).curve.is_straight());
    }
    #[test]
    fn roads_cannot_be_dragged_across_each_other() {
        let mut net = Network::default();
        let s = road(&mut net, vec2(0.0, 0.0), vec2(200.0, 0.0));
        road(&mut net, vec2(100.0, 30.0), vec2(100.0, 200.0));
        net.begin();
        assert!(bend(&mut net, &Terrain::flat(), s, vec2(100.0, 60.0)).is_err());
        net.rollback();
        net.begin();
        let end = net.seg(s).b;
        assert!(move_node(&mut net, &Terrain::flat(), end, vec2(200.0, 120.0), None).is_err());
        net.rollback();
        // High enough, it passes over.
        let end = net.seg(s).b;
        let start = net.seg(s).a;
        move_node(&mut net, &Terrain::flat(), end, vec2(200.0, 0.0), Some(9.0)).unwrap();
        move_node(&mut net, &Terrain::flat(), start, vec2(0.0, 0.0), Some(7.0)).unwrap();
        assert_eq!(net.seg(s).structure, Structure::Bridge);
        move_node(&mut net, &Terrain::flat(), end, vec2(200.0, 120.0), None).unwrap();
        net.check().unwrap();
        // It cannot come down on the road below.
        assert!(move_node(&mut net, &Terrain::flat(), end, vec2(200.0, 120.0), Some(0.0)).is_err());
    }
    #[test]
    fn interchanges_dock_with_the_road_they_continue() {
        let land = Terrain::flat();
        let mut bad = vec![];
        for t in template::library().iter().filter(|t| !t.adaptive || t.family == template::Family::Interchange) {
            let p = template::Params { scale: t.size[0], arms: t.arms.map_or(4, |a| a[0]), ..Default::default() };
            let mut alone = Network::default();
            let placed = template::place(&mut alone, &land, &Tuning::default(), t, &p, Vec2::ZERO, None).unwrap();
            let ports = ports_of(&alone, &placed.segs);
            if ports.is_empty() {
                continue;
            }
            let mut net = Network::default();
            let (at, out, z) = ports[0];
            if z != 0.0 {
                continue;
            }
            // A road that ends a little away from where the first port will be, turned by 0.2.
            let e = at + vec2(6.0, -5.0);
            let s = road(&mut net, e + geom::rotate(out, 0.2) * 150.0, e);
            let Some((c, turn)) = dock(&net, &ports, Vec2::ZERO, 0.0, 30.0) else {
                bad.push(format!("{}: no dock", t.id));
                continue;
            };
            let r = place_joined(&mut net, &land, &Tuning::default(), t, &template::Params { angle: turn, ..p }, c, None);
            match r {
                Err(e) => bad.push(format!("{}: {e}", t.id)),
                Ok(_) if net.segs().get(s).is_none_or(|x| net.node(x.b).segs().len() < 2) => bad.push(format!("{}: not joined", t.id)),
                Ok(_) => net.check().unwrap(),
            }
        }
        assert!(bad.is_empty(), "\n{}", bad.join("\n"));
    }
}

#[test]
fn removing_several_roads_that_would_join_up() {
    let mut net = Network::default();
    let t = Terrain::flat();
    let mut line = |a: Vec2, b: Vec2| {
        let p = plan(&net, "art_4_bus", Anchor::Free(a), Anchor::Free(b));
        build_road(&mut net, &t, &p).unwrap()
    };
    line(vec2(-200.0, 0.0), vec2(200.0, 0.0));
    line(vec2(0.0, -150.0), vec2(0.0, 150.0));
    let segs: Vec<SegId> = net.segs().iter().map(|x| x.0).collect();
    assert_eq!(segs.len(), 4);
    // The side roads go first, which would join the other two into one.
    let (mut order, rest): (Vec<_>, Vec<_>) = segs.iter().partition(|s| net.seg(**s).curve.dir(0.5).y.abs() > 0.5);
    order.extend(rest);
    crate::edit::remove_all(&mut net, &order).unwrap();
    assert!(net.segs().is_empty());
}
