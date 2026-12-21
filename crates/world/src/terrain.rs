//! Height map with lake, river and escarpment (C9).
use lwr_core::rng::fbm;
use lwr_core::{Path, Vec2, vec2};
use serde::{Deserialize, Serialize};

/// Half the map width in metres; the map runs from -HALF to HALF on both axes.
pub const HALF: f32 = 3000.0;
pub const STEP: f32 = 12.0;
pub const N: usize = (2.0 * HALF / STEP) as usize + 1;
pub const WATER_LEVEL: f32 = 0.0;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct TerrainSpec {
    pub lake_centre: [f32; 2],
    pub lake_radius: [f32; 2],
    pub river: Vec<[f32; 2]>,
    pub river_width: f32,
    /// The high ground lies on the far side of this line, left of its direction.
    pub escarpment: Vec<[f32; 2]>,
    pub escarpment_height: f32,
}

#[derive(Clone, Debug)]
pub struct Terrain {
    pub seed: u64,
    pub spec: TerrainSpec,
    h: Vec<f32>,
    river: Path,
}

fn smooth(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

impl Terrain {
    pub fn generate(spec: &TerrainSpec, seed: u64) -> Self {
        let curve = |p: &[[f32; 2]]| {
            // Catmull-Rom through the authored points.
            let q: Vec<Vec2> = p.iter().map(|a| Vec2::from(*a)).collect();
            let mut out = Vec::new();
            for i in 0..q.len() - 1 {
                let (a, b, c, d) = (q[i.max(1) - 1], q[i], q[i + 1], q[(i + 2).min(q.len() - 1)]);
                for k in 0..12 {
                    let t = k as f32 / 12.0;
                    out.push(0.5 * (2.0 * b + (c - a) * t + (2.0 * a - 5.0 * b + 4.0 * c - d) * t * t + (3.0 * b - a - 3.0 * c + d) * t * t * t));
                }
            }
            out.push(*q.last().unwrap());
            Path::flat(out)
        };
        let river = curve(&spec.river);
        let scarp = curve(&spec.escarpment);
        let mut h = vec![0.0; N * N];
        for y in 0..N {
            for x in 0..N {
                let p = vec2(x as f32 * STEP - HALF, y as f32 * STEP - HALF);
                let mut z = 14.0 + 9.0 * fbm(seed, p.x / 1500.0, p.y / 1500.0, 3) + 1.2 * fbm(seed + 1, p.x / 220.0, p.y / 220.0, 3);
                let (s, d) = scarp.nearest(p);
                let side = lwr_core::geom::cross(scarp.dir(s), p - scarp.pos(s)).signum() * d;
                let rough = 60.0 * fbm(seed + 2, p.x / 420.0, p.y / 420.0, 4);
                z += spec.escarpment_height * smooth(-120.0, 420.0, side + rough) * (1.0 + 0.25 * fbm(seed + 3, p.x / 500.0, p.y / 500.0, 4));
                let e = ((p - Vec2::from(spec.lake_centre)) / Vec2::from(spec.lake_radius)).length() + 0.12 * fbm(seed + 4, p.x / 500.0, p.y / 500.0, 4);
                let lake = 1.0 - smooth(0.86, 1.28, e);
                z = z * (1.0 - lake) - 9.0 * lake;
                let (_, rd) = river.nearest(p);
                let rd = rd + 8.0 * fbm(seed + 5, p.x / 160.0, p.y / 160.0, 2);
                let w = spec.river_width * 0.5;
                let bank = smooth(w * 0.6, w + 85.0, rd);
                z = z.min(-3.5 + (z + 3.5) * bank);
                h[y * N + x] = z;
            }
        }
        Self { seed, spec: spec.clone(), h, river }
    }
    pub fn flat() -> Self {
        let spec = TerrainSpec { lake_centre: [0.0; 2], lake_radius: [1.0; 2], river: vec![[9e4, 0.0], [9e4, 1.0]], river_width: 1.0, escarpment: vec![[0.0, 0.0], [1.0, 0.0]], escarpment_height: 0.0 };
        Self { seed: 0, spec, h: vec![5.0; N * N], river: Path::flat([vec2(9e4, 0.0), vec2(9e4, 1.0)]) }
    }
    pub fn sample(&self, x: usize, y: usize) -> f32 {
        self.h[y.min(N - 1) * N + x.min(N - 1)]
    }
    pub fn height(&self, p: Vec2) -> f32 {
        let q = ((p + Vec2::splat(HALF)) / STEP).clamp(Vec2::ZERO, Vec2::splat((N - 1) as f32 - 0.001));
        let (x, y) = (q.x as usize, q.y as usize);
        let f = q - vec2(x as f32, y as f32);
        let a = self.sample(x, y) + (self.sample(x + 1, y) - self.sample(x, y)) * f.x;
        let b = self.sample(x, y + 1) + (self.sample(x + 1, y + 1) - self.sample(x, y + 1)) * f.x;
        a + (b - a) * f.y
    }
    /// Height a road lies at: ground, but never below just above the water.
    pub fn road_height(&self, p: Vec2) -> f32 {
        let s = 14.0;
        let m = (self.height(p) * 2.0 + self.height(p + vec2(s, 0.0)) + self.height(p - vec2(s, 0.0)) + self.height(p + vec2(0.0, s)) + self.height(p - vec2(0.0, s))) / 6.0;
        m.max(WATER_LEVEL + 1.6)
    }
    pub fn is_water(&self, p: Vec2) -> bool {
        self.height(p) < WATER_LEVEL + 0.1
    }
    pub fn slope(&self, p: Vec2) -> f32 {
        let e = STEP;
        let dx = self.height(p + vec2(e, 0.0)) - self.height(p - vec2(e, 0.0));
        let dy = self.height(p + vec2(0.0, e)) - self.height(p - vec2(0.0, e));
        vec2(dx, dy).length() / (2.0 * e)
    }
    pub fn in_bounds(p: Vec2) -> bool {
        p.x.abs() <= HALF && p.y.abs() <= HALF
    }
    pub fn river(&self) -> &Path {
        &self.river
    }
}
