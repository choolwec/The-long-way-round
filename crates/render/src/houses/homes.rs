//! Homes and shops: informal houses (0), houses (1), flats (2), shops (3) and lodges (7).
//! The solids are painted by the facade shader; detailed props are put in front of its doors and windows, so the places
//! worked out here must follow the cells in `facade.wgsl`.
use super::*;
use std::f32::consts::{FRAC_PI_2, PI};

const TANKS: [u32; 5] = [0x2f5f44, 0x2f5f44, 0x2b2d30, 0x3a6285, 0xcfc6ae];
const DOORS: [u32; 6] = [0x6b4630, 0x3f5a4a, 0x7a3a30, 0x35506a, 0x8a6a48, 0xd8d4c8];
const FRAMES: [u32; 5] = [0xf0ece0, 0xf0ece0, 0x6a4a36, 0x4a4f50, 0x3f5a4a];
const GATES: [u32; 5] = [0x2e3134, 0x3f5a4a, 0x6b3a30, 0x2f4a66, 0x8d9294];

/// Middle and width of each window or door that the shader paints along a front of half-width `w`.
fn cells(w: f32, wide: f32) -> impl Iterator<Item = (usize, f32, f32)> {
    let n = (w * 2.0 / wide).floor().max(1.0) as usize;
    let c = w * 2.0 / n as f32;
    (0..n).map(move |i| (i, (i as f32 + 0.5) * c - w, c))
}

pub(super) fn build(f: &mut Frame, b: &Building, d: f32, w: f32, h: f32, r: &mut Rng) {
    // Props are chosen with numbers of their own, so that the solids stay as they always were.
    let q = &mut Rng::new(b.seed ^ 0x40e5);
    match b.style {
        0 => {
            // Informal: block or sheet walls under a low sheet roof held down with stones.
            let wall = if r.chance(0.6) { pick(r, &[0xb39a80, 0xa3866a, 0xc2ab90, 0x9c8874]) } else { pick(r, &SHEETS) };
            let roof = pick(r, &SHEETS);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 0, wall, pick(r, &SIGNS));
            f.put(false, Shape::Box, [0.0, 0.0, h + 0.4], [d + 0.35, w + 0.35], 0.09, SHEET, roof, roof);
            if r.chance(0.4) {
                f.plain(true, [-d * 0.3, w * 0.4, h + 0.45], [0.3, 0.3], 0.25, 0x6a5d50);
            }
        }
        1 => {
            let wall = pick(r, &PLASTER);
            let roof = pick(r, &ROOFS);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 1, wall, roof);
            let gable = r.chance(0.5);
            let rise = (d.min(w) * 0.55).clamp(1.2, 3.2);
            f.put(false, if gable { Shape::Gable } else { Shape::Hip }, [0.0, 0.0, h + 0.4], [d + 0.55, w + 0.55], rise, TILES, roof, wall);
            // Wing, veranda, water tank and boundary wall.
            let wing = r.chance(0.55);
            if wing {
                f.put(false, Shape::Box, [d + 0.9, w * 0.45, 0.0], [1.3, w * 0.42], h * 0.86, 1, wall, roof);
                f.put(false, Shape::Hip, [d + 0.9, w * 0.45, h * 0.86], [1.8, w * 0.42 + 0.4], 1.0, TILES, roof, wall);
            }
            if r.chance(0.35) && !f.prop(true, "home_tank", [-d - 1.6, -w * 0.7, 0.4], 0.0, Vec3::ONE, pick(q, &TANKS)) {
                f.put(true, Shape::Drum, [-d - 1.6, -w * 0.7, 0.0], [0.7, 0.7], 3.4, PLAIN, rgb(0x2f5f44), rgb(0x2f5f44));
            }
            if b.kind == AreaType::Residential {
                let c = shade_u(wall, 0.92);
                f.put(true, Shape::Box, [d + 3.6, -w * 0.35, 0.2], [0.09, w * 0.75], 1.5, PLAIN, c, c);
                f.put(true, Shape::Box, [0.6, w + 2.2, 0.2], [d + 3.0, 0.09], 1.5, PLAIN, c, c);
                f.put(true, Shape::Box, [-d - 0.8, -w - 0.4, 0.42], [1.0, 1.2], 0.05, PLAIN, rgb(0xb98d66), rgb(0xb98d66));
                boundary(f, d, w, c, q);
            }
            house(f, d, w, h, rise, gable, wing, wall, roof, q);
        }
        2 => {
            let wall = pick(r, &PLASTER);
            let trim = pick(r, &[0x8a5a44, 0x5f7a80, 0x7a7466, 0xa8653f]);
            match r.below(4) {
                // Two blocks of different height, a slab with a set-back top, or one plain block.
                0 if w > 7.0 => {
                    let cut = r.range(-0.2, 0.3) * w;
                    let low = (h * 0.66 / 3.0).round() * 3.0 + 0.4;
                    f.put(false, Shape::Box, [0.0, (w + cut) * 0.5, 0.0], [d, (w - cut) * 0.5], h + 0.4, 2, wall, trim);
                    f.put(false, Shape::Box, [0.0, (cut - w) * 0.5, 0.0], [d * 0.9, (w + cut) * 0.5], low, 2, pick(r, &PLASTER), trim);
                    roof_deck(f, 0.0, (cut - w) * 0.5, d * 0.9, (w + cut) * 0.5, low, r);
                }
                1 if h > 8.0 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h - 2.6, 2, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.15, 0.0, h - 2.6], [d * 0.72, w * 0.82], 3.0, 2, shade_u(wall, 1.05), trim);
                }
                2 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 2, wall, trim);
                    let roof = pick(r, &ROOFS);
                    f.put(false, Shape::Hip, [0.0, 0.0, h + 0.4], [d + 0.5, w + 0.5], (d.min(w) * 0.4).min(3.4), TILES, roof, wall);
                }
                _ => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 2, wall, trim);
                    roof_kit(f, d, w, h + 0.4, wall, r);
                }
            }
            // Stair tower.
            f.put(false, Shape::Box, [d + 0.5, 0.0, 0.0], [0.7, 1.5], h + 2.2, PLAIN, shade_u(wall, 0.92), trim);
        }
        3 => {
            let wall = pick(r, &PLASTER);
            let sign = pick(r, &SIGNS);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 3, wall, sign);
            f.put(true, Shape::Box, [d + 0.8, 0.0, 3.1], [0.85, w * 0.94], 0.1, SHEET, sign, sign);
            f.put(true, Shape::Box, [d + 0.12, 0.0, 3.45], [0.12, w * 0.8], 0.75, PLAIN, sign, sign);
            match r.below(5) {
                0 => {
                    // A stepped gable over the front.
                    f.put(false, Shape::Box, [d - 0.25, 0.0, h + 0.4], [0.25, w * 0.6], 1.3, PLAIN, wall, sign);
                    f.put(false, Shape::Box, [d - 0.25, 0.0, h + 1.7], [0.25, w * 0.3], 0.9, PLAIN, sign, sign);
                    roof_kit(f, d, w, h + 0.4, wall, r);
                }
                1 => {
                    // A roof terrace under a shade.
                    roof_deck(f, 0.0, 0.0, d, w, h + 0.4, r);
                    let cloth = if r.chance(0.3) { sign } else { pick(r, &[0xe0d8c4, 0xc8b89a, 0xb8c4c4]) };
                    f.put(false, Shape::Box, [d * 0.3, 0.0, h + 2.9], [d * 0.35, w * 0.5], 0.12, SHEET, cloth, cloth);
                    for s in [1.0f32, -1.0] {
                        f.plain(true, [d * 0.6, s * w * 0.46, h + 0.4], [0.06, 0.06], 2.5, 0x8a8f92);
                    }
                }
                2 if h > 6.0 => {
                    // A sign down the corner.
                    f.put(false, Shape::Box, [d + 0.6, w * 0.82, 4.4], [0.6, 0.12], (h - 4.4).max(2.0), PLAIN, sign, sign);
                    roof_kit(f, d, w, h + 0.4, wall, r);
                }
                3 => {
                    let tin = pick(r, &SHEETS);
                    f.put(false, Shape::Gable, [0.0, 0.0, h + 0.4], [d + 0.3, w + 0.3], (d * 0.35).min(2.6), SHEET, tin, tin);
                }
                _ => roof_kit(f, d, w, h + 0.4, wall, r),
            }
        }
        _ => {
            let wall = pick(r, &[0xc9a878, 0xb8926a, 0xd8c4a0]);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h * 0.7 + 0.4, 7, wall, rgb(0x7a5a3a));
            f.put(false, Shape::Hip, [0.0, 0.0, h * 0.7 + 0.2], [d + 1.1, w + 1.1], h * 0.62, THATCH, rgb(0x9a8050), rgb(0x9a8050));
            f.put(true, Shape::Box, [d + 1.8, 0.0, 0.3], [1.6, w * 0.8], 0.3, PLAIN, rgb(0x8a6844), rgb(0x8a6844));
        }
    }
}

/// Doors, windows, roof and the things round a house.
#[allow(clippy::too_many_arguments)]
fn house(f: &mut Frame, d: f32, w: f32, h: f32, rise: f32, gable: bool, wing: bool, wall: [u8; 4], roof: [u8; 4], q: &mut Rng) {
    const ONE: Vec3 = Vec3::ONE;
    const G: f32 = 0.4;
    let frames = pick(q, &FRAMES);
    let door = pick(q, &DOORS);
    let n = cells(w, 3.4).count();
    let middle = cells(w, 3.4).nth(n / 2).map_or(0.0, |c| c.1);
    // The wing covers part of the front.
    let (wing_a, wing_b) = (w * 0.03, w * 0.87);
    for (i, y, c) in cells(w, 3.4) {
        if i != n / 2 && !(wing && y + c * 0.3 > wing_a - 0.2 && y - c * 0.3 < wing_b + 0.2) {
            f.prop(false, "home_window_frame", [d, y, G + 0.84], 0.0, vec3(1.0, c * 0.6 / 2.04, 1.0), frames);
        }
    }
    let mut size = 1.0f32;
    let mut at = middle;
    if wing {
        // The front door is in the corner beside the wing, and the wing has the garage.
        at = (wing_a - 0.82).min(middle);
        let left = cells(w, 3.4).filter(|c| c.0 != n / 2 && c.1 < 0.0).map(|c| c.1 + c.2 * 0.3).fold(-w, f32::max);
        size = ((wing_a - 0.15 - left) / 1.6).clamp(0.7, 1.0);
        at = at.max(wing_a - 0.06 - 0.77 * size);
        for (i, y, c) in cells(w * 0.42, 3.4) {
            if i == cells(w * 0.42, 3.4).count() / 2 {
                f.prop(false, "home_garage", [d + 2.2, w * 0.45 + y, G], 0.0, vec3(1.0, (c * 0.72 / 2.75).clamp(0.85, 1.3), 1.0), door);
            } else {
                f.prop(false, "home_window_frame", [d + 2.2, w * 0.45 + y, G + 0.84], 0.0, vec3(1.0, c * 0.6 / 2.04, 1.0), frames);
            }
        }
        f.prop(false, "home_ridge_hip", [d + 0.9, w * 0.45, h * 0.86], 0.0, vec3(1.8 / 5.3, (w * 0.42 + 0.4) / 6.8, 1.0 / 2.6), roof);
    } else {
        // How long a veranda can be with its opening in front of the door.
        let half = (w * 0.94 - middle).min(6.0);
        let kind = q.f32();
        if kind < 0.5 && half > 3.6 {
            f.prop(false, "home_veranda", [d, middle, G], 0.0, vec3(1.0, half / 5.0, 1.0), roof);
        } else if kind < 0.85 {
            f.prop(false, "home_porch", [d, middle, G], 0.0, vec3(1.0, 1.0, 1.0), roof);
        }
    }
    f.prop(false, "home_door", [d, at, G + if wing { 0.0 } else { 0.1 }], 0.0, vec3(1.0, size, 1.0), door);
    // Roof.
    let z = h + 0.4;
    let (rd, rw) = (d + 0.55, w + 0.55);
    if gable {
        f.prop(false, "home_ridge", [0.0, 0.0, z + rise], 0.0, vec3(1.0, rw / 6.0, 1.0), roof);
        for s in [1.0f32, -1.0] {
            f.prop(false, "home_gable_end", [0.0, s * rw, z], s * FRAC_PI_2, vec3(1.0, rd / 5.3, rise / 2.6), wall);
        }
    } else {
        f.prop(false, "home_ridge_hip", [0.0, 0.0, z], 0.0, vec3(rd / 5.3, rw / 6.8, rise / 2.6), roof);
    }
    for (turn, out, long) in [(0.0, rd, rw), (PI, rd, rw), (FRAC_PI_2, rw, rd), (-FRAC_PI_2, rw, rd)] {
        if turn == 0.0 || turn == PI || !gable {
            let v = Vec2::from_angle(turn) * out;
            f.prop(false, "home_gutter", [v.x, v.y, z], turn, vec3(1.0, long / 6.0, 1.0), [255; 4]);
        }
    }
    f.prop(false, "home_downpipe", [d, w - 0.25, G], 0.0, vec3(1.0, 1.0, h / 3.4), [255; 4]);
    f.prop(false, "home_downpipe", [-d, 0.25 - w, G], PI, vec3(1.0, 1.0, h / 3.4), [255; 4]);
    // The slope that looks north gets the sun.
    let sunny = if f.x.y > 0.0 { 1.0f32 } else { -1.0 };
    let turn = if sunny > 0.0 { 0.0 } else { PI };
    let up = |x: f32| z + rise * (1.0 - x / rd);
    if q.chance(0.3) {
        let y = if gable { -w * 0.45 } else { 0.0 };
        f.prop(false, "home_solar_geyser", [sunny * rd * 0.52, y, up(rd * 0.52)], turn, ONE, [255; 4]);
    }
    if q.chance(0.3) {
        let x = -sunny * d * 0.25;
        f.prop(true, "home_chimney", [x, w * if gable { 0.5 } else { 0.12 }, up(x.abs()) - 1.4], 0.0, ONE, [255; 4]);
    }
    if q.chance(0.4) {
        f.prop(false, "home_dish", [-d * 0.3, w, G + h - 0.75], FRAC_PI_2, ONE, [255; 4]);
    }
    if q.chance(0.35) {
        f.prop(false, "home_aircon", [d * 0.35, -w, G + 0.5], -FRAC_PI_2, ONE, [255; 4]);
    }
}

/// Along the walls that stand round a house: bays with piers, a gate for the drive, a hedge or flowers.
fn boundary(f: &mut Frame, d: f32, w: f32, wall: [u8; 4], q: &mut Rng) {
    const G: f32 = 0.4;
    let kind = ["home_wall", "home_wall", "home_wall_precast", "home_hedge"][q.below(4)];
    let col = if kind == "home_hedge" { rgb(0x80807a) } else { wall };
    let side = if kind == "home_hedge" { "home_wall" } else { kind };
    let run = |f: &mut Frame, name: &str, from: [f32; 2], to: [f32; 2], col: [u8; 4]| {
        let (a, b) = (Vec2::from(from), Vec2::from(to));
        let n = (a.distance(b) / 3.0).round().max(1.0);
        let turn = (a.x - b.x).atan2(b.y - a.y);
        for i in 0..n as i32 {
            let p = a.lerp(b, (i as f32 + 0.5) / n);
            f.prop(false, name, [p.x, p.y, G], turn, vec3(1.0, a.distance(b) / n / 3.0, 1.0), col);
        }
    };
    let x = d + 3.6;
    run(f, kind, [x, -w * 1.1], [x, w * 0.4], col);
    run(f, side, [d + 3.6, w + 2.2], [-d - 2.4, w + 2.2], wall);
    // The gate, and what is left of the front.
    let gate = w * 0.4 + 2.2;
    f.prop(false, "home_gate", [x, gate, G], 0.0, Vec3::ONE, pick(q, &GATES));
    if w + 2.2 - (gate + 2.2) > 0.8 {
        run(f, side, [x, gate + 2.2], [x, w + 2.2], wall);
    }
    if kind != "home_hedge" && q.chance(0.45) {
        f.prop(false, "home_bougainvillea", [x, q.range(-0.9, 0.1) * w, G], if q.chance(0.5) { 0.0 } else { PI }, Vec3::splat(q.range(0.85, 1.25)), rgb(0x80807a));
    }
}
