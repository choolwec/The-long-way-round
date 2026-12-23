//! Landmarks, one shape for each kind of site.
use super::*;

/// The size a detailed landmark was made for (half depth, half width), its paved ground, and its parts: file, place from the middle, turned about.
/// Large ones are in several parts, so that each gets the detail for its own distance and none disappears while part of it is in view.
type Made = ([f32; 2], u32, &'static [(&'static str, f32, f32, bool)]);
fn made(kind: SiteKind) -> Made {
    match kind {
        SiteKind::Stadium => ([37.0, 37.0], 0x9a948a, &[("landmark_stadium", 18.5, 18.5, false), ("landmark_stadium", -18.5, -18.5, true), ("landmark_stadium_b", 18.5, -18.5, false), ("landmark_stadium_b", -18.5, 18.5, true), ("landmark_stadium_gate", 37.6, 0.0, false), ("landmark_stadium_board", 0.0, 34.4, false)]),
        SiteKind::Hospital => ([20.0, 28.0], 0xa09a90, &[("landmark_hospital", 0.0, 0.0, false)]),
        SiteKind::Market => ([20.0, 25.0], 0xa88462, &[("landmark_market", 0.0, 0.0, false)]),
        SiteKind::University => ([22.0, 30.0], 0x9c8a6a, &[("landmark_university", -14.6, 0.0, false), ("landmark_university_wing", 6.8, 23.6, false), ("landmark_university_wing", 6.8, -23.6, true), ("landmark_university_court", 7.6, 0.0, false)]),
        SiteKind::School => ([14.0, 23.0], 0x9c8a6a, &[("landmark_school", 0.0, 0.0, false)]),
        SiteKind::BusStation => ([17.0, 27.0], 0x86837d, &[("landmark_busstation", 0.0, 0.0, false)]),
        SiteKind::FireStation => ([10.0, 13.0], 0x98928a, &[("landmark_firestation", 0.0, 0.0, false)]),
        SiteKind::Offices => ([17.0, 24.0], 0xa8a298, &[("landmark_offices", 0.0, 0.0, false)]),
        // Smoke rises where the scene puts it: the chimneys must not move.
        SiteKind::Factory => ([28.0, 37.0], 0x8f8a82, &[("landmark_factory", -8.6, -11.7, false), ("landmark_factory_yard", 0.0, 26.0, false), ("landmark_factory_front", 20.5, -12.0, false)]),
        SiteKind::Depot => ([23.0, 35.0], 0x8f8a82, &[("landmark_depot", 2.0, -11.0, false), ("landmark_depot_yard", 1.0, 24.6, false)]),
        SiteKind::Lodge => ([13.0, 22.0], 0, &[("landmark_lodge", 0.0, 0.0, false)]),
    }
}
/// Draws the detailed landmark, or returns false if any of its files is missing.
fn detailed(f: &mut Frame, kind: SiteKind, d: f32, w: f32) -> bool {
    let (half, ground, parts) = made(kind);
    if parts.iter().any(|p| assets::prop(p.0).is_none()) {
        return false;
    }
    // The lodge stands on its own decks, and the hillside stays as it is.
    if kind != SiteKind::Lodge {
        f.put(false, Shape::Box, [0.0, 0.0, 0.2], [d + 3.0, w + 2.0], 0.28, PLOT, rgb(ground), rgb(ground));
    }
    let size = vec3(d / half[0], w / half[1], 1.0);
    for (name, x, y, about) in parts {
        // From far off, the bowl hides these two.
        let small = matches!(*name, "landmark_stadium_gate" | "landmark_stadium_board");
        f.prop(!small, name, [x * size.x, y * size.y, 0.48], if *about { std::f32::consts::PI } else { 0.0 }, size, [128, 128, 128, 255]);
    }
    true
}

pub(super) fn site(f: &mut Frame, kind: SiteKind, d: f32, w: f32, h: f32, r: &mut Rng) {
    if detailed(f, kind, d, w) {
        return;
    }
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
