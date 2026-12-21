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
    const SATURATION: f32 = 1800.0;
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
    let lost = plan.stages.len() as f32 * (t.amber + t.all_red - 1.0) + walk;
    let cycle = ((1.5 * lost + 5.0) / (1.0 - y.min(0.85))).clamp(30.0, 120.0);
    let spare = (cycle - lost).max(10.0);
    let mut p = plan.clone();
    for (s, r) in p.stages.iter_mut().zip(&ratios) {
        if !s.walk {
            s.green = (spare * if y > 0.0 { r / y } else { 1.0 / ratios.len() as f32 }).clamp(t.min_green, 80.0).round();
            s.min = t.min_green;
            s.max = (s.green * 1.6).round().max(40.0);
        }
    }
    let parts: Vec<String> = ratios.iter().map(|r| format!("{:.2}", r)).collect();
    let why = format!("Busiest-lane flow ÷ {SATURATION:.0} vehicles an hour per stage: {} (total {y:.2}). Lost time {lost:.0} s. Cycle = (1.5 × {lost:.0} + 5) ÷ (1 − {:.2}) = {cycle:.0} s, shared in proportion.", parts.join(" + "), y.min(0.85));
    (p, why)
}
