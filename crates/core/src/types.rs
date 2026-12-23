//! Value types used across components (C0).
use serde::{Deserialize, Serialize};

/// Money in ngwee (1/100 of a kwacha).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub struct Money(pub i64);
impl Money {
    pub const ZERO: Self = Self(0);
    pub fn zmw(k: i64) -> Self {
        Self(k * 100)
    }
    pub fn from_f64(k: f64) -> Self {
        Self((k * 100.0).round() as i64)
    }
    pub fn as_f64(self) -> f64 {
        self.0 as f64 / 100.0
    }
    pub fn scale(self, f: f64) -> Self {
        Self((self.0 as f64 * f).round() as i64)
    }
}
impl std::ops::Add for Money {
    type Output = Self;
    fn add(self, o: Self) -> Self {
        Self(self.0 + o.0)
    }
}
impl std::ops::Sub for Money {
    type Output = Self;
    fn sub(self, o: Self) -> Self {
        Self(self.0 - o.0)
    }
}
impl std::ops::Neg for Money {
    type Output = Self;
    fn neg(self) -> Self {
        Self(-self.0)
    }
}
impl std::ops::AddAssign for Money {
    fn add_assign(&mut self, o: Self) {
        self.0 += o.0
    }
}
impl std::ops::SubAssign for Money {
    fn sub_assign(&mut self, o: Self) {
        self.0 -= o.0
    }
}
impl std::iter::Sum for Money {
    fn sum<I: Iterator<Item = Self>>(i: I) -> Self {
        Self(i.map(|m| m.0).sum())
    }
}

/// Calendar clock. One simulated day stands for one month, so `day` counts months since the start of `START_YEAR`.
#[derive(Clone, Copy, Debug, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Clock {
    /// Months elapsed, whole and part; the part is the time of day.
    pub t: f64,
}
pub const START_YEAR: i32 = 2027;
pub const TERM_YEARS: i32 = 20;
/// Months simulated before the player arrives, so that the opening traffic is ordinary traffic.
pub const LEAD: i64 = 4;
impl Clock {
    pub fn at(year: i32, month: i32, hour: f64) -> Self {
        Self { t: ((year - START_YEAR) * 12 + month - 1) as f64 + LEAD as f64 + hour / 24.0 }
    }
    /// Months since the player took over.
    pub fn month(self) -> i64 {
        self.day() - LEAD
    }
    pub fn day(self) -> i64 {
        self.t.floor() as i64
    }
    pub fn hour(self) -> f32 {
        ((self.t - self.t.floor()) * 24.0) as f32
    }
    /// Year, month and the first of the month: a simulated day stands for the whole month.
    pub fn ymd(self) -> (i32, u32, u32) {
        let d = self.month() as i32;
        (START_YEAR + d.div_euclid(12), d.rem_euclid(12) as u32 + 1, 1)
    }
    pub fn years(self) -> f64 {
        self.t / 12.0
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
#[repr(u8)]
pub enum VehClass {
    Car,
    Van,
    Lorry,
    Motorbike,
    Bus,
    Minibus,
    Taxi,
    Emergency,
    Recovery,
}
impl VehClass {
    pub const ALL: [Self; 9] = [Self::Car, Self::Van, Self::Lorry, Self::Motorbike, Self::Bus, Self::Minibus, Self::Taxi, Self::Emergency, Self::Recovery];
    pub fn mask(self) -> ClassMask {
        ClassMask(1 << self as u16)
    }
    /// Whether a lorry is a tanker, which its load and its name have to agree with.
    pub fn tanker(self, seed: u64) -> bool {
        self == Self::Lorry && crate::rng::hash2(seed, 0xb0d) % 100 >= 72
    }
    pub fn name(self) -> &'static str {
        ["Car", "Van", "Lorry", "Motorbike", "Bus", "Minibus", "Taxi", "Emergency vehicle", "Recovery truck"][self as usize]
    }
    /// Length, width, height in metres.
    pub fn size(self) -> (f32, f32, f32) {
        [(4.4, 1.8, 1.5), (5.4, 2.0, 2.2), (11.5, 2.5, 3.6), (2.2, 0.8, 1.6), (11.8, 2.5, 3.1), (5.6, 2.0, 2.2), (4.5, 1.8, 1.55), (6.0, 2.1, 2.5), (7.2, 2.3, 2.7)][self as usize]
    }
    /// Passenger-car equivalent.
    pub fn pce(self) -> f32 {
        [1.0, 1.2, 2.5, 0.5, 2.5, 1.4, 1.0, 1.3, 1.6][self as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct ClassMask(pub u16);
impl ClassMask {
    pub const NONE: Self = Self(0);
    pub const ALL: Self = Self(0x1ff);
    /// Buses, minibuses, taxis and emergency vehicles.
    pub const TRANSIT: Self = Self(1 << 4 | 1 << 5 | 1 << 6 | 1 << 7);
    pub const BUS_ONLY: Self = Self(1 << 4 | 1 << 7);
    pub const LORRY: Self = Self(1 << 2 | 1 << 7 | 1 << 8);
    pub const NO_LORRY: Self = Self(0x1ff & !(1 << 2));
    pub fn has(self, c: VehClass) -> bool {
        self.0 & c.mask().0 != 0
    }
    pub fn and(self, o: Self) -> Self {
        Self(self.0 & o.0)
    }
    pub fn or(self, o: Self) -> Self {
        Self(self.0 | o.0)
    }
    pub fn is_empty(self) -> bool {
        self.0 == 0
    }
}
impl Default for ClassMask {
    fn default() -> Self {
        Self::ALL
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Turn {
    Left,
    Ahead,
    Right,
    UTurn,
}
impl Turn {
    pub fn bit(self) -> u8 {
        1 << self as u8
    }
    pub fn name(self) -> &'static str {
        ["left", "straight on", "right", "back (U-turn)"][self as usize]
    }
}
/// Set of allowed turns.
pub type TurnMask = u8;
pub const TURNS_ALL: TurnMask = 0b1111;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
pub enum AreaType {
    #[default]
    Countryside,
    Industry,
    Commercial,
    Residential,
    Escarpment,
    Water,
}
impl AreaType {
    pub fn name(self) -> &'static str {
        ["Countryside", "Heavy industry", "Commercial", "Residential", "Escarpment and lake edge", "Water"][self as usize]
    }
    pub fn max_level(self) -> u8 {
        [1, 3, 3, 3, 2, 0][self as usize]
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Weather {
    #[default]
    Clear,
    Overcast,
    Rain,
    Fog,
}
impl Weather {
    pub fn name(self) -> &'static str {
        ["Clear", "Overcast", "Rain", "Fog"][self as usize]
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Structure {
    #[default]
    Ground,
    Bridge,
    Tunnel,
}

/// Every reason a driver can lose time. Used by the delay ledger and the diagnosis engine.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
#[repr(u8)]
pub enum DelayCause {
    Signal,
    GiveWay,
    Queue,
    Merge,
    Incident,
    Roadworks,
    Toll,
    Parking,
    BusStop,
    Pedestrians,
    Emergency,
    Weather,
}
impl DelayCause {
    pub const COUNT: usize = 12;
    pub const ALL: [Self; 12] = [Self::Signal, Self::GiveWay, Self::Queue, Self::Merge, Self::Incident, Self::Roadworks, Self::Toll, Self::Parking, Self::BusStop, Self::Pedestrians, Self::Emergency, Self::Weather];
    pub fn name(self) -> &'static str {
        ["Waiting at signals", "Giving way", "Queuing traffic", "Changing lane or merging", "Incident", "Roadworks", "Toll booth", "Looking for parking", "Behind a stopped bus", "Pedestrians crossing", "Making way for an emergency vehicle", "Weather"][self as usize]
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn clock_runs_a_day_per_month() {
        let c = Clock::at(2028, 2, 18.0);
        assert_eq!(c.ymd(), (2028, 2, 1));
        assert!((c.hour() - 18.0).abs() < 1e-3);
        assert_eq!(c.day(), LEAD + 13);
    }
    #[test]
    fn masks() {
        assert!(ClassMask::TRANSIT.has(VehClass::Bus) && !ClassMask::TRANSIT.has(VehClass::Car));
        assert!(!ClassMask::NO_LORRY.has(VehClass::Lorry) && ClassMask::NO_LORRY.has(VehClass::Recovery));
    }
}
