//! Measures the processor's share of a frame, without the graphics card: `pace save.lwr [vehicles] [seconds]`.
//! Raises demand until the wanted number of vehicles is on the road, then times steps and frames.
use lwr_app::app::{App, Screen};
use lwr_app::files::Files;
use std::time::Instant;
use wgpu::*;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let want: usize = a.get(2).map_or(10_000, |s| s.parse().unwrap());
    let mut g = lwr_city::Game::load(&std::fs::read(&a[1]).unwrap()).unwrap();
    g.tuning.max_vehicles = want as u32;
    let t = Instant::now();
    g.traffic.demand = 12.0;
    while g.traffic.flow.count() < want * 97 / 100 && t.elapsed().as_secs() < 40 {
        g.step();
        g.traffic.demand = 12.0;
    }
    println!("{} vehicles after {:.0} s", g.traffic.flow.count(), t.elapsed().as_secs_f32());
    let mut s: Vec<f32> = (0..200)
        .map(|_| {
            let t = Instant::now();
            g.step();
            t.elapsed().as_secs_f32() * 1000.0
        })
        .collect();
    s.sort_by(f32::total_cmp);
    println!("step: median {:.1} ms, 95th {:.1} ms, worst {:.1} ms", s[100], s[190], s[199]);
    let i = Instance::default();
    let ad = pollster::block_on(i.request_adapter(&Default::default())).expect("graphics");
    let (dev, queue) = pollster::block_on(ad.request_device(&Default::default())).unwrap();
    let mut r = lwr_render::Renderer::new(dev, queue, TextureFormat::Rgba8Unorm);
    let mut app = App::new(Files::at(std::env::temp_dir().join("lwr-pace")), lwr_audio::Audio::silent());
    app.set.tutorial_done = true;
    app.shared.put(g);
    app.screen = Screen::Settling;
    let ctx = egui::Context::default();
    let mut n = vec![];
    let start = Instant::now();
    while start.elapsed().as_secs_f32() < a.get(3).map_or(8.0, |s| s.parse().unwrap()) {
        let raw = egui::RawInput { screen_rect: Some(egui::Rect::from_min_size(egui::Pos2::ZERO, egui::vec2(1920.0, 1080.0))), time: Some(start.elapsed().as_secs_f64()), ..Default::default() };
        let t = Instant::now();
        let full = app.frame(&ctx, raw, &mut r);
        let _ = ctx.tessellate(full.shapes, 1.0);
        n.push(t.elapsed().as_secs_f32() * 1000.0);
        std::thread::sleep(std::time::Duration::from_millis(8));
    }
    n.remove(0);
    n.sort_by(f32::total_cmp);
    println!("frame, processor only: median {:.1} ms, 95th {:.1} ms, worst {:.1} ms, city step {:.1} ms", n[n.len() / 2], n[n.len() * 95 / 100], n[n.len() - 1], app.shared.step_ms());
    app.shared.stop();
}
