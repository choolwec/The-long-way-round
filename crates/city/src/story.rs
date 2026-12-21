//! Story challenges and junction fixes: release, progress, success and failure (C46, C47).
use crate::game::Topic;
use crate::*;
use lwr_core::*;
use serde::{Deserialize, Serialize};

/// Goals carry a tag that the compact save format cannot read back, so they are kept as text.
mod as_json {
    use serde::{Deserialize, Deserializer, Serializer, de::Error, ser::Error as _};
    pub fn serialize<S: Serializer>(v: &[crate::Goal], s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&serde_json::to_string(v).map_err(S::Error::custom)?)
    }
    pub fn deserialize<'de, D: Deserializer<'de>>(d: D) -> Result<Vec<crate::Goal>, D::Error> {
        serde_json::from_str(&String::deserialize(d)?).map_err(D::Error::custom)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Active {
    pub id: String,
    pub fix: bool,
    pub mandatory: bool,
    pub title: String,
    pub from: String,
    pub text: String,
    pub hint: String,
    #[serde(with = "as_json")]
    pub goals: Vec<Goal>,
    pub base: Baseline,
    pub progress: Vec<Progress>,
    /// Running mean of each goal's measure.
    pub level: Vec<f32>,
    pub started: f64,
    pub deadline: f64,
    pub reward: f64,
    pub points: f32,
    pub at: Vec2,
    /// Checks in a row with every goal met.
    pub held: u8,
    pub warned: bool,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Done {
    pub id: String,
    pub title: String,
    pub when: f64,
    pub good: bool,
    pub fix: bool,
    /// Delay before and after, for junction fixes.
    pub before: f32,
    pub after: f32,
}
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Story {
    pub next: usize,
    pub active: Vec<Active>,
    pub done: Vec<Done>,
    pub last_release: f64,
    /// Running means for the next brief, so that its starting point is a fair one.
    pub ahead: Vec<f32>,
}

impl Game {
    pub(crate) fn start_story(&mut self) {
        self.tell(Topic::Story, "Welcome to the region", "You look after every road, junction and bus here, but not the city itself. It will change around you, whatever you do. Your first brief will arrive shortly. Until then, look around: click any vehicle to see who is driving and why.", None, false);
    }
    pub(crate) fn month_story(&mut self) {
        self.check_briefs();
        self.release();
    }
    /// Stories come in a fixed order, each only when its month has come and the last has been dealt with.
    pub(crate) fn release(&mut self) {
        let now = self.now();
        let Some(c) = challenges().get(self.story.next) else { return };
        let stories = self.story.active.iter().filter(|a| !a.fix).count();
        let must = self.story.active.iter().filter(|a| !a.fix && a.mandatory).count();
        if (c.month as f64) > now - LEAD as f64 || stories >= 2 || c.mandatory && must >= 1 && now - self.story.last_release < 8.0 || now - self.story.last_release < 3.0 && self.story.next > 0 || self.story.next > 0 && self.director.running.iter().any(|e| e.def().large) {
            return;
        }
        self.story.last_release = now;
        let (centre, _) = self.circle(&c.at);
        let node = c.goals.iter().any(|g| matches!(g, Goal::Junction { .. })).then(|| self.pick_junction(centre)).flatten();
        let mut goals = c.goals.clone();
        if node.is_none() {
            goals.retain(|g| !matches!(g, Goal::Junction { .. }));
        }
        let base = self.baseline(&goals, node);
        self.story.next += 1;
        self.story.ahead.clear();
        let deadline = (now + (c.time as f32 * self.difficulty.notice) as f64).floor() + 1.0;
        let at = node.map_or(centre, |n| self.world.net.node(n).pos);
        self.money.add(Item::Rewards, Money::from_f64(c.advance));
        let a = Active { id: c.id.clone(), fix: false, mandatory: c.mandatory, title: c.title.clone(), from: c.from.clone(), text: c.text.clone(), hint: c.hint.clone(), goals, level: base.values.clone(), base, progress: vec![], started: now, deadline, reward: c.reward, points: c.points, at, held: 0, warned: false };
        self.story.active.push(a);
        self.tell(Topic::Story, format!("{}: {}", if c.mandatory { "New brief" } else { "Request" }, c.title), format!("{} Funding of {} has been paid in advance. Deadline: {}.", c.text, text::money(Money::from_f64(c.advance)), text::date(Clock { t: deadline })), Some(at), true);
        self.check_briefs();
    }
    /// The junction near a place that wastes the most time and that the player may change.
    fn pick_junction(&self, at: Vec2) -> Option<NodeId> {
        let worst = self.worst_junctions(300);
        let open = |n: &NodeId| self.world.net.node(*n).segs().iter().any(|s| self.world.net.seg(*s).owner != lwr_world::Owner::Authority);
        let near = |r: f32| worst.iter().map(|x| x.0).filter(open).find(|n| self.world.net.node(*n).pos.distance(at) < r && self.usual_delay(*n) > 8.0);
        near(600.0).or_else(|| near(1200.0)).or_else(|| near(9000.0))
    }
    pub(crate) fn open_problem(&mut self, p: &'static Problem, n: NodeId) {
        let now = self.now();
        let name = self.world.node_name(n);
        let at = self.world.net.node(n).pos;
        let goals = vec![Goal::Junction { cut: p.cut }];
        let base = self.baseline(&goals, Some(n));
        let deadline = (now + (p.months as f32 * self.difficulty.notice) as f64).floor() + 1.0;
        let text = p.text.replace("{place}", &name);
        self.money.add(Item::Rewards, Money::from_f64(p.budget));
        self.story.active.push(Active { id: p.id.clone(), fix: true, mandatory: false, title: p.title.clone(), from: "Traffic control room".into(), text: text.clone(), hint: p.hint.clone(), goals, level: base.values.clone(), base, progress: vec![], started: now, deadline, reward: p.budget * 0.5, points: p.points, at, held: 0, warned: false });
        self.tell(Topic::Story, format!("Problem junction: {}", p.title), format!("{text} The council offers {} to put it right by {}.", text::money(Money::from_f64(p.budget)), text::date(Clock { t: deadline })), Some(at), true);
        self.check_briefs();
    }

    pub(crate) fn check_briefs(&mut self) {
        let now = self.now();
        let mut over: Vec<(usize, bool)> = vec![];
        let mut late = vec![];
        for i in 0..self.story.active.len() {
            let a = &self.story.active[i];
            let p: Vec<Progress> = a.goals.iter().enumerate().map(|(k, g)| self.progress(g, k, &a.base, a.level.get(k).copied())).collect();
            // Give a change a month to prove itself.
            let all = p.iter().all(|x| x.done) && now - a.started > 1.0;
            let a = &mut self.story.active[i];
            a.progress = p;
            a.held = if all { a.held + 1 } else { 0 };
            if a.held >= 4 {
                over.push((i, true));
            } else if now >= a.deadline && !all {
                over.push((i, false));
            } else if a.deadline - now < 2.0 && !a.warned && !all {
                a.warned = true;
                late.push((a.title.clone(), a.at));
            }
        }
        for (t, at) in late {
            self.tell(Topic::Story, format!("{t}: two months left"), "The goals are not met yet. The brief shows what is missing.", Some(at), true);
        }
        for (i, good) in over.into_iter().rev() {
            let a = self.story.active.remove(i);
            self.close_brief(a, good);
        }
    }
    fn close_brief(&mut self, a: Active, good: bool) {
        let now = self.now();
        let before = a.base.values.first().copied().unwrap_or(0.0);
        let after = a.level.first().copied().unwrap_or(0.0);
        self.story.done.push(Done { id: a.id.clone(), title: a.title.clone(), when: now, good, fix: a.fix, before, after });
        let change = if a.fix { format!(" Average delay went from {before:.0} s to {after:.0} s.") } else { String::new() };
        if good {
            self.money.add(Item::Rewards, Money::from_f64(a.reward));
            self.reputation.add(now, a.points, a.title.clone());
            self.tell(Topic::Story, format!("{}: done", a.title), format!("{} is pleased.{change} You receive {} and {:.0} points of reputation.", a.from, text::money(Money::from_f64(a.reward)), a.points), Some(a.at), true);
        } else if a.mandatory {
            let fine = Money::from_f64((a.reward * 0.35).max(1e6));
            self.money.add(Item::Penalties, -fine);
            self.reputation.add(now, -a.points * 0.8, format!("{}: deadline missed", a.title));
            self.tell(Topic::Story, format!("{}: deadline missed", a.title), format!("The council has withheld {}.{change} The work you did stays in place, and the next brief will come.", text::money(fine)), Some(a.at), true);
        } else {
            self.reputation.add(now, -a.points * 0.25, format!("{}: not finished", a.title));
            self.tell(Topic::Story, format!("{}: time is up", a.title), format!("The offer has lapsed.{change}"), Some(a.at), false);
        }
    }
}
