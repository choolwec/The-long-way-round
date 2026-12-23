//! Buildings as sets of simple solids whose fronts are painted by the facade shader.
mod centre;
mod homes;
mod landmarks;

use crate::assets::{self, Placed};
use crate::mesh::rgb;
use crate::models::Inst;
use bytemuck::{Pod, Zeroable};
use lwr_core::geom::left_of;
use lwr_core::*;
use lwr_world::{Building, SiteKind};

/// One solid. Local x points at the street, y along it.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
pub struct Part {
    pub pos: [f32; 3],
    pub height: f32,
    pub dir: [f32; 2],
    pub half: [f32; 2],
    pub col: [u8; 4],
    pub col2: [u8; 4],
    /// Facade number; see `facade.wgsl`.
    pub style: u32,
    pub seed: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    Box,
    /// Ridge along y.
    Gable,
    /// Four slopes to a point.
    Hip,
    Drum,
}
pub const SHAPES: usize = 4;

/// Facades 0 to 7 follow the building styles of the world crate.
pub const PLAIN: u32 = 8;
pub const TILES: u32 = 9;
pub const FRAME: u32 = 10;
pub const STANDS: u32 = 11;
pub const PITCH: u32 = 12;
pub const SHEET: u32 = 13;
pub const THATCH: u32 = 14;
pub const PLOT: u32 = 15;

/// Parts drawn from afar, and extra ones for close views.
#[derive(Clone, Default)]
pub struct Parts {
    pub far: [Vec<Part>; SHAPES],
    pub near: [Vec<Part>; SHAPES],
    /// Detailed props.
    pub props: Vec<Placed>,
}

pub(crate) struct Frame<'a> {
    pub out: &'a mut Parts,
    pub o: Vec3,
    pub x: Vec2,
    pub seed: u32,
}
impl Frame<'_> {
    #[allow(clippy::too_many_arguments)]
    pub fn put(&mut self, near: bool, shape: Shape, at: [f32; 3], half: [f32; 2], h: f32, style: u32, col: [u8; 4], col2: [u8; 4]) {
        let y = left_of(self.x);
        let p = self.o + (self.x * at[0] + y * at[1]).extend(at[2]);
        let list = if near { &mut self.out.near } else { &mut self.out.far };
        list[shape as usize].push(Part { pos: p.to_array(), height: h, dir: self.x.to_array(), half, col, col2, style, seed: self.seed });
    }
    /// Places a detailed prop, turned by `turn` from the way the building faces. `size` multiplies its own size.
    /// Returns false when there is no such prop, so that the caller can fall back on solids.
    #[allow(clippy::too_many_arguments, dead_code)]
    pub fn prop(&mut self, always: bool, name: &str, at: [f32; 3], turn: f32, size: Vec3, col: [u8; 4]) -> bool {
        let Some(prop) = assets::prop(name) else { return false };
        let y = left_of(self.x);
        let p = self.o + (self.x * at[0] + y * at[1]).extend(at[2]);
        self.out.props.push(Placed { prop, always, inst: Inst::sized(p, self.x.rotate(Vec2::from_angle(turn)), size, col) });
        true
    }
    pub fn plain(&mut self, near: bool, at: [f32; 3], half: [f32; 2], h: f32, c: u32) {
        self.put(near, Shape::Box, at, half, h, PLAIN, rgb(c), rgb(c));
    }
}

const PLASTER: [u32; 10] = [0xd9cdb8, 0xe3d9c4, 0xcfb79a, 0xd8b38c, 0xb9c4bd, 0xe0c9a8, 0xc9a58a, 0xdfe0d8, 0xc4b0a0, 0xd6c27e];
const ROOFS: [u32; 6] = [0x8e4a35, 0x7a3f30, 0x9a5b40, 0x5d6a63, 0x6e5a4c, 0x4f5f6e];
const SHEETS: [u32; 7] = [0x8f8f8a, 0x9a7a5c, 0x7a5240, 0x6f7f86, 0xa89a84, 0x5f7a6a, 0x8a5f4a];
const SIGNS: [u32; 8] = [0xc8452f, 0x2f7f5a, 0x2c5fa0, 0xd9a32a, 0x7a3f82, 0x1f8c94, 0xb8325a, 0x3d3f45];
const STONE: [u32; 6] = [0xb8b0a4, 0xa8a49c, 0xc6bca8, 0x9c9690, 0xbfae98, 0xaab0b2];
const TOWERS: [u32; 5] = [0x54707f, 0x46606e, 0x5f7a78, 0x6a7f90, 0x4d5a68];

pub fn building(b: &Building, now: f64, out: &mut Parts) {
    let mut r = Rng::new(b.seed ^ 0x5e7);
    // `obb.dir` runs along the street; turn to face it.
    let front = if b.left { -left_of(b.obb.dir) } else { left_of(b.obb.dir) };
    let (w, d) = (b.obb.half.x, b.obb.half.y);
    let h = b.height;
    let mut f = Frame { out, o: b.obb.c.extend(b.ground - 0.4), x: front, seed: b.seed as u32 };
    if b.ready > now {
        // Under construction: a frame that rises, and a crane for tall ones.
        let done = (1.0 - (b.ready - now) / 2.0).clamp(0.15, 0.9) as f32;
        f.put(false, Shape::Box, [0.0, 0.0, 0.4], [d + 1.5, w + 1.5], 0.12, PLAIN, rgb(0xa98058), rgb(0xa98058));
        f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], (h * done).max(3.0), FRAME, rgb(0xb5ada0), rgb(0x8a6a48));
        if !centre::site(&mut f, d, w, h, (h * done).max(3.0)) && h > 14.0 {
            let y = c0(0xe0a21f);
            f.put(false, Shape::Box, [-d - 2.0, 0.0, 0.0], [0.6, 0.6], h + 9.0, SHEET, y, y);
            f.put(false, Shape::Box, [-d - 2.0 + 6.0, 0.0, h + 8.0], [15.0, 0.5], 0.9, SHEET, y, y);
        }
        return;
    }
    if let Some((kind, _)) = &b.site {
        landmarks::site(&mut f, *kind, d, w, h, &mut r);
        return;
    }
    let r = &mut r;
    match b.style {
        4..=6 => centre::build(&mut f, b, d, w, h, r),
        _ => homes::build(&mut f, b, d, w, h, r),
    }
}
fn pick(r: &mut Rng, v: &[u32]) -> [u8; 4] {
    rgb(v[r.below(v.len())])
}
fn c0(h: u32) -> [u8; 4] {
    rgb(h)
}
fn shade_u(c: [u8; 4], k: f32) -> [u8; 4] {
    crate::mesh::shade(c, k)
}
/// A used roof: planters, chairs under an umbrella, washing, or solar panels.
fn roof_deck(f: &mut Frame, x: f32, y: f32, d: f32, w: f32, z: f32, r: &mut Rng) {
    if d < 2.5 || w < 3.0 {
        return;
    }
    let kind = r.below(3);
    if centre::roof(f, [x, y], d, w, z, kind) && kind < 2 {
        return;
    }
    match kind {
        0 => {
            f.put(true, Shape::Box, [x, y, z], [d * 0.8, w * 0.8], 0.06, crate::yards::CROPS, rgb(0x35491f), rgb(0x425a2c));
            f.put(true, Shape::Hip, [x, y, z + 2.0], [1.3, 1.3], 0.6, SHEET, rgb(0xe8e2d4), rgb(0xe8e2d4));
            f.plain(true, [x, y, z], [0.05, 0.05], 2.1, 0xd8d2c4);
        }
        1 => {
            for k in 0..((w * 0.8) as i32).min(7) {
                let py = y - w * 0.7 + k as f32 * 2.0;
                if py < y + w * 0.75 {
                    f.put(true, Shape::Box, [x, py, z + 0.5], [d * 0.7, 0.75], 0.1, crate::yards::COURT, rgb(0x1a2c4a), rgb(0x3c5878));
                }
            }
        }
        _ => {
            for k in 0..3 {
                let py = y - w * 0.5 + k as f32 * w * 0.45;
                f.plain(true, [x - d * 0.6, py, z], [0.05, 0.05], 1.9, 0x8a8f92);
                f.plain(true, [x + d * 0.6, py, z], [0.05, 0.05], 1.9, 0x8a8f92);
                let c = SIGNS[r.below(8)];
                f.plain(true, [x + r.range(-0.3, 0.3) * d, py, z + 0.9], [0.8, 0.03], 0.95, c);
                f.plain(true, [x + r.range(-0.5, 0.0) * d, py, z + 1.1], [0.4, 0.03], 0.75, 0xf0ece4);
            }
        }
    }
}
/// Parapet, tanks, stairs and air conditioning.
fn roof_kit(f: &mut Frame, d: f32, w: f32, z: f32, wall: [u8; 4], r: &mut Rng) {
    let c = shade_u(wall, 0.88);
    // Drawn from the numbers in any case, so that what follows stays the same.
    let tidy = centre::roof_things(f, d, w, z, wall);
    if !tidy {
        for (at, half) in [([d - 0.12, 0.0, z], [0.12, w]), ([-d + 0.12, 0.0, z], [0.12, w]), ([0.0, w - 0.12, z], [d, 0.12]), ([0.0, -w + 0.12, z], [d, 0.12])] {
            f.put(true, Shape::Box, at, half, 0.8, PLAIN, c, c);
        }
    }
    if d > 4.0 && w > 4.0 {
        let mut old = Parts::default();
        let mut f = Frame { out: if tidy { &mut old } else { &mut *f.out }, ..*f };
        f.put(false, Shape::Box, [r.range(-d, d) * 0.5, r.range(-w, w) * 0.5, z], [1.4, 1.9], 2.5, PLAIN, c, c);
        for _ in 0..r.int(1, 4) {
            f.plain(true, [r.range(-d, d) * 0.7, r.range(-w, w) * 0.7, z], [0.7, 0.9], 0.9, 0xa9adae);
        }
        if r.chance(0.6) {
            f.put(true, Shape::Drum, [r.range(-d, d) * 0.6, r.range(-w, w) * 0.6, z], [0.9, 0.9], 1.9, PLAIN, rgb(0x33363a), rgb(0x33363a));
        }
    }
}
