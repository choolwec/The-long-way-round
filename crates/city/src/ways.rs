//! Ways to play: the twenty-year term, free building, and short games with one aim and a score.
use crate::director::Planned;
use crate::game::Topic;
use crate::*;
use lwr_core::*;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Way {
    /// Twenty years of briefs, rules and reviews.
    #[default]
    Term,
    /// All the money in the world and nobody asking for anything.
    Free,
    Short(String),
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Outcome {
    pub score: f32,
    /// 0 none, 1 bronze, 2 silver, 3 gold.
    pub medal: u8,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Measure {
    /// Journey time against empty roads; less is better.
    Journeys,
    HoursSaved,
    Riders,
    Fixes,
    Satisfaction,
}
pub struct Short {
    pub id: &'static str,
    pub title: &'static str,
    pub text: &'static str,
    pub months: u32,
    pub funds: i64,
    /// Yearly grant.
    pub grant: i64,
    pub demand: f32,
    pub measure: Measure,
    /// Bronze, silver, gold.
    pub goals: [f32; 3],
}
pub const SHORTS: [Short; 6] = [
    Short { id: "gridlock", title: "Gridlock", text: "Everybody drives, all at once. Get the city moving again in a year.", months: 12, funds: 70_000_000, grant: 30_000_000, demand: 1.35, measure: Measure::Journeys, goals: [2.0, 1.75, 1.5] },
    Short { id: "bridge", title: "The bridge is out", text: "The busiest bridge has closed and will not reopen. Keep both sides of the river moving for a year.", months: 12, funds: 80_000_000, grant: 20_000_000, demand: 1.0, measure: Measure::Journeys, goals: [1.58, 1.46, 1.34] },
    Short { id: "shoestring", title: "Shoestring", text: "Almost no money for eighteen months. Find the small changes that save the most time.", months: 18, funds: 6_000_000, grant: 2_400_000, demand: 1.1, measure: Measure::HoursSaved, goals: [25000.0, 60000.0, 100000.0] },
    Short { id: "buses", title: "Bus town", text: "Build a bus network from nothing and fill it. Riders in the last month decide.", months: 18, funds: 50_000_000, grant: 20_000_000, demand: 1.1, measure: Measure::Riders, goals: [150.0, 350.0, 600.0] },
    Short { id: "knots", title: "Twenty knots", text: "Problem junctions arrive one after another for two years. Put right as many as you can.", months: 24, funds: 30_000_000, grant: 24_000_000, demand: 1.15, measure: Measure::Fixes, goals: [5.0, 10.0, 16.0] },
    Short { id: "quiet", title: "Peace and quiet", text: "Make the city a good place to live in eighteen months: less noise, safer crossings, shorter journeys.", months: 18, funds: 60_000_000, grant: 20_000_000, demand: 1.1, measure: Measure::Satisfaction, goals: [80.0, 84.0, 88.0] },
];
pub const MEDAL_NAMES: [&str; 4] = ["no medal", "bronze", "silver", "gold"];

impl Way {
    pub fn short(&self) -> Option<&'static Short> {
        let Self::Short(id) = self else { return None };
        SHORTS.iter().find(|s| s.id == id)
    }
    pub fn name(&self) -> &'static str {
        match self {
            Self::Term => "Twenty years",
            Self::Free => "Free building",
            Self::Short(_) => self.short().map_or("Short game", |s| s.title),
        }
    }
}
impl Measure {
    pub fn text(self) -> &'static str {
        ["Journeys, against empty roads", "Driver hours saved a month", "Bus riders last month", "Junctions put right", "Homes satisfied"][self as usize]
    }
    pub fn show(self, v: f32) -> String {
        match self {
            Self::Journeys => format!("{v:.2} times"),
            Self::Satisfaction => format!("{v:.0}%"),
            _ => text::number(v.round() as i64),
        }
    }
    pub fn less(self) -> bool {
        self == Self::Journeys
    }
}
impl Short {
    pub fn medal(&self, score: f32) -> u8 {
        self.goals.iter().filter(|g| if self.measure.less() { score <= **g } else { score >= **g }).count() as u8
    }
}

const ENDLESS: i64 = 1_000_000_000;

impl Game {
    pub fn new_way(seed: u64, mut d: Difficulty, mut t: Tuning, way: Way) -> Self {
        if let Some(s) = way.short() {
            // Medals mean the same for everybody.
            d = Difficulty::standard();
            d.demand *= s.demand;
            t.start_funds = s.funds as f64;
            t.annual_grant = s.grant as f64;
        }
        let mut g = Self::new(seed, d, t);
        g.extra.way = way;
        g.inbox.clear();
        g.start_story();
        if g.extra.way == Way::Free {
            g.money.balance = Money::zmw(ENDLESS);
        }
        if g.extra.way == (Way::Short("bridge".into()))
            && let Some(b) = g.busiest_bridge()
        {
            g.world.net.edit_seg(b).bans.clear();
            let start = LEAD as f64 + 0.23;
            let e = Planned { id: "bridge_out".into(), start, end: start + 1200.0, at: g.world.net.seg(b).curve.at(0.5), place: g.world.road_name(b), shut: vec![b], people: 0, before: 0.0, tally: Default::default() };
            g.director.planned.push(e);
        }
        g
    }
    /// Briefs, rules and reviews belong to the long game.
    pub fn is_term(&self) -> bool {
        self.extra.way == Way::Term
    }
    pub fn score(&self) -> Option<f32> {
        let s = self.extra.way.short()?;
        Some(match s.measure {
            Measure::Journeys => self.city_ratio(),
            Measure::HoursSaved => self.extra.hours_saved,
            Measure::Riders => self.traffic.transit.lines.values().map(|l| l.riders_last).sum::<u32>() as f32,
            Measure::Fixes => self.story.done.iter().filter(|d| d.good && d.fix).count() as f32,
            Measure::Satisfaction => self.growth.mean_content() * 100.0,
        })
    }
    /// The twenty years or the short game have come to their end.
    pub fn over(&self) -> bool {
        self.finished && self.is_term() || self.extra.result.is_some()
    }
    /// Months left of a short game.
    pub fn months_left(&self) -> Option<f64> {
        let s = self.extra.way.short()?;
        self.extra.result.is_none().then(|| (LEAD as f64 + s.months as f64 - self.now()).max(0.0))
    }
    pub(crate) fn month_way(&mut self) {
        if self.extra.way == Way::Free {
            self.money.balance = self.money.balance.max(Money::zmw(ENDLESS));
        }
        let (Some(s), Some(left), Some(score)) = (self.extra.way.short(), self.months_left(), self.score()) else { return };
        if left > 0.0 {
            if left <= 3.0 && left > 2.0 {
                self.tell(Topic::Story, format!("{}: three months left", s.title), format!("{}: {} so far.", s.measure.text(), s.measure.show(score)), None, true);
            }
            return;
        }
        let medal = s.medal(score);
        self.extra.result = Some(Outcome { score, medal });
        let next = s.goals.get(medal as usize).map_or("There is nothing higher.".into(), |g| format!("{} needed {}.", ["Bronze", "Silver", "Gold"][medal as usize], s.measure.show(*g)));
        self.tell(Topic::Story, format!("{}: {}", s.title, MEDAL_NAMES[medal as usize]), format!("Time is up. {}: {}. {next} You may go on building here for as long as you like, or start again and do better.", s.measure.text(), s.measure.show(score)), None, true);
    }
}
