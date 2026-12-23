//! The centre and the works: offices (4), towers (5) and industry (6).
//! The solids and their painted fronts are drawn in any case. Detailed props are added to them, or stand in for small solids;
//! what is chosen for them comes from numbers of its own, so that no town changes its look.
use super::*;
use std::f32::consts::{FRAC_PI_2, PI};

/// Height of the ground in a building's own measure, which starts below it.
const FOOT: f32 = 0.4;
const NONE: [u8; 4] = [255; 4];

pub(super) fn build(f: &mut Frame, b: &Building, d: f32, w: f32, h: f32, r: &mut Rng) {
    let own = &mut Rng::new(b.seed ^ 0xce47e);
    match b.style {
        4 => {
            let mut wall = pick(r, &STONE);
            let trim = pick(r, &TOWERS);
            // Half of them in other paint and stone than grey, when there are detailed models.
            if assets::prop("centre_parapet").is_some() && own.chance(0.5) {
                wall = pick(own, &[0xdccaa8, 0xe8e0ce, 0xb48a74, 0xc8ae88, 0xd2d6d2, 0xd8b89c]);
            }
            match r.below(5) {
                0 if h > 14.0 => {
                    // Steps back twice on the way up.
                    let (a, b) = ((h * 0.5 / 3.4).round() * 3.4 + 0.4, (h * 0.8 / 3.4).round() * 3.4 + 0.4);
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], a, 4, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.08, 0.0, a - 0.4], [d * 0.84, w * 0.84], b - a, 4, wall, trim);
                    f.put(false, Shape::Box, [-d * 0.16, 0.0, b - 0.8], [d * 0.62, w * 0.62], h - b + 1.2, 4, wall, trim);
                    roof_deck(f, d * 0.88, 0.0, d * 0.1, w * 0.9, a, r);
                    front(f, d, w, a, wall, own);
                    parapet(f, [0.0, 0.0], d, w, a, wall);
                    parapet(f, [-d * 0.08, 0.0], d * 0.84, w * 0.84, b - 0.4, wall);
                    let top = Frame { o: f.o - (f.x * d * 0.16).extend(0.0), ..Frame { out: &mut *f.out, ..*f } };
                    roof_kit_of(top, d * 0.62, w * 0.62, h + 0.4, wall);
                }
                1 if w > 7.0 => {
                    // Two wings either side of a glass stair.
                    let g = pick(r, &TOWERS);
                    for s in [1.0f32, -1.0] {
                        f.put(false, Shape::Box, [0.0, s * w * 0.58, 0.0], [d, w * 0.42], h + 0.4, 4, wall, trim);
                    }
                    f.put(false, Shape::Box, [-d * 0.1, 0.0, 0.0], [d * 0.86, w * 0.18], h + 2.6, 5, g, wall);
                    f.prop(false, "centre_entrance", [d, 0.0, FOOT], 0.0, vec3(1.0, (0.16 * w + 0.35) / 2.95, 1.0), wall);
                    for s in [1.0f32, -1.0] {
                        parapet(f, [0.0, s * w * 0.58], d, w * 0.42, h + 0.4, wall);
                        ribs(f, [d, s * w * 0.58], w * 0.42, 0.0, 2.4, FOOT + 3.65, h + 0.3, 2, 0.6, wall);
                        cornice(f, [d, s * w * 0.58], w * 0.42, 0.0, h - 0.25, 1.35, wall);
                        if d > 7.0 {
                            units(f, [d * 0.35, s * w * 0.62], [d * 0.4, w * 0.2], h + 0.4, 3, own);
                        }
                    }
                    f.prop(true, "centre_lift_house", [-d * 0.5, w * 0.62, h + 0.4], 0.0, Vec3::splat((w * 0.13).clamp(0.6, 1.0)), wall);
                }
                2 => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 4, wall, trim);
                    roof_deck(f, 0.0, 0.0, d, w, h + 0.4, r);
                    front(f, d, w, h + 0.4, wall, own);
                }
                3 if h > 10.0 => {
                    let g = pick(r, &TOWERS);
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h * 0.8, 4, wall, trim);
                    f.put(false, Shape::Box, [0.0, 0.0, h * 0.8], [d * 0.94, w * 0.94], h * 0.2, 5, g, wall);
                    roof_kit(f, d * 0.94, w * 0.94, h, wall, r);
                    front(f, d, w, h * 0.8, wall, own);
                }
                _ => {
                    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], h + 0.4, 4, wall, trim);
                    roof_kit(f, d, w, h + 0.4, wall, r);
                    front(f, d, w, h + 0.4, wall, own);
                    // A large picture along the front of some roofs.
                    if w > 8.0 && own.chance(0.3) {
                        let k = (w * 0.9 / 5.2).min(1.15);
                        f.prop(true, ["centre_billboard", "centre_billboard_2"][own.below(2)], [d - 1.7 * k, 0.0, h + 0.4], 0.0, Vec3::splat(k), NONE);
                    }
                }
            }
        }
        5 if assets::prop("centre_parapet").is_some() => tower(f, b, d, w, h, own),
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
            let pitch = (d * 0.16).clamp(1.0, 3.5);
            let saw = own.chance(0.34) && assets::prop("centre_sawtooth_roof").is_some();
            if saw {
                let n = (w / 4.0).round().max(1.0);
                for k in 0..n as i32 {
                    let y = -w + (k as f32 + 0.5) * 2.0 * w / n;
                    f.prop(true, "centre_sawtooth_roof", [0.0, y, h + 0.4], 0.0, vec3((d + 0.15) / 10.0, w / n / 4.0, 1.0), shade_u(wall, 0.95));
                }
            } else {
                f.put(false, Shape::Gable, [0.0, 0.0, h + 0.4], [d + 0.2, w + 0.2], pitch, SHEET, shade_u(wall, 0.92), trim);
            }
            if r.chance(0.35) && !f.prop(true, "centre_chimney_stack", [-d * 0.6, w * 0.7, 0.0], 0.0, vec3(1.0, 1.0, h * 2.1 / 20.0), NONE) {
                f.put(false, Shape::Drum, [-d * 0.6, w * 0.7, 0.0], [1.0, 1.0], h * 2.1, PLAIN, rgb(0xa8a099), rgb(0xa8a099));
            }
            for i in 0..r.int(1, 3) {
                let y = -w * 0.6 + i as f32 * w * 0.5;
                if !saw && !f.prop(false, "centre_vent", [0.0, y, h + 0.4 + pitch], 0.0, Vec3::ONE, NONE) {
                    f.plain(true, [0.0, y, h + d * 0.12], [0.8, 0.8], 1.4, 0x8b9094);
                }
            }
            let c = pick(r, &[0xb0452f, 0x2f6a9a, 0x3f8a5a, 0xc08a2f]);
            // One door in each of the bays that the front is painted with; the container stands between two.
            let n = (w * 2.0 / 9.0).floor().max(1.0);
            let bay = 2.0 * w / n;
            let gap = ((w * 1.6 / bay).round() * bay - w).min(w - 1.4);
            if !f.prop(false, "centre_container", [d + 5.0, gap, FOOT], 0.0, Vec3::ONE, c) {
                f.put(true, Shape::Box, [d + 5.0, w * 0.6, 0.35], [2.4, 1.2], 2.6, SHEET, c, rgb(0x444444));
            }
            for k in 0..n as i32 {
                f.prop(false, "centre_loading_dock", [d, -w + (k as f32 + 0.5) * bay, FOOT], 0.0, vec3(1.0, bay * 0.5 / 4.3, 1.0), trim);
            }
            match own.below(5) {
                // Pipes down one side, or a silo or two with a conveyor.
                0 | 1 => {
                    let n = ((d * 2.0 - 6.0) / 6.0).floor().clamp(1.0, 4.0);
                    for k in 0..n as i32 {
                        f.prop(false, "centre_pipes", [-d + 4.0 + k as f32 * 6.0, w + 1.45, FOOT], 0.0, Vec3::ONE, NONE);
                    }
                }
                2 | 3 => {
                    let k = (h / 9.0).clamp(1.0, 1.4);
                    let size = vec3(0.74, 0.74, 0.92 * k);
                    f.prop(true, "centre_silo", [-d + 3.0, w + 1.95, FOOT], FRAC_PI_2, size, NONE);
                    if own.chance(0.6) {
                        f.prop(true, "centre_silo", [-d - 1.0, w + 1.95, FOOT], FRAC_PI_2, size, NONE);
                    }
                    f.prop(true, "centre_conveyor", [-d + 11.0, w + 1.95, FOOT], 0.0, vec3(1.0, 1.0, k), NONE);
                }
                _ => {}
            }
        }
        _ => {}
    }
}

/// How far apart towers are told from each other, in metres, and how many characters there are.
const PATCH: f32 = 25.0;
const CHARACTERS: i32 = 13;

/// A tower with a character of its own that can be told from two kilometres away: its colour, its large lines and its top.
/// The character comes from the place, in a pattern that repeats only after some 80 m, and then in the other of its two
/// dresses, so that no two neighbours are alike.
/// What is meant to be seen from afar is wide and made of plain solids; props are for the tops and for near by.
fn tower(f: &mut Frame, b: &Building, d: f32, w: f32, h: f32, own: &mut Rng) {
    let p = (b.obb.c / PATCH).floor();
    let place = (p.x as i32 + 21 * p.y as i32).rem_euclid(2 * CHARACTERS);
    let second = place >= CHARACTERS;
    let low = 9.0f32.min(h * 0.3);
    let (a, e) = (d * 0.84, w * 0.84);
    // The colour of the first or the second dress, a little lighter or darker from one tower to the next.
    let tone = own.range(0.95, 1.05);
    let two = |c: [u32; 2]| shade_u(rgb(c[second as usize]), tone);
    let s = if own.chance(0.5) { 1.0 } else { -1.0 };
    match place % CHARACTERS {
        // Piers from top to bottom over dark glass.
        0 => {
            let wall = two([0xf0ece0, 0xc6a88c]);
            podium(f, d, w, low, wall, own);
            f.put(false, Shape::Box, [0.0, 0.0, low], [a, e], h - low, 5, two([0x33424c, 0x4a3c30]), rgb(0x59666c));
            piers(f, [a, e], low, h + 2.2, 5.6, 0.75, 0.6, wall);
            f.put(false, Shape::Box, [0.0, 0.0, h + 1.2], [a + 0.6, e + 0.6], 1.4, PLAIN, wall, wall);
            deck(f, Shape::Box, 0.0, [a, e], h + 2.6);
            if second {
                plant_room(f, [-a * 0.15, 0.0], a * 0.5, e * 0.6, h + 2.6, 5.0, rgb(0xb9b6ac));
                spike(f, [-a * 0.15, e * 0.3], h + 7.6, h * 0.16, wall);
            } else {
                f.prop(true, "centre_vault", [0.0, 0.0, h + 2.6], 0.0, vec3(a * 0.088, e * 0.088, 1.0), wall);
            }
        }
        // Nearly black glass in a frame, with a pointed or a flat top.
        1 => {
            let (glass, frame) = (two([0x20262c, 0x2a3a34]), two([0xe9e3d4, 0xb89f7c]));
            podium(f, d, w, low, rgb(0x6d6a66), own);
            let mid = low + (h - low) * if second { 0.62 } else { 0.8 };
            let q = if second { 0.76 } else { 0.66 };
            f.put(false, Shape::Box, [0.0, 0.0, low], [a, e], mid - low, 5, glass, shade_u(frame, 0.65));
            corners(f, [a, e], low, mid + 1.2, 1.1, frame);
            bands(f, false, [a + 0.35, e + 0.35], low + 14.4, mid - 4.0, 18.0, 1.7, frame);
            f.put(false, Shape::Box, [0.0, 0.0, mid], [a + 0.5, e + 0.5], 1.7, PLAIN, frame, frame);
            f.put(false, Shape::Box, [0.0, 0.0, mid], [a * q, e * q], h - mid, 5, glass, frame);
            corners(f, [a * q, e * q], mid, h + 1.0, 0.8, frame);
            f.put(false, Shape::Box, [0.0, 0.0, h], [a * q + 0.4, e * q + 0.4], 1.4, PLAIN, frame, frame);
            if second {
                deck(f, Shape::Box, 0.0, [a * q, e * q], h + 1.4);
                plant_room(f, [0.0, 0.0], a * 0.4, e * 0.4, h + 1.4, 4.4, frame);
            } else {
                f.put(false, Shape::Hip, [0.0, 0.0, h + 1.4], [a * 0.5, e * 0.5], h * 0.09, SHEET, rgb(0x3a4248), frame);
                spike(f, [0.0, 0.0], h * 1.06 + 1.4, h * 0.2, frame);
            }
            units(f, [a * (q + 1.0) * 0.5, 0.0], [0.5, e * 0.6], mid + 1.7, 4, own);
        }
        // Pale floors and dark ribbons of glass, square or rounded.
        2 => {
            let pale = two([0xf0ede4, 0xdac6a2]);
            podium(f, d, w, low, pale, own);
            let shape = if second { Shape::Drum } else { Shape::Box };
            let glass = two([0x3a4a52, 0x40504a]);
            f.put(false, shape, [0.0, 0.0, low], [a, e], h - low, 5, glass, glass);
            bands(f, second, [a + 0.5, e + 0.5], low + 0.2, h - 1.0, 3.6, 1.5, pale);
            f.put(false, shape, [0.0, 0.0, h - 0.2], [a + 0.5, e + 0.5], 1.6, PLAIN, pale, pale);
            deck(f, shape, 0.0, [a - 0.1, e - 0.1], h + 1.4);
            // Lifts in a blind shaft at the back that stands above the roof.
            f.put(false, Shape::Box, [-a * 0.8, 0.0, low], [a * 0.3, e * 0.34], h - low + 8.5, PLAIN, pale, pale);
            f.prop(true, "centre_plant", [a * 0.3, -e * 0.1, h + 1.4], 0.0, Vec3::splat((e / 9.0).min(1.0)), NONE);
            if !second {
                f.prop(true, "centre_mast", [-a * 0.8, 0.0, h + 8.5], 0.0, vec3(1.0, 1.0, 0.7), NONE);
                f.prop(false, "centre_cleaning_crane", [a + 0.5, e * 0.5, h + 1.4], 0.0, Vec3::splat(0.9), NONE);
            }
        }
        // A slab of bronze or dark green glass against a stone wall.
        3 => {
            let stone = two([0xd8c6a4, 0xece8dc]);
            podium(f, d, w, low, stone, own);
            let (glass, dark) = (two([0x8c7256, 0x4f7264]), two([0x4e4034, 0x2e403a]));
            f.put(false, Shape::Box, [0.0, s * w * 0.1, low], [a * 0.86, w * 0.78], h - low, 5, glass, dark);
            let n = (w * 1.56 / 4.6).round();
            for i in 1..n as i32 {
                let y = s * w * 0.1 + w * 0.78 * (i as f32 * 2.0 / n - 1.0);
                f.put(false, Shape::Box, [0.0, y, low], [a * 0.86 + 0.5, 0.3], h - low, PLAIN, dark, dark);
            }
            f.put(false, Shape::Box, [0.0, -s * w * 0.76, low], [a * 0.98, w * 0.12], h - low + 5.0, PLAIN, stone, stone);
            // A slot of glass for the stairs up the blind wall.
            f.put(false, Shape::Box, [0.0, -s * w * 0.76, low], [1.6, w * 0.12 + 0.12], h - low, 5, dark, stone);
            f.put(false, Shape::Box, [0.0, s * w * 0.1, h], [a * 0.86 + 0.5, w * 0.78 + 0.5], 1.5, PLAIN, dark, stone);
            deck(f, Shape::Box, s * w * 0.1, [a * 0.86 - 0.2, w * 0.78 - 0.2], h + 1.5);
            if w > 9.0 {
                f.prop(true, "centre_sign_2", [a * 0.6, s * w * 0.1, h + 1.5], 0.0, Vec3::splat(w * 0.7 / 8.0), NONE);
            }
            f.prop(true, "centre_plant", [-a * 0.35, s * w * 0.1, h + 1.5], PI, Vec3::splat((w * 0.09).min(1.0)), NONE);
        }
        // Green or silver glass with a sloping top.
        4 => {
            let (glass, bars) = (two([0x5c9680, 0xb2c0c2]), two([0xe4ebe2, 0x5f6b6e]));
            podium(f, d, w, low, two([0xd2cdbf, 0xb9b4a6]), own);
            let top = low + (h - low) * 0.86;
            f.put(false, Shape::Box, [0.0, 0.0, low], [a, e], top - low, 5, glass, bars);
            if second {
                // Rounded corners towards the street.
                let n = ((top - low) / 10.8).round().max(1.0);
                for (y, turn) in [(e, 0.0), (-e, -FRAC_PI_2)] {
                    for k in 0..n as i32 {
                        f.prop(true, "centre_corner_glass", [a, y, low + k as f32 * (top - low) / n], turn, vec3(1.0, 1.0, (top - low) / n / 10.8), rgb(0xe4ebe8));
                    }
                }
            } else {
                corners(f, [a, e], low, top + 0.6, 0.6, bars);
            }
            let turn = own.below(4) as f32 * FRAC_PI_2;
            let (x, y) = if turn.sin().abs() > 0.5 { (e, a) } else { (a, e) };
            f.prop(true, "centre_slope", [0.0, 0.0, top], turn, vec3(x / 10.0, y / 10.0, h * 0.022), shade_u(glass, 0.9));
        }
        // Round, in golden or smoked glass, with rings of stone.
        5 => {
            let q = d.min(w) * 0.9;
            let stone = two([0xe4d7ba, 0xc29a82]);
            podium(f, d, w, low, stone, own);
            f.put(false, Shape::Drum, [0.0, 0.0, low], [q, q], h - low, 5, two([0xc2ab7c, 0x4c4440]), two([0xe6dabd, 0xa89080]));
            bands(f, true, [q + 0.4, q + 0.4], low + 10.8, h - 6.0, if second { 7.2 } else { 10.8 }, if second { 2.2 } else { 1.2 }, stone);
            f.put(false, Shape::Drum, [0.0, 0.0, h], [q * 1.07, q * 1.07], 2.0, PLAIN, stone, stone);
            deck(f, Shape::Drum, 0.0, [q, q], h + 2.0);
            if !second {
                f.prop(true, "centre_dome", [0.0, 0.0, h + 2.0], 0.0, Vec3::splat(q * 0.085), rgb(0x6fa08c));
            } else if own.chance(0.4) {
                f.prop(true, "centre_helipad", [0.0, 0.0, h + 2.0], own.below(8) as f32 * 0.785, Vec3::splat(q / 7.9), NONE);
            } else {
                f.put(false, Shape::Drum, [0.0, 0.0, h + 2.0], [q * 0.62, q * 0.62], 7.2, 5, rgb(0x5c4a34), stone);
                f.put(false, Shape::Drum, [0.0, 0.0, h + 9.2], [q * 0.68, q * 0.68], 1.0, PLAIN, stone, stone);
                spike(f, [0.0, 0.0], h + 10.2, h * 0.17, stone);
            }
        }
        // Deep blue or sea-green glass in three steps, with a screen of blades on top.
        6 => {
            let glass = two([0x4a6482, 0x47736f]);
            let pale = two([0xdfe5e8, 0xe6dfca]);
            podium(f, d, w, low, two([0xb4b8ba, 0xd4ccb8]), own);
            let (z1, z2) = if second { (low + (h - low) * 0.38, low + (h - low) * 0.7) } else { (low + (h - low) * 0.55, low + (h - low) * 0.82) };
            for (q, z0, z) in [(0.88, low, z1), (0.74, z1, z2), (0.58, z2, h)] {
                f.put(false, Shape::Box, [0.0, 0.0, z0], [d * q, w * q], z - z0, 5, glass, pale);
                f.put(false, Shape::Box, [0.0, 0.0, z - 0.6], [d * q + 0.35, w * q + 0.35], 1.8, PLAIN, pale, pale);
            }
            deck(f, Shape::Box, 0.0, [d * 0.58, w * 0.58], h + 1.2);
            f.prop(true, "centre_crown", [0.0, 0.0, h + 1.2], 0.0, vec3(d * 0.058, w * 0.058, 1.2), pale);
            units(f, [d * 0.3, 0.0], [0.5, w * 0.35], h + 1.3, 4, own);
            spike(f, [0.0, 0.0], h + 1.2, h * 0.14 + 6.0, pale);
        }
        // Brick with stone bands: two shoulders, a tall middle and a steep roof.
        7 => {
            let (brick, trim) = (two([0xa06f58, 0xc6a878]), two([0xeadfc8, 0x8a5c48]));
            podium(f, d, w, low, trim, own);
            let (top, foot) = (low + (h - low) * if second { 0.84 } else { 0.68 }, low - 3.9);
            f.put(false, Shape::Box, [0.0, 0.0, foot], [a, e], top - foot, 3, brick, trim);
            f.put(false, Shape::Box, [0.0, 0.0, foot], [a * 1.05, e * 0.56], h - foot, 3, brick, trim);
            for z in [low + (top - low) * 0.33, low + (top - low) * 0.66, top - 0.8] {
                f.put(false, Shape::Box, [0.0, 0.0, z], [a + 0.3, e + 0.3], 1.3, PLAIN, trim, trim);
            }
            f.put(false, Shape::Box, [0.0, 0.0, h - 0.6], [a * 1.05 + 0.5, e * 0.56 + 0.5], 1.6, PLAIN, trim, trim);
            parapet(f, [0.0, 0.0], a, e, top, brick);
            f.put(false, Shape::Hip, [0.0, 0.0, h + 1.0], [a * 1.05, e * 0.56], h * 0.13, SHEET, two([0x5f9a86, 0x4a5258]), trim);
            spike(f, [0.0, 0.0], h * 1.11, h * 0.09, trim);
            for side in [1.0f32, -1.0] {
                units(f, [0.0, side * e * 0.78], [a * 0.6, 0.4], top, 3, own);
            }
        }
        // Sandstone or limestone in steps, with a pointed top.
        8 => {
            let (stone, trim) = (two([0xd2b890, 0xc9c6bc]), two([0xf2e6cc, 0xf2f1ea]));
            podium(f, d, w, low, stone, own);
            let (z1, z2) = (low + (h - low) * 0.6, low + (h - low) * 0.84);
            for (q, z0, z) in [(0.86, low, z1), (0.7, z1, z2), (0.54, z2, h)] {
                f.put(false, Shape::Box, [0.0, 0.0, z0 - 3.9], [d * q, w * q], z - z0 + 3.9, 3, stone, trim);
                piers(f, [d * q, w * q], z0, z + 2.0, 6.2, 0.7, 0.45, trim);
                parapet(f, [0.0, 0.0], d * q, w * q, z, trim);
            }
            if second {
                f.put(false, Shape::Box, [0.0, 0.0, h], [d * 0.36, w * 0.36], h * 0.06, 3, trim, stone);
                f.put(false, Shape::Hip, [0.0, 0.0, h * 1.06], [d * 0.38, w * 0.38], h * 0.2, SHEET, rgb(0x5c6a70), stone);
            } else {
                f.prop(true, "centre_crown_2", [0.0, 0.0, h], 0.0, vec3(d * 0.05, w * 0.05, (d + w) * 0.032), stone);
            }
        }
        // Raw or whitewashed concrete: two blind shafts and a wider head.
        9 => {
            let grey = two([0xa29d94, 0xe2ddd0]);
            podium(f, d, w, low, grey, own);
            let head = h - if second { 18.0 } else { 10.8 };
            f.put(false, Shape::Box, [0.0, 0.0, low], [a * 0.84, e * 0.9], head - low, 4, grey, shade_u(grey, 0.55));
            for side in [1.0f32, -1.0] {
                f.put(false, Shape::Box, [0.0, side * e * 0.9, low], [a * 0.36, e * 0.16], h - low + 6.0, PLAIN, shade_u(grey, 1.08), grey);
            }
            f.put(false, Shape::Box, [0.0, 0.0, head], [a * 1.1, e], h - head, 5, two([0x2a2e30, 0x7a6248]), grey);
            for z in [head - 0.8, h - 0.4] {
                f.put(false, Shape::Box, [0.0, 0.0, z], [a * 1.1 + 0.4, e + 0.4], 1.8, PLAIN, grey, grey);
            }
            deck(f, Shape::Box, 0.0, [a * 1.1, e], h + 1.4);
            roof_kit_of(Frame { out: &mut *f.out, ..*f }, a * 1.1 + 0.4, e + 0.4, h + 1.4, grey);
            f.prop(true, "centre_mast", [a * 0.2, 0.0, h + 1.4], 0.0, vec3(1.8, 1.8, h * 0.2 / 12.0), NONE);
            f.put(false, Shape::Box, [a * 0.2, 0.0, h + 1.4], [0.18, 0.18], h * 0.2, PLAIN, rgb(0xb8564a), grey);
        }
        // An oval of clear or smoky glass in pale frames.
        10 => {
            let frame = two([0xf6f7f4, 0xe9dfca]);
            podium(f, d, w, low, two([0xdedcd4, 0xcbb89c]), own);
            let glass = two([0xbccfd6, 0x8c7c6a]);
            // A narrower top storey under a dome, or a flat roof with a pole.
            let z = if second { h } else { low + (h - low) * 0.88 };
            f.put(false, Shape::Drum, [0.0, 0.0, low], [d * 0.92, w * 0.92], z - low, 5, glass, frame);
            f.put(false, Shape::Drum, [0.0, 0.0, z], [d * 0.92 + 0.4, w * 0.92 + 0.4], 1.6, PLAIN, frame, frame);
            if second {
                deck(f, Shape::Drum, 0.0, [d * 0.9, w * 0.9], h + 1.6);
                f.put(false, Shape::Drum, [-d * 0.2, 0.0, h + 1.6], [d * 0.4, w * 0.5], 5.4, SHEET, frame, frame);
                spike(f, [-d * 0.2, 0.0], h + 7.0, h * 0.2, frame);
                f.prop(false, "centre_dishes", [d * 0.45, 0.0, h + 1.6], 0.0, Vec3::splat(0.8), NONE);
            } else {
                f.put(false, Shape::Drum, [0.0, 0.0, z], [d * 0.7, w * 0.7], h - z, 5, glass, frame);
                f.prop(true, "centre_dome", [0.0, 0.0, h], 0.0, vec3(d * 0.072, w * 0.072, (d + w) * 0.032), rgb(0xe9efee));
            }
        }
        // A hotel: a plastered slab full of balconies, its name on the roof.
        11 => {
            let (wall, rail) = (two([0xd9a98c, 0xeadfc6]), two([0xf0e4d0, 0x4c7c80]));
            podium(f, d, w, low, wall, own);
            f.put(false, Shape::Box, [0.0, 0.0, low], [d * 0.62, w * 0.9], h - low, 2, wall, rail);
            // Blind ends in the colour of the walls, with one row of windows up the middle.
            let light = shade_u(wall, 1.06);
            for side in [1.0f32, -1.0] {
                f.put(false, Shape::Box, [0.0, side * w * 0.9, low], [d * 0.62 + 0.8, 0.8], h - low + 2.4, PLAIN, light, light);
            }
            f.put(false, Shape::Box, [0.0, 0.0, low], [1.9, w * 0.9 + 1.0], h - low, 2, rail, rail);
            f.put(false, Shape::Box, [0.0, 0.0, h], [d * 0.62 + 0.8, w * 0.9], 1.2, PLAIN, light, light);
            deck(f, Shape::Box, 0.0, [d * 0.62, w * 0.9 - 0.9], h + 1.2);
            plant_room(f, [-d * 0.2, 0.0], d * 0.3, w * 0.4, h + 1.2, 4.6, wall);
            let k = w * 0.8 / 7.9;
            f.prop(true, "centre_sign", [d * 0.4, 0.0, h + 1.2], 0.0, vec3(1.0, k.min(1.4), k.clamp(1.0, 1.4)), NONE);
        }
        // Twins of unlike kinds: stone with small windows and glass, sloping apart.
        _ => {
            let (stone, glass) = (two([0xe2d8c4, 0xb88f78]), two([0x44807f, 0xb0c4ca]));
            podium(f, d, w, low, stone, own);
            let z = low + (h - low) * 0.74;
            f.put(false, Shape::Box, [0.0, s * w * 0.45, low], [d * 0.84, w * 0.38], h * 0.92 - low, 5, glass, rgb(0xdfe8e6));
            f.put(false, Shape::Box, [0.0, -s * w * 0.45, low - 3.9], [d * 0.74, w * 0.38], z - low + 3.9, 3, stone, rgb(0xf4ecdc));
            f.put(false, Shape::Box, [0.0, 0.0, low], [d * 0.4, w * 0.09], z * 0.9 - low, 5, rgb(0x39464c), stone);
            f.prop(true, "centre_slope", [0.0, s * w * 0.45, h * 0.92], s * FRAC_PI_2, vec3(w * 0.038, d * 0.084, h * 0.018), shade_u(glass, 0.95));
            f.prop(true, "centre_slope", [0.0, -s * w * 0.45, z], -s * FRAC_PI_2, vec3(w * 0.038, d * 0.074, h * 0.014), stone);
        }
    }
}
/// The lower floors of a tower, which fill the plot: shops, rooms, a way in, a wall round the roof.
fn podium(f: &mut Frame, d: f32, w: f32, low: f32, wall: [u8; 4], own: &mut Rng) {
    f.put(false, Shape::Box, [0.0, 0.0, 0.0], [d, w], low, 3, wall, shade_u(wall, 0.72));
    foot(f, d, w, wall, own);
    parapet(f, [0.0, 0.0], d, w, low, wall);
}
/// Broad upright piers on all four sides: walls that go right through the tower and stand out by `deep`.
#[allow(clippy::too_many_arguments)]
fn piers(f: &mut Frame, half: [f32; 2], z0: f32, z1: f32, apart: f32, wide: f32, deep: f32, c: [u8; 4]) {
    for k in 0..2 {
        let n = (half[k] * 2.0 / apart).round().max(1.0);
        for i in 1..n as i32 {
            let o = -half[k] + i as f32 * 2.0 * half[k] / n;
            let (at, size) = if k == 0 { ([o, 0.0, z0], [wide, half[1] + deep]) } else { ([0.0, o, z0], [half[0] + deep, wide]) };
            f.put(false, Shape::Box, at, size, z1 - z0, PLAIN, c, c);
        }
    }
    corners(f, half, z0, z1, wide.max(deep), c);
}
fn corners(f: &mut Frame, half: [f32; 2], z0: f32, z1: f32, size: f32, c: [u8; 4]) {
    for (x, y) in [(1.0f32, 1.0f32), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)] {
        f.put(false, Shape::Box, [x * half[0], y * half[1], z0], [size, size], z1 - z0, PLAIN, c, c);
    }
}
/// Bands round a tower, one every `step`.
#[allow(clippy::too_many_arguments)]
fn bands(f: &mut Frame, round: bool, half: [f32; 2], z0: f32, z1: f32, step: f32, tall: f32, c: [u8; 4]) {
    for k in 0..((z1 - z0) / step).ceil().max(0.0) as i32 {
        f.put(false, if round { Shape::Drum } else { Shape::Box }, [0.0, 0.0, z0 + k as f32 * step], half, tall, PLAIN, c, c);
    }
}
/// Gravel on a flat roof, which leaves a pale rim round it.
fn deck(f: &mut Frame, shape: Shape, y: f32, half: [f32; 2], z: f32) {
    let c = rgb(0x9a958c);
    f.put(false, shape, [0.0, y, z], half, 0.1, 4, c, c);
}
/// Machines behind a ribbed screen.
fn plant_room(f: &mut Frame, at: [f32; 2], d: f32, w: f32, z: f32, tall: f32, c: [u8; 4]) {
    f.put(false, Shape::Box, [at[0], at[1], z], [d, w], tall, SHEET, c, c);
    units(f, at, [d * 0.4, w * 0.6], z + tall, 3, &mut Rng::new(f.seed as u64 ^ 0x91a7));
}
/// A pole in two lengths, thick enough to be seen from the edge of the city.
fn spike(f: &mut Frame, at: [f32; 2], z: f32, tall: f32, c: [u8; 4]) {
    f.put(false, Shape::Box, [at[0], at[1], z], [0.55, 0.55], tall * 0.5, PLAIN, c, c);
    f.put(false, Shape::Box, [at[0], at[1], z + tall * 0.5], [0.26, 0.26], tall * 0.5, PLAIN, c, c);
}

/// Runs something along each of the four fronts of a box: the middle of the front, its half width and its turn.
fn around(f: &mut Frame, d: f32, w: f32, mut side: impl FnMut(&mut Frame, [f32; 2], f32, f32)) {
    for (at, half, turn) in [([d, 0.0], w, 0.0), ([0.0, w], d, FRAC_PI_2), ([-d, 0.0], w, PI), ([0.0, -w], d, -FRAC_PI_2)] {
        side(f, at, half, turn);
    }
}
/// Fins on a front, one at the edge of every `every`th window. `cell` is what the facade shader aims at for one window.
#[allow(clippy::too_many_arguments)]
fn ribs(f: &mut Frame, at: [f32; 2], half: f32, turn: f32, cell: f32, z0: f32, z1: f32, every: i32, deep: f32, c: [u8; 4]) {
    let n = (half * 2.0 / cell).floor().max(1.0);
    let y = Vec2::from_angle(turn + FRAC_PI_2);
    let first = (n as i32 % every).max(1).max((n as i32 % every + every) / 2 % every);
    for k in (first..n as i32).step_by(every as usize) {
        let o = y * (-half + k as f32 * 2.0 * half / n);
        f.prop(false, "centre_fin", [at[0] + o.x, at[1] + o.y, z0], turn, vec3(deep, 1.0, z1 - z0), c);
    }
}
/// A moulded ledge along a front, a little longer than it, so that corners meet.
fn cornice(f: &mut Frame, at: [f32; 2], half: f32, turn: f32, z: f32, size: f32, c: [u8; 4]) {
    f.prop(false, "centre_ledge", [at[0], at[1], z], turn, vec3(size, (half + 0.4 * size) * 2.0, size), c);
}
/// The front of an office of style 4: a way in, a ledge over the ground floor and one at the top, and fins or more ledges between.
fn front(f: &mut Frame, d: f32, w: f32, top: f32, wall: [u8; 4], own: &mut Rng) {
    f.prop(false, "centre_entrance", [d, 0.0, FOOT], 0.0, vec3(1.0, (w / 7.0).min(1.0), 1.0), wall);
    let light = shade_u(wall, 1.06);
    let kind = own.below(4);
    let floors = ((top - FOOT) / 3.4).round() as i32;
    around(f, d, w, |f, at, half, turn| {
        cornice(f, at, half, turn, FOOT + 3.4 - 0.25, 1.0, light);
        cornice(f, at, half, turn, top - 0.55, 1.4, light);
        match kind {
            0 | 1 => ribs(f, at, half, turn, 2.4, FOOT + 3.6, top - 0.4, 1 + kind as i32, 0.65, light),
            2 => (2..floors).for_each(|k| cornice(f, at, half, turn, FOOT + 3.4 * k as f32 - 0.12, 0.62, light)),
            _ => {}
        }
    });
}
/// The foot of a tower: a covered walk along the front, or only a way in.
fn foot(f: &mut Frame, d: f32, w: f32, wall: [u8; 4], own: &mut Rng) {
    let walk = w > 8.0 && own.chance(0.5);
    f.prop(false, "centre_entrance", [d, 0.0, FOOT], 0.0, vec3(1.0, if walk { 0.62 } else { 1.0 }, if walk { 0.86 } else { 1.0 }), wall);
    if walk {
        // An even number, so that no column stands before the doors.
        let n = (w / 4.0).round() * 2.0;
        for k in 0..n as i32 {
            f.prop(false, "centre_colonnade", [d, -w + (k as f32 + 0.5) * 2.0 * w / n, FOOT], 0.0, vec3(1.0, 2.0 * w / n / 4.0, 0.93), wall);
        }
    }
}
/// A low wall with a coping round a flat roof.
fn parapet(f: &mut Frame, at: [f32; 2], d: f32, w: f32, z: f32, wall: [u8; 4]) {
    around(f, d - 0.12, w - 0.12, |f, o, half, turn| {
        f.prop(false, "centre_parapet", [at[0] + o[0], at[1] + o[1], z], turn, vec3(1.0, half * 2.0 + 0.24, 1.0), wall);
    });
}
/// Air conditioning units in a row or two on a patch of roof.
fn units(f: &mut Frame, at: [f32; 2], half: [f32; 2], z: f32, n: i32, own: &mut Rng) {
    let turn = if own.chance(0.5) { 0.0 } else { PI };
    let long = half[1] > half[0];
    let run = half[if long { 1 } else { 0 }].max(0.8);
    for k in 0..n.min((run * 2.0 / 1.7) as i32 + 1) {
        let o = if n > 1 { -run + k as f32 * (2.0 * run / (n - 1) as f32).clamp(1.7, 2.4) } else { 0.0 };
        let p = if long { [at[0], at[1] + o, z] } else { [at[0] + o, at[1], z] };
        f.prop(false, "centre_fan", p, turn, Vec3::ONE, NONE);
    }
}

/// A flat roof in use, for `roof_deck`: 0 a garden, 1 solar panels, 2 only the wall round it. False without the models.
pub(super) fn roof(f: &mut Frame, at: [f32; 2], d: f32, w: f32, z: f32, kind: usize) -> bool {
    if assets::prop("centre_parapet").is_none() || assets::prop("centre_roof_garden").is_none() || assets::prop("centre_solar_row").is_none() {
        return false;
    }
    parapet(f, at, d, w, z, rgb(0xd2cabb));
    let (a, b) = (d - 0.7, w - 0.7);
    match kind {
        0 => {
            // As many gardens side by side as there is room for, every other one turned round.
            // Deep roofs get two rows; on others they keep to the back, clear of an awning over the front.
            let along = a * 2.0 >= 9.0 && b < 4.6;
            let (deep, wide) = if along { (b, a) } else { (a, b) };
            let n = (wide * 2.0 / 9.4 + 0.25).floor().max(1.0);
            let rows = if deep > 11.4 { 2 } else { 1 };
            let size = vec3((deep * 2.0 / rows as f32 / 6.4).min(if rows == 2 { 1.5 } else { 1.15 }), (2.0 * wide / n / 9.4).min(1.4), ((deep / 3.1).min(1.0) * 0.5 + 0.5).max(0.7));
            for row in 0..rows {
                let back = (deep - 3.15 * size.x) * if row == 0 { -1.0 } else { 1.0 };
                for k in 0..n as i32 {
                    let o = -wide + (k as f32 + 0.5) * 2.0 * wide / n;
                    let p = if along { [at[0] + o, at[1] + back, z] } else { [at[0] + back, at[1] + o, z] };
                    // The stairs come up in one corner of a large one.
                    if rows == 2 && n > 1.5 && row == 0 && k == 0 && !along {
                        f.prop(true, "centre_lift_house", [p[0], p[1] - 0.8, z], 0.0, Vec3::ONE, rgb(0xd2cabb));
                        f.prop(false, "centre_fan", [p[0] + 1.0, p[1] + 3.2, z], 0.0, Vec3::ONE, NONE);
                        continue;
                    }
                    f.prop(true, "centre_roof_garden", p, if along { FRAC_PI_2 } else { 0.0 } + if (k + row) % 2 == 1 { PI } else { 0.0 }, size, NONE);
                }
            }
        }
        1 => {
            let rows = (a * 2.0 / 2.7).floor().max(1.0);
            let n = (b * 2.0 / 6.1).round().max(1.0);
            for i in 0..rows as i32 {
                for k in 0..n as i32 {
                    // Room for the stairs in a back corner.
                    if d > 7.0 && n > 1.5 && i < 2 && k == 0 {
                        if i == 0 {
                            f.prop(true, "centre_lift_house", [at[0] - a + 2.4, at[1] - b + 2.7, z], 0.0, Vec3::splat(0.9), rgb(0xd2cabb));
                        }
                        continue;
                    }
                    let p = [at[0] - a + (i as f32 + 0.5) * 2.0 * a / rows, at[1] - b + (k as f32 + 0.5) * 2.0 * b / n, z];
                    f.prop(false, "centre_solar_row", p, 0.0, vec3(1.0, 2.0 * b / n / 6.12, 1.0), NONE);
                }
            }
        }
        _ => {}
    }
    true
}
/// What stands on an ordinary flat roof: the room over the stairs, machines, a tank, dishes. False without the models.
pub(super) fn roof_things(f: &mut Frame, d: f32, w: f32, z: f32, wall: [u8; 4]) -> bool {
    if assets::prop("centre_parapet").is_none() || assets::prop("centre_lift_house").is_none() {
        return false;
    }
    roof_kit_of(Frame { out: &mut *f.out, ..*f }, d, w, z, wall);
    true
}
fn roof_kit_of(mut f: Frame, d: f32, w: f32, z: f32, wall: [u8; 4]) {
    let f = &mut f;
    let own = &mut Rng::new(f.seed as u64 ^ 0x700f);
    parapet(f, [0.0, 0.0], d, w, z, wall);
    let s = if own.chance(0.5) { 1.0 } else { -1.0 };
    if d < 4.0 || w < 4.0 {
        if d.min(w) > 2.2 {
            units(f, [0.0, 0.0], [d * 0.5, w * 0.5], z, 2, own);
        }
        return;
    }
    // The stairs come up near a back corner, away from the street.
    let k = (d.min(w) / 9.0).clamp(0.66, 1.0);
    let back = -d + 0.8 + 2.3 * k;
    f.prop(true, "centre_lift_house", [back, s * (w - 0.8 - 2.6 * k), z], 0.0, Vec3::splat(k), wall);
    let large = d > 7.5 && w > 8.5;
    if large && own.chance(0.75) {
        let k = (w / 11.0).min(1.0);
        f.prop(true, "centre_plant", [-d * 0.12, -s * w * 0.38, z], if own.chance(0.5) { 0.0 } else { PI }, Vec3::splat(k), NONE);
    } else if large {
        for i in 0..3 {
            f.prop(false, "centre_solar_row", [-d + 2.4 + i as f32 * 2.7, -s * (w - 4.3), z], 0.0, Vec3::ONE, NONE);
        }
    }
    let n = own.int(2, if large { 5 } else { 3 });
    units(f, [d * 0.62, s * w * 0.35], [0.5, w * 0.4], z, n, own);
    if large {
        if own.chance(0.6) {
            f.prop(false, "centre_skylight", [d * 0.42, -s * w * 0.4, z], if d > 10.0 { 0.0 } else { FRAC_PI_2 }, Vec3::ONE, NONE);
        }
        match own.below(3) {
            0 => {
                f.prop(false, "centre_dishes", [d * 0.78, -s * w * 0.45, z], 0.0, Vec3::splat(0.8), NONE);
            }
            1 => {
                f.prop(false, "centre_mast", [back + 3.4, s * (w - 1.6), z], 0.0, vec3(0.8, 0.8, 0.62), NONE);
            }
            _ => {}
        }
    }
}

/// Building work round the bare frame: scaffolding, a fence, cabins and, over 14 m, a crane. False without the models.
pub(super) fn site(f: &mut Frame, d: f32, w: f32, h: f32, now: f32) -> bool {
    if assets::prop("centre_tower_crane").is_none() || assets::prop("centre_crane_mast").is_none() {
        return false;
    }
    let own = &mut Rng::new(f.seed as u64 ^ 0x517e);
    if h > 14.0 {
        let top = h + 6.0;
        let n = (top / 6.0).round();
        for k in 0..n as i32 {
            f.prop(true, "centre_crane_mast", [-d - 2.0, 0.0, k as f32 * top / n], 0.0, vec3(1.0, 1.0, top / n / 6.0), NONE);
        }
        f.prop(true, "centre_tower_crane", [-d - 2.0, 0.0, top], own.range(-PI, PI), Vec3::ONE, NONE);
        let s = if own.chance(0.5) { 1.0 } else { -1.0 };
        f.prop(false, "centre_site_hut", [-d - 1.75, s * (w - 2.6), FOOT], PI, Vec3::ONE, [[0xe6, 0xe4, 0xdc, 255], [0x7d, 0x9c, 0xb0, 255]][own.below(2)]);
    }
    if h > 7.0 {
        let floors = (now / 3.2).floor().max(1.0) as i32;
        let turn = if own.chance(0.5) { FRAC_PI_2 } else { -FRAC_PI_2 };
        for (at, half, turn) in [([d, 0.0], w, 0.0), ([0.0, w * turn.signum()], d, turn)] {
            let n = (half * 2.0 / 4.0).round().max(1.0);
            let y = Vec2::from_angle(turn + FRAC_PI_2);
            for i in 0..n as i32 {
                let o = y * (-half + (i as f32 + 0.5) * 2.0 * half / n);
                // Uneven at the top, where it is still going up.
                for k in 0..floors - own.below(2) as i32 {
                    f.prop(false, "centre_scaffold", [at[0] + o.x, at[1] + o.y, FOOT + k as f32 * 3.2], turn, vec3(1.0, 2.0 * half / n / 4.0, 1.0), NONE);
                }
            }
        }
        // What is going on on the top floor, in as many places as fit, with the rails towards the edges.
        let (nx, ny) = ((d / 4.4).floor().max(1.0), (w / 4.4).floor().max(1.0));
        for i in 0..(nx * ny) as i32 {
            let (x, y) = ((i % nx as i32) as f32, (i / nx as i32) as f32);
            if own.chance(0.7) {
                f.prop(false, "centre_site_deck", [-d + (x * 2.0 + 1.0) * d / nx, -w + (y * 2.0 + 1.0) * w / ny, now], if x == 0.0 && nx > 1.0 { PI } else { 0.0 }, Vec3::ONE, NONE);
            }
        }
        let n = ((w * 2.0 + 3.0) / 3.0).round();
        let c = [[0x4a, 0x78, 0x8c, 255], [0xc8, 0xc4, 0xb8, 255], [0x5c, 0x80, 0x5e, 255]][own.below(3)];
        for k in 0..n as i32 {
            f.prop(false, "centre_hoarding", [d + 1.75, (k as f32 + 0.5 - n * 0.5) * (w * 2.0 + 3.0) / n, FOOT], 0.0, vec3(1.0, (w * 2.0 + 3.0) / n / 3.0, 1.0), c);
        }
    }
    true
}
