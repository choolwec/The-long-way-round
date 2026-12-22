//! Buildings as sets of simple solids whose fronts are painted by the facade shader.
use crate::mesh::rgb;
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
        if h > 14.0 {
            let y = c0(0xe0a21f);
            f.put(false, Shape::Box, [-d - 2.0, 0.0, 0.0], [0.6, 0.6], h + 9.0, SHEET, y, y);
            f.put(false, Shape::Box, [-d - 2.0 + 6.0, 0.0, h + 8.0], [15.0, 0.5], 0.9, SHEET, y, y);
        }
        return;
    }
    if let Some((kind, _)) = &b.site {
        site(&mut f, *kind, d, w, h, &mut r);
        return;
    }
    let pick = |r: &mut Rng, v: &[u32]| rgb(v[r.below(v.len())]);
    match b.style {
        0 => {
            // Informal: block or sheet walls under a low sheet roof held down with stones.
            let wall = if r.chance(0.6) { pick(&mut r, &[0xb39a80, 0xa3866a, 0xc2ab90, 0x9c8874]) } else { pick(&mut r, &SHEETS) };
            let roof = pick(&mut r, &SHEETS);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 0, wall, pick(&mut r, &SIGNS));
            f.put(false, Shape::Box, [0.0, 0.0, h + 0.4], [d + 0.35, w + 0.35], 0.09, SHEET, roof, roof);
            if r.chance(0.4) {
                f.plain(true, [-d * 0.3, w * 0.4, h + 0.45], [0.3, 0.3], 0.25, 0x6a5d50);
            }
        }
        1 => {
            let wall = pick(&mut r, &PLASTER);
            let roof = pick(&mut r, &ROOFS);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 1, wall, roof);
            let shape = if r.chance(0.5) { Shape::Gable } else { Shape::Hip };
            f.put(false, shape, [0.0, 0.0, h + 0.4], [d + 0.55, w + 0.55], (d.min(w) * 0.55).clamp(1.2, 3.2), TILES, roof, wall);
            // Wing, veranda, water tank and boundary wall.
            if r.chance(0.55) {
                f.put(false, Shape::Box, [d + 0.9, w * 0.45, 0.0], [1.3, w * 0.42], h * 0.86, 1, wall, roof);
                f.put(false, Shape::Hip, [d + 0.9, w * 0.45, h * 0.86], [1.8, w * 0.42 + 0.4], 1.0, TILES, roof, wall);
            }
            if r.chance(0.35) {
                f.put(true, Shape::Drum, [-d - 1.6, -w * 0.7, 0.0], [0.7, 0.7], 3.4, PLAIN, rgb(0x2f5f44), rgb(0x2f5f44));
            }
            if b.kind == AreaType::Residential {
                let c = shade_u(wall, 0.92);
                f.put(true, Shape::Box, [d + 3.6, -w * 0.35, 0.2], [0.09, w * 0.75], 1.5, PLAIN, c, c);
                f.put(true, Shape::Box, [0.6, w + 2.2, 0.2], [d + 3.0, 0.09], 1.5, PLAIN, c, c);
                f.put(true, Shape::Box, [-d - 0.8, -w - 0.4, 0.42], [1.0, 1.2], 0.05, PLAIN, rgb(0xb98d66), rgb(0xb98d66));
            }
        }
        2 => {
            let wall = pick(&mut r, &PLASTER);
            let trim = pick(&mut r, &[0x8a5a44, 0x5f7a80, 0x7a7466, 0xa8653f]);
            match r.below(4) {
                // Two blocks of different height, a slab with a set-back top, or one plain block.
                0 if w > 7.0 => {
                    let cut = r.range(-0.2, 0.3) * w;
                    let low = (h * 0.66 / 3.0).round() * 3.0 + 0.4;
                    f.put(false, Shape::Box, [0.0, (w + cut) * 0.5, 0.0], [d, (w - cut) * 0.5], h + 0.4, 2, wall, trim);
                    f.put(false, Shape::Box, [0.0, (cut - w) * 0.5, 0.0], [d * 0.9, (w + cut) * 0.5], low, 2, pick(&mut r, &PLASTER), trim);
                    roof_deck(&mut f, 0.0, (cut - w) * 0.5, d * 0.9, (w + cut) * 0.5, low, &mut r);
                }
                1 if h > 8.0 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h - 2.6, 2, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.15, 0.0, h - 2.6], [d * 0.72, w * 0.82], 3.0, 2, shade_u(wall, 1.05), trim);
                }
                2 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 2, wall, trim);
                    let roof = pick(&mut r, &ROOFS);
                    f.put(false, Shape::Hip, [0.0, 0.0, h + 0.4], [d + 0.5, w + 0.5], (d.min(w) * 0.4).min(3.4), TILES, roof, wall);
                }
                _ => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 2, wall, trim);
                    roof_kit(&mut f, d, w, h + 0.4, wall, &mut r);
                }
            }
            // Stair tower.
            f.put(false, Shape::Box, [d + 0.5, 0.0, 0.0], [0.7, 1.5], h + 2.2, PLAIN, shade_u(wall, 0.92), trim);
        }
        3 => {
            let wall = pick(&mut r, &PLASTER);
            let sign = pick(&mut r, &SIGNS);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 3, wall, sign);
            f.put(true, Shape::Box, [d + 0.8, 0.0, 3.1], [0.85, w * 0.94], 0.1, SHEET, sign, sign);
            f.put(true, Shape::Box, [d + 0.12, 0.0, 3.45], [0.12, w * 0.8], 0.75, PLAIN, sign, sign);
            match r.below(5) {
                0 => {
                    // A stepped gable over the front.
                    f.put(false, Shape::Box, [d - 0.25, 0.0, h + 0.4], [0.25, w * 0.6], 1.3, PLAIN, wall, sign);
                    f.put(false, Shape::Box, [d - 0.25, 0.0, h + 1.7], [0.25, w * 0.3], 0.9, PLAIN, sign, sign);
                    roof_kit(&mut f, d, w, h + 0.4, wall, &mut r);
                }
                1 => {
                    // A roof terrace under a shade.
                    roof_deck(&mut f, 0.0, 0.0, d, w, h + 0.4, &mut r);
                    let cloth = if r.chance(0.3) { sign } else { pick(&mut r, &[0xe0d8c4, 0xc8b89a, 0xb8c4c4]) };
                    f.put(false, Shape::Box, [d * 0.3, 0.0, h + 2.9], [d * 0.35, w * 0.5], 0.12, SHEET, cloth, cloth);
                    for s in [1.0f32, -1.0] {
                        f.plain(true, [d * 0.6, s * w * 0.46, h + 0.4], [0.06, 0.06], 2.5, 0x8a8f92);
                    }
                }
                2 if h > 6.0 => {
                    // A sign down the corner.
                    f.put(false, Shape::Box, [d + 0.6, w * 0.82, 4.4], [0.6, 0.12], (h - 4.4).max(2.0), PLAIN, sign, sign);
                    roof_kit(&mut f, d, w, h + 0.4, wall, &mut r);
                }
                3 => {
                    let tin = pick(&mut r, &SHEETS);
                    f.put(false, Shape::Gable, [0.0, 0.0, h + 0.4], [d + 0.3, w + 0.3], (d * 0.35).min(2.6), SHEET, tin, tin);
                }
                _ => roof_kit(&mut f, d, w, h + 0.4, wall, &mut r),
            }
        }
        4 => {
            let wall = pick(&mut r, &STONE);
            let trim = pick(&mut r, &TOWERS);
            match r.below(5) {
                0 if h > 14.0 => {
                    // Steps back twice on the way up.
                    let (a, b) = ((h * 0.5 / 3.4).round() * 3.4 + 0.4, (h * 0.8 / 3.4).round() * 3.4 + 0.4);
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], a, 4, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.08, 0.0, a - 0.4], [d * 0.84, w * 0.84], b - a, 4, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.16, 0.0, b - 0.8], [d * 0.62, w * 0.62], h - b + 1.2, 4, wall, trim);
                    roof_deck(&mut f, d * 0.88, 0.0, d * 0.1, w * 0.9, a, &mut r);
                }
                1 if w > 7.0 => {
                    // Two wings either side of a glass stair.
                    let g = pick(&mut r, &TOWERS);
                    for s in [1.0f32, -1.0] {
                        f.put(false, Shape::Box, [0.0, s * w * 0.58, 0.0], [d, w * 0.42], h + 0.4, 4, wall, trim);
                    }
                    f.put(false, Shape::Box, [-d * 0.1, 0.0, 0.0], [d * 0.86, w * 0.18], h + 2.6, 5, g, wall);
                }
                2 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 4, wall, trim);
                    roof_deck(&mut f, 0.0, 0.0, d, w, h + 0.4, &mut r);
                }
                3 if h > 10.0 => {
                    let g = pick(&mut r, &TOWERS);
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h * 0.8, 4, wall, trim);
                    f.put(false, Shape::Box, [0.0, 0.0, h * 0.8], [d * 0.94, w * 0.94], h * 0.2, 5, g, wall);
                    roof_kit(&mut f, d * 0.94, w * 0.94, h, wall, &mut r);
                }
                _ => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 4, wall, trim);
                    roof_kit(&mut f, d, w, h + 0.4, wall, &mut r);
                }
            }
        }
        5 => {
            let glass = pick(&mut r, &TOWERS);
            let stone = pick(&mut r, &STONE);
            let low = 9.0f32.min(h * 0.3);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], low, 3, stone, glass);
            match r.below(5) {
                0 => {
                    // Three storeys of glass, each narrower than the last.
                    let third = (h - low) / 3.0;
                    for k in 0..3 {
                        let q = 0.88 - k as f32 * 0.16;
                        f.put(false, Shape::Box, [0.0, 0.0, low + third * k as f32], [d * q, w * q], third, 5, glass, stone);
                    }
                    f.plain(false, [0.0, 0.0, h], [0.14, 0.14], h * 0.16, 0xc9ccd0);
                    return;
                }
                1 => {
                    // A twin, one half taller.
                    let g2 = pick(&mut r, &TOWERS);
                    f.put(false, Shape::Box, [0.0, w * 0.42, low], [d * 0.8, w * 0.4], h - low, 5, glass, stone);
                    f.put(false, Shape::Box, [0.0, -w * 0.42, low], [d * 0.72, w * 0.38], (h - low) * 0.78, 5, g2, stone);
                    f.put(false, Shape::Box, [0.0, 0.0, low], [d * 0.4, w * 0.1], (h - low) * 0.7, 4, stone, glass);
                    return;
                }
                2 if d.min(w) > 6.0 => {
                    // Round, with a flat crown.
                    let q = d.min(w) * 0.86;
                    f.put(false, Shape::Drum, [0.0, 0.0, low], [q, q], h - low, 5, glass, stone);
                    f.put(false, Shape::Drum, [0.0, 0.0, h], [q * 1.06, q * 1.06], 1.2, PLAIN, stone, stone);
                    return;
                }
                3 => {
                    f.put(false, Shape::Box, [0.0, 0.0, low], [d * 0.84, w * 0.84], h - low, 5, glass, stone);
                    // Stone fins up the corners and a lit crown.
                    for (x, y) in [(1.0f32, 1.0f32), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)] {
                        f.put(false, Shape::Box, [x * d * 0.83, y * w * 0.83, low], [0.55, 0.55], h - low + 2.4, PLAIN, stone, stone);
                    }
                    f.put(false, Shape::Hip, [0.0, 0.0, h], [d * 0.7, w * 0.7], h * 0.1, SHEET, shade_u(glass, 0.9), stone);
                    return;
                }
                _ => {}
            }
            f.put(false, Shape::Box, [0.0, 0.0, low], [d * 0.84, w * 0.84], h - low, 5, glass, stone);
            if r.chance(0.5) {
                f.put(false, Shape::Box, [0.0, 0.0, h], [d * 0.55, w * 0.55], h * 0.12, 5, glass, stone);
                f.plain(false, [0.0, 0.0, h * 1.12], [0.12, 0.12], h * 0.12, 0xc9ccd0);
            } else {
                roof_kit(&mut f, d * 0.84, w * 0.84, h, stone, &mut r);
            }
        }
        6 => {
            let wall = pick(&mut r, &[0x9fa9ad, 0xb0a892, 0x7d93a3, 0xa3a69c, 0x8c9c8a]);
            let trim = pick(&mut r, &[0x35586f, 0x7a4030, 0x3f6a50, 0x55585c]);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 6, wall, trim);
            f.put(false, Shape::Gable, [0.0, 0.0, h + 0.4], [d + 0.2, w + 0.2], (d * 0.16).clamp(1.0, 3.5), SHEET, shade_u(wall, 0.92), trim);
            if r.chance(0.35) {
                f.put(false, Shape::Drum, [-d * 0.6, w * 0.7, 0.0], [1.0, 1.0], h * 2.1, PLAIN, rgb(0xa8a099), rgb(0xa8a099));
            }
            for i in 0..r.int(1, 3) {
                f.plain(true, [0.0, -w * 0.6 + i as f32 * w * 0.5, h + d * 0.12], [0.8, 0.8], 1.4, 0x8b9094);
            }
            f.put(true, Shape::Box, [d + 5.0, w * 0.6, 0.35], [2.4, 1.2], 2.6, SHEET, pick(&mut r, &[0xb0452f, 0x2f6a9a, 0x3f8a5a, 0xc08a2f]), rgb(0x444444));
        }
        _ => {
            let wall = pick(&mut r, &[0xc9a878, 0xb8926a, 0xd8c4a0]);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h * 0.7 + 0.4, 7, wall, rgb(0x7a5a3a));
            f.put(false, Shape::Hip, [0.0, 0.0, h * 0.7 + 0.2], [d + 1.1, w + 1.1], h * 0.62, THATCH, rgb(0x9a8050), rgb(0x9a8050));
            f.put(true, Shape::Box, [d + 1.8, 0.0, 0.3], [1.6, w * 0.8], 0.3, PLAIN, rgb(0x8a6844), rgb(0x8a6844));
        }
    }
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
    match r.below(3) {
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
    for (at, half) in [([d - 0.12, 0.0, z], [0.12, w]), ([-d + 0.12, 0.0, z], [0.12, w]), ([0.0, w - 0.12, z], [d, 0.12]), ([0.0, -w + 0.12, z], [d, 0.12])] {
        f.put(true, Shape::Box, at, half, 0.8, PLAIN, c, c);
    }
    if d > 4.0 && w > 4.0 {
        f.put(false, Shape::Box, [r.range(-d, d) * 0.5, r.range(-w, w) * 0.5, z], [1.4, 1.9], 2.5, PLAIN, c, c);
        for _ in 0..r.int(1, 4) {
            f.plain(true, [r.range(-d, d) * 0.7, r.range(-w, w) * 0.7, z], [0.7, 0.9], 0.9, 0xa9adae);
        }
        if r.chance(0.6) {
            f.put(true, Shape::Drum, [r.range(-d, d) * 0.6, r.range(-w, w) * 0.6, z], [0.9, 0.9], 1.9, PLAIN, rgb(0x33363a), rgb(0x33363a));
        }
    }
}

fn site(f: &mut Frame, kind: SiteKind, d: f32, w: f32, h: f32, r: &mut Rng) {
    let paved = |f: &mut Frame, c: u32| f.put(false, Shape::Box, [0.0, 0.0, 0.2], [d + 3.0, w + 2.0], 0.28, PLOT, rgb(c), rgb(c));
    let h = h + 0.4;
    match kind {
        SiteKind::Stadium => {
            paved(f, 0x9a948a);
            f.put(false, Shape::Box, [0.0, 0.0, 0.4], [d * 0.56, w * 0.7], 0.12, PITCH, rgb(0x4f7f3a), rgb(0xf0f0ea));
            for (x, y, a, b, hh) in [(d * 0.8, 0.0, d * 0.19, w * 0.82, h), (-d * 0.8, 0.0, d * 0.19, w * 0.82, h), (0.0, w * 0.88, d * 0.6, w * 0.11, h * 0.75), (0.0, -w * 0.88, d * 0.6, w * 0.11, h * 0.75)] {
                f.put(false, Shape::Box, [x, y, 0.3], [a, b], hh * 0.72, STANDS, rgb(0xc9c4b8), rgb(0x2f6f9a));
                f.put(false, Shape::Box, [x * 1.02, y * 1.02, hh * 0.95], [a * 1.1, b], 0.5, SHEET, rgb(0xe2e4e4), rgb(0xe2e4e4));
            }
            for (x, y) in [(1.0, 1.0), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)] {
                f.plain(false, [x * d * 0.95, y * w * 0.95, 0.0], [0.4, 0.4], h * 1.6, 0xb9bdc0);
                f.put(false, Shape::Box, [x * d * 0.93, y * w * 0.93, h * 1.5], [0.4, 3.0], 2.4, PLAIN, rgb(0xf4f1e2), rgb(0xf4f1e2));
            }
        }
        SiteKind::Hospital => {
            paved(f, 0xa09a90);
            let wall = rgb(0xe4e2da);
            f.put(false, Shape::Box, [-d * 0.4, 0.0, 0.0], [d * 0.5, w * 0.95], h, 4, wall, rgb(0x4d7f94));
            f.put(false, Shape::Box, [d * 0.35, w * 0.55, 0.0], [d * 0.4, w * 0.35], h * 0.6, 4, wall, rgb(0x4d7f94));
            f.put(false, Shape::Box, [d * 0.3, -w * 0.4, 0.0], [d * 0.35, w * 0.45], 5.0, 3, wall, rgb(0xb8322b));
            f.put(false, Shape::Box, [d * 0.1 + 0.2, 0.0, h * 0.72], [0.15, 0.7], 3.4, PLAIN, rgb(0xc8261e), rgb(0xc8261e));
            f.put(false, Shape::Box, [d * 0.1 + 0.2, 0.0, h * 0.72 + 1.2], [0.15, 1.8], 1.1, PLAIN, rgb(0xc8261e), rgb(0xc8261e));
            roof_kit(f, d * 0.4, w * 0.9, h, wall, r);
        }
        SiteKind::University | SiteKind::School | SiteKind::Offices => {
            paved(f, if kind == SiteKind::Offices { 0xa8a298 } else { 0x9c8a6a });
            let (wall, trim, style) = match kind {
                SiteKind::University => (0xb06a4a, 0xe0d8c4, 4),
                SiteKind::School => (0xdcc48c, 0x3f6a8a, 2),
                _ => (0xcfc6b4, 0x56707f, 4),
            };
            let (wall, trim) = (rgb(wall), rgb(trim));
            f.put(false, Shape::Box, [-d * 0.55, 0.0, 0.0], [d * 0.38, w * 0.95], h, style, wall, trim);
            for s in [1.0f32, -1.0] {
                f.put(false, Shape::Box, [d * 0.3, s * w * 0.74, 0.0], [d * 0.5, w * 0.2], h * 0.8, style, wall, trim);
            }
            f.put(false, Shape::Gable, [-d * 0.55, 0.0, h], [d * 0.42, w * 0.98], 3.0, TILES, rgb(0x7a4434), wall);
            if kind == SiteKind::Offices {
                f.put(false, Shape::Drum, [-d * 0.3, 0.0, h], [4.5, 4.5], 4.0, PLAIN, wall, wall);
                f.put(false, Shape::Hip, [-d * 0.3, 0.0, h + 4.0], [4.6, 4.6], 4.0, PLAIN, rgb(0x5f8a7c), wall);
            }
        }
        SiteKind::Market => {
            paved(f, 0xa88462);
            for i in 0..5 {
                for j in 0..4 {
                    let c = rgb(SIGNS[(i * 3 + j) % 8]);
                    let (x, y) = (-d * 0.78 + i as f32 * d * 0.39, -w * 0.72 + j as f32 * w * 0.48);
                    f.put(false, Shape::Hip, [x, y, 2.4], [d * 0.17, w * 0.2], 1.3, SHEET, c, c);
                    f.put(true, Shape::Box, [x, y, 0.4], [d * 0.12, w * 0.15], 0.8, PLAIN, rgb(0x8a6a48), rgb(0x8a6a48));
                }
            }
        }
        SiteKind::BusStation => {
            paved(f, 0x86837d);
            for i in 0..3 {
                let x = -d * 0.6 + i as f32 * d * 0.6;
                f.put(false, Shape::Box, [x, 0.0, 4.4], [d * 0.13, w * 0.85], 0.3, SHEET, rgb(0x2f7f8f), rgb(0x2f7f8f));
                for j in 0..5 {
                    f.plain(true, [x, -w * 0.75 + j as f32 * w * 0.37, 0.3], [0.12, 0.12], 4.1, 0x9aa0a4);
                }
            }
            f.put(false, Shape::Box, [-d * 0.9, 0.0, 0.0], [d * 0.12, w * 0.7], 6.0, 3, rgb(0xd8d2c4), rgb(0x2f7f8f));
        }
        SiteKind::Depot | SiteKind::Factory => {
            paved(f, 0x8f8a82);
            let (wall, trim) = if kind == SiteKind::Depot { (rgb(0x9aa8b0), rgb(0xb8582f)) } else { (rgb(0xa39a8c), rgb(0x55606a)) };
            f.put(false, Shape::Box, [-d * 0.3, 0.0, 0.0], [d * 0.62, w * 0.72], h * 0.75, 6, wall, trim);
            for i in 0..3 {
                f.put(false, Shape::Gable, [-d * 0.3, -w * 0.48 + i as f32 * w * 0.48, h * 0.75], [d * 0.63, w * 0.24], 2.4, SHEET, shade_u(wall, 0.9), trim);
            }
            if kind == SiteKind::Factory {
                for i in 0..3 {
                    f.put(false, Shape::Drum, [-d * 0.75 + i as f32 * 6.0, w * 0.85, 0.0], [1.5, 1.5], h * 2.4 - i as f32 * 4.0, PLAIN, rgb(0xb8b0a6), rgb(0xb8b0a6));
                }
                f.put(false, Shape::Drum, [d * 0.6, w * 0.75, 0.0], [4.5, 4.5], h * 0.7, PLAIN, rgb(0xc9c7c0), rgb(0xc9c7c0));
            } else {
                for i in 0..6 {
                    let c = rgb([0xb0452f, 0x2f6a9a, 0x3f8a5a, 0xc08a2f, 0x7a7a7a, 0x9a3f5a][i]);
                    f.put(false, Shape::Box, [d * 0.7, -w * 0.8 + i as f32 * 3.2, 0.4], [6.0, 1.25], if i % 2 == 0 { 5.2 } else { 2.6 }, SHEET, c, c);
                }
            }
        }
        SiteKind::FireStation => {
            paved(f, 0x98928a);
            f.put(false, Shape::Box, [-d * 0.2, 0.0, 0.0], [d * 0.7, w * 0.9], h * 0.8, 6, rgb(0xb5503f), rgb(0xe8e2d4));
            f.put(false, Shape::Box, [-d * 0.4, w * 0.7, 0.0], [1.8, 1.8], h * 1.8, PLAIN, rgb(0xb5503f), rgb(0xe8e2d4));
        }
        SiteKind::Lodge => {
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d * 0.5, w * 0.5], h * 0.55, 7, rgb(0xc9a878), rgb(0x7a5a3a));
            f.put(false, Shape::Hip, [0.0, 0.0, h * 0.52], [d * 0.62, w * 0.6], h * 0.8, THATCH, rgb(0x9a8050), rgb(0x9a8050));
            for (x, y) in [(0.7, 0.75), (-0.6, 0.8), (0.6, -0.78), (-0.65, -0.8)] {
                f.put(false, Shape::Drum, [x * d, y * w, 0.0], [2.6, 2.6], 2.8, 7, rgb(0xc9a878), rgb(0x7a5a3a));
                f.put(false, Shape::Hip, [x * d, y * w, 2.6], [3.3, 3.3], 2.6, THATCH, rgb(0x9a8050), rgb(0x9a8050));
            }
            f.put(false, Shape::Box, [d * 0.85, 0.0, 0.42], [2.5, 5.0], 0.06, PLAIN, rgb(0x3f9ab0), rgb(0x3f9ab0));
        }
    }
}
