//! The window, the graphics device and the watch kept over frame times.
use crate::app::{App, Ask, Screen};
use crate::files::{Files, NAME};
use crate::settings::{Act, Settings};
use crate::trial::Trial;
use egui::{Context, FullOutput};
use lwr_audio::Audio;
use lwr_render::Renderer;
use std::sync::Arc;
use std::time::{Duration, Instant};
use wgpu::*;
use winit::application::ApplicationHandler;
use winit::event::{ElementState, WindowEvent};
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::keyboard::PhysicalKey;
use winit::window::{Fullscreen, Icon, Window, WindowId};

/// Draws the city and the interface into any picture, on screen or off.
pub struct Painter {
    pub city: Renderer,
    ui: egui_wgpu::Renderer,
}
impl Painter {
    pub fn new(device: Device, queue: Queue, format: TextureFormat) -> Self {
        let ui = egui_wgpu::Renderer::new(&device, format, Default::default());
        Self { city: Renderer::new(device, queue, format), ui }
    }
    pub fn paint(&mut self, out: &TextureView, size: (u32, u32), app: &App, ctx: &Context, full: &mut FullOutput) {
        let (device, queue) = (self.city.device.clone(), self.city.queue.clone());
        let mut enc = device.create_command_encoder(&Default::default());
        self.city.draw(&mut enc, out, size, &app.view, &app.scene);
        let ppp = full.pixels_per_point;
        let jobs = ctx.tessellate(std::mem::take(&mut full.shapes), ppp);
        self.textures(full);
        let desc = egui_wgpu::ScreenDescriptor { size_in_pixels: [size.0, size.1], pixels_per_point: ppp };
        let mut extra = self.ui.update_buffers(&device, &queue, &mut enc, &jobs, &desc);
        {
            let pass = enc.begin_render_pass(&RenderPassDescriptor {
                label: Some("interface"),
                color_attachments: &[Some(RenderPassColorAttachment { view: out, resolve_target: None, depth_slice: None, ops: Operations { load: LoadOp::Load, store: StoreOp::Store } })],
                ..Default::default()
            });
            self.ui.render(&mut pass.forget_lifetime(), &jobs, &desc);
        }
        extra.push(enc.finish());
        queue.submit(extra);
        if let Some(t) = &mut self.city.timer {
            t.sent(&device);
        }
        for id in &full.textures_delta.free {
            self.ui.free_texture(id);
        }
    }
    /// Takes in new letters and pictures. Needed for every frame, even one that is not drawn.
    pub fn textures(&mut self, full: &mut FullOutput) {
        for (id, all) in full.textures_delta.set.drain() {
            for d in &all {
                self.ui.update_texture(&self.city.device, &self.city.queue, id, d);
            }
        }
    }
}

/// Lowers the drawing resolution first, then the costly touches, when frames come too slowly, and puts them back when there is room.
/// The number of vehicles is never touched.
pub struct Watch {
    /// 0 is full quality.
    pub step: u32,
    mean: f32,
    slow: f32,
    fast: f32,
    /// Seconds of ease wanted before trying a better picture; doubles when a try fails.
    patience: f32,
    since: f32,
    /// The last change was for the better.
    rose: bool,
}
impl Default for Watch {
    fn default() -> Self {
        Self { step: 0, mean: 0.02, slow: 0.0, fast: 0.0, patience: 6.0, since: 99.0, rose: false }
    }
}
impl Watch {
    const LAST: u32 = 7;
    /// `dt` is the time since the last frame, `work` the part of it spent busy.
    pub fn frame(&mut self, dt: f32, work: f32) {
        self.since += dt;
        // One long hitch, such as a rebuilt town, says nothing about the usual pace.
        self.mean += (dt.min(0.12) - self.mean) * 0.06;
        if self.mean > 1.0 / 31.0 {
            self.slow += dt;
            self.fast = 0.0;
        } else if self.mean < 1.0 / 45.0 && work < 0.75 * self.mean {
            self.fast += dt;
            self.slow = 0.0;
        } else {
            self.slow = 0.0;
            self.fast = 0.0;
        }
        if self.slow > 1.2 && self.step < Self::LAST {
            if self.rose && self.since < 12.0 {
                self.patience = (self.patience * 2.0).min(240.0);
            }
            self.go(self.step + 1);
        } else if self.fast > self.patience && self.step > 0 {
            self.go(self.step - 1);
        }
    }
    fn go(&mut self, s: u32) {
        self.rose = s < self.step;
        self.step = s;
        self.slow = 0.0;
        self.fast = 0.0;
        self.since = 0.0;
    }
    pub fn apply(&self, set: &Settings, height: u32, q: &mut lwr_render::renderer::Quality) {
        let s = if set.adapt { self.step } else { 0 };
        let shrink = [1.0, 0.9, 0.8, 0.72, 0.72, 0.65, 0.65, 0.58][s as usize];
        q.scale = (set.preset.lines() / height.max(1) as f32).min(1.0) * shrink;
        q.occlusion = s < 4;
        q.shadows = if !set.shadows || s >= 7 { 0 } else if s >= 6 { 1024 } else { 2048 };
        q.reach = if s >= 5 { 0.7 } else { 1.0 };
    }
}

/// Reads a finished picture back and writes it as a PNG file.
pub fn save_picture(device: &Device, queue: &Queue, tex: &Texture, path: &std::path::Path) -> Result<(), String> {
    let (w, h) = (tex.width(), tex.height());
    let stride = (w * 4).next_multiple_of(256);
    let buf = device.create_buffer(&BufferDescriptor { label: None, size: (stride * h) as u64, usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false });
    let mut e = device.create_command_encoder(&Default::default());
    e.copy_texture_to_buffer(tex.as_image_copy(), TexelCopyBufferInfo { buffer: &buf, layout: TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(stride), rows_per_image: None } }, tex.size());
    queue.submit([e.finish()]);
    buf.slice(..).map_async(MapMode::Read, |_| {});
    device.poll(PollType::wait_indefinitely()).map_err(|e| e.to_string())?;
    let data = buf.slice(..).get_mapped_range().map_err(|e| e.to_string())?;
    let swap = matches!(tex.format(), TextureFormat::Bgra8Unorm | TextureFormat::Bgra8UnormSrgb);
    let mut px: Vec<u8> = Vec::with_capacity((w * h * 4) as usize);
    for row in data.chunks(stride as usize) {
        for p in row[..w as usize * 4].chunks(4) {
            px.extend(if swap { [p[2], p[1], p[0], 255] } else { [p[0], p[1], p[2], 255] });
        }
    }
    let f = std::fs::File::create(path).map_err(|e| e.to_string())?;
    let mut p = png::Encoder::new(std::io::BufWriter::new(f), w, h);
    p.set_color(png::ColorType::Rgba);
    p.write_header().and_then(|mut x| x.write_image_data(&px)).map_err(|e| e.to_string())
}

/// A window's drawing surface and the graphics card behind it.
pub struct Gear {
    pub adapter: Adapter,
    pub surface: Surface<'static>,
    pub config: SurfaceConfiguration,
    pub device: Device,
    pub queue: Queue,
}
/// `timing` asks for the graphics card's own clock, where it has one.
pub fn open_device(window: &Arc<Window>, vsync: bool, timing: bool) -> Result<Gear, String> {
    // Vulkan first, because that is what the game is tested with.
    let mut said = vec![];
    let found = [Backends::VULKAN, Backends::DX12, Backends::all()].into_iter().find_map(|b| {
        let mut d = InstanceDescriptor::new_without_display_handle_from_env();
        if std::env::var_os("WGPU_BACKEND").is_none() {
            d.backends = b;
        }
        let i = Instance::new(d);
        let surface = i.create_surface(window.clone()).map_err(|e| said.push(e.to_string())).ok()?;
        let o = RequestAdapterOptions { power_preference: PowerPreference::HighPerformance, compatible_surface: Some(&surface), ..Default::default() };
        let ad = pollster::block_on(i.request_adapter(&o)).map_err(|e| said.push(e.to_string())).ok()?;
        let limits = Limits { max_buffer_size: ad.limits().max_buffer_size, ..Limits::default() }.using_resolution(ad.limits());
        let (dev, queue) = pollster::block_on(ad.request_device(&DeviceDescriptor { required_features: ad.features() & if timing { Features::RG11B10UFLOAT_RENDERABLE | Features::TIMESTAMP_QUERY } else { Features::RG11B10UFLOAT_RENDERABLE }, required_limits: limits, ..Default::default() })).map_err(|e| said.push(e.to_string())).ok()?;
        Some((surface, ad, dev, queue))
    });
    let (surface, ad, dev, queue) = found.ok_or_else(|| format!("No graphics card that can run the game was found. Updating the graphics driver usually helps.\n\n{}", said.join("\n")))?;
    let caps = surface.get_capabilities(&ad);
    // The city writes finished colours itself, so the plain formats are the right ones.
    let format = [TextureFormat::Bgra8Unorm, TextureFormat::Rgba8Unorm].into_iter().find(|f| caps.formats.contains(f)).or(caps.formats.first().copied()).ok_or("The screen offers no picture format.")?;
    let size = window.inner_size();
    let mut config = surface.get_default_config(&ad, size.width.max(1), size.height.max(1)).ok_or("The screen cannot be drawn to.")?;
    config.format = format;
    config.view_formats = vec![];
    config.usage = TextureUsages::RENDER_ATTACHMENT | (caps.usages & TextureUsages::COPY_SRC);
    config.present_mode = if vsync { PresentMode::AutoVsync } else { PresentMode::AutoNoVsync };
    config.desired_maximum_frame_latency = 2;
    surface.configure(&dev, &config);
    Ok(Gear { adapter: ad, surface, config, device: dev, queue })
}

struct Live {
    window: Arc<Window>,
    surface: Surface<'static>,
    config: SurfaceConfiguration,
    ctx: Context,
    input: egui_winit::State,
    paint: Painter,
    watch: Watch,
    last: Instant,
    shown: bool,
    trial: Option<Trial>,
}

pub struct Shell {
    app: App,
    trial: Option<(Trial, Option<(u32, u32)>)>,
    live: Option<Live>,
    trouble: Option<String>,
}

impl Live {
    fn new(el: &ActiveEventLoop, app: &App, trial: Option<(Trial, Option<(u32, u32)>)>) -> Result<Self, String> {
        // Leaves room for the title bar and the task bar, whatever the scaling.
        let room = el.primary_monitor().map_or((1280.0, 720.0), |m| (m.size().width as f64 / m.scale_factor() * 0.94, m.size().height as f64 / m.scale_factor() * 0.86));
        let mut at = Window::default_attributes().with_title(NAME).with_inner_size(winit::dpi::LogicalSize::new(room.0.clamp(900.0, 1280.0), room.1.clamp(560.0, 720.0))).with_min_inner_size(winit::dpi::LogicalSize::new(900.0, 560.0)).with_visible(false);
        let (px, n) = icon();
        at = at.with_window_icon(Icon::from_rgba(px, n, n).ok());
        if let Some((w, h)) = trial.as_ref().and_then(|t| t.1) {
            at = at.with_inner_size(winit::dpi::PhysicalSize::new(w, h));
        }
        if app.set.full_screen {
            at = at.with_fullscreen(Some(Fullscreen::Borderless(None)));
        }
        let window = Arc::new(el.create_window(at).map_err(|e| format!("The window could not be opened: {e}"))?);
        let Gear { adapter, surface, config, device: dev, queue } = open_device(&window, app.set.vsync, trial.is_some())?;
        let format = config.format;
        lwr_render::assets::use_detail(app.set.detailed);
        let ctx = Context::default();
        let side = dev.limits().max_texture_dimension_2d as usize;
        let input = egui_winit::State::new(ctx.clone(), egui::ViewportId::ROOT, &window, Some(window.scale_factor() as f32), None, Some(side));
        let mut paint = Painter::new(dev, queue, format);
        let trial = trial.map(|(mut t, _)| {
            let i = adapter.get_info();
            t.title(&format!("{} ({}, {})", i.name, i.backend, i.driver_info), (config.width, config.height));
            paint.city.timer = lwr_render::timer::Timer::new(&paint.city.device, &paint.city.queue);
            t
        });
        Ok(Self { window, surface, config, ctx, input, paint, watch: Default::default(), last: Instant::now(), shown: false, trial })
    }
    fn configure(&mut self) {
        let s = self.window.inner_size();
        (self.config.width, self.config.height) = (s.width.max(1), s.height.max(1));
        self.surface.configure(&self.paint.city.device, &self.config);
    }
    fn draw(&mut self, app: &mut App) {
        let start = Instant::now();
        let dt = (start - self.last).as_secs_f32();
        self.last = start;
        let mode = if app.set.vsync { PresentMode::AutoVsync } else { PresentMode::AutoNoVsync };
        if mode != self.config.present_mode {
            self.config.present_mode = mode;
            self.configure();
        }
        if app.set.full_screen != self.window.fullscreen().is_some() {
            self.window.set_fullscreen(app.set.full_screen.then_some(Fullscreen::Borderless(None)));
        }
        if let Some(t) = &mut self.trial {
            t.before(app);
        }
        self.watch.apply(&app.set, self.config.height, &mut self.paint.city.quality);
        if let Some(t) = &self.trial {
            t.quality(&mut self.paint.city.quality);
        }
        let raw = self.input.take_egui_input(&self.window);
        let mut full = app.frame(&self.ctx, raw, &mut self.paint.city);
        self.input.handle_platform_output(&self.window, std::mem::take(&mut full.platform_output));
        let asked = Instant::now();
        let got = self.surface.get_current_texture();
        let wait = asked.elapsed().as_secs_f32();
        let frame = match got {
            CurrentSurfaceTexture::Success(t) => t,
            CurrentSurfaceTexture::Suboptimal(t) => {
                drop(t);
                return self.configure();
            }
            CurrentSurfaceTexture::Outdated | CurrentSurfaceTexture::Lost => return self.configure(),
            _ => {
                // Minimised, or another program has the screen.
                std::thread::sleep(Duration::from_millis(30));
                return;
            }
        };
        let view = frame.texture.create_view(&Default::default());
        self.paint.paint(&view, (self.config.width, self.config.height), app, &self.ctx, &mut full);
        for a in std::mem::take(&mut app.asks) {
            match a {
                Ask::Picture => {
                    let p = app.files.next_picture();
                    let ok = if self.config.usage.contains(TextureUsages::COPY_SRC) { save_picture(&self.paint.city.device, &self.paint.city.queue, &frame.texture, &p) } else { Err("this screen does not allow it".into()) };
                    match ok {
                        Ok(()) => app.toast(format!("Picture saved in {}.", p.parent().unwrap().display()), false),
                        Err(e) => app.toast(format!("The picture could not be saved: {e}"), true),
                    }
                }
                Ask::Quit => app.quit = true,
            }
        }
        // Waiting for the screen is not work.
        let work = start.elapsed().as_secs_f32();
        self.paint.city.queue.present(frame);
        if !self.shown {
            self.shown = true;
            self.window.set_visible(true);
            self.window.focus_window();
        }
        if let Some(t) = &mut self.trial {
            t.after(app, &mut self.paint.city, dt, work - wait);
        }
        if app.screen == Screen::Play && dt < 0.5 {
            self.watch.frame(dt, work);
        }
    }
}

impl ApplicationHandler for Shell {
    fn resumed(&mut self, el: &ActiveEventLoop) {
        if self.live.is_none() {
            match Live::new(el, &self.app, self.trial.take()) {
                Ok(l) => {
                    l.window.request_redraw();
                    // Hidden windows are not asked to draw on Windows, so show it at once there.
                    l.window.set_visible(true);
                    self.live = Some(l);
                }
                Err(e) => {
                    self.trouble = Some(e);
                    el.exit();
                }
            }
        }
    }
    fn window_event(&mut self, el: &ActiveEventLoop, _: WindowId, ev: WindowEvent) {
        let Some(l) = &mut self.live else { return };
        match &ev {
            WindowEvent::RedrawRequested => {
                l.draw(&mut self.app);
                if self.app.quit && self.app.close() {
                    if let Some(t) = &l.trial {
                        println!("{}", t.out);
                        let _ = std::fs::write(self.app.files.root.join("bench.md"), &t.out);
                    }
                    el.exit();
                    return;
                }
                l.window.request_redraw();
                return;
            }
            WindowEvent::CloseRequested => {
                if self.app.close() {
                    el.exit();
                }
                return;
            }
            WindowEvent::Resized(_) => l.configure(),
            WindowEvent::KeyboardInput { event, .. } if event.state == ElementState::Pressed && !event.repeat => {
                // Full screen must work even while a text box has the keyboard.
                let full = self.app.set.key(Act::Full);
                if let PhysicalKey::Code(c) = event.physical_key
                    && format!("{c:?}").trim_start_matches("Key").trim_start_matches("Digit") == full.key.name()
                    && self.app.open.rebind.is_none()
                    && (full.key.name().len() > 1 || !l.ctx.text_edit_focused())
                {
                    self.app.set.full_screen = !self.app.set.full_screen;
                    self.app.save_settings();
                }
            }
            _ => {}
        }
        let _ = l.input.on_window_event(&l.window, &ev);
    }
    fn about_to_wait(&mut self, _: &ActiveEventLoop) {
        if let Some(l) = &self.live {
            self.app.set_away(l.window.is_minimized() == Some(true));
            l.window.request_redraw();
        }
    }
}

/// The small picture for the window and the task bar.
pub fn icon() -> (Vec<u8>, u32) {
    let (s, px) = crate::brand::unpack(include_bytes!("../assets/brand/icon64.png"));
    (px, s[0] as u32)
}

/// How the game was asked to start.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Start {
    pub play: bool,
    pub launcher: bool,
    pub safe: bool,
    pub load: Option<std::path::PathBuf>,
    /// A city to measure the speed with.
    pub bench: Option<std::path::PathBuf>,
    pub seconds: Option<u32>,
    pub only: String,
    pub size: Option<(u32, u32)>,
}
impl Start {
    pub fn read(args: impl Iterator<Item = String>) -> Self {
        let mut s = Self::default();
        let mut args = args.peekable();
        while let Some(a) = args.next() {
            match a.as_str() {
                "--play" => s.play = true,
                "--launcher" => s.launcher = true,
                "--safe" => (s.safe, s.play) = (true, true),
                "--load" => (s.load, s.play) = (args.next().map(Into::into), true),
                "--bench" => (s.bench, s.play) = (args.next().map(Into::into), true),
                "--seconds" => s.seconds = args.next().and_then(|n| n.parse().ok()),
                "--only" => s.only = args.next().unwrap_or_default(),
                "--size" => s.size = args.next().and_then(|t| t.split_once('x').and_then(|(a, b)| Some((a.parse().ok()?, b.parse().ok()?)))),
                // A saved city opened from the file window.
                f if f.to_lowercase().ends_with(".lwr") => (s.load, s.play) = (Some(f.into()), true),
                _ => {}
            }
        }
        s
    }
}

/// Opens the launcher, or the game itself.
pub fn main() {
    let start = Start::read(std::env::args().skip(1));
    let skip = Settings::load(&Files::find().root).skip_launcher;
    if !start.play && (start.launcher || !skip) && crate::launch::run() {
        return;
    }
    if !run(start) {
        // The launcher takes this as a sign to offer help.
        std::process::exit(3);
    }
}

/// Opens the game and runs until the player leaves. False when it ended badly.
pub fn run(start: Start) -> bool {
    let files = if start.bench.is_some() { Files::at(std::env::temp_dir().join("lwr-bench")) } else { Files::find() };
    let log = files.root.join("crash.txt");
    let usual = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |i| {
        let _ = std::fs::write(&log, format!("{NAME} {}\n{i}\n{}", env!("CARGO_PKG_VERSION"), std::backtrace::Backtrace::force_capture()));
        usual(i);
    }));
    // Two games at once would write over each other's cities.
    let lock = std::fs::File::create(files.root.join("running.lock"));
    if let Ok(f) = &lock
        && matches!(f.try_lock(), Err(std::fs::TryLockError::WouldBlock))
    {
        rfd::MessageDialog::new().set_level(rfd::MessageLevel::Info).set_title(NAME).set_description("The game is already open. Look for it on the task bar.").show();
        return true;
    }
    let mut app = App::new(files, if start.bench.is_some() { Audio::silent() } else { Audio::start() });
    let trial = start.bench.as_ref().map(|_| {
        app.set = Settings { adapt: false, vsync: false, tutorial_done: true, autosave: 0, full_screen: start.size.is_none(), detailed: std::env::var("LWR_DETAIL").as_deref() != Ok("0"), ..Default::default() };
        (Trial::new(start.seconds.unwrap_or(20) as f32, &start.only), start.size)
    });
    if start.safe {
        app.safe_mode();
    }
    match start.load.or(start.bench) {
        Some(p) => app.begin_load(p),
        None => {
            app.intro = (!start.safe && !app.set.calm).then_some(0.0);
            app.open_title();
        }
    }
    app.start_music();
    let say = |t: &str| {
        rfd::MessageDialog::new().set_level(rfd::MessageLevel::Error).set_title(NAME).set_description(t).show();
    };
    let el = match EventLoop::new() {
        Ok(e) => e,
        Err(e) => {
            say(&format!("The game could not start: {e}"));
            return false;
        }
    };
    el.set_control_flow(ControlFlow::Poll);
    let mut shell = Shell { app, trial, live: None, trouble: None };
    let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| el.run_app(&mut shell)));
    match r {
        Ok(Ok(())) => {}
        Ok(Err(e)) => shell.trouble = Some(format!("The game stopped: {e}")),
        Err(_) => {
            // The city is held apart from the window, so it can still be saved.
            let ok = shell.app.rescue();
            shell.trouble = Some(format!("The game has stopped because of a fault. {} Details are in crash.txt in {}.", if ok { "Your city was saved as a rescued copy." } else { "" }, shell.app.files.root.display()));
        }
    }
    if let Some(t) = &shell.trouble {
        say(t);
    }
    shell.trouble.is_none()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ways_to_start() {
        let s = |a: &[&str]| Start::read(a.iter().map(|x| x.to_string()));
        assert_eq!(s(&[]), Start::default());
        assert!(s(&["--safe"]).play && s(&["--safe"]).safe);
        assert_eq!(s(&["--play", "--load", "a b.lwr"]).load, Some("a b.lwr".into()));
        assert_eq!(s(&["C:\\x\\My city.LWR"]).load, Some("C:\\x\\My city.LWR".into()));
    }
    #[test]
    fn a_slow_computer_gets_a_smaller_picture_and_a_fast_one_gets_it_back() {
        let mut w = Watch::default();
        for _ in 0..200 {
            w.frame(0.05, 0.05);
        }
        assert!(w.step >= 3, "{}", w.step);
        let low = w.step;
        for _ in 0..60 * 120 {
            w.frame(1.0 / 60.0, 0.006);
        }
        assert!(w.step < low);
        let mut q = lwr_render::renderer::Quality::default();
        w.step = Watch::LAST;
        w.apply(&Settings::default(), 1080, &mut q);
        assert!(q.scale > 0.35 && q.shadows == 0);
    }
}
