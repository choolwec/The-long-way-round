//! Plays the game from a script, without a window, and takes pictures. Each argument is one command:
//! `new:seed` `load:path` `wait:frames` `settle` `key:Name` `text:words` `click:x,y` `right:x,y` `move:x,y` `drag:x,y,x,y`
//! `down:x,y` `up:x,y` (button held between them) `sweep:x,y,x,y,…` (ground places with the button held) `shift:1` or `shift:0`
//! `stdin` (more commands, one a line) `fuzz:seed,steps` (random input) `ground:x,y` (where a pixel is) `net` (counts)
//! `wheel:n` `swipe:x,y` (two fingers) `pinch:k` `sky:hour,weather` `cam:x,y,yaw,pitch,distance` `veh:n` `worst:n` `at:x,y` (clicks a place on the ground) `press:words` (clicks a button by its text) `shot:name` (picture, in `play` in the temporary folder) `info`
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
    mods: Modifiers,
}
impl Rig {
    fn frame(&mut self, shot: Option<&str>) {
        self.time += 1.0 / 30.0;
        let s = self.ctx.zoom_factor();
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
                for k in 0..4 {
                    // The last of the four, by itself.
                    self.paint.city.tally = (k == 3 && std::env::var("TALLY").is_ok()).then(Default::default);
                    full.shapes = copy.clone();
                    self.paint.paint(&v, self.size, &self.app, &self.ctx, &mut full);
                    full.textures_delta = Default::default();
                }
                save_picture(&self.paint.city.device, &self.paint.city.queue, &self.tex, std::path::Path::new(name)).unwrap();
                println!("{name}: {} triangles, {} draws", self.paint.city.counts.triangles, self.paint.city.counts.draws);
                if let Some(t) = self.paint.city.tally.take() {
                    // Where the triangles are, shadows included. Levels: 0 near, 1 far, 2 close.
                    let mut v: Vec<_> = t.into_inner().unwrap().into_iter().collect();
                    v.sort_by_key(|x| std::cmp::Reverse(x.1.0));
                    let count = lwr_render::Model::COUNT;
                    for ((m, l), (n, k)) in v.into_iter().take(28) {
                        let name = if m >= count { lwr_render::assets::kit().props[m - count].0.clone() } else { format!("{:?}", lwr_render::Model::ALL[m]) };
                        println!("    {n:>8} triangles, {k:>6} times: {name}, level {l}");
                    }
                }
            }
        }
    }
    fn click(&mut self, p: Pos2, b: PointerButton) {
        self.events.push(Event::PointerMoved(p));
        self.frame(None);
        for pressed in [true, false] {
            self.events.push(Event::PointerButton { pos: p, button: b, pressed, modifiers: self.mods });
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
    let (dev, queue) = pollster::block_on(ad.request_device(&DeviceDescriptor { required_features: ad.features() & Features::RG11B10UFLOAT_RENDERABLE, ..Default::default() })).unwrap();
    let size = std::env::var("SIZE").ok().and_then(|s| s.split_once('x').map(|(a, b)| (a.parse().unwrap(), b.parse().unwrap()))).unwrap_or((1280, 720));
    let fmt = TextureFormat::Rgba8Unorm;
    let tex = dev.create_texture(&TextureDescriptor { label: None, size: Extent3d { width: size.0, height: size.1, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: fmt, usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_SRC, view_formats: &[] });
    let home = std::env::var("LWR_HOME").map_or_else(|_| std::env::temp_dir().join("lwr-play"), Into::into);
    let mut app = App::new(Files::at(home.into()), lwr_audio::Audio::silent());
    app.fixed_dt = Some(1.0 / 30.0);
    app.set.tutorial_done = std::env::var("TUTOR").is_err();
    let mut paint = Painter::new(dev, queue, fmt);
    paint.city.quality.scale = std::env::var("SCALE").map_or(1.0, |s| s.parse().unwrap());
    let mut r = Rig { app, ctx: Default::default(), paint, size, tex, time: 0.0, events: vec![], texts: vec![], mods: Modifiers::NONE };
    for a in args {
        if a == "stdin" {
            for l in std::io::stdin().lines().map_while(Result::ok).filter(|l| !l.trim().is_empty()) {
                l.split(" ; ").for_each(|c| run(&mut r, c.trim()));
                println!("ok");
            }
        } else {
            run(&mut r, &a);
        }
    }
    r.app.shared.stop();
}
fn run(r: &mut Rig, a: &str) {
        let (cmd, x) = a.split_once(':').unwrap_or((a, ""));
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
            // The hour, and 0 to 3 for clear, overcast, rain or fog.
            "sky" => {
                r.app.sky = Some((n[0], [lwr_core::Weather::Clear, lwr_core::Weather::Overcast, lwr_core::Weather::Rain, lwr_core::Weather::Fog][n.get(1).map_or(0, |w| *w as usize).min(3)]));
                (0..120).for_each(|_| r.frame(None));
            }
            "wheel" => {
                r.events.push(Event::MouseWheel { unit: egui::MouseWheelUnit::Point, delta: vec2(0.0, n[0]), phase: egui::TouchPhase::Move, modifiers: Modifiers::NONE, source: egui::MouseWheelSource::Wheel });
                (0..12).for_each(|_| r.frame(None));
            }
            "swipe" | "pinch" => {
                let k = n[0];
                let m = r.mods;
                (0..10).for_each(|_| {
                    r.events.push(if cmd == "pinch" { Event::Zoom(k.powf(0.1)) } else { Event::MouseWheel { unit: egui::MouseWheelUnit::Line, delta: vec2(k, n[1]) * 0.1, phase: egui::TouchPhase::Move, modifiers: m, source: egui::MouseWheelSource::Wheel } });
                    r.frame(None);
                });
                (0..12).for_each(|_| r.frame(None));
                println!("{:?}", r.app.cam.now);
            }
            "follow" => {
                r.app.follow = true;
                r.frame(None);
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
                let to = std::env::temp_dir().join("play");
                let _ = std::fs::create_dir_all(&to);
                r.frame(Some(&to.join(format!("{x}.png")).to_string_lossy()));
            }
            // Money for trying things out.
            "cash" => {
                if let Some(g) = r.app.shared.lock().as_mut() {
                    g.money.balance = lwr_core::Money::from_f64(1e9);
                }
            }
            "texts" => r.texts.iter().for_each(|t| println!("{:?} {:?}", t.1.center(), t.0)),
            "info" => println!("screen {:?}, pick {:?}, tool {:?}, toasts {:?}, step {:.1} ms", r.app.screen, r.app.pick, r.app.bench.as_ref().map(|b| b.tool.clone()), r.app.toasts.iter().map(|t| t.text.clone()).collect::<Vec<_>>(), r.app.shared.step_ms()),
            "shift" => {
                r.mods = if n[0] > 0.0 { Modifiers::SHIFT } else { Modifiers::NONE };
                r.events.push(Event::ModifiersChanged(r.mods));
                r.frame(None);
            }
            "down" | "up" => {
                let p = r.screen(glam::vec2(n[0], n[1]));
                r.events.push(Event::PointerMoved(p));
                r.frame(None);
                r.events.push(Event::PointerButton { pos: p, button: PointerButton::Primary, pressed: cmd == "down", modifiers: r.mods });
                r.frame(None);
                r.frame(None);
            }
            "sweep" => {
                let pts: Vec<glam::Vec2> = n.chunks_exact(2).map(|c| glam::vec2(c[0], c[1])).collect();
                let button = |r: &mut Rig, at: glam::Vec2, pressed: bool| {
                    let p = r.screen(at);
                    r.events.push(Event::PointerMoved(p));
                    r.frame(None);
                    r.events.push(Event::PointerButton { pos: p, button: PointerButton::Primary, pressed, modifiers: r.mods });
                    r.frame(None);
                };
                button(r, pts[0], true);
                for w in pts.windows(2) {
                    for k in 1..=12 {
                        let p = r.screen(w[0].lerp(w[1], k as f32 / 12.0));
                        r.events.push(Event::PointerMoved(p));
                        r.frame(None);
                    }
                }
                button(r, *pts.last().unwrap(), false);
                r.frame(None);
            }
            "ground" => {
                let at = vec2(n[0] / r.size.0 as f32, n[1] / r.size.1 as f32);
                println!("{:?}", r.paint.city.pick(&r.app.cam.now, glam::vec2(at.x, at.y), r.size.0 as f32 / r.size.1 as f32));
            }
            "net" => {
                if let Some(g) = r.app.shared.lock().as_ref() {
                    println!("{} roads, {} junctions, {} vehicles, {}, faults {:?}, check {:?}", g.world.net.segs().iter().count(), g.world.net.nodes().iter().count(), g.traffic.flow.count(), lwr_core::text::money(g.money.balance), g.faults(), g.world.net.check());
                }
            }
            "fuzz" => {
                let mut x = lwr_core::Rng::new(n[0] as u64);
                let mut pick = |k: usize| x.below(k);
                let keys = [Key::R, Key::J, Key::U, Key::M, Key::X, Key::B, Key::P, Key::Escape, Key::Space, Key::Num1, Key::Num2, Key::Num3, Key::PageUp, Key::PageDown, Key::Comma, Key::Period, Key::F1, Key::F2, Key::F3, Key::F4, Key::F5, Key::F6, Key::N, Key::K, Key::L, Key::F, Key::I, Key::H, Key::Enter, Key::Tab, Key::Backspace, Key::Delete, Key::Home, Key::V, Key::W, Key::Q, Key::T, Key::Z, Key::Y];
                let mut last = Pos2::ZERO;
                for step in 0..n[1] as usize {
                    let p = if pick(3) == 0 && !r.texts.is_empty() { r.texts[pick(r.texts.len())].1.center() } else { pos2(pick(r.size.0 as usize) as f32, pick(r.size.1 as usize) as f32) };
                    let what = pick(12);
                    if std::env::var("LOUD").is_ok() {
                        println!("{step}: {what} {p:?} {:?}", r.texts.iter().find(|t| t.1.contains(p)).map(|t| &t.0));
                    }
                    match what {
                        0..=4 => r.click(p, PointerButton::Primary),
                        5 => r.click(p, PointerButton::Secondary),
                        6 | 7 => {
                            let k = keys[pick(keys.len())];
                            let modifiers = [Modifiers::NONE, Modifiers::NONE, Modifiers::CTRL | Modifiers::COMMAND, Modifiers::SHIFT][pick(4)];
                            for pressed in [true, false] {
                                r.events.push(Event::Key { key: k, physical_key: None, pressed, repeat: false, modifiers });
                                r.frame(None);
                            }
                        }
                        8 => {
                            r.events.push(Event::PointerMoved(last));
                            r.events.push(Event::PointerButton { pos: last, button: PointerButton::Primary, pressed: true, modifiers: r.mods });
                            r.frame(None);
                            r.events.push(Event::PointerMoved(p));
                            r.frame(None);
                            r.events.push(Event::PointerButton { pos: p, button: PointerButton::Primary, pressed: false, modifiers: r.mods });
                            r.frame(None);
                        }
                        9 => {
                            r.events.push(Event::MouseWheel { unit: egui::MouseWheelUnit::Point, delta: vec2(0.0, pick(400) as f32 - 200.0), phase: egui::TouchPhase::Move, modifiers: Modifiers::NONE, source: egui::MouseWheelSource::Wheel });
                            r.frame(None);
                        }
                        10 => {
                            r.events.push(Event::Text(["a", "Ω", "999999999", "-1", " ", "../", "\u{0}"][pick(7)].into()));
                            r.frame(None);
                        }
                        _ => {
                            r.mods = [Modifiers::NONE, Modifiers::SHIFT][pick(2)];
                            r.frame(None);
                        }
                    }
                    last = p;
                    r.app.asks.clear();
                    if step % 200 == 0 {
                        run(r, "net");
                    }
                }
                r.mods = Modifiers::NONE;
                run(r, "net");
            }
            _ => println!("unknown command {cmd}"),
        }
}
