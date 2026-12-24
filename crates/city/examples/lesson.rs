//! Which cheap remedy helps at the first bad junctions of a new city: `lesson [seed] [months] [ways] [part of a name]`. Used to choose what the tutorial teaches.
use lwr_city::*;
use lwr_world::{Control, SignalPlan, edit::Built};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let seed = a.get(1).map_or(3, |s| s.parse().unwrap());
    let months: f64 = a.get(2).map_or(0.5, |s| s.parse().unwrap());
    let mut g = Game::new_way(seed, Difficulty::presets()[1].clone(), Default::default(), Way::Term);
    g.warm_up();
    // Far enough apart not to disturb one another.
    let mut list: Vec<lwr_core::NodeId> = vec![];
    for (n, _) in g.worst_junctions(80) {
        let p = g.world.net.node(n).pos;
        if list.len() < 3 && a.get(4).is_none_or(|w| g.world.node_name(n).contains(w.as_str())) && matches!(g.world.net.node(n).control, Control::Signals(_)) && list.iter().all(|m| g.world.net.node(*m).pos.distance(p) > 350.0) {
            list.push(n);
        }
    }
    let bytes = g.save().unwrap();
    // One change at a time, each in its own copy of the city.
    let (list, bytes) = (&list, &bytes);
    let run = &|way: &str| {
        list.iter()
            .map(|n| {
                let mut g = Game::load(bytes).unwrap();
                let at = g.world.net.node(*n).pos;
                let Control::Signals(old) = g.world.net.node(*n).control.clone() else { return (0.0, 0.0) };
                let had = g.money.balance;
                if let Some(t) = lwr_world::template::find(way) {
                    let tuning = g.tuning.clone();
                    if let Err(e) = g.build(way, |net, land| lwr_world::shape::place_joined(net, land, &tuning, t, &Default::default(), at, Some(*n))) {
                        println!("{way} refused: {e}");
                        return (-1.0, 0.0);
                    }
                } else if way != "alone" {
                    let mut p = if way == "follows" { SignalPlan { actuated: true, ..old.clone() } } else { g.suggest_timings(*n).unwrap().0 };
                    p.actuated |= way == "both";
                    g.build("Timings", |net, _| {
                        net.edit_node(*n).control = Control::Signals(p);
                        Ok(Built::default())
                    })
                    .unwrap();
                }
                let paid = (had - g.money.balance).as_f64() / 1e6;
                let end = g.now() + months;
                while g.now() < end {
                    g.step();
                }
                // What a vehicle loses on the way in and inside a new layout.
                let near: Vec<_> = g.world.net.nodes().iter().filter(|x| x.1.pos.distance(at) < 60.0).map(|x| x.0).collect();
                let (mut lost, mut come) = (0.0, 0.0);
                for (i, l) in g.graph.links.iter().enumerate().filter(|(_, l)| near.contains(&l.to)) {
                    let f = g.traffic.flow.stats.link_flow[i];
                    lost += (g.traffic.flow.costs.time[i] - l.len / l.speed - 1.0).max(0.0) * f;
                    come += if near.contains(&l.from) { 0.0 } else { f };
                }
                (lost / come, paid)
            })
            .collect::<Vec<_>>()
    };
    let ways = a.get(3).map_or("alone,suggested,follows,both".to_string(), |s| s.clone());
    let ways: Vec<&str> = ways.split(',').collect();
    let after: Vec<Vec<(f32, f64)>> = std::thread::scope(|s| ways.iter().map(|w| s.spawn(move || run(w))).collect::<Vec<_>>().into_iter().map(|h| h.join().unwrap()).collect());
    for (i, n) in list.iter().enumerate() {
        println!("{seed} {} usual {:.0} s: {}", g.world.node_name(*n), g.usual_delay(*n), ways.iter().zip(&after).map(|(w, v)| format!("{w} {:.0} s for {:.1} m; ", v[i].0, v[i].1)).collect::<String>());
        for f in g.diagnose(*n) {
            println!("      {:.2} {}", f.weight, f.what);
        }
    }
}
