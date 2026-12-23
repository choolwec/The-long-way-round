//! Vehicles, trees, people and signal heads, built in code. Local axes: x forward, y left, z up.
use crate::mesh::*;
use bytemuck::{Pod, Zeroable};
use lwr_core::*;

/// One placed model.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
pub struct Inst {
    pub pos: [f32; 3],
    /// Uniform size, or length only when `STRETCH` is set.
    pub scale: f32,
    pub dir: [f32; 2],
    pub pitch: f32,
    pub flags: u32,
    pub col: [u8; 4],
}
pub const BRAKE: u32 = 1;
pub const LEFT: u32 = 2;
pub const RIGHT: u32 = 4;
pub const LIGHTS: u32 = 8;
pub const SIREN: u32 = 16;
pub const STRETCH: u32 = 32;
pub const SWAY: u32 = 64;
/// Signal colour in bits 8 and 9: 1 red, 2 amber, 3 green.
pub const SIGNAL_SHIFT: u32 = 8;
/// Drawn brighter, for the selected vehicle.
pub const PICKED: u32 = 128;
/// Size along each axis: `scale` is along x, and `pitch` holds y and z as two half floats. For props.
pub const SPAN: u32 = 1024;

/// Models by number, near and far versions.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[repr(u8)]
pub enum Model {
    Hatch,
    Saloon,
    Pickup,
    Suv,
    Van,
    Minibus,
    Lorry,
    Tanker,
    Motorbike,
    Bus,
    Ambulance,
    Recovery,
    Acacia,
    Broadleaf,
    Palm,
    Person,
    SignalHead,
    Shelter,
    Cone,
    Pin,
    Boat,
    Canoe,
    Bird,
    Cow,
    Ball,
    Puff,
}
impl Inst {
    /// A prop with its own size along each axis.
    pub fn sized(pos: Vec3, dir: Vec2, size: Vec3, col: [u8; 4]) -> Self {
        Self { pos: pos.to_array(), scale: size.x, dir: dir.to_array(), pitch: f32::from_bits(half(size.y) | half(size.z) << 16), flags: SPAN, col }
    }
    /// Its size along each axis.
    pub fn size(&self) -> Vec3 {
        let whole = |x: u32| f32::from_bits(((x >> 10 & 31) + 112) << 23 | (x & 0x3ff) << 13);
        match self.flags {
            f if f & SPAN != 0 => vec3(self.scale, whole(self.pitch.to_bits()), whole(self.pitch.to_bits() >> 16)),
            f if f & STRETCH != 0 => vec3(self.scale, 1.0, 1.0),
            _ => Vec3::splat(self.scale),
        }
    }
}
/// Half float of a size between 0.001 and 1,000.
fn half(x: f32) -> u32 {
    let b = x.clamp(0.001, 1000.0).to_bits();
    (((b >> 23) - 112) << 10) | (b >> 13 & 0x3ff)
}
impl Model {
    pub const COUNT: usize = 26;
    pub const ALL: [Self; Self::COUNT] = [Self::Hatch, Self::Saloon, Self::Pickup, Self::Suv, Self::Van, Self::Minibus, Self::Lorry, Self::Tanker, Self::Motorbike, Self::Bus, Self::Ambulance, Self::Recovery, Self::Acacia, Self::Broadleaf, Self::Palm, Self::Person, Self::SignalHead, Self::Shelter, Self::Cone, Self::Pin, Self::Boat, Self::Canoe, Self::Bird, Self::Cow, Self::Ball, Self::Puff];
    pub fn of(class: VehClass, seed: u64) -> Self {
        let r = hash2(seed, 0xb0d) % 100;
        match class {
            VehClass::Car => [Self::Hatch, Self::Saloon, Self::Suv, Self::Pickup][(r > 38) as usize + (r > 64) as usize + (r > 86) as usize],
            VehClass::Taxi => Self::Saloon,
            VehClass::Van => Self::Van,
            VehClass::Minibus => Self::Minibus,
            VehClass::Lorry => if class.tanker(seed) { Self::Tanker } else { Self::Lorry },
            VehClass::Motorbike => Self::Motorbike,
            VehClass::Bus => Self::Bus,
            VehClass::Emergency => Self::Ambulance,
            VehClass::Recovery => Self::Recovery,
        }
    }
    /// Length the model was drawn at.
    pub fn length(self) -> f32 {
        match self {
            Self::Van | Self::Minibus => 5.5,
            Self::Lorry | Self::Tanker => 11.5,
            Self::Motorbike => 2.2,
            Self::Bus => 11.8,
            Self::Ambulance => 6.0,
            Self::Recovery => 7.2,
            _ => 4.4,
        }
    }
}

const PAINT: [u8; 4] = [255, 255, 255, 255];
const GLASS: [u8; 4] = [26, 34, 40, 255];
const DARK: [u8; 4] = [30, 31, 33, 255];

/// Body panel: a side outline from back to front, with half-width at each point, closed down to `floor`.
fn shell(m: &mut Mesh, pts: &[(f32, f32, f32)], floor: (f32, f32), mat: Mat, c: [u8; 4]) {
    for w in pts.windows(2) {
        let ((x0, z0, w0), (x1, z1, w1)) = (w[0], w[1]);
        m.quad([vec3(x0, -w0, z0), vec3(x1, -w1, z1), vec3(x1, w1, z1), vec3(x0, w0, z0)], mat, c);
        if (x1 - x0).abs() > 0.02 {
            m.quad([vec3(x1, w1, z1), vec3(x1, floor.1, floor.0), vec3(x0, floor.1, floor.0), vec3(x0, w0, z0)], mat, c);
            m.quad([vec3(x0, -w0, z0), vec3(x0, -floor.1, floor.0), vec3(x1, -floor.1, floor.0), vec3(x1, -w1, z1)], mat, c);
        }
    }
}
fn plate(m: &mut Mesh, x: f32, y: (f32, f32), z: (f32, f32), forward: bool, mat: Mat, c: [u8; 4]) {
    let p = [vec3(x, y.0, z.0), vec3(x, y.1, z.0), vec3(x, y.1, z.1), vec3(x, y.0, z.1)];
    if forward { m.quad(p, mat, c) } else { m.quad([p[1], p[0], p[3], p[2]], mat, c) }
}
/// Lamps at both ends of a body with half-width `w`.
fn lamps(m: &mut Mesh, front: f32, back: f32, w: f32, zf: f32, zb: f32, size: f32) {
    for s in [1.0f32, -1.0] {
        let y = |a: f32, b: f32| if s > 0.0 { (a, b) } else { (-b, -a) };
        plate(m, front + 0.012, y(w - size * 1.5, w - 0.1), (zf - size * 0.35, zf + size * 0.35), true, Mat::HeadLamp, [255, 246, 224, 255]);
        plate(m, back - 0.012, y(w - size * 1.0, w - 0.05), (zb - size * 0.4, zb + size * 0.4), false, Mat::TailLamp, [168, 18, 16, 255]);
        let i = if s > 0.0 { Mat::IndicatorLeft } else { Mat::IndicatorRight };
        plate(m, front + 0.014, y(w - 0.12, w - 0.01), (zf - size * 0.3, zf + size * 0.3), true, i, [230, 130, 20, 255]);
        plate(m, back - 0.014, y(w - size * 1.45, w - size * 1.05), (zb - size * 0.3, zb + size * 0.3), false, i, [230, 130, 20, 255]);
    }
}
fn wheels(m: &mut Mesh, xs: &[f32], y: f32, r: f32, half: f32, sides: usize) {
    for x in xs {
        for s in [1.0, -1.0] {
            m.wheel(vec3(*x, y * s, r), r, half, sides);
        }
    }
}

fn car(kind: Model, near: bool) -> Mesh {
    let mut m = Mesh::default();
    let w = if kind == Model::Suv || kind == Model::Pickup { 0.93 } else { 0.88 };
    let lift = match kind {
        Model::Suv => 0.2,
        Model::Pickup => 0.18,
        _ => 0.0,
    };
    let z = |v: f32| v + lift;
    let (body, cabin): (Vec<(f32, f32, f32)>, Vec<(f32, f32, f32)>) = match kind {
        Model::Hatch => (
            vec![(-2.1, z(0.34), 0.78), (-2.15, z(0.62), w - 0.03), (-2.05, z(0.95), w - 0.05), (0.95, z(0.93), w), (1.8, z(0.8), w - 0.05), (2.13, z(0.66), 0.78), (2.2, z(0.34), 0.72)],
            vec![(-2.0, z(0.95), 0.8), (-1.6, z(1.42), 0.66), (0.05, z(1.46), 0.68), (1.0, z(0.93), 0.8)],
        ),
        Model::Suv => (
            vec![(-2.15, z(0.3), 0.82), (-2.2, z(0.65), w - 0.02), (-2.15, z(1.0), w - 0.03), (0.95, z(1.0), w), (1.95, z(0.92), w - 0.04), (2.18, z(0.75), 0.84), (2.2, z(0.3), 0.8)],
            vec![(-2.1, z(1.0), 0.86), (-1.85, z(1.52), 0.74), (0.2, z(1.55), 0.75), (1.0, z(1.0), 0.86)],
        ),
        Model::Pickup => (
            vec![(-2.2, z(0.34), 0.86), (-2.2, z(0.95), w - 0.02), (-0.72, z(0.95), w), (1.0, z(0.95), w), (1.95, z(0.86), w - 0.04), (2.18, z(0.7), 0.84), (2.2, z(0.32), 0.8)],
            vec![(-0.78, z(0.95), 0.86), (-0.62, z(1.45), 0.72), (0.35, z(1.48), 0.73), (1.05, z(0.95), 0.86)],
        ),
        _ => (
            vec![(-2.16, z(0.34), 0.78), (-2.2, z(0.68), w - 0.04), (-2.1, z(0.92), w - 0.06), (-1.35, z(0.96), w - 0.01), (0.95, z(0.92), w), (1.85, z(0.78), w - 0.05), (2.15, z(0.64), 0.78), (2.2, z(0.34), 0.72)],
            vec![(-1.7, z(0.95), 0.8), (-1.0, z(1.4), 0.66), (0.15, z(1.42), 0.68), (1.08, z(0.92), 0.8)],
        ),
    };
    let floor = (0.24 + lift, w - 0.06);
    shell(&mut m, &body, floor, Mat::Body, PAINT);
    shell(&mut m, &cabin, (cabin[0].1 - 0.02, 0.8), Mat::Glass, GLASS);
    // Painted roof and pillars.
    let (a, b) = (cabin[1], cabin[2]);
    m.quad([vec3(a.0, -a.2, a.1 + 0.012), vec3(b.0, -b.2, b.1 + 0.012), vec3(b.0, b.2, b.1 + 0.012), vec3(a.0, a.2, a.1 + 0.012)], Mat::Body, PAINT);
    if near {
        for s in [1.0f32, -1.0] {
            for x in [a.0 + 0.02, (a.0 + b.0) * 0.5 + 0.1, b.0 - 0.02] {
                let top = vec3(x, (a.2 + 0.015) * s, a.1);
                let low = vec3(x + if x > 0.0 { 0.12 } else { -0.08 }, 0.815 * s, cabin[0].1);
                let t = vec3(0.045, 0.0, 0.0);
                let q = [low - t, low + t, top + t, top - t];
                if s < 0.0 { m.quad(q, Mat::Body, PAINT) } else { m.quad([q[1], q[0], q[3], q[2]], Mat::Body, PAINT) }
            }
            // Door mirrors.
            m.block(vec3(0.72, (w + 0.08) * s, z(0.92)), Vec2::X, vec3(0.06, 0.09, 0.07), Mat::Body, PAINT);
        }
        plate(&mut m, 2.205, (-0.42, 0.42), (z(0.42), z(0.58)), true, Mat::Matte, DARK);
        plate(&mut m, 2.21, (-0.26, 0.26), (z(0.3), z(0.4)), true, Mat::Matte, rgb(0xe9e7df));
        plate(&mut m, -2.21, (-0.26, 0.26), (z(0.5), z(0.61)), false, Mat::Matte, rgb(0xe8c53a));
    }
    if kind == Model::Pickup {
        m.quad([vec3(-2.1, -0.78, z(0.96)), vec3(-0.86, -0.78, z(0.96)), vec3(-0.86, 0.78, z(0.96)), vec3(-2.1, 0.78, z(0.96))], Mat::Matte, DARK);
    }
    lamps(&mut m, 2.17, -2.2, w, z(0.66), z(0.74), 0.24);
    wheels(&mut m, &[-1.32, 1.36], w - 0.09, if lift > 0.0 { 0.37 } else { 0.31 }, 0.11, if near { 12 } else { 6 });
    m
}
fn boxy(len: f32, w: f32, h: f32, near: bool, stripe: Option<[u8; 4]>) -> Mesh {
    let mut m = Mesh::default();
    let l = len * 0.5;
    let nose = 0.55;
    shell(&mut m, &[(-l, 0.35, w - 0.03), (-l, h - 0.12, w - 0.08), (-l + 0.1, h, w - 0.14), (l - 1.5, h, w - 0.14), (l - nose, 1.15, w - 0.04), (l - 0.08, 0.95, w - 0.08), (l, 0.35, w - 0.1)], (0.3, w), Mat::Body, PAINT);
    // Windscreen and side glass.
    let (x0, x1) = (l - 1.45, l - nose - 0.05);
    m.quad([vec3(x1 + 0.03, -w + 0.15, 1.22), vec3(x1 + 0.03, w - 0.15, 1.22), vec3(x0 + 0.05, w - 0.22, h - 0.08), vec3(x0 + 0.05, -w + 0.22, h - 0.08)], Mat::Glass, GLASS);
    let y = |z: f32| w - 0.02 - (z - 0.9).max(0.0) * 0.045;
    let ends = if stripe.is_some() { -l + 0.25 } else { l - 2.4 };
    for s in [1.0f32, -1.0] {
        let q = [vec3(ends, y(1.25) * s, 1.25), vec3(l - 1.35, y(1.25) * s, 1.25), vec3(l - 1.7, y(h - 0.3) * s, h - 0.3), vec3(ends, y(h - 0.3) * s, h - 0.3)];
        if s < 0.0 { m.quad(q, Mat::Glass, GLASS) } else { m.quad([q[1], q[0], q[3], q[2]], Mat::Glass, GLASS) }
        if let Some(c) = stripe {
            let q = [vec3(-l + 0.05, (w + 0.012) * s, 0.72), vec3(l - 0.3, (w + 0.012) * s, 0.72), vec3(l - 0.3, (w + 0.012) * s, 0.94), vec3(-l + 0.05, (w + 0.012) * s, 0.94)];
            if s < 0.0 { m.quad(q, Mat::Matte, c) } else { m.quad([q[1], q[0], q[3], q[2]], Mat::Matte, c) }
        }
        if near {
            m.block(vec3(l - 1.1, (w + 0.1) * s, 1.2), Vec2::X, vec3(0.05, 0.09, 0.14), Mat::Matte, DARK);
        }
    }
    plate(&mut m, -l - 0.01, (-w + 0.2, w - 0.2), (1.25, h - 0.3), false, Mat::Glass, GLASS);
    if near {
        plate(&mut m, l + 0.01, (-0.5, 0.5), (0.45, 0.62), true, Mat::Matte, DARK);
        plate(&mut m, -l - 0.012, (-0.26, 0.26), (0.5, 0.61), false, Mat::Matte, rgb(0xe8c53a));
    }
    lamps(&mut m, l, -l, w - 0.05, 0.72, 0.9, 0.26);
    wheels(&mut m, &[-l + 1.05, l - 1.05], w - 0.1, 0.34, 0.12, if near { 12 } else { 6 });
    m
}
fn lorry(tank: bool, near: bool) -> Mesh {
    let mut m = Mesh::default();
    let l = 5.75;
    let w = 1.22;
    let sides = if near { 12 } else { 6 };
    // Cab.
    shell(&mut m, &[(3.75, 0.6, w - 0.05), (3.75, 2.75, w - 0.12), (4.0, 2.95, w - 0.16), (5.1, 2.9, w - 0.16), (l - 0.12, 1.75, w - 0.03), (l, 1.5, w - 0.02), (l, 0.5, w - 0.05)], (0.5, w), Mat::Body, PAINT);
    m.quad([vec3(l - 0.09, -w + 0.12, 1.8), vec3(l - 0.09, w - 0.12, 1.8), vec3(5.14, w - 0.24, 2.76), vec3(5.14, -w + 0.24, 2.76)], Mat::Glass, GLASS);
    for s in [1.0f32, -1.0] {
        let q = [vec3(4.3, (w - 0.015) * s, 1.75), vec3(5.4, (w - 0.015) * s, 1.75), vec3(5.1, (w - 0.1) * s, 2.6), vec3(4.3, (w - 0.1) * s, 2.6)];
        if s < 0.0 { m.quad(q, Mat::Glass, GLASS) } else { m.quad([q[1], q[0], q[3], q[2]], Mat::Glass, GLASS) }
        if near {
            m.block(vec3(5.5, (w + 0.14) * s, 1.8), Vec2::X, vec3(0.05, 0.12, 0.28), Mat::Matte, DARK);
        }
    }
    m.block(vec3(-0.9, 0.0, 0.72), Vec2::X, vec3(4.8, 0.45, 0.14), Mat::Matte, DARK);
    if tank {
        let (r, z) = (1.12, 2.15);
        let k = if near { 14 } else { 8 };
        let p = |i: usize, x: f32, q: f32| {
            let a = i as f32 / k as f32 * std::f32::consts::TAU;
            vec3(x, a.cos() * r * q, z + a.sin() * r * 0.92 * q)
        };
        for i in 0..k {
            m.quad([p(i, -l + 0.2, 1.0), p(i, 3.4, 1.0), p(i + 1, 3.4, 1.0), p(i + 1, -l + 0.2, 1.0)].map(|v| v), Mat::Metal, rgb(0xc9ccce));
            m.tri([p(i + 1, 3.4, 1.0), p(i, 3.4, 1.0), vec3(3.55, 0.0, z)], Mat::Metal, rgb(0xb4b8bb));
            m.tri([p(i, -l + 0.2, 1.0), p(i + 1, -l + 0.2, 1.0), vec3(-l + 0.05, 0.0, z)], Mat::Metal, rgb(0xb4b8bb));
        }
        if near {
            m.block(vec3(-1.0, 0.0, 3.16), Vec2::X, vec3(3.0, 0.2, 0.04), Mat::Matte, DARK);
        }
    } else {
        m.block(vec3(-1.1, 0.0, 1.0), Vec2::X, vec3(4.62, w + 0.02, 1.28), Mat::Matte, rgb(0xd9d6cc));
        if near {
            for s in [1.0f32, -1.0] {
                m.block(vec3(-1.1, (w + 0.02) * s, 1.0), Vec2::X, vec3(4.63, 0.02, 0.09), Mat::Metal, rgb(0x767b80));
                m.block(vec3(-1.1, (w + 0.02) * s, 3.36), Vec2::X, vec3(4.63, 0.02, 0.09), Mat::Metal, rgb(0x767b80));
            }
            m.block(vec3(-1.1, 0.0, 1.7), Vec2::X, vec3(2.2, w + 0.035, 0.42), Mat::Body, PAINT);
        }
    }
    plate(&mut m, l + 0.012, (-0.75, 0.75), (0.75, 1.35), true, Mat::Matte, DARK);
    lamps(&mut m, l, -l + 0.02, w - 0.05, 0.78, 0.86, 0.28);
    wheels(&mut m, if near { &[-4.6, -3.45, -1.0, 4.6] } else { &[-4.2, -1.0, 4.6] }, w - 0.16, 0.5, 0.16, sides);
    m
}
fn bus(near: bool) -> Mesh {
    let mut m = Mesh::default();
    let (l, w, h) = (5.9, 1.25, 3.05);
    shell(&mut m, &[(-l, 0.4, w - 0.04), (-l, h - 0.15, w - 0.08), (-l + 0.15, h, w - 0.18), (l - 0.35, h, w - 0.18), (l - 0.05, h - 0.3, w - 0.08), (l, 1.2, w - 0.04), (l, 0.4, w - 0.05)], (0.35, w), Mat::Body, PAINT);
    m.quad([vec3(l + 0.02, -w + 0.12, 1.15), vec3(l + 0.02, w - 0.12, 1.15), vec3(l - 0.02, w - 0.16, h - 0.42), vec3(l - 0.02, -w + 0.16, h - 0.42)], Mat::Glass, GLASS);
    plate(&mut m, l + 0.012, (-0.8, 0.8), (h - 0.36, h - 0.14), true, Mat::Lamp, rgb(0xffb347));
    for s in [1.0f32, -1.0] {
        let n = if near { 6 } else { 1 };
        for i in 0..n {
            let (a, b) = (-l + 0.35, l - 0.55);
            let step = (b - a) / n as f32;
            let (x0, x1) = (a + step * i as f32, a + step * (i + 1) as f32 - if near { 0.1 } else { 0.0 });
            let y = |z: f32| (w + 0.008 - (z - 1.2) * 0.03) * s;
            let q = [vec3(x0, y(1.3), 1.3), vec3(x1, y(1.3), 1.3), vec3(x1, y(2.5), 2.5), vec3(x0, y(2.5), 2.5)];
            if s < 0.0 { m.quad(q, Mat::Glass, GLASS) } else { m.quad([q[1], q[0], q[3], q[2]], Mat::Glass, GLASS) }
        }
        if near {
            m.block(vec3(l - 0.1, (w + 0.16) * s, 2.0), Vec2::X, vec3(0.06, 0.12, 0.3), Mat::Matte, DARK);
        }
    }
    // Doors on the kerb side.
    for x in [4.6f32, -0.4] {
        m.quad([vec3(x + 0.55, w + 0.02, 0.45), vec3(x - 0.55, w + 0.02, 0.45), vec3(x - 0.55, w - 0.02, 2.55), vec3(x + 0.55, w - 0.02, 2.55)], Mat::Glass, rgb(0x32424c));
    }
    if near {
        m.block(vec3(-2.0, 0.0, h), Vec2::X, vec3(1.6, 0.8, 0.12), Mat::Matte, rgb(0xcfd2d3));
    }
    plate(&mut m, -l - 0.012, (-w + 0.25, w - 0.25), (1.5, 2.6), false, Mat::Glass, GLASS);
    lamps(&mut m, l, -l, w - 0.05, 0.75, 0.95, 0.3);
    wheels(&mut m, &[-3.4, 3.5], w - 0.17, 0.48, 0.15, if near { 12 } else { 6 });
    m
}
fn motorbike(near: bool) -> Mesh {
    let mut m = Mesh::default();
    let k = if near { 12 } else { 6 };
    m.wheel(vec3(-0.68, 0.0, 0.31), 0.31, 0.06, k);
    m.wheel(vec3(0.68, 0.0, 0.31), 0.31, 0.05, k);
    m.taper(vec3(0.0, 0.0, 0.42), Vec2::X, vec3(0.5, 0.13, 0.17), vec2(0.8, 0.7), 0.0, Mat::Body, PAINT);
    m.block(vec3(-0.35, 0.0, 0.74), Vec2::X, vec3(0.36, 0.12, 0.04), Mat::Matte, DARK);
    // Rider.
    m.taper(vec3(-0.12, 0.0, 0.8), Vec2::X, vec3(0.14, 0.21, 0.29), vec2(0.8, 1.05), 0.14, Mat::Matte, rgb(0x4a5a72));
    m.blob(vec3(0.08, 0.0, 1.52), vec3(0.14, 0.13, 0.15), 4, 6, 3, Mat::Body, PAINT);
    for s in [1.0f32, -1.0] {
        m.block(vec3(0.08, 0.17 * s, 0.45), Vec2::X, vec3(0.22, 0.06, 0.2), Mat::Matte, rgb(0x34383f));
        m.block(vec3(0.33, 0.22 * s, 1.06), Vec2::X, vec3(0.24, 0.045, 0.045), Mat::Matte, rgb(0x4a5a72));
    }
    plate(&mut m, 0.74, (-0.09, 0.09), (0.8, 0.96), true, Mat::HeadLamp, [255, 246, 224, 255]);
    plate(&mut m, -0.82, (-0.07, 0.07), (0.66, 0.76), false, Mat::TailLamp, [168, 18, 16, 255]);
    m
}
fn ambulance(near: bool) -> Mesh {
    let mut m = boxy(6.0, 1.03, 2.35, near, Some(rgb(0xc8322b)));
    m.block(vec3(0.7, 0.32, 2.33), Vec2::X, vec3(0.14, 0.3, 0.07), Mat::Siren, rgb(0xd02222));
    m.block(vec3(0.7, -0.32, 2.33), Vec2::X, vec3(0.14, 0.3, 0.07), Mat::Siren, rgb(0x2244d8));
    m
}
fn recovery(near: bool) -> Mesh {
    let mut m = Mesh::default();
    let (l, w) = (3.6, 1.12);
    shell(&mut m, &[(1.5, 0.55, w - 0.05), (1.5, 2.2, w - 0.12), (2.7, 2.25, w - 0.14), (3.3, 1.35, w - 0.03), (l, 1.15, w - 0.05), (l, 0.45, w - 0.06)], (0.45, w), Mat::Body, PAINT);
    m.quad([vec3(3.32, -w + 0.12, 1.4), vec3(3.32, w - 0.12, 1.4), vec3(2.74, w - 0.24, 2.18), vec3(2.74, -w + 0.24, 2.18)], Mat::Glass, GLASS);
    m.block(vec3(-1.05, 0.0, 0.85), Vec2::X, vec3(2.5, w, 0.09), Mat::Metal, rgb(0x8a8e92));
    m.block(vec3(0.6, 0.0, 1.0), Vec2::X, vec3(0.2, 0.3, 0.8), Mat::Matte, rgb(0xd98e1f));
    m.quad([vec3(-3.2, -0.09, 1.9), vec3(0.7, -0.09, 2.5), vec3(0.7, 0.09, 2.5), vec3(-3.2, 0.09, 1.9)], Mat::Matte, rgb(0xd98e1f));
    m.quad([vec3(-3.2, 0.09, 1.86), vec3(0.7, 0.09, 2.3), vec3(0.7, -0.09, 2.3), vec3(-3.2, -0.09, 1.86)], Mat::Matte, rgb(0xb87414));
    m.block(vec3(2.1, 0.0, 2.22), Vec2::X, vec3(0.12, 0.6, 0.07), Mat::Siren, rgb(0xe8930f));
    lamps(&mut m, l, -l, w - 0.05, 0.75, 0.75, 0.26);
    wheels(&mut m, &[-2.2, 2.5], w - 0.12, 0.42, 0.14, if near { 12 } else { 6 });
    m
}

fn acacia(near: bool) -> Mesh {
    // Flat-topped, wide and thin.
    let mut m = Mesh::default();
    let bark = rgb(0x6b5442);
    m.drum(Vec3::ZERO, 0.22, 0.15, 3.6, if near { 6 } else { 3 }, Mat::Bark, bark);
    let green = rgb(0x6f7d3a);
    let tops: &[(f32, f32, f32, f32)] = if near { &[(0.0, 0.0, 5.0, 2.9), (1.9, 0.8, 4.6, 1.9), (-1.6, 1.3, 4.7, 2.0), (-0.6, -1.9, 4.5, 1.9)] } else { &[(0.0, 0.0, 4.9, 3.5)] };
    for (i, (x, y, z, r)) in tops.iter().enumerate() {
        if near && i > 0 {
            let d = vec3(*x, *y, 1.6);
            let n = vec2(-d.y, d.x).normalize() * 0.07;
            let (a, b) = (Vec3::Z * 2.9, vec3(*x, *y, *z));
            m.quad([a - n.extend(0.0), a + n.extend(0.0), b + n.extend(0.0), b - n.extend(0.0)], Mat::Bark, bark);
            m.quad([a + n.extend(0.0), a - n.extend(0.0), b - n.extend(0.0), b + n.extend(0.0)], Mat::Bark, bark);
        }
        m.blob(vec3(*x, *y, *z), vec3(*r, *r, 0.62), if near { 5 } else { 3 }, if near { 9 } else { 6 }, i as u64 + 11, Mat::Leaf, green);
    }
    m
}
fn broadleaf(near: bool) -> Mesh {
    let mut m = Mesh::default();
    m.drum(Vec3::ZERO, 0.26, 0.18, 2.6, if near { 6 } else { 3 }, Mat::Bark, rgb(0x5d4a3c));
    let c = rgb(0x4f6f38);
    if near {
        for (i, (x, y, z, r)) in [(0.0, 0.0, 4.6, 2.1), (1.2, 0.5, 3.8, 1.5), (-1.1, 0.8, 3.9, 1.5), (0.0, -1.3, 3.9, 1.5), (0.3, 0.2, 5.8, 1.4)].into_iter().enumerate() {
            m.blob(vec3(x, y, z), vec3(r, r, r * 0.86), 5, 8, i as u64 + 31, Mat::Leaf, c);
        }
    } else {
        m.blob(vec3(0.0, 0.0, 4.5), vec3(2.5, 2.5, 2.4), 4, 6, 5, Mat::Leaf, c);
    }
    m
}
fn palm(near: bool) -> Mesh {
    let mut m = Mesh::default();
    m.drum(Vec3::ZERO, 0.2, 0.13, 7.0, if near { 6 } else { 3 }, Mat::Bark, rgb(0x85705a));
    let c = rgb(0x5f7f35);
    let n = if near { 11 } else { 6 };
    for i in 0..n {
        let a = i as f32 / n as f32 * std::f32::consts::TAU + 0.3 * (i % 2) as f32;
        let d = vec2(a.cos(), a.sin());
        let s = vec2(-d.y, d.x);
        let up = if i % 2 == 0 { 0.7 } else { 0.25 };
        let p = |t: f32| (d * t * 2.7).extend(7.0 + up * (t * 2.2).sin() * 1.3 - t * t * 1.7);
        for (t0, t1, w0, w1) in [(0.0, 0.45, 0.06, 0.34), (0.45, 1.0, 0.34, 0.03)] {
            let (a, b) = (p(t0), p(t1));
            for k in [1.0f32, -1.0] {
                // Each frond is folded along its spine, seen from both sides.
                let e = |w: f32| (s * w * k).extend(-w * 0.45);
                let q = [a, b, b + e(w1), a + e(w0)];
                m.quad(q, Mat::Leaf, shade(c, 0.9 + 0.1 * k));
                m.quad([q[3], q[2], q[1], q[0]], Mat::Leaf, shade(c, 0.7));
            }
        }
    }
    m
}
fn person(near: bool) -> Mesh {
    let mut m = Mesh::default();
    let skin = rgb(0x6a4631);
    m.taper(vec3(0.0, 0.0, 0.8), Vec2::X, vec3(0.12, 0.2, 0.31), vec2(0.9, 1.05), 0.0, Mat::Body, PAINT);
    if near {
        for s in [1.0f32, -1.0] {
            m.block(vec3(0.07 * s, 0.09 * s, 0.0), Vec2::X, vec3(0.08, 0.075, 0.41), Mat::Matte, rgb(0x2f3440));
            m.block(vec3(-0.05 * s, 0.26 * s, 0.82), Vec2::X, vec3(0.05, 0.045, 0.28), Mat::Matte, skin);
        }
    } else {
        m.block(Vec3::ZERO, Vec2::X, vec3(0.09, 0.14, 0.41), Mat::Matte, rgb(0x2f3440));
    }
    m.blob(vec3(0.0, 0.0, 1.62), vec3(0.11, 0.1, 0.13), if near { 4 } else { 3 }, if near { 6 } else { 4 }, 2, Mat::Matte, skin);
    m
}
fn signal() -> Mesh {
    // Faces drivers coming along +x, so the lamps look back along -x.
    let mut m = Mesh::default();
    m.drum(Vec3::ZERO, 0.07, 0.06, 3.0, 5, Mat::Metal, rgb(0x5a6066));
    m.block(vec3(0.0, 0.0, 2.75), Vec2::X, vec3(0.12, 0.2, 0.52), Mat::Matte, rgb(0x1c1e20));
    for (i, c) in [[1u8, 0, 0, 255], [2, 0, 0, 255], [3, 0, 0, 255]].into_iter().enumerate() {
        let z = 3.55 - i as f32 * 0.32;
        let n = 8;
        let p = |k: usize| {
            let a = k as f32 / n as f32 * std::f32::consts::TAU;
            vec3(-0.135, a.cos() * 0.12, z + a.sin() * 0.12)
        };
        for k in 0..n {
            m.tri([p(k + 1), p(k), vec3(-0.135, 0.0, z)], Mat::Signal, c);
        }
        m.quad([vec3(-0.3, -0.13, z + 0.13), vec3(-0.12, -0.13, z + 0.15), vec3(-0.12, 0.13, z + 0.15), vec3(-0.3, 0.13, z + 0.13)], Mat::Matte, rgb(0x1c1e20));
    }
    m
}
fn shelter() -> Mesh {
    // Open towards +y, the road; x runs along the kerb.
    let mut m = Mesh::default();
    let grey = rgb(0x59626a);
    for x in [-1.9f32, 1.9] {
        for y in [-0.6f32, 0.55] {
            m.block(vec3(x, y, 0.0), Vec2::X, vec3(0.05, 0.05, 1.2), Mat::Metal, grey);
        }
    }
    m.block(vec3(0.0, 0.05, 2.4), Vec2::X, vec3(2.15, 0.9, 0.05), Mat::Body, PAINT);
    m.block(vec3(0.0, -0.62, 0.35), Vec2::X, vec3(1.85, 0.02, 0.9), Mat::Glass, rgb(0x5f7f8d));
    m.block(vec3(0.0, -0.35, 0.42), Vec2::X, vec3(1.4, 0.18, 0.04), Mat::Matte, rgb(0x8a6a48));
    m.drum(vec3(2.6, 0.6, 0.0), 0.04, 0.04, 2.7, 5, Mat::Metal, grey);
    m.block(vec3(2.6, 0.6, 2.2), Vec2::X, vec3(0.25, 0.03, 0.25), Mat::Body, PAINT);
    m
}
fn cone() -> Mesh {
    let mut m = Mesh::default();
    m.block(Vec3::ZERO, Vec2::X, vec3(0.2, 0.2, 0.02), Mat::Matte, rgb(0x2a2a2a));
    m.drum(Vec3::Z * 0.04, 0.15, 0.1, 0.25, 7, Mat::Matte, rgb(0xe8591f));
    m.drum(Vec3::Z * 0.29, 0.1, 0.07, 0.16, 7, Mat::Matte, rgb(0xf4f2ec));
    m.drum(Vec3::Z * 0.45, 0.07, 0.03, 0.25, 7, Mat::Matte, rgb(0xe8591f));
    m
}
fn pin() -> Mesh {
    let mut m = Mesh::default();
    let mut c = Mesh::default();
    c.drum(Vec3::ZERO, 0.02, 0.75, 1.4, 8, Mat::Body, PAINT);
    m.append(&c);
    m.blob(Vec3::Z * 1.75, vec3(0.78, 0.78, 0.6), 4, 8, 4, Mat::Body, PAINT);
    m
}

/// A lake ferry with a canopy.
fn boat(near: bool) -> Mesh {
    let mut m = Mesh::default();
    shell(&mut m, &[(-5.0, 0.95, 1.5), (-1.0, 0.95, 1.75), (3.0, 1.05, 1.5), (5.6, 1.35, 0.15)], (-0.2, 1.1), Mat::Body, PAINT);
    m.block(vec3(-1.2, 0.0, 2.7), Vec2::X, vec3(3.0, 1.6, 0.06), Mat::Matte, rgb(0xf0ece0));
    for s in [1.0f32, -1.0] {
        for x in [-4.0f32, -1.2, 1.6] {
            m.block(vec3(x, 1.4 * s, 0.9), Vec2::X, vec3(0.05, 0.05, 0.95), Mat::Metal, rgb(0xb8bcc0));
        }
        if near {
            m.block(vec3(-1.2, 0.8 * s, 0.95), Vec2::X, vec3(2.6, 0.25, 0.12), Mat::Matte, rgb(0x8a6a48));
        }
    }
    m.block(vec3(-4.6, 0.0, 0.9), Vec2::X, vec3(0.35, 0.3, 0.35), Mat::Matte, DARK);
    m
}
/// A dugout with somebody fishing.
fn canoe(near: bool) -> Mesh {
    let mut m = Mesh::default();
    shell(&mut m, &[(-3.0, 0.5, 0.05), (-1.6, 0.36, 0.42), (1.6, 0.36, 0.42), (3.0, 0.52, 0.05)], (-0.1, 0.3), Mat::Matte, rgb(0x6a4a30));
    m.taper(vec3(-0.8, 0.0, 0.35), Vec2::X, vec3(0.14, 0.2, 0.32), vec2(0.9, 1.05), 0.0, Mat::Body, PAINT);
    m.blob(vec3(-0.8, 0.0, 1.16), vec3(0.11, 0.1, 0.13), 4, if near { 6 } else { 4 }, 2, Mat::Matte, rgb(0x6a4631));
    m.quad([vec3(-0.7, 0.1, 0.8), vec3(-0.7, 0.14, 0.8), vec3(1.9, 0.9, 1.7), vec3(1.9, 0.87, 1.7)], Mat::Matte, rgb(0x8a7a50));
    m.quad([vec3(1.9, 0.87, 1.7), vec3(1.9, 0.9, 1.7), vec3(-0.7, 0.14, 0.8), vec3(-0.7, 0.1, 0.8)], Mat::Matte, rgb(0x8a7a50));
    m
}
fn bird() -> Mesh {
    let mut m = Mesh::default();
    let c = rgb(0xf2f0ea);
    for s in [1.0f32, -1.0] {
        let q = [vec3(0.12, 0.0, 0.0), vec3(-0.18, 0.0, 0.0), vec3(-0.3, 0.75 * s, 0.22), vec3(-0.08, 0.8 * s, 0.24)];
        m.quad(q, Mat::Matte, c);
        m.quad([q[3], q[2], q[1], q[0]], Mat::Matte, c);
    }
    m.block(vec3(0.0, 0.0, -0.05), Vec2::X, vec3(0.32, 0.07, 0.06), Mat::Matte, c);
    m
}
fn cow(near: bool) -> Mesh {
    let mut m = Mesh::default();
    m.block(vec3(0.0, 0.0, 0.62), Vec2::X, vec3(0.75, 0.27, 0.32), Mat::Body, PAINT);
    m.block(vec3(0.95, 0.0, 0.95), Vec2::X, vec3(0.24, 0.13, 0.15), Mat::Body, PAINT);
    if near {
        for (x, y) in [(0.6f32, 0.18f32), (0.6, -0.18), (-0.6, 0.18), (-0.6, -0.18)] {
            m.block(vec3(x, y, 0.0), Vec2::X, vec3(0.07, 0.06, 0.32), Mat::Body, PAINT);
        }
        for s in [1.0f32, -1.0] {
            m.block(vec3(0.85, 0.22 * s, 1.22), Vec2::X, vec3(0.04, 0.14, 0.04), Mat::Matte, rgb(0xe8e0cc));
        }
    }
    m
}
fn ball() -> Mesh {
    let mut m = Mesh::default();
    m.blob(Vec3::Z * 0.16, Vec3::splat(0.17), 4, 7, 1, Mat::Matte, rgb(0xf6f4ee));
    m
}
fn puff(near: bool) -> Mesh {
    let mut m = Mesh::default();
    m.blob(Vec3::ZERO, vec3(1.0, 1.0, 0.8), if near { 5 } else { 3 }, if near { 9 } else { 6 }, 23, Mat::Matte, rgb(0xd8d6d2));
    m
}

/// Near and far mesh of every model, in `Model` order.
pub fn all() -> Vec<[Mesh; 2]> {
    Model::ALL
        .iter()
        .map(|k| {
            [true, false].map(|near| match k {
                Model::Hatch | Model::Saloon | Model::Pickup | Model::Suv => car(*k, near),
                Model::Van => boxy(5.5, 1.0, 2.15, near, None),
                Model::Minibus => boxy(5.5, 1.0, 2.15, near, Some(rgb(0xeeeee8))),
                Model::Lorry => lorry(false, near),
                Model::Tanker => lorry(true, near),
                Model::Motorbike => motorbike(near),
                Model::Bus => bus(near),
                Model::Ambulance => ambulance(near),
                Model::Recovery => recovery(near),
                Model::Acacia => acacia(near),
                Model::Broadleaf => broadleaf(near),
                Model::Palm => palm(near),
                Model::Person => person(near),
                Model::SignalHead => signal(),
                Model::Shelter => shelter(),
                Model::Cone => cone(),
                Model::Pin => pin(),
                Model::Boat => boat(near),
                Model::Canoe => canoe(near),
                Model::Bird => bird(),
                Model::Cow => cow(near),
                Model::Ball => ball(),
                Model::Puff => puff(near),
            })
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sizes_come_back() {
        for k in [vec3(1.0, 1.0, 1.0), vec3(0.3, 14.0, 0.05), vec3(7.5, 0.9, 120.0)] {
            assert!((Inst::sized(Vec3::ZERO, Vec2::X, k, [0; 4]).size() / k - 1.0).abs().max_element() < 0.002);
        }
    }
}
