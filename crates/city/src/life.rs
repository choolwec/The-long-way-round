//! Residents the player keeps in touch with: the same people, travelling every day, year after year,
//! who write when their journeys or their lives change.
use crate::game::Topic;
use crate::*;
use lwr_core::*;
use lwr_people::{Leg, PersonId, Place, Purpose, Role, person};
use lwr_traffic::{Driver, Mode, Report};
use serde::{Deserialize, Serialize};
use std::sync::OnceLock;

pub const MOST_FRIENDS: usize = 14;

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub struct Day {
    pub when: f64,
    /// Seconds to work or school, and what they would be on empty roads. Zero when not by road vehicle of their own.
    pub time: f32,
    pub free: f32,
    pub mode: Mode,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Letter {
    pub when: f64,
    pub text: String,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Friend {
    pub id: PersonId,
    pub name: String,
    pub about: String,
    pub home: Vec2,
    pub district: String,
    /// Where they go on ordinary days; kept the same while the place stands.
    pub work: Option<Place>,
    pub work_name: String,
    pub since: f64,
    /// Moved away, or their home was cleared.
    pub left: Option<f64>,
    pub days: Vec<Day>,
    pub letters: Vec<Letter>,
    /// Journey seconds they last wrote about.
    pub felt: f32,
    pub last_letter: f64,
    /// They asked for help and are waiting to see.
    pub asked: bool,
    /// Where their usual way to work goes.
    pub path: Vec<Vec2>,
    /// The place that costs them most.
    pub worst: String,
    pub noise: f32,
}
impl Friend {
    /// Mean journey over the latest few days by car.
    pub fn lately(&self) -> Option<f32> {
        let v: Vec<f32> = self.days.iter().rev().filter(|d| d.time > 0.0).take(4).map(|d| d.time).collect();
        (v.len() >= 2).then(|| v.iter().sum::<f32>() / v.len() as f32)
    }
    pub fn mood(&self) -> (&'static str, f32) {
        let Some(t) = self.lately() else { return ("Getting by", 0.5) };
        let free = self.days.iter().rev().find(|d| d.time > 0.0).map_or(t, |d| d.free).max(10.0);
        let r = t / free;
        let v = (1.0 - (r - 1.1) / 1.6 - self.noise * 0.3).clamp(0.0, 1.0);
        ([(0.25, "Fed up"), (0.45, "Grumbling"), (0.65, "Getting by"), (0.82, "Content")].iter().find(|x| v < x.0).map_or("Delighted", |x| x.1), v)
    }
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Letters {
    pub hello: Vec<String>,
    pub better: Vec<String>,
    pub heard: Vec<String>,
    pub worse: Vec<String>,
    pub noise: Vec<String>,
    pub quiet: Vec<String>,
    pub life: Vec<String>,
    pub bus: Vec<String>,
    pub job: Vec<String>,
    pub moved: Vec<String>,
}
pub fn letters() -> &'static Letters {
    static D: OnceLock<Letters> = OnceLock::new();
    D.get_or_init(|| serde_json::from_str(include_str!("../data/letters.json")).expect("letters.json"))
}

impl Game {
    pub fn is_friend(&self, id: PersonId) -> bool {
        self.extra.friends.iter().any(|f| f.id == id && f.left.is_none())
    }
    pub fn befriend(&mut self, id: PersonId) -> Result<(), String> {
        if self.is_friend(id) {
            return Err("You are already in touch.".into());
        }
        if self.extra.friends.iter().filter(|f| f.left.is_none()).count() >= MOST_FRIENDS {
            return Err(format!("You can keep in touch with {MOST_FRIENDS} people at a time."));
        }
        let Some(home) = self.world.buildings.get(id.home).map(|b| b.obb.c) else { return Err("They no longer live here.".into()) };
        let p = person(&self.world, id);
        let work = self.daily_goal(id);
        let work_name = work.map_or("nowhere in particular".into(), |w| lwr_people::place_name(&self.world, w));
        let now = self.now();
        let f = Friend { id, name: p.name(), about: format!("{}, {}", p.role.name(), p.age), home, district: self.world.district(home).into(), work, work_name, since: now, left: None, days: vec![], letters: vec![], felt: 0.0, last_letter: now, asked: false, path: vec![], worst: String::new(), noise: self.growth.noise[lwr_world::AreaMap::index(home)] };
        self.extra.friends.retain(|f| f.id != id);
        self.extra.friends.push(f);
        self.send_friend(self.extra.friends.len() - 1);
        Ok(())
    }
    pub fn unfriend(&mut self, id: PersonId) {
        self.extra.friends.retain(|f| f.id != id);
    }
    /// Where someone goes on an ordinary day.
    fn daily_goal(&self, id: PersonId) -> Option<Place> {
        let p = person(&self.world, id);
        (0..6).find_map(|d| self.dir.plan(&self.world, &p, d).iter().find(|l| matches!(l.purpose, Purpose::Work | Purpose::School)).map(|l: &Leg| l.to))
    }
    /// A few residents write of their own accord, so that there is somebody to know from the start.
    pub(crate) fn meet_people(&mut self) {
        let here = self.extra.friends.iter().filter(|f| f.left.is_none()).count();
        let due = self.extra.met < 3 || here < 3;
        if !due || here >= MOST_FRIENDS {
            return;
        }
        let mut r = Rng::new(hash2(self.seed ^ 0xf01c, (self.extra.met as u64) << 20 | self.now() as u64));
        for _ in 0..400 {
            let Some(id) = self.dir.random_person(&self.world, &mut r) else { return };
            let p = person(&self.world, id);
            let drives = p.role == Role::Worker && p.licence && p.household.cars as u16 > id.slot % 4;
            let Some(home) = self.world.buildings.get(id.home).map(|b| b.obb.c) else { continue };
            if !drives || self.extra.friends.iter().any(|f| f.id == id || f.home.distance(home) < 500.0) {
                continue;
            }
            let Some(w) = self.daily_goal(id) else { continue };
            let far = lwr_people::place_pos(&self.world, w).distance(home);
            if !(1100.0..3200.0).contains(&far) || self.befriend(id).is_err() {
                continue;
            }
            self.extra.met += 1;
            let i = self.extra.friends.len() - 1;
            let t = self.fill_letter(i, r.pick(&letters().hello), 0.0, 0.0, "");
            self.write_letter(i, t);
            return;
        }
    }
    /// Puts a friend's day on the road.
    fn send_friend(&mut self, i: usize) {
        let f = &self.extra.friends[i];
        if f.left.is_some() {
            return;
        }
        let (id, work) = (f.id, f.work);
        let day = self.now().floor() as i64;
        let x = crate::game::ctx!(self);
        self.traffic.add_person_to(&x, id, day, work);
    }
    /// Remembers a friend's journey to work.
    pub(crate) fn friend_trip(&mut self, r: &Report) {
        let Driver::Resident(id) = r.trip.driver else { return };
        let Some(f) = self.extra.friends.iter_mut().find(|f| f.id == id && f.left.is_none()) else { return };
        if !matches!(r.trip.purpose, Purpose::Work | Purpose::School) || r.failed {
            return;
        }
        f.days.push(Day { when: self.traffic.clock, time: r.trip.elapsed, free: r.trip.free_time, mode: r.mode });
        if f.days.len() > 260 {
            f.days.remove(0);
        }
        if r.trip.worst.1 > 8.0
            && let Some(n) = self.world.net.nodes().iter().find(|(k, _)| lwr_core::slab::Key::slot(*k) as u32 == r.trip.worst.0).map(|n| n.0)
        {
            f.worst = self.world.node_name(n);
        }
    }
    /// Hourly: notes how friends travel and by which way.
    pub(crate) fn watch_friends(&mut self) {
        if self.extra.friends.is_empty() {
            return;
        }
        let now = self.now();
        for a in self.traffic.agents.values() {
            let Driver::Resident(id) = a.driver else { continue };
            let Some(f) = self.extra.friends.iter_mut().find(|f| f.id == id && f.left.is_none()) else { continue };
            if a.mode != Mode::Car {
                if a.next == 1 && f.days.last().is_none_or(|d| now - d.when > 0.5) {
                    f.days.push(Day { when: now, time: 0.0, free: 0.0, mode: a.mode });
                }
            } else if let Some(v) = a.vehicle.and_then(|v| self.traffic.flow.veh.get(v))
                && matches!(v.trip.purpose, Purpose::Work | Purpose::School)
            {
                f.path = v.route.links.iter().filter_map(|l| self.graph.links.get(*l as usize)).filter_map(|l| self.world.net.nodes().get(l.to)).map(|n| n.pos).collect();
            }
        }
    }
    fn fill_letter(&self, i: usize, t: &str, was: f32, now: f32, work: &str) -> String {
        let f = &self.extra.friends[i];
        let worst = if f.worst.is_empty() { "the main road" } else { &f.worst };
        t.replace("{was}", &text::duration(was)).replace("{now}", &text::duration(now)).replace("{place}", worst).replace("{work}", work).replace("{to}", &f.work_name).replace("{home}", &f.district).replace("{mayor}", &self.director.mayor.name)
    }
    fn write_letter(&mut self, i: usize, body: String) {
        let now = self.now();
        let f = &mut self.extra.friends[i];
        f.last_letter = now;
        f.letters.insert(0, Letter { when: now, text: body.clone() });
        f.letters.truncate(40);
        let (name, at) = (f.name.clone(), f.home);
        self.tell(Topic::Letter, format!("Letter from {name}"), body, Some(at), false);
    }

    pub(crate) fn month_friends(&mut self) {
        let now = self.now();
        self.meet_people();
        let mut sent = 0;
        for i in 0..self.extra.friends.len() {
            if self.extra.friends[i].left.is_some() {
                continue;
            }
            let mut r = Rng::new(hash2(self.seed ^ 0x1e77, hash2(now as u64, self.extra.friends[i].since.to_bits())));
            let f = &self.extra.friends[i];
            let id = f.id;
            if !self.world.buildings.contains(id.home) {
                let t = self.fill_letter(i, r.pick(&letters().moved), 0.0, 0.0, "");
                self.write_letter(i, t);
                self.extra.friends[i].left = Some(now);
                continue;
            }
            // Their place of work may have closed or moved.
            if matches!(f.work, Some(Place::Building(b)) if !self.world.buildings.contains(b)) {
                let w = self.daily_goal(id);
                let name = w.map_or("nowhere in particular".into(), |w| lwr_people::place_name(&self.world, w));
                let f = &mut self.extra.friends[i];
                (f.work, f.work_name, f.felt) = (w, name, 0.0);
                f.days.iter_mut().for_each(|d| d.time = 0.0);
                (f.path, f.asked) = (vec![], false);
                let t = self.fill_letter(i, r.pick(&letters().job), 0.0, 0.0, "");
                self.write_letter(i, t);
                continue;
            }
            let cell = lwr_world::AreaMap::index(f.home);
            let noise = self.growth.noise[cell];
            let f = &mut self.extra.friends[i];
            let quiet_for = now - f.last_letter;
            let Some(t) = f.lately() else { continue };
            if f.felt == 0.0 {
                if f.days.iter().filter(|d| d.time > 0.0).count() >= 3 {
                    f.felt = t;
                }
                continue;
            }
            // Nobody writes every month, and not everybody writes at once.
            if quiet_for < 3.0 || sent >= 2 {
                continue;
            }
            let (felt, asked) = (f.felt, f.asked);
            let gain = felt - t;
            let l = letters();
            if gain > 15.0 && t < felt * 0.82 {
                (f.felt, f.asked) = (t, false);
                let work = self.work_on_way(i);
                let t = self.fill_letter(i, r.pick(if asked { &l.heard } else { &l.better }), felt, t, &work.clone().map_or("the changes".into(), |w| format!("the work at {w}")));
                self.write_letter(i, t);
                if work.is_some() {
                    self.extra.thanks += 1;
                    let name = self.extra.friends[i].name.clone();
                    self.reputation.add(now, if asked { 0.8 } else { 0.4 }, format!("A thank-you letter from {name}"));
                }
            } else if gain < -20.0 && t > felt * 1.25 {
                (f.felt, f.asked) = (t, true);
                let t = self.fill_letter(i, r.pick(&l.worse), felt, t, "");
                self.write_letter(i, t);
            } else if noise > f.noise + 0.18 {
                f.noise = noise;
                let t = self.fill_letter(i, r.pick(&l.noise), 0.0, 0.0, "");
                self.write_letter(i, t);
            } else if noise < f.noise - 0.18 {
                f.noise = noise;
                let t = self.fill_letter(i, r.pick(&l.quiet), 0.0, 0.0, "");
                self.write_letter(i, t);
            } else if f.days.len() >= 4 && f.days.iter().rev().take(3).all(|d| d.mode == Mode::Bus) {
                let t = self.fill_letter(i, r.pick(&l.bus), 0.0, 0.0, "");
                self.write_letter(i, t);
            } else if quiet_for > 9.0 && r.chance(0.12) {
                // Not the same story twice from one person.
                let told: Vec<String> = self.extra.friends[i].letters.iter().map(|x| x.text.clone()).collect();
                let left: Vec<String> = l.life.iter().map(|t| self.fill_letter(i, t, 0.0, 0.0, "")).filter(|t| !told.contains(t)).collect();
                if left.is_empty() {
                    continue;
                }
                let t = r.pick(&left).clone();
                self.write_letter(i, t);
            } else {
                continue;
            }
            sent += 1;
        }
        for i in 0..self.extra.friends.len() {
            self.send_friend(i);
        }
    }
    /// A recent piece of work that a friend passes on the way.
    fn work_on_way(&self, i: usize) -> Option<String> {
        let f = &self.extra.friends[i];
        self.extra.works.iter().rev().find(|w| self.now() - w.when < 9.0 && w.after.is_none_or(|a| a < w.before) && f.path.iter().any(|p| p.distance(w.at) < w.reach)).map(|w| w.place.clone())
    }
}
