//! Compares a street's signals left alone, each timed by itself, and as a green wave: `wave [seed] [months]`.
use lwr_city::*;
use lwr_world::{Control, edit::Built};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let seed = a.get(1).map_or(3, |s| s.parse().unwrap());
    let months: f64 = a.get(2).map_or(3.0, |s| s.parse().unwrap());
    let mut g = Game::new_way(seed, Difficulty::presets()[1].clone(), Default::default(), Way::Term);
    g.warm_up();
    let mut streets = vec![];
    let mut used = vec![];
    for (n, _) in g.worst_junctions(80) {
        if !matches!(g.world.net.node(n).control, Control::Signals(_)) || used.contains(&n) {
            continue;
        }
        if let Some((s, k)) = g.wave_streets(n).into_iter().filter(|x| x.1 >= 3).max_by_key(|x| x.1) {
            let v: Vec<_> = lwr_world::signals::street_nodes(&g.world.net, n, s);
            if v.iter().any(|n| used.contains(n)) {
                continue;
            }
            println!("{}: {k} signals", g.world.road_name(s));
            used.extend(v.iter().copied());
            streets.push((n, s, v));
        }
        if streets.len() == 4 {
            break;
        }
    }
    let bytes = g.save().unwrap();
    std::thread::scope(|sc| {
        for way in ["left alone", "suggested", "wave"] {
            let (bytes, streets) = (&bytes, &streets);
            sc.spawn(move || {
                let mut g = Game::load(bytes).unwrap();
                for (n, s, v) in streets {
                    match way {
                        "suggested" => {
                            for n in v {
                                let p = g.suggest_timings(*n).unwrap().0;
                                let _ = g.build("Timings", |net, _| {
                                    net.edit_node(*n).control = Control::Signals(p);
                                    Ok(Built::default())
                                });
                            }
                        }
                        "wave" => println!("{:?}", g.green_wave(*n, *s)),
                        _ => {}
                    }
                }
                let end = g.now() + months;
                while g.now() < end {
                    g.step();
                }
                let mut t = format!("{way:12}");
                for (_, _, v) in streets {
                    t += &format!("{:6.1}", v.iter().map(|n| g.usual_delay(*n)).sum::<f32>() / v.len() as f32);
                }
                for (_, _, v) in streets {
                    t += "\n    ";
                    for n in v {
                        let p = match &g.world.net.node(*n).control { Control::Signals(p) => format!("{:.0}@{:.0} {:?}", p.cycle(&g.tuning), p.offset, p.stages.iter().map(|s| s.green.round() as i32).collect::<Vec<_>>()), _ => String::new() };
                        t += &format!("{:4.0} ({p})", g.usual_delay(*n));
                    }
                }
                println!("{t}   city {:.2}", g.city_ratio());
            });
        }
    });
}
