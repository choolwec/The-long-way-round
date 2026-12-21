//! People, households, day plans and demand (C14-C18).
//! Everything here is a pure function of the game seed, a building and a slot number; nothing is stored until asked for.
pub mod names;

use lwr_core::*;
use lwr_world::{SiteKind, World};
use serde::{Deserialize, Serialize};

pub const PER_HOME: u16 = 4;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Place {
    Building(BuildingId),
    /// Beyond the edge of the map.
    Gateway(NodeId),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
pub struct PersonId {
    pub home: BuildingId,
    pub slot: u16,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Role {
    Worker,
    Student,
    Carer,
    Retired,
    JobSeeker,
}
impl Role {
    pub fn name(self) -> &'static str {
        ["Worker", "Student", "Carer", "Retired", "Looking for work"][self as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Purpose {
    Work,
    School,
    DropOff,
    Shopping,
    Errand,
    Leisure,
    Hospital,
    Home,
    Delivery,
    Through,
    Event,
    Service,
    Emergency,
    Recovery,
    Tour,
}
impl Purpose {
    pub fn text(self) -> &'static str {
        match self {
            Self::Work => "going to work",
            Self::School => "going to school",
            Self::DropOff => "dropping a child at school",
            Self::Shopping => "going shopping",
            Self::Errand => "running an errand",
            Self::Leisure => "going out",
            Self::Hospital => "visiting the hospital",
            Self::Home => "going home",
            Self::Delivery => "making a delivery",
            Self::Through => "passing through the region",
            Self::Event => "attending an event",
            Self::Service => "running a passenger service",
            Self::Emergency => "answering an emergency call",
            Self::Recovery => "clearing an incident",
            Self::Tour => "sightseeing",
        }
    }
}

/// Driver character. Every value changes behaviour in the simulation.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Traits {
    /// 0 hurried to 1 calm.
    pub patience: f32,
    /// 0 careful to 1 bold.
    pub risk: f32,
    /// 0 stranger to 1 local.
    pub knowledge: f32,
    /// Kwacha per hour.
    pub value_of_time: f32,
}

#[derive(Clone, Debug)]
pub struct Household {
    pub surname: &'static str,
    /// 0 low, 1 middle, 2 high.
    pub income: u8,
    pub size: u8,
    pub cars: u8,
    pub motorbike: bool,
    pub parking: &'static str,
}

#[derive(Clone, Debug)]
pub struct Person {
    pub id: PersonId,
    pub first: &'static str,
    pub household: Household,
    pub age: u8,
    pub role: Role,
    pub licence: bool,
    pub needs: Option<&'static str>,
    pub traits: Traits,
}
impl Person {
    pub fn name(&self) -> String {
        format!("{} {}", self.first, self.household.surname)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Leg {
    pub purpose: Purpose,
    pub from: Place,
    pub to: Place,
    /// Planned departure, hour of the day.
    pub hour: f32,
}

fn seed_of(w: &World, b: BuildingId, unit: u16) -> u64 {
    use lwr_core::slab::Key;
    // The building's own seed changes when the plot is rebuilt, so new buildings have new people.
    hash3(w.seed, w.buildings.get(b).map_or(0, |x| x.seed), (b.slot() as u64) << 16 | unit as u64)
}

pub fn household(w: &World, home: BuildingId, unit: u16) -> Household {
    let mut r = Rng::new(seed_of(w, home, unit) ^ 0x40);
    let b = w.buildings.get(home);
    let (kind, level) = b.map_or((AreaType::Residential, 2), |b| (b.kind, b.level));
    let income = match (kind, level) {
        (AreaType::Residential, 1) => r.weighted(&[0.78, 0.2, 0.02]),
        (AreaType::Residential, 2) => r.weighted(&[0.15, 0.6, 0.25]),
        (AreaType::Escarpment, _) => r.weighted(&[0.05, 0.35, 0.6]),
        _ => r.weighted(&[0.3, 0.5, 0.2]),
    } as u8;
    let cars = [r.chance(0.16) as u8, r.chance(0.72) as u8 + r.chance(0.12) as u8, 1 + r.chance(0.6) as u8][income as usize];
    Household { surname: names::last(&mut r), income, size: PER_HOME as u8, cars, motorbike: income < 2 && r.chance(0.08), parking: if level >= 3 { "shared car park" } else if level == 1 { "on the street" } else { "driveway" } }
}

pub fn person(w: &World, id: PersonId) -> Person {
    let mut r = Rng::new(seed_of(w, id.home, id.slot) ^ 0x9e);
    let household = household(w, id.home, id.slot / PER_HOME);
    let (age, role) = match id.slot % PER_HOME {
        0 => (r.int(24, 62), if r.chance(0.86) { Role::Worker } else { Role::JobSeeker }),
        1 => match r.weighted(&[0.55, 0.2, 0.15, 0.1]) {
            0 => (r.int(22, 58), Role::Worker),
            1 => (r.int(22, 60), Role::Carer),
            2 => (r.int(20, 55), Role::JobSeeker),
            _ => (r.int(62, 82), Role::Retired),
        },
        2 => (r.int(6, 24), Role::Student),
        _ => if r.chance(0.6) { (r.int(6, 17), Role::Student) } else { (r.int(60, 84), Role::Retired) },
    };
    let licence = age >= 18 && age < 80 && r.chance([0.35, 0.8, 0.95][household.income as usize]);
    let needs = (r.chance(0.04) || age > 74 && r.chance(0.3)).then_some("walks with difficulty");
    let traits = traits(&mut r, household.income, age as f32, 0.55);
    Person { id, first: names::first(&mut r), household, age: age as u8, role, licence, needs, traits }
}

pub fn traits(r: &mut Rng, income: u8, age: f32, local: f32) -> Traits {
    let n = |r: &mut Rng, m: f32| (m + r.normal() * 0.2).clamp(0.02, 0.98);
    Traits { patience: n(r, 0.45 + age / 250.0), risk: n(r, 0.62 - age / 160.0), knowledge: n(r, local), value_of_time: [35.0, 90.0, 220.0][income as usize] * r.range(0.7, 1.4) }
}

/// Weighted lists of places people travel to. Rebuilt when buildings change.
#[derive(Clone, Debug, Default)]
pub struct Directory {
    homes: Pick,
    jobs: Pick,
    shops: Pick,
    schools: Pick,
    industry: Pick,
    hospitals: Vec<BuildingId>,
    pub stops_people: u32,
    pub population: u32,
    pub job_count: u32,
}
#[derive(Clone, Debug, Default)]
struct Pick {
    ids: Vec<(BuildingId, Vec2)>,
    cum: Vec<f32>,
}
impl Pick {
    fn add(&mut self, b: BuildingId, p: Vec2, w: f32) {
        if w > 0.0 {
            self.ids.push((b, p));
            self.cum.push(self.cum.last().unwrap_or(&0.0) + w);
        }
    }
    fn total(&self) -> f32 {
        *self.cum.last().unwrap_or(&0.0)
    }
    fn any(&self, r: &mut Rng) -> Option<(BuildingId, Vec2)> {
        if self.ids.is_empty() {
            return None;
        }
        let x = r.f32() * self.total();
        Some(self.ids[self.cum.partition_point(|c| *c <= x).min(self.ids.len() - 1)])
    }
    /// Prefers nearer places: chance falls by a factor e every `reach` metres.
    fn near(&self, r: &mut Rng, from: Vec2, reach: f32) -> Option<BuildingId> {
        let mut best: Option<(f32, BuildingId)> = None;
        for _ in 0..10 {
            let (b, p) = self.any(r)?;
            let d = p.distance(from);
            if r.chance((-d / reach).exp()) {
                return Some(b);
            }
            if best.is_none_or(|x| d < x.0) {
                best = Some((d, b));
            }
        }
        best.map(|b| b.1)
    }
}

impl Directory {
    pub fn new(w: &World, now: f64) -> Self {
        let mut d = Self::default();
        for (id, b) in w.buildings.iter().filter(|(_, b)| b.ready <= now) {
            let p = b.obb.c;
            d.homes.add(id, p, b.homes as f32);
            d.population += b.homes as u32 * PER_HOME as u32;
            d.job_count += b.jobs as u32;
            d.jobs.add(id, p, b.jobs as f32);
            match b.site.as_ref().map(|s| s.0) {
                Some(SiteKind::School | SiteKind::University) => d.schools.add(id, p, b.visits as f32),
                Some(SiteKind::Hospital) => d.hospitals.push(id),
                Some(SiteKind::Stadium | SiteKind::Depot | SiteKind::Factory | SiteKind::FireStation) => {}
                _ if b.kind != AreaType::Industry => d.shops.add(id, p, b.visits as f32),
                _ => {}
            }
            if b.kind == AreaType::Industry {
                d.industry.add(id, p, b.jobs as f32 * if b.site.is_some() { 3.0 } else { 1.0 });
            }
        }
        d
    }
    pub fn random_person(&self, w: &World, r: &mut Rng) -> Option<PersonId> {
        let (home, _) = self.homes.any(r)?;
        let n = w.buildings.get(home)?.homes * PER_HOME;
        Some(PersonId { home, slot: r.below(n as usize) as u16 })
    }
    pub fn random_home(&self, r: &mut Rng) -> Option<BuildingId> {
        self.homes.any(r).map(|x| x.0)
    }
    pub fn random_industry(&self, r: &mut Rng) -> Option<BuildingId> {
        self.industry.any(r).map(|x| x.0)
    }
    pub fn random_shop(&self, r: &mut Rng, from: Vec2, reach: f32) -> Option<BuildingId> {
        self.shops.near(r, from, reach)
    }

    /// The person's journeys on a normal day, in order, each with a cause.
    pub fn plan(&self, w: &World, p: &Person, day: i64) -> Vec<Leg> {
        let Some(home) = w.buildings.get(p.id.home) else { return vec![] };
        let at = home.obb.c;
        // Work and school stay the same from day to day; errands vary.
        let mut fixed = Rng::new(seed_of(w, p.id.home, p.id.slot) ^ 0x77);
        let mut r = Rng::new(hash2(fixed.clone().u64(), day as u64));
        let h = Place::Building(p.id.home);
        let mut legs: Vec<Leg> = vec![];
        let mut go = |purpose: Purpose, to: Option<BuildingId>, hour: f32| {
            let from = legs.last().map_or(h, |l: &Leg| l.to);
            let to = if purpose == Purpose::Home { Some(h) } else { to.map(Place::Building) };
            if let Some(to) = to
                && to != from
            {
                let hour = legs.last().map_or(hour, |l| hour.max(l.hour + 0.25)).min(23.8);
                legs.push(Leg { purpose, from, to, hour });
            }
        };
        match p.role {
            Role::Worker => {
                let work = self.jobs.near(&mut fixed, at, 1700.0);
                let industrial = work.and_then(|b| w.buildings.get(b)).is_some_and(|b| b.kind == AreaType::Industry);
                let start = if industrial { [5.6, 13.4, 21.3][fixed.weighted(&[0.6, 0.28, 0.12])] } else { 7.2 + fixed.normal() * 0.55 };
                if r.chance(0.92) {
                    if start > 6.2 && start < 8.5 && fixed.chance(0.22) {
                        go(Purpose::DropOff, self.schools.near(&mut fixed, at, 1200.0), start - 0.45);
                    }
                    go(Purpose::Work, work, start + r.normal() * 0.12);
                    let end = start + if industrial { 8.2 } else { 9.4 } + r.normal() * 0.3;
                    if end < 23.0 {
                        if r.chance(0.22) {
                            go(Purpose::Shopping, self.shops.near(&mut r, at, 1200.0), end);
                        }
                        go(Purpose::Home, None, end + 0.4);
                    }
                }
                if start < 9.0 && r.chance(0.14) {
                    go(Purpose::Leisure, self.shops.near(&mut r, at, 2500.0), 19.3 + r.f32());
                    go(Purpose::Home, None, 21.8 + r.f32());
                }
            }
            Role::Student => {
                go(Purpose::School, self.schools.near(&mut fixed, at, 1300.0), 6.9 + fixed.f32() * 0.6);
                go(Purpose::Home, None, 13.2 + fixed.f32() * 2.4);
            }
            _ => {
                if r.chance(0.6) {
                    let hour = r.range(8.8, 15.5);
                    if p.role == Role::Retired && r.chance(0.2) {
                        go(Purpose::Hospital, (!self.hospitals.is_empty()).then(|| *r.pick(&self.hospitals)), hour);
                    } else {
                        let what = if r.chance(0.6) { Purpose::Shopping } else { Purpose::Errand };
                        go(what, self.shops.near(&mut r, at, 1500.0), hour);
                    }
                    go(Purpose::Home, None, hour + r.range(0.8, 2.5));
                }
            }
        }
        legs
    }

    /// Lorry and van journeys for one freight vehicle's day.
    pub fn freight(&self, w: &World, r: &mut Rng, gateways: &[NodeId]) -> Option<(VehClass, Vec<Leg>)> {
        let base = Place::Building(self.random_industry(r)?);
        let class = if r.chance(0.55) { VehClass::Lorry } else { VehClass::Van };
        let mut hour = r.range(5.0, 14.0);
        let mut legs = vec![];
        let mut from = base;
        if class == VehClass::Lorry && r.chance(0.5) && !gateways.is_empty() {
            // Long distance: in from outside, or out and away.
            let g = Place::Gateway(*r.pick(gateways));
            let (a, b) = if r.chance(0.5) { (g, base) } else { (base, g) };
            return Some((class, vec![Leg { purpose: Purpose::Delivery, from: a, to: b, hour: r.range(0.0, 23.5) }]));
        }
        for _ in 0..r.int(1, 3) {
            let p = if let Place::Building(b) = from { w.buildings.get(b)?.obb.c } else { Vec2::ZERO };
            let to = Place::Building(self.shops.near(r, p, 2500.0)?);
            if to != from {
                legs.push(Leg { purpose: Purpose::Delivery, from, to, hour });
                from = to;
                hour += r.range(0.6, 1.6);
            }
        }
        legs.push(Leg { purpose: Purpose::Delivery, from, to: base, hour });
        Some((class, legs))
    }
}

pub fn place_pos(w: &World, p: Place) -> Vec2 {
    match p {
        Place::Building(b) => w.buildings.get(b).map_or(Vec2::ZERO, |b| b.obb.c),
        Place::Gateway(n) => w.net.nodes().get(n).map_or(Vec2::ZERO, |n| n.pos),
    }
}
pub fn place_name(w: &World, p: Place) -> String {
    match p {
        Place::Gateway(n) => {
            let Some(node) = w.net.nodes().get(n) else { return "outside the region".into() };
            let q = node.pos;
            let side = if q.x.abs() > q.y.abs() { if q.x > 0.0 { "east" } else { "west" } } else if q.y > 0.0 { "north" } else { "south" };
            format!("outside the region, to the {side}")
        }
        Place::Building(b) => {
            let Some(x) = w.buildings.get(b) else { return "a building since demolished".into() };
            if let Some((_, n)) = &x.site {
                return n.clone();
            }
            let road = if w.net.segs().contains(x.seg) { w.road_name(x.seg) } else { "a local street".into() };
            let no = 1 + (x.t * 60.0) as u32 * 2 + x.left as u32;
            if x.homes > 0 { format!("{no} {road}, {}", w.district(x.obb.c)) } else { format!("{}, {road}", names::business(x.kind, x.seed)) }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn world() -> &'static World {
        static W: std::sync::OnceLock<World> = std::sync::OnceLock::new();
        W.get_or_init(|| World::generate(3))
    }
    #[test]
    fn people_are_repeatable_and_varied() {
        let w = world();
        let d = Directory::new(w, 0.0);
        let mut r = Rng::new(1);
        let mut names = std::collections::BTreeSet::new();
        for _ in 0..500 {
            let id = d.random_person(w, &mut r).unwrap();
            let (a, b) = (person(w, id), person(w, id));
            assert_eq!((a.name(), a.age, a.traits), (b.name(), b.age, b.traits));
            assert!(!a.licence || a.age >= 18);
            assert_eq!(d.plan(w, &a, 4), d.plan(w, &b, 4));
            names.insert(a.name());
        }
        assert!(names.len() > 350, "{}", names.len());
    }
    #[test]
    fn plans_chain_and_make_rush_hours() {
        let w = world();
        let d = Directory::new(w, 0.0);
        let mut r = Rng::new(2);
        let mut hours = [0u32; 24];
        for i in 0..4000 {
            let p = person(w, d.random_person(w, &mut r).unwrap());
            let legs = d.plan(w, &p, i % 5);
            for k in legs.windows(2) {
                assert!(k[0].to == k[1].from && k[0].hour < k[1].hour);
            }
            if let Some(l) = legs.first() {
                assert_eq!(l.from, Place::Building(p.id.home));
            }
            legs.iter().for_each(|l| hours[l.hour as usize] += 1);
        }
        assert!(hours[7] > hours[10] * 2 && hours[17] > hours[11], "{hours:?}");
        assert!(hours[3] < 20);
    }
    #[test]
    fn freight_and_names() {
        let w = world();
        let d = Directory::new(w, 0.0);
        let mut r = Rng::new(5);
        for _ in 0..100 {
            let (c, legs) = d.freight(w, &mut r, &w.gateways).unwrap();
            assert!(matches!(c, VehClass::Lorry | VehClass::Van) && !legs.is_empty());
            assert!(!place_name(w, legs[0].from).is_empty());
        }
        println!("{} people, {} jobs", d.population, d.job_count);
    }
}
