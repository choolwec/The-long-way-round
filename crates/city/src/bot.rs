//! Two simple players for checking balance (C50): one does nothing, one is a plain engineer.
use crate::edit::Quote;
use crate::*;
use lwr_core::*;
use lwr_world::template::{self, Params};
use lwr_world::edit::Built;
use lwr_world::{Control, Owner, SignalPlan};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Bot {
    Nothing,
    Engineer,
}

#[derive(Default)]
pub struct Hand {
    last: BTreeMap<NodeId, f64>,
    tried: BTreeMap<[i32; 2], u32>,
    pub works: Vec<String>,
    pub refused: BTreeMap<String, u32>,
}

impl Hand {
    /// Called once a simulated month.
    pub fn play(&mut self, bot: Bot, g: &mut Game) {
        if bot == Bot::Nothing {
            return;
        }
        self.buses(g);
        if g.extra.way == Way::Short("buses".into()) {
            self.network(g);
        }
        let now = g.now();
        // Marked junctions first, then whatever wastes most time.
        let mut list: Vec<NodeId> = g.story.active.iter().filter_map(|a| a.base.node).filter(|n| g.world.net.nodes().contains(*n)).collect();
        list.extend(g.worst_junctions(12).iter().filter(|x| x.1 > 12.0).map(|x| x.0));
        list.retain(|n| self.last.get(n).is_none_or(|t| now - t > 5.0));
        // A full purse is no use to anybody: more teams go out when there is money for them.
        let teams = 2 + (g.money.balance.as_f64() / 60e6).clamp(0.0, 6.0) as usize;
        for n in list.into_iter().take(teams) {
            // The first piece of work may have swallowed the second junction.
            if g.world.net.nodes().contains(n) {
                self.last.insert(n, now);
                self.improve(g, n);
            }
        }
    }
    /// Works through the usual remedies in order of price: timings, wider approaches, a new layout.
    fn improve(&mut self, g: &mut Game, n: NodeId) {
        let name = g.world.node_name(n);
        let at = g.world.net.node(n).pos;
        let tried = self.tried.entry([at.x as i32 / 40, at.y as i32 / 40]).or_default();
        *tried += 1;
        let tried = *tried;
        let signals = matches!(g.world.net.node(n).control, Control::Signals(_));
        if signals && tried % 4 == 1 {
            let Some((p, _)) = g.suggest_timings(n) else { return };
            let r = g.build("Signal timings", |net, _| {
                net.edit_node(n).control = Control::Signals(p);
                Ok(Built::default())
            });
            self.note(r, format!("{name}: timings"));
            return;
        }
        if tried % 4 != 3 {
            for s in g.world.net.node(n).segs().to_vec() {
                let to = match g.world.net.road(s).id.as_str() {
                    "local_narrow" | "local_2" | "local_2_park" => "coll_2_med",
                    "coll_2" | "coll_2_bay" | "coll_2_med" => "art_4_plain",
                    "art_4_plain" | "art_4" => "art_6",
                    _ => continue,
                };
                let Some(ix) = g.world.net.lib.find(to) else { continue };
                let r = g.build("Widen", |net, _| lwr_world::edit::upgrade(net, s, ix).map(|cost| Built { segs: vec![s], cost, ..Default::default() }));
                self.note(r, format!("{name}: widened to {to}"));
            }
            if signals {
                let walk = matches!(&g.world.net.node(n).control, Control::Signals(p) if p.stages.iter().any(|s| s.walk));
                let p = lwr_world::signals::plan_for(&g.graph, n, lwr_world::signals::PlanStyle::Simple, walk);
                let r = g.build("Signal plan", |net, _| {
                    net.edit_node(n).control = Control::Signals(SignalPlan { actuated: true, ..p });
                    Ok(Built::default())
                });
                self.note(r, format!("{name}: new stages"));
            }
            return;
        }
        let arms = g.world.net.node(n).segs().len();
        if g.world.net.node(n).segs().iter().any(|s| g.world.net.seg(*s).owner == Owner::Authority) {
            return;
        }
        let tuning = g.tuning.clone();
        let choice: &[&str] = if arms == 3 { &["r_2", "s_t"] } else { &["r_3", "r_2", "s_x"] };
        for id in choice {
            let Some(t) = template::find(id) else { continue };
            let r = g.build(&t.name, |net, terrain| template::place(net, terrain, &tuning, t, &Params::default(), at, Some(n)).map(|p| Built { segs: p.segs, cost: p.cost, ..Default::default() }));
            if self.note(r, format!("{name}: {}", t.name)) {
                return;
            }
        }
    }
    fn note(&mut self, r: Result<Quote, String>, what: String) -> bool {
        match r {
            Ok(q) => self.works.push(format!("{what} ({})", text::money(q.total()))),
            Err(e) => {
                *self.refused.entry(e).or_default() += 1;
                return false;
            }
        }
        true
    }
    /// A line from each of the largest areas to the busiest place in the city, with stops both ways.
    fn network(&mut self, g: &mut Game) {
        if g.traffic.transit.lines.len() >= 6 {
            return;
        }
        let mut areas: Vec<(Vec2, f32)> = g.world.area_seeds.iter().map(|a| (Vec2::from(a.centre), a.radius[0] + a.radius[1])).collect();
        areas.sort_by(|a, b| b.1.total_cmp(&a.1));
        let homes = |g: &Game, p: Vec2| g.world.buildings.values().filter(|b| b.obb.c.distance(p) < 500.0).map(|b| 1.0 + b.level as f32).sum::<f32>();
        let Some(hub) = areas.iter().map(|a| a.0).max_by(|a, b| homes(g, *a).total_cmp(&homes(g, *b))) else { return };
        for (k, (from, _)) in areas.into_iter().filter(|a| a.0.distance(hub) > 500.0).take(6).enumerate() {
            let n = (from.distance(hub) / 420.0).ceil().max(2.0) as usize;
            let side = (hub - from).normalize().perp();
            let mut stops = vec![];
            for i in (0..=n).chain((1..n).rev().map(|i| i + 1000)) {
                let (i, s) = (i % 1000, if i < 1000 { 1.0 } else { -1.0 });
                let p = from.lerp(hub, i as f32 / n as f32) + side * 8.0 * s;
                // The nearest road that will take a stop.
                for q in (0..60).map(|j| p + Vec2::from_angle(j as f32 * 2.4) * j as f32 * 4.0) {
                    if let Ok(id) = g.traffic.transit.add_stop(&g.graph, &g.world.net, format!("Stop {}", k * 100 + i), q) {
                        stops.push(id);
                        break;
                    }
                }
            }
            match g.traffic.transit.add_line(format!("Line {}", k + 1), [230, 120, 30], stops, 10, 8.0) {
                Ok(_) => self.works.push("Bus line".into()),
                Err(e) => *self.refused.entry(e).or_default() += 1,
            }
        }
    }
    fn buses(&mut self, g: &mut Game) {
        let wanted: Vec<Vec<String>> = g
            .story
            .active
            .iter()
            .flat_map(|a| &a.goals)
            .filter_map(|x| match x {
                Goal::LineServes { sites } => Some(sites.clone()),
                _ => None,
            })
            .collect();
        for sites in wanted {
            if !g.traffic.transit.lines.is_empty() {
                continue;
            }
            let mut stops = vec![];
            for s in &sites {
                let Some((_, at)) = g.find_place(s) else { continue };
                if let Ok(id) = g.traffic.transit.add_stop(&g.graph, &g.world.net, s.clone(), at) {
                    stops.push(id);
                }
            }
            let back: Vec<StopId> = stops.iter().rev().skip(1).take(stops.len().saturating_sub(2)).copied().collect();
            stops.extend(back);
            match g.traffic.transit.add_line("Line 1".into(), [230, 120, 30], stops, 8, 10.0) {
                Ok(_) => self.works.push("Bus line".into()),
                Err(e) => *self.refused.entry(e).or_default() += 1,
            }
        }
    }
}
