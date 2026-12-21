//! Runs the whole city without pictures and prints how traffic fares: `day [minutes] [vehicles] [demand]`.
use lwr_core::*;
use lwr_people::Directory;
use lwr_traffic::*;
use lwr_world::{LaneGraph, World};

fn main() {
    let arg = |i: usize, d: f32| std::env::args().nth(i).map_or(d, |s| s.parse().unwrap());
    let w = World::generate(3);
    let mut t = Tuning::default();
    t.max_vehicles = arg(2, t.max_vehicles as f32) as u32;
    t.detail_radius = arg(4, t.detail_radius);
    let g = LaneGraph::build(&w.net, &w.terrain, &t);
    let dir = Directory::new(&w, 0.0);
    let mut s = Traffic::new(&w, &g, &t, &dir, 5);
    s.demand = arg(3, 1.0);
    let steps = (arg(1, 8.0) * 60.0 / t.dt) as u32;
    let mut clock = std::time::Instant::now();
    let (mut done, mut fail, mut ratio) = (0, 0, 0.0);
    let mut fails: std::collections::BTreeMap<String, u32> = Default::default();
    for k in 1..=steps {
        let hour = (s.clock.fract() * 24.0) as f32;
        let x = Ctx { w: &w, g: &g, t: &t, dir: &dir, hour, weather: Weather::Clear, focus: Some(Vec2::ZERO) };
        for n in s.step(&x) {
            if let Note::Report(r) = n {
                if r.failed {
                    fail += 1;
                    *fails.entry(if r.trip.worst.0 == u32::MAX { "joining".into() } else { format!("node {}", r.trip.worst.0) }).or_default() += 1;
                } else {
                    done += 1;
                    ratio += r.trip.elapsed / r.trip.free_time;
                }
            }
        }
        if k % 150 == 0 {
            let ms = clock.elapsed().as_secs_f32() * 1000.0 / 150.0;
            clock = std::time::Instant::now();
            let v = s.flow.veh.values().map(|v| v.v).sum::<f32>() / s.flow.count().max(1) as f32;
            println!("day {:5.2} {hour:4.1}h on road {:5} joining {:4} speed {v:4.1} m/s done {done:5} failed {fail:4} time/free {:.2} modes {:?} {ms:.1} ms/step", s.clock, s.flow.count(), s.joining(), ratio / done.max(1) as f32, s.modes[0]);
            (done, fail, ratio) = (0, 0, 0.0);
        }
    }
    heads(&w, &g, &s);
    chain(&g, &s);
    let mut f: Vec<_> = fails.into_iter().collect();
    f.sort_by_key(|x| std::cmp::Reverse(x.1));
    println!("worst places: {:?}", &f[..f.len().min(12)]);
    let mut d = [0.0f32; DelayCause::COUNT];
    s.flow.stats.delay.iter().for_each(|x| (0..d.len()).for_each(|i| d[i] += x[i]));
    let sum: f32 = d.iter().sum();
    for c in DelayCause::ALL {
        println!("{:35} {:4.1}%", c.name(), d[c as usize] / sum * 100.0);
    }
}

/// Heads of standing queues: what they wait for and where.
fn heads(w: &World, g: &LaneGraph, s: &Traffic) {
    use std::collections::BTreeMap;
    let mut by: BTreeMap<(String, String), u32> = BTreeMap::new();
    let mut nodes: BTreeMap<NodeId, (u32, BTreeMap<String, u32>)> = BTreeMap::new();
    for (i, l) in g.lanes.iter().enumerate() {
        let on = &s.flow.on[i];
        let Some(v) = on.first().map(|v| &s.flow.veh[*v]) else { continue };
        if v.v > 0.5 || v.wait < 20.0 {
            continue;
        }
        let link = &g.links[l.link as usize];
        let n = w.net.node(link.to);
        let ctl = match &n.control {
            lwr_world::Control::Auto => "auto",
            lwr_world::Control::AllWayStop => "stop",
            _ => "signals",
        };
        *by.entry((format!("{:?} {ctl} arms {}", link.class, n.segs().len()), format!("{:?}{}", v.cause, if v.next_link().is_none() { " end" } else { "" }))).or_default() += 1;
        let e = nodes.entry(link.to).or_default();
        e.0 += on.len() as u32;
        *e.1.entry(format!("{:?} {:?} wait {:.0} rest {:.0}", link.class, v.cause, v.wait, l.len - v.s)).or_default() += 1;
    }
    let mut v: Vec<_> = by.into_iter().collect();
    v.sort_by_key(|x| std::cmp::Reverse(x.1));
    for x in v.iter().take(25) {
        println!("{:4} {:?}", x.1, x.0);
    }
    let mut v: Vec<_> = nodes.into_iter().collect();
    v.sort_by_key(|x| std::cmp::Reverse(x.1.0));
    for (n, x) in v.iter().take(12) {
        println!("{n:?} {:?} {} {x:?}", w.net.node(*n).pos, w.node_name(*n));
    }
}

/// Follows one blocked queue to whatever is holding it.
fn chain(g: &LaneGraph, s: &Traffic) {
    let mut shown = 0;
    for i in 0..g.lanes.len() {
        let Some(v) = s.flow.on[i].first().map(|v| &s.flow.veh[*v]) else { continue };
        if v.wait < 25.0 || v.cause != DelayCause::Queue || g.links[g.lanes[i].link as usize].class != lwr_world::RoadClass::Local {
            continue;
        }
        println!("--");
        let mut lane = i as u32;
        for _ in 0..7 {
            let on = &s.flow.on[lane as usize];
            let l = &g.lanes[lane as usize];
            let Some(v) = on.first().map(|v| &s.flow.veh[*v]) else { break };
            println!("lane {lane} len {:.0} on {} head: s {:.1} v {:.1} wait {:.0} {:?} len {:.0} hold {:.0} last s {:.1}; to {:?}", l.len, on.len(), v.s, v.v, v.wait, v.cause, v.len, v.hold, s.flow.veh[*on.last().unwrap()].s, g.links[l.link as usize].to);
            let Some(n) = v.next_link() else { println!("  goal {:.1}", v.goal.s); break };
            let Some(c) = l.conns.iter().find(|c| g.lanes[g.conns[**c as usize].to as usize].link == n) else { break };
            let q = &g.conns[*c as usize];
            let inside: Vec<_> = g.junction(q.node).unwrap().conns.iter().flat_map(|k| s.flow.on[g.lanes.len() + *k as usize].iter().map(move |v| (*k, v))).map(|(k, v)| (k, s.flow.veh[*v].s as i32, s.flow.veh[*v].wait as i32, s.flow.veh[*v].cause)).collect();
            println!("  {:?} rank {} conn {c} inside {inside:?}", q.turn, q.rank);
            lane = q.to;
        }
        shown += 1;
        if shown > 5 {
            break;
        }
    }
}
