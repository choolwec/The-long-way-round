//! Finding one's way: the small map, search, saved views, the name under the pointer and the right-click menu.
use super::*;
use crate::tools::Op;
use egui::{Color32, ColorImage, Pos2, Rect, ScrollArea, Sense, TextureHandle, pos2};
use lwr_core::Vec2 as P2;
use lwr_world::terrain::HALF;
use lwr_world::{AreaMap, RoadClass, SiteKind};

const SIZE: usize = 288;

/// Where something found is, and what to choose when going there.
#[derive(Clone, Debug)]
pub struct Found {
    pub name: String,
    pub kind: &'static str,
    pub at: P2,
    pub pick: Pick,
}
#[derive(Default)]
pub struct Guide {
    map: Option<(TextureHandle, u64, Instant)>,
    pub folded: bool,
    pub finding: bool,
    pub words: String,
    pub hits: Vec<Found>,
    asked: String,
    chosen: usize,
    /// What the pointer rests on, since when, and where the pointer was.
    pub over: Pick,
    over_text: Vec<String>,
    looked: Option<Instant>,
    pub menu: Option<(Pos2, Pick)>,
}

/// Roads, land and water from above; roads take the colour of how traffic moves on them.
fn draw(g: &Game, p: crate::settings::Palette) -> ColorImage {
    let mut px = vec![Color32::BLACK; SIZE * SIZE];
    let at = |x: usize, y: usize| P2::new((x as f32 + 0.5) / SIZE as f32 * 2.0 - 1.0, 1.0 - (y as f32 + 0.5) / SIZE as f32 * 2.0) * HALF;
    for y in 0..SIZE {
        for x in 0..SIZE {
            let q = at(x, y);
            px[y * SIZE + x] = if g.world.terrain.is_water(q) {
                Color32::from_rgb(38, 74, 104)
            } else {
                let c = g.world.areas.cells[AreaMap::index(q)];
                match c.kind {
                    AreaType::Countryside => Color32::from_rgb(40, 52, 40),
                    AreaType::Escarpment => Color32::from_rgb(50, 58, 46),
                    AreaType::Industry => Color32::from_rgb(66, 60, 48),
                    AreaType::Commercial => Color32::from_rgb(58, 66, 82),
                    _ => Color32::from_rgb(58, 60, 58),
                }
            };
        }
    }
    let f = &g.traffic.flow;
    let mut roads: Vec<_> = g.world.net.segs().iter().map(|(id, s)| (g.world.net.road(id).class, id, s.curve)).filter(|r| r.0 != RoadClass::Path).collect();
    roads.sort_by_key(|r| (matches!(r.0, RoadClass::Collector) as u8) + 2 * matches!(r.0, RoadClass::Arterial) as u8 + 3 * matches!(r.0, RoadClass::Motorway) as u8);
    for (class, id, curve) in roads {
        let wide = match class {
            RoadClass::Motorway | RoadClass::Arterial => 1,
            _ => 0,
        };
        let main = !matches!(class, RoadClass::Local | RoadClass::Rural);
        // The slower of the two directions, where enough vehicles pass to tell.
        let slow = g.graph.seg(id).into_iter().flat_map(|q| q.links).filter(|l| *l != NO_IX && f.hourly(f.stats.link_flow[*l as usize]) > 60.0).map(|l| 1.0 - (f.stats.link_speed[l as usize] / g.graph.links[l as usize].speed.max(1.0)).min(1.0)).fold(0.0, f32::max);
        let c = if slow > 0.35 { colour32(p.at(slow)) } else if main { Color32::from_rgb(196, 202, 208) } else { Color32::from_rgb(112, 118, 122) };
        for q in curve.flatten(8.0) {
            let (x, y) = (((q.x / HALF + 1.0) * 0.5 * SIZE as f32) as i32, ((1.0 - q.y / HALF) * 0.5 * SIZE as f32) as i32);
            for dy in 0..=wide {
                for dx in 0..=wide {
                    let (x, y) = (x + dx, y + dy);
                    if (0..SIZE as i32).contains(&x) && (0..SIZE as i32).contains(&y) {
                        px[y as usize * SIZE + x as usize] = c;
                    }
                }
            }
        }
    }
    ColorImage::new([SIZE, SIZE], px)
}

impl App {
    /// The whole region in the corner: click or drag to go there.
    pub(super) fn small_map(&mut self, ctx: &Context, g: &Game) {
        if self.guide.map.as_ref().is_none_or(|m| m.1 != g.changed && m.2.elapsed().as_secs_f32() > 0.6 || m.2.elapsed().as_secs_f32() > 6.0) && !self.guide.folded {
            let img = draw(g, self.set.palette);
            match &mut self.guide.map {
                Some(m) => {
                    m.0.set(img, egui::TextureOptions::LINEAR);
                    (m.1, m.2) = (g.changed, Instant::now());
                }
                m => *m = Some((ctx.load_texture("map", img, egui::TextureOptions::LINEAR), g.changed, Instant::now())),
            }
        }
        let r = ctx.content_rect();
        let side = (r.height() * 0.24).clamp(172.0, 240.0);
        // On a small screen the tools need the room.
        if r.height() < 560.0 {
            self.guide.folded = true;
        }
        let mut go = None;
        egui::Area::new(Id::unique("small map")).anchor(Align2::LEFT_BOTTOM, vec2(8.0, -8.0)).show(ctx, |ui| {
            card().inner_margin(Margin::same(5)).show(ui, |ui| {
                let tip = format!("{} ({})", Act::Map.text(), self.set.key(Act::Map).text());
                if self.guide.folded {
                    if ui.button("Map").on_hover_text(tip).clicked() {
                        self.guide.folded = false;
                    }
                    return;
                }
                let Some(m) = &self.guide.map else { return };
                let (rect, e) = ui.allocate_exact_size(vec2(side, side), Sense::click_and_drag());
                let p = ui.painter().with_clip_rect(rect);
                p.image(m.0.id(), rect, Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), Color32::WHITE);
                let to = |q: P2| pos2(rect.left() + (q.x / HALF + 1.0) * 0.5 * side, rect.top() + (1.0 - q.y / HALF) * 0.5 * side);
                // What the camera sees.
                let cam = self.cam.now;
                let aspect = r.width() / r.height();
                let eye = cam.eye();
                let see: Vec<Pos2> = [(0.0, 0.25), (1.0, 0.25), (1.0, 1.0), (0.0, 1.0)]
                    .iter()
                    .map(|(x, y)| {
                        let d = cam.ray(P2::new(*x, *y), aspect);
                        let t = if d.z < -0.02 { (eye.z - cam.target.z) / -d.z } else { 5000.0 };
                        to((eye + d * t.min(5000.0)).truncate())
                    })
                    .collect();
                p.add(egui::Shape::closed_line(see, Stroke::new(1.5, Color32::WHITE)));
                for i in g.incidents.values().filter(|i| i.delay <= 0.0 || i.sent) {
                    p.circle(to(i.pos), 3.5, BAD, Stroke::new(1.0, Color32::BLACK));
                }
                for b in &g.story.active {
                    p.circle(to(b.at), 4.0, GOLD, Stroke::new(1.0, Color32::BLACK));
                }
                if e.clicked() || e.dragged() {
                    go = e.interact_pointer_pos().map(|q| P2::new((q.x - rect.left()) / side * 2.0 - 1.0, 1.0 - (q.y - rect.top()) / side * 2.0) * HALF);
                }
                let near = e.hover_pos().and_then(|q| g.story.active.iter().find(|b| to(b.at).distance(q) < 7.0));
                match near {
                    Some(b) => e.on_hover_text(&b.title),
                    None => e.on_hover_text("Click to go there. Gold: briefs. Red dots: incidents. Coloured roads: slow traffic."),
                };
                ui.horizontal(|ui| {
                    ui.spacing_mut().item_spacing.x = 4.0;
                    if ui.small_button("Find…").on_hover_text(format!("{} ({})", Act::Find.text(), self.set.key(Act::Find).text())).clicked() {
                        self.guide.finding = true;
                        self.guide.words.clear();
                    }
                    if ui.small_button("North up").on_hover_text("Turns the view to face north").clicked() {
                        self.cam.goal.yaw = 0.0;
                        self.cam.now.yaw = (self.cam.now.yaw + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
                    }
                    if ui.small_button("Hide").on_hover_text(tip).clicked() {
                        self.guide.folded = true;
                    }
                });
            });
        });
        if let Some(p) = go {
            self.cam.go(p, None);
            self.follow = false;
        }
    }

    /// Everything with a name that contains the words.
    pub fn find(g: &Game, words: &str) -> Vec<Found> {
        let w = words.trim().to_lowercase();
        if w.is_empty() {
            return vec![];
        }
        let mut v: Vec<(usize, Found)> = vec![];
        let mut add = |name: String, kind: &'static str, at: P2, pick: Pick| {
            if let Some(i) = name.to_lowercase().find(&w) {
                let start = i == 0 || name.to_lowercase().as_bytes()[i - 1] == b' ';
                v.push((if i == 0 { 0 } else if start { 1 } else { 2 }, Found { name, kind, at, pick }));
            }
        };
        let mut seen = std::collections::HashSet::new();
        for (id, s) in g.world.net.segs().iter() {
            let n = g.world.road_name(id);
            if seen.insert(n.clone()) {
                add(n, "Road", s.curve.at(0.5), Pick::Road(id));
            }
        }
        for (id, b) in g.world.buildings.iter() {
            if let Some((_, n)) = &b.site {
                add(n.clone(), "Place", b.obb.c, Pick::Building(id));
            }
        }
        for (_, l) in g.traffic.transit.lines.iter() {
            if let Some(s) = l.stops.first().and_then(|s| g.traffic.transit.stops.get(*s).map(|x| (*s, x.pos))) {
                add(l.name.clone(), "Bus line", s.1, Pick::Stop(s.0));
            }
        }
        for (id, s) in g.traffic.transit.stops.iter() {
            add(s.name.clone(), "Bus stop", s.pos, Pick::Stop(id));
        }
        for a in &g.world.area_seeds {
            let at = P2::from(a.centre);
            add(a.name.clone(), "District", at, Pick::Area(at));
        }
        for b in &g.story.active {
            add(b.title.clone(), "Brief", b.at, Pick::None);
        }
        v.sort_by(|a, b| (a.0, a.1.name.len(), &a.1.name).cmp(&(b.0, b.1.name.len(), &b.1.name)));
        v.into_iter().map(|x| x.1).take(40).collect()
    }
    pub(super) fn find_box(&mut self, ctx: &Context, g: &Game) {
        if !self.guide.finding {
            return;
        }
        let (mut open, mut take) = (true, None);
        if ctx.input(|i| i.key_pressed(egui::Key::Escape)) {
            open = false;
        }
        egui::Area::new(Id::unique("find")).order(egui::Order::Foreground).anchor(Align2::CENTER_TOP, vec2(0.0, 84.0)).show(ctx, |ui| {
            card().stroke(Stroke::new(1.0, GOLD)).show(ui, |ui| {
                ui.set_width(380.0);
                ui.horizontal(|ui| {
                    let e = ui.add(egui::TextEdit::singleline(&mut self.guide.words).hint_text("A road, place, district or bus line").desired_width(320.0).char_limit(60));
                    e.request_focus();
                    if ui.button("×").on_hover_text("Close").clicked() {
                        open = false;
                    }
                });
                if self.guide.asked != self.guide.words {
                    self.guide.asked = self.guide.words.clone();
                    self.guide.hits = Self::find(g, &self.guide.words);
                    self.guide.chosen = 0;
                }
                let n = self.guide.hits.len();
                ui.input(|i| {
                    if i.key_pressed(egui::Key::ArrowDown) && n > 0 {
                        self.guide.chosen = (self.guide.chosen + 1) % n;
                    }
                    if i.key_pressed(egui::Key::ArrowUp) && n > 0 {
                        self.guide.chosen = (self.guide.chosen + n - 1) % n;
                    }
                    if i.key_pressed(egui::Key::Enter) {
                        take = self.guide.hits.get(self.guide.chosen).cloned();
                    }
                });
                if n == 0 && !self.guide.words.trim().is_empty() {
                    ui.label(dim("Nothing has that name."));
                }
                ScrollArea::vertical().max_height(300.0).show(ui, |ui| {
                    for (i, h) in self.guide.hits.iter().enumerate() {
                        let r = ui
                            .horizontal(|ui| {
                                ui.set_width(360.0);
                                ui.add_sized([62.0, 18.0], egui::Label::new(dim(h.kind).small()));
                                ui.add(egui::Button::selectable(i == self.guide.chosen, &h.name).truncate())
                            })
                            .inner;
                        if i == self.guide.chosen {
                            r.scroll_to_me(None);
                        }
                        if r.clicked() {
                            take = Some(h.clone());
                        }
                    }
                });
            });
        });
        if let Some(h) = take {
            self.cam.go(h.at, Some(if h.kind == "District" { 900.0 } else { 260.0 }));
            self.follow = false;
            self.set_pick(h.pick);
            open = false;
        }
        if !open {
            self.guide.finding = false;
        }
    }

    /// One line about whatever the pointer rests on, so that a click is never a guess.
    fn about(&self, g: &Game, p: Pick) -> Vec<String> {
        let net = &g.world.net;
        match p {
            Pick::Vehicle(v) => {
                let Some(x) = g.traffic.flow.veh.get(v) else { return vec![] };
                vec![format!("{}, {}", g.driver_name(x), x.class.name().to_lowercase()), format!("{:.0} km/h, going to {}", x.v * 3.6, lwr_people::place_name(&g.world, x.trip.to))]
            }
            Pick::Road(s) => {
                let Some(q) = g.graph.seg(s).filter(|_| net.segs().contains(s)) else { return vec![] };
                let f = &g.traffic.flow;
                let l: Vec<_> = q.links.into_iter().filter(|l| *l != NO_IX).collect();
                let flow: f32 = l.iter().map(|l| f.hourly(f.stats.link_flow[*l as usize])).sum();
                let v = l.iter().map(|l| f.stats.link_speed[*l as usize]).fold(f32::MAX, f32::min) * 3.6;
                vec![format!("{}, {}", g.world.road_name(s), net.road(s).name.to_lowercase()), if flow < 1.0 { format!("No traffic, limit {:.0} km/h", net.limit(s)) } else { format!("{flow:.0} vehicles an hour, {v:.0} of {:.0} km/h", net.limit(s)) }]
            }
            Pick::Junction(n) if net.nodes().contains(n) => {
                let how = match &net.node(n).control {
                    lwr_world::Control::Signals(_) => "Signals",
                    lwr_world::Control::AllWayStop => "All stop",
                    _ => "Priority",
                };
                vec![g.world.node_name(n), format!("{how}, {:.0} s lost a vehicle", g.junction_delay(n))]
            }
            Pick::Building(b) if g.world.buildings.contains(b) => g.building_sheet(b).map(|s| vec![s.title, s.subtitle]).unwrap_or_default(),
            Pick::Stop(s) => g.traffic.transit.stops.get(s).map(|x| vec![format!("{} stop", x.name), format!("{} waiting", x.waiting.len())]).unwrap_or_default(),
            _ => vec![],
        }
    }
    pub(super) fn hover_name(&mut self, ctx: &Context, g: &Game) {
        let still = self.bench.as_ref().is_some_and(|b| b.tool == Tool::Look) && self.hover.is_some() && self.guide.menu.is_none() && !ctx.input(|i| i.pointer.any_down());
        if !still {
            self.guide.over = Pick::None;
            return;
        }
        let Some(at) = ctx.pointer_latest_pos() else { return };
        if self.guide.looked.is_none_or(|t| t.elapsed().as_millis() > 90) {
            self.guide.looked = Some(Instant::now());
            let p = match self.what_is_at(ctx, g, at) {
                Pick::Area(_) => Pick::None,
                p => p,
            };
            self.guide.over = p;
            self.guide.over_text = self.about(g, p);
        }
        if self.guide.over == Pick::None || self.guide.over == self.pick || self.guide.over_text.is_empty() {
            return;
        }
        let left = at.x > ctx.content_rect().right() - 280.0;
        egui::Area::new(Id::unique("name")).order(egui::Order::Tooltip).pivot(if left { Align2::RIGHT_TOP } else { Align2::LEFT_TOP }).fixed_pos(at + vec2(if left { -14.0 } else { 18.0 }, 14.0)).interactable(false).show(ctx, |ui| {
            card().inner_margin(Margin::symmetric(8, 5)).show(ui, |ui| {
                ui.set_max_width(260.0);
                ui.spacing_mut().item_spacing.y = 1.0;
                for (i, t) in self.guide.over_text.iter().enumerate() {
                    ui.label(if i == 0 { RichText::new(t).strong() } else { dim(t).small() });
                }
            });
        });
    }

    /// What can be done with the thing under a right-click.
    pub(super) fn right_menu(&mut self, ctx: &Context, g: &mut Game) {
        let Some((at, p)) = self.guide.menu else { return };
        let gone = match p {
            Pick::Vehicle(v) => !g.traffic.flow.veh.contains(v),
            Pick::Road(s) => !g.world.net.segs().contains(s),
            Pick::Junction(n) => !g.world.net.nodes().contains(n),
            Pick::Stop(s) => !g.traffic.transit.stops.contains(s),
            _ => false,
        };
        if gone || ctx.input(|i| i.key_pressed(egui::Key::Escape)) {
            self.guide.menu = None;
            return;
        }
        let name = self.about(g, p).into_iter().next().unwrap_or("This area".into());
        let mut done = false;
        let mut take = None;
        let r = ctx.content_rect();
        let pivot = Align2([if at.x > r.right() - 220.0 { Align::Max } else { Align::Min }, if at.y > r.bottom() - 220.0 { Align::Max } else { Align::Min }]);
        let e = egui::Area::new(Id::unique("right menu")).order(egui::Order::Foreground).pivot(pivot).fixed_pos(at).show(ctx, |ui| {
            card().inner_margin(Margin::same(6)).show(ui, |ui| {
                ui.set_width(196.0);
                ui.spacing_mut().item_spacing.y = 2.0;
                ui.add(egui::Label::new(RichText::new(name).small().strong().color(GOLD)).truncate());
                let mut item = |ui: &mut Ui, t: &str| {
                    let hit = ui.add(egui::Button::new(t).frame_when_inactive(false).min_size(vec2(190.0, 24.0))).clicked();
                    done |= hit;
                    hit
                };
                if item(ui, "Open its panel") {
                    self.set_pick(p);
                }
                match p {
                    Pick::Vehicle(_) => {
                        if item(ui, "Follow") {
                            self.set_pick(p);
                            self.follow = true;
                            self.cam.goal.distance = self.cam.goal.distance.min(120.0);
                            self.tutor.did(Did::Followed);
                        }
                        if item(ui, "Everyone going to the same place") {
                            self.set_pick(p);
                            self.show_same = true;
                        }
                    }
                    Pick::Road(s) => {
                        if item(ui, "Show who uses it") {
                            self.set_pick(p);
                            self.show_users = true;
                        }
                        if item(ui, "Build another like it") {
                            take = Some((Tool::Road, g.world.net.seg(s).road));
                        }
                        if item(ui, "Change its type") {
                            take = Some((Tool::Change, g.world.net.seg(s).road));
                        }
                        if g.world.net.seg(s).owner != lwr_world::Owner::Authority && item(ui, "Demolish it") {
                            self.do_op(g, &Op::Remove(vec![s]));
                        }
                    }
                    Pick::Junction(n) => {
                        if item(ui, "Show who uses it") {
                            self.set_pick(p);
                            self.show_users = true;
                        }
                        if item(ui, "Rebuild it as…") {
                            take = Some((Tool::Junction, 0));
                        }
                        if matches!(g.world.net.node(n).control, lwr_world::Control::Signals(_)) && item(ui, "Signal timings") {
                            self.set_pick(p);
                            self.sheet.tab = 1;
                        }
                    }
                    _ => {}
                }
                if item(ui, "Centre the view here")
                    && let Some(h) = self.place_of(g, p)
                {
                    self.cam.go(h, None);
                    self.follow = false;
                }
            });
        });
        if let Some((t, road)) = take {
            self.take_tool(t.clone());
            if let Some(b) = &mut self.bench
                && t != Tool::Junction
            {
                b.pick_road(road);
            }
        }
        let away = ctx.input(|i| i.pointer.any_pressed()) && !e.response.contains_pointer();
        if done || away {
            self.guide.menu = None;
        }
    }
    fn place_of(&self, g: &Game, p: Pick) -> Option<P2> {
        Some(match p {
            Pick::Vehicle(v) => self.pose_of(v)?.pos.truncate(),
            Pick::Road(s) => g.world.net.seg(s).curve.at(0.5),
            Pick::Junction(n) => g.world.net.node(n).pos,
            Pick::Building(b) => g.world.buildings.get(b)?.obb.c,
            Pick::Stop(s) => g.traffic.transit.stops.get(s)?.pos,
            Pick::Area(p) => p,
            Pick::None => return None,
        })
    }

    /// Number keys keep and recall views; Home goes back to the middle of the city.
    pub(crate) fn views(&mut self, ctx: &Context, g: &Game) {
        if ctx.egui_wants_keyboard_input() {
            return;
        }
        const KEYS: [egui::Key; 6] = [egui::Key::Num4, egui::Key::Num5, egui::Key::Num6, egui::Key::Num7, egui::Key::Num8, egui::Key::Num9];
        for (i, k) in KEYS.into_iter().enumerate() {
            let (hit, keep) = ctx.input(|x| (x.key_pressed(k), x.modifiers.command));
            if !hit || Act::ALL.iter().any(|a| self.set.key(*a) == crate::settings::Bind { key: k, ctrl: keep }) {
                continue;
            }
            let name = format!("{}/{}", self.city_name, i + 4);
            if keep {
                let c = self.cam.goal;
                self.set.views.insert(name, [c.target.x, c.target.y, c.yaw, c.pitch, c.distance]);
                self.set.save(&self.files.root);
                self.note_here(format!("View kept. Press {} to come back to it.", i + 4));
            } else if let Some(v) = self.set.views.get(&name).copied() {
                self.follow = false;
                self.cam.goal = lwr_render::Camera { target: glam::vec3(v[0], v[1], 0.0), yaw: v[2], pitch: v[3], distance: v[4] };
            } else {
                self.note_here(format!("No view is kept under {}. Ctrl+{} keeps the present one.", i + 4, i + 4));
            }
        }
        if self.pressed(ctx, Act::Centre) {
            self.follow = false;
            let hall = g.world.buildings.values().find(|b| b.site.as_ref().is_some_and(|s| s.0 == SiteKind::BusStation)).map_or(P2::ZERO, |b| b.obb.c);
            self.cam.go(hall, Some(900.0));
        }
        if self.pressed(ctx, Act::Find) {
            self.guide.finding = !self.guide.finding;
            self.guide.words.clear();
        }
        if self.pressed(ctx, Act::Map) {
            self.guide.folded = !self.guide.folded;
        }
    }
}
