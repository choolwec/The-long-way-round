//! Small helpers over wgpu.
use bytemuck::Pod;

/// A buffer that grows when it has to.
pub struct Bag {
    pub buf: wgpu::Buffer,
    usage: wgpu::BufferUsages,
    pub count: u32,
}
impl Bag {
    pub fn new(d: &wgpu::Device, usage: wgpu::BufferUsages, bytes: u64) -> Self {
        let usage = usage | wgpu::BufferUsages::COPY_DST;
        Self { buf: d.create_buffer(&wgpu::BufferDescriptor { label: None, size: bytes.max(64), usage, mapped_at_creation: false }), usage, count: 0 }
    }
    /// Returns true when the buffer was replaced.
    pub fn set<T: Pod>(&mut self, d: &wgpu::Device, q: &wgpu::Queue, v: &[T]) -> bool {
        let bytes: &[u8] = bytemuck::cast_slice(v);
        let need = (bytes.len() as u64).next_multiple_of(4);
        let grow = need > self.buf.size();
        if grow {
            *self = Self::new(d, self.usage, need * 3 / 2);
        }
        if !bytes.is_empty() {
            q.write_buffer(&self.buf, 0, bytes);
        }
        self.count = v.len() as u32;
        grow
    }
}
pub fn fixed<T: Pod>(d: &wgpu::Device, q: &wgpu::Queue, usage: wgpu::BufferUsages, v: &[T]) -> Bag {
    let mut b = Bag::new(d, usage, std::mem::size_of_val(v) as u64);
    b.set(d, q, v);
    b
}

pub fn target(d: &wgpu::Device, w: u32, h: u32, format: wgpu::TextureFormat) -> wgpu::TextureView {
    let t = d.create_texture(&wgpu::TextureDescriptor {
        label: None,
        size: wgpu::Extent3d { width: w.max(1), height: h.max(1), depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
    });
    t.create_view(&Default::default())
}

/// Tiling noise in four channels with a full set of smaller copies.
pub fn noise(d: &wgpu::Device, q: &wgpu::Queue) -> wgpu::TextureView {
    use rayon::prelude::*;
    const S: usize = 512;
    let value = |seed: u64, x: f32, y: f32, period: i64| -> f32 {
        let (xi, yi) = (x.floor() as i64, y.floor() as i64);
        let (fx, fy) = (x - xi as f32, y - yi as f32);
        let s = |t: f32| t * t * (3.0 - 2.0 * t);
        let at = |i: i64, j: i64| lwr_core::rng::unit(lwr_core::hash3(seed, i.rem_euclid(period) as u64, j.rem_euclid(period) as u64));
        let a = at(xi, yi) + (at(xi + 1, yi) - at(xi, yi)) * s(fx);
        let b = at(xi, yi + 1) + (at(xi + 1, yi + 1) - at(xi, yi + 1)) * s(fx);
        a + (b - a) * s(fy)
    };
    let mut px: Vec<[f32; 4]> = (0..S * S)
        .into_par_iter()
        .map(|k| {
            let (x, y) = ((k % S) as f32 / S as f32, (k / S) as f32 / S as f32);
            let f = |seed: u64, base: i64, oct: u32| {
                let (mut s, mut a, mut p, mut w) = (0.0, 0.5, base, 0.0);
                for o in 0..oct {
                    s += value(seed + o as u64, x * p as f32, y * p as f32, p) * a;
                    w += a;
                    a *= 0.6;
                    p *= 2;
                }
                // Stretch towards the full range.
                (((s / w) - 0.5) * 1.7 + 0.5).clamp(0.0, 1.0)
            };
            [f(1, 8, 6), f(20, 6, 5), f(40, 4, 6), f(60, 16, 4)]
        })
        .collect();
    let levels = 10;
    let t = d.create_texture(&wgpu::TextureDescriptor {
        label: Some("noise"),
        size: wgpu::Extent3d { width: S as u32, height: S as u32, depth_or_array_layers: 1 },
        mip_level_count: levels,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    });
    let mut s = S;
    for l in 0..levels {
        let bytes: Vec<u8> = px.iter().flat_map(|p| p.map(|x| (x * 255.0) as u8)).collect();
        q.write_texture(wgpu::TexelCopyTextureInfo { texture: &t, mip_level: l, origin: wgpu::Origin3d::ZERO, aspect: wgpu::TextureAspect::All }, &bytes, wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(s as u32 * 4), rows_per_image: None }, wgpu::Extent3d { width: s as u32, height: s as u32, depth_or_array_layers: 1 });
        let h = (s / 2).max(1);
        px = (0..h * h)
            .map(|k| {
                let (x, y) = (k % h * 2, k / h * 2);
                let mut o = [0.0; 4];
                for (i, j) in [(0, 0), (1, 0), (0, 1), (1, 1)] {
                    let p = px[(y + j).min(s - 1) * s + (x + i).min(s - 1)];
                    (0..4).for_each(|c| o[c] += p[c] * 0.25);
                }
                o
            })
            .collect();
        s = h;
    }
    t.create_view(&Default::default())
}
