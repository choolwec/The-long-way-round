//! The larger windows: notices, briefs, budget, city report, rules, music, settings and help.
use super::*;
use crate::settings::{Bind, Palette, Preset};
use egui::{Grid, ScrollArea, Slider};
use lwr_city::rules::RuleState;
use lwr_city::{Item, Topic};

fn window(ctx: &Context, w: Win, title: &str, wide: f32, open: &mut bool, body: impl FnOnce(&mut Ui)) {
    let r = ctx.content_rect();
    let step = w as usize as f32 * 14.0;
    // A window that opens comes in front of the panels.
    let layer = egui::LayerId::new(egui::Order::Middle, Id::unique(("window", w as usize)));
    if !ctx.memory(|m| m.areas().visible_last_frame(&layer)) {
        ctx.move_to_top(layer);
    }
    // Beside the tutorial rather than over it, while that is on the screen.
    let tutor = Id::unique("tutor");
    let past = ctx.memory(|m| if m.areas().visible_last_frame(&egui::LayerId::new(egui::Order::Middle, tutor)) { m.area_rect(tutor) } else { None }).map_or(0.0, |a| a.right() + 8.0);
    let left = ((r.width() - wide) * 0.45 + step).max(past);
    egui::Window::new(title).id(Id::unique(("window", w as usize))).open(open).default_width(wide).min_width(wide.min(320.0)).default_pos(egui::pos2(left, 96.0 + step)).collapsible(false).constrain(true).show(ctx, body);
}
fn when(t: f64) -> String {
    let c = Clock { t };
    format!("{} {}", text::date(c), text::time(c))
}

impl App {
    pub(super) fn windows(&mut self, ctx: &Context, g: &mut Game) {
        for w in self.open.wins.clone() {
            let mut open = true;
            match w {
                Win::Notices => window(ctx, w, "Notices", 460.0, &mut open, |ui| self.notices(ui, g)),
                Win::Briefs => window(ctx, w, "Briefs", 480.0, &mut open, |ui| self.briefs(ui, g)),
                Win::Budget => window(ctx, w, "Budget and reputation", 560.0, &mut open, |ui| self.budget(ui, g)),
                Win::City => window(ctx, w, "City report", 520.0, &mut open, |ui| self.city(ui, g)),
                Win::Rules => window(ctx, w, "Rules of the council", 460.0, &mut open, |ui| self.rules(ui, g)),
                Win::People => window(ctx, w, "People you know", 460.0, &mut open, |ui| self.people(ui, g)),
                Win::Results => window(ctx, w, "Results of your work", 480.0, &mut open, |ui| self.results(ui, g)),
                Win::Programmes => window(ctx, w, "City programmes", 480.0, &mut open, |ui| self.programmes(ui, g)),
                Win::RoadDesigner => self.road_designer(ctx, g),
                _ => {}
            }
            if !open {
                self.open.flip(w);
            }
        }
        self.save_design(ctx, g);
        self.loose_windows(ctx, Some(g));
    }
    /// Windows that work without a city as well.
    pub(super) fn loose_windows(&mut self, ctx: &Context, mut g: Option<&mut Game>) {
        for w in self.open.wins.clone() {
            let mut open = true;
            match w {
                Win::Music => window(ctx, w, "Music", 400.0, &mut open, |ui| self.music(ui)),
                Win::Settings => window(ctx, w, "Settings", 520.0, &mut open, |ui| self.settings(ui, g.as_deref_mut())),
                Win::Medals => window(ctx, w, "Medals", 600.0, &mut open, |ui| self.medals(ui, g.as_deref())),
                Win::Credits => window(ctx, w, "Credits", 460.0, &mut open, |ui| {
                    ui.set_height(520.0);
                    crate::launch::credits(ui)
                }),
                Win::Saves => window(ctx, w, "Saved cities", 480.0, &mut open, |ui| menu::saves(self, ui, g.as_deref())),
                Win::Help => window(ctx, w, "How to play", 560.0, &mut open, |ui| self.help(ui, g.is_some())),
                _ => {}
            }
            if !open {
                self.open.flip(w);
            }
        }
    }
    fn go_there(&mut self, ui: &mut Ui, at: Option<Vec2>) {
        if let Some(p) = at
            && ui.small_button("Go there").clicked()
        {
            self.cam.go(p, Some(320.0));
            self.follow = false;
        }
    }

    // ------------------------------------------------------------------ notices and briefs
    fn notices(&mut self, ui: &mut Ui, g: &mut Game) {
        ui.horizontal(|ui| {
            if ui.button("Mark all as read").clicked() {
                g.inbox.iter_mut().for_each(|n| n.read = true);
            }
            if ui.button("Rules in force").clicked() {
                self.open.flip(Win::Rules);
            }
        });
        const PAGES: [(&str, &[Topic]); 7] = [("All", &[]), ("Briefs", &[Topic::Story, Topic::Medal]), ("Roads", &[Topic::Network, Topic::Incident]), ("Events", &[Topic::Event]), ("City", &[Topic::Growth, Topic::Money]), ("Rules", &[Topic::Rule]), ("Letters", &[Topic::Letter])];
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 4.0;
            for (i, (t, topics)) in PAGES.iter().enumerate() {
                let n = g.inbox.iter().filter(|n| !n.read && (topics.is_empty() || topics.contains(&n.topic))).count();
                if choice(ui, self.open.notice_page == i, if n > 0 { format!("{t} {n}") } else { t.to_string() }).clicked() {
                    self.open.notice_page = i;
                }
            }
        });
        let topics = PAGES[self.open.notice_page.min(6)].1;
        if !g.inbox.iter().any(|n| topics.is_empty() || topics.contains(&n.topic)) {
            ui.label(dim("Nothing here yet."));
        }
        ScrollArea::vertical().id_salt(self.open.notice_page).max_height(440.0).min_scrolled_height(300.0).auto_shrink([false, true]).show(ui, |ui| {
            for i in 0..g.inbox.len() {
                if !topics.is_empty() && !topics.contains(&g.inbox[i].topic) {
                    continue;
                }
                let n = g.inbox[i].clone();
                let on = self.open.notice == Some(n.id);
                let c = match n.topic {
                    Topic::Story => GOLD,
                    Topic::Rule => Color32::from_rgb(150, 170, 240),
                    Topic::Event => Color32::from_rgb(206, 150, 226),
                    Topic::Incident => BAD,
                    Topic::Growth => GOOD,
                    Topic::Letter => Color32::from_rgb(140, 196, 248),
                    Topic::Medal => GOLD,
                    _ => DIM,
                };
                let r = ui.horizontal(|ui| {
                    ui.add_sized([58.0, 16.0], egui::Label::new(RichText::new(n.topic.name()).small().color(c)));
                    let t = RichText::new(&n.title);
                    ui.add(egui::Label::new(if n.read { t.color(DIM) } else { t.strong() }).truncate().sense(egui::Sense::click()))
                });
                if r.inner.clicked() {
                    self.open.notice = if on { None } else { Some(n.id) };
                    g.inbox[i].read = true;
                }
                if on {
                    ui.indent(("notice", n.id), |ui| {
                        ui.label(dim(when(n.when)).small());
                        ui.label(&n.text);
                        self.go_there(ui, n.at);
                    });
                }
            }
        });
    }
    fn briefs(&mut self, ui: &mut Ui, g: &mut Game) {
        ScrollArea::vertical().max_height(520.0).min_scrolled_height(520.0).auto_shrink([false, true]).show(ui, |ui| {
            if g.story.active.is_empty() {
                ui.label("No briefs at the moment. Use the quiet to put something right.");
            }
            for a in g.story.active.clone() {
                ui.label(RichText::new(&a.title).size(17.0).strong().color(GOLD));
                ui.label(dim(format!("{}{}", a.from, if a.mandatory { "" } else if a.fix { ", problem junction" } else { ", may be ignored at little cost" })).small());
                ui.label(&a.text);
                for p in &a.progress {
                    ui.horizontal(|ui| {
                        bar(ui, p.share, if p.done { GOOD } else { GOLD }, 90.0);
                        ui.add(egui::Label::new(format!("{}: {} (goal {})", p.text, p.now, p.want)).wrap());
                    });
                }
                if a.held > 0 {
                    ui.label(RichText::new("The goals are met. Keep it so for about a day.").color(GOOD));
                }
                ui.label(format!("Deadline {}. Reward {} and {:.0} reputation.", text::date(Clock { t: a.deadline }), text::money(Money::from_f64(a.reward)), a.points));
                ui.horizontal(|ui| {
                    self.go_there(ui, Some(a.at));
                    ui.menu_button("Show a hint", |ui| {
                        ui.set_max_width(320.0);
                        ui.label(&a.hint);
                    });
                });
                ui.separator();
            }
            if !g.story.done.is_empty() {
                header(ui, "Finished");
                for d in g.story.done.iter().rev().take(40) {
                    ui.horizontal(|ui| {
                        ui.label(RichText::new(if d.good { "Done" } else { "Missed" }).small().color(if d.good { GOOD } else { BAD }));
                        ui.label(&d.title);
                        ui.label(dim(text::date(Clock { t: d.when })).small());
                        if d.fix {
                            ui.label(dim(format!("{:.0} s to {:.0} s", d.before, d.after)).small());
                        }
                    });
                }
            }
        });
    }

    // ------------------------------------------------------------------ budget
    fn budget(&mut self, ui: &mut Ui, g: &mut Game) {
        ui.horizontal(|ui| {
            for (i, t) in ["Money", "Reputation", "Annual reviews"].into_iter().enumerate() {
                if choice(ui, self.open.budget_page == i, t).clicked() {
                    self.open.budget_page = i;
                }
            }
        });
        ui.separator();
        match self.open.budget_page {
            0 => {
                ui.label(RichText::new(text::money(g.money.balance)).size(22.0).strong());
                Grid::new("ledger").num_columns(4).striped(true).spacing([18.0, 5.0]).show(ui, |ui| {
                    for t in ["", "This month", "Last month", "Last 12 months"] {
                        ui.label(dim(t).small());
                    }
                    ui.end_row();
                    let cell = |ui: &mut Ui, m: Money| {
                        ui.with_layout(Layout::right_to_left(Align::Center), |ui| ui.label(RichText::new(if m == Money::ZERO { "–".into() } else { text::money(m) }).color(if m < Money::ZERO { BAD } else { INK })));
                    };
                    let mut sum = [Money::ZERO; 3];
                    for it in Item::ALL {
                        let v = [g.money.months[0][it as usize], g.money.past(it, 1), g.money.past(it, 12)];
                        if v.iter().all(|m| *m == Money::ZERO) {
                            continue;
                        }
                        ui.label(it.name());
                        for (s, m) in sum.iter_mut().zip(v) {
                            *s += m;
                            cell(ui, m);
                        }
                        ui.end_row();
                    }
                    ui.label(RichText::new("Total").strong());
                    sum.into_iter().for_each(|m| cell(ui, m));
                    ui.end_row();
                });
                ui.label(dim("Funding arrives every month. A floor is paid whatever your reputation; the rest follows it. Both shrink while a lot of money lies unspent.").small());
            }
            1 => {
                ui.label(RichText::new(format!("{:.0} of 100, {}", g.reputation.score, g.reputation.word().to_lowercase())).size(20.0).strong());
                bar(ui, g.reputation.score / 100.0, GOLD, 520.0);
                ui.label(dim("Every change has a cause. The latest come first.").small());
                ScrollArea::vertical().max_height(380.0).min_scrolled_height(380.0).auto_shrink([false, true]).show(ui, |ui| {
                    Grid::new("marks").num_columns(3).striped(true).show(ui, |ui| {
                        for m in g.reputation.record.iter().rev() {
                            ui.label(dim(text::date(Clock { t: m.when })).small());
                            ui.label(RichText::new(format!("{:+.1}", m.points)).color(if m.points < 0.0 { BAD } else { GOOD }));
                            ui.label(&m.why);
                            ui.end_row();
                        }
                    });
                });
            }
            _ => {
                if g.reviews.is_empty() {
                    ui.label("The council reviews your work every January.");
                }
                ScrollArea::vertical().max_height(420.0).min_scrolled_height(420.0).auto_shrink([false, true]).show(ui, |ui| {
                    for r in g.reviews.iter().rev() {
                        ui.horizontal(|ui| {
                            ui.label(RichText::new(&r.grade).size(30.0).strong().color(GOLD));
                            ui.vertical(|ui| {
                                ui.label(RichText::new(format!("{}: {:.0} points ({:+.0})", r.year, r.score, r.change)).strong());
                                ui.label(&r.text);
                                ui.label(dim(format!("Income {}, spending {}.", text::money(r.income), text::money(r.spending))).small());
                            });
                        });
                        ui.separator();
                    }
                });
            }
        }
    }

    // ------------------------------------------------------------------ city
    fn city(&mut self, ui: &mut Ui, g: &mut Game) {
        ScrollArea::vertical().max_height(560.0).min_scrolled_height(560.0).auto_shrink([false, true]).show(ui, |ui| {
            Grid::new("facts").num_columns(4).spacing([18.0, 4.0]).show(ui, |ui| {
                let f = [
                    ("Residents", text::number(g.dir.population as i64)),
                    ("Vehicles on the road", text::number(g.traffic.flow.count() as i64)),
                    ("Journey times", format!("{:.2} times empty roads", g.city_ratio())),
                    ("Homes satisfied", format!("{:.0} %", g.growth.mean_content() * 100.0)),
                    ("Mayor", g.director.mayor.name.clone()),
                    ("Council's priority", g.director.mayor.agenda.map_or("", |a| a.name()).into()),
                    ("Crashes, 12 months", g.crashes.iter().filter(|c| g.now() - c.when <= 12.0).count().to_string()),
                    ("Journeys given up", format!("{:.0} %, because of traffic", (1.0 - g.growth.stay) * 100.0)),
                    ("Built by you", format!("{:.1} km", g.built_km)),
                ];
                for (i, (a, b)) in f.into_iter().enumerate() {
                    ui.label(dim(a));
                    ui.label(b);
                    if i % 2 == 1 {
                        ui.end_row();
                    }
                }
            });
            header(ui, "How people travel");
            for (m, s) in g.mode_shares() {
                ui.horizontal(|ui| {
                    ui.add_sized([70.0, 16.0], egui::Label::new(m.name()));
                    bar(ui, s, GOLD, 280.0);
                    ui.label(format!("{:.0} %", s * 100.0));
                });
            }
            header(ui, "Junctions that waste the most time");
            for (n, _) in g.worst_junctions(8) {
                ui.horizontal(|ui| {
                    let name = g.world.node_name(n);
                    if ui.add(egui::Button::new(RichText::new(name).small()).truncate().min_size(vec2(300.0, 0.0))).clicked() {
                        self.cam.go(g.world.net.node(n).pos, Some(240.0));
                        self.set_pick(Pick::Junction(n));
                    }
                    ui.label(format!("{:.0} s a vehicle", g.junction_delay(n)));
                });
            }
            header(ui, "What is coming");
            let mut any = false;
            for e in g.director.running.clone() {
                any = true;
                ui.label(RichText::new(format!("{}, until {}", e.def().title, when(e.end))).color(BAD));
                self.go_there(ui, Some(e.at));
            }
            for e in g.director.planned.clone().iter().filter(|e| e.def().notice > 0) {
                any = true;
                ui.label(RichText::new(format!("{}, {}", e.def().title, when(e.start))).strong());
                ui.label(format!("{} {}", e.def().text, g.impact(e)));
                self.go_there(ui, Some(e.at));
            }
            for d in g.growth.drifts.iter().filter(|d| d.announced) {
                any = true;
                ui.label(RichText::new(&d.title).strong());
                ui.label(&d.text);
            }
            if !any {
                ui.label(dim("Nothing has been announced."));
            }
            if !g.director.temps.is_empty() {
                header(ui, "Temporary measures");
                for t in &g.director.temps {
                    let place = t.seg.filter(|s| g.world.net.segs().contains(*s)).map(|s| g.world.road_name(s)).or(t.node.filter(|n| g.world.net.nodes().contains(*n)).map(|n| g.world.node_name(n))).unwrap_or_default();
                    ui.label(format!("{}, {place}, until {}", t.kind.name(), text::date(Clock { t: t.until })));
                }
            }
            header(ui, "Lately in the city");
            let mut n = 0;
            for (t, i, why) in g.growth.changed.iter().rev().take(8) {
                n += 1;
                ui.label(format!("{}: {} ({why})", text::date(Clock { t: *t }), g.world.district(lwr_world::AreaMap::centre(*i as usize))));
            }
            if n == 0 {
                ui.label(dim("No area has changed yet."));
            }
        });
    }
    fn rules(&mut self, ui: &mut Ui, g: &mut Game) {
        if g.rules.is_empty() {
            ui.label("The council has made no rules yet. They come with notice, and stay until a later council drops them.");
        }
        ScrollArea::vertical().max_height(460.0).min_scrolled_height(460.0).show(ui, |ui| {
            for r in g.rules.clone() {
                let d = r.def();
                ui.horizontal(|ui| {
                    ui.label(RichText::new(&d.title).strong().color(GOLD));
                    let (t, c) = match r.state {
                        RuleState::Announced => (format!("from {}", text::date(Clock { t: r.start })), DIM),
                        RuleState::Active => ("in force".into(), GOOD),
                        RuleState::Overdue => ("requirements not met".into(), BAD),
                    };
                    ui.label(RichText::new(t).small().color(c));
                });
                ui.label(&d.text);
                if let Some((ok, how)) = g.compliance(d, r.at) {
                    ui.label(RichText::new(how).color(if ok { GOOD } else { BAD }));
                }
                self.go_there(ui, Some(r.at));
                ui.separator();
            }
        });
    }

    // ------------------------------------------------------------------ music
    fn music(&mut self, ui: &mut Ui) {
        let s = self.audio.status();
        let before = self.set.clone();
        ui.horizontal(|ui| {
            if ui.button("Choose a folder…").clicked()
                && let Some(p) = rfd::FileDialog::new().set_title("Choose your music folder").pick_folder()
            {
                self.audio.folder(p.clone());
                self.set.music_folder = Some(p);
            }
            if self.set.music_folder.is_some() && crate::files::Files::soundtrack().is_some() && ui.button("Game soundtrack").on_hover_text("Go back to the music that came with the game").clicked() {
                self.set.music_folder = None;
                self.set.soundtrack = true;
                self.start_music();
                self.save_settings();
            }
            if let Some(f) = &s.folder {
                ui.add(egui::Label::new(dim(f.display().to_string()).small()).truncate());
            }
        });
        if !s.device {
            ui.label(RichText::new("No sound device was found.").color(BAD));
        }
        if let Some(t) = &s.trouble {
            ui.label(RichText::new(t).color(BAD));
        }
        ui.label(RichText::new(s.now.and_then(|i| s.tracks.get(i)).map_or("Nothing chosen", |t| t)).size(16.0).strong());
        let clock = |d: std::time::Duration| format!("{}:{:02}", d.as_secs() / 60, d.as_secs() % 60);
        ui.horizontal(|ui| {
            ui.label(clock(s.at));
            if let Some(l) = s.length {
                let mut at = s.at.as_secs_f32();
                let r = ui.add(Slider::new(&mut at, 0.0..=l.as_secs_f32()).show_value(false));
                if r.drag_stopped() || r.clicked() {
                    self.audio.seek(std::time::Duration::from_secs_f32(at));
                }
                ui.label(clock(l));
            }
        });
        ui.horizontal(|ui| {
            if ui.button("Previous").on_hover_text(self.set.key(Act::MusicPrevious).text()).clicked() {
                self.audio.previous();
            }
            if ui.button(if s.playing { "Pause" } else { "Play" }).on_hover_text(self.set.key(Act::MusicPlay).text()).clicked() {
                self.audio.toggle();
            }
            if ui.button("Next").on_hover_text(self.set.key(Act::MusicNext).text()).clicked() {
                self.audio.next();
            }
            ui.toggle_value(&mut self.set.shuffle, "Shuffle");
            if ui.button(["Repeat off", "Repeat all", "Repeat one"][self.set.repeat.min(2) as usize]).clicked() {
                self.set.repeat = (self.set.repeat + 1) % 3;
            }
        });
        ui.horizontal(|ui| {
            ui.label("Volume");
            volume(ui, &mut self.set.music);
        });
        ui.separator();
        if s.tracks.is_empty() {
            ui.label(dim("Choose a folder with MP3, OGG, FLAC or WAV files. Folders inside it are searched too."));
        }
        ScrollArea::vertical().max_height(280.0).min_scrolled_height(280.0).auto_shrink([false, true]).show_rows(ui, 24.0, s.tracks.len(), |ui, rows| {
            for i in rows {
                if ui.add(egui::Button::selectable(s.now == Some(i), &s.tracks[i]).truncate()).clicked() {
                    self.audio.play(i);
                }
            }
        });
        if self.set != before {
            self.tell_audio();
            self.save_settings();
        }
    }

    // ------------------------------------------------------------------ settings
    fn settings(&mut self, ui: &mut Ui, g: Option<&mut Game>) {
        let before = self.set.clone();
        let tall = (ui.ctx().content_rect().height() - 190.0).clamp(240.0, 540.0);
        ScrollArea::vertical().max_height(tall).min_scrolled_height(tall).auto_shrink([false, true]).show(ui, |ui| {
            header(ui, "Picture");
            ui.horizontal(|ui| {
                for p in Preset::ALL {
                    if choice(ui, self.set.preset == p, p.name()).on_hover_text(p.text()).clicked() {
                        self.set.preset = p;
                    }
                }
            });
            ui.label(dim(self.set.preset.text()).small());
            let s = &mut self.set;
            ui.checkbox(&mut s.adapt, "Lower the resolution when the game cannot keep up");
            ui.checkbox(&mut s.shadows, "Shadows");
            ui.checkbox(&mut s.detailed, "Detailed models, from the next start");
            ui.checkbox(&mut s.full_screen, "Full screen");
            ui.checkbox(&mut s.vsync, "Match the screen's refresh rate");
            ui.checkbox(&mut s.always_day, "Always daylight");
            ui.label(dim(format!("{:.0} pictures a second", self.fps)).small());

            header(ui, "City");
            ui.horizontal(|ui| {
                ui.label("Most vehicles at once");
                ui.add(Slider::new(&mut s.max_vehicles, 2_000..=20_000).step_by(500.0));
            });
            ui.label(dim("Fewer vehicles run faster. The laptop this game was made for can work out 10,000. Lower it if the game feels slow.").small());
            ui.horizontal(|ui| {
                ui.label("Save by itself every");
                ui.add(Slider::new(&mut s.autosave, 0..=30).custom_formatter(|v, _| if v == 0.0 { "never".into() } else { format!("{v:.0} min") }));
            });
            ui.checkbox(&mut s.pause_on_urgent, "Pause when something important happens");

            header(ui, "Reading and seeing");
            ui.horizontal(|ui| {
                ui.label("Text size");
                for (t, v) in [("Small", 0.85), ("Normal", 1.0), ("Large", 1.25), ("Very large", 1.5)] {
                    if choice(ui, (s.text_size - v).abs() < 0.01, t).clicked() {
                        s.text_size = v;
                    }
                }
            });
            if ui.ctx().zoom_factor() < s.text_size - 0.01 {
                ui.label(dim("This window is too small for text of that size, so it is as large as will fit.").small());
            }
            ui.horizontal(|ui| {
                ui.label("Overlay colours");
                egui::ComboBox::from_id_salt("palette").width(270.0).selected_text(s.palette.name()).show_ui(ui, |ui| {
                    for p in Palette::ALL {
                        ui.selectable_value(&mut s.palette, p, p.name());
                    }
                });
            });
            ui.checkbox(&mut s.strong_contrast, "Strong contrast");
            ui.checkbox(&mut s.calm, "Less movement: no camera glide or swaying");

            header(ui, "Sound");
            Grid::new("sound").num_columns(2).show(ui, |ui| {
                for (t, v) in [("Effects", &mut s.effects), ("City", &mut s.city_sound), ("Music", &mut s.music)] {
                    ui.label(t);
                    volume(ui, v);
                    ui.end_row();
                }
            });

            header(ui, "Mouse and touchpad");
            Grid::new("mouse").num_columns(2).show(ui, |ui| {
                for (t, v) in [("Moving speed", &mut s.pan_speed), ("Zoom speed", &mut s.zoom_speed)] {
                    ui.label(t);
                    ui.add(Slider::new(v, 0.3..=3.0).fixed_decimals(1));
                    ui.end_row();
                }
            });
            ui.checkbox(&mut s.flip_zoom, "Reverse the wheel, and two fingers up and down");
            ui.checkbox(&mut s.flip_turn, "Reverse turning with two fingers sideways");
            ui.add(egui::Label::new(dim("Touchpad: two fingers up and down, or a pinch, to zoom. Two fingers sideways to turn. Hold Shift with two fingers up and down to tilt.").small()).wrap());
            ui.checkbox(&mut s.edge_scroll, "Move when the pointer touches the edge of the screen");

            header(ui, "Keys");
            ui.label(dim("Click a key, then press the new one, or Escape to leave it. If it was in use, the two swap.").small());
            Grid::new("keys").num_columns(4).striped(true).spacing([14.0, 4.0]).show(ui, |ui| {
                for (i, a) in Act::ALL.iter().enumerate() {
                    ui.label(a.text());
                    let wait = self.open.rebind == Some(*a);
                    if ui.add(egui::Button::selectable(wait, if wait { "Press a key".to_string() } else { s.key(*a).text() }).min_size(vec2(80.0, 0.0))).clicked() {
                        self.open.rebind = Some(*a);
                    }
                    if i % 2 == 1 {
                        ui.end_row();
                    }
                }
            });
            if ui.button("Put all keys back").clicked() {
                s.keys.clear();
            }
        });
        if let Some(a) = self.open.rebind {
            let hit = ui.ctx().input(|i| {
                i.events.iter().find_map(|e| match e {
                    egui::Event::Key { key, pressed: true, modifiers, .. } => Some(Bind { key: *key, ctrl: modifiers.command }),
                    _ => None,
                })
            });
            if let Some(b) = hit {
                // Escape leaves the key as it was, unless Escape is what it was.
                if b.key != egui::Key::Escape || a == Act::Inspect {
                    self.set.bind(a, b);
                }
                self.open.rebind = None;
            }
        }
        if self.set != before {
            if self.set.max_vehicles != before.max_vehicles
                && let Some(g) = g
            {
                g.tuning.max_vehicles = self.set.max_vehicles;
            }
            if self.set.palette != before.palette {
                self.set_overlay(self.overlay);
            }
            self.tell_audio();
            self.save_settings();
        }
    }

    // ------------------------------------------------------------------ help
    fn help(&mut self, ui: &mut Ui, playing: bool) {
        const PAGES: [(&str, &[(&str, &str)]); 6] = [
            ("The job", &[
                ("What you do", "You run the roads of a growing region for twenty years: roads, junctions, signals, lanes, tolls, buses. You do not zone, build houses or set taxes."),
                ("How it is judged", "Briefs ask for a result, not a method. Meeting them raises your reputation, and reputation brings funding. The council also reviews every year."),
                ("If a brief fails", "You lose reputation and some money, and the next brief comes. The game never ends early."),
                ("Time", "One day of traffic stands for one month. Costs and income are for the month."),
                ("Notices and briefs", "Notices tell you what has happened, and Go there takes you to the spot. Briefs ask you for something by a deadline, for a reward."),
                ("Looking around", "Wheel or two fingers up and down: zoom. Middle button or two fingers sideways: turn. With Shift, two fingers tilt. Follow in a vehicle's panel rides behind it; drag to look round."),
            ]),
            ("People and results", &[
                ("People you know", "A few residents write to you at the start. Click a car whose driver lives here and choose Keep in touch to add them. They make their journey every day and tell you how it changes."),
                ("Results", "Every piece of work is measured before and after. Open Office, then Results, to see how many hours it gives back, or takes."),
                ("City programmes", "Money can also change how people travel: work from home, night deliveries, recovery patrols and more. Each has a monthly cost."),
                ("Requests", "Clubs, traders and neighbours ask for help between briefs. Turning them down costs little."),
                ("Medals", "Twenty-six things to try for, in any order. Medals are kept for all your cities together."),
            ]),
            ("Reading traffic", &[
                ("Start at the front of the queue", "A queue forms behind its cause. Follow it forwards until the road is clear: the last junction before that is the one to fix."),
                ("Junction panel", "It ranks the reasons for delay and says what usually helps. Turn on everyone who uses the junction to see where they come from."),
                ("Vehicle panel", "It shows the routes the driver turned down and what each would have cost in time and money."),
                ("Expect a reaction", "Drivers learn. A faster road attracts traffic from other roads within a few days, and people may leave the bus for the car."),
            ]),
            ("Junctions", &[
                ("Give way and mini-roundabout", "Good for quiet streets. They fail when one road is so busy that others find no gap."),
                ("Roundabout", "Good when traffic is spread evenly. Match entry lanes to exits, and add a bypass for a heavy left turn."),
                ("Signals", "Good for busy, uneven or crossing traffic. Each extra stage costs time, so ban or move a turn before adding one."),
                ("Interchange", "For large roads. Most fail at the exits: give slip roads length, and choose lanes early with gantries."),
            ]),
            ("Lanes", &[
                ("Arrows", "Set which way each lane may go. A heavy turn deserves its own lane."),
                ("Connections", "Choose a junction, open its Lanes page, click a lane's end and then the lane it should lead to. Fewer choices mean fewer late lane changes."),
                ("Choose lanes from", "How far before a junction drivers begin to choose their lane. Early for motorways, late for short blocks."),
                ("Reserved lanes", "A bus lane pays when a road has many buses. Look at the lane use overlay before and after."),
            ]),
            ("Money", &[
                ("Where it comes from", "A floor grant, reputation funding, brief advances and rewards, tolls and fares."),
                ("Spend it", "The council holds back new funding while more than two and a half years' grant lies unspent. It returns in full as you build."),
                ("Where it goes", "Construction, compensation for buildings you clear, buses and toll staff. Bridges and tunnels cost several times a road on the ground."),
                ("Tolls", "They bring in money and move traffic elsewhere. Check where it goes."),
                ("Undo", "Work can be undone for about a month at no cost."),
            ]),
        ];
        ui.horizontal(|ui| {
            for (i, p) in PAGES.iter().enumerate() {
                if choice(ui, self.open.help_page == i, p.0).clicked() {
                    self.open.help_page = i;
                }
            }
        });
        ui.separator();
        for (h, t) in PAGES[self.open.help_page.min(5)].1 {
            ui.label(RichText::new(*h).strong().color(GOLD));
            ui.label(*t);
            ui.add_space(4.0);
        }
        if playing && !self.tutor.running() && ui.button("Start the tutorial").clicked() {
            self.tutor.begin();
        }
    }
}
fn volume(ui: &mut Ui, v: &mut f32) {
    ui.add(Slider::new(v, 0.0..=1.0).custom_formatter(|v, _| format!("{:.0} %", v * 100.0)));
}
