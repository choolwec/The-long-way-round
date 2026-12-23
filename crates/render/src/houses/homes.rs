//! Homes and shops: informal houses (0), houses (1), flats (2), shops (3) and lodges (7).
//! The solids are painted by the facade shader; detailed props are put in front of its doors and windows, so the places
//! worked out here must follow the cells in `facade.wgsl`.
use super::*;
use std::f32::consts::{FRAC_PI_2, PI};

const TANKS: [u32; 5] = [0x2f5f44, 0x2f5f44, 0x2b2d30, 0x3a6285, 0xcfc6ae];
const DOORS: [u32; 6] = [0x6b4630, 0x3f5a4a, 0x7a3a30, 0x35506a, 0x8a6a48, 0xd8d4c8];
const FRAMES: [u32; 5] = [0xf0ece0, 0xf0ece0, 0x6a4a36, 0x4a4f50, 0x3f5a4a];
const GATES: [u32; 5] = [0x2e3134, 0x3f5a4a, 0x6b3a30, 0x2f4a66, 0x8d9294];

/// Blocks of flats: walls, balconies and trimmings, and a second colour for the stairs or a lower wing.
const BLOCKS: [[u32; 3]; 15] = [
    [0xe6dcc6, 0xa8573a, 0xb98a6c], [0xeae7de, 0x4d7a80, 0x8fa9a8], [0xb98464, 0xece2d2, 0xe2d5be], [0x8c9d90, 0xeae6da, 0x66786c], [0x8397a4, 0xeeebe2, 0xdcd5c8],
    [0xcdb078, 0x7a4a34, 0xe8e0d0], [0x9a5f4c, 0xe0d4c2, 0x74493d], [0xc4a297, 0x7e5452, 0xe8ddd4], [0x9f9c92, 0xb8784a, 0x7f7c75], [0xe8e2d6, 0xa04a3a, 0xa04a3a],
    [0xbfa684, 0x56695c, 0x80664c], [0xaeb498, 0x66543f, 0xe6e2d4], [0x717d82, 0xcfae62, 0xd0ccc2], [0xdcc798, 0x4c6482, 0x4c6482], [0xa79c94, 0x5f5358, 0xe4dfd8],
];
/// Swept earth, from red to pale.
const YARDS: [u32; 5] = [0x8a5c44, 0x9c6a4c, 0x7b4e39, 0xc2a784, 0x8f6b50];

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
            // Sheets that fall to one side, or from a low ridge.
            let ridge = q.chance(0.45);
            let turn = if q.chance(0.7) { 0.0f32 } else { PI };
            let mended = q.chance(0.35);
            let sheets = match (ridge, mended) {
                (true, true) => "home_sheet_roof_mended",
                (true, false) => "home_sheet_roof_ridge",
                (false, true) => "home_sheet_roof_patched",
                (false, false) => "home_sheet_roof",
            };
            f.prop(false, sheets, [0.0, 0.0, h + 0.49], turn, vec3((d + 0.35) / 4.2, (w + 0.35) / 4.35, 1.0), roof);
            let up = |x: f32| if ridge { 0.6 - 0.55 * x.abs() / d } else { 0.25 + 0.2 * turn.cos() * x / d };
            if r.chance(0.4) && !f.prop(false, "home_stovepipe", [-d * 0.3, w * 0.4, h + 0.49 + up(-d * 0.3)], 0.0, Vec3::ONE, [255; 4]) {
                f.plain(true, [-d * 0.3, w * 0.4, h + 0.45], [0.3, 0.3], 0.25, 0x6a5d50);
            }
            small_home(f, b, d, w, roof, wall, q);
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
            if r.chance(0.35) && !f.prop(false, "home_tank", [-d - 1.6, -w * 0.7, 0.4], 0.0, Vec3::ONE, pick(q, &TANKS)) {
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
        2 if assets::prop("home_balcony").is_some() => flats(f, d, w, h, q),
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
            // Awnings, a flat canopy, or tables under parasols.
            let shade = q.weighted(&[5.0, 3.0, 2.0]);
            if shade == 1 || assets::prop("home_awning").is_none() {
                f.put(true, Shape::Box, [d + 0.8, 0.0, 3.1], [0.85, w * 0.94], 0.1, SHEET, sign, sign);
            }
            shops(f, d, w, h, shade, sign, q);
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
                        f.prop(false, "home_table", [d * 0.3, s * w * 0.24, h + 0.46], q.range(0.0, 6.0), Vec3::ONE, [255; 4]);
                    }
                }
                2 if h > 6.0 => {
                    // A sign down the corner.
                    f.put(false, Shape::Box, [d + 0.6, w * 0.82, 4.4], [0.6, 0.12], (h - 4.4).max(2.0), PLAIN, sign, sign);
                    roof_kit(f, d, w, h + 0.4, wall, r);
                }
                3 => {
                    let tin = pick(r, &SHEETS);
                    let rise = (d * 0.35).min(2.6);
                    f.put(false, Shape::Gable, [0.0, 0.0, h + 0.4], [d + 0.3, w + 0.3], rise, SHEET, tin, tin);
                    gable(f, d + 0.3, w + 0.3, h + 0.4, rise, tin, wall);
                }
                _ => roof_kit(f, d, w, h + 0.4, wall, r),
            }
        }
        _ => {
            let wall = pick(r, &[0xc9a878, 0xb8926a, 0xd8c4a0]);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h * 0.7 + 0.4, 7, wall, rgb(0x7a5a3a));
            f.put(false, Shape::Hip, [0.0, 0.0, h * 0.7 + 0.2], [d + 1.1, w + 1.1], h * 0.62, THATCH, rgb(0x9a8050), rgb(0x9a8050));
            // The deck stands a step higher than it need, because lodges are often on a slope.
            if !f.prop(false, "home_deck", [d, 0.0, 0.7], 0.0, vec3(1.0, w * 0.16, 1.0), [255; 4]) {
                f.put(true, Shape::Box, [d + 1.8, 0.0, 0.3], [1.6, w * 0.8], 0.3, PLAIN, rgb(0x8a6844), rgb(0x8a6844));
            }
            lodge(f, d, w, h, q);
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
        self::gable(f, rd, rw, z, rise, roof, wall);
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
        f.prop(false, "home_chimney", [x, w * if gable { 0.5 } else { 0.12 }, up(x.abs()) - 1.4], 0.0, ONE, [255; 4]);
    }
    if q.chance(0.4) {
        f.prop(false, "home_dish", [-d * 0.3, w, G + h - 0.75], FRAC_PI_2, ONE, [255; 4]);
    }
    if q.chance(0.35) {
        f.prop(false, "home_aircon", [d * 0.35, -w, G + 0.5], -FRAC_PI_2, ONE, [255; 4]);
    }
}

/// Bays of a wall, fence or hedge from one place to another. `size` multiplies its thickness and height.
fn run(f: &mut Frame, name: &str, from: [f32; 2], to: [f32; 2], z: f32, size: Vec2, col: [u8; 4]) {
    let (a, b) = (Vec2::from(from), Vec2::from(to));
    let bay = match name {
        "home_hedge" => 3.0,
        "home_wall" | "home_wall_precast" => 4.2,
        _ => 4.4,
    };
    let own = if bay == 4.4 { 4.0 } else { bay };
    let n = (a.distance(b) / bay).round().max(1.0);
    let turn = (a.x - b.x).atan2(b.y - a.y);
    for i in 0..n as i32 {
        let p = a.lerp(b, (i as f32 + 0.5) / n);
        f.prop(false, name, [p.x, p.y, z], turn, vec3(size.x, a.distance(b) / n / own, size.y), col);
    }
}

/// Along the walls that stand round a house: bays with piers, a gate for the drive, a hedge or flowers.
fn boundary(f: &mut Frame, d: f32, w: f32, wall: [u8; 4], q: &mut Rng) {
    const G: f32 = 0.4;
    let kind = ["home_wall", "home_wall", "home_wall_precast", "home_hedge"][q.below(4)];
    let col = if kind == "home_hedge" { rgb(0x80807a) } else { wall };
    let side = if kind == "home_hedge" { "home_wall" } else { kind };
    let run = |f: &mut Frame, name: &str, from: [f32; 2], to: [f32; 2], col: [u8; 4]| run(f, name, from, to, G, vec2(1.0, 1.0), col);
    let x = d + 3.6;
    run(f, kind, [x, -w * 1.1], [x, w * 0.4], col);
    run(f, side, [d + 3.6, w + 2.2], [-d - 2.4, w + 2.2], wall);
    // The gate, and what is left of the front.
    let gate = w * 0.4 + 2.2;
    f.prop(false, "home_gate", [x, gate, G], 0.0, Vec3::ONE, pick(q, &GATES));
    if w + 2.2 - (gate + 2.2) > 0.8 {
        run(f, side, [x, gate + 2.2], [x, w + 2.2], wall);
    }
    if kind != "home_hedge" && q.chance(0.36) {
        let flowers = pick(q, &[0xb0386c, 0xb0386c, 0xc0587c, 0xc8685c, 0x96305c, 0x7a4a8a]);
        f.prop(false, "home_bougainvillea", [x, q.range(-0.9, 0.1) * w, G], if q.chance(0.5) { 0.0 } else { PI }, Vec3::splat(q.range(0.85, 1.25)), flowers);
    }
}

/// The ridge and both ends of a gable roof.
fn gable(f: &mut Frame, d: f32, w: f32, z: f32, rise: f32, roof: [u8; 4], wall: [u8; 4]) {
    f.prop(false, "home_ridge", [0.0, 0.0, z + rise], 0.0, vec3(1.0, w / 6.0, 1.0), roof);
    for s in [1.0f32, -1.0] {
        f.prop(false, "home_gable_end", [0.0, s * w, z], s * FRAC_PI_2, vec3(1.0, d / 5.3, rise / 2.6), wall);
    }
}

/// A row of shops, one for each front that the shader paints.
fn shops(f: &mut Frame, d: f32, w: f32, h: f32, shade: usize, sign: [u8; 4], q: &mut Rng) {
    const ONE: Vec3 = Vec3::ONE;
    const G: f32 = 0.4;
    // Some buildings hold one large shop, others a different one behind each front.
    let one = q.chance(0.35);
    let trade = q.below(4);
    let shutters = pick(q, &[0x8d9294, 0x9a9c98, 0x5f7a80, 0x8a5f4a]);
    for (_, y, c) in cells(w, 4.6) {
        let col = if one { sign } else { pick(q, &SIGNS) };
        let trade = if one { trade } else { q.below(4) };
        let shut = q.chance(0.14);
        let wide = c * 0.9 / 4.1;
        f.prop(false, if shut { "home_shutter" } else { "home_shop_front" }, [d, y, G], 0.0, vec3(1.0, wide, 1.0), if shut { col } else { shutters });
        f.prop(false, ["home_shop_sign", "home_shop_sign_cup", "home_shop_sign_scissors", "home_shop_sign_loaf"][trade], [d, y, G + 3.05], 0.0, vec3(1.0, c * 0.95 / 4.2, 1.0), col);
        match shade {
            0 => drop(f.prop(false, "home_awning", [d, y, G], 0.0, vec3(1.0, c * 0.94 / 4.4, 1.0), col)),
            1 => drop(f.prop(false, "home_canopy", [d, y, G + 2.7], 0.0, vec3(1.0, (c / 4.6).min(w * 1.88 / 4.6), 1.0), sign)),
            _ => {}
        }
        // Goods stand before the window, clear of the door.
        let x = d + 0.12;
        match q.below(10) {
            _ if shut => {}
            _ if shade == 2 => {
                f.prop(false, "home_table", [d + 1.45, y - c * 0.2, G], q.range(0.0, 6.0), ONE, [255; 4]);
                f.prop(false, "home_umbrella", [d + 1.45, y - c * 0.2, G], q.range(0.0, 0.7), ONE, col);
            }
            0..=2 => drop(f.prop(false, "home_crates", [x, y - c * 0.25, G], 0.0, ONE, [255; 4])),
            3..=4 => drop(f.prop(false, "home_goods", [x, y - c * 0.21, G], 0.0, ONE, [255; 4])),
            _ => {}
        }
    }
    // Air conditioners between the windows of the rooms above.
    let floors = ((h - 3.5) / 3.1).floor() as i32;
    let n = cells(w, 3.0).count();
    for (i, y, c) in cells(w, 3.0) {
        for k in 0..floors {
            for turn in [0.0, PI] {
                if i + 1 < n && q.chance(0.16) {
                    f.prop(false, "home_aircon", [if turn == 0.0 { d } else { -d }, y + c * 0.5, G + 3.5 + 3.1 * k as f32 + 0.9], turn, ONE, [255; 4]);
                }
            }
        }
    }
}

/// A block of flats, its colours, outline, stairs, roof and balconies chosen apart from the plain blocks above.
fn flats(f: &mut Frame, d: f32, w: f32, h: f32, q: &mut Rng) {
    const ONE: Vec3 = Vec3::ONE;
    const G: f32 = 0.4;
    let [wall, trim, second] = BLOCKS[q.below(BLOCKS.len())].map(rgb);
    let roof = pick(q, &ROOFS);
    let floors_in = |h: f32| ((h + 0.7) / 3.0).floor() as i32;
    let body = |f: &mut Frame, d: f32, mid: f32, w: f32, h: f32, col: [u8; 4]| f.put(false, Shape::Box, [0.0, mid, 0.0], [d, w], h + G, 2, col, trim);
    // What stands: half depth, middle and half width along the street, and height.
    let mut blocks = vec![(d, 0.0, w, h)];
    let form = q.weighted(&[3.0, 2.0, 1.6, 2.0, 1.6, if w > 11.0 { 1.6 } else { 0.0 }]);
    match form {
        // Two heights, side by side.
        1 => {
            let cut = q.range(-0.25, 0.3) * w;
            let low = ((h * q.range(0.5, 0.8) / 3.0).round().max(1.0) * 3.0).min(h - 2.0);
            blocks = vec![(d, (w + cut) * 0.5, (w - cut) * 0.5, h), (d * 0.9, (cut - w) * 0.5, (w + cut) * 0.5, low)];
        }
        // The top floor stands back.
        2 if h > 8.0 => {
            blocks[0].3 = h - 3.0;
            let col = if q.chance(0.5) { second } else { wall };
            f.put(false, Shape::Box, [-d * 0.15, q.range(-0.12, 0.12) * w, h - 2.6], [d * 0.72, w * 0.8], 3.0, 2, col, trim);
        }
        // Three steps along the street.
        5 => {
            let low = (h - 3.0).max(5.6);
            blocks = vec![(d, 0.0, w * 0.4, h), (d * 0.94, w * 0.7, w * 0.3, low), (d * 0.94, -w * 0.7, w * 0.3, (low - if q.chance(0.5) { 3.0 } else { 0.0 }).max(5.6))];
        }
        _ => {}
    }
    let wing = if form == 1 && q.chance(0.6) { second } else { wall };
    for (i, (d, mid, w, h)) in blocks.iter().enumerate() {
        body(f, *d, *mid, *w, *h, if i == 0 { wall } else { wing });
    }
    // Roofs.
    let edge = [trim, second, shade_u(wall, 0.85), rgb(0xf0ece2)][q.below(4)];
    match form {
        3 => {
            let rise = d.min(w) * q.range(0.3, 0.5);
            let over = q.range(0.4, 1.0);
            f.put(false, Shape::Hip, [0.0, 0.0, h + G], [d + over, w + over], rise, TILES, roof, wall);
            f.prop(false, "home_ridge_hip", [0.0, 0.0, h + G], 0.0, vec3((d + over) / 5.3, (w + over) / 6.8, rise / 2.6), roof);
        }
        4 => {
            let rise = d * q.range(0.35, 0.6);
            let sheet = q.chance(0.5);
            let col = if sheet { pick(q, &SHEETS) } else { roof };
            f.put(false, Shape::Gable, [0.0, 0.0, h + G], [d + 0.5, w + 0.4], rise, if sheet { SHEET } else { TILES }, col, wall);
            gable(f, d + 0.5, w + 0.4, h + G, rise, col, if q.chance(0.5) { second } else { wall });
        }
        _ => {
            let high = [0.5, 0.9, 1.3, 1.8][q.below(4)];
            for (i, (d, mid, w, h)) in blocks.iter().enumerate() {
                let z = h + G;
                for (at, half) in [([d - 0.1, *mid, z], [0.14, w + 0.04]), ([0.1 - d, *mid, z], [0.14, w + 0.04]), ([0.0, mid + w - 0.1, z], [*d, 0.14]), ([0.0, mid - w + 0.1, z], [*d, 0.14])] {
                    f.put(true, Shape::Box, at, half, high, PLAIN, edge, edge);
                }
                // A higher piece in the middle of the front.
                if i == 0 && q.chance(0.3) {
                    f.put(true, Shape::Box, [d - 0.1, *mid, z], [0.2, w * q.range(0.25, 0.6)], high + q.range(0.8, 1.6), PLAIN, second, second);
                }
                if q.chance(0.5) {
                    roof_deck(f, 0.0, *mid, *d, *w, z, q);
                }
            }
            if q.chance(0.4) {
                let top = blocks[0];
                let c = shade_u(wall, 0.9);
                f.put(true, Shape::Box, [-d * 0.4, top.1 + top.2 * q.range(-0.5, 0.5), top.3 + G], [1.4, 1.9], 2.4, PLAIN, c, c);
            }
        }
    }
    // The stair tower stands anywhere along the first block: flat, roofed, or a tall blade of colour.
    let (_, first, half, _) = blocks[0];
    let stair = first + if form != 5 && half > 6.0 { [0.0, 0.0, 0.5, -0.5][q.below(4)] * half } else { 0.0 };
    let (tower, colour) = (h + [1.2, 2.2, 2.6, 4.2][q.below(4)], [second, trim, shade_u(wall, 0.9)][q.below(3)]);
    f.put(false, Shape::Box, [d + 0.5, stair, 0.0], [0.7, 1.5], tower, PLAIN, colour, trim);
    let cap = q.below(4);
    match cap {
        0 => f.put(false, Shape::Hip, [d + 0.4, stair, tower], [1.15, 1.9], 1.1, TILES, roof, roof),
        1 => f.put(true, Shape::Box, [d + 0.4, stair, tower], [1.0, 1.8], 0.22, PLAIN, rgb(0xf0ece2), rgb(0xf0ece2)),
        _ => {}
    }
    // Lines that break the rhythm of the windows: a band at each floor, ribs between the rooms, or corners in another colour.
    let line = if q.chance(0.5) { rgb(0xf0ece2) } else { second };
    let lines = q.weighted(&[2.0, 2.0, 1.6, 1.4]);
    for (d, mid, w, h) in &blocks {
        match lines {
            1 => (1..=floors_in(*h)).for_each(|k| f.put(true, Shape::Box, [0.0, *mid, G + 3.0 * k as f32 - 0.18], [d + 0.09, w + 0.09], 0.22, PLAIN, line, line)),
            2 => cells(*w, 3.6).skip(1).for_each(|(_, y, c)| f.put(true, Shape::Box, [0.0, mid + y - c * 0.5, 0.0], [d + 0.24, 0.1], h + G - 0.04, PLAIN, line, line)),
            3 => [(1.0, 1.0), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0f32)].into_iter().for_each(|(a, b): (f32, f32)| f.put(true, Shape::Box, [a * (d - 0.35), mid + b * (w - 0.35), 0.0], [0.42, 0.42], h + G - 0.04, PLAIN, line, line)),
            _ => {}
        }
    }
    // Balconies: all alike, in a chessboard, in stacks, or with walls and railings by turns. Some blocks have open galleries in front.
    let solid = q.chance(0.5);
    let rail = if q.chance(0.5) { trim } else { pick(q, &GATES) };
    let pattern = q.below(5);
    let deep = q.range(0.8, 1.15);
    let gallery = q.chance(0.22);
    let frames = pick(q, &FRAMES);
    for (d, mid, w, h) in &blocks {
        for turn in [0.0, PI] {
            let x = if turn == 0.0 { *d } else { -d };
            for (i, y, c) in cells(*w, 3.6) {
                let y = mid + y;
                if turn == 0.0 && (y - stair).abs() < 1.5 + c * 0.47 {
                    continue;
                }
                if i % 2 == 1 {
                    f.prop(false, "home_window_frame", [x, y, G + 0.96], turn, vec3(1.0, c * 0.53 / 2.04, 1.38 / 1.44), frames);
                }
                if gallery && turn == 0.0 {
                    continue;
                }
                for k in 1..floors_in(*h) {
                    let z = G + 3.0 * k as f32;
                    if i % 2 == 0 {
                        let n = i as i32 / 2;
                        if pattern == 1 && (n + k) % 2 == 0 || pattern == 2 && n % 2 == 1 {
                            continue;
                        }
                        let walled = if pattern == 3 { k % 2 == 0 } else { solid };
                        let wide = c * 0.92 / 3.4;
                        f.prop(false, if walled { "home_balcony_wall" } else { "home_balcony" }, [x, y, z], turn, vec3(deep, wide, 1.0), if walled { trim } else { rail });
                        if q.chance(0.25) {
                            f.prop(false, "home_washing", [x, y, z], turn, vec3(deep, wide, 1.0), [255; 4]);
                        }
                    } else if q.chance(0.15) {
                        f.prop(false, "home_aircon", [x, y, z + 0.18], turn, ONE, [255; 4]);
                    }
                }
            }
        }
        if gallery {
            // A walkway on each side of the stairs, with a low wall.
            for (a, b) in [(mid - w, (stair - 1.5).min(mid + w)), ((stair + 1.5).max(mid - w), mid + w)] {
                if b - a > 1.5 {
                    let (y, half) = ((a + b) * 0.5, (b - a) * 0.5);
                    for k in 1..floors_in(*h) {
                        let z = G + 3.0 * k as f32;
                        f.put(true, Shape::Box, [d + 0.6, y, z - 0.16], [0.6, half], 0.16, PLAIN, line, line);
                        f.put(true, Shape::Box, [d + 1.15, y, z], [0.05, half], 0.95, PLAIN, trim, trim);
                    }
                    for y in [a + 0.15, b - 0.15] {
                        f.put(true, Shape::Box, [d + 1.1, y, 0.0], [0.12, 0.12], G + 3.0 * (floors_in(*h) - 1) as f32, PLAIN, line, line);
                    }
                }
            }
        }
    }
    let pale = shade_u(colour, 1.08);
    f.prop(false, "home_entrance", [d + 1.2, stair, G], 0.0, ONE, trim);
    for k in 1..floors_in(h) {
        f.prop(false, "home_stair_screen", [d + 1.2, stair, G + 3.0 * k as f32], 0.0, ONE, pale);
    }
    if cap > 1 {
        f.prop(false, "home_roof_tank", [d + 0.5, stair, tower], 0.0, ONE, [255; 4]);
    }
    // A second way down, on the end of the taller block.
    if form != 5 && q.chance(0.4) {
        let (_, mid, w, h) = blocks[0];
        let top = floors_in(h) - 1;
        for k in 0..top {
            f.prop(false, "home_stairs", [0.0, mid + w, G + 3.0 * k as f32], FRAC_PI_2, ONE, [255; 4]);
        }
        f.prop(false, "home_door", [1.85, mid + w, G + 3.0 * top as f32], FRAC_PI_2, vec3(0.6, 0.7, 0.94), rgb(0x5a7480));
    }
}

/// Free ground in front of an informal house and on each side of it. The numbers are drawn again from the seed as `lot` in the
/// world crate draws them, so a plot never reaches the road or the ground of the next house.
fn free_ground(b: &Building, d: f32, w: f32) -> (f32, f32) {
    let r = &mut Rng::new(b.seed);
    let (front, depth, _) = (r.range(6.0, 10.0), r.range(6.0, 9.0), r.f32());
    let (setback, gap, twist) = (r.range(1.0, 5.0), r.range(1.5, 6.0), r.range(-0.12, 0.12));
    if (front * 0.5 - w).abs() > 0.01 || (depth * 0.5 - d).abs() > 0.01 {
        return (0.8, 0.6);
    }
    (setback - 0.3 - twist.abs() * (w + gap * 0.5), gap * 0.5 - 0.12)
}

/// Door, windows and plot of a small house, and the things of daily life round it.
fn small_home(f: &mut Frame, b: &Building, d: f32, w: f32, roof: [u8; 4], wall: [u8; 4], q: &mut Rng) {
    const ONE: Vec3 = Vec3::ONE;
    let trade = b.jobs > 0;
    let frames = pick(q, &FRAMES);
    let door = pick(q, &[0x3f6a7a, 0x4a7a52, 0x8a4a3a, 0xb08a3f, 0x6b5a8a, 0x7a5c40, 0x3a5a8a]);
    let (front, side) = free_ground(b, d, w);
    let at = cells(w, 3.2).next().map_or(0.0, |(_, y, c)| y - c * 0.04);
    let behind = q.below(6);
    let g = plot(f, d, w, front, side, at, trade, behind < 2, wall, &mut Rng::new(b.seed ^ 0x9107));
    for (i, y, c) in cells(w, 3.2) {
        if i == 0 {
            f.prop(false, "home_plank_door", [d, at, g], 0.0, vec3(1.0, c * 0.32 / 1.26, 1.0), door);
        } else {
            f.prop(false, "home_window_frame", [d, y, 0.4 + 1.01], 0.0, vec3(0.8, c * 0.32 / 2.04, 0.6), frames);
        }
    }
    if front > 1.3 && !trade && q.chance(0.45) {
        f.prop(false, "home_lean_to", [d, at + 0.95, g], 0.0, vec3((front / 1.95).min(1.0), 1.0, 1.0), roof);
    }
    if trade {
        // A few of these homes sell vegetables from the front.
        f.prop(false, "home_crates", [d + 0.05, w - 1.6, g], 0.0, vec3(0.9, 0.8, 0.9), [255; 4]);
        let cloth = pick(q, &SIGNS);
        f.prop(false, "home_umbrella", [d + 0.9, w - 1.7, g], 0.2, vec3(0.8, 0.8, 0.9), cloth);
    } else if q.chance(0.4) {
        f.prop(false, "home_bucket", [d + 0.05, w - 1.0, g], 0.0, ONE, [255; 4]);
    }
    match behind {
        0 | 1 => drop(f.prop(false, "home_washing_line", [-d - 1.4, q.range(-0.2, 0.2) * w, g], q.range(-0.15, 0.15), vec3(1.0, (w / 2.4).min(1.0), 1.0), [255; 4])),
        2 if side > 1.0 => drop(f.prop(false, "home_woodpile", [q.range(-0.25, 0.2) * d, w, g], FRAC_PI_2, ONE, [255; 4])),
        2 | 3 => drop(f.prop(false, "home_woodpile", [-d, q.range(-0.4, 0.4) * w, g], PI, ONE, [255; 4])),
        _ => {}
    }
    if q.chance(0.2) {
        f.prop(false, "home_dish", [-d * 0.3, -w, 0.4 + 1.75], -FRAC_PI_2, Vec3::splat(0.85), [255; 4]);
    }
}

/// The plot of a small house: swept earth, a path, a fence on some sides, and trees, a vegetable bed or a latrine in the corners.
/// Returns the height of its ground. Earth, path and latrine are plain solids, which cost no draw calls of their own.
#[allow(clippy::too_many_arguments)]
fn plot(f: &mut Frame, d: f32, w: f32, front: f32, side: f32, door: f32, trade: bool, washing: bool, wall: [u8; 4], q: &mut Rng) -> f32 {
    if assets::prop("home_fence_reed").is_none() || q.chance(0.1) {
        return 0.4;
    }
    let earth = q.chance(0.8);
    let g = if earth { q.range(0.45, 0.5) } else { 0.4 };
    let (x0, x1, y1) = (-d - 2.9, d + front, w + side);
    let flat = |f: &mut Frame, near: bool, x: [f32; 2], y: [f32; 2], top: f32, style: u32, c: [u8; 4], c2: [u8; 4]| {
        f.put(near, Shape::Box, [(x[0] + x[1]) * 0.5, (y[0] + y[1]) * 0.5, 0.1], [(x[1] - x[0]) * 0.5, (y[1] - y[0]) * 0.5], top - 0.1, style, c, c2)
    };
    if earth {
        let c = pick(q, &YARDS);
        // Seen from far away as well: it is what makes a plot of the bare land.
        flat(f, false, [x0, x1], [-y1, y1], g, PLAIN, c, c);
    }
    if front > 1.2 && q.chance(0.75) {
        let c = pick(q, &[0xd8c4a4, 0xb5ab9c, 0x9c5f48, 0x8d8272]);
        if q.chance(0.35) {
            // Stepping stones.
            let n = ((front - 0.6) / 0.7) as i32;
            (0..n).for_each(|i| flat(f, true, [d + 0.8 + 0.7 * i as f32, d + 1.25 + 0.7 * i as f32], [door - 0.3, door + 0.3], g + 0.05, PLAIN, c, c));
        } else {
            let half = q.range(0.4, 0.65);
            flat(f, true, [d + 0.5, x1], [door - half, door + half], g + 0.03, PLAIN, c, c);
        }
    }
    // Fences. The next house may bring one for the side towards it.
    let kinds = ["home_fence_reed", "home_fence_block", "home_fence_sheet", "home_hedge", ""];
    let main = kinds[q.weighted(&[2.4, 2.6, 2.0, 3.4, 0.8])];
    let other = if q.chance(0.3) { kinds[q.below(4)] } else { main };
    let paint = pick(q, &SHEETS);
    // Bare blocks, or limewash.
    let blocks = pick(q, &[0x958d80, 0x958d80, 0x8a8072, 0x5f8d92, 0xa65f4a, 0x8a9a62, 0xd2c8b4, 0x6f86a6]);
    let high = q.range(0.8, 1.1);
    let fence = |f: &mut Frame, name: &str, a: [f32; 2], b: [f32; 2]| {
        let (size, col) = match name {
            "" => return,
            "home_hedge" => (vec2(0.75, high), rgb(0x7a7a60)),
            "home_fence_block" => (vec2(1.0, high), blocks),
            "home_fence_sheet" => (vec2(1.0, high), paint),
            _ => (vec2(1.0, high), [255; 4]),
        };
        run(f, name, a, b, 0.4, size, col);
    };
    let (fx, fy) = (x1 - 0.12, y1 - 0.12);
    if q.chance(0.8) {
        fence(f, main, [x0 + 0.1, fy], [x0 + 0.1, -fy]);
    }
    if side > 0.55 && q.chance(0.7) {
        fence(f, other, [fx, fy], [x0 + 0.1, fy]);
    }
    if side > 0.55 && q.chance(0.35) {
        fence(f, main, [x0 + 0.1, -fy], [fx, -fy]);
    }
    if front > 1.5 && !trade && q.chance(0.65) {
        // A gap before the door.
        for (a, b) in [(-fy, door - 0.75), (door + 0.75, fy)] {
            if b - a > 0.7 {
                fence(f, main, [fx, a], [fx, b]);
            }
        }
    }
    // What stands in the two corners behind the house, and in front beside the window.
    let green = |q: &mut Rng| pick(q, &[0x80807a, 0x8a8468, 0x707a64, 0x94866a]);
    for s in [1.0f32, -1.0] {
        let (x, y) = (-d - 1.55, s * (y1 - 1.25));
        if washing && y.abs() < 3.3 {
            continue;
        }
        match q.weighted(&[4.4, 1.8, 1.8, 1.3, 1.0]) {
            0 => drop(f.prop(false, "home_tree", [x, y, g], q.range(0.0, 6.0), vec3(1.0, 1.0, q.range(0.8, 1.15)) * q.range(0.85, 1.25), green(q))),
            1 => drop(f.prop(false, "home_banana", [x, y, g], q.range(0.0, 6.0), Vec3::splat(q.range(0.75, 1.05)), green(q))),
            2 => {
                // A latrine or store of blocks or sheets, its door towards the house.
                let c = if q.chance(0.5) { shade_u(wall, 0.92) } else { pick(q, &SHEETS) };
                let tin = pick(q, &SHEETS);
                f.put(true, Shape::Box, [x, y, 0.1], [0.62, 0.62], g + 1.95, PLAIN, c, c);
                f.put(true, Shape::Box, [x, y, g + 2.05], [0.8, 0.78], 0.07, SHEET, tin, tin);
                f.plain(true, [x + 0.62, y, g], [0.03, 0.34], 1.7, 0x5a4636);
            }
            3 => flat(f, true, [x - 1.1, x + 1.0], [y - 1.0, y + 1.0], g + 0.09, crate::yards::CROPS, rgb(0x6b4a33), rgb(0x5f8a3a)),
            _ => {}
        }
    }
    if front > 2.6 && w > 3.6 && q.chance(0.4) {
        f.prop(false, "home_tree", [d + front - 1.35, w + side - 1.35, g], q.range(0.0, 6.0), Vec3::splat(q.range(0.7, 0.95)), green(q));
    }
    g
}

/// Thatch, and a deck laid for guests.
fn lodge(f: &mut Frame, d: f32, w: f32, h: f32, q: &mut Rng) {
    const ONE: Vec3 = Vec3::ONE;
    const G: f32 = 0.4;
    let (z, rise) = (h * 0.7 + 0.2, h * 0.62);
    let (rd, rw) = (d + 1.1, w + 1.1);
    f.prop(false, "home_thatch_ridge", [0.0, 0.0, z], 0.0, vec3(rd / 6.4, rw / 8.0, rise / 2.8), [255; 4]);
    for (turn, out, long) in [(0.0, rd, rw), (PI, rd, rw), (FRAC_PI_2, rw, rd), (-FRAC_PI_2, rw, rd)] {
        let v = Vec2::from_angle(turn) * out;
        f.prop(false, "home_thatch_edge", [v.x, v.y, z], turn, vec3(1.0, long / 7.0, (rise / out / 0.65).clamp(0.6, 1.2)), [255; 4]);
    }
    let cloth = pick(q, &[0xe0d8c4, 0xb8623c, 0x5f7a5a, 0xc8a050]);
    for s in [1.0f32, -1.0] {
        let y = s * w * 0.5;
        f.prop(false, "home_table", [d + 1.75, y, G + 0.65], q.range(0.0, 6.0), ONE, [255; 4]);
        if q.chance(0.7) {
            f.prop(false, "home_umbrella", [d + 1.9, y, G + 0.65], q.range(0.0, 0.7), ONE, cloth);
        }
    }
    if q.chance(0.5) {
        let x = d * 0.25;
        f.prop(false, "home_chimney", [-x, w * 0.15, z + rise * (1.0 - x / rd) - 1.3], 0.0, ONE, [255; 4]);
    }
    if q.chance(0.5) {
        f.prop(false, "home_tank", [-d - 2.0, w * 0.6, G], 0.0, ONE, rgb(0x2f5f44));
    }
}
