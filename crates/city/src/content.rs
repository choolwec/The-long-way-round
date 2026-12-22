//! Data formats and loader for challenges, problem junctions, events, rules and storylines (C46, C75).
use lwr_core::DelayCause;
use serde::{Deserialize, Serialize};
use std::sync::OnceLock;

/// Something that can be measured in the running city. Places are site names, area names or
/// "gateway:<side>".
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Goal {
    /// Journey time by road falls by this share of what it was when the brief arrived.
    Travel { from: String, to: String, cut: f32, #[serde(default)] lorry: bool },
    /// Mean time lost at the chosen junction falls by this share.
    Junction { cut: f32 },
    /// Journeys to and from an area take at most this many times as long as on empty roads.
    Access { area: String, ratio: f32 },
    /// The same for deliveries.
    Freight { area: String, ratio: f32 },
    /// Citywide.
    City { ratio: f32 },
    /// Lorries on the move inside a circle around the place.
    LorriesOut { area: String, max: u32 },
    /// Mean satisfaction of homes in the area, 0 to 1.
    Content { area: String, min: f32 },
    Riders { month: u32 },
    /// One bus line stops near all of these.
    LineServes { sites: Vec<String> },
    /// Kwacha in the last month.
    TollIncome { month: f64 },
    /// New bridges or tunnels since the brief arrived.
    Crossings { count: u32 },
    /// New road of a class since the brief arrived, kilometres. Class names as in the road library.
    NewRoad { class: String, km: f32 },
    /// Months in a row without a crash within 400 m of the place.
    NoCrash { area: String, months: u32 },
    /// Crossings for people on foot within 250 m of the place.
    FootCrossings { area: String, count: u32 },
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Challenge {
    pub id: String,
    pub title: String,
    pub from: String,
    pub text: String,
    pub hint: String,
    pub mandatory: bool,
    /// Earliest month from the start.
    pub month: u32,
    /// Months allowed.
    pub time: u32,
    pub goals: Vec<Goal>,
    /// Kwacha paid when the brief arrives, and on success.
    pub advance: f64,
    pub reward: f64,
    pub points: f32,
    /// Where the camera goes.
    pub at: String,
}

/// Which junctions a problem suits.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Pick {
    /// "auto", "stop" or "signals".
    pub control: Option<String>,
    pub arms: Option<[usize; 2]>,
    /// Highest road class present must be one of these.
    pub class: Vec<String>,
    /// Main cause of delay.
    pub cause: Vec<DelayCause>,
    /// Within 300 m of a site of this kind.
    pub near: Option<String>,
    pub crashes: u32,
    pub bus: bool,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Problem {
    pub id: String,
    pub title: String,
    pub text: String,
    pub hint: String,
    pub pick: Pick,
    pub cut: f32,
    pub months: u32,
    pub budget: f64,
    pub points: f32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Crowd {
    /// People come from homes across the city.
    Homes,
    /// From outside the region.
    Gateways,
    Both,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct EventDef {
    pub id: String,
    pub title: String,
    pub text: String,
    /// Site name, area name, "gateway:<side>", "bridge", "busiest" or "low road".
    pub at: String,
    /// Months of notice; 0 is a surprise.
    pub notice: u32,
    /// Simulated days it lasts.
    pub days: u32,
    pub hour: f32,
    pub hours: f32,
    /// Extra simulated travellers at normal difficulty.
    pub people: u32,
    pub crowd: Crowd,
    /// Roads within this many metres shut to general traffic.
    pub closed: f32,
    /// Shut the road itself.
    pub shut: bool,
    /// Multiplier on lorry journeys, all journeys.
    pub freight: f32,
    pub demand: f32,
    pub no_buses: bool,
    pub rain: bool,
    pub fog: bool,
    pub large: bool,
    /// Can be drawn at random; otherwise only a storyline starts it.
    pub random: bool,
    pub after: String,
}
impl Default for EventDef {
    fn default() -> Self {
        Self { id: String::new(), title: String::new(), text: String::new(), at: String::new(), notice: 2, days: 1, hour: 14.0, hours: 3.0, people: 0, crowd: Crowd::Homes, closed: 0.0, shut: false, freight: 1.0, demand: 1.0, no_buses: false, rain: false, fog: false, large: false, random: true, after: String::new() }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Agenda {
    Green,
    Business,
    Safety,
    Any,
}
impl Agenda {
    pub fn name(self) -> &'static str {
        ["green streets", "business first", "safety", "the city"][self as usize]
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Effect {
    /// Classes kept out during these hours; [0, 24] is always.
    Ban { classes: Vec<lwr_core::VehClass>, hours: [u8; 2] },
    Limit { kmh: f32 },
    NoParking,
    Charge { price: f32 },
    /// The player must put bus lanes on this share of the named road.
    BusLanes { share: f32 },
    /// The player must make this many streets one-way.
    OneWay { streets: u32 },
    /// The player must provide crossings on foot.
    Crossings { count: u32 },
    /// No toll above this price.
    TollCap { price: f32 },
    /// No junction with this many crashes in a year.
    BlackSpots { crashes: u32 },
}
impl Effect {
    pub fn needs_work(&self) -> bool {
        matches!(self, Self::BusLanes { .. } | Self::OneWay { .. } | Self::Crossings { .. } | Self::TollCap { .. } | Self::BlackSpots { .. })
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RuleDef {
    pub id: String,
    pub title: String,
    pub text: String,
    pub agenda: Agenda,
    /// Site, area or road name, "schools", "bridge" or "city".
    pub at: String,
    pub radius: f32,
    pub notice: u32,
    pub effect: Effect,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Beat {
    pub title: String,
    pub text: String,
    /// Event started with this beat.
    #[serde(default)]
    pub event: Option<String>,
    /// Months until the next beat.
    pub wait: u32,
    /// Checked before moving on: city or area access.
    #[serde(default)]
    pub test: Option<Goal>,
    /// Beat numbers after success and failure; beyond the end finishes the story.
    pub good: usize,
    pub bad: usize,
    #[serde(default)]
    pub points: f32,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Storyline {
    pub id: String,
    pub title: String,
    pub month: u32,
    pub beats: Vec<Beat>,
}

macro_rules! data {
    ($name:ident, $t:ty, $file:literal) => {
        pub fn $name() -> &'static [$t] {
            static D: OnceLock<Vec<$t>> = OnceLock::new();
            D.get_or_init(|| serde_json::from_str(include_str!(concat!("../data/", $file))).expect($file))
        }
    };
}
data!(challenges, Challenge, "challenges.json");
data!(requests, Challenge, "requests.json");
data!(problems, Problem, "problems.json");
data!(events, EventDef, "events.json");
data!(rules, RuleDef, "rules.json");
data!(storylines, Storyline, "storylines.json");
