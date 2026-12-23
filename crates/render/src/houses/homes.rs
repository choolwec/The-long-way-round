//! Homes and shops: informal houses (0), houses (1), flats (2), shops (3) and lodges (7).
use super::*;

pub(super) fn build(f: &mut Frame, b: &Building, d: f32, w: f32, h: f32, r: &mut Rng) {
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
