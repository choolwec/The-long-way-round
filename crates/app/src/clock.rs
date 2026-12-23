//! Time for the pictures. Usually the real clock; while filming, one that moves exactly one picture at a time.
use std::sync::OnceLock;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::time::{Duration, Instant};
static FILM: AtomicBool = AtomicBool::new(false);
static AT: AtomicU64 = AtomicU64::new(0);
static ZERO: OnceLock<Instant> = OnceLock::new();
pub fn filming() -> bool {
    FILM.load(Relaxed)
}
/// From now on the clock stands still until `tick`.
pub fn film() {
    ZERO.get_or_init(Instant::now);
    FILM.store(true, Relaxed);
}
pub fn tick(seconds: f64) {
    AT.fetch_add((seconds * 1e6).round() as u64, Relaxed);
}
pub fn now() -> Instant {
    if filming() { *ZERO.get().unwrap() + Duration::from_micros(AT.load(Relaxed)) } else { Instant::now() }
}
pub fn since(t: Instant) -> Duration {
    now().saturating_duration_since(t)
}
static HELD: AtomicBool = AtomicBool::new(false);
/// The camera is moved by the film alone.
pub fn hold(on: bool) {
    HELD.store(on, Relaxed);
}
pub fn held() -> bool {
    HELD.load(Relaxed)
}
