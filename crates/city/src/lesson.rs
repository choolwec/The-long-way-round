//! The junction the tutorial works through, and a fair way to compare a cure with what was there before.
use crate::*;
use glam::Vec2;
use lwr_core::*;
use lwr_world::{Control, Owner, SignalPlan};

/// The second cure: a roundabout, and roads to it that are wide enough to fill it.
pub const RING: &str = "r_2";
pub const WIDE: &str = "art_4_plain";
/// Hours after a change that do not count, while the old queues clear.
const CLEARING: f64 = 3.0;

/// Watches one junction from a change until a whole day has been measured, so that every rush hour counts once.
#[derive(Clone, Debug)]
pub struct Trial {
    pub node: NodeId,
    pub at: Vec2,
    /// Seconds each driver lost before.
    pub before: f32,
    from: f64,
    hours: u32,
    sum: f32,
}
impl Trial {
    pub fn new(g: &Game, node: NodeId, at: Vec2, before: f32) -> Self {
        Self { node, at, before, from: g.now(), hours: 0, sum: 0.0 }
    }
    /// Call often: takes one reading for each hour that has passed.
    pub fn watch(&mut self, g: &Game) {
        let due = ((g.now() - self.from) * 24.0 - CLEARING).floor();
        if !self.over() && due > self.hours as f64 {
            self.hours += 1;
            self.sum += g.loss_near(self.node, self.at);
        }
    }
    pub fn share(&self) -> f32 {
        self.hours as f32 / 24.0
    }
    pub fn over(&self) -> bool {
        self.hours >= 24
    }
    pub fn after(&self) -> Option<f32> {
        (self.hours > 0).then(|| self.sum / self.hours as f32)
    }
}

/// The day from `from` on as it would have been without a change, played out in a copy of the city. Traffic changes by
/// the hour and grows by the month, so what a cure does can only be told from the same day without it.
/// The copy must be from before `from`; `old` puts back signals that had been changed by then.
pub fn without(copy: &[u8], node: NodeId, old: Option<Control>, from: f64, stop: &std::sync::atomic::AtomicBool) -> Option<f32> {
    let mut g = Game::load(copy).ok()?;
    let at = g.world.net.nodes().get(node)?.pos;
    if let Some(old) = old {
        g.build("Signal plan", |net, _| {
            net.edit_node(node).control = old;
            Ok(Default::default())
        })
        .ok()?;
    }
    while g.now() < from && !stop.load(std::sync::atomic::Ordering::Relaxed) {
        g.step();
    }
    let mut t = Trial::new(&g, node, at, 0.0);
    while !t.over() {
        if stop.load(std::sync::atomic::Ordering::Relaxed) {
            return None;
        }
        g.step();
        t.watch(&g);
    }
    t.after()
}

impl Game {
    /// Seconds each driver loses at a junction, or at whatever has been built in its place.
    pub fn loss_near(&self, node: NodeId, at: Vec2) -> f32 {
        self.site_delay(&Baseline { node: Some(node), node_pos: at, ..Default::default() })
    }
    /// A junction with signals that is bad enough to learn from, and that the player may rebuild.
    /// Every new city has a good one where Copper Road meets Westbank Road; later on it is the worst there is.
    pub fn lesson_junction(&self) -> Option<NodeId> {
        let net = &self.world.net;
        let fits = |n: &NodeId| {
            let x = net.node(*n);
            matches!(x.control, Control::Signals(_)) && x.group.is_none() && x.segs().len() > 2 && x.segs().iter().any(|s| net.seg(*s).owner != Owner::Authority) && self.usual_delay(*n) > 25.0
        };
        let known = |n: &NodeId| {
            let t = self.world.node_name(*n);
            t.contains("Copper Road") && t.contains("Westbank Road")
        };
        let worst: Vec<NodeId> = self.worst_junctions(60).into_iter().map(|x| x.0).filter(fits).collect();
        // The lesson is about the junction itself, so not one that stands in the queue of the next.
        worst.iter().find(|n| known(n)).or_else(|| worst.iter().find(|n| !self.diagnose(**n).iter().any(|f| f.what.contains("beyond the junction is full")))).copied()
    }
    /// Roads with one lane each way that lead to a place where the ring has two.
    pub fn narrow_roads(&self, at: Vec2) -> Vec<SegId> {
        let net = &self.world.net;
        let far = |n: NodeId| net.node(n).pos.distance(at);
        let thin = |s: SegId| matches!(net.road(s).id.as_str(), "coll_2" | "coll_2_med" | "coll_2_bay" | "rural_2");
        net.segs().iter().filter(|(s, x)| x.owner != Owner::Authority && far(x.a).min(far(x.b)) < 60.0 && far(x.a).max(far(x.b)) < 250.0 && thin(*s)).map(|x| x.0).collect()
    }
    /// The cure that costs nothing: greens worked out from the traffic, which then follow it.
    pub fn better_signals(&self, n: NodeId) -> Option<SignalPlan> {
        let (p, _) = self.suggest_timings(n)?;
        Some(SignalPlan { actuated: true, ..p })
    }
}
