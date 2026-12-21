//! Vertex formats and a small mesh builder. Everything in the game is drawn from meshes made here.
use bytemuck::{Pod, Zeroable};
use lwr_core::*;

/// What a surface is made of. The numbers are shared with `scene.wgsl`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Mat {
    Asphalt = 0,
    Paving = 1,
    Paint = 2,
    Grass = 3,
    Concrete = 4,
    Dirt = 5,
    Metal = 6,
    Glass = 7,
    /// Glows at night.
    Lamp = 8,
    Leaf = 9,
    /// Takes the colour of the instance.
    Body = 10,
    Matte = 11,
    HeadLamp = 12,
    TailLamp = 13,
    IndicatorLeft = 14,
    IndicatorRight = 15,
    Bark = 16,
    /// Red, amber or green, lit when it matches the instance flags.
    Signal = 17,
    Roof = 18,
    Siren = 19,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
pub struct Vert {
    pub pos: [f32; 3],
    /// Normal, then material in w.
    pub nrm: [i8; 4],
    pub col: [u8; 4],
    /// Along and across, in 1/32 m.
    pub uv: [i16; 2],
}

#[derive(Clone, Debug, Default)]
pub struct Mesh {
    pub v: Vec<Vert>,
    pub i: Vec<u32>,
}

pub fn rgb(h: u32) -> [u8; 4] {
    [(h >> 16) as u8, (h >> 8) as u8, h as u8, 255]
}
pub fn shade(c: [u8; 4], k: f32) -> [u8; 4] {
    let f = |x: u8| (x as f32 * k).clamp(0.0, 255.0) as u8;
    [f(c[0]), f(c[1]), f(c[2]), c[3]]
}

impl Mesh {
    pub fn vert(&mut self, p: Vec3, n: Vec3, m: Mat, c: [u8; 4], uv: Vec2) -> u32 {
        let q = |x: f32| (x * 127.0).round().clamp(-127.0, 127.0) as i8;
        // Whole patterns repeat every 1,024 m, so long roads can wrap.
        let w = |x: f32| ((x % 1000.0) * 32.0) as i16;
        self.v.push(Vert { pos: p.to_array(), nrm: [q(n.x), q(n.y), q(n.z), m as i8], col: c, uv: [w(uv.x), w(uv.y)] });
        self.v.len() as u32 - 1
    }
    /// Corners anticlockwise seen from the front.
    pub fn quad(&mut self, p: [Vec3; 4], m: Mat, c: [u8; 4]) {
        let n = (p[1] - p[0]).cross(p[3] - p[0]).normalize_or(Vec3::Z);
        let w = p[0].distance(p[1]);
        let h = p[0].distance(p[3]);
        let uv = [vec2(0.0, 0.0), vec2(w, 0.0), vec2(w, h), vec2(0.0, h)];
        let k: Vec<u32> = (0..4).map(|i| self.vert(p[i], n, m, c, uv[i])).collect();
        self.i.extend([k[0], k[1], k[2], k[0], k[2], k[3]]);
    }
    pub fn tri(&mut self, p: [Vec3; 3], m: Mat, c: [u8; 4]) {
        let n = (p[1] - p[0]).cross(p[2] - p[0]).normalize_or(Vec3::Z);
        let k: Vec<u32> = p.iter().map(|x| self.vert(*x, n, m, c, x.truncate())).collect();
        self.i.extend(k);
    }
    /// A box turned to face `dir`. `half` is along, across, up; `base` is the middle of its foot.
    pub fn block(&mut self, base: Vec3, dir: Vec2, half: Vec3, m: Mat, c: [u8; 4]) {
        self.taper(base, dir, half, vec2(1.0, 1.0), 0.0, m, c);
    }
    /// A box whose top is scaled and shifted forward. For cabs, roofs and piers.
    pub fn taper(&mut self, base: Vec3, dir: Vec2, half: Vec3, top: Vec2, shift: f32, m: Mat, c: [u8; 4]) {
        let (f, l) = (dir.extend(0.0), vec3(-dir.y, dir.x, 0.0));
        let at = |x: f32, y: f32, up: bool| {
            let (kx, ky) = if up { (top.x, top.y) } else { (1.0, 1.0) };
            base + f * (x * half.x * kx + if up { shift } else { 0.0 }) + l * (y * half.y * ky) + Vec3::Z * if up { half.z * 2.0 } else { 0.0 }
        };
        let b = [at(-1.0, -1.0, false), at(1.0, -1.0, false), at(1.0, 1.0, false), at(-1.0, 1.0, false)];
        let t = [at(-1.0, -1.0, true), at(1.0, -1.0, true), at(1.0, 1.0, true), at(-1.0, 1.0, true)];
        for i in 0..4 {
            let j = (i + 1) % 4;
            self.quad([b[i], b[j], t[j], t[i]], m, c);
        }
        self.quad(t, m, c);
    }
    /// An upright round post or drum.
    pub fn drum(&mut self, base: Vec3, r0: f32, r1: f32, h: f32, sides: usize, m: Mat, c: [u8; 4]) {
        let p = |i: usize, r: f32, z: f32| {
            let a = i as f32 / sides as f32 * std::f32::consts::TAU;
            base + vec3(a.cos() * r, a.sin() * r, z)
        };
        for i in 0..sides {
            self.quad([p(i, r0, 0.0), p(i + 1, r0, 0.0), p(i + 1, r1, h), p(i, r1, h)], m, c);
            if r1 > 0.02 {
                self.tri([p(i, r1, h), p(i + 1, r1, h), base + Vec3::Z * h], m, c);
            }
        }
    }
    /// A wheel lying across `dir`.
    pub fn wheel(&mut self, centre: Vec3, r: f32, half: f32, sides: usize) {
        let dark = rgb(0x17181a);
        let p = |i: usize, y: f32, k: f32| {
            let a = i as f32 / sides as f32 * std::f32::consts::TAU;
            centre + vec3(a.cos() * r * k, y, a.sin() * r * k)
        };
        for i in 0..sides {
            self.quad([p(i, -half, 1.0), p(i, half, 1.0), p(i + 1, half, 1.0), p(i + 1, -half, 1.0)], Mat::Matte, dark);
            for s in [-1.0f32, 1.0] {
                let (a, b) = if s < 0.0 { (i, i + 1) } else { (i + 1, i) };
                self.tri([p(a, half * s, 1.0), p(b, half * s, 1.0), centre + Vec3::Y * half * s], Mat::Matte, dark);
                self.tri([p(a, half * s * 1.02, 0.55), p(b, half * s * 1.02, 0.55), centre + Vec3::Y * half * s * 1.04], Mat::Metal, rgb(0x8f9499));
            }
        }
    }
    /// Lumpy ball for tree crowns.
    pub fn blob(&mut self, centre: Vec3, r: Vec3, rings: usize, sides: usize, seed: u64, m: Mat, c: [u8; 4]) {
        let bump = |i: usize, j: usize| 0.86 + 0.28 * lwr_core::rng::unit(hash2(seed, (i * 97 + j % sides) as u64));
        let start = self.v.len() as u32;
        for i in 0..=rings {
            let t = i as f32 / rings as f32 * std::f32::consts::PI;
            for j in 0..=sides {
                let a = j as f32 / sides as f32 * std::f32::consts::TAU;
                let d = vec3(t.sin() * a.cos(), t.sin() * a.sin(), t.cos());
                let k = if i == 0 || i == rings { 1.0 } else { bump(i, j) };
                // Darker underneath, as if the crown shades itself.
                let light = 0.55 + 0.45 * (d.z * 0.5 + 0.5);
                self.vert(centre + d * r * k, (d / r).normalize(), m, shade(c, light * (0.92 + 0.16 * bump(j, i) - 0.08)), vec2(0.0, 0.0));
            }
        }
        let w = sides as u32 + 1;
        for i in 0..rings as u32 {
            for j in 0..sides as u32 {
                let a = start + i * w + j;
                self.i.extend([a, a + w, a + w + 1, a, a + w + 1, a + 1]);
            }
        }
    }
    pub fn append(&mut self, o: &Mesh) {
        let base = self.v.len() as u32;
        self.v.extend_from_slice(&o.v);
        self.i.extend(o.i.iter().map(|i| i + base));
    }
}
