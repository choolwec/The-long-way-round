//! Why is traffic failing here? Ranked, named causes with what usually helps (C48).
use crate::*;
use lwr_core::*;
use lwr_world::graph::ConflictKind;
use lwr_world::{Control, RoadClass};

#[derive(Clone, Debug)]
pub struct Finding {
    /// Share of the trouble, 0 to 1.
    pub weight: f32,
    pub what: String,
    pub advice: String,
}

impl Game {
    /// Delay by cause on the roads into a junction, recent first.
    pub fn causes_at(&self, n: NodeId) -> [f32; DelayCause::COUNT] {
        let mut d = [0.0f32; DelayCause::COUNT];
        for (i, _) in self.graph.links.iter().enumerate().filter(|(_, l)| l.to == n) {
            d.iter_mut().zip(&self.traffic.flow.stats.delay[i]).for_each(|(a, b)| *a += b);
        }
        d
    }

    pub fn diagnose(&self, n: NodeId) -> Vec<Finding> {
        let mut out: Vec<Finding> = vec![];
        let Some(j) = self.graph.junction(n) else { return out };
        let f = &self.traffic.flow;
        let node = self.world.net.node(n);
        let causes = self.causes_at(n);
        let total: f32 = causes.iter().sum::<f32>().max(1.0);
        let share = |c: DelayCause| causes[c as usize] / total;
        let mut say = |weight: f32, what: String, advice: &str| out.push(Finding { weight: weight.clamp(0.0, 1.0), what, advice: advice.into() });
        let into: Vec<usize> = (0..self.graph.links.len()).filter(|i| self.graph.links[*i].to == n).collect();
        let name = |l: usize| self.world.road_name(self.graph.links[l].seg);

        // A road beyond that is full.
        for l in into.iter().flat_map(|i| self.graph.links[*i].outs.iter().map(|o| o.0 as usize)).collect::<std::collections::BTreeSet<_>>() {
            let k = &self.graph.links[l];
            let room = k.len * k.lanes.len() as f32;
            let used: f32 = k.lanes.clone().flat_map(|x| f.on[x as usize].iter()).map(|v| f.veh[*v].len + 2.0).sum();
            if used > room * 0.8 {
                say(0.35 + share(DelayCause::Queue) * 0.6, format!("{} beyond the junction is full, so vehicles cannot leave.", name(l)), "The fault is further on. Follow the queue to the next junction, or give traffic another way out. Marking this junction keep clear stops it from locking.");
            }
        }
        // Too much traffic for a priority junction.
        let flow_in: f32 = into.iter().map(|l| f.hourly(f.stats.link_flow[*l])).sum();
        match &node.control {
            Control::Auto => {
                let ring = into.iter().any(|l| self.graph.links[*l].class == RoadClass::Ring);
                let wait = share(DelayCause::GiveWay) + share(DelayCause::Merge) * 0.5;
                if ring && wait > 0.25 {
                    say(wait, "Traffic waiting to enter the roundabout finds too few gaps.".into(), "Add a lane, a bypass for the busiest turn, or signals on the entries.");
                } else if j.arms.len() > 2 && wait > 0.2 {
                    let side = into.iter().max_by(|a, b| f.stats.delay[**a][DelayCause::GiveWay as usize].total_cmp(&f.stats.delay[**b][DelayCause::GiveWay as usize])).copied();
                    say(wait, format!("Drivers from {} wait for a gap that seldom comes.", side.map_or("the side road".into(), name)), if flow_in > 1100.0 { "At this volume signals or a roundabout would share out the time." } else { "A roundabout or a pocket for turning traffic would help." });
                }
            }
            Control::AllWayStop => say(0.5, "Every vehicle has to stop here, busy or not.".into(), "A roundabout or signals would carry about twice as much."),
            Control::Signals(p) => {
                let red = share(DelayCause::Signal);
                // Which stage is overloaded, and which is idle?
                let load: Vec<f32> = (0..p.stages.len())
                    .map(|s| {
                        let mut lanes: std::collections::BTreeMap<u32, f32> = Default::default();
                        for c in j.conns.iter().map(|c| (*c, &self.graph.conns[*c as usize])).filter(|(_, c)| c.green & 1 << s != 0) {
                            *lanes.entry(c.1.from).or_default() += f.hourly(f.stats.conn_flow[c.0 as usize]);
                        }
                        let most = lanes.values().fold(0.0f32, |a, b| a.max(*b));
                        most / (1700.0 * p.stages[s].green / p.cycle(&self.tuning))
                    })
                    .collect();
                if let (Some(hi), Some(lo)) = (load.iter().copied().reduce(f32::max), load.iter().copied().reduce(f32::min))
                    && load.len() > 1
                    && hi > 0.6
                    && lo < hi * 0.5
                {
                    say(red * 0.9 + 0.1, format!("The green time does not match the traffic: one stage is {:.0} percent used and another {:.0} percent.", hi * 100.0, lo * 100.0), if p.actuated { "Use suggested timings, or give the busy road more lanes." } else { "Use suggested timings, or let the signals follow the traffic." });
                } else if red > 0.3 {
                    say(red * 0.8, "Most time here is lost waiting at red.".into(), if p.stages.len() > 3 { "Fewer stages mean less waiting. Ban a turn or move it elsewhere." } else { "More lanes at the line, or fewer conflicting turns, would let each green carry more." });
                }
            }
        }
        // Right turners blocking everyone behind them.
        for &l in &into {
            for x in self.graph.links[l].lanes.clone() {
                let lane = &self.graph.lanes[x as usize];
                let has = |t: Turn| lane.conns.iter().any(|c| self.graph.conns[*c as usize].turn == t);
                let right: f32 = lane.conns.iter().filter(|c| self.graph.conns[**c as usize].turn == Turn::Right).map(|c| f.hourly(f.stats.conn_flow[*c as usize])).sum();
                if has(Turn::Right) && has(Turn::Ahead) && right > 40.0 && f.stats.queue[l] > 2 {
                    say(0.25 + f.stats.queue[l] as f32 * 0.03, format!("Vehicles turning right from {} hold up those going straight on.", name(l)), "Add a turn pocket, or change the lane arrows so that right turns have a lane of their own.");
                    break;
                }
            }
        }
        // Lanes that end.
        for &l in &into {
            let k = &self.graph.links[l];
            let main = k.outs.iter().find(|o| o.1 == Turn::Ahead).map(|o| self.graph.links[o.0 as usize].lanes.len());
            if j.arms.len() <= 3
                && let Some(m) = main
                && m < k.lanes.len()
                && share(DelayCause::Merge) > 0.15
            {
                say(share(DelayCause::Merge) + 0.1, format!("{} drops from {} lanes to {m}.", name(l), k.lanes.len()), "Carry the lane further, or end it where it is less busy. A zipper merge wastes less time.");
            }
            if k.len < 45.0 && f.stats.queue[l] >= 3 && k.class != RoadClass::Ring {
                say(0.3, format!("The stretch of {} before this junction is only {:.0} m long and fills at once.", name(l), k.len), "Join the two junctions into one, or move them apart.");
            }
        }
        let merges = j.conns.iter().any(|c| self.graph.conns[*c as usize].conflicts.iter().any(|x| x.kind == ConflictKind::Merge));
        if merges && share(DelayCause::Merge) > 0.3 && matches!(node.control, Control::Auto) {
            say(share(DelayCause::Merge) * 0.8, "Traffic loses time changing lanes and squeezing in.".into(), "Move the turn-lane choice point back, add a gantry, or lengthen the merge.");
        }
        for (c, what, advice) in [
            (DelayCause::Pedestrians, "People crossing stop the traffic again and again.", "An all-walk signal stage or a footbridge would separate the two."),
            (DelayCause::BusStop, "Buses standing in the lane hold up traffic behind them.", "Use a road type with bus bays, or move the stop past the junction."),
            (DelayCause::Toll, "The toll booths cannot keep up.", "Switch to free-flow lanes or add lanes at the gate."),
            (DelayCause::Incident, "An incident has blocked part of the road.", "It will clear. If crashes keep happening here, look at speed and control."),
            (DelayCause::Roadworks, "Works or a closure take away space.", "Offer a diversion until they end."),
            (DelayCause::Parking, "Drivers are circling in search of somewhere to park.", "Streets with parking nearby would take them off the road."),
        ] {
            if share(c) > 0.12 {
                say(share(c), what.into(), advice);
            }
        }
        let crashes = self.crashes_at(n, 12.0);
        if crashes >= 2 {
            say(0.2 + crashes as f32 * 0.08, format!("There have been {crashes} crashes here in the last year."), "Signals and roundabouts reduce the number of ways to collide. So does a lower speed limit.");
        }
        out.sort_by(|a, b| b.weight.total_cmp(&a.weight));
        out.dedup_by(|a, b| a.what == b.what);
        out.truncate(4);
        if out.is_empty() {
            let calm = self.junction_delay(n) < 8.0;
            out.push(if calm { Finding { weight: 0.0, what: "Traffic is getting through without much delay.".into(), advice: "Nothing needs doing.".into() } } else { Finding { weight: 0.3, what: format!("The junction is simply busy: about {} vehicles an hour arrive.", text::number(flow_in as i64)), advice: "A junction with more capacity, or another route for part of the traffic, would help.".into() } });
        }
        out
    }
}
