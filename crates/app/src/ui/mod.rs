//! Panels and windows drawn over the city.
mod guide;
mod icons;
mod inspect;
mod life;
mod menu;
mod tooling;
mod tutor;
mod windows;

use crate::app::{App, Pick, Screen, Toast};
use crate::overlay::{self, Overlay};
use crate::settings::{Act, Settings};
use crate::tools::Tool;
use egui::{Align, Align2, Color32, Context, CornerRadius, Frame, Id, Layout, Margin, RichText, Stroke, Ui, vec2};
pub use guide::Guide;
pub use inspect::SheetCache;
use lwr_city::Game;
use lwr_core::*;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::time::Instant;
pub use tooling::RoadDraft;
pub use tutor::{Did, Tutor};

pub const GOLD: Color32 = Color32::from_rgb(242, 176, 62);
pub const GOOD: Color32 = Color32::from_rgb(112, 200, 140);
pub const BAD: Color32 = Color32::from_rgb(238, 106, 92);
pub const DIM: Color32 = Color32::from_rgb(160, 172, 186);
pub const INK: Color32 = Color32::from_rgb(232, 237, 243);
const PANEL: Color32 = Color32::from_rgba_premultiplied(17, 22, 30, 240);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Win {
    Notices,
    Briefs,
    Budget,
    City,
    Rules,
    People,
    Results,
    Programmes,
    Medals,
    Music,
    Settings,
    Saves,
    Credits,
    Help,
    RoadDesigner,
}

/// Which windows are open, and what is half typed in them.
#[derive(Default)]
pub struct Open {
    pub wins: Vec<Win>,
    pub menu: bool,
    pub new_game: Option<menu::NewGame>,
    pub new_design: Option<(String, Vec<SegId>)>,
    pub designs: Vec<Arc<lwr_world::edit::Blueprint>>,
    pub designs_read: bool,
    pub save_name: String,
    pub saves: Vec<crate::files::Saved>,
    pub saves_at: Option<std::time::Instant>,
    pub confirm: Option<Confirm>,
    pub rebind: Option<Act>,
    /// The end of the game is on show.
    pub ending: bool,
    /// Close even though the city cannot be saved.
    pub lose: bool,
    pub signals: Option<(NodeId, lwr_world::SignalPlan, String)>,
    /// The plan in force when the draft was begun; when that changes, so must the draft.
    pub signals_from: Option<lwr_world::SignalPlan>,
    pub lanes: bool,
    pub lane_from: Option<(SegId, u8)>,
    pub bus_stops: Vec<StopId>,
    pub bus_line: Option<LineId>,
    pub line_name: String,
    /// A line to close once the question was answered.
    pub close_line: Option<LineId>,
    /// Stops made for the line being planned, taken away again if it is given up.
    pub bus_fresh: Vec<StopId>,
    /// The way round the present stops, worked out again when they or the roads change.
    pub bus_way: Option<BusWay>,
    pub notice_page: usize,
    pub draft: RoadDraft,
    pub notice: Option<u32>,
    pub friend: Option<lwr_people::PersonId>,
    pub budget_page: usize,
    pub help_page: usize,
    /// A name to save under, now that replacing its old city was agreed.
    pub replace: Option<String>,
    /// A saved city to open once this frame is over.
    pub load: Option<std::path::PathBuf>,
}
pub struct BusWay {
    pub stops: Vec<StopId>,
    pub at: u64,
    pub way: Result<(Vec<lwr_world::LinkIx>, f32, f32), String>,
}
pub enum Confirm {
    DeleteSave(crate::files::Saved),
    /// Save the present city under a name that another one has.
    Replace(String),
    /// Open another city from the one in play.
    Open(crate::files::Saved),
    DeleteDesign(String),
    CloseLine(LineId),
    LeaveGame,
    Quit,
    /// The city could not be saved on the way out.
    Lose,
}
impl Open {
    pub fn flip(&mut self, w: Win) {
        if let Some(i) = self.wins.iter().position(|x| *x == w) {
            self.wins.remove(i);
        } else {
            self.wins.push(w);
        }
    }
    pub fn has(&self, w: Win) -> bool {
        self.wins.contains(&w)
    }
    pub fn close_top(&mut self) -> bool {
        self.wins.pop().is_some()
    }
    pub fn editing_lanes(&self, p: Pick) -> bool {
        self.lanes && matches!(p, Pick::Junction(_))
    }
}

/// Smallest size of the interface, in points, at which everything fits.
pub const ROOM: egui::Vec2 = vec2(1150.0, 640.0);
static STRONG: AtomicBool = AtomicBool::new(false);

/// Colours, letters and text size. Text grows only as far as `room` still fits in the window.
pub fn theme(ctx: &Context, s: &Settings, room: egui::Vec2) {
    let size = ctx.content_rect().size() * ctx.zoom_factor();
    let most = if ctx.cumulative_pass_nr() == 0 { f32::MAX } else { (size.x / room.x).min(size.y / room.y).max(0.6) };
    let zoom = s.text_size.min(most);
    if (ctx.zoom_factor() - zoom).abs() > 0.001 {
        ctx.set_zoom_factor(zoom);
    }
    STRONG.store(s.strong_contrast, Relaxed);
    let id = Id::unique("theme");
    let key = s.strong_contrast as u8 + 1;
    if ctx.data(|d| d.get_temp::<u8>(id)) == Some(key) {
        return;
    }
    if ctx.data(|d| d.get_temp::<u8>(id)).is_none() {
        let mut f = egui::FontDefinitions::empty();
        f.font_data.insert("plain".into(), Arc::new(egui::FontData::from_static(include_bytes!("../../assets/fonts/Inter-Regular.otf"))));
        f.font_data.insert("bold".into(), Arc::new(egui::FontData::from_static(include_bytes!("../../assets/fonts/Inter-SemiBold.otf"))));
        for (k, v) in [(egui::FontFamily::Proportional, ["plain", "bold"]), (egui::FontFamily::Monospace, ["plain", "bold"]), (bold(), ["bold", "plain"])] {
            f.families.insert(k, v.map(String::from).to_vec());
        }
        ctx.set_fonts(f);
    }
    ctx.data_mut(|d| d.insert_temp(id, key));
    ctx.options_mut(|o| {
        o.theme_preference = egui::ThemePreference::Dark;
        o.zoom_with_keyboard = false;
        o.max_passes = std::num::NonZeroUsize::new(1).unwrap();
    });
    ctx.all_styles_mut(|st| {
        let v = &mut st.visuals;
        *v = egui::Visuals::dark();
        let strong = s.strong_contrast;
        v.panel_fill = PANEL;
        v.window_fill = if strong { Color32::BLACK } else { PANEL };
        v.window_stroke = Stroke::new(1.0, if strong { Color32::WHITE } else { Color32::from_rgb(52, 62, 76) });
        v.window_corner_radius = CornerRadius::same(10);
        v.menu_corner_radius = CornerRadius::same(8);
        v.override_text_color = Some(if strong { Color32::WHITE } else { INK });
        v.selection.bg_fill = Color32::from_rgb(120, 82, 20);
        v.selection.stroke = Stroke::new(1.0, GOLD);
        v.extreme_bg_color = Color32::from_rgb(10, 14, 20);
        v.hyperlink_color = GOLD;
        v.slider_trailing_fill = true;
        for (w, fill) in [(&mut v.widgets.inactive, 0x26303e), (&mut v.widgets.hovered, 0x344255), (&mut v.widgets.active, 0x44566d), (&mut v.widgets.open, 0x2d3949)] {
            let c = Color32::from_rgb((fill >> 16) as u8, (fill >> 8) as u8, fill as u8);
            w.bg_fill = c;
            w.weak_bg_fill = c;
            w.corner_radius = CornerRadius::same(6);
            w.bg_stroke = if strong { Stroke::new(1.0, Color32::from_gray(190)) } else { Stroke::NONE };
        }
        v.widgets.hovered.bg_stroke = Stroke::new(1.0, GOLD.gamma_multiply(0.7));
        st.always_scroll_the_only_direction = true;
        st.spacing.item_spacing = vec2(8.0, 6.0);
        st.spacing.button_padding = vec2(9.0, 5.0);
        st.spacing.window_margin = Margin::same(12);
        st.spacing.slider_width = 150.0;
        for (k, z) in [(egui::TextStyle::Body, 14.0), (egui::TextStyle::Button, 14.0), (egui::TextStyle::Small, 11.5)] {
            st.text_styles.insert(k, egui::FontId::proportional(z));
        }
        st.text_styles.insert(egui::TextStyle::Heading, egui::FontId::new(19.0, bold()));
        st.interaction.selectable_labels = false;
    });
}

pub fn bold() -> egui::FontFamily {
    egui::FontFamily::Name("bold".into())
}
pub fn card() -> Frame {
    let (fill, edge) = if STRONG.load(Relaxed) { (Color32::BLACK, Color32::WHITE) } else { (PANEL, Color32::from_rgb(52, 62, 76)) };
    Frame::new().fill(fill).corner_radius(CornerRadius::same(10)).inner_margin(Margin::same(10)).stroke(Stroke::new(1.0, edge))
}
pub fn dim(t: impl Into<String>) -> RichText {
    RichText::new(t).color(if STRONG.load(Relaxed) { INK } else { DIM })
}
/// A button that stays lit while its choice holds.
pub fn choice(ui: &mut Ui, on: bool, text: impl Into<String>) -> egui::Response {
    ui.add(egui::Button::selectable(on, RichText::new(text)).frame_when_inactive(true))
}
pub fn header(ui: &mut Ui, t: &str) {
    ui.add_space(4.0);
    ui.label(RichText::new(t).color(GOLD).strong());
}
pub fn bar(ui: &mut Ui, share: f32, c: Color32, wide: f32) {
    let (r, _) = ui.allocate_exact_size(vec2(wide, 7.0), egui::Sense::hover());
    let p = ui.painter();
    p.rect_filled(r, 3.0, Color32::from_rgb(40, 50, 64));
    p.rect_filled(egui::Rect::from_min_size(r.min, vec2(wide * share.clamp(0.0, 1.0), 7.0)), 3.0, c);
}
pub fn colour32(c: [u8; 3]) -> Color32 {
    Color32::from_rgb(c[0], c[1], c[2])
}

/// How long ago something was saved, in words.
pub fn ago(t: std::time::SystemTime) -> String {
    t.elapsed().map_or(String::new(), |d| match d.as_secs() / 60 {
        0..=1 => "Saved just now".into(),
        m @ 2..=119 => format!("Saved {m} minutes ago"),
        m @ 120..=2879 => format!("Saved {} hours ago", m / 60),
        m => format!("Saved {} days ago", m / 1440),
    })
}

impl App {
    /// The logo on black, then the title screen behind it. Any key or click ends it.
    fn opening(&mut self, ctx: &Context) {
        let Some(t) = self.intro else { return };
        let skip = ctx.input(|i| i.pointer.any_click() || i.events.iter().any(|e| matches!(e, egui::Event::Key { pressed: true, .. })));
        // Loading may take a moment; the logo stays until there is something to show.
        let ready = self.coming.is_none();
        let t = if skip && t < 3.6 { 3.6 } else { t };
        const END: f32 = 4.6;
        if t >= END && ready {
            self.intro = None;
            return;
        }
        self.intro = Some((t + ctx.input(|i| i.stable_dt).min(0.05)).min(if ready { END } else { 3.6 }));
        let r = ctx.content_rect();
        let p = ctx.layer_painter(egui::LayerId::new(egui::Order::Debug, Id::unique("opening")));
        let ramp = |a: f32, b: f32| { let x = ((t - a) / (b - a)).clamp(0.0, 1.0); x * x * (3.0 - 2.0 * x) };
        let out = 1.0 - ramp(3.6, END);
        p.rect_filled(r, 0.0, Color32::from_rgb(8, 11, 17).gamma_multiply(out));
        let x = crate::brand::picture(ctx, crate::brand::Art::Logo);
        let wide = (r.width() * 0.5).min(760.0) * (0.96 + 0.04 * ramp(0.0, 3.6));
        let size = vec2(wide, wide * x.resolution_vec2().y / x.resolution_vec2().x);
        let at = egui::Rect::from_center_size(r.center() - vec2(0.0, 16.0), size);
        p.image(x.id(), at, egui::Rect::from_min_max(egui::pos2(0.0, 0.0), egui::pos2(1.0, 1.0)), Color32::WHITE.gamma_multiply(ramp(0.2, 1.2) * out));
        // A road is laid under the name.
        let y = at.bottom() + 26.0;
        let long = wide * ramp(0.7, 2.3);
        p.rect_filled(egui::Rect::from_min_size(egui::pos2(at.left(), y), vec2(long, 12.0)), 2.0, Color32::from_rgb(57, 66, 79).gamma_multiply(out));
        let mut d = 8.0;
        while d + 16.0 < long {
            p.rect_filled(egui::Rect::from_min_size(egui::pos2(at.left() + d, y + 5.0), vec2(16.0, 2.0)), 0.0, GOLD.gamma_multiply(out));
            d += 28.0;
        }
        p.text(egui::pos2(r.center().x, y + 44.0), Align2::CENTER_CENTER, "Everybody is going somewhere. Get them there.", egui::FontId::proportional(17.0), INK.gamma_multiply(ramp(1.6, 2.6) * out));
        ctx.request_repaint();
    }
    pub(crate) fn interface(&mut self, ctx: &Context, game: Option<&mut Game>) {
        if !self.open.has(Win::Settings) {
            self.open.rebind = None;
        }
        // A question must never wait behind a hidden interface.
        if self.asking() {
            self.hidden = false;
        }
        match self.screen {
            // The click that skips the logo must not press what lies behind it.
            Screen::Title if self.intro.is_some_and(|t| t < 3.6) => {}
            Screen::Title => self.title(ctx, game.as_deref()),
            Screen::Settling => self.settling(ctx, game.as_deref()),
            Screen::Play => {
                if let Some(g) = game {
                    if self.hidden {
                        self.toast_list(ctx);
                        return;
                    }
                    self.top_bar(ctx, g);
                    self.tool_bar(ctx, g);
                    self.tool_options(ctx, g);
                    self.overlay_box(ctx, g);
                    self.small_map(ctx, g);
                    self.hover_name(ctx, g);
                    self.brief_box(ctx, g);
                    self.inspector(ctx, g);
                    self.windows(ctx, g);
                    self.tutorial(ctx, g);
                    self.right_menu(ctx, g);
                    self.find_box(ctx, g);
                    self.pause_menu(ctx, g);
                    self.ending(ctx, g);
                }
            }
        }
        self.dialogs(ctx);
        self.toast_list(ctx);
        self.opening(ctx);
    }

    fn top_bar(&mut self, ctx: &Context, g: &mut Game) {
        egui::Area::new(Id::unique("top")).anchor(Align2::CENTER_TOP, vec2(0.0, 8.0)).show(ctx, |ui| {
            card().inner_margin(Margin::symmetric(12, 7)).show(ui, |ui| {
                ui.horizontal(|ui| {
                    ui.spacing_mut().item_spacing.x = 12.0;
                    let c = g.clock();
                    ui.vertical(|ui| {
                        ui.spacing_mut().item_spacing.y = 0.0;
                        ui.label(RichText::new(text::time(c)).size(18.0).strong());
                        ui.label(dim(text::date(c)).small());
                    })
                    .response
                    .on_hover_text("One day of traffic stands for one month on the calendar.");
                    ui.horizontal(|ui| {
                        ui.spacing_mut().item_spacing.x = 3.0;
                        for (s, t, a) in [(0, "II", Act::Pause), (1, "1×", Act::Speed1), (2, "2×", Act::Speed2), (4, "4×", Act::Speed3)] {
                            let b = ui.add(egui::Button::selectable(self.speed == s, RichText::new(t).strong()).min_size(vec2(32.0, 28.0)));
                            if b.on_hover_text(format!("{} ({})", a.text(), self.set.key(a).text())).clicked() {
                                if s == 0 {
                                    self.pause();
                                } else {
                                    self.speed = s;
                                    self.last_speed = s;
                                }
                                self.tutor.did(Did::Speed);
                            }
                        }
                    });
                    ui.separator();
                    let fact = |ui: &mut Ui, name: &str, value: String, c: Color32, tip: &str| {
                        let r = ui.vertical(|ui| {
                            ui.spacing_mut().item_spacing.y = 0.0;
                            ui.label(RichText::new(value).size(15.0).strong().color(c));
                            ui.label(dim(name).small());
                        });
                        r.response.interact(egui::Sense::click()).on_hover_text(tip).clicked()
                    };
                    let short = self.set.text_size > 1.3 || ctx.content_rect().width() < 1150.0;
                    let last: Money = lwr_city::Item::ALL.iter().map(|i| g.money.past(*i, 1)).sum();
                    let made = format!("What you can spend. Last month {} {}. Click for the budget.", text::money(Money(last.0.abs())), if last < Money::ZERO { "more went out than came in" } else { "more came in than went out" });
                    let money = if short { format!("ZMW {:.1} M", g.money.balance.as_f64() / 1e6) } else { text::money(g.money.balance) };
                    if fact(ui, "Budget", money, if g.money.balance < Money::zmw(3_000_000) { BAD } else { INK }, &made) {
                        self.open.flip(Win::Budget);
                    }
                    let rep = g.reputation.score;
                    if fact(ui, "Reputation", format!("{rep:.0}, {}", g.reputation.word().to_lowercase()), if rep < 30.0 { BAD } else if rep > 65.0 { GOOD } else { INK }, "How the council and the public see you. It sets most of your funding. Click for the record.") {
                        self.open.budget_page = 1;
                        self.open.flip(Win::Budget);
                    }
                    let r = g.city_ratio();
                    if fact(ui, "Journeys", format!("{r:.2}×"), if r > 2.2 { BAD } else if r < 1.5 { GOOD } else { INK }, "How long journeys take compared with empty roads. 1.00 would be perfect. Click for the city report.") {
                        self.open.flip(Win::City);
                    }
                    if !short {
                        fact(ui, "On the road", text::number(g.traffic.flow.count() as i64), INK, "Vehicles being simulated right now.");
                        fact(ui, "Weather", g.sky.now.name().into(), INK, "Rain and fog slow drivers and make crashes more likely.");
                    }
                    ui.separator();
                    let n = g.unread();
                    for (w, t, tip) in [(Win::Notices, if n > 0 { format!("Notices {n}") } else { "Notices".into() }, Act::Notices), (Win::Briefs, format!("Briefs {}", g.story.active.len()), Act::Briefs)] {
                        let lit = w == Win::Notices && g.inbox.iter().any(|x| x.urgent && !x.read);
                        let b = egui::Button::selectable(self.open.has(w), RichText::new(t).color(if lit { GOLD } else { INK }));
                        if ui.add(b).on_hover_text(self.set.key(tip).text()).clicked() {
                            self.open.flip(w);
                        }
                    }
                    let letters = g.inbox.iter().filter(|n| n.topic == lwr_city::Topic::Letter && !n.read).count();
                    let b = egui::Button::selectable(self.open.has(Win::People), RichText::new(if letters > 0 { format!("People {letters}") } else { "People".into() }).color(if letters > 0 { Color32::from_rgb(140, 196, 248) } else { INK }));
                    if ui.add(b).on_hover_text("The residents you keep in touch with, and their letters").clicked() {
                        self.open.flip(Win::People);
                        g.inbox.iter_mut().filter(|n| n.topic == lwr_city::Topic::Letter).for_each(|n| n.read = true);
                    }
                    ui.menu_button("Office", |ui| {
                        ui.set_min_width(170.0);
                        for (w, t, tip) in [(Win::Results, "Results", "What each piece of work achieved"), (Win::Programmes, "City programmes", "Things to spend money on besides roads"), (Win::City, "City report", "The city in numbers, and what is coming"), (Win::Rules, "Rules of the council", "What the council has decided"), (Win::Budget, "Budget", "Income, spending and annual reviews"), (Win::Medals, "Medals", "Things worth trying for")] {
                            if ui.add(egui::Button::selectable(self.open.has(w), t)).on_hover_text(tip).clicked() {
                                self.open.flip(w);
                                ui.close();
                            }
                        }
                    });
                    if ui.button("Menu").clicked() {
                        self.open.menu = true;
                    }
                });
            });
        });
        // A slow city is said out loud rather than hidden.
        let behind = self.shared.step_ms() > g.tuning.dt * 1000.0 / self.speed.max(1) as f32;
        if behind && self.speed > 0 && self.play_time > 5.0 {
            egui::Area::new(Id::unique("slow")).anchor(Align2::CENTER_TOP, vec2(0.0, 74.0)).interactable(false).show(ctx, |ui| {
                card().show(ui, |ui| ui.label(dim("The city is too busy for this speed, so the clock is running slower. Fewer vehicles can be set under Settings.")));
            });
        }
    }

    fn tool_bar(&mut self, ctx: &Context, g: &mut Game) {
        let now = self.bench.as_ref().map(|b| b.tool.clone()).unwrap_or(Tool::Look);
        let high = ctx.content_rect().height();
        // Room for the small map below; two columns where even that is too much.
        let (tall, columns) = if high < 700.0 { (40.0, 2) } else if high < 860.0 { (43.0, 1) } else { (50.0, 1) };
        egui::Area::new(Id::unique("tools")).anchor(Align2::LEFT_TOP, vec2(8.0, 70.0)).show(ctx, |ui| {
            card().inner_margin(Margin::same(6)).show(ui, |ui| {
                ui.spacing_mut().item_spacing.y = 4.0;
                ui.vertical(|ui| {
                    ui.spacing_mut().item_spacing.x = 4.0;
                    for row in Tool::ALL.chunks(columns) {
                        ui.horizontal(|ui| {
                            for (t, a) in row {
                                if icons::button(ui, t, now == *t, tall).on_hover_text(format!("{} ({})\n{}", t.name(), self.set.key(*a).text(), t.text())).clicked() {
                                    self.take_tool(t.clone());
                                }
                            }
                        });
                    }
                    ui.horizontal(|ui| {
                        ui.spacing_mut().item_spacing.x = 4.0;
                        for (redo, what, a) in [(false, g.can_undo().map(String::from), Act::Undo), (true, g.can_redo().map(String::from), Act::Redo)] {
                            let r = icons::turn(ui, redo, what.is_some());
                            let tip = what.map_or("Nothing to take back".into(), |w| format!("{}: {w} ({})", a.text(), self.set.key(a).text()));
                            if r.on_hover_text(tip).clicked() {
                                self.undo(g, redo);
                            }
                        }
                    });
                });
            });
        });
    }

    fn overlay_box(&mut self, ctx: &Context, _g: &Game) {
        egui::Area::new(Id::unique("overlays")).anchor(Align2::RIGHT_BOTTOM, vec2(-8.0, -8.0)).show(ctx, |ui| {
            card().show(ui, |ui| {
                ui.set_width(236.0);
                let mut o = self.overlay;
                egui::ComboBox::from_id_salt("overlay").width(218.0).height(420.0).selected_text(if o == Overlay::Off { "Show on the map…" } else { o.name() }).show_ui(ui, |ui| {
                    for x in Overlay::ALL {
                        ui.selectable_value(&mut o, x, x.name());
                        if let Some(a) = [(Overlay::Flow, Act::OverlayFlow), (Overlay::Speed, Act::OverlaySpeed), (Overlay::Delay, Act::OverlayDelay), (Overlay::Lanes, Act::OverlayLanes), (Overlay::Areas, Act::OverlayCity)].iter().find(|k| k.0 == x) {
                            let r = ui.min_rect();
                            ui.painter().text(egui::pos2(r.right() - 6.0, r.bottom() - 11.0), Align2::RIGHT_CENTER, self.set.key(a.1).text(), egui::FontId::proportional(11.0), DIM);
                        }
                    }
                });
                if o != self.overlay {
                    self.set_overlay(o);
                }
                if o == Overlay::Off {
                    return;
                }
                ui.label(dim(o.text()).small());
                if let Some((a, b)) = o.ends() {
                    let (r, _) = ui.allocate_exact_size(vec2(218.0, 12.0), egui::Sense::hover());
                    let n = 40;
                    for i in 0..n {
                        let w = r.width() / n as f32;
                        let c = self.set.palette.at(i as f32 / (n - 1) as f32);
                        ui.painter().rect_filled(egui::Rect::from_min_size(r.min + vec2(i as f32 * w, 0.0), vec2(w + 0.6, r.height())), 0.0, colour32(c));
                    }
                    ui.horizontal(|ui| {
                        ui.label(RichText::new(a).small());
                        ui.with_layout(Layout::right_to_left(Align::Center), |ui| ui.label(RichText::new(b).small()));
                    });
                }
                let key = |ui: &mut Ui, c: [u8; 3], t: &str| {
                    ui.horizontal(|ui| {
                        let (r, _) = ui.allocate_exact_size(vec2(14.0, 10.0), egui::Sense::hover());
                        ui.painter().rect_filled(r, 2.0, colour32(c));
                        ui.label(RichText::new(t).small());
                    });
                };
                match o {
                    Overlay::Areas => overlay::AREA_COLOURS.iter().for_each(|(a, c)| key(ui, *c, a.name())),
                    Overlay::Lanes => overlay::TURN_COLOURS.iter().for_each(|(c, t)| key(ui, *c, t)),
                    _ => {}
                }
            });
        });
    }

    /// The briefs in hand, always in view.
    fn brief_box(&mut self, ctx: &Context, g: &mut Game) {
        if g.story.active.is_empty() && g.extra.way.short().is_none() || self.pick != Pick::None {
            return;
        }
        let now = g.now();
        egui::Area::new(Id::unique("brief box")).anchor(Align2::RIGHT_TOP, vec2(-8.0, 72.0)).show(ctx, |ui| {
            card().show(ui, |ui| {
                ui.set_width(250.0);
                let short = self.score_card(ui, g);
                for (i, a) in g.story.active.iter().enumerate().take(3) {
                    if i > 0 || short {
                        ui.separator();
                    }
                    let left = (a.deadline - now).max(0.0);
                    ui.horizontal(|ui| {
                        let r = ui.add(egui::Label::new(RichText::new(&a.title).strong().color(GOLD)).truncate().sense(egui::Sense::click()));
                        if r.on_hover_text("Click to go there").clicked() {
                            self.cam.go(a.at, Some(260.0));
                            self.follow = false;
                        }
                    });
                    for p in &a.progress {
                        ui.horizontal(|ui| {
                            ui.add(egui::Label::new(RichText::new(&p.text).small()).wrap());
                        });
                        ui.horizontal(|ui| {
                            bar(ui, p.share, if p.done { GOOD } else { GOLD }, 110.0);
                            ui.label(RichText::new(format!("{} / {}", p.now, p.want)).small());
                        });
                    }
                    ui.label(RichText::new(format!("{} left", text::plural(left.ceil() as usize, "month", "months"))).small().color(if left < 2.0 { BAD } else { DIM }));
                }
                if !g.story.active.is_empty() && ui.small_button("All briefs").clicked() {
                    self.open.flip(Win::Briefs);
                }
            });
        });
    }

    pub(crate) fn toast_list(&mut self, ctx: &Context) {
        if self.toasts.is_empty() {
            return;
        }
        let mut go = None;
        egui::Area::new(Id::unique("toasts")).order(egui::Order::Foreground).anchor(Align2::LEFT_TOP, if self.hidden || self.screen != Screen::Play { vec2(12.0, 12.0) } else { vec2(if self.tutor.running() { 452.0 } else if ctx.content_rect().height() < 700.0 { 160.0 } else { 94.0 }, 72.0) }).show(ctx, |ui| {
            ui.set_max_width(330.0);
            ui.vertical(|ui| {
                for t in &self.toasts {
                    let Toast { text, bad, at, place } = t;
                    let left = (if *bad { 6.0 } else { 4.0 } - crate::clock::since(*at).as_secs_f32()).clamp(0.0, 1.0);
                    ui.scope(|ui| {
                        ui.set_opacity(left);
                        let r = card().inner_margin(Margin::symmetric(14, 7)).stroke(Stroke::new(1.0, if *bad { BAD } else { Color32::from_rgb(70, 84, 102) })).show(ui, |ui| ui.label(text));
                        if place.is_some() && r.response.interact(egui::Sense::click()).on_hover_text("Click to go there").clicked() {
                            go = *place;
                        }
                    });
                }
            });
        });
        if let Some(p) = go {
            self.cam.go(p, Some(300.0));
        }
    }
    /// Small questions that must be answered.
    fn dialogs(&mut self, ctx: &Context) {
        let Some(c) = &self.open.confirm else { return };
        // Escape, and a click beside the question, both mean no.
        let (q, yes) = match c {
            Confirm::DeleteSave(s) => (format!("Delete the saved city \"{}\"? This cannot be undone.", s.name), "Delete"),
            Confirm::LeaveGame => ("Leave this city? Anything since the last save will be lost.".into(), "Leave"),
            Confirm::Replace(n) => (format!("There is already a saved city called \"{n}\". Replace it with this one?"), "Replace"),
            Confirm::Open(s) => (format!("Open \"{}\"? The city you are in will be kept first, as \"{}{}\".", s.name, self.city_name, crate::files::KEPT), "Open"),
            Confirm::DeleteDesign(n) => (format!("Delete the design \"{n}\"? This cannot be undone. Roads already built from it stay."), "Delete"),
            Confirm::CloseLine(_) => (format!("Close {}? Its buses stop running and this cannot be undone.", self.open.line_name), "Close it"),
            Confirm::Lose => (format!("This city could not be saved. {} Close anyway and lose what was done since the last save?", self.files.why_not()), "Close anyway"),
            Confirm::Quit => (format!("Close the game? This city will be kept first, as \"{}{}\".", self.city_name, if self.set.autosave > 0 { crate::files::AUTOMATIC } else { crate::files::KEPT }), "Close"),
        };
        let mut answer = None;
        let r = egui::Modal::new(Id::unique("confirm")).show(ctx, |ui| {
            ui.set_width(340.0);
            ui.label(q);
            ui.add_space(8.0);
            ui.horizontal(|ui| {
                if ui.button(yes).clicked() {
                    answer = Some(true);
                }
                if ui.button("Go back").clicked() {
                    answer = Some(false);
                }
            });
        });
        if r.should_close() {
            answer = Some(false);
        }
        let Some(a) = answer else { return };
        let c = self.open.confirm.take().unwrap();
        if !a {
            return;
        }
        match c {
            Confirm::DeleteSave(s) => {
                if let Err(e) = self.files.delete_save(&s) {
                    self.toast(e, true);
                }
                self.open.saves = self.files.saves();
            }
            Confirm::Replace(n) => {
                self.open.replace = Some(n);
            }
            Confirm::Open(s) => self.open.load = Some(s.path),
            Confirm::DeleteDesign(n) => {
                if let Err(e) = self.files.delete_design(&n) {
                    self.toast(e, true);
                }
                self.open.designs.retain(|d| d.name != n);
                if let Some(b) = &mut self.bench {
                    b.design = None;
                }
            }
            Confirm::CloseLine(l) => self.open.close_line = Some(l),
            Confirm::Lose => {
                self.open.lose = true;
                self.asks.push(crate::app::Ask::Quit);
            }
            Confirm::LeaveGame => {
                self.open = Default::default();
                self.set_pick(Pick::None);
                self.overlay = Overlay::Off;
                self.tutor = Default::default();
                self.open_title();
            }
            Confirm::Quit => self.asks.push(crate::app::Ask::Quit),
        }
    }
    pub(crate) fn note_here(&mut self, text: String) {
        self.show_toast(Toast { text, bad: false, at: crate::clock::now(), place: None });
    }
}
