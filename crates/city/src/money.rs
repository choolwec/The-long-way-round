//! Budget, funding and reputation (C42, C43, C45).
use lwr_core::*;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Item {
    FloorGrant,
    ReputationGrant,
    Tolls,
    Fares,
    Rewards,
    Construction,
    Compensation,
    Buses,
    TollStaff,
    Measures,
    Penalties,
}
impl Item {
    pub const ALL: [Self; 11] = [Self::FloorGrant, Self::ReputationGrant, Self::Tolls, Self::Fares, Self::Rewards, Self::Construction, Self::Compensation, Self::Buses, Self::TollStaff, Self::Measures, Self::Penalties];
    pub fn name(self) -> &'static str {
        ["Floor grant", "Reputation funding", "Tolls", "Bus fares", "Challenge funding", "Construction", "Compensation for buildings", "Running buses", "Toll staff", "Programmes and measures", "Penalties"][self as usize]
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Ledger {
    pub balance: Money,
    /// Net movement per item, this month first.
    pub months: Vec<[Money; 11]>,
}
impl Ledger {
    pub fn new(start: Money) -> Self {
        Self { balance: start, months: vec![Default::default()] }
    }
    pub fn add(&mut self, item: Item, m: Money) {
        self.balance += m;
        self.months[0][item as usize] += m;
    }
    pub fn can_pay(&self, m: Money) -> bool {
        self.balance >= m
    }
    pub fn close_month(&mut self) {
        self.months.insert(0, Default::default());
        self.months.truncate(37);
    }
    /// Total of an item over the last `n` complete months.
    pub fn past(&self, item: Item, n: usize) -> Money {
        self.months.iter().skip(1).take(n).map(|m| m[item as usize]).sum()
    }
}

/// One line in the record of the player's standing. Every change has a cause.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Mark {
    pub when: f64,
    pub points: f32,
    pub why: String,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Reputation {
    /// 0 to 100.
    pub score: f32,
    pub record: Vec<Mark>,
}
impl Default for Reputation {
    fn default() -> Self {
        Self { score: 50.0, record: vec![] }
    }
}
impl Reputation {
    pub fn add(&mut self, when: f64, points: f32, why: impl Into<String>) {
        let was = self.score;
        self.score = (self.score + points).clamp(0.0, 100.0);
        if (self.score - was).abs() > 0.005 {
            self.record.push(Mark { when, points: self.score - was, why: why.into() });
            if self.record.len() > 400 {
                self.record.remove(0);
            }
        }
    }
    pub fn word(&self) -> &'static str {
        match self.score as u32 {
            0..=19 => "Poor",
            20..=39 => "Doubtful",
            40..=59 => "Fair",
            60..=79 => "Good",
            _ => "Excellent",
        }
    }
}

/// The council's yearly report.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Review {
    pub year: i32,
    pub grade: String,
    pub score: f32,
    pub change: f32,
    pub income: Money,
    pub spending: Money,
    pub delay_ratio: f32,
    pub satisfaction: f32,
    pub crashes: u32,
    pub challenges: u32,
    pub fixes: u32,
    pub text: String,
}
