//! The panel that goes with the tool in hand: road types, junction layouts, bus lines and designs.
use super::*;
use crate::tools::{Bench, Line, preview};
use egui::{Rect, ScrollArea, Sense, Shape, pos2};
use lwr_core::Vec2 as P2;
use lwr_world::roads::{Strip, StripKind, Surface};
use lwr_world::template::{self, Family, Params, Template};
use lwr_world::{Network, RoadClass, RoadType, Terrain};
use std::collections::HashMap;

/// Plan of a junction for its card.
type Sketch = Vec<(Vec<P2>, f32, f32)>;
#[derive(Clone, Default)]
struct Sketches(std::sync::Arc<std::sync::Mutex<HashMap<String, std::sync::Arc<Sketch>>>>);

const TABS: [(&str, &[RoadClass]); 6] = [("Local", &[RoadClass::Local]), ("Collector", &[RoadClass::Collector]), ("Arterial", &[RoadClass::Arterial]), ("Motorway", &[RoadClass::Motorway, RoadClass::Ramp]), ("Rural", &[RoadClass::Rural]), ("Special", &[RoadClass::Ring, RoadClass::Path])];
const FAMILIES: [(&str, Family); 5] = [("Priority", Family::Priority), ("Roundabouts", Family::Roundabout), ("Signals", Family::Signals), ("Interchanges", Family::Interchange), ("Crossings", Family::Crossing)];

pub fn strip_colour(s: &Strip) -> Color32 {
    match s.kind {
        StripKind::Pavement => Color32::from_rgb(176, 170, 160),
        StripKind::Verge => Color32::from_rgb(104, 146, 74),
        StripKind::Median => Color32::from_rgb(120, 156, 88),
        StripKind::Parking => Color32::from_rgb(92, 98, 122),
        StripKind::Shoulder => Color32::from_rgb(84, 88, 96),
        _ if s.mask == ClassMask::TRANSIT || s.mask == ClassMask::BUS_ONLY => Color32::from_rgb(150, 62, 52),
        _ => Color32::from_rgb(58, 62, 70),
    }
}
/// A road seen end on, with an arrow in each lane.
pub fn cross_section(ui: &mut Ui, r: &RoadType, size: egui::Vec2) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(size, Sense::hover());
    paint_section(ui.painter(), r, rect);
    resp
}
pub fn paint_section(p: &egui::Painter, r: &RoadType, rect: Rect) {
    let k = (rect.width() / r.width().max(8.0)).min(rect.height() / 6.0);
    let w = r.width() * k;
    let mut x = rect.center().x - w * 0.5;
    for s in &r.strips {
        let b = Rect::from_min_size(pos2(x, rect.min.y), vec2(s.width * k, rect.height()));
        p.rect_filled(b, 0.0, strip_colour(s));
        if s.is_lane() && b.width() > 5.0 {
            let up = s.kind == StripKind::Forward;
            let c = b.center();
            let d = if up { -1.0 } else { 1.0 };
            let h = (rect.height() * 0.28).min(9.0);
            let ink = Stroke::new(1.5, Color32::from_white_alpha(210));
            p.line_segment([c - vec2(0.0, d * h), c + vec2(0.0, d * h)], ink);
            p.line_segment([c + vec2(0.0, d * h), c + vec2(-3.0, d * (h - 4.0))], ink);
            p.line_segment([c + vec2(0.0, d * h), c + vec2(3.0, d * (h - 4.0))], ink);
        }
        x += s.width * k;
    }
    let mut x = rect.center().x - w * 0.5;
    for q in r.strips.windows(2) {
        x += q[0].width * k;
        if q[0].is_lane() && q[1].is_lane() {
            p.line_segment([pos2(x, rect.min.y), pos2(x, rect.max.y)], Stroke::new(1.0, if q[0].kind == q[1].kind { Color32::from_white_alpha(110) } else { Color32::from_white_alpha(230) }));
        }
    }
}
fn sketch(ctx: &Context, t: &'static Template, params: &Params) -> std::sync::Arc<Sketch> {
    let all = ctx.data_mut(|d| d.get_temp_mut_or_default::<Sketches>(Id::unique("sketches")).clone());
    let key = format!("{}{}", t.id, params.arms);
    if let Some(s) = all.0.lock().unwrap().get(&key) {
        return s.clone();
    }
    let mut net = Network::default();
    let land = Terrain::flat();
    let p = Params { scale: t.size[0], arms: params.arms, ..Default::default() };
    let mut v: Sketch = vec![];
    if let Ok(b) = template::place(&mut net, &land, &Tuning::default(), t, &p, P2::ZERO, None) {
        for s in &b.segs {
            let g = net.seg(*s);
            v.push((g.curve.flatten(6.0), net.road(*s).half(), net.node(g.a).elev + net.node(g.b).elev));
        }
        v.sort_by(|a, b| a.2.total_cmp(&b.2));
    }
    let v = std::sync::Arc::new(v);
    all.0.lock().unwrap().insert(key, v.clone());
    v
}
pub fn paint_sketch(p: &egui::Painter, rect: Rect, lines: &[(Vec<P2>, f32, f32)], angle: f32, near: Option<f32>) {
    let spin = |q: P2| lwr_core::geom::rotate(q, angle);
    // Leave the long approaches out of the picture.
    let far = lines.iter().flat_map(|l| &l.0).map(|q| q.length()).fold(20.0, f32::max);
    let k = rect.width().min(rect.height()) * 0.5 / near.unwrap_or(far * 0.8);
    let p = p.with_clip_rect(rect.intersect(p.clip_rect()));
    let c = rect.center();
    for (pts, half, z) in lines {
        let q: Vec<_> = pts.iter().map(|a| spin(*a)).map(|a| pos2(c.x + a.x * k, c.y - a.y * k)).collect();
        let w = (half * 2.0 * k).max(2.0);
        let up = (*z / 16.0).clamp(-0.4, 1.0);
        let g = (112.0 + up * 70.0) as u8;
        p.add(Shape::line(q.clone(), Stroke::new(w + 1.6, Color32::from_rgb(14, 18, 24))));
        p.add(Shape::line(q, Stroke::new(w, Color32::from_rgb(g, g + 6, g + 14))));
    }
}

/// Buses for one about every three minutes.
fn buses_for(round: f32) -> u16 {
    (round / 180.0).ceil().clamp(1.0, 40.0) as u16
}
fn way_text(ui: &mut Ui, way: &Option<Result<(f32, f32), String>>) {
    match way {
        Some(Ok((far, time))) => {
            ui.label(dim(format!("Once round is {}, about {} in the traffic of now.", text::distance(*far), text::duration(*time))).small());
        }
        Some(Err(e)) => {
            ui.label(RichText::new(e).color(BAD));
        }
        None => {}
    }
}

/// A road being designed by the player.
#[derive(Clone, Debug)]
pub struct RoadDraft {
    pub name: String,
    pub class: RoadClass,
    pub speed: f32,
    pub surface: Surface,
    pub strips: Vec<Strip>,
    pub bays: bool,
}
impl Default for RoadDraft {
    fn default() -> Self {
        Self { name: "My road".into(), class: RoadClass::Collector, speed: 50.0, surface: Surface::Asphalt, strips: lwr_world::roads::parse_strips("P2 F3.3 M2 B3.3 P2").unwrap(), bays: false }
    }
}
impl RoadDraft {
    /// Price per metre from what the strips are made of, in line with the ready-made roads.
    pub fn road(&self) -> RoadType {
        let per = |s: &Strip| match s.kind {
            StripKind::Forward | StripKind::Back => 620.0,
            StripKind::Parking | StripKind::Shoulder => 420.0,
            StripKind::Pavement => 260.0,
            StripKind::Median => 210.0,
            StripKind::Verge => 90.0,
        };
        let k = match self.class {
            RoadClass::Motorway => 1.9,
            RoadClass::Arterial => 1.3,
            _ => 1.0,
        };
        let cost = self.strips.iter().map(|s| per(s) * s.width).sum::<f32>() * k;
        let id = format!("own_{}", self.name.to_lowercase().chars().filter(|c| c.is_alphanumeric()).take(40).collect::<String>());
        RoadType { id, name: self.name.clone(), class: self.class, speed: self.speed, cost, strips: self.strips.clone(), surface: self.surface, bus_bays: self.bays, raised_crossings: false, custom: true }
    }
}

impl App {
    pub(super) fn tool_options(&mut self, ctx: &Context, g: &mut Game) {
        let Some(mut b) = self.bench.take() else { return };
        if b.tool != Tool::Look {
            // Beside an open inspector, not under it.
            let taken = if self.sheet.sheet.is_some() && self.pick != Pick::None { 386.0 } else { 0.0f32 };
            let free = ctx.content_rect().width() - taken.max(250.0);
            // Between the small map and the overlay box.
            let side = if self.guide.folded { 84.0 } else { 190.0 };
            let shift = if taken > 0.0 { (side - taken) / 2.0 } else { (side - 250.0) / 2.0 };
            egui::Area::new(Id::unique("options")).anchor(Align2::CENTER_BOTTOM, vec2(shift, -8.0)).show(ctx, |ui| {
                card().show(ui, |ui| {
                    ui.set_max_width((free - side - 60.0).clamp(420.0, 700.0));
                    ui.horizontal_wrapped(|ui| {
                        ui.label(RichText::new(b.tool.name()).strong().color(GOLD));
                        ui.label(dim(if b.tool == Tool::Road { b.line.text() } else { b.tool.text() }).small());
                    });
                    self.key_hints(ui, &b);
                    match b.tool {
                        Tool::Road => self.road_options(ui, g, &mut b),
                        Tool::Change => {
                            self.road_chooser(ui, g, &mut b);
                        }
                        Tool::Junction => self.junction_options(ui, g, &mut b),
                        Tool::Buses => self.bus_options(ui, g),
                        Tool::Designs => self.design_options(ui, &mut b),
                        _ => {}
                    }
                });
            });
            self.price_tag(ctx, g, &b);
        }
        // The tool may have been changed by a button while it was out of its place.
        self.bench = Some(b);
    }

    /// The keys that matter for the tool in hand.
    fn key_hints(&self, ui: &mut Ui, b: &Bench) {
        let k = |a: Act| self.set.key(a).text();
        let busy = !b.idle();
        let mut v: Vec<(String, &str)> = vec![];
        match b.tool {
            Tool::Road => {
                if busy {
                    v.push(("Right-click".into(), if b.points.len() > 1 { "step back" } else { "stop here" }));
                } else {
                    v.push((k(Act::PickRoad), "copy the type of a road"));
                }
                v.push(("Shift".into(), "draw freely"));
                v.push((format!("{} / {}", k(Act::Raise), k(Act::Lower)), "height"));
            }
            Tool::Junction | Tool::Designs => {
                v.push((format!("{} / {}", k(Act::SpinLeft), k(Act::SpinRight)), "turn"));
                v.push(("Shift".into(), "place freely"));
            }
            Tool::Change | Tool::Demolish => {
                v.push(("Hold and sweep".into(), "several roads"));
                v.push(("Shift".into(), "whole street"));
                if b.tool == Tool::Change {
                    v.push((k(Act::PickRoad), "copy the type of a road"));
                }
            }
            Tool::Move => {
                v.push(("Drag".into(), if b.bending.is_some() { "bend" } else { "move or bend" }));
                v.push((format!("{} / {}", k(Act::Raise), k(Act::Lower)), "raise or lower a junction"));
                v.push(("Shift".into(), "move freely"));
            }
            _ => {}
        }
        if !busy && b.tool != Tool::Look {
            let stops = b.tool == Tool::Buses && self.open.bus_line.is_none() && !self.open.bus_stops.is_empty();
            v.push(("Right-click".into(), if stops { "take back the last stop" } else { "put the tool down" }));
        }
        if v.is_empty() {
            return;
        }
        ui.horizontal_wrapped(|ui| {
            ui.spacing_mut().item_spacing.x = 5.0;
            for (i, (key, what)) in v.iter().enumerate() {
                if i > 0 {
                    ui.add_space(8.0);
                }
                ui.label(RichText::new(key).small().strong().color(GOLD));
                ui.label(RichText::new(*what).small());
            }
        });
    }

    /// The price beside the pointer, or why it cannot be done.
    fn price_tag(&self, ctx: &Context, g: &Game, b: &Bench) {
        let Some(at) = ctx.pointer_latest_pos().filter(|_| self.hover.is_some()) else { return };
        let s = &b.shown;
        let mut lines: Vec<(String, Color32)> = vec![];
        if let Some(e) = &s.trouble {
            lines.push((e.clone(), BAD));
        } else if s.sample {
            let r = g.world.net.lib.get(b.road);
            lines.push((r.name.clone(), INK));
            lines.push((format!("{:.0} m wide, {}", r.width(), text::plural(r.lanes().len(), "lane", "lanes")), DIM));
        } else if !s.ghosts.is_empty() || s.quote.total() > Money::ZERO {
            let len: f32 = s.ghosts.iter().map(|x| x.path.len()).sum();
            let cost = s.quote.total();
            if cost > Money::ZERO {
                let large = cost.as_f64() > g.money.balance.as_f64() * 0.5;
                lines.push((format!("{}{}", text::money(cost), if large { format!(", leaving {}", text::money(g.money.balance - cost)) } else { String::new() }), if large { GOLD } else { INK }));
            }
            match b.tool {
                Tool::Change => lines.push((format!("To: {}", g.world.net.lib.get(b.road).name), INK)),
                Tool::Junction => lines.push((b.template.name.clone(), INK)),
                _ => {}
            }
            if matches!(b.tool, Tool::Road | Tool::Move | Tool::Change | Tool::Demolish) {
                let how = s.ghosts.iter().map(|g| g.structure).max_by_key(|s| *s as u8);
                let n = b.sweep.len();
                let mut t = if n > 1 { format!("{}, ", text::plural(n, "road", "roads")) } else { String::new() };
                t += &text::distance(len);
                t += match how {
                    Some(Structure::Bridge) => ", bridge",
                    Some(Structure::Tunnel) => ", tunnel",
                    _ => "",
                };
                if let Some(a) = b.corner {
                    t += &format!(", {a:.0}°");
                }
                lines.push((t, DIM));
            }
            if matches!(b.tool, Tool::Road | Tool::Move) {
                let mut t = vec![];
                if s.grade > 0.02 {
                    t.push(format!("Slope {:.0} %", s.grade * 100.0));
                }
                if let Some(r) = s.radius.filter(|r| *r < 400.0) {
                    // The speed drivers take a bend at, as the lanes work it out.
                    let v = (2.6 * r).sqrt() * 3.6;
                    let limit = g.world.net.lib.get(b.road).speed;
                    t.push(format!("Bend {r:.0} m{}", if b.tool == Tool::Road && v < limit { format!(", taken at {v:.0} km/h") } else { String::new() }));
                }
                if !t.is_empty() {
                    lines.push((t.join(". "), if s.grade > 0.08 { GOLD } else { DIM }));
                }
            }
            for n in s.quote.notes.iter().take(2) {
                lines.push((n.clone(), GOOD));
            }
            if !s.quote.taken.is_empty() {
                lines.push((format!("Takes the place of {} of road", text::distance(s.quote.taken.iter().map(|t| t.curve.length()).sum())), GOLD));
            }
            if s.quote.buildings > 0 {
                lines.push((format!("{} will be cleared, compensation {}", text::plural(s.quote.buildings, "building", "buildings"), text::money(s.quote.compensation)), GOLD));
            }
        }
        if b.height != 0.0 && matches!(b.tool, Tool::Road | Tool::Junction) {
            lines.push((format!("Height {:+.0} m", b.height), DIM));
        }
        if lines.is_empty() {
            return;
        }
        // Keep clear of the edges of the screen.
        let r = ctx.content_rect();
        let left = at.x > r.right() - 310.0;
        let up = at.y > r.bottom() - 130.0;
        let pivot = Align2([if left { Align::Max } else { Align::Min }, if up { Align::Max } else { Align::Min }]);
        let off = vec2(if left { -16.0 } else { 20.0 }, if up { -12.0 } else { 16.0 });
        egui::Area::new(Id::unique("price")).order(egui::Order::Tooltip).pivot(pivot).fixed_pos(at + off).interactable(false).show(ctx, |ui| {
            card().inner_margin(Margin::symmetric(9, 6)).show(ui, |ui| {
                ui.set_max_width(270.0);
                for (t, c) in lines {
                    ui.label(RichText::new(t).color(c));
                }
            });
        });
    }

    fn road_chooser(&mut self, ui: &mut Ui, g: &mut Game, b: &mut Bench) {
        ui.horizontal_wrapped(|ui| {
            for (i, (n, _)) in TABS.iter().enumerate() {
                if choice(ui, b.class_tab == i, *n).clicked() {
                    b.class_tab = i;
                    // The road in hand is always one that can be seen.
                    let types = &g.world.net.lib.types;
                    if !TABS[i].1.contains(&types[b.road as usize].class)
                        && let Some(k) = types.iter().position(|r| !r.custom && !r.id.contains('+') && TABS[i].1.contains(&r.class))
                    {
                        b.pick_road(k as u16);
                    }
                }
            }
            if choice(ui, b.class_tab == 6, "My roads").clicked() {
                b.class_tab = 6;
            }
            if !b.recent.is_empty() && choice(ui, b.class_tab == 7, "Recent").clicked() {
                b.class_tab = 7;
            }
            if ui.button("Design a road…").clicked() && !self.open.has(Win::RoadDesigner) {
                self.open.flip(Win::RoadDesigner);
            }
        });
        let lib = &g.world.net.lib;
        let list: Vec<usize> = match b.class_tab {
            7 => b.recent.iter().map(|i| *i as usize).filter(|i| *i < lib.types.len()).collect(),
            6 => lib.types.iter().enumerate().filter(|(_, r)| r.custom).map(|x| x.0).collect(),
            t => lib.types.iter().enumerate().filter(|(_, r)| !r.custom && !r.id.contains('+') && TABS[t].1.contains(&r.class)).map(|x| x.0).collect(),
        };
        ScrollArea::horizontal().id_salt("roads").show(ui, |ui| {
            ui.horizontal(|ui| {
                if list.is_empty() {
                    ui.label(dim("You have not designed a road yet."));
                }
                for i in list {
                    let r = &lib.types[i];
                    let on = b.road as usize == i;
                    let (rect, resp) = ui.allocate_exact_size(vec2(128.0, 88.0), Sense::click());
                    let p = ui.painter();
                    p.rect(rect, 7.0, if on { Color32::from_rgb(70, 50, 18) } else if resp.hovered() { Color32::from_rgb(48, 60, 76) } else { Color32::from_rgb(28, 36, 47) }, Stroke::new(if on { 1.5 } else { 0.0 }, GOLD), egui::StrokeKind::Inside);
                    paint_section(p, r, Rect::from_min_size(rect.min + vec2(8.0, 8.0), vec2(112.0, 30.0)));
                    let g = p.layout(r.name.clone(), egui::FontId::proportional(11.0), INK, 114.0);
                    p.galley(rect.min + vec2(8.0, 41.0), g, INK);
                    p.text(rect.left_bottom() + vec2(8.0, -5.0), Align2::LEFT_BOTTOM, format!("{:.0} km/h   ZMW {:.1}k/m", r.speed, r.cost / 1000.0), egui::FontId::proportional(10.0), DIM);
                    let lanes = r.lanes();
                    let n = |f: bool| lanes.iter().filter(|l| l.forward == f).count();
                    let tip = format!("{}\n{}\n{:.0} km/h, {:.1} m wide\n{} a metre", r.name, if r.one_way() { format!("One way, {}", text::plural(n(true), "lane", "lanes")) } else { format!("{} each way", if n(true) == n(false) { text::plural(n(true), "lane", "lanes") } else { format!("{} and {} lanes", n(true), n(false)) }) }, r.speed, r.width(), text::money(Money::from_f64(r.cost as f64)));
                    if resp.on_hover_text(tip).clicked() {
                        b.pick_road(i as u16);
                    }
                }
            });
        });
    }

    fn road_options(&mut self, ui: &mut Ui, g: &mut Game, b: &mut Bench) {
        ui.horizontal_wrapped(|ui| {
            for l in Line::ALL {
                if choice(ui, b.line == l, l.name()).clicked() {
                    b.line = l;
                    b.drop_work();
                }
            }
            ui.separator();
            match b.line {
                Line::Straight | Line::Smooth | Line::Curve => {
                    ui.label("Height");
                    if ui.small_button("−").on_hover_text(self.set.key(Act::Lower).text()).clicked() {
                        b.height = (b.height - 3.0).max(-18.0);
                    }
                    ui.label(RichText::new(if b.height == 0.0 { "ground".into() } else { format!("{:+.0} m", b.height) }).strong().color(if b.height == 0.0 { INK } else { GOLD }));
                    if ui.small_button("+").on_hover_text(self.set.key(Act::Raise).text()).clicked() {
                        b.height = (b.height + 3.0).min(27.0);
                    }
                    let name = |s: Option<Structure>| match s {
                        None => "Automatic",
                        Some(Structure::Ground) => "On the ground",
                        Some(Structure::Bridge) => "Bridge",
                        Some(Structure::Tunnel) => "Tunnel",
                    };
                    egui::ComboBox::from_id_salt("structure").selected_text(name(b.structure)).show_ui(ui, |ui| {
                        for s in [None, Some(Structure::Ground), Some(Structure::Bridge), Some(Structure::Tunnel)] {
                            ui.selectable_value(&mut b.structure, s, name(s));
                        }
                    });
                }
                Line::Grid => {
                    ui.label("Blocks");
                    ui.add(egui::DragValue::new(&mut b.blocks.0).range(1..=12));
                    ui.label("by");
                    ui.add(egui::DragValue::new(&mut b.blocks.1).range(1..=12));
                }
                Line::Beside => {
                    ui.label("Gap");
                    ui.add(egui::Slider::new(&mut b.offset, 2.0..=80.0).suffix(" m").integer());
                    ui.checkbox(&mut b.reverse, "Runs the other way");
                }
            }
            ui.separator();
            ui.checkbox(&mut b.snap_angle, "Guides").on_hover_text("Holds lines to steps of 15 degrees, to the lines of nearby roads, and square to what they meet. Hold Shift to draw freely for a moment.");
            ui.checkbox(&mut b.snap_roads, "Join roads").on_hover_text("New ends join nearby roads and junctions of the same height.");
        });
        self.road_chooser(ui, g, b);
    }

    fn junction_options(&mut self, ui: &mut Ui, g: &mut Game, b: &mut Bench) {
        ui.horizontal(|ui| {
            for (i, (n, _)) in FAMILIES.iter().enumerate() {
                if choice(ui, b.family_tab == i, *n).clicked() {
                    b.family_tab = i;
                    if b.template.family != FAMILIES[i].1
                        && let Some(t) = template::library().iter().find(|t| t.family == FAMILIES[i].1)
                    {
                        b.choose(t);
                    }
                }
            }
        });
        let fam = FAMILIES[b.family_tab].1;
        ScrollArea::horizontal().id_salt("junctions").show(ui, |ui| {
            ui.horizontal(|ui| {
                for t in template::library().iter().filter(|t| t.family == fam) {
                    let on = std::ptr::eq(b.template, t);
                    let (rect, resp) = ui.allocate_exact_size(vec2(108.0, 112.0), Sense::click());
                    let bg = if on { Color32::from_rgb(70, 50, 18) } else if resp.hovered() { Color32::from_rgb(48, 60, 76) } else { Color32::from_rgb(28, 36, 47) };
                    ui.painter().rect(rect, 7.0, bg, Stroke::new(if on { 1.5 } else { 0.0 }, GOLD), egui::StrokeKind::Inside);
                    if ui.is_rect_visible(rect) {
                        let arms = Params { arms: t.arms.map_or(4, |a| a[0]), ..Default::default() };
                        let s = sketch(ui.ctx(), t, &arms);
                        paint_sketch(ui.painter(), Rect::from_min_size(rect.min + vec2(18.0, 6.0), vec2(72.0, 72.0)), &s, 0.0, t.close_up());
                    }
                    let g = ui.painter().layout(t.name.clone(), egui::FontId::proportional(11.0), INK, 98.0);
                    ui.painter().galley(rect.min + vec2(6.0, 81.0), g, INK);
                    if resp.on_hover_text(&t.text).clicked() {
                        b.choose(t);
                    }
                }
            });
        });
        let t = b.template;
        ui.label(RichText::new(&t.text).small());
        ui.label(dim(if t.adaptive { "Click a junction to rebuild it with its own roads, or anywhere else for a new one." } else { "Goes anywhere on dry land. It joins the roads its ends and approaches touch." }).small());
        ui.horizontal(|ui| {
            ui.label("Size");
            ui.add(egui::Slider::new(&mut b.params.scale, t.size[1]..=t.size[2]).fixed_decimals(2).suffix("×"));
            if let Some([_, lo, hi]) = t.arms {
                ui.label("Roads");
                ui.add(egui::Slider::new(&mut b.params.arms, lo..=hi));
            }
            let mut deg = b.params.angle.to_degrees().rem_euclid(360.0);
            ui.label("Turn");
            if ui.add(egui::DragValue::new(&mut deg).suffix("°").speed(1.0)).on_hover_text(format!("{} and {}; hold Shift for small steps", self.set.key(Act::SpinLeft).text(), self.set.key(Act::SpinRight).text())).changed() {
                b.params.angle = deg.to_radians();
            }
        });
        ui.collapsing("Road types used", |ui| {
            let lib = &g.world.net.lib;
            for (role, id) in &t.roads {
                ui.horizontal(|ui| {
                    ui.label(dim(match role.as_str() {
                        "arm" => "Approaches",
                        "main" => "Main road",
                        "side" | "cross" => "Crossing road",
                        "ring" => "Ring",
                        "ramp" => "Ramps",
                        "slip" => "Slip lanes",
                        "link" => "Links",
                        "bus" => "Busway",
                        "cd" => "Collector lanes",
                        _ => "Other",
                    }));
                    let now = b.params.roads.get(role).copied().or(lib.find(id));
                    let own = now.map(|i| lib.get(i).clone());
                    egui::ComboBox::from_id_salt(role).width(240.0).selected_text(own.as_ref().map_or(String::new(), |r| r.name.clone())).show_ui(ui, |ui| {
                        for (i, r) in lib.types.iter().enumerate().filter(|(_, r)| !r.id.contains('+') && own.as_ref().is_some_and(|o| o.one_way() == r.one_way() && (o.class == RoadClass::Ring) == (r.class == RoadClass::Ring) && r.class != RoadClass::Path)) {
                            if ui.selectable_label(now == Some(i as u16), &r.name).clicked() {
                                b.params.roads.insert(role.clone(), i as u16);
                            }
                        }
                    });
                });
            }
        });
    }

    fn design_options(&mut self, ui: &mut Ui, b: &mut Bench) {
        self.read_designs();
        if self.open.designs.is_empty() {
            ui.label("Drag a box around some of your roads to save them as a design you can place again, in any city.");
            return;
        }
        let mut gone = None;
        ScrollArea::horizontal().id_salt("designs").show(ui, |ui| {
            ui.horizontal(|ui| {
                for d in &self.open.designs {
                    let on = b.design.as_ref().is_some_and(|x| x.name == d.name);
                    let (rect, resp) = ui.allocate_exact_size(vec2(108.0, 100.0), Sense::click());
                    ui.painter().rect(rect, 7.0, if on { Color32::from_rgb(70, 50, 18) } else { Color32::from_rgb(28, 36, 47) }, Stroke::new(if on { 1.5 } else { 0.0 }, GOLD), egui::StrokeKind::Inside);
                    let s: Sketch = d.outline(P2::ZERO, 0.0).into_iter().map(|l| (l, 5.0, 0.0)).collect();
                    paint_sketch(ui.painter(), Rect::from_min_size(rect.min + vec2(18.0, 6.0), vec2(72.0, 68.0)), &s, 0.0, None);
                    let g = ui.painter().layout(d.name.clone(), egui::FontId::proportional(11.0), INK, 98.0);
                    ui.painter().galley(rect.min + vec2(6.0, 78.0), g, INK);
                    if resp.on_hover_text(text::plural(d.len(), "road", "roads")).clicked() {
                        b.design = Some(d.clone());
                    }
                }
            });
        });
        ui.horizontal(|ui| {
            if let Some(d) = b.design.clone() {
                let mut deg = b.angle.to_degrees().rem_euclid(360.0);
                ui.label("Turn");
                if ui.add(egui::DragValue::new(&mut deg).suffix("°")).changed() {
                    b.angle = deg.to_radians();
                }
                if ui.button("Copy another").clicked() {
                    b.design = None;
                }
                if ui.button("Delete this design").clicked() {
                    gone = Some(d.name.clone());
                }
            } else {
                ui.label(dim("Drag a box to copy more roads, or click a design to place it."));
            }
        });
        if let Some(n) = gone {
            self.open.confirm = Some(super::Confirm::DeleteDesign(n));
        }
    }

    // ------------------------------------------------------------------ buses
    pub(crate) fn click_bus(&mut self, g: &mut Game, p: P2) {
        // An existing stop joins the line being made; anywhere else becomes a new stop.
        let near = g.traffic.transit.stops.iter().find(|(_, s)| s.pos.distance(p) < 9.0).map(|x| x.0);
        let id = match near {
            Some(id) => id,
            None => {
                let road = g.graph.nearest_seg(p, 30.0, |s| g.world.net.segs().contains(s)).map(|x| g.world.road_name(x.0)).unwrap_or_default();
                let same = g.traffic.transit.stops.values().filter(|s| s.name.starts_with(&road)).count();
                let name = if same == 0 { road } else { format!("{road} {}", same + 1) };
                match g.traffic.transit.add_stop(&g.graph, &g.world.net, name, p) {
                    Ok(id) => {
                        self.audio.effect(lwr_audio::Effect::Place);
                        self.open.bus_fresh.push(id);
                        id
                    }
                    // Close enough to a stop to mean that one.
                    Err(e) => match g.traffic.transit.stops.iter().map(|(i, s)| (i, s.pos.distance(p))).min_by(|a, b| a.1.total_cmp(&b.1)).filter(|x| e.contains("already a stop") && x.1 < 40.0) {
                        Some((i, _)) => i,
                        None => return self.toast(e, true),
                    },
                }
            }
        };
        let t = &mut g.traffic.transit;
        let Some(line) = self.open.bus_line.filter(|l| t.lines.contains(*l)) else {
            if self.open.bus_stops.last() != Some(&id) {
                self.open.bus_stops.push(id);
            }
            return;
        };
        if t.lines[line].stops.contains(&id) {
            return self.toast("The line stops here already.", true);
        }
        // Where the detour is shortest.
        let at = |s: StopId| t.stops[s].pos;
        let v = &t.lines[line].stops;
        let extra = |i: usize| at(v[i]).distance(at(id)) + at(id).distance(at(v[(i + 1) % v.len()])) - at(v[i]).distance(at(v[(i + 1) % v.len()]));
        let i = (0..v.len()).min_by(|a, b| extra(*a).total_cmp(&extra(*b))).unwrap_or(0);
        let say = v.get(i).map(|s| format!("{} added after {}.", t.stops[id].name, t.stops[*s].name));
        let l = &mut t.lines[line];
        l.stops.insert((i + 1).min(l.stops.len()), id);
        l.trouble = None;
        if let Some(s) = say {
            self.note_here(s);
        }
    }
    /// Takes back the last stop of a line being planned. False when there is none.
    pub(crate) fn unclick_bus(&mut self, g: &mut Game) -> bool {
        let Some(id) = self.open.bus_stops.pop() else { return false };
        if self.open.bus_fresh.contains(&id) && !self.open.bus_stops.contains(&id) && !g.traffic.transit.lines.values().any(|l| l.stops.contains(&id)) {
            g.traffic.transit.remove_stop(id);
            self.open.bus_fresh.retain(|x| *x != id);
        }
        self.audio.effect(lwr_audio::Effect::Undo);
        true
    }
    /// The way round the stops in hand, or of the line that is open.
    pub(crate) fn bus_way(&mut self, g: &Game) -> Option<&BusWay> {
        let t = &g.traffic.transit;
        let stops = match self.open.bus_line.and_then(|l| t.lines.get(l)) {
            Some(l) => l.stops.clone(),
            None => self.open.bus_stops.clone(),
        };
        if stops.len() < 2 {
            self.open.bus_way = None;
        } else if self.open.bus_way.as_ref().is_none_or(|w| w.at != g.changed || w.stops != stops) {
            let way = g.traffic.round_trip(&g.graph, &stops, &g.tuning);
            self.open.bus_way = Some(BusWay { stops, at: g.changed, way });
        }
        self.open.bus_way.as_ref()
    }
    fn bus_options(&mut self, ui: &mut Ui, g: &mut Game) {
        const PAINT: [[u8; 3]; 8] = [[230, 120, 30], [60, 140, 220], [70, 170, 90], [200, 70, 150], [220, 190, 50], [120, 90, 210], [60, 180, 180], [200, 70, 60]];
        let way = self.bus_way(g).map(|w| w.way.as_ref().map(|x| (x.1, x.2)).map_err(String::clone));
        let t = &mut g.traffic.transit;
        self.open.bus_stops.retain(|s| t.stops.contains(*s));
        if self.open.bus_line.is_some_and(|l| !t.lines.contains(l)) {
            self.open.bus_line = None;
        }
        ScrollArea::vertical().id_salt("lines").max_height(66.0).show(ui, |ui| ui.horizontal_wrapped(|ui| {
            for (id, l) in t.lines.iter() {
                if ui.add(egui::Button::selectable(self.open.bus_line == Some(id), RichText::new(if l.name.trim().is_empty() { "No name" } else { &l.name }).color(colour32(l.colour)))).clicked() {
                    self.open.bus_line = Some(id);
                    self.open.bus_stops.clear();
                }
            }
            if choice(ui, self.open.bus_line.is_none(), "New line").clicked() {
                self.open.bus_line = None;
                self.open.bus_stops.clear();
            }
        }));
        if t.strike {
            ui.label(RichText::new("Bus drivers are on strike. Nothing will run until it ends.").color(BAD));
        }
        match self.open.bus_line {
            None => {
                let n = self.open.bus_stops.len();
                let mut again = None;
                if n > 0 {
                    let names: Vec<String> = self.open.bus_stops.iter().map(|s| t.stops[*s].name.clone()).collect();
                    ui.add(egui::Label::new(names.join("  →  ")).wrap());
                } else {
                    ui.label("Click the stops in the order the bus should visit them. Click beside a road to make a new stop. The bus goes round again from the last stop to the first.");
                }
                way_text(ui, &way);
                ui.horizontal(|ui| {
                    if ui.add_enabled(n >= 2 && way.as_ref().is_some_and(|w| w.is_ok()), egui::Button::new("Start the line")).clicked() {
                        // The first number that no line has.
                        let k = (0..).find(|k| !t.lines.values().any(|l| l.name == format!("Line {}", k + 1))).unwrap();
                        let time = way.as_ref().and_then(|w| w.as_ref().ok()).map(|w| w.1);
                        let stops = std::mem::take(&mut self.open.bus_stops);
                        self.open.bus_fresh.clear();
                        match t.add_line(format!("Line {}", k + 1), PAINT[k % 8], stops, way.as_ref().and_then(|w| w.as_ref().ok()).map_or(4, |w| buses_for(w.1)), 10.0) {
                            Ok(id) => {
                                if let Some(r) = time {
                                    let l = &mut t.lines[id];
                                    (l.round, l.headway) = (r, r / l.buses.max(1) as f32);
                                }
                                self.open.bus_line = Some(id);
                                self.audio.effect(lwr_audio::Effect::Good);
                                self.tutor.did(Did::Bus);
                            }
                            Err(e) => self.toast(e, true),
                        }
                    }
                    if n > 0 && ui.button("Take back the last stop").on_hover_text("Or right-click").clicked() {
                        again = Some(false);
                    }
                    if n > 0 && ui.button("Start again").clicked() {
                        again = Some(true);
                    }
                });
                if let Some(all) = again {
                    while self.unclick_bus(g) && all {}
                }
            }
            Some(id) => {
                let mut close = false;
                let name = t.lines[id].name.clone();
                let month = g.tuning.bus_cost_month;
                let names: Vec<String> = t.lines[id].stops.iter().filter_map(|s| t.stops.get(*s)).map(|s| s.name.clone()).collect();
                let l = &mut t.lines[id];
                ui.horizontal(|ui| {
                    ui.add(egui::TextEdit::singleline(&mut l.name).char_limit(24).desired_width(120.0));
                    ui.color_edit_button_srgb(&mut l.colour);
                    ui.label("Buses");
                    ui.add(egui::Slider::new(&mut l.buses, 0..=40));
                    ui.label("Fare");
                    ui.add(egui::Slider::new(&mut l.fare, 0.0..=60.0).prefix("ZMW ").fixed_decimals(0));
                });
                ui.label(dim(format!("{} running, one about every {}. {} riders last month. Buses cost {} a month.", l.running.len(), text::duration(l.headway), text::number(l.riders_last as i64), text::money(Money::from_f64(month * l.buses as f64)))).small());
                if let Some(w) = &l.trouble {
                    ui.label(RichText::new(w).color(BAD));
                }
                way_text(ui, &way);
                if let Some(Ok((_, time))) = &way {
                    let want = buses_for(*time);
                    if want.abs_diff(l.buses) > 1 {
                        ui.horizontal(|ui| {
                            ui.label(dim(format!("About {want} buses would give one every three minutes.")).small());
                            if ui.small_button(format!("Use {want}")).clicked() {
                                l.buses = want;
                            }
                        });
                    }
                }
                let (mut drop_stop, mut earlier) = (None, None);
                ScrollArea::vertical().id_salt("stops").max_height(74.0).show(ui, |ui| {
                    ui.horizontal_wrapped(|ui| {
                        for (i, n) in names.iter().enumerate() {
                            ui.menu_button(RichText::new(format!("{}. {n}", i + 1)).small(), |ui| {
                                if i > 0 && ui.button("Visit it earlier").clicked() {
                                    earlier = Some(i);
                                    ui.close();
                                }
                                if i + 1 < names.len() && ui.button("Visit it later").clicked() {
                                    earlier = Some(i + 1);
                                    ui.close();
                                }
                                if ui.add_enabled(names.len() > 2, egui::Button::new("Take it off the line")).clicked() {
                                    drop_stop = Some(i);
                                    ui.close();
                                }
                            });
                        }
                    });
                });
                if let Some(i) = drop_stop.filter(|_| l.stops.len() > 2) {
                    l.stops.remove(i);
                    l.trouble = None;
                }
                if let Some(i) = earlier.filter(|i| *i < l.stops.len()) {
                    l.stops.swap(i, i - 1);
                    l.trouble = None;
                }
                ui.horizontal(|ui| {
                    let once = (3..=20).contains(&l.stops.len()) && l.stops.iter().enumerate().all(|(i, s)| !l.stops[..i].contains(s));
                    if ui.add_enabled(once, egui::Button::new("Come back the same way")).on_disabled_hover_text("For a line of 3 to 20 stops that visits each once.").on_hover_text("Adds the stops again in reverse order. Stops serve one side of the road, so put stops on both sides for a true return.").clicked() {
                        let back: Vec<StopId> = l.stops.iter().rev().skip(1).take(l.stops.len().saturating_sub(2)).copied().collect();
                        l.stops.extend(back);
                    }
                    close = ui.button("Close this line").clicked();
                    ui.label(dim("Click the map to add stops. Click a stop's name to move it or take it off.").small());
                });
                if close {
                    self.open.line_name = if name.trim().is_empty() { "this line".into() } else { name };
                    self.open.confirm = Some(super::Confirm::CloseLine(id));
                }
            }
        }
    }

    // ------------------------------------------------------------------ road designer
    pub(super) fn road_designer(&mut self, ctx: &Context, g: &mut Game) {
        let mut open = true;
        let d = &mut self.open.draft;
        let mut build = false;
        egui::Window::new("Road designer").open(&mut open).default_width(560.0).default_pos(pos2(180.0, 90.0)).collapsible(false).show(ctx, |ui| {
            ui.horizontal(|ui| {
                ui.label("Name");
                ui.add(egui::TextEdit::singleline(&mut d.name).desired_width(180.0));
                egui::ComboBox::from_id_salt("class").selected_text(d.class.name()).show_ui(ui, |ui| {
                    for c in [RoadClass::Local, RoadClass::Rural, RoadClass::Collector, RoadClass::Arterial, RoadClass::Ramp, RoadClass::Motorway] {
                        ui.selectable_value(&mut d.class, c, c.name());
                    }
                });
                ui.add(egui::Slider::new(&mut d.speed, 20.0..=120.0).step_by(10.0).suffix(" km/h"));
                ui.checkbox(&mut d.bays, "Bus bays");
            });
            let r = d.road();
            cross_section(ui, &r, vec2(ui.available_width().min(620.0), 64.0));
            ui.label(dim("Left to right, looking along the road. Traffic drives on the left, so forward lanes come first.").small());
            let kinds = [(StripKind::Pavement, "Pavement", 2.0), (StripKind::Verge, "Verge", 1.5), (StripKind::Parking, "Parking", 2.1), (StripKind::Shoulder, "Hard shoulder", 2.8), (StripKind::Forward, "Forward lane", 3.3), (StripKind::Median, "Median", 2.0), (StripKind::Back, "Oncoming lane", 3.3)];
            let mut change: Option<(usize, i32)> = None;
            ScrollArea::vertical().max_height(260.0).min_scrolled_height(260.0).show(ui, |ui| {
                let n = d.strips.len();
                for (i, s) in d.strips.iter_mut().enumerate() {
                    ui.horizontal(|ui| {
                        let (r, _) = ui.allocate_exact_size(vec2(12.0, 16.0), Sense::hover());
                        ui.painter().rect_filled(r, 2.0, strip_colour(s));
                        let was = s.kind;
                        egui::ComboBox::from_id_salt(("kind", i)).width(120.0).selected_text(kinds.iter().find(|k| k.0 == s.kind).unwrap().1).show_ui(ui, |ui| {
                            for (k, t, _) in kinds {
                                ui.selectable_value(&mut s.kind, k, t);
                            }
                        });
                        if s.kind != was {
                            s.width = kinds.iter().find(|k| k.0 == s.kind).unwrap().2;
                            s.mask = if s.is_lane() { ClassMask::ALL } else { ClassMask::NONE };
                        }
                        let (lo, hi) = if s.is_lane() { (2.5, 5.5) } else { (0.5, 12.0) };
                        ui.add(egui::Slider::new(&mut s.width, lo..=hi).step_by(0.1).suffix(" m"));
                        if s.is_lane() {
                            let mut bus = s.mask == ClassMask::TRANSIT;
                            if ui.checkbox(&mut bus, "Buses only").changed() {
                                s.mask = if bus { ClassMask::TRANSIT } else { ClassMask::ALL };
                            }
                        }
                        if ui.add_enabled(i > 0, egui::Button::new("↑").small()).clicked() {
                            change = Some((i, -1));
                        }
                        if ui.add_enabled(i + 1 < n, egui::Button::new("↓").small()).clicked() {
                            change = Some((i, 1));
                        }
                        if ui.small_button("Remove").clicked() {
                            change = Some((i, 0));
                        }
                    });
                }
            });
            match change {
                Some((i, 0)) => {
                    d.strips.remove(i);
                }
                Some((i, k)) => d.strips.swap(i, (i as i32 + k) as usize),
                None => {}
            }
            ui.horizontal(|ui| {
                ui.menu_button("Add a strip", |ui| {
                    for (k, t, w) in kinds {
                        if ui.button(t).clicked() {
                            let s = Strip { kind: k, width: w, mask: if matches!(k, StripKind::Forward | StripKind::Back) { ClassMask::ALL } else { ClassMask::NONE } };
                            // Lanes go beside their own kind; other strips go on the outside.
                            let at = match k {
                                StripKind::Forward => d.strips.iter().rposition(|x| x.kind == k).map_or(d.strips.len() / 2, |i| i + 1),
                                StripKind::Back => d.strips.iter().position(|x| x.kind == k).unwrap_or(d.strips.len()),
                                StripKind::Median => d.strips.iter().position(|x| x.kind == StripKind::Back).unwrap_or(d.strips.len()),
                                _ => d.strips.len(),
                            };
                            d.strips.insert(at, s);
                        }
                    }
                });
                if ui.button("Mirror the left side").on_hover_text("Makes the right side match the left").clicked() {
                    let cut = d.strips.iter().rposition(|s| s.kind == StripKind::Forward).map_or(0, |i| i + 1);
                    let mid: Vec<Strip> = d.strips.get(cut).filter(|s| s.kind == StripKind::Median).copied().into_iter().collect();
                    let left: Vec<Strip> = d.strips[..cut].to_vec();
                    let right = left.iter().rev().map(|s| Strip { kind: if s.kind == StripKind::Forward { StripKind::Back } else { s.kind }, ..*s });
                    d.strips = left.iter().copied().chain(mid).chain(right).collect();
                }
                if let Some(b) = &self.bench && ui.button("Copy the chosen road").clicked() {
                    let r = g.world.net.lib.get(b.road);
                    (d.class, d.speed, d.surface, d.strips, d.bays) = (r.class, r.speed, r.surface, r.strips.clone(), r.bus_bays);
                }
            });
            let ok = r.validate().and_then(|_| if r.id == "own_" { Err("Give the road a name.".into()) } else { Ok(()) }).and_then(|_| if g.world.net.lib.find(&r.id).is_some() { Err("You already have a road with this name.".into()) } else { Ok(()) });
            ui.label(format!("{:.1} m wide, {} a metre", r.width(), text::money(Money::from_f64(r.cost as f64))));
            if let Err(e) = &ok {
                ui.label(RichText::new(e).color(GOLD));
            }
            build = ui.add_enabled(ok.is_ok(), egui::Button::new("Save and use")).clicked();
        });
        if build {
            let r = self.open.draft.road();
            if let Err(e) = self.files.write_road(&r) {
                self.toast(e, true);
            }
            let ix = g.world.net.lib.add(r);
            if let Some(b) = &mut self.bench {
                b.road = ix;
                b.class_tab = 6;
                if b.tool == Tool::Look {
                    b.take(Tool::Road);
                }
            }
            open = false;
        }
        if !open {
            self.open.flip(Win::RoadDesigner);
        }
    }
    /// Asks for a name and saves the roads in the box as a design.
    pub(super) fn save_design(&mut self, ctx: &Context, g: &Game) {
        let Some((name, segs)) = &mut self.open.new_design else { return };
        let mut done = None;
        let was = self.open.designs.iter().any(|d| d.name.eq_ignore_ascii_case(&crate::files::safe(name)));
        let r = egui::Modal::new(Id::unique("design")).show(ctx, |ui| {
            ui.set_width(320.0);
            ui.label(RichText::new("Save as a design").strong().color(GOLD));
            ui.label(format!("{} in the box.", text::plural(segs.len(), "road", "roads")));
            let box_ = ui.add(egui::TextEdit::singleline(name).char_limit(crate::files::NAME_LENGTH));
            if ui.memory(|m| m.focused().is_none()) {
                box_.request_focus();
            }
            if was {
                ui.label(RichText::new("You have a design with this name. Saving replaces it.").color(GOLD));
            }
            ui.horizontal(|ui| {
                if ui.add_enabled(!name.trim().is_empty(), egui::Button::new(if was { "Replace" } else { "Save" })).clicked() {
                    done = Some(true);
                }
                if ui.button("Never mind").clicked() {
                    done = Some(false);
                }
            });
        });
        if r.should_close() && done.is_none() {
            done = Some(false);
        }
        let Some(save) = done else { return };
        let (name, segs) = self.open.new_design.take().unwrap();
        let name = crate::files::safe(&name);
        if save {
            let segs: Vec<SegId> = segs.into_iter().filter(|s| g.world.net.segs().contains(*s)).collect();
            let v = 1 + self.open.designs.iter().filter(|d| d.name == name).map(|d| d.version).max().unwrap_or(0);
            let b = lwr_world::edit::Blueprint::copy(&g.world.net, &name, v, &segs);
            match self.files.write_design(&b) {
                Ok(()) => {
                    self.open.designs.retain(|d| !d.name.eq_ignore_ascii_case(&name));
                    self.open.designs.push(std::sync::Arc::new(b));
                    self.toast("Design saved. Click it to place it.", false);
                }
                Err(e) => self.toast(e, true),
            }
        }
    }
    /// Price of changing one road to another type, for the road panel.
    pub(super) fn price_of_change(&mut self, g: &mut Game, s: SegId, road: u16) -> Result<Money, String> {
        let p = preview(g, &crate::tools::Op::Change { segs: vec![s], road, turn: vec![] });
        p.trouble.map_or(Ok(p.quote.total()), Err)
    }
}
