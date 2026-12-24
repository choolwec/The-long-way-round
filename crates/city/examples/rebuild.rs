//! Rebuilds the worst junctions of a city with every layout that fits, and changes, bends, turns, moves and removes
//! the roads there, traffic and all, then takes it back and does it again. Says whether anybody was moved, lost or left off the road.
//! `rebuild city.lwr hour junctions part of-parts`
use glam::Vec2;
use lwr_city::Game;
use lwr_core::*;
use lwr_traffic::vehicle::TRACK_NONE;
use lwr_world::edit::Built;
use lwr_world::template::Params;
use lwr_world::{Network, Terrain, edit, shape};
use std::collections::BTreeMap;

/// By place in the list and by seed, since a place left empty is soon used again.
type Stand = BTreeMap<(VehId, u32), (Vec2, String)>;
fn stand(g: &Game) -> Stand {
    g.traffic.flow.veh.iter().filter(|(_, v)| v.track != TRACK_NONE).map(|(id, v)| ((id, v.seed as u32), (g.traffic.flow.pos(&g.graph, v).0.truncate(), format!("{:?} {} at {:.1}", v.class, if v.track < g.graph.lanes.len() as u32 { "lane" } else { "turn" }, v.s)))).collect()
}
fn check(g: &Game, before: &Stand, at: Vec2, what: &str) -> usize {
    let now = stand(g);
    let lanes = g.graph.lanes.len() as u32;
    let mut bad = vec![];
    let gone = |k: &(VehId, u32)| before.get(k).map_or(0.0, |b| now[k].0.distance(b.0));
    for (id, (p, how)) in &now {
        let Some(b) = before.get(id) else { continue };
        let v = &g.traffic.flow.veh[id.0];
        if v.track < lanes && v.s < 0.0 && gone(id) > 0.2 {
            bad.push(format!("{:.1} m before a road, at {p}", v.s));
        }
        // Whoever was in the middle of a junction goes on to the next road, and whoever is on a bent road goes with it.
        if gone(id) > if b.1.contains("turn") { 46.0 } else { 27.0 } {
            bad.push(format!("moved {:.0} m, {:.0} m from the work, {} to {how}", gone(id), b.0.distance(at), b.1));
        }
    }
    // Two vehicles in one lane may not share a place unless they did before.
    let mut lane: BTreeMap<u32, Vec<(f32, f32, (VehId, u32))>> = BTreeMap::new();
    for (id, v) in g.traffic.flow.veh.iter().filter(|x| x.1.track < lanes) {
        lane.entry(v.track).or_default().push((v.s, v.len, (id, v.seed as u32)));
    }
    for q in lane.values_mut() {
        q.sort_by(|a, b| b.0.total_cmp(&a.0));
        for w in q.windows(2) {
            let into = w[1].0 - (w[0].0 - w[0].1);
            if into > 1.0 && (gone(&w[0].2) > 0.2 || gone(&w[1].2) > 0.2) {
                bad.push(format!("one {into:.1} m inside another"));
            }
        }
    }
    let faults = g.faults();
    if !faults.is_empty() || g.world.net.check().is_err() {
        bad.push(format!("faults {faults:?}, check {:?}", g.world.net.check()));
    }
    let lost = before.keys().filter(|k| !now.contains_key(k)).count();
    if !bad.is_empty() || lost > 80 {
        println!("BAD {what}: {lost} lost, {} odd, first {:?}", bad.len(), &bad[..bad.len().min(3)]);
    }
    lost
}
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let n = |i: usize, d: f32| a.get(i).map_or(d, |x| x.parse().unwrap());
    let mut g = Game::load(&std::fs::read(&a[0]).unwrap()).unwrap();
    g.money.balance = Money::from_f64(1e10);
    while (g.hour_now() - n(1, 7.0)).abs() > 0.05 {
        g.step();
    }
    let worst: Vec<(NodeId, Vec2)> = g.worst_junctions(200).into_iter().map(|w| (w.0, g.world.net.node(w.0).pos)).take(n(2, 6.0) as usize).collect();
    let (part, parts) = (n(3, 0.0) as usize, n(4, 1.0) as usize);
    let tuning = g.tuning.clone();
    type Work = Box<dyn Fn(&mut Network, &Terrain) -> Result<Built, String>>;
    let mut jobs: Vec<(String, Vec2, Work)> = vec![];
    for t in lwr_world::template::library().iter().filter(|t| t.adaptive) {
        for (j, (node, at)) in worst.iter().enumerate() {
            let (tuning, node, at) = (tuning.clone(), *node, *at);
            let fits = move |net: &mut Network, land: &Terrain| {
                let mut r = Err(String::new());
                for scale in [1.0, 1.25, 1.5, 2.0, 0.75] {
                    let mark = net.clone();
                    r = shape::place_joined(net, land, &tuning, t, &Params { scale, ..Default::default() }, at, Some(node));
                    if r.is_ok() {
                        break;
                    }
                    *net = mark;
                }
                r
            };
            jobs.push((format!("{} at junction {j}", t.id), at, Box::new(fits)));
        }
    }
    let kinds: Vec<_> = (0..g.world.net.lib.types.len()).map(|k| k as lwr_world::RoadIx).collect();
    let made = |s: SegId| Built { segs: vec![s], cost: 0.0, ..Default::default() };
    for (j, (node, at)) in worst.iter().enumerate() {
        let (node, at) = (*node, *at);
        for (i, s) in g.world.net.node(node).segs().iter().copied().enumerate() {
            let what = |x: &str| format!("{x} arm {i} of junction {j}");
            for k in kinds.iter().copied().skip((i + j) % 3).step_by(3) {
                jobs.push((what(&format!("type {k:?} for")), at, Box::new(move |n, _| edit::upgrade(n, s, k).map(|_| made(s)))));
            }
            jobs.push((what("reverse"), at, Box::new(move |n, _| edit::reverse(n, s).map(|_| made(s)))));
            jobs.push((what("remove"), at, Box::new(move |n, _| edit::remove(n, s).map(|_| Built { segs: vec![], cost: 0.0, ..Default::default() }))));
            let c = g.world.net.seg(s).curve;
            let side = c.at(0.5) + (c.at(0.51) - c.at(0.49)).normalize().perp() * 18.0;
            jobs.push((what("bend"), at, Box::new(move |n, land| shape::bend(n, land, s, side))));
        }
        jobs.push((format!("move junction {j}"), at, Box::new(move |n, land| shape::move_node(n, land, node, at + Vec2::new(20.0, 14.0), None))));
    }
    let mut refused: BTreeMap<String, usize> = BTreeMap::new();
    let (mut done, mut lost, mut most) = (0, 0, 0);
    for (k, (what, at, work)) in jobs.into_iter().enumerate().filter(|x| x.0 % parts == part) {
        let near = stand(&g);
        if let Err(e) = g.build(&what, work) {
            *refused.entry(format!("{}: {e}", what.split(' ').next().unwrap())).or_default() += 1;
            continue;
        }
        done += 1;
        let mut l = check(&g, &near, at, &what);
        for back in ["undo", "redo", "undo"] {
            (0..90 + 7 * (k % 20)).for_each(|_| g.step());
            let b = stand(&g);
            let r = if back == "undo" { g.undo() } else { g.redo() };
            if r.is_none() {
                break; // A new month has begun, and with it nothing is left to redo.
            }
            if !matches!(r, Some(Ok(_))) {
                println!("BAD {what}: {back} said {r:?}");
                break;
            }
            l = l.max(check(&g, &b, at, &format!("{what}, {back}")));
        }
        lost += l;
        most = most.max(l);
        (0..40).for_each(|_| g.step());
    }
    println!("{done} done, at most {most} lost in one, {:.0} on average; refused {refused:?}", lost as f32 / done.max(1) as f32);
}
