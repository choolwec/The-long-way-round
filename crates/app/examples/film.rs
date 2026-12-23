//! The film camera: `play` with these added, so that every picture is kept.
//! `rec:name,fps` `cut` `pace:n` (city speed) `ease:0|1` `fly:secs;x,y,z,yaw,pitch,dist,fov;…` `ride:n;secs;…` (the same, from vehicle n, or `@x,y` for the nearest)
//! `dress:@x,y;seed;length` (draws the vehicle nearest to a place as the car with that seed and length; nothing in the city changes) `seed:x,y` (those two numbers for a vehicle)
//! `lead:secs` (the next flight begins this long before the first picture, so that everything is already moving in it)
//! `hours:from,to` (over the next flight) `glide:x,y,secs` (the pointer) `hold:secs` `lens:fov` `find:x,y,radius` (vehicles near) `view:x,y,z,yaw,pitch,dist,fov` (one view, held; seven more numbers move it, each second) `aim:x,y,secs` or `aim:@x,y,secs` (the pointer goes to a place or a vehicle) `tap` `until:hour` (the city lives on, unseen)
//! Plays the game from a script, without a window, and takes pictures. Each argument is one command:
//! `new:seed` `load:path` `wait:frames` `settle` `key:Name` `text:words` `click:x,y` `right:x,y` `move:x,y` `drag:x,y,x,y`
//! `down:x,y` `up:x,y` (button held between them) `sweep:x,y,x,y,…` (ground places with the button held) `shift:1` or `shift:0`
//! `stdin` (more commands, one a line) `fuzz:seed,steps` (random input) `ground:x,y` (where a pixel is) `net` (counts)
//! `wheel:n` `sky:hour,weather` `cam:x,y,yaw,pitch,distance` `veh:n` `worst:n` `at:x,y` (clicks a place on the ground) `press:words` (clicks a button by its text) `shot:name` (picture, in `play` in the temporary folder) `info`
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
    dt: f64,
    rec: Option<(std::process::Child, u64, String)>,
    pace: f32,
    behind: f32,
    ease: bool,
    hours: Option<(f32, f32)>,
    mouse: Option<Pos2>,
    back: Option<Buffer>,
    drift: Option<([f32; 7], [f32; 7])>,
    quiet: bool,
    dress: Option<(lwr_core::VehId, u64, f32)>,
    lead: f32,
    /// Painted, but not kept.
    warm: bool,
    warmed: bool,
}
impl Rig {
    /// One vehicle is drawn as another car. Only the picture changes.
    fn dressed(&self) {
        let Some((id, seed, len)) = self.dress else { return };
        let mut held = self.app.shared.snap.lock().unwrap();
        let mut pairs = held.pairs.clone();
        for p in pairs.iter_mut().filter(|p| p.1.id == id) {
            (p.1.class, p.1.seed, p.1.len) = (lwr_core::VehClass::Car, seed, len);
        }
        *held = std::sync::Arc::new(lwr_app::worker::Snap { pairs, at: held.at, gap: held.gap });
    }
    /// The vehicle nearest to a place.
    fn nearest(&self, at: glam::Vec2) -> Option<lwr_render::scene::Pose> {
        let snap = self.app.shared.snap.lock().unwrap().clone();
        snap.pairs.iter().map(|p| p.1).min_by(|a, b| a.pos.truncate().distance(at).total_cmp(&b.pos.truncate().distance(at)))
    }
    /// The city moves on by one picture.
    fn city(&mut self) {
        if !lwr_app::clock::filming() {
            return;
        }
        lwr_app::clock::tick(self.dt);
        if self.quiet {
            self.app.toasts.clear();
        }
        if self.app.hidden {
            // Nothing may stop the city or write over the picture.
            self.app.toasts.clear();
            self.app.speed = 1;
        }
        let speed = self.pace;
        if speed <= 0.0 || self.app.speed == 0 {
            return;
        }
        self.behind += self.dt as f32;
        let shared = self.app.shared.clone();
        let mut guard = shared.lock();
        let Some(g) = guard.as_mut() else { return };
        let gap = g.tuning.dt / speed;
        // One picture is shown for each step, or for several when the city runs fast.
        let n = (self.behind / gap) as u32;
        for k in 0..n {
            g.step();
            self.behind -= gap;
            if k + 1 == n {
                let before = shared.snap.lock().unwrap().clone();
                shared.show(g, Some(&before), gap.max(self.dt as f32));
            }
        }
        drop(guard);
        self.dressed();
    }
    fn keep(&mut self) {
        use std::io::Write;
        let (w, h) = self.size;
        let stride = (w * 4).next_multiple_of(256);
        let (dev, queue) = (self.paint.city.device.clone(), self.paint.city.queue.clone());
        let buf = self.back.get_or_insert_with(|| dev.create_buffer(&BufferDescriptor { label: None, size: (stride * h) as u64, usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false }));
        let mut e = dev.create_command_encoder(&Default::default());
        e.copy_texture_to_buffer(self.tex.as_image_copy(), TexelCopyBufferInfo { buffer: buf, layout: TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(stride), rows_per_image: None } }, self.tex.size());
        queue.submit([e.finish()]);
        buf.slice(..).map_async(MapMode::Read, |_| {});
        dev.poll(PollType::wait_indefinitely()).unwrap();
        {
            let data = buf.slice(..).get_mapped_range().unwrap();
            let rec = self.rec.as_mut().unwrap();
            let out = rec.0.stdin.as_mut().unwrap();
            for row in data.chunks(stride as usize) {
                out.write_all(&row[..w as usize * 4]).unwrap();
            }
            rec.1 += 1;
        }
        buf.unmap();
    }
    fn at(&mut self, k: [f32; 7]) {
        let c = lwr_render::Camera { target: glam::vec3(k[0], k[1], k[2]), yaw: k[3].to_radians(), pitch: k[4].to_radians(), distance: k[5] };
        self.app.cam.goal = c;
        self.app.cam.now = c;
        lwr_render::camera::lens(if k[6] > 1.0 { k[6].to_radians() } else { lwr_render::camera::FOV });
    }
    fn frame(&mut self, shot: Option<&str>) {
        if let Some((mut k, by)) = self.drift.filter(|_| self.rec.is_some()) {
            (0..7).for_each(|i| k[i] += by[i] * self.dt as f32);
            self.at(k);
            self.drift = Some((k, by));
        }
        self.time += self.dt;
        self.city();
        let s = self.ctx.zoom_factor();
        let raw = RawInput { screen_rect: Some(Rect::from_min_size(Pos2::ZERO, vec2(self.size.0 as f32, self.size.1 as f32) / s)), time: Some(self.time), predicted_dt: self.dt as f32, events: std::mem::take(&mut self.events), focused: true, ..Default::default() };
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
        if self.rec.is_some() || self.warm {
            if let Some(p) = self.mouse.filter(|_| !self.app.hidden).map(|p| self.points(p)) {
                // The pointer, drawn by hand.
                let q = |x: f32, y: f32| pos2(p.x + x * 1.35, p.y + y * 1.35);
                let arrow = vec![q(0.0, 0.0), q(0.0, 16.5), q(3.9, 12.9), q(6.5, 18.8), q(9.0, 17.7), q(6.5, 12.0), q(11.8, 11.6)];
                let clip = Rect::EVERYTHING;
                // Filled as triangles, because the arrow is not convex.
                for t in [[0, 1, 2], [0, 2, 5], [0, 5, 6], [2, 3, 4], [2, 4, 5]] {
                    full.shapes.push(egui::epaint::ClippedShape { transform_after_tessellation: Default::default(), clip_rect: clip, shape: egui::Shape::convex_polygon(t.iter().map(|i| arrow[*i]).collect(), egui::Color32::WHITE, egui::Stroke::NONE) });
                }
                full.shapes.push(egui::epaint::ClippedShape { transform_after_tessellation: Default::default(), clip_rect: clip, shape: egui::Shape::closed_line(arrow, egui::Stroke::new(1.3, egui::Color32::BLACK)) });
            }
            let v = self.tex.create_view(&Default::default());
            if self.rec.as_ref().is_some_and(|c| c.1 == 0) && !self.warmed {
                // The first picture is painted over and over until its edges are smooth.
                let copy = full.shapes.clone();
                for _ in 0..12 {
                    self.paint.paint(&v, self.size, &self.app, &self.ctx, &mut full);
                    full.shapes = copy.clone();
                    full.textures_delta = Default::default();
                }
            }
            self.paint.paint(&v, self.size, &self.app, &self.ctx, &mut full);
            if !self.warm {
                self.keep();
            }
            return;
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
    /// Pixels to the interface's own points.
    fn points(&self, p: Pos2) -> Pos2 {
        (p.to_vec2() / self.ctx.zoom_factor()).to_pos2()
    }
    fn point(&mut self, p: Pos2) {
        self.mouse = Some(p);
        let q = self.points(p);
        self.events.push(Event::PointerMoved(q));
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

/// Catmull-Rom through all the views, at an even pace.
fn spline(k: &[[f32; 7]], t: f32) -> [f32; 7] {
    if k.len() == 1 {
        return k[0];
    }
    let n = k.len() - 1;
    let x = t.clamp(0.0, 1.0) * n as f32;
    let i = (x as usize).min(n - 1);
    let f = x - i as f32;
    let g = |j: isize| k[j.clamp(0, n as isize) as usize];
    let (a, b, c, d) = (g(i as isize - 1), k[i], k[i + 1], g(i as isize + 2));
    std::array::from_fn(|q| 0.5 * (2.0 * b[q] + (c[q] - a[q]) * f + (2.0 * a[q] - 5.0 * b[q] + 4.0 * c[q] - d[q]) * f * f + (3.0 * b[q] - a[q] - 3.0 * c[q] + d[q]) * f * f * f))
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
    if let Some(t) = std::env::var("TEXT").ok().and_then(|t| t.parse().ok()) {
        app.set.text_size = t;
    }
    app.set.tutorial_done = std::env::var("TUTOR").is_err();
    let mut paint = Painter::new(dev, queue, fmt);
    paint.city.quality.scale = std::env::var("SCALE").map_or(1.0, |s| s.parse().unwrap());
    let mut r = Rig { app, ctx: Default::default(), paint, size, tex, time: 0.0, events: vec![], texts: vec![], mods: Modifiers::NONE, dt: 1.0 / 30.0, rec: None, pace: 1.0, behind: 0.0, ease: true, hours: None, mouse: None, back: None, drift: None, quiet: true, dress: None, lead: 0.0, warm: false, warmed: false };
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
            "rec" => {
                let (name, fps) = x.split_once(',').unwrap_or((x, "60"));
                let fps: f64 = fps.parse().unwrap();
                r.dt = 1.0 / fps;
                r.app.fixed_dt = Some(r.dt as f32);
                lwr_app::clock::film();
                // The picture is built up over a few frames, so let it settle before the first one that counts.
                r.paint.city.cut();
                let to = std::path::PathBuf::from(std::env::var("FILM").unwrap_or_else(|_| ".".into()));
                std::fs::create_dir_all(&to).unwrap();
                let c = std::process::Command::new(std::env::var("FFMPEG").unwrap_or_else(|_| "ffmpeg".into()))
                    .args(["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", &format!("{}x{}", r.size.0, r.size.1), "-r", &fps.to_string(), "-i", "-", "-vf"])
                    .arg(std::env::var("VF").unwrap_or_else(|_| "scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p".into()))
                    .args(["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"])
                    .arg(to.join(format!("{name}.mp4")))
                    .stdin(std::process::Stdio::piped())
                    .spawn()
                    .expect("ffmpeg");
                r.rec = Some((c, 0, name.into()));
            }
            "cut" => {
                if let Some((mut c, n, name)) = r.rec.take() {
                    drop(c.stdin.take());
                    println!("{name}: {n} pictures, {:?}", c.wait().unwrap().success());
                }
                lwr_app::clock::hold(false);
            }
            // One view, held: the same numbers as in `fly`.
            "view" => {
                let mut k = [0.0; 7];
                k[..n.len().min(7)].copy_from_slice(&n[..n.len().min(7)]);
                k[2] += r.paint.city.land(glam::vec2(k[0], k[1])).max(0.0);
                lwr_app::clock::hold(true);
                r.at(k);
                r.frame(None);
                r.drift = Some((k, std::array::from_fn(|i| n.get(i + 7).copied().unwrap_or(0.0))));
            }
            // The pointer goes to a place on the ground, or keeps up with the vehicle nearest to it.
            "aim" => {
                let v = x.strip_prefix('@').is_some();
                let n: Vec<f32> = x.trim_start_matches('@').split(',').filter_map(|v| v.parse().ok()).collect();
                let at = glam::vec2(n[0], n[1]);
                let id = v.then(|| r.app.shared.snap.lock().unwrap().pairs.iter().min_by(|a, b| a.1.pos.truncate().distance(at).total_cmp(&b.1.pos.truncate().distance(at))).map(|p| p.1.id)).flatten();
                let from = r.mouse.unwrap_or(pos2(r.size.0 as f32 * 0.55, r.size.1 as f32 * 0.7));
                let k = (n[2] as f64 / r.dt).round().max(1.0) as u32;
                for i in 1..=k {
                    let to = match id.and_then(|i| r.app.pose_of(i)) {
                        Some(p) => {
                            let q = r.app.cam.now.project(p.pos + glam::Vec3::Z * 0.8, r.size.0 as f32 / r.size.1 as f32).unwrap_or_default();
                            pos2(q.x * r.size.0 as f32, q.y * r.size.1 as f32)
                        }
                        None => r.screen(at),
                    };
                    let t = i as f32 / k as f32;
                    let p = from + (to - from) * (t * t * (3.0 - 2.0 * t));
                    r.point(p);
                    r.frame(None);
                }
            }
            "nodes" => {
                if let Some(g) = r.app.shared.lock().as_ref() {
                    let at = glam::vec2(n[0], n[1]);
                    let mut v: Vec<_> = g.world.net.nodes().iter().map(|k| (k.1.pos.distance(at), k.1.pos, k.1.segs().len(), format!("{:?}", k.1.control))).filter(|k| k.0 < n[2]).collect();
                    v.sort_by(|a, b| a.0.total_cmp(&b.0));
                    v.iter().take(n.get(3).map_or(15, |k| *k as usize)).for_each(|k| println!("junction at {:.0} {:.0}, {} roads, {}", k.1.x, k.1.y, k.2, &k.3[..k.3.len().min(40)]));
                }
            }
            "to" => {
                // The pointer goes to a button.
                let (want, secs) = x.rsplit_once(',').unwrap();
                match r.texts.iter().find(|t| t.0 == want).map(|t| t.1.center().to_vec2() * r.ctx.zoom_factor()) {
                    Some(p) => run(r, &format!("glide:{},{},{secs}", p.x, p.y)),
                    None => println!("NO BUTTON: {want}"),
                }
            }
            "quiet" => r.quiet = n[0] > 0.0,
            "tap" => {
                let p = r.mouse.unwrap();
                println!("tap at {}", r.rec.as_ref().map_or(0, |c| c.1));
                for pressed in [true, false] {
                    r.events.push(Event::PointerButton { pos: r.points(p), button: PointerButton::Primary, pressed, modifiers: r.mods });
                    r.frame(None);
                }
            }
            // The city lives on, unseen, until an hour of the day.
            "until" => {
                let shared = r.app.shared.clone();
                let was = std::mem::replace(&mut r.app.speed, 0);
                r.frame(None);
                let t = std::time::Instant::now();
                if let Some(g) = shared.lock().as_mut() {
                    while (n[0] - g.hour_now()).rem_euclid(24.0) > 0.02 {
                        g.step();
                    }
                    let before = shared.snap.lock().unwrap().clone();
                    shared.show(g, Some(&before), 0.05);
                    println!("{:.2} h, {} vehicles, {:.0} s", g.hour_now(), g.traffic.flow.count(), t.elapsed().as_secs_f32());
                }
                r.app.speed = was;
                r.app.toasts.clear();
            }
            "mark" => println!("mark {x} at {}", r.rec.as_ref().map_or(0, |c| c.1)),
            "pace" => r.pace = n[0],
            "speed" => r.app.speed = n[0] as u32,
            "ease" => r.ease = n[0] > 0.0,
            "hours" => r.hours = Some((n[0], n[1])),
            "hide" => r.app.hidden = n[0] > 0.0,
            "hold" => (0..(n[0] as f64 / r.dt).round() as u32).for_each(|_| r.frame(None)),
            "free" => lwr_app::clock::hold(false),
            "glide" => {
                let to = pos2(n[0], n[1]);
                let from = r.mouse.unwrap_or(pos2(r.size.0 as f32 * 0.5, r.size.1 as f32 * 0.6));
                let k = (n[2] as f64 / r.dt).round().max(1.0) as u32;
                for i in 1..=k {
                    let t = i as f32 / k as f32;
                    let t = t * t * (3.0 - 2.0 * t);
                    let p = from + (to - from) * t;
                    r.point(p);
                    r.frame(None);
                }
            }
            "lead" => r.lead = n[0],
            "seed" => match r.nearest(glam::vec2(n[0], n[1])) {
                Some(p) => println!("seed {}, length {}, {:?} {} at {:.0} {:.0}", p.seed, p.len, p.class, lwr_people::names::COLOURS[lwr_people::names::colour(p.class, p.seed)].0, p.pos.x, p.pos.y),
                None => println!("NO VEHICLE"),
            },
            "dress" => {
                // The app looks at the city afresh after a jump in time, so let it do that first, unseen and with the city still.
                let (rec, speed) = (r.rec.take(), std::mem::replace(&mut r.pace, 0.0));
                (0..2).for_each(|_| r.frame(None));
                (r.rec, r.pace) = (rec, speed);
                let v: Vec<&str> = x.trim_start_matches('@').split(';').collect();
                let (a, b) = v[0].split_once(',').unwrap();
                let who = r.nearest(glam::vec2(a.parse().unwrap(), b.parse().unwrap())).expect("a vehicle");
                r.dress = Some((who.id, v[1].parse().unwrap(), v[2].parse().unwrap()));
                r.dressed();
            }
            "find" => {
                let at = glam::vec2(n[0], n[1]);
                let snap = r.app.shared.snap.lock().unwrap().clone();
                let mut v: Vec<_> = snap.pairs.iter().enumerate().map(|(i, p)| (p.1.pos.truncate().distance(at), i, p.1.pos, p.1.dir, format!("{:?} {}", p.1.class, lwr_people::names::COLOURS[lwr_people::names::colour(p.1.class, p.1.seed)].0))).filter(|p| p.0 < n[2]).collect();
                v.sort_by(|a, b| a.0.total_cmp(&b.0));
                v.iter().take(n.get(3).map_or(12, |k| *k as usize)).for_each(|p| println!("vehicle {} at {:.0} {:.0}, going {:.0} degrees, {}", p.1, p.2.x, p.2.y, (-p.3.x).atan2(p.3.y).to_degrees(), p.4));
            }
            // Flights: a smooth line through the given views. `ride` counts places and directions from a vehicle.
            "fly" | "ride" => {
                let mut parts: Vec<&str> = x.split(';').collect();
                let who = (cmd == "ride").then(|| parts.remove(0).trim()).and_then(|i| {
                    let snap = r.app.shared.snap.lock().unwrap().clone();
                    // `@x,y` is the vehicle nearest to a place.
                    if let Some((x, y)) = i.strip_prefix('@').and_then(|p| p.split_once(',')) {
                        let at = glam::vec2(x.parse().unwrap(), y.parse().unwrap());
                        return snap.pairs.iter().min_by(|a, b| a.1.pos.truncate().distance(at).total_cmp(&b.1.pos.truncate().distance(at))).map(|p| p.1.id);
                    }
                    snap.pairs.get(i.parse::<usize>().unwrap()).map(|p| p.1.id)
                });
                let secs: f64 = parts.remove(0).trim().parse().unwrap();
                let keys: Vec<[f32; 7]> = parts
                    .iter()
                    .map(|k| {
                        let v: Vec<f32> = k.split(',').filter_map(|v| v.trim().parse().ok()).collect();
                        let mut o = [0.0; 7];
                        o[..v.len().min(7)].copy_from_slice(&v[..v.len().min(7)]);
                        if who.is_none() {
                            o[2] += r.paint.city.land(glam::vec2(o[0], o[1])).max(0.0);
                        }
                        o
                    })
                    .collect();
                let count = (secs / r.dt).round() as u32;
                lwr_app::clock::hold(true);
                let mut near: Option<(glam::Vec3, f32)> = None;
                let from = r.hours.take();
                let lead = (std::mem::take(&mut r.lead) as f64 / r.dt).round() as u32;
                let mut rec = None;
                r.warmed = lead > 0;
                for i in 0..lead + count {
                    if lead > 0 && i == 0 {
                        rec = r.rec.take();
                    }
                    if lead > 0 && i == lead {
                        r.rec = rec.take();
                    }
                    // The last moments before the first picture are painted too, for smooth edges.
                    r.warm = i < lead && i + 16 >= lead;
                    let t = i.saturating_sub(lead) as f32 / (count - 1).max(1) as f32;
                    let e = if r.ease { t * t * (3.0 - 2.0 * t) } else { t };
                    let mut k = spline(&keys, e);
                    if let Some(id) = who {
                        let p = r.app.pose_of(id);
                        if let Some(p) = p {
                            let way = (-p.dir.x).atan2(p.dir.y);
                            let (at, w) = near.unwrap_or((p.pos, way));
                            let turn = (way - w + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
                            let f = 1.0 - (-r.dt as f32 * 2.2).exp();
                            // Close behind the car, slower to turn.
                            near = Some((at + (p.pos - at) * (1.0 - (-r.dt as f32 * 14.0).exp()), w + turn * f));
                        }
                        let Some((at, w)) = near else { break };
                        let (s, c) = w.sin_cos();
                        k = [at.x + c * k[0] - s * k[1], at.y + s * k[0] + c * k[1], at.z + k[2], k[3] + w.to_degrees(), k[4], k[5], k[6]];
                    }
                    if let Some((a, b)) = from {
                        let w = r.app.sky.map_or(lwr_core::Weather::Clear, |s| s.1);
                        r.app.sky = Some(((a + (b - a) * t).rem_euclid(24.0), w));
                    }
                    r.at(k);
                    r.frame(None);
                }
            }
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
            // Sideways, for a row of cards under the pointer (`over:words` puts it there).
            "pan" => {
                r.events.push(Event::MouseWheel { unit: egui::MouseWheelUnit::Point, delta: vec2(-n[0], 0.0), phase: egui::TouchPhase::Move, modifiers: Modifiers::NONE, source: egui::MouseWheelSource::Wheel });
                (0..30).for_each(|_| r.frame(None));
            }
            "over" => match r.texts.iter().find(|t| t.0 == x).map(|t| t.1.center()) {
                Some(p) => {
                    r.events.push(Event::PointerMoved(p));
                    r.frame(None);
                }
                None => println!("NO BUTTON: {x}"),
            },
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
                    g.money.balance = lwr_core::Money::from_f64(n.first().map_or(1e9, |v| *v as f64));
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
