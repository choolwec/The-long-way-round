//! The centre and the works: offices (4), towers (5) and industry (6).
use super::*;

pub(super) fn build(f: &mut Frame, b: &Building, d: f32, w: f32, h: f32, r: &mut Rng) {
    match b.style {
        4 => {
            let wall = pick(r, &STONE);
            let trim = pick(r, &TOWERS);
            match r.below(5) {
                0 if h > 14.0 => {
                    // Steps back twice on the way up.
                    let (a, b) = ((h * 0.5 / 3.4).round() * 3.4 + 0.4, (h * 0.8 / 3.4).round() * 3.4 + 0.4);
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], a, 4, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.08, 0.0, a - 0.4], [d * 0.84, w * 0.84], b - a, 4, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.16, 0.0, b - 0.8], [d * 0.62, w * 0.62], h - b + 1.2, 4, wall, trim);
                    roof_deck(f, d * 0.88, 0.0, d * 0.1, w * 0.9, a, r);
                }
                1 if w > 7.0 => {
                    // Two wings either side of a glass stair.
                    let g = pick(r, &TOWERS);
                    for s in [1.0f32, -1.0] {
                        f.put(false, Shape::Box, [0.0, s * w * 0.58, 0.0], [d, w * 0.42], h + 0.4, 4, wall, trim);
                    }
                    f.put(false, Shape::Box, [-d * 0.1, 0.0, 0.0], [d * 0.86, w * 0.18], h + 2.6, 5, g, wall);
                }
                2 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 4, wall, trim);
                    roof_deck(f, 0.0, 0.0, d, w, h + 0.4, r);
                }
                3 if h > 10.0 => {
                    let g = pick(r, &TOWERS);
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h * 0.8, 4, wall, trim);
                    f.put(false, Shape::Box, [0.0, 0.0, h * 0.8], [d * 0.94, w * 0.94], h * 0.2, 5, g, wall);
                    roof_kit(f, d * 0.94, w * 0.94, h, wall, r);
                }
                _ => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 4, wall, trim);
                    roof_kit(f, d, w, h + 0.4, wall, r);
                }
            }
        }
        5 => {
            let glass = pick(r, &TOWERS);
            let stone = pick(r, &STONE);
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
                    let g2 = pick(r, &TOWERS);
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
                roof_kit(f, d * 0.84, w * 0.84, h, stone, r);
            }
        }
        6 => {
            let wall = pick(r, &[0x9fa9ad, 0xb0a892, 0x7d93a3, 0xa3a69c, 0x8c9c8a]);
            let trim = pick(r, &[0x35586f, 0x7a4030, 0x3f6a50, 0x55585c]);
            f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 6, wall, trim);
            f.put(false, Shape::Gable, [0.0, 0.0, h + 0.4], [d + 0.2, w + 0.2], (d * 0.16).clamp(1.0, 3.5), SHEET, shade_u(wall, 0.92), trim);
            if r.chance(0.35) {
                f.put(false, Shape::Drum, [-d * 0.6, w * 0.7, 0.0], [1.0, 1.0], h * 2.1, PLAIN, rgb(0xa8a099), rgb(0xa8a099));
            }
            for i in 0..r.int(1, 3) {
                f.plain(true, [0.0, -w * 0.6 + i as f32 * w * 0.5, h + d * 0.12], [0.8, 0.8], 1.4, 0x8b9094);
            }
            f.put(true, Shape::Box, [d + 5.0, w * 0.6, 0.35], [2.4, 1.2], 2.6, SHEET, pick(r, &[0xb0452f, 0x2f6a9a, 0x3f8a5a, 0xc08a2f]), rgb(0x444444));
        }
        _ => {}
    }
}
