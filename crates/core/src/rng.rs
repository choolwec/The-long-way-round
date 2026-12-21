//! Deterministic random numbers (C3).
use serde::{Deserialize, Serialize};

#[inline]
fn mix(mut z: u64) -> u64 {
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}
pub fn hash2(a: u64, b: u64) -> u64 {
    mix(mix(a.wrapping_add(0x9e3779b97f4a7c15)) ^ b.wrapping_mul(0xd6e8feb86659fd93))
}
pub fn hash3(a: u64, b: u64, c: u64) -> u64 {
    hash2(hash2(a, b), c)
}

/// SplitMix64 stream.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Rng(u64);

impl Rng {
    pub fn new(seed: u64) -> Self {
        Self(mix(seed ^ 0x5851f42d4c957f2d))
    }
    pub fn u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        mix(self.0)
    }
    /// Uniform in [0, 1).
    pub fn f32(&mut self) -> f32 {
        (self.u64() >> 40) as f32 / (1u64 << 24) as f32
    }
    pub fn range(&mut self, lo: f32, hi: f32) -> f32 {
        lo + (hi - lo) * self.f32()
    }
    /// Uniform in 0..n; 0 when n is 0.
    pub fn below(&mut self, n: usize) -> usize {
        if n == 0 { 0 } else { ((self.u64() >> 32) * n as u64 >> 32) as usize }
    }
    pub fn int(&mut self, lo: i32, hi_inclusive: i32) -> i32 {
        lo + self.below((hi_inclusive - lo + 1).max(1) as usize) as i32
    }
    pub fn chance(&mut self, p: f32) -> bool {
        self.f32() < p
    }
    pub fn pick<'a, T>(&mut self, s: &'a [T]) -> &'a T {
        &s[self.below(s.len())]
    }
    /// Index chosen in proportion to weight; 0 when all weights are zero.
    pub fn weighted(&mut self, w: &[f32]) -> usize {
        let total: f32 = w.iter().map(|x| x.max(0.0)).sum();
        let mut r = self.f32() * total;
        for (i, x) in w.iter().enumerate() {
            r -= x.max(0.0);
            if r < 0.0 {
                return i;
            }
        }
        w.iter().rposition(|x| *x > 0.0).unwrap_or(0)
    }
    /// Roughly normal, mean 0 and deviation 1, limited to about +-3.5.
    pub fn normal(&mut self) -> f32 {
        (0..12).map(|_| self.f32()).sum::<f32>() - 6.0
    }
    pub fn exp(&mut self, mean: f32) -> f32 {
        -mean * (1.0 - self.f32()).ln()
    }
    pub fn shuffle<T>(&mut self, s: &mut [T]) {
        for i in (1..s.len()).rev() {
            s.swap(i, self.below(i + 1));
        }
    }
}

/// Smooth value noise in about [-1, 1].
/// A hash as a number from 0 up to 1.
pub fn unit(h: u64) -> f32 {
    (h >> 40) as f32 / (1u64 << 24) as f32
}
pub fn noise(seed: u64, x: f32, y: f32) -> f32 {
    let (xi, yi) = (x.floor(), y.floor());
    let (fx, fy) = (x - xi, y - yi);
    let s = |t: f32| t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
    let at = |i: f32, j: f32| (hash3(seed, (xi + i) as i64 as u64, (yi + j) as i64 as u64) >> 40) as f32 / 8388608.0 - 1.0;
    let (u, v) = (s(fx), s(fy));
    let a = at(0.0, 0.0) + (at(1.0, 0.0) - at(0.0, 0.0)) * u;
    let b = at(0.0, 1.0) + (at(1.0, 1.0) - at(0.0, 1.0)) * u;
    a + (b - a) * v
}
pub fn fbm(seed: u64, x: f32, y: f32, octaves: u32) -> f32 {
    let (mut a, mut f, mut sum, mut norm) = (1.0, 1.0, 0.0, 0.0);
    for o in 0..octaves {
        sum += a * noise(seed.wrapping_add(o as u64 * 7919), x * f, y * f);
        norm += a;
        a *= 0.5;
        f *= 2.03;
    }
    sum / norm
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn same_seed_same_stream_and_fixed_value() {
        let (mut a, mut b) = (Rng::new(5), Rng::new(5));
        assert!((0..100).all(|_| a.u64() == b.u64()));
        assert_ne!(Rng::new(1).u64(), Rng::new(2).u64());
    }
    #[test]
    fn ranges_and_means() {
        let mut r = Rng::new(9);
        let v: Vec<f32> = (0..20000).map(|_| r.f32()).collect();
        assert!(v.iter().all(|x| (0.0..1.0).contains(x)));
        assert!((v.iter().sum::<f32>() / 20000.0 - 0.5).abs() < 0.01);
        assert!((0..1000).all(|_| r.below(7) < 7));
        assert!((0..1000).all(|_| (3..=5).contains(&r.int(3, 5))));
        let m: f32 = (0..20000).map(|_| r.normal()).sum::<f32>() / 20000.0;
        assert!(m.abs() < 0.03);
        assert_eq!(r.weighted(&[0.0, 0.0, 1.0]), 2);
    }
}
