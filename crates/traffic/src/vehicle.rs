//! Vehicle records.
use crate::route::{Profile, Route, Spot};
use lwr_core::*;
use lwr_people::{Leg, PersonId, Place, Purpose, Traits};
use serde::{Deserialize, Serialize};

/// Who is at the wheel.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Driver {
    Resident(PersonId),
    /// Someone from outside or at work, described by a seed.
    Hired(u64),
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Trip {
    pub driver: Driver,
    pub purpose: Purpose,
    pub from: Place,
    pub to: Place,
    /// Hour of the day it set out.
    pub departed: f32,
    /// Seconds the journey should take on empty roads.
    pub free_time: f32,
    pub elapsed: f32,
    /// Seconds lost, by cause.
    pub delays: [f32; DelayCause::COUNT],
    pub toll_paid: f32,
    pub distance: f32,
    pub agent: Option<AgentId>,
    pub reroutes: u8,
    pub missed_turns: u8,
    /// Worst single place: node slot and seconds.
    pub worst: (u32, f32),
}
impl Trip {
    pub fn new(driver: Driver, purpose: Purpose, from: Place, to: Place, hour: f32) -> Self {
        Self { driver, purpose, from, to, departed: hour, free_time: 0.0, elapsed: 0.0, delays: Default::default(), toll_paid: 0.0, distance: 0.0, agent: None, reroutes: 0, missed_turns: 0, worst: (u32::MAX, 0.0) }
    }
    pub fn lost(&self) -> f32 {
        self.delays.iter().sum()
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub enum Task {
    Drive,
    /// Circling for a space.
    Search,
    /// Follows a line's stops.
    Bus { line: LineId, next: u16 },
    /// Runs between ranks, stopping on request.
    Minibus { next_stop: f32 },
    /// Heading for an incident.
    Respond { incident: IncidentId },
    /// At an incident, stationary.
    OnScene { incident: IncidentId },
    Broken,
}

/// Off the carriageway in a bay, waiting to pull out.
pub const TRACK_NONE: u32 = u32::MAX;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Vehicle {
    pub class: VehClass,
    pub seed: u64,
    pub len: f32,
    /// Lane index, or lane count + connector index.
    pub track: u32,
    /// Front bumper, metres along the track.
    pub s: f32,
    pub v: f32,
    pub a: f32,
    /// Sideways offset from the lane centre, positive left; dies away after a lane change.
    pub lat: f32,
    pub route: Route,
    /// Position in `route.links` of the link being driven, or just left when on a connector.
    pub at: u32,
    pub goal: Spot,
    pub traits: Traits,
    pub task: Task,
    pub trip: Trip,
    /// Seconds stationary at the stop line.
    pub wait: f32,
    /// Allowed into the junction ahead through this connector.
    pub pass: u32,
    /// Tick at which it reached the junction, for first come first served.
    pub arrive: u32,
    /// Seconds left standing: booth, bus stop, passengers.
    pub hold: f32,
    pub hold_cause: DelayCause,
    /// Link on which the booth has been paid.
    pub paid: u32,
    /// -1 wants the lane to the right, 1 to the left.
    pub want: i8,
    pub cool: f32,
    /// Why it is slow right now.
    pub cause: DelayCause,
    pub load: u16,
    /// Seconds on the current link.
    pub on_link: f32,
    pub parked_ok: bool,
    pub search: u8,
    pub siren: bool,
    /// Gives way to a siren.
    pub yielding: bool,
}

impl Vehicle {
    pub fn new(class: VehClass, seed: u64, traits: Traits, route: Route, start: (LaneIx, f32), goal: Spot, trip: Trip) -> Self {
        // Lengths vary a little between models.
        let len = class.size().0 * (0.94 + (hash2(seed, 5) % 100) as f32 * 0.0012);
        Self {
            class,
            seed,
            len,
            track: start.0,
            s: start.1,
            v: 0.0,
            a: 0.0,
            lat: 0.0,
            route,
            at: 0,
            goal,
            traits,
            task: Task::Drive,
            trip,
            wait: 0.0,
            pass: NO_IX,
            arrive: 0,
            hold: 0.0,
            hold_cause: DelayCause::Queue,
            paid: NO_IX,
            want: 0,
            cool: 0.0,
            cause: DelayCause::Queue,
            load: 1,
            on_link: 0.0,
            parked_ok: false,
            search: 0,
            siren: false,
            yielding: false,
        }
    }
    pub fn profile(&self, fuel: f32) -> Profile {
        Profile { class: self.class, value_of_time: self.traits.value_of_time, knowledge: self.traits.knowledge, seed: self.seed, fuel_per_km: fuel }
    }
    pub fn link(&self) -> u32 {
        self.route.links.get(self.at as usize).copied().unwrap_or(NO_IX)
    }
    pub fn next_link(&self) -> Option<u32> {
        self.route.links.get(self.at as usize + 1).copied()
    }
    /// Factor on the speed limit.
    pub fn haste(&self) -> f32 {
        let slow = match self.class {
            VehClass::Lorry => 0.86,
            VehClass::Bus => 0.92,
            VehClass::Emergency if self.siren => 1.25,
            _ => 1.0,
        };
        slow * (0.88 + 0.24 * self.traits.risk)
    }
    pub fn accel(&self) -> f32 {
        [1.0, 0.9, 0.5, 1.3, 0.62, 0.9, 1.0, 1.1, 0.7][self.class as usize]
    }
    /// Can slip between queues.
    pub fn slim(&self) -> bool {
        self.class == VehClass::Motorbike || self.siren
    }
}

/// A resident or a hired driver with things to do today.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Agent {
    pub driver: Driver,
    /// What they drive when they drive.
    pub class: VehClass,
    pub may_drive: bool,
    /// Drawn because a bus line suits them; always goes by bus.
    pub rider: bool,
    pub traits: Traits,
    pub legs: Vec<Leg>,
    pub next: u16,
    /// How the present outing is made.
    pub mode: Mode,
    pub vehicle: Option<VehId>,
    /// Area cell in which their vehicle is parked.
    pub parked: Option<u32>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Mode {
    Walk,
    Car,
    Bus,
    Minibus,
    Taxi,
}
impl Mode {
    pub const ALL: [Self; 5] = [Self::Walk, Self::Car, Self::Bus, Self::Minibus, Self::Taxi];
    pub fn name(self) -> &'static str {
        ["Walking", "Car", "Bus", "Minibus", "Taxi"][self as usize]
    }
}
