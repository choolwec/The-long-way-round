//! What each piece of work achieved: time lost around it before, and again once traffic has settled.
use crate::game::Topic;
use crate::*;
use lwr_core::slab::Key;
use lwr_core::*;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Work {
    pub title: String,
    pub place: String,
    pub when: f64,
    pub at: Vec2,
    /// Metres around the work that are counted.
    pub reach: f32,
    pub cost: Money,
    /// Vehicle hours lost a month in that circle.
    pub before: f32,
    pub after: Option<f32>,
    /// Hours lost in the rest of the city at the time, to tell the work from the trend.
    #[serde(default)]
    pub rest: f32,
    /// What the same circle would lose now had it followed the rest of the city.
    #[serde(default)]
    pub expected: f32,
    /// When it is looked at again.
    pub due: f64,
    /// Moments of the actions that make it up, so that undoing them removes them.
    pub parts: Vec<f64>,
}
impl Work {
    pub fn saved(&self) -> f32 {
        self.after.map_or(0.0, |a| self.expected - a)
    }
}

/// Junctions with the vehicle hours a month lost at each.
pub(crate) type Losses = Vec<(Vec2, f32)>;

impl Game {
    pub(crate) fn losses(&self) -> Losses {
        self.world
            .net
            .nodes()
            .iter()
            .filter_map(|(id, n)| {
                let d = *self.node_delay.get(id.slot())?;
                let f = *self.extra.node_flow.get(id.slot())?;
                (d > 0.0 && f > 0.0).then(|| (n.pos, d * self.traffic.flow.hourly(f) * 720.0 / 3600.0))
            })
            .collect()
    }
    fn lost_near(l: &Losses, at: Vec2, reach: f32) -> f32 {
        l.iter().filter(|x| x.0.distance(at) < reach).map(|x| x.1).sum()
    }
    /// Notes work that has just been done. `places` are points on it.
    pub(crate) fn note_work(&mut self, what: &str, places: &[Vec2], cost: Money, before: Losses, stamp: f64) {
        let now = self.now();
        if places.is_empty() || now < LEAD as f64 + 0.3 {
            return;
        }
        let at = places.iter().copied().sum::<Vec2>() / places.len() as f32;
        let reach = (places.iter().map(|p| p.distance(at)).fold(0.0, f32::max) + 110.0).min(700.0);
        // Work next to unfinished work is part of the same job.
        if let Some(w) = self.extra.works.iter_mut().find(|w| w.after.is_none() && now - w.when < 1.0 && w.at.distance(at) < w.reach.max(reach)) {
            w.cost += cost;
            w.parts.push(stamp);
            w.due = now + 1.6;
            let far = w.at.distance(at) + reach;
            if far > w.reach {
                // The circle grows; what was lost in the new part is counted too.
                let r = far.min(900.0);
                let more = before.iter().filter(|x| (w.reach..r).contains(&x.0.distance(w.at))).map(|x| x.1).sum::<f32>();
                w.before += more;
                w.rest = (w.rest - more).max(0.0);
                w.reach = r;
            }
            return;
        }
        let place = self.world.net.nodes().iter().filter(|(_, n)| n.segs().len() > 2).min_by(|a, b| a.1.pos.distance(at).total_cmp(&b.1.pos.distance(at))).map_or(String::new(), |n| self.world.node_name(n.0));
        let w = Work { title: what.into(), place, when: now, at, reach, cost, before: Self::lost_near(&before, at, reach), rest: before.iter().filter(|x| x.0.distance(at) >= reach).map(|x| x.1).sum(), expected: 0.0, after: None, due: now + 1.6, parts: vec![stamp] };
        self.extra.works.push(w);
        if self.extra.works.len() > 120 {
            self.extra.works.remove(0);
        }
    }
    /// An action was taken back.
    pub(crate) fn forget_work(&mut self, stamp: f64, cost: Money) {
        for w in self.extra.works.iter_mut().filter(|w| w.after.is_none() && w.parts.contains(&stamp)) {
            w.parts.retain(|p| *p != stamp);
            w.cost -= cost;
        }
        self.extra.works.retain(|w| !w.parts.is_empty());
    }
    pub(crate) fn check_works(&mut self) {
        let now = self.now();
        if !self.extra.works.iter().any(|w| w.after.is_none() && w.due <= now) {
            return;
        }
        let l = self.losses();
        let mut say = vec![];
        for w in self.extra.works.iter_mut().filter(|w| w.after.is_none() && w.due <= now) {
            let after = Self::lost_near(&l, w.at, w.reach);
            // The whole city has better and worse months; only the difference is the work's own doing.
            let rest: f32 = l.iter().filter(|x| x.0.distance(w.at) >= w.reach).map(|x| x.1).sum();
            let trend = if w.rest > 50.0 { (rest / w.rest).clamp(0.6, 1.8) } else { 1.0 };
            w.expected = w.before * trend;
            w.after = Some(after);
            self.extra.works_done += 1;
            let saved = w.expected - after;
            self.extra.hours_saved += saved;
            self.extra.best_work = self.extra.best_work.max(saved);
            // Small change is no news.
            if w.before.max(after) < 60.0 {
                continue;
            }
            let share = (after / w.expected.max(1.0) - 1.0) * 100.0;
            let verdict = match share {
                s if s < -40.0 => "A great success",
                s if s < -12.0 => "It worked",
                s if s < 12.0 => "Little has changed",
                _ => "Worse than before",
            };
            let end = match share {
                s if s < -12.0 => format!(" Drivers save about {} between them every month.", text::plural(saved.round() as usize, "hour", "hours")),
                s if s < 12.0 => " The cause may lie at another junction close by.".into(),
                _ => " A better road often attracts more traffic, or the queue has moved. The junction panel shows what holds people up now.".into(),
            };
            let drift = match trend {
                t if t > 1.08 => format!(" Traffic elsewhere became {:.0} percent slower meanwhile, and that is allowed for.", (t - 1.0) * 100.0),
                t if t < 0.92 => format!(" Traffic elsewhere eased by {:.0} percent meanwhile, and that is allowed for.", (1.0 - t) * 100.0),
                _ => String::new(),
            };
            let cost = if w.cost > Money::ZERO { format!(" It cost {}.", text::money(w.cost)) } else { String::new() };
            say.push((format!("{verdict}: {}", w.place), format!("{} at {}: time lost there went from {} to {} hours a month.{drift}{end}{cost}", w.title, w.place, text::number(w.before as i64), text::number(after as i64)), w.at));
        }
        for (a, b, at) in say {
            self.tell(Topic::Network, a, b, Some(at), false);
        }
    }
}
