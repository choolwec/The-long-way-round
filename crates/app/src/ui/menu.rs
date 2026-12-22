//! Title screen, new game, the months before the player arrives, and the pause menu.
use super::{Confirm, DIM, GOLD, Win, bar, card, choice, dim, header};
use crate::app::{App, Screen};
use egui::{Align2, Context, Id, RichText, ScrollArea, Slider, vec2};
use lwr_city::ways::{MEDAL_NAMES, SHORTS};
use lwr_city::{Difficulty, Game, Way};
use lwr_core::text;

pub struct NewGame {
    name: String,
    seed: String,
    hard: Difficulty,
    way: Way,
}
impl Default for NewGame {
    fn default() -> Self {
        let t = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(7, |d| d.as_nanos() as u64);
        Self { name: "My city".into(), seed: (lwr_core::hash2(t, 5) % 1_000_000).to_string(), hard: Difficulty::presets()[1].clone(), way: Way::Term }
    }
}
pub(super) fn any_seed() -> u64 {
    seed_of(&NewGame::default().seed)
}
/// Words are welcome as a seed too.
fn seed_of(s: &str) -> u64 {
    s.trim().parse().unwrap_or_else(|_| s.bytes().fold(17, |h, b| lwr_core::hash2(h, b as u64)))
}

impl App {
    pub(super) fn title(&mut self, ctx: &Context, game: Option<&Game>) {
        if game.is_none() || self.coming.is_some() {
            // A picture of the game until there is a city to look at.
            crate::brand::backdrop(ctx, &ctx.layer_painter(egui::LayerId::background()), ctx.content_rect(), crate::brand::Art::Dusk, 0.5, 1.0);
        }
        if self.open.new_game.is_some() {
            if self.pressed(ctx, crate::settings::Act::Inspect) {
                self.open.new_game = None;
                return;
            }
            return self.new_game(ctx);
        }
        if self.pressed(ctx, crate::settings::Act::Inspect) {
            self.open.close_top();
        }
        egui::Area::new(Id::unique("title")).anchor(Align2::LEFT_CENTER, vec2(70.0, 0.0)).show(ctx, |ui| {
            card().inner_margin(28).show(ui, |ui| {
                ui.set_width(300.0);
                let logo = crate::brand::picture(ctx, crate::brand::Art::Logo);
                ui.add(egui::Image::new((logo.id(), vec2(300.0, 300.0 * logo.resolution_vec2().y / logo.resolution_vec2().x))));
                ui.add_space(10.0);
                let wide = |t: &str| egui::Button::new(RichText::new(t).size(17.0)).min_size(vec2(300.0, 34.0));
                refresh_saves(self);
                if let Some(s) = self.open.saves.first().cloned() {
                    if ui.add(wide("Carry on")).on_hover_text(format!("{}\n{}", s.name, s.about)).clicked() {
                        self.begin_load(s.path);
                    }
                }
                if ui.add(wide("New city")).clicked() {
                    self.open.wins.clear();
                    self.open.new_game = Some(Default::default());
                }
                for (t, w) in [("Saved cities", Win::Saves), ("Medals", Win::Medals), ("Settings", Win::Settings), ("Music", Win::Music), ("How to play", Win::Help), ("Credits", Win::Credits)] {
                    if ui.add(wide(t)).clicked() {
                        let on = self.open.has(w);
                        self.open.wins.clear();
                        if !on {
                            self.open.flip(w);
                        }
                    }
                }
                if ui.add(wide("Close the game")).clicked() {
                    self.asks.push(crate::app::Ask::Quit);
                }
                if self.coming.is_some() {
                    ui.add_space(6.0);
                    ui.horizontal(|ui| {
                        ui.spinner();
                        ui.label(dim(&self.coming_text));
                    });
                }
            });
        });
        egui::Area::new(Id::unique("version")).anchor(Align2::RIGHT_BOTTOM, vec2(-14.0, -10.0)).show(ctx, |ui| {
            ui.label(RichText::new(format!("Version {}", crate::brand::VERSION)).small().color(egui::Color32::WHITE).background_color(egui::Color32::from_black_alpha(110)));
        });
        self.loose_windows(ctx, None);
    }
    pub(crate) fn begin_load(&mut self, p: std::path::PathBuf) {
        self.open = super::Open { designs: std::mem::take(&mut self.open.designs), designs_read: self.open.designs_read, ..Default::default() };
        self.overlay = Default::default();
        self.load_game(p);
        self.clear_city();
    }
    /// Takes the present city away, so that nothing of it is shown while the next one comes.
    pub(super) fn clear_city(&mut self) {
        self.leave = true;
        self.screen = Screen::Settling;
    }

    fn new_game(&mut self, ctx: &Context) {
        let mut n = self.open.new_game.take().unwrap();
        let (mut go, mut back) = (false, false);
        egui::Area::new(Id::unique("new")).anchor(Align2::CENTER_CENTER, vec2(0.0, 0.0)).show(ctx, |ui| {
            card().inner_margin(24).show(ui, |ui| {
                ui.set_width(620.0);
                ui.heading("New city");
                ui.add_space(4.0);
                ui.horizontal(|ui| {
                    for (w, t) in [(Way::Term, "Twenty years"), (Way::Free, "Free building"), (n.way.short().map_or(Way::Short(SHORTS[0].id.into()), |s| Way::Short(s.id.into())), "Short games")] {
                        if ui.add(egui::Button::selectable(n.way == w, RichText::new(t).size(15.0)).frame_when_inactive(true).min_size(vec2(130.0, 32.0))).clicked() {
                            n.way = w;
                        }
                    }
                });
                match n.way.short() {
                    None => {
                        ui.label(if n.way == Way::Term { "The full game: briefs, problem junctions, rules, elections and a review every year." } else { "All the money you want and nobody asking for anything. The city still grows and events still happen." });
                    }
                    Some(on) => {
                        egui::Grid::new("shorts").num_columns(3).spacing([6.0, 6.0]).show(ui, |ui| {
                            for (i, s) in SHORTS.iter().enumerate() {
                                let b = self.profile.best.get(s.id).map_or(0, |b| b.1);
                                let t = if b > 0 { format!("{} ({})", s.title, MEDAL_NAMES[b as usize]) } else { s.title.into() };
                                if ui.add(egui::Button::selectable(on.id == s.id, t).frame_when_inactive(true).min_size(vec2(200.0, 28.0))).clicked() {
                                    n.way = Way::Short(s.id.into());
                                }
                                if i % 3 == 2 {
                                    ui.end_row();
                                }
                            }
                        });
                        ui.label(on.text);
                        ui.label(dim(format!("{} months. {}: bronze {}, silver {}, gold {}.", on.months, on.measure.text(), on.measure.show(on.goals[0]), on.measure.show(on.goals[1]), on.measure.show(on.goals[2]))).small());
                    }
                }
                ui.add_space(6.0);
                egui::Grid::new("new").num_columns(2).spacing([16.0, 8.0]).show(ui, |ui| {
                    ui.label("Name");
                    ui.add(egui::TextEdit::singleline(&mut n.name).char_limit(crate::files::NAME_LENGTH).desired_width(280.0));
                    ui.end_row();
                    ui.label("Seed");
                    ui.horizontal(|ui| {
                        ui.add(egui::TextEdit::singleline(&mut n.seed).char_limit(40).desired_width(140.0));
                        if ui.button("Another").clicked() {
                            n.seed = NewGame::default().seed;
                        }
                    });
                    ui.end_row();
                });
                ui.label(dim("The land and the roads are always the same. The seed decides who lives there and what happens.").small());
                if n.way.short().is_some() {
                    ui.label(dim("Short games are always played at Standard, so that a medal means the same every time.").small());
                }
                ui.add_enabled_ui(n.way.short().is_none(), |ui| {
                header(ui, "Difficulty");
                ui.horizontal(|ui| {
                    for p in Difficulty::presets() {
                        if choice(ui, n.hard == p, p.name.clone()).clicked() {
                            n.hard = p;
                        }
                    }
                    let custom = !Difficulty::presets().contains(&n.hard);
                    if choice(ui, custom, "Custom").clicked() {
                        n.hard.name = "Custom".into();
                    }
                });
                let was = n.hard.clone();
                let h = &mut n.hard;
                egui::Grid::new("hard").num_columns(2).spacing([16.0, 6.0]).show(ui, |ui| {
                    for (t, v, lo, hi, tip) in [
                        ("Traffic", &mut h.demand, 0.4, 1.3, "How many journeys people make"),
                        ("Funding", &mut h.budget, 0.5, 2.0, "Starting money and the yearly grant"),
                        ("Crashes and breakdowns", &mut h.incidents, 0.0, 2.0, "How often things go wrong on the road"),
                        ("Events", &mut h.events, 0.3, 2.0, "How often events come and how large they are"),
                        ("Notice", &mut h.notice, 0.5, 2.0, "How long you have before rules, events and deadlines"),
                    ] {
                        ui.label(t).on_hover_text(tip);
                        ui.add(Slider::new(v, lo..=hi).custom_formatter(|v, _| format!("{:.0} %", v * 100.0)).custom_parser(|s| s.trim_end_matches('%').trim().parse::<f64>().ok().map(|v| v / 100.0)));
                        ui.end_row();
                    }
                });
                if n.hard != was {
                    n.hard.name = "Custom".into();
                }
                });
                ui.add_space(12.0);
                ui.horizontal(|ui| {
                    go = ui.add(egui::Button::new(RichText::new("Start").size(17.0).color(egui::Color32::BLACK)).fill(GOLD).min_size(vec2(140.0, 36.0))).clicked();
                    back = ui.add(egui::Button::new("Go back").min_size(vec2(100.0, 36.0))).clicked();
                });
            });
        });
        if go {
            self.city_name = self.files.unused(if n.name.trim().is_empty() { "My city" } else { &n.name });
            self.overlay = Default::default();
            self.start_game(seed_of(&n.seed), n.hard, n.way, "Laying out the region");
            self.clear_city();
        } else if !back {
            self.open.new_game = Some(n);
        }
    }

    pub(super) fn settling(&mut self, ctx: &Context, game: Option<&Game>) {
        const FACTS: [&str; 6] = [
            "Every driver has a name, a home and a reason to be on the road. Click one to find out.",
            "Drivers choose their own way. Fix one junction and some of them will come to use it.",
            "One day of traffic stands for one month on the calendar.",
            "A queue usually starts at the junction after the one where you see it.",
            "Streets where people live belong to the council. You may join them, but not rebuild them.",
            "The city grows whether or not the roads are ready.",
        ];
        let screen = ctx.content_rect();
        if game.is_none() {
            use crate::brand::Art;
            let p = ctx.layer_painter(egui::LayerId::background());
            p.rect_filled(screen, 0.0, egui::Color32::from_rgb(17, 22, 30));
            let n = self.city_name.bytes().map(|b| b as usize).sum::<usize>();
            crate::brand::backdrop(ctx, &p, screen, [Art::Dusk, Art::River, Art::Streets][n % 3], 0.5, 0.85);
        }
        egui::Area::new(Id::unique("settling")).anchor(Align2::CENTER_BOTTOM, vec2(0.0, -60.0)).show(ctx, |ui| {
            card().inner_margin(20).show(ui, |ui| {
                ui.set_width(480.0);
                ui.label(RichText::new(&self.city_name).size(24.0).strong().color(GOLD));
                let done = game.map_or(0.0, |g| g.lead_done());
                ui.label(if game.is_none() { self.coming_text.clone() } else { "People are settling into their routines".into() });
                bar(ui, done, GOLD, 480.0);
                ui.add_space(4.0);
                ui.label(RichText::new(FACTS[(ctx.input(|i| i.time) / 6.0) as usize % FACTS.len()]).color(DIM));
            });
        });
    }

    pub(super) fn pause_menu(&mut self, ctx: &Context, g: &mut Game) {
        if !self.open.menu {
            return;
        }
        let mut close = false;
        let r = egui::Modal::new(Id::unique("menu")).show(ctx, |ui| {
            ui.set_width(260.0);
            ui.vertical_centered(|ui| {
                ui.heading(&self.city_name);
                ui.label(dim(format!("{}, {}, {}", g.extra.way.name(), text::date(g.clock()), g.difficulty.name)));
                ui.add_space(6.0);
                let wide = |t: &str| egui::Button::new(RichText::new(t).size(15.0)).min_size(vec2(240.0, 32.0));
                close |= ui.add(wide("Back to the city")).clicked();
                if ui.add(wide("Save")).clicked() {
                    let n = self.city_name.clone();
                    self.save_game(g, &n, false);
                    close = true;
                }
                for (t, w) in [("Saved cities", Win::Saves), ("Settings", Win::Settings), ("Music", Win::Music), ("How to play", Win::Help)] {
                    if ui.add(wide(t)).clicked() {
                        if !self.open.has(w) {
                            self.open.flip(w);
                        }
                        close = true;
                    }
                }
                if ui.add(wide("Leave this city")).clicked() {
                    self.open.confirm = Some(Confirm::LeaveGame);
                    close = true;
                }
                if ui.add(wide("Close the game")).clicked() {
                    self.open.confirm = Some(Confirm::Quit);
                    close = true;
                }
            });
        });
        if close || r.should_close() {
            self.open.menu = false;
        }
    }
}

/// Saves finish in the background, so the list is read again each second while it is on show.
fn refresh_saves(app: &mut App) {
    if app.open.saves_at.is_none_or(|t| t.elapsed().as_secs_f32() > 1.0) {
        app.open.saves_at = Some(std::time::Instant::now());
        app.open.saves = app.files.saves();
    }
}

/// Lists the saved games; used from the title and in play.
pub(super) fn saves(app: &mut App, ui: &mut egui::Ui, g: Option<&Game>) {
    refresh_saves(app);
    if let Some(g) = g {
        ui.horizontal(|ui| {
            if app.open.save_name.is_empty() {
                app.open.save_name = app.city_name.clone();
            }
            ui.add(egui::TextEdit::singleline(&mut app.open.save_name).char_limit(crate::files::NAME_LENGTH).desired_width(240.0));
            if ui.button("Save here").clicked() {
                let n = app.open.save_name.clone();
                let n = crate::files::safe(&n);
                if n.to_lowercase() != app.city_name.to_lowercase() && app.files.has_city(&n) {
                    app.open.confirm = Some(Confirm::Replace(n));
                } else {
                    app.city_name = n.clone();
                    app.save_game(g, &n, false);
                    app.open.saves_at = None;
                }
            }
        });
        ui.separator();
    }
    if app.open.saves.is_empty() {
        ui.label(app.files.trouble().map_or(dim("No cities have been saved yet."), |t| RichText::new(t).color(super::BAD)));
        return;
    }
    let mut go = None;
    ScrollArea::vertical().max_height(380.0).min_scrolled_height(380.0).show(ui, |ui| {
        for s in app.open.saves.clone() {
            ui.horizontal(|ui| {
                ui.vertical(|ui| {
                    ui.set_width(330.0);
                    ui.label(RichText::new(&s.name).strong());
                    ui.label(dim(format!("{}\n{}", s.about, super::ago(s.when))).small());
                });
                if ui.button("Open").clicked() {
                    if g.is_some() {
                        app.open.confirm = Some(Confirm::Open(s.clone()));
                    } else {
                        go = Some(s.path.clone());
                    }
                }
                if ui.button("Delete").clicked() {
                    app.open.confirm = Some(Confirm::DeleteSave(s));
                }
            });
            ui.separator();
        }
    });
    // The city in play is still held by the caller, so opening waits until the frame is over.
    app.open.load = go.or(app.open.load.take());
}
