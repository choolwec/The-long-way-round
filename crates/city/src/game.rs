//! The whole running game: state, clock and the order in which systems run (C44, C47).
use crate::director::{Director, Sky};
use crate::growth::Growth;
use crate::incident::{Crash, Incident};
use crate::rules::ActiveRule;
use crate::story::Story;
use crate::*;
use lwr_core::*;
use lwr_people::Directory;
use lwr_traffic::{Ctx, Note, Report, Traffic};
use lwr_world::{LaneGraph, World};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Difficulty {
    pub name: String,
    /// Multiplies journeys.
    pub demand: f32,
    /// Multiplies the grant and starting funds.
    pub budget: f32,
    /// Multiplies crashes and breakdowns.
    pub incidents: f32,
    /// Multiplies how often events come and how large they are.
    pub events: f32,
    /// Multiplies notice periods and deadlines.
    pub notice: f32,
}
impl Difficulty {
    pub fn standard() -> Self {
        let [_, s, _] = Self::presets();
        s
    }
    pub fn presets() -> [Self; 3] {
        let d = |name: &str, demand, budget, incidents, events, notice| Self { name: name.into(), demand, budget, incidents, events, notice };
        [d("Relaxed", 0.62, 1.4, 0.6, 0.7, 1.3), d("Standard", 0.78, 1.0, 1.0, 1.0, 1.0), d("Demanding", 0.95, 0.8, 1.4, 1.35, 0.8)]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Topic {
    Story,
    Rule,
    Event,
    Growth,
    Incident,
    Money,
    Network,
    Letter,
    Medal,
}
impl Topic {
    pub fn name(self) -> &'static str {
        ["Brief", "Rule", "Event", "City", "Incident", "Money", "Network", "Letter", "Medal"][self as usize]
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Notice {
    pub id: u32,
    pub when: f64,
    pub topic: Topic,
    pub title: String,
    pub text: String,
    pub at: Option<Vec2>,
    pub read: bool,
    /// Worth interrupting the player for.
    pub urgent: bool,
}

/// Before-and-after view of an event, kept for the review.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Tally {
    pub trips: u32,
    pub failed: u32,
    pub ratio: f32,
    pub causes: [f32; DelayCause::COUNT],
    /// Name, purpose and minutes lost of the traveller who lost most.
    pub worst: Option<(String, f32)>,
}

pub struct Game {
    pub world: World,
    pub graph: LaneGraph,
    pub dir: Directory,
    pub traffic: Traffic,
    pub tuning: Tuning,
    pub difficulty: Difficulty,
    pub money: Ledger,
    pub reputation: Reputation,
    pub sky: Sky,
    pub incidents: Slab<IncidentId, Incident>,
    pub crashes: Vec<Crash>,
    pub rules: Vec<ActiveRule>,
    pub growth: Growth,
    pub director: Director,
    pub story: Story,
    pub inbox: Vec<Notice>,
    pub reviews: Vec<Review>,
    /// Finished journeys, latest first, for the inspectors.
    pub recent: VecDeque<Report>,
    pub tally: Tally,
    pub rng: Rng,
    pub focus: Option<Vec2>,
    pub seed: u64,
    pub built_km: f32,
    pub finished: bool,
    pub(crate) undo: Vec<crate::edit::Past>,
    pub(crate) redo: Vec<crate::edit::Past>,
    pub(crate) notice_no: u32,
    /// Running mean delay per junction slot; negative when unknown.
    pub(crate) node_delay: Vec<f32>,
    pub(crate) hour: i32,
    pub(crate) dirty_dir: bool,
    pub(crate) toll_users: BTreeMap<SegId, (u32, f64)>,
    /// Raised whenever roads, buildings or lane rules change, so pictures can be refreshed.
    pub changed: u64,
    pub scenery: u64,
    pub extra: crate::extra::Extra,
}

#[derive(Serialize, Deserialize)]
struct SaveFile {
    world: lwr_world::world::WorldSave,
    traffic: Traffic,
    tuning: Tuning,
    difficulty: Difficulty,
    money: Ledger,
    reputation: Reputation,
    sky: Sky,
    incidents: Slab<IncidentId, Incident>,
    crashes: Vec<Crash>,
    rules: Vec<ActiveRule>,
    growth: Growth,
    director: Director,
    story: Story,
    inbox: Vec<Notice>,
    reviews: Vec<Review>,
    tally: Tally,
    rng: Rng,
    seed: u64,
    built_km: f32,
    finished: bool,
    notice_no: u32,
    node_delay: Vec<f32>,
    toll_users: BTreeMap<SegId, (u32, f64)>,
}

/// Borrows the parts of the game the traffic simulation reads, leaving `traffic` free to change.
macro_rules! ctx {
    ($g:expr) => {
        lwr_traffic::Ctx { w: &$g.world, g: &$g.graph, t: &$g.tuning, dir: &$g.dir, hour: ($g.traffic.clock.fract() * 24.0) as f32, weather: $g.sky.now, focus: $g.focus }
    };
}
pub(crate) use ctx;

impl Game {
    pub fn new(seed: u64, difficulty: Difficulty, mut tuning: Tuning) -> Self {
        tuning.start_funds *= difficulty.budget as f64;
        tuning.annual_grant *= difficulty.budget as f64;
        let world = World::generate(seed);
        let graph = LaneGraph::build(&world.net, &world.terrain, &tuning);
        let dir = Directory::new(&world, 0.0);
        let mut traffic = Traffic::new(&world, &graph, &tuning, &dir, seed);
        traffic.demand = difficulty.demand;
        let rng = Rng::new(seed ^ 0xc17);
        let mut g = Self {
            money: Ledger::new(Money::from_f64((tuning.start_funds / 1000.0).round() * 1000.0)),
            reputation: Default::default(),
            sky: Default::default(),
            incidents: Default::default(),
            crashes: vec![],
            rules: vec![],
            growth: Growth::new(&world, seed),
            director: Director::new(seed),
            story: Default::default(),
            inbox: vec![],
            reviews: vec![],
            recent: Default::default(),
            tally: Default::default(),
            rng,
            focus: None,
            seed,
            built_km: 0.0,
            finished: false,
            undo: vec![],
            redo: vec![],
            notice_no: 0,
            node_delay: vec![],
            hour: -1,
            dirty_dir: false,
            toll_users: Default::default(),
            changed: 1,
            scenery: 1,
            extra: Default::default(),
            world,
            graph,
            dir,
            traffic,
            tuning,
            difficulty,
        };
        g.start_story();
        g
    }
    /// How far the lead-in has come, 0 to 1.
    pub fn lead_done(&self) -> f32 {
        (self.traffic.clock / (LEAD as f64 + 5.5 / 24.0)).min(1.0) as f32
    }
    /// Part of the lead-in: traffic only, so that a loading screen can stay alive.
    pub fn lead_in(&mut self, steps: u32) {
        for _ in 0..steps {
            let x = ctx!(self);
            self.traffic.step(&x);
            let hour = self.hour_now() as i32;
            if hour != self.hour {
                self.hour = hour;
                self.follow();
            }
        }
    }
    /// Runs the months before the player arrives, up to dawn on the first day.
    pub fn warm_up(&mut self) {
        while self.traffic.clock < LEAD as f64 + 5.5 / 24.0 {
            self.lead_in(200);
        }
    }

    pub fn now(&self) -> f64 {
        self.traffic.clock
    }
    pub fn clock(&self) -> Clock {
        Clock { t: self.traffic.clock }
    }
    pub fn hour_now(&self) -> f32 {
        self.clock().hour()
    }
    pub fn ctx(&self) -> Ctx<'_> {
        ctx!(self)
    }

    pub fn tell(&mut self, topic: Topic, title: impl Into<String>, text: impl Into<String>, at: Option<Vec2>, urgent: bool) {
        self.notice_no += 1;
        self.inbox.insert(0, Notice { id: self.notice_no, when: self.now(), topic, title: title.into(), text: text.into(), at, read: false, urgent });
        self.inbox.truncate(300);
    }
    pub fn unread(&self) -> usize {
        self.inbox.iter().filter(|n| !n.read).count()
    }

    /// One step of play: `tuning.dt` seconds.
    pub fn step(&mut self) {
        let before = self.traffic.clock;
        let notes = {
            let x = ctx!(self);
            self.traffic.step(&x)
        };
        for n in notes {
            match n {
                Note::Report(r) => self.note_trip(r),
                Note::Toll { seg, price, .. } => {
                    let m = price as f64 * self.toll_scale();
                    self.money.add(Item::Tolls, Money::from_f64(m));
                    let e = self.toll_users.entry(seg).or_default();
                    e.0 += 1;
                    e.1 += m;
                }
                Note::OnScene { incident, .. } => self.help_arrived(incident),
            }
        }
        let hour = self.hour_now() as i32;
        if hour != self.hour {
            self.hour = hour;
            self.hourly(hour);
        }
        if self.traffic.flow.tick.is_multiple_of(25) {
            self.run_incidents(25.0 * self.tuning.dt);
            self.run_events();
        }
        if self.traffic.clock.floor() > before.floor() {
            self.monthly();
        }
    }
    /// Kwacha that a simulated toll stands for. One simulated day is a month of traffic.
    pub fn toll_scale(&self) -> f64 {
        30.0
    }
    fn note_trip(&mut self, r: Report) {
        self.friend_trip(&r);
        let t = &mut self.tally;
        t.trips += 1;
        t.failed += r.failed as u32;
        let ratio = r.trip.elapsed / r.trip.free_time.max(10.0);
        t.ratio += (ratio.min(6.0) - t.ratio) / t.trips as f32;
        for (a, b) in t.causes.iter_mut().zip(&r.trip.delays) {
            *a += b;
        }
        let lost = r.trip.lost();
        if t.worst.as_ref().is_none_or(|w| lost > w.1) {
            let who = match r.trip.driver {
                lwr_traffic::Driver::Resident(p) if self.world.buildings.contains(p.home) => lwr_people::person(&self.world, p).name(),
                d => crate::inspect::hired_name(d),
            };
            self.tally.worst = Some((format!("{who}, {}", r.trip.purpose.text()), lost));
        }
        self.recent.push_front(r);
        self.recent.truncate(400);
    }

    fn hourly(&mut self, hour: i32) {
        self.sky.advance(&mut self.rng, hour);
        let timed = self.graph.lanes.iter().any(|l| l.rule_mask.is_some() || l.bans.iter().any(|b| b.hours.is_some()));
        if timed {
            self.graph.set_hour(hour as f32 + 0.5);
            self.refresh_rules();
        }
        self.follow();
        self.watch_friends();
        if hour % 6 == 0 {
            self.check_works();
            self.check_briefs();
        }
    }
    /// Lane restrictions, tolls or charges changed without the shape of the roads changing.
    pub(crate) fn refresh_rules(&mut self) {
        self.traffic.refresh(&self.world, &self.graph);
    }

    fn monthly(&mut self) {
        let month = self.clock().month();
        self.money_month();
        self.month_growth();
        self.month_rules();
        self.month_story();
        self.month_director();
        self.month_programmes();
        self.month_friends();
        self.month_way();
        self.check_medals();
        self.traffic.month_end();
        if month % 12 == 0 {
            self.annual_review();
        }
        // Undo reaches back a month at most.
        let now = self.now();
        self.undo.retain(|p| now - p.when < 1.5);
        self.redo.clear();
        self.hold();
        if self.dirty_dir || self.growth.building_due(now) {
            self.refresh_directory();
        }
    }
    pub(crate) fn refresh_directory(&mut self) {
        self.dirty_dir = false;
        self.dir = Directory::new(&self.world, self.now());
        self.traffic.count_spaces(&self.world, &self.graph, &self.tuning, &self.dir);
        self.traffic.set_crossings(&self.world, &self.graph);
        self.scenery += 1;
    }

    /// Share of the funding that is paid: all of it up to two and a half years' grant in hand, and a tenth from six years' grant.
    pub fn unspent_share(balance: f64, grant: f64) -> f64 {
        1.0 - ((balance - 2.5 * grant) / (3.5 * grant)).clamp(0.0, 1.0) * 0.9
    }
    fn money_month(&mut self) {
        self.money.close_month();
        let t = self.tuning.clone();
        let base = t.annual_grant / 12.0;
        let floor = base * t.floor_share;
        // Funding above the floor follows reputation: none at 10, full at 50, half as much again at 100.
        let share = ((self.reputation.score - 10.0) / 40.0).clamp(0.0, 1.0) + ((self.reputation.score - 50.0) / 100.0).max(0.0);
        // The council keeps back new money while a lot of the old lies unspent.
        let full = if self.extra.way == Way::Term { Self::unspent_share(self.money.balance.as_f64(), base * 12.0) } else { 1.0 };
        self.money.add(Item::FloorGrant, Money::from_f64(floor * full));
        self.money.add(Item::ReputationGrant, Money::from_f64((base - floor) * share as f64 * full));
        const HELD: &str = "Funding held back";
        let now = self.traffic.clock;
        if full < 0.8 && !self.inbox.iter().any(|n| n.title == HELD && now - n.when < 12.0) {
            let text = format!("A large sum lies unspent, so the council pays only {:.0} % of the usual funding. It returns in full as you spend. Large interchanges, bypasses and city programmes are good uses.", full * 100.0);
            self.tell(Topic::Money, HELD, text, None, false);
        }
        let buses: u32 = self.traffic.transit.lines.values().map(|l| l.running.len() as u32).sum();
        self.money.add(Item::Buses, -Money::from_f64(buses as f64 * t.bus_cost_month));
        let gates = self.world.net.segs().values().filter_map(|s| s.toll).map(|g| if g.booths { 1.0 } else { 1.4 }).sum::<f64>();
        self.money.add(Item::TollStaff, -Money::from_f64(gates * t.toll_staff_month));
        let fares: f64 = self.traffic.transit.lines.values_mut().map(|l| std::mem::take(&mut l.income)).sum();
        self.money.add(Item::Fares, Money::from_f64(fares * 30.0 * self.traffic.policy.fares as f64));
        if self.money.balance < Money::ZERO {
            self.tell(Topic::Money, "Overdrawn", "Running costs are higher than income. Nothing can be built until the balance is positive.", None, true);
            self.reputation.add(self.traffic.clock, -1.0, "Overdrawn budget");
        }
        self.toll_users.retain(|s, u| {
            u.0 = (u.0 as f32 * 0.5) as u32;
            u.1 *= 0.5;
            self.world.net.segs().get(*s).is_some_and(|x| x.toll.is_some())
        });
    }

    fn annual_review(&mut self) {
        let year = self.clock().ymd().0 - 1;
        let now = self.now();
        let ratio = self.city_ratio();
        let happy = self.growth.mean_content();
        let crashes = self.crashes.iter().filter(|c| now - c.when <= 12.0).count() as u32;
        let before = self.reviews.last().map_or(50.0, |r| r.score);
        // Old praise and old blame both fade, so there is always a way back.
        self.reputation.add(now, (50.0 - self.reputation.score) * 0.14, "Older events are forgotten");
        // The council marks the year as well as the briefs.
        let points = ((2.0 - ratio) * 4.0).clamp(-4.0, 4.0) + ((happy - 0.55) * 12.0).clamp(-3.0, 3.0) - (crashes as f32 / 25.0 - 1.0).clamp(-1.0, 2.0);
        // A quiet year is not the player's doing if the player did nothing.
        let idle = self.is_term() && !self.extra.works.iter().any(|w| w.parts.iter().any(|t| now - *t <= 12.0)) && !self.story.done.iter().any(|d| d.good && now - d.when <= 12.0);
        let points = if idle { points.min(0.0) - 5.0 } else { points };
        self.reputation.add(now, points, format!("Annual review {year}"));
        let score = self.reputation.score;
        let grade = match score as u32 {
            0..=19 => "E",
            20..=39 => "D",
            40..=59 => "C",
            60..=79 => "B",
            _ => "A",
        };
        let sum = |plus: bool| -> Money { self.money.months.iter().skip(1).take(12).flat_map(|m| m.iter()).filter(|m| (m.0 > 0) == plus).copied().sum() };
        let (income, spending) = (sum(true), -sum(false));
        let year_of = |w: f64| now - w <= 12.0;
        let done = self.story.done.iter().filter(|d| d.good && year_of(d.when) && !d.fix).count() as u32;
        let fixes = self.story.done.iter().filter(|d| d.good && year_of(d.when) && d.fix).count() as u32;
        let text = format!(
            "Journeys took {ratio:.2} times as long as on empty roads. Homes are {:.0} percent satisfied. There {} this year. The council completed {} with your help and saw {} repaired.",
            happy * 100.0,
            if crashes == 1 { "was 1 crash".into() } else { format!("were {crashes} crashes") },
            text::plural(done as usize, "brief", "briefs"),
            text::plural(fixes as usize, "junction", "junctions"),
        ) + if idle { " You changed nothing on the roads all year, and the council noticed." } else { "" };
        self.reviews.push(Review { year, grade: grade.into(), score, change: score - before, income, spending, delay_ratio: ratio, satisfaction: happy, crashes, challenges: done, fixes, text: text.clone() });
        self.tell(Topic::Money, format!("Annual review {year}: grade {grade}"), text, None, true);
        if self.clock().month() >= (TERM_YEARS * 12) as i64 && !self.finished && self.is_term() {
            self.finished = true;
            // Nobody is held to a deadline after the last day.
            self.story.active.clear();
            let good = self.story.done.iter().filter(|d| d.good && !d.fix).count();
            self.tell(Topic::Story, "Your term is complete", format!("Twenty years, {} and a final grade of {grade}. You may keep playing for as long as you like.", text::plural(good, "completed brief", "completed briefs")), None, true);
        }
    }

    // ------------------------------------------------------------------ saving
    pub fn save(&self) -> Result<Vec<u8>, String> {
        let s = SaveFile {
            world: self.world.save(),
            traffic: self.traffic.clone(),
            tuning: self.tuning.clone(),
            difficulty: self.difficulty.clone(),
            money: self.money.clone(),
            reputation: self.reputation.clone(),
            sky: self.sky.clone(),
            incidents: self.incidents.clone(),
            crashes: self.crashes.clone(),
            rules: self.rules.clone(),
            growth: self.growth.clone(),
            director: self.director.clone(),
            story: self.story.clone(),
            inbox: self.inbox.clone(),
            reviews: self.reviews.clone(),
            tally: self.tally.clone(),
            rng: self.rng.clone(),
            seed: self.seed,
            built_km: self.built_km,
            finished: self.finished,
            notice_no: self.notice_no,
            node_delay: self.node_delay.clone(),
            toll_users: self.toll_users.clone(),
        };
        let extra = serde_json::to_vec(&self.extra).map_err(|e| e.to_string())?;
        lwr_core::save::encode_with(&s, &extra).map_err(|e| e.to_string())
    }
    pub fn load(bytes: &[u8]) -> Result<Self, String> {
        let (s, rest): (SaveFile, Vec<u8>) = lwr_core::save::decode_with(bytes).map_err(|e| e.to_string())?;
        // Cities from before these additions have nothing here.
        let extra = if rest.is_empty() { Default::default() } else { serde_json::from_slice(&rest).map_err(|_| lwr_core::save::SaveError::Damaged.to_string())? };
        if s.world.net.check().is_err() {
            return Err(lwr_core::save::SaveError::Damaged.to_string());
        }
        let world = World::load(s.world);
        let mut graph = LaneGraph::build(&world.net, &world.terrain, &s.tuning);
        let mut traffic = s.traffic;
        graph.set_hour((traffic.clock.fract() * 24.0).floor() as f32 + 0.5);
        traffic.attach(&world, &graph);
        let dir = Directory::new(&world, traffic.clock);
        // The hour that was running has already had its work done.
        let hour = (traffic.clock.fract() * 24.0) as i32;
        let mut g = Self {
            world,
            graph,
            dir,
            traffic,
            tuning: s.tuning,
            difficulty: s.difficulty,
            money: s.money,
            reputation: s.reputation,
            sky: s.sky,
            incidents: s.incidents,
            crashes: s.crashes,
            rules: s.rules,
            growth: s.growth,
            director: s.director,
            story: s.story,
            inbox: s.inbox,
            reviews: s.reviews,
            recent: Default::default(),
            tally: s.tally,
            rng: s.rng,
            focus: None,
            seed: s.seed,
            built_km: s.built_km,
            finished: s.finished,
            undo: vec![],
            redo: vec![],
            notice_no: s.notice_no,
            node_delay: s.node_delay,
            hour,
            dirty_dir: false,
            toll_users: s.toll_users,
            changed: 1,
            scenery: 1,
            extra,
        };
        g.set_policy();
        Ok(g)
    }
}
