//! Windows about the people, the results of works, city programmes and medals.
use super::*;
use egui::ScrollArea;
use lwr_city::life::{Friend, MOST_FRIENDS};
use lwr_city::medals::MEDALS;
use lwr_city::programmes::PROGRAMMES;
use lwr_city::ways::{MEDAL_NAMES, SHORTS};
use lwr_traffic::Mode;

pub const METAL: [Color32; 4] = [Color32::from_rgb(70, 82, 98), Color32::from_rgb(196, 128, 74), Color32::from_rgb(198, 206, 216), GOLD];

/// A round medal with a ribbon, dark when it has not been won.
pub fn medal(ui: &mut Ui, c: Color32, won: bool, size: f32) {
    let (r, _) = ui.allocate_exact_size(vec2(size, size), egui::Sense::hover());
    let (p, m) = (ui.painter(), r.center() + vec2(0.0, size * 0.12));
    let c = if won { c } else { Color32::from_rgb(52, 62, 76) };
    let k = size * 0.32;
    for s in [-1.0f32, 1.0] {
        let x = s * k * 0.55;
        p.line_segment([m + vec2(x * 0.7, -k * 0.7), m + vec2(x * 1.5, -k * 1.75)], Stroke::new(k * 0.5, if won { Color32::from_rgb(70, 130, 190) } else { Color32::from_rgb(40, 48, 60) }));
    }
    p.circle_filled(m, k, c);
    p.circle_stroke(m, k * 0.68, Stroke::new(size * 0.035, Color32::from_black_alpha(90)));
    if won {
        let star: Vec<egui::Pos2> = (0..10).map(|i| m + egui::Vec2::angled(i as f32 * std::f32::consts::PI / 5.0 - std::f32::consts::FRAC_PI_2) * k * if i % 2 == 0 { 0.5 } else { 0.21 }).collect();
        // Five kites, because the shape as a whole is not convex.
        for i in 0..5 {
            p.add(egui::Shape::convex_polygon(vec![m, star[(i * 2 + 9) % 10], star[i * 2], star[i * 2 + 1]], Color32::from_black_alpha(120), Stroke::NONE));
        }
    }
}
/// A face that shows how someone feels, 0 to 1.
fn face(ui: &mut Ui, v: f32) {
    let (r, _) = ui.allocate_exact_size(vec2(30.0, 30.0), egui::Sense::hover());
    let (p, m) = (ui.painter(), r.center());
    let c = if v > 0.6 { GOOD } else if v > 0.35 { GOLD } else { BAD };
    p.circle_filled(m, 13.0, c);
    let ink = Color32::from_rgb(24, 30, 40);
    p.circle_filled(m + vec2(-4.5, -3.0), 1.8, ink);
    p.circle_filled(m + vec2(4.5, -3.0), 1.8, ink);
    let bend = (v - 0.45) * 9.0;
    let mouth: Vec<egui::Pos2> = (0..=8).map(|i| i as f32 / 4.0 - 1.0).map(|x| m + vec2(x * 6.0, 4.5 + bend * 0.5 * (1.0 - x * x))).collect();
    p.add(egui::Shape::line(mouth, Stroke::new(1.8, ink)));
}
/// Journey times over the months.
fn history(ui: &mut Ui, f: &Friend) {
    let v: Vec<(f64, f32, f32)> = f.days.iter().filter(|d| d.time > 0.0).map(|d| (d.when, d.time, d.free)).collect();
    if v.len() < 3 {
        ui.label(dim("The journey is drawn here once there are a few days to compare.").small());
        return;
    }
    let (r, resp) = ui.allocate_exact_size(vec2(ui.available_width().min(430.0), 74.0), egui::Sense::hover());
    let p = ui.painter();
    p.rect_filled(r, 5.0, Color32::from_rgb(12, 17, 24));
    let top = v.iter().map(|x| x.1).fold(60.0, f32::max) * 1.1;
    let (a, b) = (v[0].0, v.last().unwrap().0.max(v[0].0 + 1.0));
    let at = |t: f64, s: f32| egui::pos2(r.left() + 6.0 + ((t - a) / (b - a)) as f32 * (r.width() - 12.0), r.bottom() - 5.0 - s / top * (r.height() - 10.0));
    p.add(egui::Shape::line(v.iter().map(|x| at(x.0, x.2)).collect(), Stroke::new(1.0, DIM.gamma_multiply(0.6))));
    // Single days jump about, so the line is a short running mean.
    let mut m = v[0].1;
    let line: Vec<egui::Pos2> = v.iter().map(|x| { m += (x.1 - m) * 0.4; at(x.0, m) }).collect();
    v.iter().for_each(|x| { p.circle_filled(at(x.0, x.1), 1.6, GOLD.gamma_multiply(0.55)); });
    p.add(egui::Shape::line(line, Stroke::new(2.0, GOLD)));
    for l in &f.letters {
        if l.when >= a {
            p.line_segment([at(l.when.min(b), 0.0), at(l.when.min(b), top * 0.12)], Stroke::new(2.0, Color32::from_rgb(120, 180, 240)));
        }
    }
    if let Some(q) = resp.hover_pos()
        && let Some(x) = v.iter().min_by(|x, y| (at(x.0, 0.0).x - q.x).abs().total_cmp(&(at(y.0, 0.0).x - q.x).abs()))
    {
        resp.on_hover_text(format!("{}: {}, {} on empty roads", text::date(Clock { t: x.0 }), text::duration(x.1), text::duration(x.2)));
    }
}

impl App {
    pub(super) fn people(&mut self, ui: &mut Ui, g: &mut Game) {
        let here = g.extra.friends.iter().filter(|f| f.left.is_none()).count();
        ui.label(dim(format!("{here} of {MOST_FRIENDS}. To add somebody, click a vehicle and choose Keep in touch. They travel every day, and write when something changes.")).small());
        ui.separator();
        ScrollArea::vertical().max_height(520.0).min_scrolled_height(520.0).auto_shrink([false, true]).show(ui, |ui| {
            if g.extra.friends.is_empty() {
                ui.label("Nobody yet. Somebody is sure to write before the month is out.");
            }
            let mut drop = None;
            for f in g.extra.friends.clone().iter().rev() {
                let on = self.open.friend == Some(f.id);
                ui.push_id(("friend", f.id.home, f.id.slot), |ui| {
                    let r = ui.horizontal(|ui| {
                        let (word, v) = f.mood();
                        if f.left.is_some() { ui.add_space(30.0) } else { face(ui, v) }
                        ui.vertical(|ui| {
                            ui.spacing_mut().item_spacing.y = 1.0;
                            ui.label(RichText::new(&f.name).size(15.0).strong().color(if f.left.is_some() { DIM } else { INK }));
                            let t = match (f.left, f.lately()) {
                                (Some(t), _) => format!("Moved away on {}", text::date(Clock { t })),
                                (_, Some(t)) => format!("{word}. {} to {}", text::duration(t), f.work_name),
                                _ => format!("{}, going to {}", f.about, f.work_name),
                            };
                            ui.add(egui::Label::new(dim(t).small()).truncate());
                        });
                    });
                    if r.response.interact(egui::Sense::click()).on_hover_text("Click for their story").clicked() {
                        self.open.friend = if on { None } else { Some(f.id) };
                    }
                    if on {
                        ui.indent("story", |ui| {
                            ui.label(format!("{}. Lives in {}, goes to {}. In touch since {}.", f.about, f.district, f.work_name, text::date(Clock { t: f.since })));
                            history(ui, f);
                            if let Some(d) = f.days.last().filter(|d| d.time == 0.0 && d.mode != Mode::Car) {
                                ui.label(dim(format!("Went by {} last time.", d.mode.name().to_lowercase())).small());
                            }
                            if f.left.is_none() {
                                ui.horizontal(|ui| {
                                    let now = g.traffic.flow.veh.iter().find(|(_, v)| v.trip.driver == lwr_traffic::Driver::Resident(f.id)).map(|v| v.0);
                                    if ui.add_enabled(now.is_some(), egui::Button::new("Find on the road").small()).on_disabled_hover_text("Not driving at the moment").clicked() && let Some(v) = now {
                                        self.set_pick(Pick::Vehicle(v));
                                        self.follow = true;
                                        self.cam.goal.distance = 110.0;
                                    }
                                    if ui.small_button("Go to their home").clicked() {
                                        self.cam.go(f.home, Some(120.0));
                                        self.follow = false;
                                    }
                                    if ui.small_button("Lose touch").clicked() {
                                        drop = Some(f.id);
                                    }
                                });
                            }
                            for l in f.letters.iter().take(12) {
                                ui.label(dim(text::date(Clock { t: l.when })).small());
                                ui.label(format!("\u{201c}{}\u{201d}", l.text));
                            }
                        });
                    }
                });
                ui.separator();
            }
            if let Some(id) = drop {
                g.unfriend(id);
            }
        });
    }

    pub(super) fn results(&mut self, ui: &mut Ui, g: &mut Game) {
        ui.horizontal(|ui| {
            ui.label(RichText::new(format!("{} hours a month", text::number(g.extra.hours_saved.round() as i64))).size(22.0).strong().color(if g.extra.hours_saved < 0.0 { BAD } else { GOOD }));
            ui.label(dim("given back to drivers by all your work").small());
        });
        ui.label(dim("Each piece of work is measured before, and again about seven weeks later when traffic has settled.").small());
        ui.separator();
        ScrollArea::vertical().max_height(460.0).min_scrolled_height(460.0).auto_shrink([false, true]).show(ui, |ui| {
            if g.extra.works.is_empty() {
                ui.label("Nothing has been built yet.");
            }
            let most = g.extra.works.iter().map(|w| w.before.max(w.after.unwrap_or(0.0))).fold(1.0, f32::max);
            for w in g.extra.works.clone().iter().rev() {
                ui.horizontal(|ui| {
                    ui.add(egui::Label::new(RichText::new(format!("{} at {}", w.title, w.place)).strong()).truncate());
                });
                ui.label(dim(format!("{}{}", text::date(Clock { t: w.when }), if w.cost > Money::ZERO { format!(", {}", text::money(w.cost)) } else { String::new() })).small());
                ui.horizontal(|ui| {
                    ui.vertical(|ui| {
                        ui.spacing_mut().item_spacing.y = 2.0;
                        bar(ui, (w.before / most).max(0.01), DIM, 190.0);
                        bar(ui, w.after.map_or(0.0, |a| (a / most).max(0.01)), if w.saved() >= 0.0 { GOOD } else { BAD }, 190.0);
                    });
                    match w.after {
                        Some(a) => ui.label(format!("{} to {} hours lost a month", text::number(w.before as i64), text::number(a as i64))),
                        None => ui.label(dim(format!("Result due {}", text::date(Clock { t: w.due })))),
                    };
                    if ui.small_button("Go there").clicked() {
                        self.cam.go(w.at, Some(260.0));
                        self.follow = false;
                    }
                });
                ui.separator();
            }
        });
    }

    pub(super) fn programmes(&mut self, ui: &mut Ui, g: &mut Game) {
        ui.label(format!("Running costs: {} a month.", text::money(g.programme_costs())));
        ScrollArea::vertical().max_height(500.0).min_scrolled_height(500.0).auto_shrink([false, true]).show(ui, |ui| {
            for p in &PROGRAMMES {
                let on = g.has(p.id);
                ui.horizontal(|ui| {
                    ui.label(RichText::new(p.title).size(15.0).strong().color(if on { GOOD } else { GOLD }));
                    ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                        if on {
                            if ui.button("Stop").on_hover_text("The money for setting it up is not returned").clicked() {
                                g.stop_programme(p.id);
                            }
                        } else if ui.add_enabled(g.money.can_pay(Money::zmw(p.setup)), egui::Button::new("Start")).clicked() {
                            match g.start_programme(p.id) {
                                Ok(()) => {
                                    self.audio.effect(lwr_audio::Effect::Stamp);
                                    self.note_here(format!("{} has started.", p.title));
                                }
                                Err(e) => self.toast(e, true),
                            }
                        }
                    });
                });
                ui.label(p.text);
                let since = g.extra.programmes.iter().find(|r| r.id == p.id).map(|r| format!(" Running since {}.", text::date(Clock { t: r.since }))).unwrap_or_default();
                ui.label(dim(format!("{} to set up, {} a month.{since}", text::money(Money::zmw(p.setup)), text::money(Money::zmw(p.month)))).small());
                ui.separator();
            }
        });
    }

    /// Medals of this city, or of all cities from the title screen.
    pub(super) fn medals(&mut self, ui: &mut Ui, g: Option<&Game>) {
        let won = |id: &str| g.map_or(self.profile.medals.iter().any(|m| m == id), |g| g.won(id).is_some());
        let n = MEDALS.iter().filter(|m| won(m.id)).count();
        ui.label(RichText::new(format!("{n} of {}{}", MEDALS.len(), if g.is_some() { " in this city" } else { " in all your cities" })).size(17.0).strong());
        ScrollArea::vertical().max_height(500.0).min_scrolled_height(500.0).auto_shrink([false, true]).show(ui, |ui| {
            egui::Grid::new("medals").num_columns(2).spacing([18.0, 10.0]).show(ui, |ui| {
                for (i, m) in MEDALS.iter().enumerate() {
                    ui.horizontal(|ui| {
                        ui.set_width(280.0);
                        medal(ui, GOLD, won(m.id), 42.0);
                        ui.vertical(|ui| {
                            ui.spacing_mut().item_spacing.y = 2.0;
                            ui.label(RichText::new(m.title).strong().color(if won(m.id) { GOLD } else { INK }));
                            ui.add(egui::Label::new(dim(m.text).small()).wrap());
                            match g.map(|g| (g, g.won(m.id))) {
                                Some((_, Some(t))) => {
                                    ui.label(dim(text::date(Clock { t })).small());
                                }
                                Some((g, None)) => {
                                    let (a, b) = (m.count)(g);
                                    bar(ui, a / b, DIM, 150.0);
                                }
                                None => {}
                            }
                        });
                    });
                    if i % 2 == 1 {
                        ui.end_row();
                    }
                }
            });
            if g.is_none() {
                header(ui, "Short games");
                for s in &SHORTS {
                    let b = self.profile.best.get(s.id);
                    ui.horizontal(|ui| {
                        medal(ui, METAL[b.map_or(0, |b| b.1) as usize], b.is_some_and(|b| b.1 > 0), 30.0);
                        ui.label(RichText::new(s.title).strong());
                        ui.label(dim(b.map_or("not played yet".into(), |b| format!("best {}, {}", s.measure.show(b.0), MEDAL_NAMES[b.1 as usize]))));
                    });
                }
            }
        });
    }
    /// The aim of a short game, always in view.
    /// The end of a short game or of the twenty years.
    pub(super) fn ending(&mut self, ctx: &Context, g: &Game) {
        if !self.open.ending {
            return;
        }
        let (mut on, mut again, mut leave) = (false, false, false);
        let r = egui::Modal::new(egui::Id::unique("ending")).show(ctx, |ui| {
            ui.set_width(420.0);
            ui.vertical_centered(|ui| {
                let short = g.extra.way.short().zip(g.extra.result.as_ref());
                if let Some((s, r)) = short {
                    ui.label(RichText::new(s.title).size(24.0).strong().color(GOLD));
                    ui.label("Time is up.");
                    ui.add_space(6.0);
                    medal(ui, METAL[r.medal as usize], r.medal > 0, 84.0);
                    ui.label(RichText::new(s.measure.show(r.score)).size(30.0).strong());
                    ui.label(dim(s.measure.text()));
                    ui.label(RichText::new(match r.medal { 0 => "No medal this time".to_string(), m => format!("You win {}", MEDAL_NAMES[m as usize]) }).size(17.0).strong());
                    ui.label(match s.goals.get(r.medal as usize) {
                        Some(n) => format!("{} needs {}.", ["Bronze", "Silver", "Gold"][r.medal as usize], s.measure.show(*n)),
                        None => "There is nothing higher.".into(),
                    });
                } else if let Some(r) = g.reviews.last() {
                    ui.label(RichText::new("Your twenty years are over").size(24.0).strong().color(GOLD));
                    ui.add_space(6.0);
                    ui.label(RichText::new(format!("Final grade {}", r.grade)).size(30.0).strong());
                    ui.label(format!("Reputation {:.0}. {}.", r.score, text::plural(g.story.done.iter().filter(|d| d.good && !d.fix).count(), "brief completed", "briefs completed")));
                    ui.label(&r.text);
                    ui.add_space(4.0);
                    ui.label(dim(format!("{:.1} km of road built. {} of {} medals won in all your cities.", g.built_km, self.profile.medals.len(), lwr_city::medals::MEDALS.len())));
                }
                ui.add_space(12.0);
                let wide = |t: &str| egui::Button::new(RichText::new(t).size(15.0)).min_size(vec2(280.0, 32.0));
                if short.is_some() {
                    again = ui.add(wide("Play again").fill(egui::Color32::from_rgb(120, 82, 20))).clicked();
                }
                on = ui.add(wide("Carry on in this city")).clicked();
                leave = ui.add(wide("Leave this city")).clicked();
            });
        });
        if on || r.should_close() {
            self.open.ending = false;
        }
        if leave {
            self.open.ending = false;
            self.open.confirm = Some(super::Confirm::LeaveGame);
        }
        if again {
            // The finished city stays among the saved ones.
            let n = format!("{}{}", self.city_name, crate::files::KEPT);
            self.save_game(g, &n, false);
            self.city_name = self.files.unused(&self.city_name.clone());
            self.open.ending = false;
            self.overlay = Default::default();
            self.set_pick(crate::app::Pick::None);
            self.start_game(super::menu::any_seed(), g.difficulty.clone(), g.extra.way.clone(), "Laying out the region");
            self.clear_city();
        }
    }
    pub(super) fn score_card(&self, ui: &mut Ui, g: &Game) -> bool {
        let (Some(s), Some(v)) = (g.extra.way.short(), g.score()) else { return false };
        ui.label(RichText::new(s.title).strong().color(GOLD));
        ui.label(RichText::new(s.measure.text()).small());
        // Once it is over, only the result counts.
        let v = g.extra.result.as_ref().map_or(v, |r| r.score);
        let now = s.medal(v);
        if g.extra.result.is_none() {
            ui.label(dim("If it ended now:").small());
        }
        ui.horizontal(|ui| {
            ui.label(RichText::new(s.measure.show(v)).size(20.0).strong());
            medal(ui, METAL[now as usize], now > 0, 28.0);
        });
        ui.label(dim(format!("Bronze {}, silver {}, gold {}", s.measure.show(s.goals[0]), s.measure.show(s.goals[1]), s.measure.show(s.goals[2]))).small());
        match (&g.extra.result, g.months_left()) {
            (Some(r), _) => ui.label(RichText::new(format!("Finished: {}, {}", s.measure.show(r.score), MEDAL_NAMES[r.medal as usize])).color(GOOD)),
            (_, Some(m)) => ui.label(RichText::new(format!("{} left", text::plural(m.ceil() as usize, "month", "months"))).small().color(if m < 3.0 { BAD } else { DIM })),
            _ => ui.label(""),
        };
        true
    }
}
