//! Draws pictures of a city without a window: `shot save.lwr out-dir name:x,y,yaw,pitch,distance,hour,weather[,overlay] ...`
//! Angles are in degrees; weather is 0 clear, 1 overcast, 2 rain, 3 fog.
use glam::vec2;
use lwr_city::*;
use lwr_render::*;
use wgpu::*;

const SIZE: (u32, u32) = (1280, 720);

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let game = if a[1] == "new" {
        let mut g = Game::new(3, Difficulty::presets()[1].clone(), Default::default());
        g.warm_up();
        g
    } else {
        Game::load(&std::fs::read(&a[1]).unwrap()).unwrap()
    };
    if a.len() < 4 {
        for (n, d) in game.worst_junctions(12) {
            println!("{} at {:.0}, {d:.1}, {} arms", game.world.node_name(n), game.world.net.node(n).pos, game.graph.junction(n).map_or(0, |j| j.arms.len()));
        }
        for s in &game.world.area_seeds {
            println!("{s:?}");
        }
        return;
    }
    let inst = Instance::default();
    let ad = pollster::block_on(inst.request_adapter(&RequestAdapterOptions::default())).expect("no graphics adapter");
    let (dev, queue) = pollster::block_on(ad.request_device(&DeviceDescriptor::default())).unwrap();
    let fmt = TextureFormat::Rgba8Unorm;
    let mut r = Renderer::new(dev, queue, fmt);
    r.quality.scale = 1.0;
    r.quality.occlusion = std::env::var("NO_AO").is_err();
    if std::env::var("NO_SHADOW").is_ok() {
        r.quality.shadows = 0;
    }
    let t = std::time::Instant::now();
    r.set_world(&game.world, &game.graph, game.now());
    println!("city built in {:.2} s", t.elapsed().as_secs_f32());
    let tex = r.device.create_texture(&TextureDescriptor { label: None, size: Extent3d { width: SIZE.0, height: SIZE.1, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: fmt, usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_SRC, view_formats: &[] });
    let view = tex.create_view(&Default::default());
    let aspect = SIZE.0 as f32 / SIZE.1 as f32;
    for s in &a[3..] {
        let (name, nums) = s.split_once(':').unwrap();
        let n: Vec<f32> = nums.split(',').map(|x| x.parse().unwrap()).collect();
        let at = vec2(n[0], n[1]);
        let cam = Camera { target: at.extend(r.land(at)), yaw: n[2].to_radians(), pitch: n[3].to_radians(), distance: n[4] };
        let w = camera::weather([lwr_core::Weather::Clear, lwr_core::Weather::Overcast, lwr_core::Weather::Rain, lwr_core::Weather::Fog][n[6] as usize]);
        let mut v = View { camera: cam, time: 100.0, hour: n[5], weather: w, ..Default::default() };
        if n.get(7).is_some_and(|x| *x > 0.0) {
            v.overlay = 1.0;
            v.zones = 0.6;
        }
        let l = camera::light(v.hour, w.x, w.y, w.z);
        let eye = cam.eye();
        let mut sc = Scene::default();
        sc.clear();
        let poses = scene::poses(&game.traffic.flow, &game.graph, l.night > 0.3);
        for p in &poses {
            sc.vehicle(p, eye, l.night, false);
        }
        let bays: Vec<_> = r.bays(at, 450.0).flat_map(|b| b.iter().copied()).collect();
        sc.parked(&bays, eye, 450.0, |_| 0.6);
        sc.signals(&game.world, &game.graph, &game.traffic.flow, eye);
        sc.stops(&game.world, &game.graph, &game.traffic.transit, eye);
        sc.walkers(&game.world, &game.graph, eye, at, v.time, v.hour, false);
        r.cut();
        let t = std::time::Instant::now();
        // Several frames so the picture settles.
        for _ in 0..8 {
            let mut e = r.device.create_command_encoder(&Default::default());
            r.draw(&mut e, &view, SIZE, &v, &sc);
            r.queue.submit([e.finish()]);
        }
        let stride = (SIZE.0 * 4).next_multiple_of(256);
        let buf = r.device.create_buffer(&BufferDescriptor { label: None, size: (stride * SIZE.1) as u64, usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false });
        let mut e = r.device.create_command_encoder(&Default::default());
        e.copy_texture_to_buffer(tex.as_image_copy(), TexelCopyBufferInfo { buffer: &buf, layout: TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(stride), rows_per_image: None } }, tex.size());
        r.queue.submit([e.finish()]);
        buf.slice(..).map_async(MapMode::Read, |x| x.unwrap());
        r.device.poll(PollType::wait_indefinitely()).unwrap();
        let data = buf.slice(..).get_mapped_range().unwrap();
        let px: Vec<u8> = data.chunks(stride as usize).flat_map(|r| r[..SIZE.0 as usize * 4].to_vec()).collect();
        let f = std::fs::File::create(format!("{}/{name}.png", a[2])).unwrap();
        let mut p = png::Encoder::new(std::io::BufWriter::new(f), SIZE.0, SIZE.1);
        p.set_color(png::ColorType::Rgba);
        p.write_header().unwrap().write_image_data(&px).unwrap();
        println!("{name}: {} triangles, {} draws, {} vehicles, {:.2} s, eye {eye:.0} aspect {aspect:.2}", r.counts.triangles, r.counts.draws, poses.len(), t.elapsed().as_secs_f32());
    }
}
