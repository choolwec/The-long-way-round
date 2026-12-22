//! Default signal plans and the suggest-timings tool (C29 planning half).
use crate::graph::LaneGraph;
use crate::net::*;
use lwr_core::geom::turn_angle;
use lwr_core::*;

const A: TurnMask = 1 << Turn::Ahead as u8;
const L: TurnMask = 1 << Turn::Left as u8;
const R: TurnMask = 1 << Turn::Right as u8 | 1 << Turn::UTurn as u8;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PlanStyle {
    /// Opposing approaches together; right turns wait for gaps.
    Simple,
    /// Right turns get their own green where they have their own lane.
    ProtectedRight,
    /// One approach at a time.
    Split,
}

/// Makes a sensible plan for a junction as built.
pub fn plan_for(g: &LaneGraph, n: NodeId, style: PlanStyle, walk: bool) -> SignalPlan {
    let mut plan = SignalPlan::default();
    let Some(j) = g.junction(n) else { return plan };
    let mut arms: Vec<(SegId, Vec2)> = Vec::new();
    for c in &j.conns {
        let s = g.lanes[g.conns[*c as usize].from as usize].seg;
        if !arms.iter().any(|a| a.0 == s) {
            let a = j.arms.iter().find(|a| a.seg == s).unwrap();
            arms.push((s, a.dir));
        }
    }
    let stage = |moves: Vec<(SegId, TurnMask)>, green: f32| Stage { moves, green, min: 6.0, max: green * 2.0 + 5.0, walk: false };
    if style == PlanStyle::Split {
        plan.stages = arms.iter().map(|(s, _)| stage(vec![(*s, TURNS_ALL)], 16.0)).collect();
    } else {
        let mut left = arms.clone();
        while !left.is_empty() {
            let (s, d) = left.remove(0);
            let opp = left.iter().enumerate().map(|(i, x)| (i, turn_angle(d, x.1).abs())).filter(|x| x.1 > 2.3).max_by(|a, b| a.1.total_cmp(&b.1));
            let mut group = vec![s];
            if let Some((i, _)) = opp {
                group.push(left.remove(i).0);
            }
            let own_right = |s: SegId| j.conns.iter().map(|c| &g.conns[*c as usize]).any(|c| g.lanes[c.from as usize].seg == s && c.turn == Turn::Right && g.lanes[c.from as usize].arrows & (A | L) == 0);
            if style == PlanStyle::ProtectedRight && group.len() == 2 && group.iter().any(|s| own_right(*s)) {
                let rights: Vec<_> = group.iter().filter(|s| own_right(**s)).map(|s| (*s, R)).collect();
                plan.stages.push(stage(rights, 10.0));
                plan.stages.push(stage(group.iter().map(|s| (*s, if own_right(*s) { A | L } else { TURNS_ALL })).collect(), 22.0));
            } else {
                plan.stages.push(stage(group.iter().map(|s| (*s, TURNS_ALL)).collect(), 22.0));
            }
        }
    }
    if walk {
        plan.stages.push(Stage { moves: vec![], green: 10.0, min: 10.0, max: 10.0, walk: true });
    }
    plan
}

/// Webster-style timings from measured flows in vehicles an hour per approach and turn.
/// Returns the new plan and the working, so the player can check it.
pub fn suggest(g: &LaneGraph, n: NodeId, plan: &SignalPlan, flow: impl Fn(ConnIx) -> f32, t: &Tuning) -> (SignalPlan, String) {
    // Less than the textbook 1,800: drivers here start slowly, and right turns wait for gaps.
    const SATURATION: f32 = 1500.0;
    // A shorter green moves three cars and then loses its time to amber.
    const SHORTEST: f32 = 12.0;
    let Some(j) = g.junction(n) else { return (plan.clone(), String::new()) };
    let ratios: Vec<f32> = plan
        .stages
        .iter()
        .enumerate()
        .map(|(i, _)| {
            // The busiest lane decides how long a stage must be.
            let mut lanes: std::collections::BTreeMap<LaneIx, f32> = Default::default();
            for c in &j.conns {
                let conn = &g.conns[*c as usize];
                if conn.green & 1 << i != 0 {
                    *lanes.entry(conn.from).or_default() += flow(*c) / conn.green.count_ones() as f32;
                }
            }
            lanes.values().fold(0.0f32, |a, b| a.max(*b)) / SATURATION
        })
        .collect();
    let y: f32 = ratios.iter().sum();
    let walk: f32 = plan.stages.iter().filter(|s| s.walk).map(|s| s.green).sum();
    let lost = plan.stages.len() as f32 * (t.amber + t.all_red + 1.0) + walk;
    let cycle = ((1.5 * lost + 5.0) / (1.0 - y.min(0.85))).clamp(45.0, 120.0);
    let spare = (cycle - lost).max(10.0);
    let mut p = plan.clone();
    for (s, r) in p.stages.iter_mut().zip(&ratios) {
        if !s.walk {
            s.green = (spare * if y > 0.0 { r / y } else { 1.0 / ratios.len() as f32 }).clamp(SHORTEST, 80.0).round();
            s.min = t.min_green;
            s.max = (s.green * 2.0).round().max(40.0);
        }
    }
    // A junction timed by itself is no longer in step with its neighbours.
    p.offset = 0.0;
    let parts: Vec<String> = ratios.iter().map(|r| format!("{:.2}", r)).collect();
    let why = format!("Busiest-lane flow ÷ {SATURATION:.0} vehicles an hour per stage: {} (total {y:.2}). Lost time {lost:.0} s. Cycle = (1.5 × {lost:.0} + 5) ÷ (1 − {:.2}) = {cycle:.0} s, shared in proportion.{}", parts.join(" + "), y.min(0.85), if p.actuated { " Detectors then shorten or lengthen each green to suit the traffic." } else { "" });
    (p, why)
}

/// A wave needs shorter cycles than junctions on their own: unused green goes back to the street anyway.
const CUT: f32 = 0.7;
/// One junction on a green wave.
struct WaveStop {
    node: NodeId,
    /// Seconds of driving from the first junction.
    at: f32,
    /// The road arrived by when driving away from the first junction, and when driving towards it.
    from: [Option<SegId>; 2],
}
/// The road that carries straight on from `s` at `n`.
fn onward(net: &Network, n: NodeId, s: SegId) -> Option<SegId> {
    let d = -net.seg(s).dir_from(n);
    let v = net.node(n).segs().iter().filter(|o| **o != s).map(|o| (turn_angle(d, net.seg(*o).dir_from(n)).abs(), *o));
    v.min_by(|a, b| a.0.total_cmp(&b.0)).filter(|x| x.0 < 0.6).map(|x| x.1)
}
/// The street through `n` along `s`: every junction with signals, in order.
fn street(net: &Network, n: NodeId, s: SegId) -> Vec<WaveStop> {
    let has = |n: NodeId| matches!(net.node(n).control, Control::Signals(_));
    let walk = |first: SegId| {
        let (mut v, mut at, mut here, mut s, mut gap) = (vec![], 0.0, n, first, 0.0);
        let mut seen = vec![n];
        while v.len() < 6 && gap < 700.0 {
            let x = net.seg(s);
            let len = x.curve.length();
            at += len / (net.limit(s) / 3.6 * 0.88);
            gap += len;
            here = x.other(here);
            if seen.contains(&here) {
                break;
            }
            seen.push(here);
            let on = onward(net, here, s);
            if has(here) {
                v.push(WaveStop { node: here, at, from: [Some(s), on] });
                gap = 0.0;
            }
            let Some(next) = on else { break };
            s = next;
        }
        v
    };
    let ahead = walk(s);
    let behind = onward(net, n, s);
    // A ring street comes round to the same junctions from both ends.
    let known: Vec<NodeId> = ahead.iter().map(|x: &WaveStop| x.node).collect();
    let mut v: Vec<WaveStop> = behind.map(walk).unwrap_or_default().into_iter().take_while(|x| !known.contains(&x.node)).collect::<Vec<_>>().into_iter().rev().map(|x| WaveStop { at: -x.at, from: [x.from[1], x.from[0]], ..x }).collect();
    v.push(WaveStop { node: n, at: 0.0, from: [behind, Some(s)] });
    v.extend(ahead);
    v
}
/// How many junctions with signals lie on the street through `n` along `s`.
pub fn on_street(net: &Network, n: NodeId, s: SegId) -> usize {
    street(net, n, s).len()
}
/// Shared part of two greens on a clock of `c` seconds.
fn shared(a: (f32, f32), b: (f32, f32), c: f32) -> f32 {
    [-c, 0.0, c].iter().map(|k| ((a.0 + a.1).min(b.0 + k + b.1) - a.0.max(b.0 + k)).max(0.0)).sum()
}
/// Fixed plans of one length for a whole street, started so that a group let go at one junction meets green at the next.
pub fn green_wave(net: &Network, g: &LaneGraph, n: NodeId, s: SegId, flow: impl Fn(ConnIx) -> f32, t: &Tuning) -> Result<(Vec<(NodeId, SignalPlan)>, f32), String> {
    let v = street(net, n, s);
    if v.len() < 2 {
        return Err("A green wave needs at least two sets of signals along one street, no more than 700 m apart.".into());
    }
    let plans: Vec<SignalPlan> = v
        .iter()
        .map(|x| {
            let Control::Signals(p) = &net.node(x.node).control else { unreachable!() };
            suggest(g, x.node, p, &flow, t).0
        })
        .collect();
    let c = (plans.iter().map(|p| p.cycle(t)).fold(0.0, f32::max) * CUT).clamp(36.0, 90.0).round();
    let least = plans.iter().map(|p| p.stages.iter().map(|s| t.amber + t.all_red + if s.walk { s.green } else { 11.0 }).sum::<f32>()).fold(0.0, f32::max);
    let c = c.max(least.ceil());
    let mut out: Vec<(NodeId, SignalPlan)> = vec![];
    let mut last: Option<(f32, f32, f32)> = None;
    let busy = |x: &WaveStop, way: usize| g.junction(x.node).map_or(0.0, |j| j.conns.iter().filter(|c| Some(g.lanes[g.conns[**c as usize].from as usize].seg) == x.from[way]).map(|c| flow(*c)).sum::<f32>());
    let there: f32 = v.iter().map(|x| busy(x, 0)).sum();
    let back: f32 = v.iter().map(|x| busy(x, 1)).sum();
    let share = there / (there + back).max(1.0);
    for (x, mut p) in v.iter().zip(plans) {
        let gap = t.amber + t.all_red;
        let fixed: f32 = p.stages.iter().map(|s| gap + if s.walk { s.green } else { 0.0 }).sum();
        let sum: f32 = p.stages.iter().filter(|s| !s.walk).map(|s| s.green).sum();
        let room = c - fixed;
        if room < 10.0 * p.stages.iter().filter(|s| !s.walk).count() as f32 {
            return Err("One of the junctions has too many stages for a green wave. Give it a simpler plan first.".into());
        }
        p.stages.iter_mut().filter(|s| !s.walk).for_each(|s| s.green = (s.green / sum * room).round().max(8.0));
        // The largest takes up what the smallest were given.
        let over: f32 = p.stages.iter().map(|s| s.green + gap).sum::<f32>() - c;
        if let Some(s) = p.stages.iter_mut().filter(|s| !s.walk).max_by(|a, b| a.green.total_cmp(&b.green)) {
            s.green -= over;
        }
        let main = (0..p.stages.len()).filter(|i| p.stages[*i].moves.iter().any(|m| x.from.contains(&Some(m.0)) && m.1 & A != 0)).max_by(|a, b| p.stages[*a].green.total_cmp(&p.stages[*b].green)).unwrap_or(0);
        let green = p.stages[main].green;
        let start = match last {
            None => 0.0,
            Some((was, long, at)) => {
                let drive = x.at - at;
                // Cars leave a queue over a few seconds, so being a little early is best.
                let score = |k: f32| share * shared((was + drive, long), (k, green), c) + (1.0 - share) * shared((k + drive, green), (was, long), c) - 0.02 * ((was + drive - k).rem_euclid(c)).min(c * 0.5);
                (0..c as usize).map(|k| k as f32).max_by(|a, b| score(*a).total_cmp(&score(*b))).unwrap_or(0.0)
            }
        };
        last = Some((start, green, x.at));
        // The street's stage goes first. A start other than zero is what marks a plan as part of a wave.
        p.stages.rotate_left(main);
        p.actuated = true;
        p.offset = Some(start.rem_euclid(c).round()).filter(|x| *x > 0.0).unwrap_or(c);
        out.push((x.node, p));
    }
    Ok((out, c))
}
/// The junctions a green wave from `n` along `s` would take in.
pub fn street_nodes(net: &Network, n: NodeId, s: SegId) -> Vec<NodeId> {
    street(net, n, s).into_iter().map(|x| x.node).collect()
}
