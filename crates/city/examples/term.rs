//! Plays whole years without pictures: `term [years] [nothing|engineer] [preset 0-2] [seed] [load-from] [save-to]`.
use lwr_city::bot::{Bot, Hand};
use lwr_city::*;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let arg = |i: usize, d: &str| a.get(i).cloned().unwrap_or(d.into());
    let years: f64 = arg(1, "1").parse().unwrap();
    let bot = if arg(2, "nothing") == "engineer" { Bot::Engineer } else { Bot::Nothing };
    let preset: usize = arg(3, "1").parse().unwrap();
    let mut g = match a.get(5).filter(|f| *f != "-") {
        Some(f) => Game::load(&std::fs::read(f).unwrap()).unwrap(),
        None => {
            // WAY=free or the name of a short game plays that instead of the twenty years.
            let way = std::env::var("WAY").map_or(Way::Term, |w| if w == "free" { Way::Free } else { Way::Short(w) });
            let mut g = Game::new_way(arg(4, "3").parse().unwrap(), Difficulty::presets()[preset].clone(), Default::default(), way);
            g.warm_up();
            g
        }
    };
    let mut hand = Hand::default();
    let end = g.now() + years * 12.0;
    let mut seen = g.inbox.first().map_or(0, |n| n.id);
    let t0 = std::time::Instant::now();
    let mut steps = 0u32;
    while g.now() < end {
        let day = g.now().floor();
        g.step();
        steps += 1;
        if g.now().floor() == day {
            continue;
        }
        hand.play(bot, &mut g);
        for n in g.inbox.iter().rev().filter(|n| n.id > seen) {
            println!("      {} [{}] {} | {}", g.clock().month(), n.topic.name(), n.title, n.text.chars().take(150).collect::<String>());
        }
        seen = g.inbox.first().map_or(0, |n| n.id);
        println!(
            "month {:3} road {:5} ratio {:.2} trips {} failed {} rep {:.0} funds {:.1}M happy {:.2} crashes {} incidents {} blds {} ms/step {:.2}",
            g.clock().month(), g.traffic.flow.count(), g.city_ratio(), g.tally.trips, g.tally.failed, g.reputation.score, g.money.balance.as_f64() / 1e6, g.growth.mean_content(), g.crashes.len(), g.incidents.len(), g.world.buildings.len(),
            t0.elapsed().as_secs_f64() * 1000.0 / steps as f64
        );
    }
    for (n, _) in g.worst_junctions(5) {
        println!("WORST {} usual {:.0} s", g.world.node_name(n), g.usual_delay(n));
        for f in g.diagnose(n) {
            println!("   {:.2} {} -> {}", f.weight, f.what, f.advice);
        }
        for (i, l) in g.graph.links.iter().enumerate().filter(|(_, l)| l.to == n) {
            let f = &g.traffic.flow;
            let lanes: Vec<String> = l.lanes.clone().map(|x| { let c = &g.graph.lanes[x as usize].conns; format!("arrows {:03b} on {} flow {:.0}", g.graph.lanes[x as usize].arrows, f.on[x as usize].len(), c.iter().map(|c| f.hourly(f.stats.conn_flow[*c as usize])).sum::<f32>()) }).collect();
            println!("   {} {:.0} m, queue {}, causes {:?}: {lanes:?}", g.world.net.road(l.seg).id, l.len, f.stats.queue[i], f.stats.delay[i].map(|x| x as i32));
        }
        if let lwr_world::Control::Signals(p) = &g.world.net.node(n).control {
            println!("   stages {:?}", p.stages.iter().map(|s| (s.green, s.max, s.moves.iter().map(|m| m.1).collect::<Vec<_>>())).collect::<Vec<_>>());
        }
    }
    for l in g.traffic.transit.lines.values() {
        println!("LINE {} {} stops, {} of {} buses, {} riders last month, round {:.0} s, headway {:.0} s, {:?}", l.name, l.stops.len(), l.running.len(), l.buses, l.riders_last, l.round, l.headway, l.trouble);
    }
    if let Some(s) = g.score() {
        println!("SCORE {} {s:.2} {:?}", g.extra.way.name(), g.extra.result);
    }
    println!("saved {:.0} h, best {:.0}, works {}, thanks {}, medals {:?}", g.extra.hours_saved, g.extra.best_work, g.extra.works_done, g.extra.thanks, g.extra.medals.iter().map(|m| m.id.as_str()).collect::<Vec<_>>());
    println!("works {:#?}\nrefused {:#?}\nfaults {:?}", hand.works, hand.refused, g.faults());
    for d in &g.story.done {
        println!("done {} good {} at {:.0} {:.0}->{:.0}", d.id, d.good, d.when, d.before, d.after);
    }
    if let Some(f) = a.get(6) {
        std::fs::write(f, g.save().unwrap()).unwrap();
    }
}
