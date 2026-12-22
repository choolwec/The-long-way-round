//! Plays the game from a script, without a window, and takes pictures. Each argument is one command:
//! `new:seed` `load:path` `wait:frames` `settle` `key:Name` `text:words` `click:x,y` `right:x,y` `move:x,y` `drag:x,y,x,y`
//! `wheel:n` `cam:x,y,yaw,pitch,distance` `veh:n` `worst:n` `at:x,y` (clicks a place on the ground) `press:words` (clicks a button by its text) `shot:name` `info`
use egui::{Event, Key, Modifiers, PointerButton, Pos2, RawInput, Rect, pos2, vec2};
use lwr_app::app::{App, Pick, Screen};
use lwr_app::files::Files;
use lwr_app::shell::{Painter, save_picture};
use wgpu::*;

struct Rig {
    app: App,
    ctx: egui::Context,
    paint: Painter,
    size: (u32, u32),
    tex: Texture,
    time: f64,
    events: Vec<Event>,
    texts: Vec<(String, Rect)>,
}
impl Rig {
    fn frame(&mut self, shot: Option<&str>) {
        self.time += 1.0 / 30.0;
        let s = self.app.set.text_size;
        let raw = RawInput { screen_rect: Some(Rect::from_min_size(Pos2::ZERO, vec2(self.size.0 as f32, self.size.1 as f32) / s)), time: Some(self.time), predicted_dt: 1.0 / 30.0, events: std::mem::take(&mut self.events), focused: true, ..Default::default() };
        let t = std::time::Instant::now();
        let mut full = self.app.frame(&self.ctx, raw, &mut self.paint.city);
        let ms = t.elapsed().as_secs_f32() * 1000.0;
        if ms > 25.0 {
            println!("slow frame: {ms:.0} ms");
        }
        self.texts.clear();
        for c in &full.shapes {
            gather(&c.shape, c.clip_rect, &mut self.texts);
        }
        match shot {
            None => self.paint.textures(&mut full),
            Some(name) => {
                let v = self.tex.create_view(&Default::default());
                self.paint.city.cut();
                let copy = full.shapes.clone();
                for _ in 0..4 {
                    full.shapes = copy.clone();
                    self.paint.paint(&v, self.size, &self.app, &self.ctx, &mut full);
                    full.textures_delta = Default::default();
                }
                save_picture(&self.paint.city.device, &self.paint.city.queue, &self.tex, std::path::Path::new(name)).unwrap();
                println!("{name}: {} triangles, {} draws", self.paint.city.counts.triangles, self.paint.city.counts.draws);
            }
        }
    }
    fn click(&mut self, p: Pos2, b: PointerButton) {
        self.events.push(Event::PointerMoved(p));
        self.frame(None);
        for pressed in [true, false] {
            self.events.push(Event::PointerButton { pos: p, button: b, pressed, modifiers: Modifiers::NONE });
            self.frame(None);
        }
        self.frame(None);
    }
    fn screen(&self, at: glam::Vec2) -> Pos2 {
        let c = self.app.cam.now;
        let q = c.project(at.extend(self.paint.city.land(at)), self.size.0 as f32 / self.size.1 as f32).unwrap_or_default();
        pos2(q.x * self.size.0 as f32, q.y * self.size.1 as f32)
    }
}
fn gather(s: &egui::Shape, clip: Rect, out: &mut Vec<(String, Rect)>) {
    match s {
        egui::Shape::Text(t) if clip.intersects(t.visual_bounding_rect()) => out.push((t.galley.job.text.to_string(), t.visual_bounding_rect())),
        egui::Shape::Vec(v) => v.iter().for_each(|x| gather(x, clip, out)),
        _ => {}
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let i = Instance::default();
    let ad = pollster::block_on(i.request_adapter(&Default::default())).expect("graphics");
    let (dev, queue) = pollster::block_on(ad.request_device(&Default::default())).unwrap();
    let size = std::env::var("SIZE").ok().and_then(|s| s.split_once('x').map(|(a, b)| (a.parse().unwrap(), b.parse().unwrap()))).unwrap_or((1280, 720));
    let fmt = TextureFormat::Rgba8Unorm;
    let tex = dev.create_texture(&TextureDescriptor { label: None, size: Extent3d { width: size.0, height: size.1, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: fmt, usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_SRC, view_formats: &[] });
    let home = std::env::var("LWR_HOME").unwrap_or("/tmp/lwr-play".into());
    let mut app = App::new(Files::at(home.into()), lwr_audio::Audio::silent());
    app.fixed_dt = Some(1.0 / 30.0);
    app.set.tutorial_done = std::env::var("TUTOR").is_err();
    let mut paint = Painter::new(dev, queue, fmt);
    paint.city.quality.scale = 1.0;
    let mut r = Rig { app, ctx: Default::default(), paint, size, tex, time: 0.0, events: vec![], texts: vec![] };
    for a in args {
        let (cmd, x) = a.split_once(':').unwrap_or((&a, ""));
        let n: Vec<f32> = x.split(',').filter_map(|v| v.parse().ok()).collect();
        match cmd {
            "title" => r.app.open_title(),
            "new" => {
                r.app.screen = Screen::Settling;
                r.app.start_game(n[0] as u64, lwr_city::Difficulty::presets()[1].clone(), lwr_city::Way::Term, "Laying out the region");
            }
            "load" => {
                r.app.screen = Screen::Settling;
                r.app.load_game(x.into());
            }
            "settle" => {
                let t = std::time::Instant::now();
                while r.app.screen != Screen::Play || r.app.coming.is_some() {
                    r.frame(None);
                    std::thread::sleep(std::time::Duration::from_millis(5));
                }
                println!("ready in {:.1} s", t.elapsed().as_secs_f32());
                for _ in 0..40 {
                    r.frame(None);
                }
            }
            "wait" => (0..n[0] as u32).for_each(|_| r.frame(None)),
            // Real time, for the city to move on.
            "run" => {
                let t = std::time::Instant::now();
                while t.elapsed().as_secs_f32() < n[0] {
                    r.frame(None);
                    std::thread::sleep(std::time::Duration::from_millis(10));
                }
            }
            "key" | "ctrl" => {
                let modifiers = if cmd == "ctrl" { Modifiers::CTRL | Modifiers::COMMAND } else { Modifiers::NONE };
                r.events.push(Event::ModifiersChanged(modifiers));
                for pressed in [true, false] {
                    r.events.push(Event::Key { key: Key::from_name(x).expect("key"), physical_key: None, pressed, repeat: false, modifiers });
                    r.frame(None);
                }
                r.events.push(Event::ModifiersChanged(Modifiers::NONE));
            }
            "text" => {
                r.events.push(Event::Text(x.into()));
                r.frame(None);
            }
            "click" => r.click(pos2(n[0], n[1]), PointerButton::Primary),
            "right" => r.click(pos2(n[0], n[1]), PointerButton::Secondary),
            "at" | "rat" => {
                let p = r.screen(glam::vec2(n[0], n[1]));
                r.click(p, if cmd == "at" { PointerButton::Primary } else { PointerButton::Secondary });
            }
            "hover" => {
                let p = r.screen(glam::vec2(n[0], n[1]));
                r.events.push(Event::PointerMoved(p));
                r.frame(None);
                r.frame(None);
            }
            "move" => {
                r.events.push(Event::PointerMoved(pos2(n[0], n[1])));
                r.frame(None);
            }
            "drag" => {
                r.events.push(Event::PointerMoved(pos2(n[0], n[1])));
                r.frame(None);
                r.events.push(Event::PointerButton { pos: pos2(n[0], n[1]), button: PointerButton::Primary, pressed: true, modifiers: Modifiers::NONE });
                r.frame(None);
                for k in 1..=6 {
                    let f = k as f32 / 6.0;
                    r.events.push(Event::PointerMoved(pos2(n[0] + (n[2] - n[0]) * f, n[1] + (n[3] - n[1]) * f)));
                    r.frame(None);
                }
                r.events.push(Event::PointerButton { pos: pos2(n[2], n[3]), button: PointerButton::Primary, pressed: false, modifiers: Modifiers::NONE });
                r.frame(None);
                r.frame(None);
            }
            "press" => {
                r.frame(None);
                let (want, nth) = x.split_once('#').map_or((x, 0), |(a, b)| (a, b.parse().unwrap()));
                match r.texts.iter().filter(|t| t.0 == want).nth(nth).map(|t| t.1.center()) {
                    Some(p) => r.click(p, PointerButton::Primary),
                    None => println!("NO BUTTON: {x}"),
                }
            }
            "wheel" => {
                r.events.push(Event::MouseWheel { unit: egui::MouseWheelUnit::Point, delta: vec2(0.0, n[0]), phase: egui::TouchPhase::Move, modifiers: Modifiers::NONE, source: egui::MouseWheelSource::Wheel });
                (0..12).for_each(|_| r.frame(None));
            }
            "cam" => {
                let c = lwr_render::Camera { target: glam::vec3(n[0], n[1], 0.0), yaw: n[2].to_radians(), pitch: n[3].to_radians(), distance: n[4] };
                r.app.cam.goal = c;
                r.app.cam.now = c;
                r.frame(None);
            }
            "worst" => {
                let id = r.app.shared.lock().as_ref().map(|g| g.worst_junctions(60)[n[0] as usize].0).unwrap();
                r.app.set_pick(Pick::Junction(id));
                let p = r.app.shared.lock().as_ref().map(|g| g.world.net.node(id).pos).unwrap();
                r.app.cam.go(p, Some(130.0));
                (0..40).for_each(|_| r.frame(None));
            }
            "veh" => {
                let id = r.app.shared.lock().as_ref().map(|g| g.traffic.flow.veh.keys().nth(n[0] as usize).unwrap()).unwrap();
                r.app.set_pick(Pick::Vehicle(id));
                if let Some(p) = r.app.pose_of(id) {
                    r.app.cam.go(p.pos.truncate(), Some(60.0));
                }
                (0..40).for_each(|_| r.frame(None));
            }
            "shot" => {
                let _ = std::fs::create_dir_all("/tmp/play");
                r.frame(Some(&format!("/tmp/play/{x}.png")));
            }
            // Money for trying things out.
            "cash" => {
                if let Some(g) = r.app.shared.lock().as_mut() {
                    g.money.balance = lwr_core::Money::from_f64(1e9);
                }
            }
            "texts" => r.texts.iter().for_each(|t| println!("{:?} {:?}", t.1.center(), t.0)),
            "info" => println!("screen {:?}, pick {:?}, tool {:?}, toasts {:?}, step {:.1} ms", r.app.screen, r.app.pick, r.app.bench.as_ref().map(|b| b.tool.clone()), r.app.toasts.iter().map(|t| t.text.clone()).collect::<Vec<_>>(), r.app.shared.step_ms()),
            _ => panic!("unknown command {cmd}"),
        }
    }
    r.app.shared.stop();
}
