//! Runs the city on a thread of its own so that drawing never waits for it for long.
use lwr_city::Game;
use lwr_core::slab::Key;
use lwr_render::scene::{Pose, poses};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant};

/// Vehicle places before and after the latest step.
pub struct Snap {
    pub pairs: Vec<(Pose, Pose)>,
    pub at: Instant,
    /// Real seconds until the next step is expected.
    pub gap: f32,
}
impl Snap {
    /// Places at this moment, between the two steps.
    pub fn now(&self) -> impl Iterator<Item = Pose> + '_ {
        let t = (crate::clock::since(self.at).as_secs_f32() / self.gap.max(1e-3)).clamp(0.0, 1.0);
        self.pairs.iter().map(move |(a, b)| Pose { pos: a.pos.lerp(b.pos, t), dir: a.dir.lerp(b.dir, t).normalize_or(b.dir), pitch: a.pitch + (b.pitch - a.pitch) * t, ..*b })
    }
}

pub struct Shared {
    game: Mutex<Option<Game>>,
    pub snap: Mutex<Arc<Snap>>,
    /// Steps of the clock a second as a multiple of normal; 0 is paused.
    pub speed: AtomicU32,
    /// Someone else wants the game: the worker lets them in first.
    wanted: AtomicBool,
    quit: AtomicBool,
    /// A step went wrong; the interface tells the player.
    pub failed: AtomicBool,
    /// Milliseconds one step takes, times 100.
    cost: AtomicU32,
    night: AtomicBool,
}
impl Shared {
    pub fn start() -> Arc<Self> {
        let snap = Snap { pairs: vec![], at: crate::clock::now(), gap: 0.2 };
        let s = Arc::new(Self { game: Mutex::new(None), snap: Mutex::new(Arc::new(snap)), speed: AtomicU32::new(0), wanted: AtomicBool::new(false), quit: AtomicBool::new(false), failed: AtomicBool::new(false), cost: AtomicU32::new(0), night: AtomicBool::new(false) });
        let t = s.clone();
        std::thread::Builder::new().name("city".into()).stack_size(16 << 20).spawn(move || t.run()).expect("city thread");
        s
    }
    /// The game, for the interface. The worker steps aside as soon as its present step ends.
    pub fn lock(&self) -> MutexGuard<'_, Option<Game>> {
        self.wanted.store(true, Relaxed);
        // If a step failed badly the city is still readable and can be saved.
        let g = self.game.lock().unwrap_or_else(|e| e.into_inner());
        self.wanted.store(false, Relaxed);
        g
    }
    pub fn put(&self, g: Game) {
        self.show(&g, None, 0.2);
        *self.lock() = Some(g);
    }
    pub fn stop(&self) {
        self.quit.store(true, Relaxed);
    }
    pub fn step_ms(&self) -> f32 {
        self.cost.load(Relaxed) as f32 / 100.0
    }
    pub fn set_night(&self, on: bool) {
        self.night.store(on, Relaxed);
    }
    /// Takes a fresh picture of where everything is; `gap` is the time it will be shown over.
    pub fn show(&self, g: &Game, before: Option<&Snap>, gap: f32) {
        let new = poses(&g.traffic.flow, &g.graph, self.night.load(Relaxed));
        let mut old: Vec<u32> = vec![];
        if let Some(b) = before {
            old.resize(g.traffic.flow.veh.capacity().max(b.pairs.iter().map(|p| p.1.id.slot() + 1).max().unwrap_or(0)), u32::MAX);
            b.pairs.iter().enumerate().for_each(|(i, p)| old[p.1.id.slot()] = i as u32);
        }
        let pairs = new.into_iter().map(|p| {
            let was = old.get(p.id.slot()).filter(|i| **i != u32::MAX).map(|i| before.unwrap().pairs[*i as usize].1);
            // A jump means it was moved, not driven.
            (was.filter(|w| w.id == p.id && w.pos.distance_squared(p.pos) < 225.0).unwrap_or(p), p)
        });
        let s = Snap { pairs: pairs.collect(), at: crate::clock::now(), gap };
        *self.snap.lock().unwrap() = Arc::new(s);
    }
    fn run(&self) {
        let mut due = Instant::now();
        while !self.quit.load(Relaxed) {
            let speed = self.speed.load(Relaxed);
            if speed == 0 || crate::clock::filming() {
                std::thread::sleep(Duration::from_millis(8));
                due = Instant::now();
                continue;
            }
            while self.wanted.load(Relaxed) {
                std::thread::yield_now();
            }
            let mut guard = self.game.lock().unwrap_or_else(|e| e.into_inner());
            let Some(g) = guard.as_mut() else {
                drop(guard);
                std::thread::sleep(Duration::from_millis(20));
                continue;
            };
            if g.lead_done() < 1.0 {
                g.lead_in(12);
                if g.lead_done() >= 1.0 {
                    self.show(g, None, 0.2);
                }
                drop(guard);
                std::thread::yield_now();
                continue;
            }
            let gap = g.tuning.dt / speed as f32;
            let t = Instant::now();
            if std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| g.step())).is_err() {
                self.failed.store(true, Relaxed);
                self.speed.store(0, Relaxed);
                drop(guard);
                std::thread::sleep(Duration::from_millis(200));
                continue;
            }
            let before = self.snap.lock().unwrap().clone();
            self.show(g, Some(&before), gap);
            drop(guard);
            let took = t.elapsed();
            self.cost.store((took.as_secs_f32() * 1e5) as u32 / 10 + self.cost.load(Relaxed) * 9 / 10, Relaxed);
            due += Duration::from_secs_f32(gap);
            let now = Instant::now();
            if due > now {
                std::thread::sleep(due - now);
            } else if now - due > Duration::from_millis(400) {
                // Too far behind to catch up: let the clock run slow instead.
                due = now;
            }
        }
    }
}
