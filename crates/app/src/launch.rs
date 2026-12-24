//! The launcher: the first window, from which the game is started, set up and looked after.
use crate::brand::{self, Art, picture};
use crate::files::{Files, NAME, Saved};
use crate::profile::Profile;
use crate::settings::{Palette, Preset, Settings};
use crate::shell::{icon, open_device};
use crate::ui::{BAD, DIM, GOLD, INK, choice, dim, header};
use egui::{Align2, Color32, Context, CornerRadius, FontId, Rect, RichText, ScrollArea, Sense, Slider, Stroke, Ui, UiBuilder, pos2, vec2};
use std::path::PathBuf;
use std::process::Child;
use std::sync::Arc;
use std::time::{Duration, Instant};
use wgpu::*;
use winit::application::ApplicationHandler;
use winit::event::WindowEvent;
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::window::{Icon, Window, WindowId};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Page {
    #[default]
    Home,
    Saves,
    Settings,
    Help,
    Credits,
}
/// What the window should do next.
#[derive(Clone, Debug, PartialEq)]
pub enum Go {
    Play(Vec<String>),
    Show(PathBuf),
    Drag,
    Minimise,
    Close,
}
/// The launcher without its window, so that it can be tested.
pub struct Launcher {
    pub files: Files,
    pub set: Settings,
    pub profile: Profile,
    pub page: Page,
    pub go: Vec<Go>,
    /// The game ended badly last time.
    pub fault: bool,
    /// Name and kind of the graphics card.
    pub card: Option<(String, bool)>,
    saves: Vec<Saved>,
    delete: Option<Saved>,
    trouble: Option<String>,
    started: Instant,
}
pub const SIZE: [f32; 2] = [1060.0, 640.0];

impl Launcher {
    pub fn new(files: Files) -> Self {
        let set = Settings::load(&files.root);
        let mut l = Self { set, profile: Profile::load(&files.root), saves: vec![], page: Page::Home, go: vec![], fault: false, card: None, delete: None, trouble: None, started: Instant::now(), files };
        l.refresh();
        l
    }
    pub fn refresh(&mut self) {
        self.set = Settings::load(&self.files.root);
        self.profile = Profile::load(&self.files.root);
        self.saves = self.files.saves();
    }
    /// The first time, picks a picture quality that suits the graphics card.
    pub fn suit(&mut self, name: String, own_memory: bool) {
        if !self.files.root.join("settings.json").exists() {
            self.set.preset = if own_memory { Preset::Look } else { Preset::Feel };
            self.set.save(&self.files.root);
        }
        self.card = Some((name, own_memory));
    }

    pub fn ui(&mut self, ctx: &Context) {
        crate::ui::theme(ctx, &Settings { text_size: 1.0, ..self.set.clone() }, vec2(SIZE[0], SIZE[1]) - vec2(1.0, 1.0));
        let all = ctx.content_rect();
        let bg = ctx.layer_painter(egui::LayerId::background());
        // Three pictures of the game, each fading into the next.
        let t = if self.set.calm { 0.0 } else { self.started.elapsed().as_secs_f32() / 9.0 };
        let arts = [Art::Dusk, Art::River, Art::Streets];
        let (i, k) = (t as usize, t.fract());
        brand::backdrop(ctx, &bg, all, arts[i % 3], k, 1.0);
        if k > 0.85 {
            brand::backdrop(ctx, &bg, all, arts[(i + 1) % 3], 0.0, (k - 0.85) / 0.15);
        }
        bg.rect_filled(all, 0.0, Color32::from_black_alpha(if self.page == Page::Home { 40 } else { 150 }));
        let side = Rect::from_min_max(all.min, pos2(all.left() + 210.0, all.bottom()));
        bg.rect_filled(side, 0.0, Color32::from_rgba_unmultiplied(12, 17, 25, 232));
        egui::Area::new(egui::Id::unique("launcher")).fixed_pos(all.min).order(egui::Order::Middle).show(ctx, |ui| {
            // The area is as large as the window, so that lists in it hear the wheel.
            ui.allocate_rect(all, Sense::hover());
            // An empty strip along the top moves the window.
            let bar = ui.interact(Rect::from_min_size(all.min, vec2(all.width() - 90.0, 34.0)), ui.scope_id().with("bar"), Sense::drag());
            if bar.drag_started() {
                self.go.push(Go::Drag);
            }
            self.side(ui, side);
            let body = Rect::from_min_max(pos2(side.right() + 26.0, all.top() + 42.0), all.max - vec2(26.0, 22.0));
            let mut inner = ui.new_child(UiBuilder::new().max_rect(body));
            match self.page {
                Page::Home => self.home(&mut inner, body),
                _ => {
                    crate::ui::card().inner_margin(18).show(&mut inner, |ui| {
                        ui.set_width(body.width() - 36.0);
                        ui.set_height(body.height() - 36.0);
                        match self.page {
                            Page::Saves => self.saves(ui),
                            Page::Settings => self.settings(ui),
                            Page::Help => help(ui),
                            _ => credits(ui),
                        }
                    });
                }
            }
            for (n, (sign, tip, go)) in [("×", "Close", Go::Close), ("–", "Minimise", Go::Minimise)].into_iter().enumerate() {
                let r = Rect::from_min_size(pos2(all.right() - 42.0 * (n + 1) as f32, all.top()), vec2(42.0, 32.0));
                let b = ui.interact(r, ui.scope_id().with(tip), Sense::click());
                if b.hovered() {
                    ui.painter().rect_filled(r, 0.0, if n == 0 { BAD } else { Color32::from_white_alpha(40) });
                }
                ui.painter().text(r.center(), Align2::CENTER_CENTER, sign, FontId::proportional(20.0), INK);
                b.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, true, tip));
                if b.clicked() {
                    self.go.push(go);
                }
            }
        });
        self.ask_delete(ctx);
    }

    fn side(&mut self, ui: &mut Ui, r: Rect) {
        let icon = picture(ui.ctx(), Art::Icon);
        ui.painter().image(icon.id(), Rect::from_min_size(r.min + vec2(24.0, 24.0), vec2(54.0, 54.0)), Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), Color32::WHITE);
        ui.painter().text(r.min + vec2(88.0, 38.0), Align2::LEFT_CENTER, "The Long", FontId::new(16.0, crate::ui::bold()), INK);
        ui.painter().text(r.min + vec2(88.0, 60.0), Align2::LEFT_CENTER, "Way Round", FontId::new(16.0, crate::ui::bold()), GOLD);
        let mut y = r.top() + 110.0;
        for (p, t) in [(Page::Home, "Home"), (Page::Saves, "Saved cities"), (Page::Settings, "Settings"), (Page::Help, "Help"), (Page::Credits, "Credits")] {
            let b = Rect::from_min_size(pos2(r.left(), y), vec2(r.width(), 42.0));
            let x = ui.interact(b, ui.scope_id().with(t), Sense::click());
            let on = self.page == p;
            if on || x.hovered() {
                ui.painter().rect_filled(b, 0.0, Color32::from_white_alpha(if on { 22 } else { 12 }));
            }
            if on {
                ui.painter().rect_filled(Rect::from_min_size(b.min, vec2(4.0, 42.0)), 0.0, GOLD);
            }
            ui.painter().text(b.left_center() + vec2(26.0, 0.0), Align2::LEFT_CENTER, t, FontId::new(15.5, if on { crate::ui::bold() } else { egui::FontFamily::Proportional }), if on { GOLD } else { INK });
            x.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, true, t));
            if x.clicked() {
                self.page = p;
                self.refresh();
            }
            y += 44.0;
        }
        let mut low = ui.new_child(UiBuilder::new().max_rect(Rect::from_min_max(pos2(r.left() + 24.0, r.bottom() - 96.0), r.max - vec2(12.0, 14.0))));
        let h = self.profile.seconds / 3600.0;
        low.label(dim(if h < 1.0 { format!("{} played", lwr_core::text::plural((h * 60.0) as usize, "minute", "minutes")) } else { format!("{h:.0} hours played") }).small());
        low.label(dim(format!("{} of {} medals", self.profile.medals.len(), lwr_city::medals::MEDALS.len())).small());
        low.label(dim(format!("Version {}", brand::VERSION)).small());
    }

    fn home(&mut self, ui: &mut Ui, body: Rect) {
        let logo = picture(ui.ctx(), Art::Logo);
        let wide = 430.0;
        ui.painter().image(logo.id(), Rect::from_min_size(body.min, vec2(wide, wide * logo.resolution_vec2().y / logo.resolution_vec2().x)), Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), Color32::WHITE);
        if self.fault {
            let r = Rect::from_min_size(body.min + vec2(0.0, 222.0), vec2(wide + 20.0, 96.0));
            let mut u = ui.new_child(UiBuilder::new().max_rect(r));
            crate::ui::card().stroke(Stroke::new(1.5, BAD)).show(&mut u, |ui| {
                ui.set_width(wide);
                ui.label(RichText::new("The game stopped because of a fault.").strong());
                ui.label(dim("Your city was saved if that was possible. Safe mode uses the simplest picture settings.").small());
                ui.horizontal(|ui| {
                    if ui.button("Start in safe mode").clicked() {
                        self.go.push(Go::Play(vec!["--safe".into()]));
                    }
                    if ui.button("Show the report").clicked() {
                        self.go.push(Go::Show(self.files.root.clone()));
                    }
                    if ui.button("Dismiss").clicked() {
                        self.fault = false;
                    }
                });
            });
        }
        // The large buttons, bottom left.
        let foot = body.bottom();
        let big = |ui: &mut Ui, r: Rect, t: &str, sub: &str, gold: bool| {
            let x = ui.interact(r, ui.scope_id().with(t), Sense::click());
            let c = if gold { GOLD } else { Color32::from_rgb(38, 50, 66) };
            let c = if x.hovered() { c.lerp_to_gamma(Color32::WHITE, 0.16) } else { c };
            ui.painter().rect_filled(r.translate(vec2(0.0, 3.0)), CornerRadius::same(9), Color32::from_black_alpha(110));
            ui.painter().rect_filled(r, CornerRadius::same(9), c);
            let ink = if gold { Color32::from_rgb(26, 20, 8) } else { INK };
            ui.painter().text(r.left_center() + vec2(22.0, if sub.is_empty() { 0.0 } else { -9.0 }), Align2::LEFT_CENTER, t, FontId::new(if gold { 25.0 } else { 17.0 }, crate::ui::bold()), ink);
            if !sub.is_empty() {
                ui.painter().with_clip_rect(r.shrink2(vec2(8.0, 0.0))).text(r.left_center() + vec2(22.0, 15.0), Align2::LEFT_CENTER, sub, FontId::proportional(12.0), ink.gamma_multiply(0.8));
            }
            x.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, true, t));
            x.clicked()
        };
        let row = |k: f32, h: f32| Rect::from_min_size(pos2(body.left(), foot - k), vec2(330.0, h));
        match self.saves.first().cloned() {
            Some(s) => {
                if big(ui, row(148.0, 78.0), "Carry on", &match s.about.split(", ").next() {
                    Some(when) if !when.is_empty() => format!("{}, {when}", s.name),
                    _ => s.name.clone(),
                }, true) {
                    self.go.push(Go::Play(vec!["--load".into(), s.path.display().to_string()]));
                }
                if big(ui, row(56.0, 54.0), "Play", "To the title screen", false) {
                    self.go.push(Go::Play(vec![]));
                }
            }
            None => {
                if big(ui, row(78.0, 74.0), "Play", "Start your first city", true) {
                    self.go.push(Go::Play(vec![]));
                }
            }
        }
        // News on the right.
        let r = Rect::from_min_max(pos2(body.left() + 470.0, body.top()), body.max);
        let mut u = ui.new_child(UiBuilder::new().max_rect(r));
        crate::ui::card().inner_margin(14).show(&mut u, |ui| {
            ui.set_width(r.width() - 28.0);
            ui.label(RichText::new("What's new").size(17.0).strong().color(GOLD));
            ui.label(dim(format!("Version {}", brand::VERSION)).small());
            ui.separator();
            ScrollArea::vertical().max_height(r.height() - 96.0).min_scrolled_height(r.height() - 96.0).auto_shrink([false, false]).show(ui, |ui| {
                for n in brand::news() {
                    ui.label(RichText::new(&n.title).strong());
                    ui.add(egui::Label::new(RichText::new(&n.text).size(12.5).color(Color32::from_rgb(196, 206, 218))).wrap());
                    ui.add_space(7.0);
                }
            });
        });
    }

    fn saves(&mut self, ui: &mut Ui) {
        ui.horizontal(|ui| {
            ui.heading("Saved cities");
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if ui.button("Open the folder").on_hover_text("Copy cities from here to keep them safe").clicked() {
                    self.go.push(Go::Show(self.files.root.join("Saves")));
                }
                if ui.button("Pictures").clicked() {
                    self.go.push(Go::Show(self.files.root.join("Pictures")));
                }
            });
        });
        ui.separator();
        if self.saves.is_empty() {
            ui.label(self.files.trouble().map_or(dim("No cities have been saved yet."), RichText::new));
        }
        if let Some(t) = &self.trouble {
            ui.label(RichText::new(t).color(crate::ui::BAD));
        }
        ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
            for s in self.saves.clone() {
                ui.horizontal(|ui| {
                    ui.vertical(|ui| {
                        ui.set_width(ui.available_width() - 170.0);
                        ui.label(RichText::new(&s.name).size(16.0).strong());
                        ui.label(dim(if s.about.is_empty() { crate::ui::ago(s.when) } else { format!("{}. {}", s.about, crate::ui::ago(s.when)) }).small());
                    });
                    if ui.button("Play").clicked() {
                        self.go.push(Go::Play(vec!["--load".into(), s.path.display().to_string()]));
                    }
                    if ui.button("Delete").clicked() {
                        self.delete = Some(s);
                    }
                });
                ui.separator();
            }
        });
    }
    fn ask_delete(&mut self, ctx: &Context) {
        let Some(s) = self.delete.clone() else { return };
        let r = egui::Modal::new(egui::Id::unique("delete")).show(ctx, |ui| {
            ui.set_width(330.0);
            ui.label(format!("Delete the saved city \"{}\"? This cannot be undone.", s.name));
            ui.horizontal(|ui| {
                if ui.button("Delete").clicked() {
                    self.trouble = self.files.delete_save(&s).err();
                    self.delete = None;
                    self.saves = self.files.saves();
                }
                if ui.button("Go back").clicked() {
                    self.delete = None;
                }
            });
        });
        if r.should_close() {
            self.delete = None;
        }
    }

    fn settings(&mut self, ui: &mut Ui) {
        let before = self.set.clone();
        ui.heading("Settings");
        ui.label(dim("Keys, mouse and the rest are under Settings in the game.").small());
        ui.separator();
        ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
            header(ui, "Picture");
            if let Some((name, own)) = self.card.clone() {
                let best = if own { Preset::Look } else { Preset::Feel };
                ui.horizontal(|ui| {
                    ui.label(dim(format!("Graphics: {name}")).small());
                    if self.set.preset != best && ui.small_button(format!("Use {} for this computer", best.name())).clicked() {
                        self.set.preset = best;
                    }
                });
            }
            let s = &mut self.set;
            ui.horizontal(|ui| {
                for p in Preset::ALL {
                    if choice(ui, s.preset == p, p.name()).clicked() {
                        s.preset = p;
                    }
                }
            });
            ui.label(dim(s.preset.text()).small());
            for (v, t, tip) in [
                (&mut s.full_screen, "Full screen", "Off plays in a window. F11 switches in the game."),
                (&mut s.vsync, "Match the screen's refresh rate", "Stops the picture tearing. Costs nothing on most screens."),
                (&mut s.shadows, "Shadows", "A clear gain in speed on a slow computer when off."),
                (&mut s.adapt, "Lower the resolution when the game cannot keep up", "Keeps movement smooth in a busy city."),
            ] {
                ui.checkbox(v, t).on_hover_text(tip);
            }
            ui.horizontal(|ui| {
                ui.label("Most vehicles at once");
                ui.add(Slider::new(&mut s.max_vehicles, 2_000..=20_000).step_by(500.0));
            })
            .response
            .on_hover_text("The largest effect on speed of all. 10,000 suits most laptops; this is an estimate.");
            header(ui, "Sound");
            for (t, v) in [("Music", &mut s.music), ("Effects", &mut s.effects), ("City", &mut s.city_sound)] {
                ui.horizontal(|ui| {
                    ui.add_sized([60.0, 18.0], egui::Label::new(t));
                    ui.add(Slider::new(v, 0.0..=1.0).custom_formatter(|v, _| format!("{:.0} %", v * 100.0)));
                });
            }
            header(ui, "Reading and seeing");
            ui.horizontal(|ui| {
                ui.label("Text size in the game");
                for (t, v) in [("Small", 0.85), ("Normal", 1.0), ("Large", 1.25), ("Very large", 1.5)] {
                    if choice(ui, (s.text_size - v).abs() < 0.01, t).clicked() {
                        s.text_size = v;
                    }
                }
            });
            ui.horizontal(|ui| {
                ui.label("Overlay colours");
                egui::ComboBox::from_id_salt("palette").width(270.0).selected_text(s.palette.name()).show_ui(ui, |ui| {
                    for p in Palette::ALL {
                        ui.selectable_value(&mut s.palette, p, p.name());
                    }
                });
            });
            ui.checkbox(&mut s.strong_contrast, "Strong contrast");
            ui.checkbox(&mut s.calm, "Less movement");
            header(ui, "Launcher");
            ui.checkbox(&mut s.skip_launcher, "Go straight to the game next time").on_hover_text("The Start menu keeps a shortcut that opens the launcher.");
            ui.checkbox(&mut s.launcher_returns, "Come back here after playing");
        });
        if self.set != before {
            self.set.save(&self.files.root);
        }
    }
}

fn help(ui: &mut Ui) {
    ui.heading("Help");
    ui.separator();
    ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
        for (q, a) in [
            ("How do I start?", "Choose Play, then New city. A tutorial offers itself in your first city and takes about fifteen minutes. How to play, in the menu, explains the rest."),
            ("The game is slow", "Under Settings, choose Feel first, turn shadows off and lower the most vehicles at once. The number of vehicles matters most."),
            ("The picture is wrong, or the game does not open", "Update the graphics driver, then restart the computer. If that does not help, use Safe mode: a shortcut in the Start menu, or the file Safe mode.cmd in the portable copy."),
            ("Where are my cities?", "Under Saved cities, choose Open the folder. Copy the files to keep them safe or to move them to another computer."),
            ("Can I use my own music?", "Yes. In the game, open Music and choose a folder. The game's own soundtrack is one click away."),
            ("Windows warned me about the game", "The game has no paid certificate, so Windows does not know who made it. Choose More info, then Run anyway."),
            ("Does the game use the internet?", "No. It sends nothing and needs no account."),
        ] {
            ui.label(RichText::new(q).strong().color(GOLD));
            ui.label(a);
            ui.add_space(6.0);
        }
    });
}
pub fn credits(ui: &mut Ui) {
    ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
        ui.vertical_centered(|ui| {
            let logo = picture(ui.ctx(), Art::Logo);
            ui.add(egui::Image::new((logo.id(), vec2(300.0, 300.0 * logo.resolution_vec2().y / logo.resolution_vec2().x))));
            for (h, l) in brand::CREDITS {
                ui.add_space(14.0);
                if !h.is_empty() {
                    ui.label(RichText::new(*h).color(GOLD).strong());
                }
                for t in *l {
                    ui.label(RichText::new(*t).size(if h.is_empty() { 12.0 } else { 15.0 }).color(if h.is_empty() { DIM } else { INK }));
                }
            }
            ui.add_space(20.0);
        });
    });
}

struct Pane {
    window: Arc<Window>,
    surface: Surface<'static>,
    config: SurfaceConfiguration,
    device: Device,
    queue: Queue,
    ctx: Context,
    input: egui_winit::State,
    paint: egui_wgpu::Renderer,
}
struct Frame {
    l: Launcher,
    pane: Option<Pane>,
    game: Option<Child>,
    /// Nothing could be drawn, so the game is started without a launcher.
    plain: bool,
    next: Instant,
}
impl Pane {
    fn new(el: &ActiveEventLoop, l: &mut Launcher) -> Result<Self, String> {
        let (px, n) = icon();
        // Smaller where the screen is, so that no edge is out of reach.
        let fit = el.primary_monitor().map_or(1.0, |m| (m.size().width as f64 * 0.96 / m.scale_factor() / SIZE[0] as f64).min(m.size().height as f64 * 0.9 / m.scale_factor() / SIZE[1] as f64).clamp(0.4, 1.0));
        let side = [SIZE[0] as f64 * fit, SIZE[1] as f64 * fit];
        let size = winit::dpi::LogicalSize::new(side[0], side[1]);
        let mut at = Window::default_attributes().with_title(NAME).with_inner_size(size).with_resizable(false).with_decorations(false).with_visible(false).with_window_icon(Icon::from_rgba(px, n, n).ok());
        if let Some(m) = el.primary_monitor() {
            let (s, k) = (m.size(), m.scale_factor());
            let p = m.position();
            at = at.with_position(winit::dpi::PhysicalPosition::new(p.x + ((s.width as f64 - side[0] * k) / 2.0) as i32, p.y + ((s.height as f64 - side[1] * k) / 2.0) as i32));
        }
        let window = Arc::new(el.create_window(at).map_err(|e| e.to_string())?);
        let d = open_device(&window, true, false)?;
        let i = d.adapter.get_info();
        l.suit(i.name, i.device_type == DeviceType::DiscreteGpu);
        let ctx = Context::default();
        let side = d.device.limits().max_texture_dimension_2d as usize;
        let input = egui_winit::State::new(ctx.clone(), egui::ViewportId::ROOT, &window, Some(window.scale_factor() as f32), None, Some(side));
        let paint = egui_wgpu::Renderer::new(&d.device, d.config.format, Default::default());
        Ok(Self { window, surface: d.surface, config: d.config, device: d.device, queue: d.queue, ctx, input, paint })
    }
    fn draw(&mut self, l: &mut Launcher) {
        let raw = self.input.take_egui_input(&self.window);
        let mut full = self.ctx.run_ui(raw, |ui| l.ui(&ui.ctx().clone()));
        self.input.handle_platform_output(&self.window, std::mem::take(&mut full.platform_output));
        for (id, all) in full.textures_delta.set.drain() {
            for d in &all {
                self.paint.update_texture(&self.device, &self.queue, id, d);
            }
        }
        let frame = match self.surface.get_current_texture() {
            CurrentSurfaceTexture::Success(t) => t,
            CurrentSurfaceTexture::Suboptimal(t) => {
                drop(t);
                return self.surface.configure(&self.device, &self.config);
            }
            CurrentSurfaceTexture::Outdated | CurrentSurfaceTexture::Lost => return self.surface.configure(&self.device, &self.config),
            _ => return,
        };
        let view = frame.texture.create_view(&Default::default());
        let jobs = self.ctx.tessellate(full.shapes, full.pixels_per_point);
        let desc = egui_wgpu::ScreenDescriptor { size_in_pixels: [self.config.width, self.config.height], pixels_per_point: full.pixels_per_point };
        let mut enc = self.device.create_command_encoder(&Default::default());
        let mut extra = self.paint.update_buffers(&self.device, &self.queue, &mut enc, &jobs, &desc);
        {
            let pass = enc.begin_render_pass(&RenderPassDescriptor {
                label: Some("launcher"),
                color_attachments: &[Some(RenderPassColorAttachment { view: &view, resolve_target: None, depth_slice: None, ops: Operations { load: LoadOp::Clear(Color::BLACK), store: StoreOp::Store } })],
                ..Default::default()
            });
            self.paint.render(&mut pass.forget_lifetime(), &jobs, &desc);
        }
        extra.push(enc.finish());
        self.queue.submit(extra);
        self.queue.present(frame);
        for id in &full.textures_delta.free {
            self.paint.free_texture(id);
        }
    }
}

/// Opens a folder in the computer's own file window.
pub fn show_folder(p: &std::path::Path) {
    let with = if cfg!(windows) { "explorer" } else { "xdg-open" };
    let _ = std::process::Command::new(with).arg(p).spawn();
}
fn start_game(args: &[String]) -> std::io::Result<Child> {
    std::process::Command::new(std::env::current_exe()?).arg("--play").args(args).spawn()
}

impl ApplicationHandler for Frame {
    fn resumed(&mut self, el: &ActiveEventLoop) {
        if self.pane.is_none() {
            match Pane::new(el, &mut self.l) {
                Ok(p) => {
                    p.window.set_visible(true);
                    p.window.request_redraw();
                    self.pane = Some(p);
                }
                Err(_) => {
                    // The game itself says what is wrong, in full.
                    self.plain = true;
                    el.exit();
                }
            }
        }
    }
    fn window_event(&mut self, el: &ActiveEventLoop, _: WindowId, ev: WindowEvent) {
        let Some(p) = &mut self.pane else { return };
        match &ev {
            WindowEvent::RedrawRequested => {
                if self.game.is_some() {
                    return;
                }
                p.draw(&mut self.l);
                for g in std::mem::take(&mut self.l.go) {
                    match g {
                        Go::Play(a) => match start_game(&a) {
                            Ok(c) => {
                                self.l.fault = false;
                                self.game = Some(c);
                                p.window.set_visible(false);
                            }
                            Err(_) => self.l.fault = true,
                        },
                        Go::Show(f) => show_folder(&f),
                        Go::Drag => {
                            let _ = p.window.drag_window();
                        }
                        Go::Minimise => p.window.set_minimized(true),
                        Go::Close => el.exit(),
                    }
                }
                return;
            }
            WindowEvent::CloseRequested => return el.exit(),
            WindowEvent::Resized(s) => {
                (p.config.width, p.config.height) = (s.width.max(1), s.height.max(1));
                p.surface.configure(&p.device, &p.config);
            }
            _ => {}
        }
        if p.input.on_window_event(&p.window, &ev).repaint {
            p.window.request_redraw();
        }
    }
    fn about_to_wait(&mut self, el: &ActiveEventLoop) {
        let now = Instant::now();
        if let Some(c) = &mut self.game {
            // The launcher waits out of sight while the game runs.
            if let Ok(Some(end)) = c.try_wait() {
                self.game = None;
                self.l.fault = !end.success();
                self.l.refresh();
                if self.l.fault || self.l.set.launcher_returns {
                    if let Some(p) = &self.pane {
                        p.window.set_visible(true);
                        p.window.focus_window();
                        p.window.request_redraw();
                    }
                } else {
                    return el.exit();
                }
            }
            return el.set_control_flow(ControlFlow::WaitUntil(now + Duration::from_millis(300)));
        }
        // Thirty pictures a second are plenty for a slow fade.
        if now >= self.next {
            self.next = now + Duration::from_millis(33);
            if let Some(p) = &self.pane {
                p.window.request_redraw();
            }
        }
        el.set_control_flow(ControlFlow::WaitUntil(self.next));
    }
}

/// Opens the launcher. False when the game should be started at once instead.
pub fn run() -> bool {
    let Ok(el) = EventLoop::new() else { return false };
    let mut f = Frame { l: Launcher::new(Files::find()), pane: None, game: None, plain: false, next: Instant::now() };
    if el.run_app(&mut f).is_err() {
        f.plain = true;
    }
    if f.plain {
        drop(f);
        // Only one event loop may exist in a program, so the game gets a program of its own.
        let _ = start_game(&[]);
    }
    true
}
