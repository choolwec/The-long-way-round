//! A repeatable measurement of speed: `--bench city.lwr` flies fixed paths in the real window and writes how long the frames took.
//! `--seconds 20` changes the length of each part, `--only night` runs the parts whose name holds that word, `--size 1280x720` uses a window.
//! It keeps its settings and results in `lwr-bench` in the temporary folder and never touches the player's cities.
use crate::app::{App, Screen};
use crate::settings::Preset;
use glam::vec3;
use lwr_core::Weather;
use lwr_render::{Camera, Renderer};
use std::fmt::Write;
use std::time::Instant;

/// What one part of the measurement looks like.
#[derive(Clone, Copy)]
struct Part {
    name: &'static str,
    street: bool,
    speed: u32,
    hour: f32,
    weather: Weather,
    preset: Preset,
    shadows: bool,
    occlusion: bool,
    /// Part of the usual size to draw at: tells the cost of pixels from the cost of shapes.
    size: f32,
}
const PLAIN: Part = Part { name: "", street: false, speed: 1, hour: 12.0, weather: Weather::Clear, preset: Preset::Feel, shadows: true, occlusion: true, size: 1.0 };
const PARTS: &[Part] = &[
    Part { name: "high", ..PLAIN },
    Part { name: "street", street: true, ..PLAIN },
    Part { name: "high, 4x", speed: 4, ..PLAIN },
    Part { name: "street, 4x", street: true, speed: 4, ..PLAIN },
    Part { name: "high, night", hour: 22.0, ..PLAIN },
    Part { name: "street, night", street: true, hour: 22.0, ..PLAIN },
    Part { name: "high, rain", weather: Weather::Rain, ..PLAIN },
    Part { name: "street, rain", street: true, weather: Weather::Rain, ..PLAIN },
    Part { name: "high, Balanced", preset: Preset::Balanced, ..PLAIN },
    Part { name: "street, Balanced", street: true, preset: Preset::Balanced, ..PLAIN },
    Part { name: "high, Look first", preset: Preset::Look, ..PLAIN },
    Part { name: "street, Look first", street: true, preset: Preset::Look, ..PLAIN },
    Part { name: "high, no shadows", shadows: false, ..PLAIN },
    Part { name: "street, no shadows", street: true, shadows: false, ..PLAIN },
    Part { name: "high, no occlusion", occlusion: false, ..PLAIN },
    Part { name: "street, no occlusion", street: true, occlusion: false, ..PLAIN },
    Part { name: "high, night, half size", hour: 22.0, size: 0.5, ..PLAIN },
    Part { name: "street, night, half size", street: true, hour: 22.0, size: 0.5, ..PLAIN },
];
/// Seconds at the start of each part that do not count, while the light and the weather change.
const WARM: f32 = 3.0;

pub struct Trial {
    parts: Vec<Part>,
    seconds: f32,
    now: usize,
    since: Option<Instant>,
    frames: Vec<f32>,
    work: Vec<f32>,
    passes: Vec<(&'static str, Vec<f32>)>,
    most: (u64, u32),
    step: f32,
    cars: usize,
    pub out: String,
}
impl Trial {
    pub fn new(seconds: f32, only: &str) -> Self {
        Self { parts: PARTS.iter().filter(|p| p.name.contains(only)).copied().collect(), seconds, now: 0, since: None, frames: vec![], work: vec![], passes: vec![], most: (0, 0), step: 0.0, cars: 0, out: String::new() }
    }
    pub fn title(&mut self, card: &str, size: (u32, u32)) {
        let _ = writeln!(self.out, "{card}, {} by {}\n\n| Part | Frames a second | Frame, median / 95th / 99th / worst, ms | Processor, median / 95th, ms | Graphics, mean, ms | City step, ms | Vehicles | Triangles, most | Draws, most |\n|---|---|---|---|---|---|---|---|---|", size.0, size.1);
    }
    /// Sets the scene before a frame. The path depends only on the time.
    pub fn before(&mut self, app: &mut App) {
        if app.screen != Screen::Play || app.coming.is_some() {
            return;
        }
        let Some(p) = self.parts.get(self.now).copied() else {
            // Nothing here is worth keeping.
            app.open.lose = true;
            app.quit = true;
            return;
        };
        let t = self.since.get_or_insert_with(Instant::now).elapsed().as_secs_f32();
        (app.set.preset, app.set.shadows, app.speed) = (p.preset, p.shadows, p.speed);
        app.sky = Some((p.hour, p.weather));
        let k = t / (self.seconds + WARM);
        let a = k * std::f32::consts::TAU * 0.5;
        let c = if p.street {
            Camera { target: vec3(a.cos() * 260.0, a.sin() * 260.0, 0.0), yaw: a, pitch: 0.16, distance: 45.0 }
        } else {
            Camera { target: vec3(a.cos() * 500.0, a.sin() * 500.0, 0.0), yaw: a * 0.7, pitch: 0.7, distance: 1300.0 }
        };
        (app.cam.goal, app.cam.now) = (c, c);
    }
    pub fn quality(&self, q: &mut lwr_render::renderer::Quality) {
        if let Some(p) = self.parts.get(self.now) {
            q.occlusion &= p.occlusion;
            q.scale *= p.size;
        }
    }
    /// Takes the times of a frame that has been shown.
    pub fn after(&mut self, app: &App, r: &mut Renderer, dt: f32, work: f32) {
        let passes = r.timer.as_mut().map(|t| t.take()).unwrap_or_default();
        let Some(t) = self.since.map(|s| s.elapsed().as_secs_f32()) else { return };
        if t < WARM {
            return;
        }
        self.frames.push(dt * 1000.0);
        self.work.push(work * 1000.0);
        for (n, ms) in passes {
            match self.passes.iter_mut().find(|p| p.0 == n) {
                Some(p) => p.1.push(ms),
                None => self.passes.push((n, vec![ms])),
            }
        }
        self.most = (self.most.0.max(r.counts.triangles), self.most.1.max(r.counts.draws));
        self.step = self.step.max(app.shared.step_ms());
        self.cars = self.cars.max(app.shared.snap.lock().unwrap().pairs.len());
        if t > self.seconds + WARM {
            self.finish();
        }
    }
    fn finish(&mut self) {
        // The first one still holds the change of part.
        self.frames.remove(0);
        let mean = self.frames.iter().sum::<f32>() / self.frames.len().max(1) as f32;
        let f = [0.5, 0.95, 0.99, 1.0].map(|k| part_of(&mut self.frames, k));
        let w = [0.5, 0.95].map(|k| part_of(&mut self.work, k));
        // Shared out over all frames, because the far shadow is not drawn in each.
        let drawn = self.passes.iter().map(|p| p.1.len()).max().unwrap_or(1) as f32;
        let g: Vec<(&str, f32)> = self.passes.iter().map(|p| (p.0, p.1.iter().sum::<f32>() / drawn)).collect();
        let all: f32 = g.iter().map(|x| x.1).sum();
        let each = g.iter().map(|x| format!("{} {:.1}", x.0, x.1)).collect::<Vec<_>>().join(", ");
        let _ = writeln!(self.out, "| {} | {:.0} | {:.1} / {:.1} / {:.1} / {:.1} | {:.1} / {:.1} | {all:.1}: {each} | {:.1} | {} | {} | {} |", self.parts[self.now].name, 1000.0 / mean, f[0], f[1], f[2], f[3], w[0], w[1], self.step, self.cars, self.most.0, self.most.1);
        self.now += 1;
        self.since = None;
        self.frames.clear();
        self.work.clear();
        self.passes.clear();
        (self.most, self.step, self.cars) = ((0, 0), 0.0, 0);
    }
}
/// The value that this part of the list stays under.
fn part_of(v: &mut [f32], k: f32) -> f32 {
    v.sort_by(f32::total_cmp);
    v.get(((v.len() as f32 * k) as usize).min(v.len().saturating_sub(1))).copied().unwrap_or(0.0)
}
