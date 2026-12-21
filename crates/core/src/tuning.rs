//! Constants table (C0/C2). Game-tuning values, not verified engineering figures (design 5.5).
use serde::{Deserialize, Serialize};

macro_rules! tuning {
    ($($(#[$d:meta])* $name:ident : $t:ty = $v:expr),* $(,)?) => {
        #[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
        #[serde(default, deny_unknown_fields)]
        pub struct Tuning { $($(#[$d])* pub $name: $t),* }
        impl Default for Tuning { fn default() -> Self { Self { $($name: $v),* } } }
    };
}
tuning! {
    /// Seconds of play in one simulated day.
    day_seconds: f32 = 240.0,
    /// Traffic step, seconds.
    dt: f32 = 0.2,
    max_vehicles: u32 = 10_000,
    /// Radius around the camera simulated in detail, metres.
    detail_radius: f32 = 1500.0,

    // Car following (IDM)
    idm_accel: f32 = 1.8,
    idm_decel: f32 = 2.4,
    idm_headway: f32 = 1.25,
    idm_min_gap: f32 = 2.0,
    hard_brake: f32 = 6.0,

    // Lane changing
    change_time: f32 = 2.5,
    change_gap_front: f32 = 1.5,
    change_gap_back: f32 = 2.5,
    /// Speed advantage in m/s before a driver changes lane by choice.
    change_gain: f32 = 1.5,
    /// Turn-lane choice distance per m/s of speed limit.
    choice_seconds: f32 = 12.0,

    // Junctions
    gap_giveway: f32 = 4.2,
    gap_roundabout: f32 = 1.6,
    gap_merge: f32 = 1.4,
    deadlock_seconds: f32 = 25.0,
    amber: f32 = 3.0,
    all_red: f32 = 1.5,
    min_green: f32 = 6.0,

    // Simplified level
    meso_headway: f32 = 1.7,

    // Routing
    route_budget: u32 = 60,
    reroute_patience: f32 = 60.0,
    /// Kwacha per hour, average driver.
    value_of_time: f32 = 90.0,
    fuel_per_km: f32 = 3.0,

    // Demand
    /// Residents active on a day, as a share of the vehicle cap.
    active_share: f32 = 0.22,
    freight_share: f32 = 0.05,
    through_share: f32 = 0.09,

    // Parking
    park_search_tries: u8 = 3,

    // City
    zone_size: f32 = 600.0,
    growth_threshold: f32 = 0.12,
    growth_lag_months: u32 = 14,
    harm_road_weight: f32 = 1.0,
    satisfaction_floor: f32 = 0.35,

    // Money, ZMW
    start_funds: f64 = 40_000_000.0,
    annual_grant: f64 = 30_000_000.0,
    floor_share: f64 = 0.25,
    bus_cost_month: f64 = 18_000.0,
    toll_staff_month: f64 = 12_000.0,

    // Incidents per vehicle-kilometre
    crash_rate: f32 = 0.000_12,
    breakdown_rate: f32 = 0.000_10,
}

impl Tuning {
    pub fn from_json(s: &str) -> Result<Self, String> {
        serde_json::from_str(s).map_err(|e| format!("The tuning file is not valid: {e}"))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn partial_files_keep_defaults_and_typos_are_errors() {
        let t = Tuning::from_json(r#"{"amber": 4.0}"#).unwrap();
        assert_eq!(t.amber, 4.0);
        assert_eq!(t.dt, Tuning::default().dt);
        assert!(Tuning::from_json(r#"{"ambr": 4.0}"#).is_err());
    }
}
