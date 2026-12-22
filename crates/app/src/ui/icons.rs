//! Tool pictures, drawn with lines so that they stay sharp at any size.
use super::{DIM, GOLD, INK};
use crate::tools::Tool;
use egui::{Color32, Pos2, Response, Sense, Shape, Stroke, Ui, pos2, vec2};

pub fn button(ui: &mut Ui, t: &Tool, on: bool, tall: f32) -> Response {
    let (r, resp) = ui.allocate_exact_size(vec2(66.0, tall), Sense::click());
    let bg = if on { Color32::from_rgb(96, 66, 18) } else if resp.hovered() { Color32::from_rgb(52, 66, 85) } else { Color32::from_rgb(30, 38, 50) };
    let p = ui.painter();
    p.rect(r, 7.0, bg, Stroke::new(if on { 1.5 } else { 0.0 }, GOLD), egui::StrokeKind::Inside);
    let ink = if on { GOLD } else { INK };
    let c = r.center_top() + vec2(0.0, tall * 0.36);
    let at = |x: f32, y: f32| c + vec2(x, y);
    let s = Stroke::new(2.0, ink);
    let line = |a: Pos2, b: Pos2| {
        p.line_segment([a, b], s);
    };
    match t {
        Tool::Look => {
            p.circle_stroke(at(-2.0, -2.0), 7.0, s);
            line(at(3.0, 3.0), at(9.0, 9.0));
        }
        Tool::Road => {
            line(at(-9.0, 9.0), at(-3.0, -9.0));
            line(at(9.0, 9.0), at(3.0, -9.0));
            for y in [-6.0, 0.0, 6.0] {
                line(at(0.0, y - 1.5), at(0.0, y + 1.5));
            }
        }
        Tool::Junction => {
            p.circle_stroke(c, 5.5, s);
            for (x, y) in [(1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)] {
                line(at(x * 5.5, y * 5.5), at(x * 11.0, y * 11.0));
            }
        }
        Tool::Change => {
            line(at(-9.0, -4.0), at(6.0, -4.0));
            line(at(2.0, -8.0), at(7.0, -4.0));
            line(at(9.0, 5.0), at(-6.0, 5.0));
            line(at(-2.0, 9.0), at(-7.0, 5.0));
        }
        Tool::Move => {
            line(at(-9.0, 0.0), at(9.0, 0.0));
            line(at(0.0, -9.0), at(0.0, 9.0));
            for (x, y) in [(1.0f32, 0.0f32), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)] {
                let tip = at(x * 10.0, y * 10.0);
                line(tip, tip + vec2(-x * 4.0 + y * 3.0, -y * 4.0 + x * 3.0));
                line(tip, tip + vec2(-x * 4.0 - y * 3.0, -y * 4.0 - x * 3.0));
            }
        }
        Tool::Demolish => {
            line(at(-7.0, -7.0), at(7.0, 7.0));
            line(at(7.0, -7.0), at(-7.0, 7.0));
        }
        Tool::Buses => {
            p.rect_stroke(egui::Rect::from_center_size(at(0.0, -1.0), vec2(20.0, 13.0)), 3.0, s, egui::StrokeKind::Middle);
            line(at(-10.0, -1.0), at(10.0, -1.0));
            for x in [-5.0, 5.0] {
                p.circle_filled(at(x, 7.0), 2.6, ink);
            }
        }
        Tool::Designs => {
            for (x, y) in [(-4.0, -4.0), (3.0, 3.0)] {
                p.rect_stroke(egui::Rect::from_center_size(at(x, y), vec2(12.0, 12.0)), 2.0, s, egui::StrokeKind::Middle);
            }
        }
    }
    p.text(r.center_bottom() - vec2(0.0, 5.0), egui::Align2::CENTER_BOTTOM, t.name(), egui::FontId::proportional(10.5), if on { GOLD } else { DIM });
    resp
}

/// Curved arrow for undo and redo.
pub fn turn(ui: &mut Ui, redo: bool, live: bool) -> Response {
    let (r, resp) = ui.allocate_exact_size(vec2(31.0, 28.0), if live { Sense::click() } else { Sense::hover() });
    let p = ui.painter();
    p.rect_filled(r, 6.0, if resp.hovered() && live { Color32::from_rgb(52, 66, 85) } else { Color32::from_rgb(30, 38, 50) });
    let c = if live { INK } else { Color32::from_rgb(82, 92, 106) };
    let k = if redo { 1.0 } else { -1.0 };
    let o = r.center() + vec2(0.0, 2.0);
    let pts: Vec<Pos2> = (0..=14).map(|i| { let a = std::f32::consts::PI * (1.0 - i as f32 / 14.0 * 0.85); pos2(o.x + a.cos() * 7.0 * k, o.y - a.sin() * 7.0) }).collect();
    let tip = *pts.last().unwrap();
    p.add(Shape::line(pts, Stroke::new(2.0, c)));
    p.add(Shape::convex_polygon(vec![tip + vec2(3.5 * k, -1.0), tip + vec2(-3.8 * k, 0.5), tip + vec2(1.2 * k, 5.5)], c, Stroke::NONE));
    resp
}
