use crate::rules::{RuleState, TempKind};
use crate::*;
use lwr_core::*;
use lwr_world::edit::{Anchor, Built, RoadPlan, build_road};
use lwr_world::{Control, RoadClass};

fn game(seed: u64) -> Game {
    let mut g = Game::new(seed, Difficulty::presets()[1].clone(), Default::default());
    // A short lead-in keeps the tests quick.
    g.traffic.clock = LEAD as f64 - 0.4;
    while g.now() < LEAD as f64 + 0.35 {
        g.lead_in(50);
    }
    g
}
fn run(g: &mut Game, days: f64) {
    let end = g.now() + days;
    while g.now() < end {
        g.step();
    }
}

#[test]
fn content_is_complete_and_names_real_places() {
    let g = game(3);
    assert_eq!((challenges().len(), problems().len(), events().len(), rules().len(), storylines().len()), (24, 28, 37, 20, 12));
    let known = |s: &str| g.find_place(s).is_some();
    for c in challenges().iter().chain(requests()) {
        assert!(known(&c.at), "{}: {}", c.id, c.at);
        for x in &c.goals {
            let names: Vec<&String> = match x {
                Goal::Travel { from, to, .. } => vec![from, to],
                Goal::Access { area, .. } | Goal::Freight { area, .. } | Goal::LorriesOut { area, .. } | Goal::Content { area, .. } | Goal::NoCrash { area, .. } | Goal::FootCrossings { area, .. } => vec![area],
                Goal::LineServes { sites } => sites.iter().collect(),
                Goal::NewRoad { class, .. } => {
                    assert!(class_named(class).is_some(), "{class}");
                    vec![]
                }
                _ => vec![],
            };
            for n in names {
                assert!(known(n), "{}: {n}", c.id);
            }
            if let Goal::Travel { from, to, lorry, .. } = x {
                let (a, b) = (g.find_place(from).unwrap().0, g.find_place(to).unwrap().0);
                assert!(g.travel(a, b, *lorry).is_some(), "{}: no way from {from} to {to}", c.id);
            }
        }
    }
    for e in events().iter().filter(|e| !["bridge", "busiest", "low road"].contains(&e.at.as_str())) {
        assert!(known(&e.at), "{}: {}", e.id, e.at);
    }
    for s in storylines() {
        for b in &s.beats {
            assert!(b.event.as_ref().is_none_or(|e| events().iter().any(|x| &x.id == e)), "{}: {:?}", s.id, b.event);
        }
    }
}

#[test]
fn a_loaded_game_carries_on_exactly_as_the_original() {
    let mut a = game(4);
    run(&mut a, 0.8);
    let bytes = a.save().unwrap();
    let mut b = Game::load(&bytes).unwrap();
    assert_eq!(a.fingerprint(), b.fingerprint());
    for k in 0..700 {
        a.step();
        b.step();
        assert_eq!(a.fingerprint(), b.fingerprint(), "step {k}, hour {}", a.hour_now());
    }
    assert_eq!(a.money.balance, b.money.balance);
    assert_eq!(a.inbox.len(), b.inbox.len());
    assert!(bytes.len() < 6_000_000, "{}", bytes.len());
}

fn some_road(g: &Game, class: RoadClass) -> SegId {
    let net = &g.world.net;
    net.segs().iter().filter(|(id, s)| net.road(*id).class == class && s.owner != lwr_world::Owner::Authority && s.curve.length() > 60.0).max_by(|a, b| g.seg_flow(a.0).total_cmp(&g.seg_flow(b.0))).unwrap().0
}

#[test]
fn building_can_be_undone_and_redone() {
    let mut g = game(5);
    let (money, segs, homes) = (g.money.balance, g.world.net.segs().len(), g.world.buildings.len());
    let shape = |g: &Game| -> Vec<String> { g.world.net.segs().iter().map(|(k, s)| format!("{k:?} {:?} {:?}", s.curve.0, s.road)).collect() };
    let first = shape(&g);
    // A road straight through a built-up block.
    let (a, b) = (vec2(250.0, -1330.0), vec2(520.0, -1240.0));
    let road = g.world.net.lib.ix("coll_2");
    let q = g
        .build("Road", |net, t| build_road(net, t, &RoadPlan { road, a: Anchor::Free(a), b: Anchor::Free(b), bend: None, elev: (0.0, 0.0), structure: None }))
        .unwrap();
    assert!(q.total() > Money::ZERO && g.money.balance < money);
    assert!(g.faults().is_empty(), "{:?}", g.faults());
    let after = shape(&g);
    run(&mut g, 0.05);
    let left = g.world.buildings.len();
    assert_eq!(left + q.buildings, homes);
    g.undo().unwrap().unwrap();
    assert_eq!((shape(&g), g.world.net.segs().len(), g.world.buildings.len()), (first, segs, homes));
    run(&mut g, 0.05);
    g.redo().unwrap().unwrap();
    assert_eq!((shape(&g), g.world.buildings.len()), (after, left));
    run(&mut g, 0.05);
    g.undo().unwrap().unwrap();
    assert!(g.can_undo().is_none());
}

#[test]
fn quotes_change_nothing_and_match_the_bill() {
    let mut g = game(6);
    let s = some_road(&g, RoadClass::Collector);
    let road = g.world.net.lib.ix("art_4_plain");
    let widen = |net: &mut lwr_world::Network, _: &lwr_world::Terrain| lwr_world::edit::upgrade(net, s, road).map(|cost| Built { segs: vec![s], cost, ..Default::default() });
    let before = format!("{:?}", g.world.net.seg(s));
    let (q, _) = g.quote(widen).unwrap();
    assert_eq!(before, format!("{:?}", g.world.net.seg(s)));
    let balance = g.money.balance;
    let paid = g.build("Widen", widen).unwrap();
    assert_eq!((q.cost, q.compensation, q.buildings), (paid.cost, paid.compensation, paid.buildings));
    assert_eq!(g.money.balance, balance - paid.total());
    g.money.balance = Money::ZERO;
    let back = g.world.net.lib.ix("art_6");
    assert!(g.build("Widen", |net, _| lwr_world::edit::upgrade(net, s, back).map(|cost| Built { segs: vec![s], cost, ..Default::default() })).is_err());
}

fn all_events(part: usize) {
    let mut g = game(20 + part as u64);
    let mut r = Rng::new(9);
    for d in events().iter().skip(part).step_by(3) {
        let told = g.inbox.len();
        g.director.planned.clear();
        g.director.next_event = 1e9;
        g.plan_event(d, &mut r);
        let p = g.director.planned.last_mut().unwrap();
        // Bring it forward and keep it short.
        let long = (p.end - p.start).min(0.5);
        p.start = g.traffic.clock + 0.31;
        p.end = p.start + long;
        run(&mut g, 0.05);
        assert!(g.director.running.iter().any(|e| e.id == d.id), "{} did not start", d.id);
        run(&mut g, 0.35 + long);
        assert!(!g.director.running.iter().any(|e| e.id == d.id), "{} did not end", d.id);
        assert!(g.inbox.len() > told + 1, "{}", d.id);
    }
    // Nothing they shut stays shut.
    assert!(g.world.net.segs().values().flat_map(|s| &s.bans).all(|b| b.source < 10_000));
    assert_eq!(g.tuning.freight_share, Tuning::default().freight_share);
    assert!(!g.traffic.transit.strike && g.faults().is_empty());
}
#[test]
fn every_event_starts_and_ends_1() {
    all_events(0);
}
#[test]
fn every_event_starts_and_ends_2() {
    all_events(1);
}
#[test]
fn every_event_starts_and_ends_3() {
    all_events(2);
}

#[test]
fn every_rule_can_start_and_be_repealed() {
    let mut g = game(8);
    let before = format!("{:?}", g.world.net.segs().iter().map(|(k, s)| (k, s.bans.clone(), s.limit, s.parking_removed)).collect::<Vec<_>>());
    for d in rules() {
        g.rules.clear();
        g.rebuild();
        g.announce_rule(d);
        g.rules[0].start = g.now();
        g.month_rules();
        assert_ne!(g.rules[0].state, RuleState::Announced, "{}", d.id);
        if d.effect.needs_work() {
            assert!(g.compliance(d, g.rules[0].at).is_some(), "{}", d.id);
        } else if !matches!(d.effect, Effect::Charge { .. }) {
            let now = format!("{:?}", g.world.net.segs().iter().map(|(k, s)| (k, s.bans.clone(), s.limit, s.parking_removed)).collect::<Vec<_>>());
            assert_ne!(before, now, "{} changes nothing", d.id);
        }
        run(&mut g, 0.02);
        g.repeal(0);
        let now = format!("{:?}", g.world.net.segs().iter().map(|(k, s)| (k, s.bans.clone(), s.limit, s.parking_removed)).collect::<Vec<_>>());
        assert_eq!(before, now, "{} leaves something behind", d.id);
    }
}

#[test]
fn temporary_measures_end_and_put_things_back() {
    let mut g = game(9);
    let s = some_road(&g, RoadClass::Arterial);
    let n = g.world.net.nodes().iter().find(|n| matches!(n.1.control, Control::Signals(_))).unwrap().0;
    let old = (g.world.net.seg(s).rules.iter().filter(|r| r.mask.is_some()).count(), g.world.net.node(n).control.clone());
    g.add_temp(TempKind::BusLane, Some(s), None, 1).unwrap();
    g.add_temp(TempKind::EventSignals, None, Some(n), 1).unwrap();
    assert!(g.add_temp(TempKind::EventSignals, None, Some(n), 1).is_err());
    assert_ne!(old.1, g.world.net.node(n).control);
    let t = some_road(&g, RoadClass::Collector);
    g.add_temp(TempKind::Close, Some(t), None, 1).unwrap();
    assert!(!g.world.net.seg(t).bans.is_empty());
    run(&mut g, 2.0);
    assert_eq!(old, (g.world.net.seg(s).rules.iter().filter(|r| r.mask.is_some()).count(), g.world.net.node(n).control.clone()));
    assert!(g.world.net.seg(t).bans.iter().all(|b| b.source < 20_000) && g.director.temps.is_empty());
}

#[test]
fn everything_can_be_inspected() {
    let mut g = game(10);
    let v = g.traffic.flow.veh.keys().nth(20).unwrap();
    g.start_incident(v, crate::incident::Kind::Crash, "a test");
    for _ in 0..3 {
        run(&mut g, 0.1);
        let ids: Vec<VehId> = g.traffic.flow.veh.keys().collect();
        assert!(ids.len() > 200);
        for id in ids {
            let s = g.vehicle_sheet(id).unwrap();
            let all = format!("{s:?}");
            assert!(!s.title.is_empty() && s.sections.len() >= 2, "{all}");
            assert!(!all.contains("NaN") && !all.contains("{}"), "{all}");
            g.day_points(id);
        }
        for id in g.traffic.flow.veh.keys().step_by(9) {
            g.choices(id);
            g.same_goal(id);
        }
    }
    for n in g.world.net.nodes().keys() {
        g.junction_sheet(n);
        assert!(!g.diagnose(n).is_empty() || g.graph.junction(n).is_none());
    }
    for s in g.world.net.segs().keys() {
        g.road_sheet(s).unwrap();
    }
    for b in g.world.buildings.keys().step_by(7) {
        g.building_sheet(b).unwrap();
    }
    g.area_sheet(vec2(0.0, 0.0));
}

#[test]
fn briefs_can_be_won_and_lost() {
    let mut g = game(11);
    run(&mut g, 1.2);
    let a = g.story.active.iter().find(|a| !a.fix).expect("first brief");
    assert_eq!(a.id, challenges()[0].id);
    let (funds, score) = (g.money.balance, g.reputation.score);
    // Pretend the junction was dreadful when the brief came in.
    g.story.active[0].base.values[0] = 5000.0;
    g.story.active[0].started = g.traffic.clock - 2.0;
    g.story.active[0].level = vec![5.0];
    (0..5).for_each(|_| g.check_briefs());
    assert!(g.story.done[0].good && g.money.balance > funds && g.reputation.score > score);
    // The next one is missed.
    g.story.last_release = -99.0;
    g.traffic.clock += 12.0;
    g.release();
    let score = g.reputation.score;
    g.story.active[0].deadline = g.now();
    g.story.active[0].goals = vec![Goal::Riders { month: 9999 }];
    g.check_briefs();
    assert!(!g.story.done[1].good && g.reputation.score < score);
}

#[test]
fn the_engineer_beats_doing_nothing() {
    use crate::bot::{Bot, Hand};
    use rayon::prelude::*;
    let end: Vec<(f32, f32)> = [Bot::Nothing, Bot::Engineer]
        .par_iter()
        .map(|b| {
            let mut g = Game::new(3, Difficulty::presets()[1].clone(), Default::default());
            g.warm_up();
            let mut h = Hand::default();
            for _ in 0..14 {
                run(&mut g, 1.0);
                h.play(*b, &mut g);
            }
            (g.city_ratio(), g.reputation.score)
        })
        .collect();
    assert!(end[1].0 < end[0].0 - 0.05, "{end:?}");
}

#[test]
fn cities_from_the_first_version_still_open() {
    let mut g = Game::load(include_bytes!("../../app/assets/title.lwr")).unwrap();
    assert!(g.is_term() && g.extra.friends.is_empty());
    run(&mut g, 1.2);
    assert_eq!(g.extra.friends.len(), 1, "somebody writes in the first month");
}
#[test]
fn friends_travel_and_results_are_told() {
    let mut g = game(3);
    run(&mut g, 2.8);
    assert!(g.extra.friends.len() >= 2);
    let days: usize = g.extra.friends.iter().map(|f| f.days.len()).sum();
    assert!(days >= 2, "{days} journeys");
    let n = g.worst_junctions(1)[0].0;
    g.build("Stop signs", |net, _| {
        net.edit_node(n).control = Control::AllWayStop;
        Ok(Built::default())
    })
    .unwrap();
    assert_eq!(g.extra.works.len(), 1);
    g.undo();
    assert!(g.extra.works.is_empty(), "undone work is forgotten");
    g.redo();
    g.build("Give way", |net, _| {
        net.edit_node(n).control = Control::Auto;
        Ok(Built::default())
    })
    .unwrap();
    run(&mut g, 2.0);
    assert!(g.extra.works[0].after.is_some() && g.extra.works_done == 1);
    let b = Game::load(&g.save().unwrap()).unwrap();
    assert_eq!((b.extra.friends.len(), b.extra.works.len()), (g.extra.friends.len(), g.extra.works.len()));
}
#[test]
fn programmes_cost_money_and_change_travel() {
    let mut g = game(3);
    let had = g.money.balance;
    for p in ["home", "stagger", "school", "fares", "freight", "news", "recovery", "safety", "trees", "control"] {
        g.start_programme(p).unwrap();
    }
    assert!(g.start_programme("home").is_err());
    assert_eq!(had - g.money.balance, Money::zmw(23_500_000));
    assert!(g.traffic.policy.fares == 0.5 && g.traffic.policy.news);
    run(&mut g, 1.2);
    assert_eq!(g.money.months[0][Item::Measures as usize], -g.programme_costs());
    g.stop_programme("fares");
    assert_eq!(Game::load(&g.save().unwrap()).unwrap().traffic.policy, g.traffic.policy);
}
#[test]
fn short_games_end_with_a_score() {
    for s in &crate::ways::SHORTS {
        let mut g = Game::new_way(3, Difficulty::presets()[1].clone(), Default::default(), Way::Short(s.id.into()));
        g.traffic.clock = LEAD as f64 + s.months as f64 + 0.8;
        run(&mut g, 0.6);
        assert!(g.extra.result.is_some(), "{}", s.id);
        assert!(s.medal(s.goals[2]) == 3 && s.medal(s.goals[0]) == 1);
    }
}

#[test]
fn unspent_money_slows_the_funding() {
    assert_eq!(Game::unspent_share(150.0, 60.0), 1.0);
    assert!((Game::unspent_share(255.0, 60.0) - 0.55).abs() < 1e-9);
    assert!((Game::unspent_share(900.0, 60.0) - 0.1).abs() < 1e-9);
}

/// Undo after the city has grown must bring the road back or say why not, never break the network.
#[test]
fn undo_survives_a_growing_city() {
    let mut g = Game::new_way(5, Difficulty::presets()[1].clone(), Default::default(), Way::Free);
    let mine: Vec<SegId> = g.world.net.segs().iter().filter(|(_, s)| s.owner != lwr_world::Owner::Authority).map(|x| x.0).step_by(23).take(12).collect();
    let mut done = 0;
    for s in mine {
        if g.world.net.segs().contains(s) && g.build("Demolition", |net, _| lwr_world::edit::remove(net, s).map(|_| Default::default())).is_ok() {
            done += 1;
        }
    }
    assert!(done > 5);
    let until = g.now() + 1.2;
    while g.now() < until {
        g.step();
    }
    let (mut back, mut refused) = (0, 0);
    while let Some(r) = g.undo() {
        g.world.net.check().unwrap();
        assert!(g.faults().is_empty());
        if r.is_ok() { back += 1 } else { refused += 1 }
    }
    assert_eq!(back + refused, done);
    assert!(back > 0);
}

#[test]
fn ways_out_of_the_region_stay() {
    let mut g = Game::new_way(5, Difficulty::presets()[1].clone(), Default::default(), Way::Free);
    let n = g.world.gateways[0];
    let s = g.world.net.node(n).segs()[0];
    assert!(g.build("Demolition", |net, _| lwr_world::edit::remove(net, s).map(|_| Default::default())).is_err());
    assert!(g.world.net.segs().contains(s));
}
/// A full crossroads becomes a roundabout, and back again: the cars stay where they stood, or go, but none is left on the grass.
#[test]
fn rebuilding_a_jam_leaves_nobody_on_the_grass() {
    let mut g = Game::load(include_bytes!("../../../docs/testing/saves/twenty-years-busy.lwr")).unwrap();
    while !(6.95..7.3).contains(&g.hour_now()) {
        g.step();
    }
    let stand = |g: &Game| g.traffic.flow.veh.iter().filter(|(_, v)| v.track != lwr_traffic::vehicle::TRACK_NONE).map(|(id, v)| (id, g.traffic.flow.pos(&g.graph, v).0.truncate())).collect::<std::collections::BTreeMap<_, _>>();
    let check = |g: &Game, before: &std::collections::BTreeMap<VehId, Vec2>, at: Vec2| {
        let lanes = g.graph.lanes.len() as u32;
        let now = stand(g);
// Driving itself puts a car a little before the start of a lane now and then; such a car has not moved.
        let settled = |(id, v): (VehId, &lwr_traffic::vehicle::Vehicle)| v.track >= lanes || v.s >= 0.0 || now[&id].distance(before[&id]) < 0.2;
        assert!(g.traffic.flow.veh.iter().filter(|x| now.contains_key(&x.0)).all(settled), "somebody was put before the start of the road");
        for (id, p) in &now {
            let gone = p.distance(before[id]);
            // Whoever was in the middle of the junction goes on to the road they were turning into.
            assert!(gone < 12.0 || before[id].distance(at) < 60.0 && gone < 45.0, "moved {gone} m, at {p}");
            assert!(gone < 0.2 || p.distance(at) < 500.0, "moved {gone} m, far away at {p}");
        }
        assert!(now.len() + 100 > before.len(), "{} of {} left", now.len(), before.len());
    };
    let tuning = g.tuning.clone();
    // The second one gives roads new numbers when it is taken back, which once sent cars down another road.
    for (id, middle) in [("r_turbo", vec2(403.0, 607.0)), ("p_pocket", vec2(-1407.0, -410.0))] {
        let (n, at) = g.world.net.nodes().iter().map(|(id, n)| (id, n.pos)).min_by(|a, b| a.1.distance(middle).total_cmp(&b.1.distance(middle))).unwrap();
        let before = stand(&g);
        assert!(before.values().filter(|p| p.distance(at) < 130.0).count() > 60, "no jam to test with");
        let t = lwr_world::template::find(id).unwrap();
        g.build(&t.name, |net, land| lwr_world::shape::place_joined(net, land, &tuning, t, &Default::default(), at, Some(n))).unwrap();
        check(&g, &before, at);
        for _ in 0..300 {
            g.step();
        }
        let before = stand(&g);
        g.undo().unwrap().unwrap();
        check(&g, &before, at);
        for _ in 0..100 {
            g.step();
        }
    }
}
/// Both cures that the tutorial teaches must work in a new city, or it would teach the wrong thing. LESSON_SEEDS=1,2,3 tries others.
#[test]
fn the_tutorial_teaches_cures_that_work() {
    let seeds = std::env::var("LESSON_SEEDS").unwrap_or("3".into());
    for seed in seeds.split(',').map(|s| s.parse().unwrap()) {
        let mut g = Game::new_way(seed, Difficulty::presets()[1].clone(), Default::default(), Way::Term);
        g.warm_up();
        let n = g.lesson_junction().expect("a junction to learn from");
        let at = g.world.net.node(n).pos;
        let measure = |g: &mut Game| {
            let mut t = crate::lesson::Trial::new(g, n, at, 0.0);
            while !t.over() {
                g.step();
                t.watch(g);
            }
            t.after().unwrap()
        };
        // The same day with and without each cure.
        let without = |g: &Game| crate::lesson::without(&g.save().unwrap(), n, None, g.now(), &Default::default()).unwrap();
        let was = without(&g);
        let p = g.better_signals(n).unwrap();
        g.build("Signal plan", |net, _| {
            net.edit_node(n).control = Control::Signals(p);
            Ok(Built::default())
        })
        .unwrap();
        let timed = measure(&mut g);
        let still = without(&g);
        let (tuning, had) = (g.tuning.clone(), g.money.balance);
        let t = lwr_world::template::find(crate::lesson::RING).unwrap();
        g.build(&t.name, |net, land| lwr_world::shape::place_joined(net, land, &tuning, t, &Default::default(), at, Some(n))).unwrap();
        let wide = g.world.net.lib.find(crate::lesson::WIDE).unwrap();
        for s in g.narrow_roads(at) {
            g.build("Widen", |net, _| lwr_world::edit::upgrade(net, s, wide).map(|cost| Built { segs: vec![s], cost, ..Default::default() })).unwrap();
        }
        assert!(g.narrow_roads(at).is_empty());
        let paid = text::money(had - g.money.balance);
        let after = measure(&mut g);
        println!("{seed} {}: {was:.0} s, timings {timed:.0} s; {still:.0} s, new layout {after:.0} s for {paid}", t.name);
        assert!(timed < was && after < still * 0.9, "{seed}: {was} {timed} {still} {after}");
    }
}
