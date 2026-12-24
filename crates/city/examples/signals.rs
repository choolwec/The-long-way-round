//! Tries the usual remedies at the busiest signals and prints the delay a few months later: `signals [seed] [months]`.
use lwr_city::*;
use lwr_world::{Control, edit::Built};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let seed = a.get(1).map_or(3, |s| s.parse().unwrap());
    let months: f64 = a.get(2).map_or(3.0, |s| s.parse().unwrap());
    let start = || {
        let mut g = Game::new_way(seed, Difficulty::presets()[1].clone(), Default::default(), Way::Term);
        g.warm_up();
        g
    };
    let g = start();
    let list: Vec<_> = g.worst_junctions(60).into_iter().map(|x| x.0).filter(|n| matches!(g.world.net.node(*n).control, Control::Signals(_))).take(10).collect();
    let before: Vec<f32> = list.iter().map(|n| g.usual_delay(*n)).collect();
    let bytes = g.save().unwrap();
    let jobs: Vec<(&str, Vec<f32>)> = std::thread::scope(|s| {
        let hs: Vec<_> = ["left alone", "suggested", "actuated", "widened", "both", "r_2", "r_3", "s_x"]
            .map(|way| {
                let (bytes, list) = (&bytes, &list);
                s.spawn(move || {
                    let mut g = Game::load(bytes).unwrap();
                    g.money.balance = lwr_core::Money::from_f64(1e9);
                    let at: Vec<_> = list.iter().map(|n| g.world.net.node(*n).pos).collect();
                    for n in list {
                        if ["widened", "both"].contains(&way) {
                            for s in g.world.net.node(*n).segs().to_vec() {
                                let to = match g.world.net.road(s).id.as_str() {
                                    "local_narrow" | "local_2" | "local_2_park" => "coll_2_med",
                                    "coll_2" | "coll_2_bay" | "coll_2_med" => "art_4_plain",
                                    "art_4_plain" | "art_4" => "art_6",
                                    _ => continue,
                                };
                                let ix = g.world.net.lib.find(to).unwrap();
                                let _ = g.build("Widen", |net, _| lwr_world::edit::upgrade(net, s, ix).map(|cost| Built { segs: vec![s], cost, ..Default::default() }));
                            }
                        }
                        if way.contains('_') {
                            let t = lwr_world::template::find(way).unwrap();
                            let (tuning, p) = (g.tuning.clone(), g.world.net.node(*n).pos);
                            if let Err(e) = g.build(way, |net, terrain| lwr_world::template::place(net, terrain, &tuning, t, &Default::default(), p, Some(*n)).map(|p| Built { segs: p.segs, cost: p.cost, ..Default::default() })) {
                                println!("{way} refused: {e}");
                            }
                            continue;
                        }
                        let Control::Signals(old) = g.world.net.node(*n).control.clone() else { continue };
                        let p = match way {
                            "suggested" | "both" => g.suggest_timings(*n).unwrap().0,
                            "actuated" => lwr_world::SignalPlan { actuated: true, ..old.clone() },
                            _ => old.clone(),
                        };
                        if way == "suggested" && months > 90.0 {
                            println!("{}: actuated {}\n   was {:?}\n   now {:?}", g.world.node_name(*n), old.actuated, old.stages.iter().map(|s| (s.green, s.min, s.max, s.walk)).collect::<Vec<_>>(), p.stages.iter().map(|s| (s.green, s.min, s.max, s.walk)).collect::<Vec<_>>());
                        }
                        if way != "left alone" && way != "widened" {
                            let _ = g.build("Timings", |net, _| {
                                net.edit_node(*n).control = Control::Signals(p);
                                Ok(Built::default())
                            });
                        }
                    }
                    let end = g.now() + months;
                    while g.now() < end {
                        g.step();
                    }
                    // A rebuilt junction may have several nodes: the busiest delay near the old place counts.
                    let near = |p: glam::Vec2| {
                        let v: Vec<f32> = g.world.net.nodes().iter().filter(|x| x.1.pos.distance(p) < 45.0).map(|x| g.usual_delay(x.0)).collect();
                        if v.len() > 1 { v.iter().sum() } else { v.first().copied().unwrap_or(0.0) }
                    };
                    println!("{way:12} city {:.2}, {} journeys given up", g.city_ratio(), g.tally.failed);
                    (way, at.iter().map(|p| near(*p)).collect())
                })
            })
            .into_iter()
            .collect();
        hs.into_iter().map(|h| h.join().unwrap()).collect()
    });
    let show = |n: &str, v: &[f32]| println!("{n:12} mean {:5.1}  {}", v.iter().sum::<f32>() / v.len() as f32, v.iter().map(|x| format!("{x:4.0}")).collect::<String>());
    show("before", &before);
    for (n, v) in jobs {
        show(n, &v);
    }
}
