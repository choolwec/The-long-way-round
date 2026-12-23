//! Pictures of the detailed models with the game's own renderer, and a table of their sizes.
//! `models out-dir name name ...` or `models out-dir folder:vehicles`. No names: the table only.
//! Every model gets one picture: close, near and far side by side. YAW turns them (degrees); HOUR sets the time, with lights on after 19.
use glam::{Vec2, vec2, vec3};
use lwr_render::assets::{self, CLOSE, FAR, NEAR};
use lwr_render::*;
use wgpu::*;

const SIZE: (u32, u32) = (1280, 640);

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    println!("{:<12}{:<26}{:>8}{:>8}{:>8}{:>9}  size", "folder", "name", "close", "near", "far", "kB");
    for (g, n, b) in assets::FILES {
        let Ok(l) = assets::read(b) else {
            println!("{g:<12}{n:<26} cannot be read");
            continue;
        };
        let (lo, hi) = assets::bounds(&l[NEAR]);
        let t = [CLOSE, NEAR, FAR].map(|k| l[k].i.len() / 3);
        println!("{g:<12}{n:<26}{:>8}{:>8}{:>8}{:>9}  {:.1} x {:.1} x {:.1} m", t[0], t[1], t[2], b.len() / 1024, hi.x - lo.x, hi.y - lo.y, hi.z - lo.z);
        assets::faults(g, n, b).iter().for_each(|f| println!("    WRONG: {f}"));
    }
    if a.len() < 2 {
        return;
    }
    let inst = Instance::default();
    let ad = pollster::block_on(inst.request_adapter(&RequestAdapterOptions::default())).expect("no graphics adapter: install mesa-vulkan-drivers");
    let (dev, queue) = pollster::block_on(ad.request_device(&DeviceDescriptor::default())).unwrap();
    let fmt = TextureFormat::Rgba8Unorm;
    let mut r = Renderer::new(dev, queue, fmt);
    r.quality.scale = 1.0;
    r.stage();
    let tex = r.device.create_texture(&TextureDescriptor { label: None, size: Extent3d { width: SIZE.0, height: SIZE.1, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: fmt, usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_SRC, view_formats: &[] });
    let view = tex.create_view(&Default::default());
    let kit = assets::kit();
    let wanted = |g: &str, n: &str| a[1..].iter().any(|x| x == n || x.strip_prefix("folder:") == Some(g));
    let turn: f32 = std::env::var("YAW").ok().and_then(|x| x.parse().ok()).unwrap_or(35.0);
    let hour: f32 = std::env::var("HOUR").ok().and_then(|x| x.parse().ok()).unwrap_or(14.5);
    for (g, name, b) in assets::FILES.iter().filter(|f| wanted(f.0, f.1)) {
        let Ok(l) = assets::read(b) else { continue };
        let (lo, hi) = assets::bounds(&l[NEAR]);
        let wide = (hi - lo).max_element().max(0.6);
        // Variants of a model share its number, so show the file itself by its place among them.
        let (m, sort) = match assets::model_of(name) {
            Some(m) => (m as usize, assets::FILES.iter().filter(|f| assets::model_of(f.1) == Some(m) && f.1 < *name).count()),
            None => (Model::COUNT + assets::prop(name).unwrap() as usize, 0),
        };
        r.only = Some(sort);
        let mut sc = Scene::default();
        sc.clear();
        sc.models.resize_with(Model::COUNT + kit.props.len(), Default::default);
        let yaw = 100f32.to_radians();
        let cam = Camera { target: vec3(0.0, 0.0, (hi.z.max(0.0)) * 0.45), yaw, pitch: 17f32.to_radians(), distance: wide * 2.9 };
        let side = cam.ray(vec2(0.9, 0.0), 2.0).truncate() - cam.ray(vec2(-0.9, 0.0), 2.0).truncate();
        let side = side.normalize();
        for (k, level) in [CLOSE, NEAR, FAR].into_iter().enumerate() {
            let at = side * (k as f32 - 1.0) * wide * 1.35;
            let d = Vec2::from_angle(turn.to_radians());
            let i = Inst { pos: [at.x, at.y, 0.02], scale: 1.0, dir: d.to_array(), pitch: 0.0, flags: if hour > 19.0 { 1 | 8 | 512 } else { 512 }, col: if *g == "trees" { [128, 128, 114, 255] } else { [178, 52, 44, 255] } };
            sc.models[m][level].push(i);
        }
        let v = View { camera: cam, time: 100.0, hour, ..Default::default() };
        r.cut();
        for _ in 0..12 {
            let mut e = r.device.create_command_encoder(&Default::default());
            r.draw(&mut e, &view, SIZE, &v, &sc);
            r.queue.submit([e.finish()]);
        }
        let stride = SIZE.0 * 4;
        let buf = r.device.create_buffer(&BufferDescriptor { label: None, size: (stride * SIZE.1) as u64, usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false });
        let mut e = r.device.create_command_encoder(&Default::default());
        e.copy_texture_to_buffer(tex.as_image_copy(), TexelCopyBufferInfo { buffer: &buf, layout: TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(stride), rows_per_image: None } }, tex.size());
        r.queue.submit([e.finish()]);
        buf.slice(..).map_async(MapMode::Read, |x| x.unwrap());
        r.device.poll(PollType::wait_indefinitely()).unwrap();
        let px = buf.slice(..).get_mapped_range().unwrap().to_vec();
        std::fs::create_dir_all(&a[0]).unwrap();
        let f = std::fs::File::create(format!("{}/{name}.png", a[0])).unwrap();
        let mut p = png::Encoder::new(std::io::BufWriter::new(f), SIZE.0, SIZE.1);
        p.set_color(png::ColorType::Rgba);
        p.write_header().unwrap().write_image_data(&px).unwrap();
        println!("{}/{name}.png", a[0]);
    }
}
