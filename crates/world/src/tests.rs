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
