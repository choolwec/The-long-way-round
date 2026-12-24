//! The game as the player meets it: camera, tools, windows and the picture for each frame.
//! Knows nothing of the operating system's window, so it can also be driven by tests.
use crate::files::{AUTOMATIC, Files, KEPT, RESCUED};
use crate::overlay::{self, Overlay};
use crate::settings::{Act, Settings};
use crate::tools::*;
use crate::ui;
use crate::worker::Shared;
use egui::{Context, FullOutput, Key, PointerButton, RawInput};
use lwr_audio::{Audio, Effect, Loop};
use lwr_city::{Difficulty, Game};
use lwr_core::geom::left_of;
use lwr_core::*;
use lwr_render::models::{Inst, Model};
use lwr_render::scene::Pose;
use lwr_render::{Camera, Renderer, Scene, View, camera};
use lwr_traffic::{TRACK_NONE, Task};
use lwr_world::LinkIx;
use std::sync::atomic::Ordering::Relaxed;
use std::sync::mpsc::{Receiver, TryRecvError, channel};
use std::sync::Arc;
use std::time::Instant;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub enum Pick {
    #[default]
    None,
    Vehicle(VehId),
    Road(SegId),
    Junction(NodeId),
    Building(BuildingId),
    Stop(StopId),
    Area(Vec2),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Screen {
    Title,
    /// The months before the player arrives are being played through.
    Settling,
    Play,
}
/// Things only the window can do.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ask {
    Quit,
    Picture,
}
/// The view the title begins with, coming in over the town.
fn opening() -> Rig {
    Rig { goal: Camera { target: vec3(150.0, -50.0, 0.0), yaw: 0.5, pitch: 0.5, distance: 700.0 }, now: Camera { distance: 1200.0, ..Default::default() }, height: None }
}
pub struct Toast {
    pub text: String,
    pub bad: bool,
    pub at: Instant,
    pub place: Option<Vec2>,
}

/// Camera that glides to where it has been told to go.
pub struct Rig {
    pub goal: Camera,
    pub now: Camera,
    /// Height looked at, while a vehicle is followed; otherwise the ground.
    pub height: Option<f32>,
}
/// The camera behind a vehicle that is being followed.
struct Chase {
    id: VehId,
    look: Vec3,
    /// Way the camera faces, a little behind the vehicle's own turns.
    head: f32,
    /// How far the player has looked round, and seconds since.
    round: f32,
    idle: f32,
    time: f32,
    /// What the camera was told last, and where it was before.
    set: Camera,
    was: Camera,
}
impl Rig {
    /// Nearest it may come.
    fn least(&self) -> f32 {
        if self.height.is_some() { 6.0 } else { 16.0 }
    }
    pub fn go(&mut self, p: Vec2, distance: Option<f32>) {
        self.goal.target = p.extend(self.goal.target.z);
        if let Some(d) = distance {
            self.goal.distance = d;
        }
    }
    fn glide(&mut self, dt: f32, calm: bool, rate: f32, land: impl Fn(Vec2) -> f32) {
        let least = self.least();
        let g = &mut self.goal;
        let half = lwr_world::terrain::HALF - 50.0;
        g.target = g.target.truncate().clamp(Vec2::splat(-half), Vec2::splat(half)).extend(0.0);
        g.target.z = self.height.unwrap_or_else(|| land(g.target.truncate()).max(0.0));
        g.pitch = g.pitch.clamp(0.08, 1.553);
        g.distance = g.distance.clamp(least, 4200.0);
        let k = if calm { 1.0 } else { 1.0 - (-dt * rate).exp() };
        let n = &mut self.now;
        n.target = n.target.lerp(g.target, k);
        n.yaw += (g.yaw - n.yaw) * k;
        n.pitch += (g.pitch - n.pitch) * k;
        n.distance += (g.distance - n.distance) * k;
        // Never under the ground.
        let e = n.eye();
        let low = land(e.truncate()).max(0.0) + if self.height.is_some() { 1.6 } else { 2.5 };
        if e.z < low {
            n.target.z += low - e.z;
        }
    }
}

/// Work done on another thread that ends in a game.
type Coming = Receiver<Result<Box<Game>, String>>;

pub struct App {
    pub shared: Arc<Shared>,
    pub audio: Audio,
    pub set: Settings,
    pub profile: crate::profile::Profile,
    profile_at: f32,
    pub files: Files,
    pub screen: Screen,
    pub cam: Rig,
    pub bench: Option<Bench>,
    pub pick: Pick,
    pub overlay: Overlay,
    pub open: ui::Open,
    pub tutor: ui::Tutor,
    pub toasts: Vec<Toast>,
    pub asks: Vec<Ask>,
    pub hidden: bool,
    /// Seconds into the opening pictures, while they run.
    pub intro: Option<f32>,
    pub follow: bool,
    chase: Option<Chase>,
    pub show_day: bool,
    pub show_same: bool,
    pub show_users: bool,
    /// 0 paused, then 1, 2 or 4 times normal.
    pub speed: u32,
    pub last_speed: u32,
    pub coming: Option<Coming>,
    pub coming_text: String,
    pub city_name: String,
    /// An automatic save still being written.
    saving: Option<Receiver<Result<std::path::PathBuf, String>>>,
    pub hover: Option<Vec3>,
    pub view: View,
    pub scene: Scene,
    pub fps: f32,
    pub counts: (u64, u32),
    /// Lets tests run without real time passing.
    pub fixed_dt: Option<f32>,
    /// Holds the hour and the weather still, for measuring.
    pub sky: Option<(f32, Weather)>,
    pub frames: u64,
    started: Instant,
    last: Instant,
    known: (u64, u64),
    /// This frame has already waited long for the city.
    late: bool,
    coloured: Option<(Overlay, u64, Instant)>,
    heard: u32,
    sound_due: Instant,
    pub play_time: f32,
    pub saved_at: f32,
    pub works: Vec<(Ghost, Instant)>,
    choices: Option<(VehId, Instant, Vec<lwr_city::inspect::Option_>)>,
    pub sheet: ui::SheetCache,
    pub guide: ui::Guide,
    /// Take the present city away once this frame is over.
    pub leave: bool,
    /// Set once the window should close.
    pub quit: bool,
    /// The window is out of sight, so the city waits.
    pub away: bool,
    /// A city that has never been saved.
    fresh: bool,
    /// The end of the term or short game has been told.
    ended: bool,
    /// The player's picture settings while safe mode stands in for them.
    usual: Option<Settings>,
}

impl App {
    pub fn new(files: Files, audio: Audio) -> Self {
        let set = Settings::load(&files.root);
        let profile = crate::profile::Profile::load(&files.root);
        let a = Self {
            shared: Shared::start(),
            audio,
            files,
            screen: Screen::Title,
            cam: opening(),
            bench: None,
            pick: Pick::None,
            overlay: Overlay::Off,
            open: Default::default(),
            tutor: Default::default(),
            toasts: vec![],
            asks: vec![],
            hidden: false,
            intro: None,
            follow: false,
            chase: None,
            show_day: false,
            show_same: false,
            show_users: false,
            speed: 1,
            last_speed: 1,
            coming: None,
            coming_text: String::new(),
            city_name: "My city".into(),
            saving: None,
            hover: None,
            view: Default::default(),
            scene: Default::default(),
            fps: 60.0,
            counts: (0, 0),
            fixed_dt: None,
            sky: None,
            frames: 0,
            started: Instant::now(),
            last: Instant::now(),
            known: (0, 0),
            late: false,
            coloured: None,
            heard: 0,
            sound_due: Instant::now(),
            play_time: 0.0,
            saved_at: 0.0,
            works: vec![],
            choices: None,
            sheet: Default::default(),
            guide: Default::default(),
            leave: false,
            quit: false,
            away: false,
            fresh: false,
            ended: false,
            usual: None,
            set,
            profile,
            profile_at: 0.0,
        };
        a.tell_audio();
        a
    }
    /// The player's own folder if there is one, otherwise the game's soundtrack.
    pub fn start_music(&self) {
        if let Some(f) = self.set.music_folder.clone().filter(|f| f.is_dir()) {
            self.audio.folder(f);
            self.audio.play(0);
        } else if self.set.soundtrack && let Some(f) = Files::soundtrack() {
            self.audio.folder(f);
            self.audio.play(0);
        }
    }
    /// A city to look at behind the title.
    pub fn open_title(&mut self) {
        self.screen = Screen::Title;
        // Not from wherever the last city was left, which may have been against a wall.
        self.cam = opening();
        let (to, from) = channel();
        std::thread::Builder::new()
            .stack_size(16 << 20)
            .spawn(move || {
                // A town that is already busy. Should its format ever be out of date, a fresh one will do.
                let g = Game::load(include_bytes!("../assets/title.lwr")).unwrap_or_else(|_| Game::new(3, Difficulty::presets()[0].clone(), Tuning::default()));
                let _ = to.send(Ok(Box::new(g)));
            })
            .expect("thread");
        self.coming = Some(from);
        self.coming_text = "Preparing the city".into();
    }
    pub fn tell_audio(&self) {
        self.audio.effects_volume(self.set.effects);
        self.audio.music_volume(self.set.music);
        self.audio.shuffle(self.set.shuffle);
        self.audio.repeat([lwr_audio::music::Repeat::Off, lwr_audio::music::Repeat::All, lwr_audio::music::Repeat::One][self.set.repeat.min(2) as usize]);
    }
    /// Starts with the simplest picture, for this time only.
    pub fn safe_mode(&mut self) {
        self.usual = Some(self.set.clone());
        self.set.safe();
    }
    pub fn save_settings(&self) {
        let mut s = self.set.clone();
        if let Some(u) = &self.usual {
            let mut stand_in = u.clone();
            stand_in.safe();
            // What the player has changed since is meant; the rest goes back.
            if s.preset == stand_in.preset { s.preset = u.preset }
            if s.detailed == stand_in.detailed { s.detailed = u.detailed }
            if s.adapt == stand_in.adapt { s.adapt = u.adapt }
            if s.shadows == stand_in.shadows { s.shadows = u.shadows }
            if s.full_screen == stand_in.full_screen { s.full_screen = u.full_screen }
            if s.vsync == stand_in.vsync { s.vsync = u.vsync }
            if s.max_vehicles == stand_in.max_vehicles { s.max_vehicles = u.max_vehicles }
        }
        s.save(&self.files.root);
    }

    // ------------------------------------------------------------------ games coming and going
    pub fn start_game(&mut self, seed: u64, d: Difficulty, way: lwr_city::Way, text: &str) {
        self.profile.cities += 1;
        self.fresh = true;
        let (to, from) = channel();
        let roads = self.files.roads();
        let tuning = Tuning { max_vehicles: self.set.max_vehicles, ..Default::default() };
        std::thread::Builder::new()
            .stack_size(16 << 20)
            .spawn(move || {
                let mut g = Game::new_way(seed, d, tuning, way);
                roads.into_iter().for_each(|r| {
                    g.world.net.lib.add(r);
                });
                let _ = to.send(Ok(Box::new(g)));
            })
            .expect("thread");
        self.coming = Some(from);
        self.coming_text = text.into();
    }
    pub fn load_game(&mut self, path: std::path::PathBuf) {
        self.fresh = false;
        let name = path.file_stem().unwrap_or_default().to_string_lossy().into_owned();
        let (to, from) = channel();
        let roads = self.files.roads();
        self.city_name = path.file_stem().map(|s| crate::files::city_of(&s.to_string_lossy())).unwrap_or_default();
        std::thread::Builder::new()
            .stack_size(16 << 20)
            .spawn(move || {
                let r = std::fs::read(&path).map_err(|e| crate::files::plain(&e)).and_then(|b| Game::load(&b)).map_err(|e| format!("\"{name}\" could not be opened. {e} Your other cities are under Saved cities.")).map(|mut g| {
                    roads.into_iter().for_each(|r| {
                        g.world.net.lib.add(r);
                    });
                    Box::new(g)
                });
                let _ = to.send(r);
            })
            .expect("thread");
        self.coming = Some(from);
        self.coming_text = "Opening the saved city".into();
    }
    pub fn save_game(&mut self, g: &Game, name: &str, quiet: bool) {
        let about = format!("{}\n{}", Files::about(g), Files::stamp(g));
        self.fresh = false;
        match g.save() {
            Ok(b) => {
                let files = self.files.clone();
                let name = name.to_string();
                self.saved_at = self.play_time;
                if quiet {
                    let (to, from) = channel();
                    std::thread::spawn(move || to.send(files.write_save(&name, &about, &b)));
                    self.saving = Some(from);
                } else {
                    match files.write_save(&name, &about, &b) {
                        Ok(p) => self.toast(format!("Saved as {}.", p.file_stem().unwrap_or_default().to_string_lossy()), false),
                        Err(e) => self.toast(e, true),
                    }
                }
            }
            Err(e) => self.toast(e, true),
        }
    }
    /// Last things before the window goes: the city is kept as an automatic save.
    /// When that fails, the player is asked first; false means stay open.
    pub fn close(&mut self) -> bool {
        if self.screen == Screen::Play && !self.open.lose && !self.keep(if self.set.autosave > 0 { AUTOMATIC } else { KEPT }) {
            self.quit = false;
            self.open.menu = false;
            self.open.confirm = Some(ui::Confirm::Lose);
            return false;
        }
        self.save_settings();
        self.profile.save(&self.files.root);
        self.shared.stop();
        true
    }
    /// Saves what can be saved after a fault.
    pub fn rescue(&mut self) -> bool {
        self.screen == Screen::Play && self.keep(RESCUED)
    }
    pub(crate) fn keep(&mut self, tail: &str) -> bool {
        let shared = self.shared.clone();
        let g = shared.lock();
        let Some(g) = g.as_ref() else { return false };
        let name = format!("{}{tail}", self.city_name);
        g.save().is_ok_and(|b| self.files.write_save(&name, &format!("{}\n{}", Files::about(g), Files::stamp(g)), &b).is_ok())
    }
    fn arrive(&mut self) {
        if let Some(Err(e)) = self.saving.as_ref().and_then(|c| c.try_recv().ok()) {
            self.toast(format!("The automatic save failed. {e}"), true);
        }
        let Some(c) = &self.coming else { return };
        let r = match c.try_recv() {
            Ok(r) => r,
            Err(TryRecvError::Empty) => return,
            Err(TryRecvError::Disconnected) => Err("This saved city is damaged and cannot be opened.".into()),
        };
        self.coming = None;
        match r {
            Ok(mut g) => {
                // A quick load can finish before the old city is cleared; the new one must not go with it.
                self.leave = false;
                g.tuning.max_vehicles = self.set.max_vehicles;
                self.bench = Some(Bench::new(&g));
                self.pick = Pick::None;
                self.known = (0, 0);
                self.coloured = None;
                self.works.clear();
                self.sheet = Default::default();
                self.heard = g.inbox.first().map_or(0, |n| n.id);
                self.play_time = 0.0;
                self.saved_at = 0.0;
                self.speed = 1;
                self.ended = g.over();
                self.read_designs();
                self.shared.put(*g);
            }
            Err(e) => {
                self.toast(e, true);
                if self.screen == Screen::Settling {
                    self.screen = Screen::Title;
                }
            }
        }
    }
    pub(crate) fn read_designs(&mut self) {
        if !self.open.designs_read {
            self.open.designs_read = true;
            self.open.designs = self.files.designs().into_iter().map(Arc::new).collect();
        }
    }
    /// A question is on show, and must be answered before anything else happens.
    pub fn asking(&self) -> bool {
        self.open.menu || self.open.confirm.is_some() || self.open.new_design.is_some() || self.open.rebind.is_some() || self.open.ending
    }
    pub fn toast(&mut self, text: impl Into<String>, bad: bool) {
        let text = text.into();
        if text.is_empty() {
            return;
        }
        self.audio.effect(if bad { Effect::Refuse } else { Effect::Click });
        self.show_toast(Toast { text, bad, at: Instant::now(), place: None });
    }
    pub(crate) fn show_toast(&mut self, t: Toast) {
        // The same words again only stay longer.
        self.toasts.retain(|o| !t.bad || o.text != t.text);
        self.toasts.push(t);
        if self.toasts.len() > 5 {
            self.toasts.remove(0);
        }
    }

    /// The city stands still while its window is minimised.
    pub fn set_away(&mut self, away: bool) {
        if self.away != away {
            self.away = away;
            if away {
                self.shared.speed.store(0, Relaxed);
            }
        }
    }

    // ------------------------------------------------------------------ work on the network
    pub fn do_op(&mut self, g: &mut Game, op: &Op) -> bool {
        let tuning = g.tuning.clone();
        let mut made = vec![];
        let gone = if let Op::Remove(s) = op { ghosts(&g.world.net, &g.world.terrain, s) } else { vec![] };
        let r = g.build(&op.name(), |net, t| {
            let b = op.apply(net, t, &tuning)?;
            made = ghosts(net, t, &b.segs);
            Ok(b)
        });
        match r {
            Ok(q) => {
                let now = Instant::now();
                self.audio.effect(if matches!(op, Op::Remove(_)) { Effect::Demolish } else { Effect::Place });
                self.works.extend(made.into_iter().chain(gone).map(|x| (x, now)));
                let mut t = if q.total() > Money::ZERO { format!("{}: {}", op.name(), text::money(q.total())) } else { op.name() };
                if !q.taken.is_empty() {
                    t += &format!(", {} of older road replaced", text::distance(q.taken.iter().map(|t| t.curve.length()).sum()));
                }
                if q.buildings > 0 {
                    t += &format!(", {} cleared", text::plural(q.buildings, "building", "buildings"));
                }
                self.show_toast(Toast { text: t, bad: false, at: now, place: None });
                for n in q.notes {
                    self.show_toast(Toast { text: n, bad: false, at: now, place: None });
                }
                true
            }
            Err(e) => {
                self.toast(e, true);
                false
            }
        }
    }
    /// A change to settings of roads or junctions that costs nothing.
    pub fn adjust(&mut self, g: &mut Game, what: &str, f: impl FnOnce(&mut lwr_world::Network) -> Result<(), String>) -> bool {
        match g.build(what, |net, _| f(net).map(|_| Default::default())) {
            Ok(_) => {
                self.audio.effect(Effect::Stamp);
                true
            }
            Err(e) => {
                self.toast(e, true);
                false
            }
        }
    }
    pub fn undo(&mut self, g: &mut Game, redo: bool) {
        if self.bench.as_ref().is_some_and(|b| b.tool == Tool::Buses) {
            // Not the last road, which is what the player would lose without a word.
            if redo || !self.unclick_bus(g) {
                self.toast("Bus lines are changed in this panel. To take back road work, put the bus tool down first.", true);
            }
            return;
        }
        let r = if redo { g.redo() } else { g.undo() };
        match r {
            Some(Ok(w)) => {
                self.audio.effect(Effect::Undo);
                self.show_toast(Toast { text: format!("{}: {w}", if redo { "Done again" } else { "Undone" }), bad: false, at: Instant::now(), place: None });
            }
            Some(Err(e)) => self.toast(e, true),
            None => self.toast(if redo { "There is nothing to do again." } else { "There is nothing to undo." }, true),
        }
    }

    // ------------------------------------------------------------------ one frame
    pub fn pressed(&self, ctx: &Context, a: Act) -> bool {
        let b = self.set.key(a);
        !self.asking() && !ctx.text_edit_focused() && ctx.input(|i| i.key_pressed(b.key) && i.modifiers.command == b.ctrl)
    }
    fn held(&self, ctx: &Context, a: Act) -> bool {
        let b = self.set.key(a);
        !self.asking() && !ctx.text_edit_focused() && ctx.input(|i| i.key_down(b.key) && i.modifiers.command == b.ctrl)
    }

    /// Runs the interface and gathers the picture. The caller then draws `view` and `scene` and the interface on top.
    pub fn frame(&mut self, ctx: &Context, mut raw: RawInput, r: &mut Renderer) -> FullOutput {
        if self.screen == Screen::Play && !ctx.text_edit_focused() {
            // Tab would walk through the buttons unseen, and Space would then press one.
            raw.events.retain(|e| !matches!(e, egui::Event::Key { key: Key::Tab, .. }));
        }
        let dt = self.fixed_dt.unwrap_or_else(|| self.last.elapsed().as_secs_f32()).clamp(1e-4, 0.25);
        self.last = Instant::now();
        self.fps += (1.0 / dt - self.fps) * 0.05;
        self.frames += 1;
        self.arrive();
        let shared = self.shared.clone();
        let asked = Instant::now();
        let mut guard = shared.lock();
        // Never twice in a row, so that the picture of the town is at most one frame behind.
        self.late = !self.late && asked.elapsed().as_secs_f32() > 0.012;
        let mut game = guard.as_mut();
        if let Some(g) = &mut game {
            g.focus = Some(self.cam.now.target.truncate());
        }
        ui::theme(ctx, &self.set, ui::ROOM);
        let mut once = false;
        let full = ctx.run_ui(raw, |ui| {
            // A second pass only lays things out again.
            if once {
                return;
            }
            once = true;
            let ctx = ui.ctx().clone();
            if let Some(g) = game.as_deref_mut().filter(|_| self.screen == Screen::Play) {
                self.world_input(&ctx, g, r, dt);
            }
            self.interface(&ctx, game.as_deref_mut());
        });
        if let Some(g) = game {
            if self.screen == Screen::Settling && !self.leave && self.coming.is_none() && self.open.load.is_none() && g.lead_done() >= 1.0 {
                self.screen = Screen::Play;
                self.audio.effect(Effect::Good);
                if self.fresh && self.set.autosave > 0 {
                    let n = format!("{}{AUTOMATIC}", self.city_name);
                    self.save_game(g, &n, true);
                }
                if !self.set.tutorial_done {
                    self.tutor.begin();
                }
            }
            if self.screen == Screen::Title {
                self.cam.goal.yaw += dt * if self.set.calm { 0.0 } else { 0.02 };
            }
            if let Some(n) = self.open.replace.take() {
                self.city_name = n.clone();
                self.save_game(g, &n, false);
                self.open.saves_at = None;
            }
            if let Some(p) = &self.open.load && self.screen == Screen::Play {
                // Never over the very file that is about to be opened.
                let name = format!("{}{KEPT}", self.city_name);
                let same = p.file_stem().is_some_and(|s| s.to_string_lossy().eq_ignore_ascii_case(&name));
                let name = if same { format!("{}{AUTOMATIC}", self.city_name) } else { name };
                self.save_game(g, &name, true);
            }
            self.gather(g, r, dt, ctx);
        }
        if let Some(p) = self.open.load.take() {
            self.begin_load(p);
        }
        if let Some(l) = self.open.close_line.take()
            && let Some(g) = guard.as_mut()
        {
            g.traffic.remove_line(l);
            self.open.bus_line = None;
        }
        if std::mem::take(&mut self.leave) {
            *guard = None;
        }
        drop(guard);
        self.shared.speed.store(if self.away { 0 } else if self.screen != Screen::Play { 1 } else if self.asking() { 0 } else { self.speed }, Relaxed);
        if self.shared.failed.swap(false, Relaxed) {
            self.speed = 0;
            self.toast("The traffic simulation hit a fault and was paused. Save under a new name, then carry on.", true);
        }
        self.toasts.retain(|t| t.at.elapsed().as_secs_f32() < if t.bad { 6.0 } else { 4.0 });
        full
    }

    fn world_input(&mut self, ctx: &Context, g: &mut Game, r: &mut Renderer, dt: f32) {
        let rect = ctx.content_rect();
        let aspect = rect.width() / rect.height().max(1.0);
        let over = ctx.egui_wants_pointer_input();
        let pos = ctx.input(|i| i.pointer.latest_pos());
        let shift = ctx.input(|i| i.modifiers.shift);
        let rel = |p: egui::Pos2| vec2((p.x - rect.min.x) / rect.width(), (p.y - rect.min.y) / rect.height());

        // Camera by keys.
        let d = self.cam.goal.distance;
        let yaw = self.cam.goal.yaw;
        let ahead = vec2(-yaw.sin(), yaw.cos());
        let right = -left_of(ahead);
        let speed = (d * 0.9).clamp(35.0, 1800.0) * self.set.pan_speed * dt * if shift { 2.0 } else { 1.0 };
        let mut push = Vec2::ZERO;
        for (a, v) in [(Act::Forward, ahead), (Act::Back, -ahead), (Act::Right, right), (Act::Left, -right)] {
            if self.held(ctx, a) {
                push += v;
            }
        }
        for (k, v) in [(Key::ArrowUp, ahead), (Key::ArrowDown, -ahead), (Key::ArrowRight, right), (Key::ArrowLeft, -right)] {
            if !self.asking() && !ctx.text_edit_focused() && ctx.input(|i| i.key_down(k)) {
                push += v;
            }
        }
        if self.set.edge_scroll && !self.asking() && let Some(p) = pos.filter(|p| rect.contains(*p)) {
            let m = 4.0;
            if p.x < rect.min.x + m { push -= right }
            if p.x > rect.max.x - m { push += right }
            if p.y < rect.min.y + m { push += ahead }
            if p.y > rect.max.y - m { push -= ahead }
        }
        if push != Vec2::ZERO {
            self.cam.goal.target += (push * speed).extend(0.0);
            self.follow = false;
            self.tutor.did(ui::Did::Moved);
        }
        for (a, y, p) in [(Act::TurnLeft, 1.0, 0.0), (Act::TurnRight, -1.0, 0.0), (Act::TiltUp, 0.0, 1.0), (Act::TiltDown, 0.0, -1.0)] {
            if self.held(ctx, a) {
                self.cam.goal.yaw += y * dt * 1.5;
                self.cam.goal.pitch += p * dt * 0.9;
                self.tutor.did(ui::Did::Turned);
            }
        }
        // By mouse.
        self.hover = pos.filter(|_| !over).and_then(|p| r.pick(&self.cam.now, rel(p), aspect));
        if !over {
            let (scroll, pinch, drag, middle, second) = ctx.input(|i| (i.smooth_scroll_delta(), i.zoom_delta(), i.pointer.delta(), i.pointer.button_down(PointerButton::Middle), i.pointer.button_down(PointerButton::Secondary)));
            // Two fingers on a touchpad arrive as a wheel that also turns sideways. Up and down zooms, sideways turns, and with Shift they tilt.
            let sideways = !shift && scroll.x.abs() > scroll.y.abs() * 1.2;
            if shift && scroll != egui::Vec2::ZERO {
                self.cam.goal.pitch += (scroll.x + scroll.y) * 0.0025;
                self.tutor.did(ui::Did::Turned);
            } else if sideways {
                self.cam.goal.yaw -= scroll.x * 0.004 * if self.set.flip_turn { -1.0 } else { 1.0 };
                self.tutor.did(ui::Did::Turned);
            }
            let wheel = if shift || sideways { 0.0 } else { scroll.y };
            // A pinch comes by itself, or as the wheel with Ctrl held.
            if wheel != 0.0 || pinch != 1.0 {
                let k = (-wheel * 0.0032 * self.set.zoom_speed * if self.set.flip_zoom { -1.0 } else { 1.0 }).exp() / pinch.clamp(0.2, 5.0);
                let was = self.cam.goal.distance;
                self.cam.goal.distance = (was * k).clamp(self.cam.least(), 4200.0);
                if let Some(h) = self.hover.filter(|_| !self.follow) {
                    let t = self.cam.goal.target;
                    self.cam.goal.target = t + (h - t) * (1.0 - self.cam.goal.distance / was);
                }
                self.tutor.did(ui::Did::Zoomed);
            }
            if middle {
                self.cam.goal.yaw -= drag.x * 0.006;
                self.cam.goal.pitch += drag.y * 0.005;
                self.tutor.did(ui::Did::Turned);
            }
            if second && drag != egui::Vec2::ZERO {
                let k = self.cam.goal.distance * 0.82 / rect.height();
                self.cam.goal.target += ((-right * drag.x + ahead * drag.y / self.cam.goal.pitch.sin().max(0.35)) * k).extend(0.0);
                self.follow = false;
                self.tutor.did(ui::Did::Moved);
            }
        }

        // Keys.
        for (t, a) in Tool::ALL {
            if self.pressed(ctx, a) {
                if a == Act::Inspect && (egui::Popup::is_any_open(ctx) || !self.back_out()) {
                    continue;
                }
                self.take_tool(t);
            }
        }
        for (a, o) in [(Act::OverlayFlow, Overlay::Flow), (Act::OverlaySpeed, Overlay::Speed), (Act::OverlayDelay, Overlay::Delay), (Act::OverlayLanes, Overlay::Lanes), (Act::OverlayCity, Overlay::Areas), (Act::OverlayOff, Overlay::Off)] {
            if self.pressed(ctx, a) {
                self.set_overlay(if self.overlay == o { Overlay::Off } else { o });
            }
        }
        if self.pressed(ctx, Act::Pause) {
            self.pause();
            self.tutor.did(ui::Did::Speed);
        }
        for (a, s) in [(Act::Speed1, 1), (Act::Speed2, 2), (Act::Speed3, 4)] {
            if self.pressed(ctx, a) {
                self.speed = s;
                self.last_speed = s;
                self.tutor.did(ui::Did::Speed);
            }
        }
        if self.pressed(ctx, Act::Undo) {
            self.undo(g, false);
        }
        if self.pressed(ctx, Act::Redo) {
            self.undo(g, true);
        }
        for (a, w) in [(Act::Notices, ui::Win::Notices), (Act::Briefs, ui::Win::Briefs), (Act::Money, ui::Win::Budget)] {
            if self.pressed(ctx, a) {
                self.open.flip(w);
            }
        }
        if self.pressed(ctx, Act::Follow) && matches!(self.pick, Pick::Vehicle(_)) {
            self.follow = !self.follow;
            self.tutor.did(ui::Did::Followed);
        }
        if self.pressed(ctx, Act::Hide) {
            self.hidden = !self.hidden;
        }
        if self.pressed(ctx, Act::Picture) {
            self.asks.push(Ask::Picture);
        }
        if self.pressed(ctx, Act::QuickSave) {
            let n = self.city_name.clone();
            self.save_game(g, &n, false);
        }
        self.music_keys(ctx);
        self.views(ctx, g);
        let Some(mut b) = self.bench.take() else { return };
        b.tidy(g);
        for (a, dz) in [(Act::Raise, 3.0), (Act::Lower, -3.0)] {
            if self.pressed(ctx, a) {
                if b.tool == Tool::Move && b.bending.is_none() {
                    if b.dragging.is_some() {
                        b.lift += dz;
                    } else if let Some(n) = self.hover.map(|h| h.truncate()).and_then(|p| b.junction_at(g, p, 16.0).or_else(|| near_node(g, p))) {
                        // Shown with its price first; a click builds it.
                        b.dragging = Some(n);
                        b.by_key = true;
                        b.lift = dz;
                    } else {
                        self.toast("Point at a junction or the end of a road to raise or lower it.", true);
                    }
                } else {
                    b.height = (b.height + dz).clamp(-18.0, 27.0);
                    self.audio.effect(Effect::Click);
                }
            }
        }
        for (a, s) in [(Act::SpinLeft, 1.0f32), (Act::SpinRight, -1.0)] {
            if self.pressed(ctx, a) {
                let step = s * if shift { 3f32 } else { 15.0 }.to_radians();
                b.params.angle += step;
                b.angle += step;
            }
        }
        if self.pressed(ctx, Act::PickRoad) {
            match self.hover.and_then(|h| b.road_at(g, h.truncate())) {
                Some(s) => {
                    let i = g.world.net.seg(s).road;
                    b.pick_road(i);
                    if !matches!(b.tool, Tool::Road | Tool::Change) {
                        b.take(Tool::Road);
                        self.set_pick(Pick::None);
                    }
                    self.note_here(format!("Picked up: {}", g.world.net.lib.get(i).name));
                }
                None => self.toast("Point at a road to pick up its type.", true),
            }
        }
        b.ahead = ahead;
        b.reach = (self.cam.now.distance * 0.014).clamp(2.5, 16.0);
        self.use_tool(ctx, g, &mut b, over, shift);
        self.bench = Some(b);
    }
    /// Escape closes one thing at a time. True when only the tool is left to put down.
    fn back_out(&mut self) -> bool {
        if std::mem::take(&mut self.hidden) {
            return false;
        }
        if self.guide.menu.take().is_some() || std::mem::take(&mut self.guide.finding) {
            return false;
        }
        if let Some(b) = &mut self.bench
            && !b.idle()
        {
            b.drop_work();
            return false;
        }
        if self.bench.as_ref().is_some_and(|b| b.tool != Tool::Look) {
            return true;
        }
        if self.open.close_top() {
            return false;
        }
        if self.pick != Pick::None {
            self.set_pick(Pick::None);
            return false;
        }
        self.open.menu = true;
        false
    }
    pub fn take_tool(&mut self, t: Tool) {
        if let Some(b) = &mut self.bench {
            self.audio.effect(Effect::Open);
            b.take(t.clone());
            if t != Tool::Look {
                self.set_pick(Pick::None);
            }
            self.tutor.did(ui::Did::Tool(t));
        }
    }
    pub fn set_overlay(&mut self, o: Overlay) {
        self.overlay = o;
        self.coloured = None;
        if o != Overlay::Off {
            self.tutor.did(ui::Did::Overlay);
        }
    }
    pub fn pause(&mut self) {
        self.speed = if self.speed == 0 { self.last_speed.max(1) } else { 0 };
        self.audio.effect(Effect::Click);
    }
    pub fn music_keys(&mut self, ctx: &Context) {
        if self.pressed(ctx, Act::MusicPlay) {
            self.audio.toggle();
        }
        if self.pressed(ctx, Act::MusicNext) {
            self.audio.next();
        }
        if self.pressed(ctx, Act::MusicPrevious) {
            self.audio.previous();
        }
    }
    pub fn set_pick(&mut self, p: Pick) {
        if self.pick != p {
            // The same kind of thing keeps the same page open.
            let tab = if std::mem::discriminant(&self.pick) == std::mem::discriminant(&p) { self.sheet.tab } else { 0 };
            self.pick = p;
            self.follow = false;
            self.show_day = false;
            self.show_same = false;
            self.show_users = false;
            self.choices = None;
            self.sheet = ui::SheetCache::page(tab);
        }
    }

    fn use_tool(&mut self, ctx: &Context, g: &mut Game, b: &mut Bench, over: bool, shift: bool) {
        let p = self.hover.map(|h| h.truncate());
        let (down, up, click, second) = ctx.input(|i| (i.pointer.primary_pressed(), i.pointer.primary_released(), i.pointer.button_clicked(PointerButton::Primary), i.pointer.button_clicked(PointerButton::Secondary)));
        let at = ctx.input(|i| i.pointer.latest_pos()).unwrap_or_default();
        let click = click && !over;
        if b.tool == Tool::Look {
            // Handles of the lane editor come first.
            if click && !self.open.editing_lanes(self.pick) {
                let p = self.what_is_at(ctx, g, at);
                if p != Pick::None {
                    self.audio.effect(Effect::Click);
                }
                match p {
                    Pick::Vehicle(_) => self.tutor.did(ui::Did::Vehicle),
                    Pick::Junction(_) => self.tutor.did(ui::Did::Junction),
                    _ => {}
                }
                self.set_pick(p);
            }
            if second && !over {
                let p = self.what_is_at(ctx, g, at);
                if p != Pick::None {
                    self.guide.menu = Some((at, p));
                    self.audio.effect(Effect::Click);
                }
            }
            return;
        }
        let street = matches!(b.tool, Tool::Change | Tool::Demolish);
        if street {
            // A click takes one road; holding the button sweeps up more.
            if down && !over && let Some(p) = p {
                b.sweep.clear();
                b.sweep_over(g, p);
            } else if !b.sweep.is_empty() && !up && let Some(p) = p.filter(|_| !over) {
                b.sweep_over(g, p);
            }
        }
        let op = b.refresh(g, p.filter(|_| !over || !b.sweep.is_empty()), shift && !street, shift && street);
        if second && !over {
            if b.tool == Tool::Buses && self.open.bus_line.is_none() && self.unclick_bus(g) {
            } else if b.idle() && b.design.is_none() {
                self.take_tool(Tool::Look);
                b.take(Tool::Look);
            } else if b.points.len() > 1 {
                // One step back, not all the way.
                b.points.pop();
                self.audio.effect(Effect::Undo);
            } else {
                b.design = None;
                b.drop_work();
            }
            return;
        }
        let Some(p) = p.filter(|_| !over || up) else { return };
        match b.tool {
            Tool::Road if click => {
                let a = b.anchor(g, p, shift);
                let need = match b.line {
                    Line::Straight | Line::Smooth => 1,
                    Line::Curve | Line::Grid => 2,
                    Line::Beside => 0,
                };
                if b.points.len() < need {
                    if b.points.is_empty() {
                        b.from_height = b.height;
                    }
                    let h = match a {
                        Anchor_::Node(n) => g.world.net.node(n).elev,
                        _ => b.height,
                    };
                    // A bend point is only a place, not something to join.
                    let a = if b.line == Line::Curve && b.points.len() == 1 { Anchor_::Free(p) } else { a };
                    b.points.push((a, h));
                    self.audio.effect(Effect::Click);
                } else if let Some(op) = op {
                    let end = a.pos(&g.world.net);
                    if self.do_op(g, &op) {
                        b.used(b.road);
                        self.tutor.did(ui::Did::Built);
                        b.drop_work();
                        if matches!(b.line, Line::Straight | Line::Smooth | Line::Curve) {
                            // Carry on from where the road ended.
                            if let Some(n) = near_node(g, end) {
                                b.points.push((Anchor_::Node(n), g.world.net.node(n).elev));
                            }
                        }
                    }
                }
            }
            Tool::Change | Tool::Demolish if up => {
                if b.sweep.is_empty() {
                    if !over {
                        let why = match b.road_at(g, p) {
                            Some(s) => lwr_world::edit::may_edit(&g.world.net, s).err().unwrap_or_default(),
                            None => "There is no road here.".into(),
                        };
                        self.toast(why, true);
                    }
                    return;
                }
                let had = op.is_some();
                let done = op.is_some_and(|op| self.do_op(g, &op));
                if done {
                    self.tutor.did(ui::Did::Built);
                    if b.tool == Tool::Change {
                        b.used(b.road);
                    }
                } else if !had && let Some(t) = b.shown.trouble.clone() {
                    self.toast(t, true);
                }
                b.drop_work();
            }
            Tool::Junction if click => {
                if let Some(op) = op
                    && self.do_op(g, &op)
                {
                    self.tutor.did(ui::Did::Placed);
                    b.just = Some(p);
                    b.shown = Default::default();
                }
            }
            Tool::Move => {
                if b.by_key {
                    if click {
                        if let Some(op) = op {
                            self.do_op(g, &op);
                        }
                        b.drop_work();
                    }
                    return;
                }
                if down && !over {
                    b.pressed = p;
                    b.lift = 0.0;
                    b.dragging = b.junction_at(g, p, 18.0).or_else(|| near_node(g, p));
                    if b.dragging.is_none() {
                        b.bending = b.road_at(g, p);
                        if b.bending.is_none() {
                            self.toast("Press on a junction or a road, then drag.", true);
                        }
                    }
                }
                if up && (b.dragging.is_some() || b.bending.is_some()) {
                    if let Some(op) = op {
                        self.do_op(g, &op);
                    }
                    b.drop_work();
                }
            }
            Tool::Designs => match &b.design {
                Some(_) => {
                    if click && let Some(op) = op && self.do_op(g, &op) {
                        b.just = Some(p);
                    }
                }
                None => {
                    if down && !over {
                        b.box_from = Some(p);
                    }
                    if up && let Some(a) = b.box_from.take() {
                        let (lo, hi) = (a.min(p), a.max(p));
                        let net = &g.world.net;
                        let inside = |n: NodeId| net.node(n).pos.cmpge(lo).all() && net.node(n).pos.cmple(hi).all();
                        let segs: Vec<SegId> = net.segs().iter().filter(|(_, s)| inside(s.a) && inside(s.b)).map(|x| x.0).collect();
                        if segs.is_empty() {
                            self.toast("Draw the box around whole roads, with their ends inside it.", true);
                        } else {
                            self.open.new_design = Some((crate::files::number("Design 1", |n| self.open.designs.iter().any(|d| d.name.eq_ignore_ascii_case(n))).replace("Design 1 ", "Design "), segs));
                        }
                    }
                }
            },
            Tool::Buses if click => self.click_bus(g, p),
            _ => {}
        }
    }

    pub(crate) fn what_is_at(&self, ctx: &Context, g: &Game, at: egui::Pos2) -> Pick {
        let rect = ctx.content_rect();
        let aspect = rect.width() / rect.height();
        let cam = self.cam.now;
        let uv = vec2((at.x - rect.min.x) / rect.width(), (at.y - rect.min.y) / rect.height());
        let (o, d) = (cam.eye(), cam.ray(uv, aspect));
        let house = hit_building(g, o, d, self.hover);
        let wall = house.map_or(f32::MAX, |h| h.1);
        let to_px = |p: Vec3| cam.project(p, aspect).map(|q| egui::pos2(rect.min.x + q.x * rect.width(), rect.min.y + q.y * rect.height()));
        // Vehicles first: they are small and moving.
        let snap = self.shared.snap.lock().unwrap().clone();
        let near = snap
            .now()
            .filter_map(|p| {
                let dist = p.pos.distance(o);
                if dist > wall + 4.0 {
                    return None;
                }
                let away = to_px(p.pos + Vec3::Z * 0.8)?.distance(at);
                let size = p.len * rect.height() / (dist * 0.82) * 0.5;
                (away < size.max(9.0)).then_some((away - size.min(30.0), p.id))
            })
            .min_by(|a, b| a.0.total_cmp(&b.0));
        if let Some((_, id)) = near {
            return Pick::Vehicle(id);
        }
        if let Some((id, t)) = house
            && self.hover.is_none_or(|h| h.distance(o) > t - 1.0)
        {
            return Pick::Building(id);
        }
        let Some(p) = self.hover.map(|h| h.truncate()) else { return Pick::None };
        if let Some((id, _)) = g.traffic.transit.stops.iter().find(|(_, s)| s.pos.distance(p) < 5.0) {
            return Pick::Stop(id);
        }
        pick_road(g, p).unwrap_or(Pick::Area(p))
    }

    // ------------------------------------------------------------------ the picture
    fn gather(&mut self, g: &mut Game, r: &mut Renderer, dt: f32, ctx: &Context) {
        // After a long wait the new pieces of town follow in the next frame: two short pauses are felt less than one long one.
        let later = self.late && self.known != (0, 0) && self.known != (g.changed, g.scenery);
        if !later && self.known != (g.changed, g.scenery) {
            self.known = (g.changed, g.scenery);
            r.set_world(&g.world, &g.graph, g.now());
            self.coloured = None;
            self.shared.show(g, None, 0.2);
        }
        if !later && self.overlay != Overlay::Off && self.coloured.is_none_or(|c| c.0 != self.overlay || c.1 != g.changed || c.2.elapsed().as_secs_f32() > 0.7) {
            r.set_lane_colours(&overlay::lanes(g, self.overlay, self.set.palette));
            if self.overlay.on_ground() {
                r.set_zones(&overlay::zones(g, self.overlay, self.set.palette));
            }
            self.coloured = Some((self.overlay, g.changed, Instant::now()));
        }
        // Something picked may have gone.
        let gone = match self.pick {
            Pick::Vehicle(v) => !g.traffic.flow.veh.contains(v),
            Pick::Road(s) => !g.world.net.segs().contains(s),
            Pick::Junction(n) => !g.world.net.nodes().contains(n),
            Pick::Building(b) => !g.world.buildings.contains(b),
            Pick::Stop(s) => !g.traffic.transit.stops.contains(s),
            _ => false,
        };
        if gone {
            if matches!(self.pick, Pick::Vehicle(_)) {
                self.show_toast(Toast { text: "That vehicle has arrived.".into(), bad: false, at: Instant::now(), place: None });
            }
            self.set_pick(Pick::None);
        }
        let snap = self.shared.snap.lock().unwrap().clone();
        let rate = self.chase(&snap, dt);
        self.cam.glide(dt, self.set.calm, rate, |p| r.land(p));
        if self.chase.is_some() && self.cam.now.distance < 70.0 {
            // No wall between the camera and the vehicle.
            let c = self.cam.now;
            if let Some((_, t)) = hit_building(g, c.target, -c.forward(), Some(c.eye())).filter(|h| h.1 > 0.5 && h.1 < c.distance + 1.0) {
                self.cam.now.distance = (t - 1.0).max(4.0);
            }
        }
        let time = if self.set.calm { 0.0 } else { self.started.elapsed().as_secs_f32() };
        let hour = if self.screen == Screen::Title { 16.9 } else if self.set.always_day || self.overlay.on_ground() { 12.5 } else { g.hour_now() };
        let hour = self.sky.map_or(hour, |s| s.0);
        let goal = camera::weather(if let Some(s) = self.sky { s.1 } else if self.screen == Screen::Title { Weather::Clear } else { g.sky.now });
        let k = (dt * 0.6).min(1.0);
        let weather = self.view.weather + (goal - self.view.weather) * k;
        let on = self.overlay != Overlay::Off;
        let ease = |a: f32, b: f32| if (b - a).abs() < 0.01 { b } else { a + (b - a) * (dt * 9.0).min(1.0) };
        self.view = View { camera: self.cam.now, time, hour, weather, overlay: ease(self.view.overlay, on as u32 as f32), zones: ease(self.view.zones, if on && self.overlay.on_ground() { 0.75 } else { 0.0 }) };
        let l = camera::light(hour, weather.x, weather.y, weather.z);
        self.shared.set_night(l.night > 0.3 || weather.z > 0.5 || weather.y > 0.5);
        self.fill_scene(g, r, &snap, l.night, time);
        self.sounds(g, &snap, l.night);
        self.play_time += if self.screen == Screen::Play && self.speed > 0 { dt } else { 0.0 };
        if self.screen == Screen::Play && self.set.autosave > 0 && self.play_time - self.saved_at > self.set.autosave as f32 * 60.0 {
            let n = format!("{}{AUTOMATIC}", self.city_name);
            self.save_game(g, &n, true);
        }
        self.new_notices(g);
        if self.screen == Screen::Play {
            self.profile.seconds += dt as f64;
            self.profile_at += dt;
            if self.profile_at > 2.0 {
                self.profile_at = 0.0;
                if self.profile.learn(g) {
                    self.profile.save(&self.files.root);
                }
            }
        }
        let _ = ctx;
    }
    /// Keeps the camera behind the vehicle that is followed, as from a car driving after it. Returns how fast the camera may glide.
    fn chase(&mut self, snap: &crate::worker::Snap, dt: f32) -> f32 {
        const USUAL: f32 = 13.0;
        let who = if let Pick::Vehicle(id) = self.pick { Some(id).filter(|_| self.follow) } else { None };
        if let Some(c) = self.chase.take_if(|c| Some(c.id) != who) {
            // Back up to where the player was looking from, unless they have been sent elsewhere.
            self.cam.height = None;
            if self.cam.goal.distance == c.set.distance {
                self.cam.goal.distance = c.was.distance.max(90.0);
            }
            if self.cam.goal.pitch == c.set.pitch {
                self.cam.goal.pitch = c.was.pitch;
            }
        }
        let Some(p) = who.and_then(|id| snap.now().find(|p| p.id == id)) else { return USUAL };
        let way = (-p.dir.x).atan2(p.dir.y);
        let turn = |from: f32, to: f32| (to - from + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
        let new = self.chase.is_none();
        let was = self.cam.goal;
        let c = self.chase.get_or_insert_with(|| Chase { id: p.id, look: p.pos, head: was.yaw + turn(was.yaw, way), round: 0.0, idle: 0.0, time: 0.0, set: was, was });
        if new {
            self.cam.goal.pitch = 0.27;
            self.cam.goal.distance = 9.0 + p.len * 1.5;
        } else {
            let looked = self.cam.goal.yaw - c.set.yaw;
            c.idle = if looked.abs() > 1e-5 { 0.0 } else { c.idle + dt };
            c.round = turn(0.0, c.round + looked);
            if c.idle > 2.5 {
                c.round *= (-dt * 1.8).exp();
            }
        }
        c.time += dt;
        c.head += turn(c.head, way) * (1.0 - (-dt * 3.0 * self.speed.max(1) as f32).exp());
        // A little ahead of the vehicle, so that more of the road is seen than of its roof.
        let look = p.pos + vec3(-c.head.sin(), c.head.cos(), 0.0) * (p.len * 0.3 + 2.0) + Vec3::Z * (1.0 + p.len * 0.08);
        if !new && look.distance(c.look) < 40.0 {
            // The camera is carried along, so the vehicle stands still in the picture.
            self.cam.now.target += look - c.look;
        }
        c.look = look;
        self.cam.goal.yaw = c.head + c.round;
        self.cam.goal.target = look;
        self.cam.height = Some(look.z);
        c.set = self.cam.goal;
        if c.time < 1.6 { 4.5 } else { USUAL }
    }
    fn new_notices(&mut self, g: &Game) {
        if self.screen != Screen::Play {
            self.heard = g.inbox.first().map_or(self.heard, |n| n.id);
            return;
        }
        let new: Vec<_> = g.inbox.iter().take_while(|n| n.id > self.heard).collect();
        let Some(first) = new.first() else { return };
        self.heard = first.id;
        let urgent = new.iter().any(|n| n.urgent);
        self.audio.effect(if urgent { Effect::Urgent } else { Effect::Notice });
        // What matters most is said even in a busy month.
        let mut say: Vec<_> = new.iter().rev().collect();
        say.sort_by_key(|n| !n.urgent);
        for n in say.into_iter().take(4) {
            self.show_toast(Toast { text: format!("{}: {}", n.topic.name(), n.title), bad: false, at: Instant::now(), place: n.at });
        }
        if !self.ended && g.over() {
            self.ended = true;
            self.open.ending = true;
            self.last_speed = self.speed.max(1);
            self.speed = 0;
        } else if urgent && self.set.pause_on_urgent {
            self.last_speed = self.speed.max(1);
            self.speed = 0;
        }
    }

    fn fill_scene(&mut self, g: &Game, r: &Renderer, snap: &crate::worker::Snap, night: f32, time: f32) {
        let cam = self.cam.now;
        let eye = cam.eye();
        let fwd = cam.forward();
        let mut sc = std::mem::take(&mut self.scene);
        sc.clear();
        let reach = (1500.0 + cam.distance * 0.7) * r.quality.reach;
        let picked = if let Pick::Vehicle(v) = self.pick { Some(v) } else { None };
        let mut marks: Vec<VehId> = match (picked, self.pick) {
            (Some(v), _) if self.show_same => g.same_goal(v),
            (_, Pick::Road(s)) if self.show_users => g.users_of(s),
            (_, Pick::Junction(n)) if self.show_users => g.world.net.node(n).segs().iter().flat_map(|s| g.users_of(*s)).collect(),
            _ => vec![],
        };
        marks.sort();
        marks.dedup();
        let gold = [255, 196, 60, 235];
        for p in snap.now() {
            let d = p.pos - eye;
            let far = d.length();
            let mark = marks.binary_search(&p.id).is_ok();
            if mark && far < 6000.0 {
                sc.ring(p.pos + Vec3::Z * 0.4, 4.0 + far * 0.006, 0.6 + far * 0.0016, gold);
            }
            if far > reach || (far > 60.0 && d.dot(fwd) < -20.0) {
                continue;
            }
            sc.vehicle(&p, eye, night, picked == Some(p.id));
        }
        let look = cam.target.truncate();
        let near = (450.0 * r.quality.reach).min(cam.distance + 300.0);
        if eye.z < 700.0 {
            let bays: Vec<(Vec3, Vec2)> = r.bays(look, near).flat_map(|b| b.iter().copied()).collect();
            sc.parked(&bays, eye, near + cam.distance, |p| {
                let i = lwr_world::AreaMap::index(p);
                (g.traffic.parked[i] as f32 / g.traffic.spaces[i].max(1) as f32).clamp(0.12, 1.0)
            });
        }
        if eye.z < 700.0 {
            let bays: Vec<(Vec3, Vec2)> = r.yard_bays(look, near).flat_map(|b| b.iter().copied()).collect();
            let work = if (7.0..18.5).contains(&g.hour_now()) { 0.72 } else { 0.22 };
            sc.parked(&bays, eye, near + cam.distance, |_| work);
            let spots: Vec<_> = r.life(look, near).flat_map(|b| b.iter().copied()).collect();
            sc.yards(&spots, eye, if self.set.calm { 0.0 } else { time }, g.hour_now());
        }
        sc.wild(&g.world, eye, look, if self.set.calm { 0.0 } else { time }, g.hour_now());
        sc.signals(&g.world, &g.graph, &g.traffic.flow, eye);
        sc.stops(&g.world, &g.graph, &g.traffic.transit, eye);
        if !self.set.calm {
            sc.walkers(&g.world, &g.graph, eye, look, time, g.hour_now(), false);
        }
        self.draw_marks(g, &mut sc, eye, time);
        self.scene = sc;
    }

    /// Routes, previews, incidents, bus lines and everything else drawn on the ground.
    fn draw_marks(&mut self, g: &Game, sc: &mut Scene, eye: Vec3, time: f32) {
        let wide = (eye.z * 0.0022).max(0.0);
        let run = time * 7.0;
        for i in g.incidents.values().filter(|i| i.delay <= 0.0 || i.sent) {
            let p = i.pos.extend(g.world.terrain.road_height(i.pos) + 0.4);
            sc.ring(p, 9.0 + wide * 3.0, 0.8 + wide, [230, 60, 45, 230]);
        }
        if self.overlay == Overlay::Crashes {
            let now = g.now();
            for c in g.crashes.iter().filter(|c| now - c.when < 36.0) {
                sc.disc(c.pos.extend(g.world.terrain.road_height(c.pos) + 0.6), 9.0 + wide * 3.0, [215, 40, 55, 90]);
            }
        }
        let buses = self.overlay == Overlay::Buses || self.bench.as_ref().is_some_and(|b| b.tool == Tool::Buses);
        if buses {
            for (k, l) in g.traffic.transit.lines.values().enumerate() {
                let c = [l.colour[0], l.colour[1], l.colour[2], 215];
                let mut seen: Vec<LinkIx> = vec![];
                for v in l.running.iter().filter_map(|v| g.traffic.flow.veh.get(*v)).take(12) {
                    seen.extend(v.route.links.iter().filter(|x| (**x as usize) < g.graph.links.len()));
                }
                seen.sort();
                seen.dedup();
                for x in seen {
                    let lk = &g.graph.links[x as usize];
                    let lane = &g.graph.lanes[lk.lanes.start as usize];
                    sc.band(&lane.path, k as f32 * 1.3 % 4.0 - 1.5, 0.9 + wide, 0.3, c);
                }
                for s in l.stops.iter().filter_map(|s| g.traffic.transit.stops.get(*s)) {
                    let p = s.pos.extend(g.world.terrain.road_height(s.pos) + 0.5);
                    sc.disc(p, 4.5 + wide * 2.5, c);
                    sc.ring(p + Vec3::Z * 0.05, 4.5 + wide * 2.5, 0.6 + wide * 0.4, [255, 255, 255, 240]);
                }
            }
            if self.bench.as_ref().is_some_and(|b| b.tool == Tool::Buses) {
                let line = self.open.bus_line;
                if let Some(w) = self.bus_way(g) {
                    let c = line.and_then(|l| g.traffic.transit.lines.get(l)).map_or([255, 196, 60, 230], |l| [l.colour[0], l.colour[1], l.colour[2], 235]);
                    for x in w.way.iter().flat_map(|w| &w.0).filter(|x| (**x as usize) < g.graph.links.len()) {
                        let lane = &g.graph.lanes[g.graph.links[*x as usize].lanes.start as usize];
                        sc.band(&lane.path, 0.0, 1.3 + wide, 0.34, c);
                        sc.chevrons(&lane.path, 30.0, 1.1 + wide, run, [255, 255, 255, 220]);
                    }
                    for s in w.stops.iter().filter_map(|s| g.traffic.transit.stops.get(*s)) {
                        sc.disc(s.pos.extend(g.world.terrain.road_height(s.pos) + 0.55), 5.0 + wide * 2.5, c);
                    }
                }
            }
            for s in g.traffic.transit.stops.values() {
                sc.ring(s.pos.extend(g.world.terrain.road_height(s.pos) + 0.5), 5.0 + wide * 2.5, 0.5 + wide * 0.4, [255, 255, 255, 220]);
            }
        }
        if self.screen == Screen::Title {
            return;
        }
        for b in g.story.active.iter() {
            let p = b.at.extend(g.world.terrain.road_height(b.at) + 0.5);
            let pulse = 1.0 + 0.08 * (time * 2.5).sin();
            sc.ring(p, (34.0 + wide * 6.0) * pulse, 1.0 + wide * 1.2, [255, 196, 60, 200]);
        }
        if let Some(p) = self.tutor.marked() {
            let pulse = 1.0 + 0.08 * (time * 2.5).sin();
            sc.ring(p.extend(g.world.terrain.road_height(p) + 0.5), (40.0 + wide * 6.0) * pulse, 1.2 + wide * 1.2, [120, 220, 255, 230]);
            for q in self.tutor.narrow().iter().filter_map(|s| g.graph.seg(*s)) {
                sc.band(&q.centre, 0.0, 1.6 + wide, 0.36, [120, 220, 255, 230]);
            }
        }
        match self.pick {
            Pick::Vehicle(id) => self.draw_vehicle(g, sc, id, wide, run),
            Pick::Road(s) => {
                if let Some(q) = g.graph.seg(s) {
                    let h = g.world.net.road(s).half();
                    sc.band(&q.centre, h + 0.4, 0.35 + wide * 0.5, 0.35, [255, 196, 60, 240]);
                    sc.band(&q.centre, -h - 0.4, 0.35 + wide * 0.5, 0.35, [255, 196, 60, 240]);
                }
            }
            Pick::Junction(n) => {
                let r = g.graph.junction(n).map_or(12.0, |j| j.arms.iter().map(|a| a.trim).fold(8.0, f32::max));
                let p = g.world.net.node(n).pos.extend(g.world.net.node_z(&g.world.terrain, n) + 0.45);
                sc.ring(p, r + 4.0, 0.5 + wide, [255, 196, 60, 230]);
            }
            Pick::Building(b) => {
                let o = &g.world.buildings[b];
                let pts = geom::Obb { half: o.obb.half + 1.2, ..o.obb }.corners().map(|c| c.extend(o.ground + 0.6));
                sc.outline(&pts, 0.45 + wide * 0.6, [255, 196, 60, 240]);
            }
            Pick::Stop(s) => {
                let p = g.traffic.transit.stops[s].pos;
                sc.ring(p.extend(g.world.terrain.road_height(p) + 0.5), 6.0 + wide * 2.0, 0.6 + wide * 0.5, [255, 196, 60, 240]);
            }
            _ => {}
        }
        if let Some(b) = &self.bench {
            let good = [90, 200, 255, 120];
            let bad = [240, 70, 60, 130];
            let c = if b.shown.trouble.is_some() || b.tool == Tool::Demolish { bad } else { good };
            // What has to go, in red.
            for x in &b.shown.gone {
                sc.band(&x.path, 0.0, x.half, 0.36, [235, 60, 50, 150]);
                for side in [-1.0, 1.0] {
                    sc.band(&x.path, side * x.half, 0.3 + wide * 0.4, 0.38, [235, 60, 50, 240]);
                }
            }
            for o in b.shown.quote.hit.iter().take(80).filter_map(|h| g.world.buildings.get(*h)) {
                let pts = geom::Obb { half: o.obb.half + 0.8, ..o.obb }.corners().map(|c| c.extend(o.ground + 0.6));
                sc.outline(&pts, 0.5 + wide * 0.6, [235, 60, 50, 240]);
            }
            for x in &b.shown.ghosts {
                sc.band(&x.path, 0.0, x.half, 0.4, c);
                sc.band(&x.path, x.half, 0.25 + wide * 0.4, 0.42, [c[0], c[1], c[2], 230]);
                sc.band(&x.path, -x.half, 0.25 + wide * 0.4, 0.42, [c[0], c[1], c[2], 230]);
            }
            for (a, _) in &b.points {
                if self.anchor_ok(g, *a) {
                    let p = a.pos(&g.world.net);
                    sc.ring(p.extend(g.world.terrain.road_height(p) + 0.5), 3.5 + wide * 2.0, 0.5 + wide * 0.4, [255, 255, 255, 240]);
                }
            }
            if let Some(h) = self.hover.filter(|_| b.tool != Tool::Look) {
                let a = if b.tool == Tool::Road { b.anchor(g, h.truncate(), false).pos(&g.world.net) } else { h.truncate() };
                sc.ring(a.extend(g.world.terrain.road_height(a) + 0.5), 2.2 + wide * 1.5, 0.3 + wide * 0.3, [255, 255, 255, 220]);
                for (from, to) in &b.guides {
                    let z = |p: Vec2| p.extend(g.world.terrain.road_height(p) + 0.6);
                    let (d, long) = ((*to - *from).normalize_or_zero(), from.distance(*to));
                    // Dashes, a little past the point it leads to.
                    let dash = (eye.z * 0.02).clamp(3.0, 14.0);
                    let mut s = 0.0;
                    while s < (long + dash * 2.0).min(400.0) {
                        sc.segment(z(*from + d * s), z(*from + d * (s + dash * 0.55)), 0.35 + wide * 0.7, [255, 255, 255, 170]);
                        s += dash;
                    }
                }
                if let Some(f) = b.box_from {
                    let z = |p: Vec2| p.extend(g.world.terrain.road_height(p) + 0.6);
                    let p = h.truncate();
                    sc.outline(&[z(f), z(vec2(p.x, f.y)), z(p), z(vec2(f.x, p.y))], 0.4 + wide, [255, 255, 255, 230]);
                }
                // Snapping marks for junctions that can be rebuilt.
                if b.tool == Tool::Junction && b.template.adaptive && let Some(n) = b.junction_at(g, h.truncate(), 26.0) {
                    let p = g.world.net.node(n).pos.extend(g.world.net.node_z(&g.world.terrain, n) + 0.45);
                    sc.ring(p, 26.0, 0.5 + wide, [90, 200, 255, 220]);
                }
            }
        }
        // Fresh work: a bright front runs along the new road while dust settles.
        self.works.retain(|w| w.1.elapsed().as_secs_f32() < 1.8);
        if !self.set.calm {
            // Closed roads have cones across both ends.
            for s in g.director.temps.iter().filter(|t| t.kind == lwr_city::rules::TempKind::Close).filter_map(|t| t.seg) {
                let Some(q) = g.graph.seg(s) else { continue };
                let (c, half) = (&q.centre, g.world.net.road(s).half());
                for d in [q.trim[0] + 3.0, c.len() - q.trim[1] - 3.0] {
                    let (p, l) = (c.at(d.clamp(0.0, c.len())), left_of(c.dir(d.clamp(0.0, c.len()))));
                    let k = (half / 1.1) as i32;
                    for i in -k..=k {
                        sc.add(Model::Cone, true, Inst { pos: (p + (l * i as f32 * 1.1).extend(0.05)).to_array(), scale: 1.3, dir: [1.0, 0.0], pitch: 0.0, flags: 0, col: [255; 4] });
                    }
                }
            }
            for (x, t) in &self.works {
                let k = t.elapsed().as_secs_f32() / 1.8;
                let len = x.path.len();
                let front = len * (k * 1.5).min(1.0);
                if front > 1.0 && len > 1.0 {
                    let fade = ((1.0 - k) * 200.0) as u8;
                    sc.band(&x.path.sub(0.0, front.min(len)), 0.0, x.half, 0.45, [232, 208, 160, fade / 2]);
                    let p = x.path.at(front.min(len * 0.999));
                    if k < 0.66 {
                        for side in [-1.0, 0.0, 1.0] {
                            let q = p + (left_of(x.path.dir(front)) * side * x.half * 0.8).extend(0.6);
                            sc.disc(q, 2.0 + 5.0 * k, [225, 200, 160, fade / 2]);
                            sc.add(Model::Cone, true, Inst { pos: (q - Vec3::Z * 0.5).to_array(), scale: 1.0, dir: [1.0, 0.0], pitch: 0.0, flags: 0, col: [255; 4] });
                        }
                    }
                }
            }
        }
    }
    fn anchor_ok(&self, g: &Game, a: Anchor_) -> bool {
        match a {
            Anchor_::Free(_) => true,
            Anchor_::Node(n) => g.world.net.nodes().contains(n),
            Anchor_::Seg(s, _) => g.world.net.segs().contains(s),
        }
    }
    fn draw_vehicle(&mut self, g: &Game, sc: &mut Scene, id: VehId, wide: f32, run: f32) {
        let Some(v) = g.traffic.flow.veh.get(id) else { return };
        if self.choices.as_ref().is_none_or(|c| c.0 != id || c.1.elapsed().as_secs_f32() > 3.0) {
            self.choices = Some((id, Instant::now(), if matches!(v.task, Task::Drive | Task::Search) { g.choices(id) } else { vec![] }));
        }
        let gr = &g.graph;
        let draw = |sc: &mut Scene, links: &[LinkIx], off: f32, half: f32, c: [u8; 4], arrows: bool| {
            for (i, l) in links.iter().enumerate() {
                let Some(k) = gr.links.get(*l as usize) else { return };
                // Crossing a junction, the way begins at the vehicle and not on the road it has left.
                if i == 0 && let Some(x) = v.track.checked_sub(gr.lanes.len() as u32).and_then(|x| gr.conns.get(x as usize)) {
                    let way = x.path.len();
                    if way - v.s > 0.6 {
                        sc.band(&x.path.sub(v.s.max(0.0), way), off, half, 0.3, c);
                    }
                    continue;
                }
                let lane = &gr.lanes[(k.lanes.start + (k.lanes.end - k.lanes.start) / 2) as usize];
                let from = if i == 0 && v.track < gr.lanes.len() as u32 { v.s.min(lane.path.len() - 0.5) } else { 0.0 };
                let to = if i + 1 == links.len() && *l == v.goal.link { v.goal.s.clamp(from + 0.5, lane.path.len().max(from + 0.6)) } else { lane.path.len() };
                if to - from < 0.6 {
                    continue;
                }
                let p = lane.path.sub(from, to.min(lane.path.len()));
                sc.band(&p, off, half, 0.3, c);
                if arrows {
                    sc.chevrons(&p, 26.0, 1.3 + wide, run, [255, 255, 255, 235]);
                }
                if let Some(n) = links.get(i + 1) {
                    let c2 = lane_link(gr, *l, *n);
                    if let Some(x) = c2 {
                        sc.band(&gr.conns[x as usize].path, off, half, 0.3, c);
                    }
                }
            }
        };
        if let Some((_, _, list)) = &self.choices {
            let greys = [[150, 160, 235, 150], [205, 130, 205, 150], [130, 200, 160, 150]];
            for (k, o) in list.iter().filter(|o| !o.chosen).enumerate() {
                draw(sc, &o.links, 1.6 + k as f32, 0.7 + wide, greys[k % 3], false);
            }
        }
        let rest = &v.route.links[(v.at as usize).min(v.route.links.len())..];
        if v.track != TRACK_NONE {
            // Seen from close behind, a thin line shows the way without hiding the road.
            let close = self.chase.is_some() && self.cam.now.distance < 60.0;
            draw(sc, rest, 0.0, if close { 0.3 } else { 1.0 + wide }, [255, 176, 40, if close { 150 } else { 215 }], !close);
        }
        let end = |p: Vec2| p.extend(g.world.terrain.road_height(p) + 0.5);
        let to = lwr_people::place_pos(&g.world, v.trip.to);
        sc.add(Model::Pin, true, Inst { pos: end(to).to_array(), scale: 1.0 + wide * 1.4, dir: [1.0, 0.0], pitch: 0.0, flags: 0, col: [235, 90, 40, 255] });
        let from = lwr_people::place_pos(&g.world, v.trip.from);
        sc.ring(end(from), 5.0 + wide * 2.0, 0.8 + wide * 0.4, [255, 255, 255, 230]);
        if self.show_day {
            let pts = g.day_points(id);
            for w in pts.windows(2) {
                let (a, b) = (end(w[0].0) + Vec3::Z * 2.0, end(w[1].0) + Vec3::Z * 2.0);
                sc.segment(a, b, 0.8 + wide, [110, 210, 255, 190]);
            }
            for p in &pts {
                sc.disc(end(p.0) + Vec3::Z * 2.0, 5.0 + wide * 2.0, [110, 210, 255, 220]);
            }
        }
    }
    pub fn route_choices(&self) -> &[lwr_city::inspect::Option_] {
        self.choices.as_ref().map_or(&[], |c| &c.2)
    }

    fn sounds(&mut self, g: &Game, snap: &crate::worker::Snap, night: f32) {
        if self.sound_due > Instant::now() {
            return;
        }
        self.sound_due = Instant::now() + std::time::Duration::from_millis(400);
        let eye = self.cam.now.eye();
        let up = (1.0 - eye.z / 900.0).clamp(0.0, 1.0);
        let v = self.set.city_sound * if self.speed == 0 && self.screen == Screen::Play { 0.35 } else { 1.0 };
        let (mut near, mut siren, mut stuck) = (0.0, 0f32, 0);
        for (_, p) in &snap.pairs {
            let d = p.pos.distance(eye);
            if d < 700.0 {
                near += (1.0 - d / 700.0).powi(2);
                if p.flags & lwr_render::models::SIREN != 0 {
                    siren = siren.max(1.0 - d / 700.0);
                }
                if d < 180.0 && p.flags & lwr_render::models::BRAKE != 0 {
                    stuck += 1;
                }
            }
        }
        let rain = self.view.weather.y;
        let c = g.world.areas.at(self.cam.now.target.truncate());
        let town = c.urban() as u32 as f32;
        self.audio.level(Loop::Traffic, (near / 45.0).min(1.0) * v);
        self.audio.level(Loop::Voices, if c.kind == AreaType::Commercial { up * up * 0.5 * (1.0 - night * 0.8) * v } else { 0.0 });
        self.audio.level(Loop::Birds, (1.0 - night) * (1.0 - rain) * up * (0.55 - town * 0.35) * v);
        self.audio.level(Loop::Crickets, night * up * (0.4 - town * 0.25) * v);
        self.audio.level(Loop::Rain, rain * 0.8 * v);
        self.audio.level(Loop::Works, if self.works.is_empty() { 0.0 } else { 0.8 * v });
        if siren > 0.05 && self.frames % 5 == 0 {
            self.audio.effect_at(Effect::Siren, siren * v);
        }
        if stuck > 14 && self.speed > 0 && self.frames % 37 == 0 {
            self.audio.effect_at(Effect::Horn, 0.35 * v);
        }
    }
    pub fn pose_of(&self, id: VehId) -> Option<Pose> {
        let s = self.shared.snap.lock().unwrap().clone();
        s.now().find(|p| p.id == id)
    }
}
use lwr_world::edit::Anchor as Anchor_;

/// The connector drivers most likely use between two stretches of road.
fn lane_link(g: &lwr_world::LaneGraph, a: LinkIx, b: LinkIx) -> Option<u32> {
    g.links[a as usize].lanes.clone().flat_map(|l| g.lanes[l as usize].conns.iter().copied()).find(|c| g.lanes[g.conns[*c as usize].to as usize].link == b)
}
fn near_node(g: &Game, p: Vec2) -> Option<NodeId> {
    let net = &g.world.net;
    let near = g.graph.grid.query(&lwr_core::grid::Aabb::around(p, 20.0));
    near.into_iter().filter_map(|s| net.segs().get(s)).flat_map(|s| [s.a, s.b]).map(|n| (net.node(n).pos.distance(p), n)).filter(|x| x.0 < 14.0).min_by(|a, b| a.0.total_cmp(&b.0)).map(|x| x.1)
}
fn pick_road(g: &Game, p: Vec2) -> Option<Pick> {
    let net = &g.world.net;
    let (s, _, away) = g.graph.nearest_seg(p, 40.0, |s| net.segs().contains(s))?;
    let seg = net.seg(s);
    for n in [seg.a, seg.b] {
        let r = g.graph.junction(n).filter(|j| j.arms.len() >= 3).map(|j| j.arms.iter().map(|a| a.trim).fold(0.0, f32::max));
        if r.is_some_and(|r| net.node(n).pos.distance(p) < r + 1.5) {
            return Some(Pick::Junction(n));
        }
    }
    (away < net.road(s).half() + 1.5).then_some(Pick::Road(s))
}
/// First building along a ray, with the distance to it.
fn hit_building(g: &Game, o: Vec3, d: Vec3, ground: Option<Vec3>) -> Option<(BuildingId, f32)> {
    let end = ground.map_or(2500.0, |p| p.distance(o)).min(4000.0);
    // Nothing stands higher than this above the ground.
    let start = if d.z < -0.01 { ((o.z - 330.0) / -d.z).max(0.0) } else { 0.0 };
    let mut best: Option<(BuildingId, f32)> = None;
    let mut t = start;
    while t < end + 60.0 {
        let (a, b) = ((o + d * t).truncate(), (o + d * (t + 60.0)).truncate());
        let bb = lwr_core::grid::Aabb::of([a, b]).grow(2.0);
        for id in g.world.grid.query(&bb) {
            let Some(x) = g.world.buildings.get(id) else { continue };
            let q = o - x.obb.c.extend(x.ground);
            let l = left_of(x.obb.dir);
            let local = |v: Vec3| vec3(v.truncate().dot(x.obb.dir), v.truncate().dot(l), v.z);
            let (q, e) = (local(q), local(d));
            let (lo, hi) = (vec3(-x.obb.half.x, -x.obb.half.y, 0.0), vec3(x.obb.half.x, x.obb.half.y, x.height + 1.5));
            let inv = Vec3::ONE / e;
            let (t1, t2) = ((lo - q) * inv, (hi - q) * inv);
            let (near, far) = (t1.min(t2).max_element(), t1.max(t2).min_element());
            if near < far && far > 0.0 && best.is_none_or(|b| near < b.1) {
                best = Some((id, near.max(0.0)));
            }
        }
        if best.is_some_and(|b| b.1 < t + 60.0) {
            break;
        }
        t += 60.0;
    }
    best
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_city_that_loads_before_the_first_picture_stays() {
        let dir = std::env::temp_dir().join(format!("lwr-load-{}", std::process::id()));
        let mut a = App::new(Files::at(dir.clone()), lwr_audio::Audio::silent());
        let g = Game::new(5, Difficulty::presets()[1].clone(), Default::default());
        let file = dir.join("Saves/A.lwr");
        std::fs::write(&file, g.save().unwrap()).unwrap();
        a.begin_load(file);
        assert!(a.leave);
        while a.coming.is_some() {
            std::thread::sleep(std::time::Duration::from_millis(20));
            a.arrive();
        }
        assert!(!a.leave && a.shared.lock().is_some());
        a.shared.stop();
        let _ = std::fs::remove_dir_all(dir);
    }
}
