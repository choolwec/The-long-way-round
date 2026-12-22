//! Medals: things worth trying for that nobody asks for.
use crate::game::Topic;
use crate::*;
use lwr_core::*;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Won {
    pub id: String,
    pub when: f64,
}
pub struct Medal {
    pub id: &'static str,
    pub title: &'static str,
    pub text: &'static str,
    /// Where things stand, and what is needed.
    pub count: fn(&Game) -> (f32, f32),
}
const fn m(id: &'static str, title: &'static str, text: &'static str, count: fn(&Game) -> (f32, f32)) -> Medal {
    Medal { id, title, text, count }
}
fn briefs(g: &Game, fix: bool) -> f32 {
    g.story.done.iter().filter(|d| d.good && d.fix == fix).count() as f32
}
fn riders(g: &Game) -> f32 {
    g.traffic.transit.lines.values().map(|l| l.riders_last).sum::<u32>() as f32
}
fn quiet_months(g: &Game) -> f32 {
    (g.now() - g.crashes.iter().map(|c| c.when).fold(LEAD as f64, f64::max)).max(0.0) as f32
}
pub const MEDALS: [Medal; 26] = [
    m("first", "First cone", "Finish a piece of work and see its result.", |g| (g.extra.works_done as f32, 1.0)),
    m("jam", "Jam breaker", "Save drivers 5,000 hours a month with one piece of work.", |g| (g.extra.best_work, 5000.0)),
    m("jam2", "Miracle worker", "Save drivers 25,000 hours a month with one piece of work.", |g| (g.extra.best_work, 25000.0)),
    m("hours", "Time given back", "Save drivers 20,000 hours a month with all your work together.", |g| (g.extra.hours_saved, 20000.0)),
    m("hours2", "A city set free", "Save drivers 100,000 hours a month with all your work together.", |g| (g.extra.hours_saved, 100000.0)),
    m("fix5", "Problem solver", "Put 5 problem junctions right.", |g| (briefs(g, true), 5.0)),
    m("fix20", "Nothing is too knotty", "Put 20 problem junctions right.", |g| (briefs(g, true), 20.0)),
    m("brief5", "Reliable", "Complete 5 briefs or requests.", |g| (briefs(g, false), 5.0)),
    m("brief15", "Indispensable", "Complete 15 briefs or requests.", |g| (briefs(g, false), 15.0)),
    m("grade_a", "Top marks", "Earn an A in an annual review.", |g| (g.reviews.iter().any(|r| r.grade == "A") as u8 as f32, 1.0)),
    m("steady", "Steady hand", "Earn an A or a B three years in a row.", |g| (g.reviews.windows(3).any(|w| w.iter().all(|r| r.grade == "A" || r.grade == "B")) as u8 as f32, 1.0)),
    m("loved", "Well thought of", "Reach 80 points of reputation.", |g| (g.reputation.score, 80.0)),
    m("riders", "Room for one more", "Carry 100 bus riders in a month.", |g| (riders(g), 100.0)),
    m("riders2", "Standing room only", "Carry 400 bus riders in a month.", |g| (riders(g), 400.0)),
    m("km5", "Road builder", "Build 5 kilometres of road.", |g| (g.built_km, 5.0)),
    m("km30", "Paving the way", "Build 30 kilometres of road.", |g| (g.built_km, 30.0)),
    m("bridge", "Over and under", "Have 3 bridges or tunnels of your own.", |g| (g.measure_crossings() as f32, 3.0)),
    m("calm", "Everybody home safe", "Go 4 months without a crash anywhere.", |g| (quiet_months(g), 4.0)),
    m("flow", "Green all the way", "Bring journeys down to 1.35 times their empty-road time after the first year.", |g| (if g.now() > LEAD as f64 + 12.0 { 1.35 / g.city_ratio().max(1.0) * 100.0 } else { 0.0 }, 100.0)),
    m("happy", "Good to live here", "Have homes 90 percent satisfied after the first year.", |g| (if g.now() > LEAD as f64 + 12.0 { g.growth.mean_content() * 100.0 } else { 0.0 }, 90.0)),
    m("tolls", "Small change", "Take ZMW 500,000 in tolls in a month.", |g| (g.money.past(Item::Tolls, 1).as_f64() as f32, 500_000.0)),
    m("programmes", "More than tarmac", "Run 5 city programmes at once.", |g| (g.extra.programmes.len() as f32, 5.0)),
    m("friends", "People person", "Keep in touch with 6 residents.", |g| (g.extra.friends.iter().filter(|f| f.left.is_none()).count() as f32, 6.0)),
    m("thanks", "Thank you", "Get 5 letters from residents whose journeys you improved.", |g| (g.extra.thanks as f32, 5.0)),
    m("old", "Old friends", "Stay in touch with the same resident for 8 years.", |g| (g.extra.friends.iter().map(|f| f.left.unwrap_or(g.now()) - f.since).fold(0.0, f64::max) as f32 / 12.0, 8.0)),
    m("term", "The long way round", "Complete your twenty years.", |g| (g.finished as u8 as f32, 1.0)),
];

impl Game {
    pub fn won(&self, id: &str) -> Option<f64> {
        self.extra.medals.iter().find(|m| m.id == id).map(|m| m.when)
    }
    pub(crate) fn check_medals(&mut self) {
        let now = self.now();
        for m in &MEDALS {
            if self.won(m.id).is_some() {
                continue;
            }
            let (have, want) = (m.count)(self);
            if have >= want {
                self.extra.medals.push(Won { id: m.id.into(), when: now });
                self.reputation.add(now, 0.5, format!("Medal: {}", m.title));
                self.tell(Topic::Medal, format!("Medal: {}", m.title), format!("{} Done. {} of {} medals won.", m.text, self.extra.medals.len(), MEDALS.len()), None, false);
            }
        }
    }
}
