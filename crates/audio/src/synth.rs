//! Every sound the game makes itself, worked out from sums rather than recordings.
use lwr_core::Rng;
use std::f32::consts::TAU;

pub const RATE: u32 = 32_000;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Effect {
    Click,
    Open,
    Place,
    Demolish,
    Refuse,
    Undo,
    Notice,
    Urgent,
    Good,
    Bad,
    Horn,
    Siren,
    Stamp,
}
impl Effect {
    pub const ALL: [Effect; 13] = [Effect::Click, Effect::Open, Effect::Place, Effect::Demolish, Effect::Refuse, Effect::Undo, Effect::Notice, Effect::Urgent, Effect::Good, Effect::Bad, Effect::Horn, Effect::Siren, Effect::Stamp];
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Loop {
    Traffic,
    Voices,
    Birds,
    Crickets,
    Rain,
    Works,
}
impl Loop {
    pub const ALL: [Loop; 6] = [Loop::Traffic, Loop::Voices, Loop::Birds, Loop::Crickets, Loop::Rain, Loop::Works];
}

fn fill(secs: f32, mut f: impl FnMut(f32) -> f32) -> Vec<f32> {
    (0..(secs * RATE as f32) as usize).map(|i| f(i as f32 / RATE as f32)).collect()
}
/// A struck note: starts quickly, dies away.
fn bell(t: f32, start: f32, hz: f32, fall: f32) -> f32 {
    let t = t - start;
    if t < 0.0 {
        return 0.0;
    }
    let ring = (TAU * hz * t).sin() + 0.35 * (TAU * hz * 2.01 * t).sin() * (-t * fall).exp() + 0.12 * (TAU * hz * 3.9 * t).sin() * (-t * fall * 2.0).exp();
    ring * (t * 300.0).min(1.0) * (-t * fall).exp()
}
/// Smooths white noise; smaller `k` is duller.
struct Dull(f32);
impl Dull {
    fn next(&mut self, r: &mut Rng, k: f32) -> f32 {
        self.0 += (r.f32() * 2.0 - 1.0 - self.0) * k;
        self.0
    }
}
/// Fades the ends so nothing clicks.
fn tidy(mut v: Vec<f32>, loud: f32) -> Vec<f32> {
    let top = v.iter().fold(1e-6f32, |a, x| a.max(x.abs()));
    let n = v.len();
    let edge = (RATE as usize / 200).min(n / 2);
    for (i, x) in v.iter_mut().enumerate() {
        *x *= loud / top * (i.min(n - 1 - i) as f32 / edge as f32).min(1.0);
    }
    v
}

pub fn effect(e: Effect) -> Vec<f32> {
    let mut r = Rng::new(e as u64 + 1);
    let mut d = Dull(0.0);
    match e {
        Effect::Click => tidy(fill(0.05, |t| bell(t, 0.0, 1500.0, 90.0)), 0.18),
        Effect::Open => tidy(fill(0.16, |t| bell(t, 0.0, 520.0, 30.0) + bell(t, 0.045, 780.0, 30.0)), 0.2),
        Effect::Place => tidy(fill(0.35, |t| (TAU * (120.0 * t - 60.0 * t * t)).sin() * (-t * 16.0).exp() + d.next(&mut r, 0.25) * (-t * 28.0).exp() * 0.9), 0.5),
        Effect::Demolish => tidy(
            fill(0.9, |t| {
                let bits = if (t * 23.0).fract() < 0.3 { 1.0 } else { 0.35 };
                d.next(&mut r, 0.12) * (-t * 4.5).exp() * bits + (TAU * 48.0 * t).sin() * (-t * 7.0).exp() * 0.4
            }),
            0.5,
        ),
        Effect::Refuse => tidy(fill(0.22, |t| ((TAU * 190.0 * t).sin() + 0.4 * (TAU * 380.0 * t).sin()) * if (0.09..0.12).contains(&t) { 0.0 } else { 1.0 }), 0.22),
        Effect::Undo => tidy(fill(0.18, |t| bell(t, 0.0, 700.0, 26.0) + bell(t, 0.06, 470.0, 26.0)), 0.2),
        Effect::Notice => tidy(fill(0.9, |t| bell(t, 0.0, 659.0, 6.0) + bell(t, 0.13, 880.0, 6.0)), 0.3),
        Effect::Urgent => tidy(fill(1.0, |t| bell(t, 0.0, 740.0, 9.0) + bell(t, 0.18, 740.0, 9.0) + bell(t, 0.36, 988.0, 6.0)), 0.42),
        Effect::Good => tidy(fill(1.6, |t| [(0.0, 523.0), (0.12, 659.0), (0.24, 784.0), (0.4, 1047.0)].iter().map(|n| bell(t, n.0, n.1, 4.0)).sum()), 0.36),
        Effect::Bad => tidy(fill(1.4, |t| [(0.0, 392.0), (0.2, 330.0), (0.42, 262.0)].iter().map(|n| bell(t, n.0, n.1, 4.0)).sum()), 0.34),
        Effect::Horn => tidy(fill(0.38, |t| [415.0, 523.0].iter().map(|h| (TAU * h * t).sin() + 0.5 * (TAU * h * 2.0 * t).sin() + 0.3 * (TAU * h * 3.0 * t).sin()).sum::<f32>().tanh()), 0.22),
        Effect::Siren => {
            let mut a = 0.0;
            tidy(
                fill(2.4, |t| {
                    a += TAU * (720.0 + 330.0 * (TAU * t / 1.2).sin()) / RATE as f32;
                    (a.sin() + 0.3 * (2.0 * a).sin()) * (TAU * t / 4.8).sin()
                }),
                0.22,
            )
        }
        Effect::Stamp => tidy(fill(0.2, |t| (TAU * 85.0 * t).sin() * (-t * 30.0).exp() + d.next(&mut r, 0.5) * (-t * 70.0).exp()), 0.45),
    }
}

/// Background sounds that join up with themselves.
pub fn background(l: Loop) -> Vec<f32> {
    let secs = 8.0;
    let blend = 1.0;
    let mut r = Rng::new(l as u64 + 100);
    let (mut a, mut b) = (Dull(0.0), Dull(0.0));
    let calls: Vec<(f32, f32, f32)> = (0..11).map(|_| (r.range(0.0, secs), r.range(1900.0, 4200.0), r.range(0.05, 0.16))).collect();
    let raw = fill(secs + blend, |t| match l {
        Loop::Traffic => {
            let swell = 0.7 + 0.3 * (TAU * t / 4.0).sin() * (TAU * t / 2.7).cos();
            a.next(&mut r, 0.018) * 5.0 * swell + b.next(&mut r, 0.16) * 0.35 * swell + (TAU * 62.0 * t).sin() * 0.05
        }
        Loop::Voices => {
            let s = (0.5 + 0.5 * (TAU * 3.1 * t).sin()) * (0.6 + 0.4 * (TAU * 0.7 * t).sin());
            (a.next(&mut r, 0.11) - b.next(&mut r, 0.03)) * (0.5 + s)
        }
        Loop::Birds => calls
            .iter()
            .map(|(s, hz, len)| {
                let x = t % secs - s;
                (0..3).map(|k| x - k as f32 * len * 1.5).filter(|x| (0.0..*len).contains(x)).map(|x| (TAU * (hz * x + 900.0 * x * x / len)).sin() * (x / len * std::f32::consts::PI).sin()).sum::<f32>()
            })
            .sum::<f32>()
            * 0.5,
        Loop::Crickets => {
            let trill = |rate: f32, on: f32, every: f32, hz: f32| if (t % every) < on { (TAU * rate * t).sin().max(0.0) * (TAU * hz * t).sin() } else { 0.0 };
            trill(31.0, 0.5, 0.8, 4300.0) * 0.6 + trill(27.0, 0.7, 1.6, 3700.0) * 0.5
        }
        Loop::Rain => a.next(&mut r, 0.55) * 0.5 + b.next(&mut r, 0.06) * 0.9 + if r.chance(0.0012) { 0.6 } else { 0.0 },
        Loop::Works => {
            let hit = (t * 5.0).fract() / 5.0;
            let on = if t % 4.0 < 2.2 { 1.0 } else { 0.08 };
            (a.next(&mut r, 0.3) * (-hit * 30.0).exp() + (TAU * 74.0 * t).sin() * 0.12) * on
        }
    });
    // The tail is folded over the start.
    let n = (secs * RATE as f32) as usize;
    let m = raw.len() - n;
    let mut v = raw[..n].to_vec();
    for i in 0..m {
        let k = i as f32 / m as f32;
        v[i] = v[i] * k.sqrt() + raw[n + i] * (1.0 - k).sqrt();
    }
    let top = v.iter().fold(1e-6f32, |a, x| a.max(x.abs()));
    v.iter().map(|x| x / top * 0.5).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sounds_are_clean() {
        for v in Effect::ALL.iter().map(|e| effect(*e)) {
            assert!(v.iter().all(|x| x.is_finite() && x.abs() <= 0.6));
            assert!(v.iter().map(|x| x * x).sum::<f32>() > 0.1 && v[0].abs() < 0.01 && v.last().unwrap().abs() < 0.01);
        }
        for l in Loop::ALL {
            let v = background(l);
            assert!(v.iter().all(|x| x.is_finite() && x.abs() <= 0.51), "{l:?}");
            // No step where the end meets the start bigger than those inside.
            let inside = v.windows(2).map(|w| (w[1] - w[0]).abs()).fold(0.0, f32::max);
            assert!((v[0] - v[v.len() - 1]).abs() <= inside * 1.5 + 0.02, "{l:?}");
        }
    }
}
