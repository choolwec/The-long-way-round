//! Owns the GPU side: buffers for the standing city, pipelines and the passes of a frame.
use crate::assets::{self, CLOSE, FAR, NEAR, Placed, SPECK};
use crate::camera::{self, Camera};
use crate::gpu::*;
use crate::ground::{self, Ground};
use crate::houses::{self, Part, Parts, SHAPES};
use crate::mesh::*;
use crate::models::*;
use crate::roads::{LaneVert, Maker, RoadMesh, TreeSpot};
use crate::scene::{Glow, Scene};
use crate::yards::Spot;
use bytemuck::{Pod, Zeroable};
use glam::{Mat4, Vec4};
use lwr_core::geom::Obb;
use lwr_core::grid::Aabb;
use lwr_core::slab::Key;
use lwr_core::*;
use lwr_world::terrain::HALF;
use lwr_world::{AreaMap, LaneGraph, World};
use rayon::prelude::*;
use std::hash::{Hash, Hasher};
use wgpu::*;

const CHUNK: f32 = 500.0;
const CHUNKS: usize = 12;
/// Boxes across, along and up a tree when it is far away.
const SPECKS: Vec3 = vec3(3.0, 3.0, 4.0);
/// Holds the past pictures, which need the finer steps to blend cleanly.
const HDR: TextureFormat = TextureFormat::Rgba16Float;
/// The picture kept from frame to frame. Ten bits a colour, which the shaders squeeze: half the traffic of `HDR`.
const PAST: TextureFormat = TextureFormat::Rgb10a2Unorm;
/// Cards that can draw to it get the scene in half the memory. Nothing reads its alpha.
fn scene_format(d: &Device) -> TextureFormat {
    if d.features().contains(Features::RG11B10UFLOAT_RENDERABLE) { TextureFormat::Rg11b10Ufloat } else { HDR }
}
const DEPTH: TextureFormat = TextureFormat::Depth32Float;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Quality {
    /// Internal size as a share of the window.
    pub scale: f32,
    /// Shadow map size; 0 turns shadows off.
    pub shadows: u32,
    pub occlusion: bool,
    /// Multiplies how far small things are drawn.
    pub reach: f32,
}
impl Default for Quality {
    fn default() -> Self {
        Self { scale: 0.67, shadows: 2048, occlusion: true, reach: 1.0 }
    }
}

/// How the city is looked at this frame.
#[derive(Clone, Debug)]
pub struct View {
    pub camera: Camera,
    /// Seconds since the game was opened, for water, clouds and lamps.
    pub time: f32,
    pub hour: f32,
    /// Cloud, rain and fog, 0 to 1.
    pub weather: Vec3,
    /// Greys the city so overlay colours stand out.
    pub overlay: f32,
    /// Shows the area map on the ground.
    pub zones: f32,
}
impl Default for View {
    fn default() -> Self {
        Self { camera: Camera::default(), time: 0.0, hour: 12.0, weather: Vec3::ZERO, overlay: 0.0, zones: 0.0 }
    }
}

#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable)]
struct Globals {
    view_proj: Mat4,
    inv_view_proj: Mat4,
    prev_view_proj: Mat4,
    still_view_proj: Mat4,
    shadow: [Mat4; 2],
    cam: Vec4,
    sun: Vec4,
    sun_col: Vec4,
    zenith: Vec4,
    horizon: Vec4,
    ground: Vec4,
    screen: Vec4,
    jitter: Vec4,
    misc: Vec4,
    look: Vec4,
    fine: Vec4,
    shade: [Vec4; 2],
}

/// The yards of one chunk, gathered.
#[derive(Default)]
struct Yards {
    key: u64,
    parts: Parts,
    bays: Vec<(Vec3, Vec2)>,
    spots: Vec<Spot>,
    trees: Vec<TreeSpot>,
}

struct Chunk {
    key: u64,
    house_key: u64,
    lo: Vec3,
    hi: Vec3,
    base: [Bag; 2],
    detail: [Bag; 2],
    lanes: [Bag; 2],
    /// Marks of use on the roads, drawn over them near the camera.
    wear: [Bag; 2],
    /// Parts by shape, then far and near.
    parts: [[Bag; 2]; SHAPES],
    trees: [Bag; 3],
    /// Where each variant of a tree starts and ends in its buffer.
    tree_runs: [Vec<std::ops::Range<u32>>; 3],
    props: Bag,
    /// Prop, whether it is drawn from afar, its place in the buffer, and the size of the largest of them, metres.
    prop_runs: Vec<(u16, bool, std::ops::Range<u32>, f32)>,
    /// The same props and detailed trees again, to be sorted by distance when the camera is near:
    /// model, variant, whether it is drawn from any distance.
    loose: [Vec<(usize, usize, bool, Inst)>; 2],
    street_trees: Vec<TreeSpot>,
    street_props: Vec<Placed>,
    /// The road pieces were made again, so the props have to be sent again.
    new_street: bool,
    lamps: Vec<Vec3>,
    pub bays: Vec<(Vec3, Vec2)>,
    houses: Parts,
    yards: Yards,
}

struct Targets {
    scene: TextureView,
    depth: TextureView,
    ao: TextureView,
    history: [TextureView; 2],
    ao_bind: BindGroup,
    shade_bind: BindGroup,
    resolve_bind: [BindGroup; 2],
    final_bind: [BindGroup; 2],
    size: (u32, u32),
    out: (u32, u32),
}

struct Pipes {
    stat: RenderPipeline,
    stat_far: RenderPipeline,
    inst: RenderPipeline,
    facade: RenderPipeline,
    facade_far: RenderPipeline,
    sky: RenderPipeline,
    water: RenderPipeline,
    glow: RenderPipeline,
    lane: RenderPipeline,
    line: RenderPipeline,
    faint: RenderPipeline,
    wear: RenderPipeline,
    rain: RenderPipeline,
    sh_stat: RenderPipeline,
    sh_inst: RenderPipeline,
    sh_facade: RenderPipeline,
    ao: RenderPipeline,
    shade: RenderPipeline,
    resolve: RenderPipeline,
    last: RenderPipeline,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Counts {
    pub triangles: u64,
    pub draws: u32,
}

pub struct Renderer {
    pub device: Device,
    pub queue: Queue,
    pub quality: Quality,
    pub counts: Counts,
    /// Times each pass, while speed is being measured.
    pub timer: Option<crate::timer::Timer>,
    /// Triangles by model and level, when asked for.
    pub tally: Option<std::sync::Mutex<std::collections::BTreeMap<(usize, usize), (u64, u64)>>>,
    /// Draws this variant of everything, for looking at models one by one.
    pub only: Option<usize>,
    pipes: Pipes,
    globals: Buffer,
    bind0: BindGroup,
    layout0: BindGroupLayout,
    noise: TextureView,
    grit: TextureView,
    wrap: Sampler,
    clampy: Sampler,
    cmp: Sampler,
    zone_tex: Texture,
    lane_col: Bag,
    shadow_views: Vec<TextureView>,
    shadow_bind: BindGroup,
    shadow_layout: BindGroupLayout,
    shadow_pick: [BindGroup; 2],
    shadow_size: u32,
    post_layout: BindGroupLayout,
    targets: Option<Targets>,
    flip: usize,
    fresh: bool,
    frame: u32,
    prev: Mat4,
    far_shadow: Option<(Vec3, Vec2, Mat4)>,
    // Standing things.
    chunks: Vec<Chunk>,
    ground: Option<Ground>,
    /// Shape, box, and keys of its contents and of the fields around it.
    tiles: Vec<(Bag, Vec3, Vec3, u64, u64)>,
    tile_ix: Vec<Bag>,
    apron: [Bag; 2],
    water: [Bag; 2],
    wild: Vec<Vec<TreeSpot>>,
    /// What the land and the plots were last fitted to.
    fitted: Fitted,
    shapes: Vec<[Bag; 2]>,
    /// By model, then variant, then level. Props follow the models.
    models: Vec<Vec<[Option<[Bag; 2]>; 4]>>,
    insts: Bag,
    glows: Bag,
    lines: Bag,
    zone_px: Vec<u8>,
}

const fn attr(format: VertexFormat, offset: u64, shader_location: u32) -> VertexAttribute {
    VertexAttribute { format, offset, shader_location }
}
const VERT: [VertexAttribute; 4] = [attr(VertexFormat::Float32x3, 0, 0), attr(VertexFormat::Snorm8x4, 12, 1), attr(VertexFormat::Unorm8x4, 16, 2), attr(VertexFormat::Sint16x2, 20, 3)];
const INST: [VertexAttribute; 6] = [attr(VertexFormat::Float32x3, 0, 4), attr(VertexFormat::Float32, 12, 5), attr(VertexFormat::Float32x2, 16, 6), attr(VertexFormat::Float32, 24, 7), attr(VertexFormat::Uint32, 28, 8), attr(VertexFormat::Unorm8x4, 32, 9)];
const PART: [VertexAttribute; 8] = [attr(VertexFormat::Float32x3, 0, 4), attr(VertexFormat::Float32, 12, 5), attr(VertexFormat::Float32x2, 16, 6), attr(VertexFormat::Float32x2, 24, 7), attr(VertexFormat::Unorm8x4, 32, 8), attr(VertexFormat::Unorm8x4, 36, 9), attr(VertexFormat::Uint32, 40, 10), attr(VertexFormat::Uint32, 44, 11)];
fn buffers(per: u64, step: VertexStepMode, attributes: &[VertexAttribute]) -> Option<VertexBufferLayout<'_>> {
    Some(VertexBufferLayout { array_stride: per, step_mode: step, attributes })
}

/// Marks for noticing which places changed.
#[derive(Default)]
struct Fitted {
    seed: Option<u64>,
    roads: std::collections::HashMap<SegId, (u64, Aabb)>,
    homes: std::collections::HashMap<BuildingId, (u64, Aabb)>,
    cells: Vec<lwr_world::Cell>,
    plots: crate::yards::Plots,
    /// Ground taken by yards at the last call.
    taken: std::collections::HashMap<u64, Aabb>,
}
impl Fitted {
    /// Boxes around everything that is new, gone or different since the last call.
    fn changes(&mut self, w: &World, g: &LaneGraph) -> Vec<Aabb> {
        fn compare<K: Copy + Eq + std::hash::Hash>(old: &mut std::collections::HashMap<K, (u64, Aabb)>, new: std::collections::HashMap<K, (u64, Aabb)>, out: &mut Vec<Aabb>) {
            for (k, (h, b)) in &new {
                match old.get(k) {
                    Some((o, _)) if o == h => {}
                    Some((_, was)) => out.extend([*was, *b]),
                    None => out.push(*b),
                }
            }
            out.extend(old.iter().filter(|(k, _)| !new.contains_key(k)).map(|x| x.1.1));
            *old = new;
        }
        let hash = |f: &dyn Fn(&mut std::collections::hash_map::DefaultHasher)| {
            let mut h = std::collections::hash_map::DefaultHasher::new();
            f(&mut h);
            h.finish()
        };
        let mut out = vec![];
        let roads = w.net.segs().iter().filter_map(|(id, s)| {
            let c = &g.seg(id)?.centre;
            let k = hash(&|h| {
                (s.road, s.structure as u8).hash(h);
                c.points().iter().for_each(|p| p.to_array().map(f32::to_bits).hash(h));
            });
            Some((id, (k, Aabb::of(c.points().iter().map(|p| p.truncate())))))
        });
        compare(&mut self.roads, roads.collect(), &mut out);
        let homes = w.buildings.iter().map(|(id, b)| (id, (hash(&|h| (b.seed, b.obb.c.to_array().map(f32::to_bits)).hash(h)), Aabb::of(b.obb.corners()))));
        compare(&mut self.homes, homes.collect(), &mut out);
        for (i, c) in w.areas.cells.iter().enumerate() {
            if self.cells.get(i) != Some(c) {
                out.push(Aabb::around(AreaMap::centre(i), 55.0));
            }
        }
        self.cells.clone_from(&w.areas.cells);
        if self.seed.replace(w.seed) != Some(w.seed) {
            // Another map: nothing can be kept.
            self.plots.clear();
            out = vec![Aabb::around(Vec2::ZERO, HALF * 1.2)];
        }
        out
    }
}

impl Renderer {
    /// `out` must be a plain format, not an sRGB one: the last pass encodes colours itself.
    pub fn new(device: Device, queue: Queue, out: TextureFormat) -> Self {
        let d = &device;
        let entry = |binding, visibility, ty| BindGroupLayoutEntry { binding, visibility, ty, count: None };
        let both = ShaderStages::VERTEX_FRAGMENT;
        let tex = |depth: bool, dim| BindingType::Texture { sample_type: if depth { TextureSampleType::Depth } else { TextureSampleType::Float { filterable: true } }, view_dimension: dim, multisampled: false };
        let uniform = BindingType::Buffer { ty: BufferBindingType::Uniform, has_dynamic_offset: false, min_binding_size: None };
        let layout0 = d.create_bind_group_layout(&BindGroupLayoutDescriptor {
            label: Some("shared"),
            entries: &[
                entry(0, both, uniform),
                entry(1, both, tex(false, TextureViewDimension::D2)),
                entry(2, both, BindingType::Sampler(SamplerBindingType::Filtering)),
                entry(3, both, BindingType::Sampler(SamplerBindingType::Filtering)),
                entry(4, both, tex(false, TextureViewDimension::D2)),
                entry(5, ShaderStages::VERTEX, BindingType::Buffer { ty: BufferBindingType::Storage { read_only: true }, has_dynamic_offset: false, min_binding_size: None }),
                entry(6, ShaderStages::FRAGMENT, tex(false, TextureViewDimension::D2)),
            ],
        });
        let shadow_layout = d.create_bind_group_layout(&BindGroupLayoutDescriptor { label: Some("shadow"), entries: &[entry(0, ShaderStages::FRAGMENT, tex(true, TextureViewDimension::D2Array)), entry(1, ShaderStages::FRAGMENT, BindingType::Sampler(SamplerBindingType::Comparison))] });
        let pick_layout = d.create_bind_group_layout(&BindGroupLayoutDescriptor { label: Some("shadow pick"), entries: &[entry(0, ShaderStages::VERTEX, uniform)] });
        let post_layout = d.create_bind_group_layout(&BindGroupLayoutDescriptor { label: Some("post"), entries: &[entry(0, ShaderStages::FRAGMENT, tex(false, TextureViewDimension::D2)), entry(1, ShaderStages::FRAGMENT, tex(true, TextureViewDimension::D2)), entry(2, ShaderStages::FRAGMENT, tex(false, TextureViewDimension::D2))] });
        let sampler = |mode, compare| d.create_sampler(&SamplerDescriptor { address_mode_u: mode, address_mode_v: mode, mag_filter: FilterMode::Linear, min_filter: FilterMode::Linear, mipmap_filter: MipmapFilterMode::Linear, compare, ..Default::default() });
        let (wrap, clampy, cmp) = (sampler(AddressMode::Repeat, None), sampler(AddressMode::ClampToEdge, None), sampler(AddressMode::ClampToEdge, Some(CompareFunction::LessEqual)));
        let globals = d.create_buffer(&BufferDescriptor { label: Some("globals"), size: size_of::<Globals>() as u64, usage: BufferUsages::UNIFORM | BufferUsages::COPY_DST, mapped_at_creation: false });
        let (noise, grit) = (noise(d, &queue), grit(d, &queue));
        let zone_tex = d.create_texture(&TextureDescriptor { label: Some("zones"), size: Extent3d { width: 60, height: 60, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: TextureFormat::Rgba8Unorm, usage: TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST, view_formats: &[] });
        let lane_col = Bag::new(d, BufferUsages::STORAGE, 1 << 18);
        let bind0 = Self::shared(d, &layout0, &globals, [&noise, &grit], &wrap, &clampy, &zone_tex, &lane_col);
        let shadow_pick = [0u32, 1].map(|k| {
            let b = fixed(d, &queue, BufferUsages::UNIFORM, &[[k, 0, 0, 0]]);
            d.create_bind_group(&BindGroupDescriptor { label: None, layout: &pick_layout, entries: &[BindGroupEntry { binding: 0, resource: b.buf.as_entire_binding() }] })
        });
        let (shadow_views, shadow_bind) = Self::shadow_maps(d, &shadow_layout, &cmp, 2048);

        // Shaders: one shared head, then each file.
        let common = include_str!("shaders/common.wgsl");
        // Passes that do not read shadows must not declare them.
        let bare = &common[..common.find("@group(1)").unwrap()];
        let helpers = {
            let a = common.find("fn srgb").unwrap();
            let b = common.find("fn sky(").unwrap();
            let c = common.find("fn hash21").unwrap();
            format!("{}{}", &common[a..b], &common[c..])
        };
        let module = |s: String| d.create_shader_module(ShaderModuleDescriptor { label: None, source: ShaderSource::Wgsl(s.into()) });
        let scene = include_str!("shaders/scene.wgsl");
        let facade = include_str!("shaders/facade.wgsl");
        let m_scene = module(format!("{common}{scene}"));
        let m_facade = module(format!("{common}{facade}"));
        let m_extra = module(format!("{common}{}", include_str!("shaders/extra.wgsl")));
        let m_post = module(format!("{bare}{helpers}{}", include_str!("shaders/post.wgsl")));
        let shadow_head = format!("{bare}{helpers}{}", include_str!("shaders/shadow.wgsl"));
        let cut = |s: &str| s[..s.find("@vertex").unwrap()].to_string();
        let place = &scene[scene.find("fn place").unwrap()..scene.find("@vertex fn vs_inst").unwrap()];
        let m_sh_scene = module(format!(
            "{shadow_head}{}{place}
            @vertex fn vs_static(v: VIn) -> @builtin(position) vec4f {{ return G.shadow[which.layer.x] * vec4f(v.pos, 1.0); }}
            @vertex fn vs_inst(v: VIn, i: IIn) -> @builtin(position) vec4f {{ return G.shadow[which.layer.x] * vec4f(place(v, i).p, 1.0); }}",
            cut(scene)
        ));
        let m_sh_facade = module(format!("{shadow_head}{}@vertex fn vs(v: VIn, i: PIn) -> @builtin(position) vec4f {{ return G.shadow[which.layer.x] * vec4f(put(v, i).p, 1.0); }}", cut(facade)));

        let lay = |g: &[&BindGroupLayout]| d.create_pipeline_layout(&PipelineLayoutDescriptor { label: None, bind_group_layouts: &g.iter().map(|x| Some(*x)).collect::<Vec<_>>(), immediate_size: 0 });
        let l_scene = lay(&[&layout0, &shadow_layout]);
        let l_shadow = lay(&[&layout0, &pick_layout]);
        let l_post = lay(&[&layout0, &post_layout]);
        let vert = buffers(24, VertexStepMode::Vertex, &VERT);
        let inst = buffers(size_of::<Inst>() as u64, VertexStepMode::Instance, &INST);
        let part = buffers(size_of::<Part>() as u64, VertexStepMode::Instance, &PART);
        let two = |a| [attr(VertexFormat::Float32x3, 0, 0), attr(a, 12, 1)];
        let (lane_a, line_a) = (two(VertexFormat::Uint32), two(VertexFormat::Unorm8x4));
        let water_a = [attr(VertexFormat::Float32x2, 0, 0), attr(VertexFormat::Float32, 8, 1)];
        let glow_a = [attr(VertexFormat::Float32x3, 0, 0), attr(VertexFormat::Float32x2, 12, 1), attr(VertexFormat::Float32x2, 20, 2), attr(VertexFormat::Unorm8x4, 28, 3)];
        let wear_a = [attr(VertexFormat::Float32x3, 0, 0), attr(VertexFormat::Sint16x2, 12, 1), attr(VertexFormat::Sint16x2, 16, 2), attr(VertexFormat::Uint8x4, 20, 3)];
        let add = BlendState { color: BlendComponent { src_factor: BlendFactor::One, dst_factor: BlendFactor::One, operation: BlendOperation::Add }, alpha: BlendComponent::REPLACE };
        let mul = BlendState { color: BlendComponent { src_factor: BlendFactor::Dst, dst_factor: BlendFactor::Zero, operation: BlendOperation::Add }, alpha: BlendComponent { src_factor: BlendFactor::Zero, dst_factor: BlendFactor::One, operation: BlendOperation::Add } };
        #[allow(clippy::too_many_arguments)]
        let pipe = |layout: &PipelineLayout, m: &ShaderModule, vs: &str, fs: Option<&str>, bufs: &[Option<VertexBufferLayout>], format: Option<TextureFormat>, blend: Option<BlendState>, depth: Option<(bool, CompareFunction, i32)>, cull: Option<Face>| {
            let targets = [format.map(|format| ColorTargetState { format, blend, write_mask: ColorWrites::ALL })];
            d.create_render_pipeline(&RenderPipelineDescriptor {
                label: Some(vs),
                layout: Some(layout),
                vertex: VertexState { module: m, entry_point: Some(vs), compilation_options: Default::default(), buffers: bufs },
                primitive: PrimitiveState { cull_mode: cull, ..Default::default() },
                depth_stencil: depth.map(|(write, compare, bias)| DepthStencilState { format: DEPTH, depth_write_enabled: Some(write), depth_compare: Some(compare), stencil: Default::default(), bias: DepthBiasState { constant: bias, slope_scale: if bias != 0 { 2.0 } else { 0.0 }, clamp: 0.0 } }),
                multisample: Default::default(),
                fragment: fs.map(|f| FragmentState { module: m, entry_point: Some(f), compilation_options: Default::default(), targets: &targets }),
                multiview_mask: None,
                cache: None,
            })
        };
        use CompareFunction::*;
        let back = Some(Face::Back);
        let solid = Some((true, GreaterEqual, 0));
        let test = Some((false, GreaterEqual, 0));
        let through = Some((false, Always, 0));
        let cast = Some((true, LessEqual, 1));
        let alpha = Some(BlendState::ALPHA_BLENDING);
        let hdr = Some(scene_format(d));
        let lane_b = [buffers(16, VertexStepMode::Vertex, &lane_a)];
        let line_b = [buffers(16, VertexStepMode::Vertex, &line_a)];
        let pipes = Pipes {
            stat: pipe(&l_scene, &m_scene, "vs_static", Some("fs"), std::slice::from_ref(&vert), hdr, None, solid, back),
            stat_far: pipe(&l_scene, &m_scene, "vs_static", Some("fs_far"), std::slice::from_ref(&vert), hdr, None, solid, back),
            inst: pipe(&l_scene, &m_scene, "vs_inst", Some("fs_thing"), &[vert.clone(), inst.clone()], hdr, None, solid, back),
            facade: pipe(&l_scene, &m_facade, "vs", Some("fs"), &[vert.clone(), part.clone()], hdr, None, solid, back),
            facade_far: pipe(&l_scene, &m_facade, "vs", Some("fs_far"), &[vert.clone(), part.clone()], hdr, None, solid, back),
            sky: pipe(&l_scene, &m_extra, "vs_sky", Some("fs_sky"), &[], hdr, None, test, None),
            water: pipe(&l_scene, &m_extra, "vs_water", Some("fs_water"), &[buffers(12, VertexStepMode::Vertex, &water_a)], hdr, alpha, solid, None),
            glow: pipe(&l_scene, &m_extra, "vs_glow", Some("fs_glow"), &[buffers(32, VertexStepMode::Instance, &glow_a)], hdr, Some(add), test, None),
            lane: pipe(&l_scene, &m_extra, "vs_lane", Some("fs_line"), &lane_b, hdr, alpha, test, None),
            line: pipe(&l_scene, &m_extra, "vs_line", Some("fs_line"), &line_b, hdr, alpha, test, None),
            faint: pipe(&l_scene, &m_extra, "vs_line", Some("fs_faint"), &line_b, hdr, alpha, through, None),
            wear: pipe(&l_scene, &m_extra, "vs_wear", Some("fs_wear"), &[buffers(24, VertexStepMode::Vertex, &wear_a)], hdr, Some(mul), test, None),
            rain: pipe(&l_scene, &m_extra, "vs_rain", Some("fs_rain"), &[], hdr, alpha, test, None),
            sh_stat: pipe(&l_shadow, &m_sh_scene, "vs_static", None, std::slice::from_ref(&vert), None, None, cast, None),
            sh_inst: pipe(&l_shadow, &m_sh_scene, "vs_inst", None, &[vert.clone(), inst], None, None, cast, None),
            sh_facade: pipe(&l_shadow, &m_sh_facade, "vs", None, &[vert, part], None, None, cast, None),
            ao: pipe(&l_post, &m_post, "vs_full", Some("fs_ao"), &[], Some(TextureFormat::R8Unorm), None, None, None),
            shade: pipe(&l_post, &m_post, "vs_full", Some("fs_shade"), &[], hdr, Some(mul), None, None),
            resolve: pipe(&l_post, &m_post, "vs_full", Some("fs_resolve"), &[], Some(PAST), None, None, None),
            last: pipe(&l_post, &m_post, "vs_full", Some("fs_final"), &[], Some(out), None, None, None),
        };
        let mesh = |m: &Mesh| [fixed(d, &queue, BufferUsages::VERTEX, &m.v), fixed(d, &queue, BufferUsages::INDEX, &m.i)];
        let shapes = shape_meshes().iter().map(mesh).collect();
        let kit = assets::kit();
        let levels = |l: &assets::Levels| [0, 1, 2, 3].map(|k: usize| l.get(k).filter(|m| !m.i.is_empty()).map(mesh));
        let plain = crate::models::all();
        let models = (0..Model::COUNT)
            .map(|m| if kit.models[m].is_empty() { vec![[Some(mesh(&plain[m][0])), Some(mesh(&plain[m][1])), None, None]] } else { kit.models[m].iter().map(levels).collect::<Vec<_>>() })
            .enumerate()
            .map(|(m, mut sorts)| {
                if (Model::Acacia as usize..=Model::Palm as usize).contains(&m) {
                    for (s, l) in sorts.iter_mut().zip(&kit.models[m]) {
                        s[SPECK] = Some(mesh(&assets::speck(&l[FAR], SPECKS)));
                    }
                }
                sorts
            })
            .chain(kit.props.iter().map(|p| vec![levels(&p.1)]))
            .collect();
        let v = BufferUsages::VERTEX;
        let pair = || [Bag::new(d, v, 64), Bag::new(d, BufferUsages::INDEX, 64)];
        let tile_ix = Ground::indices().iter().map(|i| fixed(d, &queue, BufferUsages::INDEX, i)).collect();
        let (apron, water) = (pair(), pair());
        let (insts, glows, lines) = (Bag::new(d, v, 1 << 16), Bag::new(d, v, 1 << 14), Bag::new(d, v, 1 << 14));
        Self { pipes, globals, bind0, layout0, noise, grit, wrap, clampy, cmp, zone_tex, lane_col, shadow_views, shadow_bind, shadow_layout, shadow_pick, shadow_size: 2048, post_layout, targets: None, flip: 0, fresh: true, frame: 0, prev: Mat4::IDENTITY, far_shadow: None, chunks: vec![], ground: None, tiles: vec![], tile_ix, apron, water, wild: vec![], fitted: Default::default(), shapes, models, insts, glows, lines, zone_px: vec![], quality: Quality::default(), counts: Default::default(), timer: None, tally: None, only: None, device, queue }
    }
    #[allow(clippy::too_many_arguments)]
    fn shared(d: &Device, l: &BindGroupLayout, g: &Buffer, noise: [&TextureView; 2], wrap: &Sampler, clampy: &Sampler, zones: &Texture, lanes: &Bag) -> BindGroup {
        let z = zones.create_view(&Default::default());
        d.create_bind_group(&BindGroupDescriptor {
            label: Some("shared"),
            layout: l,
            entries: &[
                BindGroupEntry { binding: 0, resource: g.as_entire_binding() },
                BindGroupEntry { binding: 1, resource: BindingResource::TextureView(noise[0]) },
                BindGroupEntry { binding: 2, resource: BindingResource::Sampler(wrap) },
                BindGroupEntry { binding: 3, resource: BindingResource::Sampler(clampy) },
                BindGroupEntry { binding: 4, resource: BindingResource::TextureView(&z) },
                BindGroupEntry { binding: 5, resource: lanes.buf.as_entire_binding() },
                BindGroupEntry { binding: 6, resource: BindingResource::TextureView(noise[1]) },
            ],
        })
    }
    fn shadow_maps(d: &Device, l: &BindGroupLayout, cmp: &Sampler, size: u32) -> (Vec<TextureView>, BindGroup) {
        let t = d.create_texture(&TextureDescriptor { label: Some("shadows"), size: Extent3d { width: size, height: size, depth_or_array_layers: 2 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: DEPTH, usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::TEXTURE_BINDING, view_formats: &[] });
        let layers = (0..2).map(|k| t.create_view(&TextureViewDescriptor { dimension: Some(TextureViewDimension::D2), base_array_layer: k, array_layer_count: Some(1), ..Default::default() })).collect();
        let all = t.create_view(&TextureViewDescriptor { dimension: Some(TextureViewDimension::D2Array), ..Default::default() });
        let bind = d.create_bind_group(&BindGroupDescriptor { label: None, layout: l, entries: &[BindGroupEntry { binding: 0, resource: BindingResource::TextureView(&all) }, BindGroupEntry { binding: 1, resource: BindingResource::Sampler(cmp) }] });
        (layers, bind)
    }

    /// Prepares images for an output size at the current quality.
    fn fit(&mut self, w: u32, h: u32) {
        let s = self.quality.scale.clamp(0.35, 1.0);
        let size = (((w as f32 * s) as u32).max(16), ((h as f32 * s) as u32).max(16));
        if self.targets.as_ref().is_some_and(|t| t.size == size && t.out == (w, h)) {
            return;
        }
        let d = &self.device;
        let scene = target(d, size.0, size.1, scene_format(d));
        let depth = target(d, size.0, size.1, DEPTH);
        let ao = target(d, size.0 / 2, size.1 / 2, TextureFormat::R8Unorm);
        let history = [target(d, w, h, PAST), target(d, w, h, PAST)];
        let bind = |a: &TextureView, c: &TextureView| d.create_bind_group(&BindGroupDescriptor { label: None, layout: &self.post_layout, entries: &[BindGroupEntry { binding: 0, resource: BindingResource::TextureView(a) }, BindGroupEntry { binding: 1, resource: BindingResource::TextureView(&depth) }, BindGroupEntry { binding: 2, resource: BindingResource::TextureView(c) }] });
        self.targets = Some(Targets {
            ao_bind: bind(&self.noise, &self.noise),
            shade_bind: bind(&self.noise, &ao),
            resolve_bind: [bind(&scene, &history[1]), bind(&scene, &history[0])],
            final_bind: [bind(&history[0], &self.noise), bind(&history[1], &self.noise)],
            scene,
            depth,
            ao,
            history,
            size,
            out: (w, h),
        });
        self.fresh = true;
    }

    // ------------------------------------------------------------------ the standing city
    /// Brings meshes up to date with the world. Only parts of the city that changed are rebuilt.
    pub fn set_world(&mut self, w: &World, g: &LaneGraph, now: f64) {
        let first = self.chunks.is_empty();
        let mut segs: Vec<Vec<SegId>> = vec![vec![]; CHUNKS * CHUNKS];
        let mut nodes: Vec<Vec<NodeId>> = vec![vec![]; CHUNKS * CHUNKS];
        let mut homes: Vec<Vec<BuildingId>> = vec![vec![]; CHUNKS * CHUNKS];
        w.net.segs().iter().for_each(|(k, s)| segs[chunk_of(s.curve.at(0.5))].push(k));
        w.net.nodes().iter().for_each(|(k, n)| nodes[chunk_of(n.pos)].push(k));
        w.buildings.iter().for_each(|(k, b)| homes[chunk_of(b.obb.c)].push(k));
        // Roundabout islands: closed one-way loops of ring segments.
        let islands = rings(w);
        let keys: Vec<(u64, u64)> = (0..CHUNKS * CHUNKS)
            .into_par_iter()
            .map(|c| {
                let mut h = std::collections::hash_map::DefaultHasher::new();
                for s in &segs[c] {
                    let x = w.net.seg(*s);
                    (s.slot(), x.road, x.structure as u8, x.no_overtaking, x.parking_removed, x.toll.is_some_and(|t| t.booths), x.toll.is_some()).hash(&mut h);
                    x.ends.iter().for_each(|e| e.gantry.hash(&mut h));
                    if let Some(q) = g.seg(*s) {
                        q.centre.points().iter().for_each(|p| p.to_array().map(f32::to_bits).hash(&mut h));
                        q.trim.map(f32::to_bits).hash(&mut h);
                        for l in q.links.iter().filter(|l| **l != NO_IX) {
                            for x in g.links[*l as usize].lanes.clone() {
                                let lane = &g.lanes[x as usize];
                                (x, lane.solid_right.to_bits(), lane.rule_mask.map(|m| m.0.0)).hash(&mut h);
                                lane.conns.iter().for_each(|c| {
                                    let c = &g.conns[*c as usize];
                                    (c.turn as u8, c.stop, c.rank >= 4).hash(&mut h)
                                });
                            }
                        }
                    }
                }
                for n in &nodes[c] {
                    let x = w.net.node(*n);
                    (x.crossing, x.keep_clear, matches!(x.control, lwr_world::Control::Signals(_))).hash(&mut h);
                    if let Some(j) = g.junction(*n) {
                        j.arms.iter().for_each(|a| (a.seg.slot(), w.net.seg(a.seg).road, a.trim.to_bits()).hash(&mut h));
                        j.conns.iter().for_each(|c| (*c, g.conns[*c as usize].path.end().to_array().map(f32::to_bits)).hash(&mut h));
                    }
                }
                let mut b = std::collections::hash_map::DefaultHasher::new();
                for x in &homes[c] {
                    let o = &w.buildings[*x];
                    (x.slot(), o.seed, o.height.to_bits(), if o.ready > now { ((o.ready - now) * 4.0) as i64 } else { -1 }).hash(&mut b);
                }
                (h.finish(), b.finish())
            })
            .collect();
        let dirty = self.fitted.changes(w, g);
        let urban = |p: Vec2| w.areas.cells[AreaMap::index(p.clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0)))].urban();
        let cuts = w.net.segs().iter().filter(|(_, s)| s.structure == Structure::Tunnel).filter_map(|(id, _)| Some((id, crate::ground::cuts(w, g.seg(id)?, id)))).collect();
        let maker = Maker { net: &w.net, g, terrain: &w.terrain, cuts: &cuts, urban: &urban };
        let stale = |c: usize| self.chunks.get(c).is_none_or(|x| x.key != keys[c].0);
        let worn = detailed();
        let made: Vec<Option<(RoadMesh, ground::Wear)>> = (0..CHUNKS * CHUNKS)
            .into_par_iter()
            .map(|c| {
                stale(c).then(|| {
                    let mut m = RoadMesh::default();
                    segs[c].iter().for_each(|s| maker.segment(*s, &mut m));
                    nodes[c].iter().for_each(|n| maker.junction(*n, &mut m));
                    islands.iter().filter(|r| chunk_of(w.net.seg(r[0]).curve.at(0.5)) == c).for_each(|r| maker.island(r, &mut m));
                    let mut wear = ground::Wear::default();
                    if worn {
                        segs[c].iter().for_each(|s| wear.segment(w, g, *s));
                        nodes[c].iter().for_each(|n| wear.junction(w, g, *n));
                    }
                    (m, wear)
                })
            })
            .collect();
        let roads_changed = made.iter().any(|m| m.is_some());
        let (d, q) = (&self.device, &self.queue);
        let v = BufferUsages::VERTEX;
        let empty = |u| Bag::new(d, u, 64);
        if first {
            self.chunks = (0..CHUNKS * CHUNKS)
                .map(|_| Chunk { key: 0, house_key: 1, lo: Vec3::ZERO, hi: Vec3::ZERO, base: [empty(v), empty(BufferUsages::INDEX)], detail: [empty(v), empty(BufferUsages::INDEX)], lanes: [empty(v), empty(BufferUsages::INDEX)], wear: [empty(v), empty(BufferUsages::INDEX)], parts: std::array::from_fn(|_| [empty(v), empty(v)]), trees: std::array::from_fn(|_| empty(v)), tree_runs: Default::default(), props: empty(v), prop_runs: vec![], loose: Default::default(), street_trees: vec![], street_props: vec![], new_street: false, lamps: vec![], bays: vec![], houses: Default::default(), yards: Default::default() })
                .collect();
        }
        for (c, m) in made.into_iter().enumerate() {
            let Some((m, wear)) = m else { continue };
            let x = &mut self.chunks[c];
            x.key = keys[c].0;
            x.base[0].set(d, q, &m.base.v);
            x.base[1].set(d, q, &m.base.i);
            x.detail[0].set(d, q, &m.detail.v);
            x.detail[1].set(d, q, &m.detail.i);
            x.lanes[0].set::<LaneVert>(d, q, &m.lanes);
            x.lanes[1].set(d, q, &m.lane_ix);
            x.wear[0].set(d, q, &wear.v);
            x.wear[1].set(d, q, &wear.i);
            (x.street_trees, x.street_props, x.lamps, x.bays, x.new_street) = (m.trees, m.props, m.lamps, m.bays, true);
        }
        // Land follows the roads.
        if roads_changed {
            let ground = Ground::new(w, g);
            if first {
                let a = ground.apron(w);
                self.apron[0].set(d, q, &a.v);
                self.apron[1].set(d, q, &a.i);
            }
            let (wv, wi) = ground.water();
            self.water[0].set(d, q, &wv);
            self.water[1].set(d, q, &wi);
            self.ground = Some(ground);
        }
        let homes_changed: Vec<bool> = (0..CHUNKS * CHUNKS).map(|c| self.chunks[c].house_key != keys[c].1).collect();
        let parts: Vec<Option<Parts>> = (0..CHUNKS * CHUNKS)
            .into_par_iter()
            .map(|c| {
                homes_changed[c].then(|| {
                    let mut p = Parts::default();
                    homes[c].iter().for_each(|b| houses::building(&w.buildings[*b], now, &mut p));
                    p
                })
            })
            .collect();
        for (c, p) in parts.into_iter().enumerate() {
            let Some(p) = p else { continue };
            self.chunks[c].house_key = keys[c].1;
            self.chunks[c].houses = p;
        }
        if roads_changed || homes_changed.iter().any(|x| *x) {
            let all = crate::yards::all(w, g, self.ground.as_ref().unwrap(), &mut self.fitted.plots, &dirty);
            let mut by: Vec<(u64, Vec<&crate::yards::Yard>)> = vec![Default::default(); CHUNKS * CHUNKS];
            let mut held = std::collections::HashMap::with_capacity(all.len());
            for y in &all {
                let c = &mut by[chunk_of(y.at)];
                let own = hash3(0, y.obb.c.x.to_bits() as u64 ^ (y.obb.dir.x.to_bits() as u64) << 32, hash2(y.obb.c.y.to_bits() as u64, y.obb.half.x.to_bits() as u64));
                c.0 = hash3(c.0, own, hash3(y.bays.len() as u64, y.spots.len() as u64, hash2(y.trees.len() as u64, y.parts.props.len() as u64)));
                c.1.push(y);
                held.insert(own, Aabb::of(y.obb.corners()).grow(3.0));
            }
            // Wild trees keep off roads, buildings and yards, and stand on the land: only the pieces of the map near a change are planted again.
            let mut moved: Vec<Aabb> = dirty.iter().map(|b| b.grow(80.0)).collect();
            moved.extend(held.iter().filter(|x| !self.fitted.taken.contains_key(x.0)).chain(self.fitted.taken.iter().filter(|x| !held.contains_key(x.0))).map(|x| *x.1));
            self.fitted.taken = held;
            let plant: Vec<bool> = (0..CHUNKS * CHUNKS)
                .map(|c| {
                    let lo = vec2((c % CHUNKS) as f32, (c / CHUNKS) as f32) * CHUNK - Vec2::splat(HALF);
                    let b = Aabb { min: lo, max: lo + Vec2::splat(CHUNK) };
                    first || moved.iter().any(|m| m.overlaps(&b))
                })
                .collect();
            let mut near: std::collections::HashMap<(i32, i32), Vec<Obb>> = Default::default();
            let square = |p: Vec2| ((p.x / 32.0).floor() as i32, (p.y / 32.0).floor() as i32);
            let mut fields: Vec<Obb> = vec![];
            for y in &all {
                if worn && y.obb.half.x > 12.0 && y.parts.far.iter().flatten().any(|p| p.style == crate::yards::CROPS) {
                    fields.push(y.obb);
                }
                let bb = Aabb::of(y.obb.corners()).grow(3.0);
                if ![bb.min, bb.max, vec2(bb.min.x, bb.max.y), vec2(bb.max.x, bb.min.y)].iter().any(|p| plant[chunk_of(*p)]) {
                    continue;
                }
                let (a, b) = (square(bb.min), square(bb.max));
                for i in a.0..=b.0 {
                    for j in a.1..=b.1 {
                        near.entry((i, j)).or_default().push(y.obb);
                    }
                }
            }
            let mut trees_changed = plant.clone();
            for (c, (key, list)) in by.into_iter().enumerate() {
                let x = &mut self.chunks[c];
                let street = std::mem::take(&mut x.new_street);
                let yards = first || key != x.yards.key;
                trees_changed[c] |= street || yards;
                if yards {
                    let mut n = Yards { key, ..Default::default() };
                    for y in list {
                        for s in 0..SHAPES {
                            n.parts.far[s].extend_from_slice(&y.parts.far[s]);
                            n.parts.near[s].extend_from_slice(&y.parts.near[s]);
                        }
                        n.parts.props.extend_from_slice(&y.parts.props);
                        n.bays.extend_from_slice(&y.bays);
                        n.spots.extend_from_slice(&y.spots);
                        n.trees.extend_from_slice(&y.trees);
                    }
                    x.yards = n;
                }
                if homes_changed[c] || street || yards {
                    let y = &x.yards;
                    for s in 0..SHAPES {
                        x.parts[s][0].set(d, q, &[&x.houses.far[s][..], &y.parts.far[s][..]].concat());
                        x.parts[s][1].set(d, q, &[&x.houses.near[s][..], &y.parts.near[s][..]].concat());
                    }
                    let mut all: Vec<Placed> = [&x.houses.props[..], &y.parts.props[..], &x.street_props[..]].concat();
                    all.sort_by_key(|p| (p.prop, p.always));
                    x.props.set(d, q, &all.iter().map(|p| p.inst).collect::<Vec<_>>());
                    x.prop_runs.clear();
                    x.loose[0] = all.iter().map(|p| (Model::COUNT + p.prop as usize, 0, p.always, p.inst)).collect();
                    let mut a = 0;
                    for r in all.chunk_by(|a, b| (a.prop, a.always) == (b.prop, b.always)) {
                        x.prop_runs.push((r[0].prop, r[0].always, a..a + r.len() as u32, r.iter().map(width).fold(0.0, f32::max)));
                        a += r.len() as u32;
                    }
                }
            }
            // The land shows where the plough has turned beyond the edge of a field.
            let ground = self.ground.as_ref().unwrap();
            let moved: Vec<bool> = (0..ground::TILES * ground::TILES).map(|k| first || roads_changed && dirty.iter().any(|b| b.grow(70.0).overlaps(&Ground::tile_box(k)))).collect();
            let tiles: Vec<Option<(Vec<Vert>, u64, u64)>> = (0..ground::TILES * ground::TILES)
                .into_par_iter()
                .map(|k| {
                    let bb = Ground::tile_box(k).grow(ground::TURNED + 32.0);
                    let fields: Vec<Obb> = fields.iter().filter(|o| bb.contains(o.c)).copied().collect();
                    let turned = fields.iter().fold(0, |h, o| hash3(h, (o.c.x.to_bits() as u64) << 32 | o.c.y.to_bits() as u64, (o.dir.x.to_bits() as u64) << 32 | o.half.x.to_bits() as u64));
                    if !moved[k] && self.tiles.get(k).is_some_and(|x| x.4 == turned) {
                        return None;
                    }
                    let v = ground.tile(w, g, k % ground::TILES, k / ground::TILES, &fields);
                    let mut h = std::collections::hash_map::DefaultHasher::new();
                    bytemuck::cast_slice::<Vert, u8>(&v).hash(&mut h);
                    Some((v, h.finish(), turned))
                })
                .collect();
            for (k, t) in tiles.into_iter().enumerate() {
                let Some((t, key, turned)) = t else { continue };
                if let Some(x) = self.tiles.get_mut(k) {
                    x.4 = turned;
                    if x.3 == key {
                        continue;
                    }
                }
                let (mut lo, mut hi) = (Vec3::splat(f32::MAX), Vec3::splat(f32::MIN));
                t.iter().for_each(|x| (lo, hi) = (lo.min(x.pos.into()), hi.max(x.pos.into())));
                if self.tiles.len() <= k {
                    self.tiles.push((Bag::new(d, v, t.len() as u64 * 24), lo, hi, key, turned));
                }
                self.tiles[k].0.set(d, q, &t);
                (self.tiles[k].1, self.tiles[k].2, self.tiles[k].3) = (lo, hi, key);
            }
            let taken = |p: Vec2| near.get(&square(p)).is_some_and(|v| v.iter().any(|o| o.distance(p) < 2.0));
            let wild = ground::trees(w, g, self.ground.as_ref().unwrap(), &|p| plant[chunk_of(p)], &taken);
            self.wild.resize(CHUNKS * CHUNKS, vec![]);
            self.wild.iter_mut().zip(&plant).filter(|x| *x.1).for_each(|x| x.0.clear());
            wild.into_iter().for_each(|t| self.wild[chunk_of(t.pos.truncate())].push(t));
            for (c, x) in self.chunks.iter_mut().enumerate() {
                if trees_changed[c] {
                    let mut by: [Vec<(usize, Inst)>; 3] = Default::default();
                    for t in self.wild[c].iter().chain(&x.street_trees).chain(&x.yards.trees) {
                        let a = rng::unit(hash2(t.seed, 9)) * std::f32::consts::TAU;
                        // One jacaranda in seven is in flower.
                        let col = if t.kind == 1 && t.seed % 7 == 0 { [205, 105, 255, 255] } else { let k = 100 + (t.seed >> 20) as u8 % 56; [k + (t.seed >> 30) as u8 % 24, k, k - 14, 255] };
                        let sorts = self.models[Model::Acacia as usize + t.kind as usize].len();
                        by[t.kind as usize].push(((t.seed >> 40) as usize % sorts, Inst { pos: t.pos.to_array(), scale: t.size * 1.25, dir: [a.cos(), a.sin()], pitch: 0.0, flags: SWAY, col }));
                    }
                    x.loose[1].clear();
                    for (k, v) in by.iter_mut().enumerate() {
                        if !assets::kit().models[Model::Acacia as usize + k].is_empty() {
                            x.loose[1].extend(v.iter().map(|t| (Model::Acacia as usize + k, t.0, true, t.1)));
                        }
                        v.sort_by_key(|t| t.0);
                        x.trees[k].set(d, q, &v.iter().map(|t| t.1).collect::<Vec<_>>());
                        let end = |s: usize| v.partition_point(|t| t.0 < s) as u32;
                        x.tree_runs[k] = (0..self.models[Model::Acacia as usize + k].len()).map(|s| end(s)..end(s + 1)).collect();
                    }
                }
                let (cx, cy) = ((c % CHUNKS) as f32, (c / CHUNKS) as f32);
                let lo = vec2(cx, cy) * CHUNK - Vec2::splat(HALF);
                let tall = homes[c].iter().map(|b| w.buildings[*b].ground + w.buildings[*b].height * 1.4).fold(14.0f32, f32::max);
                let land = self.ground.as_ref().unwrap();
                let floor = [vec2(0.0, 0.0), vec2(1.0, 0.0), vec2(0.0, 1.0), vec2(1.0, 1.0), vec2(0.5, 0.5)].map(|o| land.sample(lo + o * CHUNK));
                x.lo = (lo - Vec2::splat(60.0)).extend(floor.iter().fold(f32::MAX, |a, b| a.min(*b)) - 25.0);
                x.hi = (lo + Vec2::splat(CHUNK + 60.0)).extend(floor.iter().fold(f32::MIN, |a, b| a.max(*b)) + 25.0 + tall);
            }
        }
        self.far_shadow = None;
    }
    /// Height of the drawn land.
    pub fn land(&self, p: Vec2) -> f32 {
        self.ground.as_ref().map_or(0.0, |g| g.sample(p))
    }
    /// Where the ray from the eye meets the land.
    pub fn pick(&self, c: &Camera, at: Vec2, aspect: f32) -> Option<Vec3> {
        let (o, d) = (c.eye(), c.ray(at, aspect));
        let mut t = 0.0;
        let mut last = 0.0;
        while t < 9000.0 {
            let p = o + d * t;
            let h = p.z - self.land(p.truncate()).max(0.0);
            if h < 0.0 {
                let (mut a, mut b) = (last, t);
                for _ in 0..14 {
                    let m = (a + b) * 0.5;
                    let q = o + d * m;
                    if q.z < self.land(q.truncate()).max(0.0) { b = m } else { a = m }
                }
                return Some(o + d * b);
            }
            last = t;
            t += (h * 0.6).clamp(1.5, 60.0);
        }
        None
    }
    /// Kerbside spaces near a point.
    pub fn bays(&self, p: Vec2, r: f32) -> impl Iterator<Item = &[(Vec3, Vec2)]> {
        self.chunks.iter().filter(move |c| c.lo.truncate().cmplt(p + Vec2::splat(r)).all() && c.hi.truncate().cmpgt(p - Vec2::splat(r)).all()).map(|c| c.bays.as_slice())
    }
    /// Spaces in car parks near a point.
    pub fn yard_bays(&self, p: Vec2, r: f32) -> impl Iterator<Item = &[(Vec3, Vec2)]> {
        self.near(p, r).map(|c| c.yards.bays.as_slice())
    }
    /// People and animals in the yards near a point.
    pub fn life(&self, p: Vec2, r: f32) -> impl Iterator<Item = &[Spot]> {
        self.near(p, r).map(|c| c.yards.spots.as_slice())
    }
    fn near(&self, p: Vec2, r: f32) -> impl Iterator<Item = &Chunk> {
        self.chunks.iter().filter(move |c| c.lo.truncate().cmplt(p + Vec2::splat(r)).all() && c.hi.truncate().cmpgt(p - Vec2::splat(r)).all())
    }
    /// Colour per lane, then per connector, as 0xAABBGGRR; alpha 0 hides it.
    pub fn set_lane_colours(&mut self, c: &[u32]) {
        if !c.is_empty() && self.lane_col.set(&self.device, &self.queue, c) {
            self.bind0 = Self::shared(&self.device, &self.layout0, &self.globals, [&self.noise, &self.grit], &self.wrap, &self.clampy, &self.zone_tex, &self.lane_col);
        }
    }
    /// Colour per area cell for the ground overlay.
    pub fn set_zones(&mut self, c: &[[u8; 4]]) {
        let bytes: Vec<u8> = c.iter().flatten().copied().collect();
        if bytes.len() == 60 * 60 * 4 && bytes != self.zone_px {
            self.queue.write_texture(self.zone_tex.as_image_copy(), &bytes, TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(240), rows_per_image: None }, Extent3d { width: 60, height: 60, depth_or_array_layers: 1 });
            self.zone_px = bytes;
        }
    }

    // ------------------------------------------------------------------ a frame
    pub fn draw(&mut self, enc: &mut CommandEncoder, out: &TextureView, size: (u32, u32), view: &View, scene: &Scene) {
        self.fit(size.0, size.1);
        if self.quality.shadows > 0 && self.quality.shadows != self.shadow_size {
            self.shadow_size = self.quality.shadows;
            (self.shadow_views, self.shadow_bind) = Self::shadow_maps(&self.device, &self.shadow_layout, &self.cmp, self.shadow_size);
            self.far_shadow = None;
        }
        let cam = &view.camera;
        let aspect = size.0 as f32 / size.1.max(1) as f32;
        let eye = cam.eye();
        let mut l = camera::light(view.hour, view.weather.x, view.weather.y, view.weather.z);
        // Morning and evening: a warmer sun against a cooler shade. Midday stays as it is.
        let low = if self.fine() { (1.0 - ((l.dir.z - 0.12) / 0.40).clamp(0.0, 1.0)) * (1.0 - l.night) * (1.0 - l.cloud) } else { 0.0 };
        l.sun = l.sun.lerp(l.sun * vec3(1.10, 0.90, 0.70), low);
        l.strength *= 1.0 + 0.18 * low;
        l.zenith *= Vec3::ONE.lerp(vec3(0.86, 0.94, 1.08), low);
        let still = cam.matrix(aspect);
        // Sixteen-step sub-pixel pattern.
        self.frame = self.frame.wrapping_add(1);
        let k = self.frame % 16 + 1;
        let halton = |b: u32| {
            let (mut i, mut f, mut r) = (k, 1.0, 0.0);
            while i > 0 {
                f /= b as f32;
                r += f * (i % b) as f32;
                i /= b;
            }
            r - 0.5
        };
        let j = vec2(halton(2), halton(3));
        let t = self.targets.as_ref().unwrap();
        let inner = vec2(t.size.0 as f32, t.size.1 as f32);
        let shift = Mat4::from_translation((j * 2.0 / inner).extend(0.0));
        let vp = shift * still;

        // Shadows: a close map every frame, a wide one only when the light or the view has moved.
        let near_r = (cam.distance * 0.62).clamp(70.0, 420.0);
        let far_r = (cam.distance * 2.6).clamp(700.0, 2400.0);
        let light_at = |c: Vec3, r: f32| {
            let up = if l.dir.z > 0.98 { Vec3::Y } else { Vec3::Z };
            let v = glam::camera::rh::view::look_to_mat4(Vec3::ZERO, -l.dir, up);
            // Move in whole texels so edges do not crawl.
            let texel = 2.0 * r / self.shadow_size as f32;
            let mut q = v.transform_point3(c);
            q.x = (q.x / texel).round() * texel;
            q.y = (q.y / texel).round() * texel;
            glam::camera::rh::proj::directx::orthographic(q.x - r, q.x + r, q.y - r, q.y + r, -q.z - 900.0, -q.z + 900.0) * v
        };
        let ahead = cam.forward().truncate().normalize_or_zero();
        let near_at = cam.target + (ahead * near_r * 0.25).extend(0.0);
        let far_at = cam.target + (ahead * far_r * 0.3).extend(0.0);
        let shadows = self.quality.shadows > 0 && l.strength > 0.02;
        let stale = self.far_shadow.is_none_or(|(d, c, _)| d.dot(l.dir) < 0.999_94 || c.distance(far_at.truncate()) > far_r * 0.12);
        let near_m = light_at(near_at, near_r);
        if stale && shadows {
            self.far_shadow = Some((l.dir, far_at.truncate(), light_at(far_at, far_r)));
        }
        let far_m = self.far_shadow.map_or(near_m, |f| f.2);
        let reach = self.quality.reach;
        // Shade is lit by the whole street and not only by blue sky.
        // Under a red sky much of that street is still in plain daylight, so grass stays green and earth keeps its own brown.
        let red = if self.fine() {
            let of = |c: Vec3| (c.x - c.z) / c.x;
            (of(l.horizon) * 1.4).max((of(l.sun) - 0.2) * 1.7 * (1.0 - l.night) * (1.0 - l.cloud)).clamp(0.0, 1.0)
        } else {
            0.0
        };
        let grey = |c: Vec3| c.dot(vec3(0.35, 0.45, 0.20));
        let street = |c: Vec3| c.lerp(vec3(1.12, 1.03, 0.98).lerp(vec3(1.23, 1.25, 1.24), red) * grey(c), (0.42 * (1.0 - l.night)).max(0.90 * red));
        let (below, above) = (street(l.bounce), street(l.horizon.lerp(l.zenith, 0.55)));
        let clear = 1.0 - { let t = ((l.fog - 0.0002) / 0.001).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) };
        let g = Globals {
            view_proj: vp,
            inv_view_proj: still.inverse(),
            prev_view_proj: self.prev,
            still_view_proj: still,
            shadow: [near_m, far_m],
            cam: eye.extend(view.time),
            sun: l.dir.extend(l.strength),
            sun_col: l.sun.lerp(vec3(1.17, 0.96, 0.72) * grey(l.sun), 0.60 * red).extend(l.night),
            zenith: l.zenith.extend(l.cloud),
            horizon: l.horizon.extend(l.fog),
            ground: l.bounce.extend(view.weather.y),
            screen: Vec4::new(inner.x, inner.y, 1.0 / inner.x, 1.0 / inner.y),
            jitter: Vec4::new(j.x, j.y, if self.fresh { 0.0 } else { 1.0 }, red),
            misc: Vec4::new(view.overlay, view.zones, if shadows { cam.distance + near_r * 0.72 } else { 0.0 }, if shadows { cam.distance + far_r * 0.9 } else { 0.0 }),
            look: cam.forward().extend(view.weather.y),
            fine: Vec4::new(self.fine() as u32 as f32, 2.0 * (camera::fov() * 0.5).tan() / inner.y, low, clear),
            shade: [below.extend(l.fog + 0.00005), above.extend((1.0 - l.night * 0.8) * 0.075)],
        };
        self.prev = still;
        self.queue.write_buffer(&self.globals, 0, bytemuck::bytes_of(&g));

        // Moving things share one instance buffer.
        let mut all: Vec<Inst> = vec![];
        let mut runs: Vec<(usize, usize, usize, std::ops::Range<u32>)> = vec![];
        let close = 26.0 * self.quality.reach;
        for (m, v) in scene.models.iter().enumerate() {
            for (lod, list) in v.iter().enumerate().filter(|x| !x.1.is_empty()) {
                let sorts = &self.models[m];
                // Close ones get their own mesh, and each thing keeps its variant by its colour and size.
                let mut by: Vec<[Vec<Inst>; 3]> = vec![Default::default(); sorts.len()];
                for i in list {
                    let s = if let Some(s) = self.only { s.min(sorts.len() - 1) } else if sorts.len() > 1 { hash2(u32::from_le_bytes(i.col) as u64, i.scale.to_bits() as u64) as usize % sorts.len() } else { 0 };
                    let l = if self.only.is_none() && lod == NEAR && sorts[s][CLOSE].is_some() && Vec3::from(i.pos).distance_squared(eye) < close * close { CLOSE } else { lod };
                    by[s][l].push(*i);
                }
                for (s, v) in by.iter().enumerate() {
                    for (l, v) in v.iter().enumerate().filter(|x| !x.1.is_empty()) {
                        let a = all.len() as u32;
                        all.extend_from_slice(v);
                        runs.push((m, s, l, a..all.len() as u32));
                    }
                }
            }
        }
        let planes = frustum(&still);
        let seen: Vec<(usize, f32)> = self.chunks.iter().enumerate().filter(|(_, c)| visible(&planes, c.lo, c.hi)).map(|(i, c)| (i, gap(eye, c.lo + vec3(60.0, 60.0, 0.0), c.hi - vec3(60.0, 60.0, 0.0)))).collect();
        // Props and detailed trees near the camera are sorted one by one, which a whole chunk cannot be.
        let mut local: Vec<(usize, usize, usize, std::ops::Range<u32>)> = vec![];
        let mut by: std::collections::BTreeMap<(usize, usize, usize), Vec<Inst>> = Default::default();
        for (c, _) in seen.iter().filter(|x| x.1 < 190.0 * reach) {
            for (m, s, always, i) in self.chunks[*c].loose.iter().flatten() {
                let p = Vec3::from(i.pos);
                let d = p.distance(eye);
                if (*always || d < 450.0 * reach) && visible(&planes, p - 30.0, p + 30.0) {
                    let l = if d < close { CLOSE } else if d < 170.0 * reach { NEAR } else { FAR };
                    by.entry((*m, *s, l)).or_default().push(*i);
                }
            }
        }
        for ((m, s, l), v) in by {
            let a = all.len() as u32;
            all.extend_from_slice(&v);
            local.push((m, s, l, a..all.len() as u32));
        }
        self.insts.set(&self.device, &self.queue, &all);
        let mut glows = scene.glows.clone();
        if l.night > 0.15 {
            for (c, _) in seen.iter().filter(|x| x.1 < 1100.0) {
                for p in self.chunks[*c].lamps.iter().filter(|p| p.distance(eye) < 1300.0) {
                    let k = l.night * 0.62;
                    glows.push(Glow { pos: [p.x, p.y, p.z - 8.0 + 0.9], dir: [1.0, 0.0], size: [15.0, 15.0], col: [(150.0 * k) as u8, (108.0 * k) as u8, (62.0 * k) as u8, 255] });
                }
            }
        }
        // Pools lie on the ground, whatever the height of the lamp.
        for w in glows.iter_mut().filter(|w| w.col[3] == 255) {
            w.pos[2] = w.pos[2].max(self.ground.as_ref().map_or(0.0, |g| g.sample(vec2(w.pos[0], w.pos[1]))) + 0.45);
        }
        self.glows.set(&self.device, &self.queue, &glows);
        self.lines.set(&self.device, &self.queue, &scene.lines);
        let mut n = Counts::default();
        let mut timer = self.timer.take();
        let t = self.targets.as_ref().unwrap();

        if shadows {
            for layer in 0..2 {
                if layer == 1 && !stale {
                    continue;
                }
                let (m, r, c) = if layer == 0 { (near_m, near_r, near_at) } else { (far_m, far_r, far_at) };
                let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("shadow"), timestamp_writes: timer.as_mut().and_then(|t| t.pass(if layer == 0 { "near shadow" } else { "far shadow" })), color_attachments: &[], depth_stencil_attachment: Some(depth_at(&self.shadow_views[layer], 1.0)), ..Default::default() });
                p.set_bind_group(0, &self.bind0, &[]);
                p.set_bind_group(1, &self.shadow_pick[layer], &[]);
                let box_planes = frustum_box(&m);
                let _ = c;
                let in_light: Vec<usize> = (0..self.chunks.len()).filter(|i| visible(&box_planes, self.chunks[*i].lo, self.chunks[*i].hi)).collect();
                p.set_pipeline(&self.pipes.sh_stat);
                for i in &in_light {
                    mesh_draw(&mut p, &self.chunks[*i].base, &mut n);
                    if layer == 0 && r < 260.0 {
                        mesh_draw(&mut p, &self.chunks[*i].detail, &mut n);
                    }
                }
                p.set_pipeline(&self.pipes.sh_facade);
                for i in &in_light {
                    for s in 0..SHAPES {
                        self.solids(&mut p, *i, s, 0, &mut n);
                        if layer == 0 && r < 200.0 {
                            self.solids(&mut p, *i, s, 1, &mut n);
                        }
                    }
                }
                p.set_pipeline(&self.pipes.sh_inst);
                for i in &in_light {
                    let c = &self.chunks[*i];
                    // Things a street away throw much the same shadow with a tenth of the triangles.
                    let away = gap(eye, c.lo + vec3(60.0, 60.0, 0.0), c.hi - vec3(60.0, 60.0, 0.0)) / self.quality.reach;
                    for k in 0..3 {
                        let near = layer == 0 && r < 160.0 && away < 90.0;
                        self.wood(&mut p, *i, k, !near as usize, &mut n);
                    }
                    self.props(&mut p, *i, if layer == 0 && r < 160.0 && away < 20.0 { NEAR } else { FAR }, layer == 0 && r < 200.0 && away < 90.0, None, &mut n);
                }
                if layer == 0 {
                    p.set_vertex_buffer(1, self.insts.buf.slice(..));
                    for (m, s, lod, range) in runs.iter().filter(|r| r.0 != Model::Pin as usize) {
                        self.thing(&mut p, *m, *s, if r > 160.0 || *lod != CLOSE { FAR } else { NEAR }, range.clone(), &mut n);
                    }
                }
            }
        }
        {
            let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("scene"), timestamp_writes: timer.as_mut().and_then(|t| t.pass("scene")), color_attachments: &[colour(&t.scene, true)], depth_stencil_attachment: Some(depth_at(&t.depth, 0.0)), ..Default::default() });
            p.set_bind_group(0, &self.bind0, &[]);
            p.set_bind_group(1, &self.shadow_bind, &[]);
            // Nearest first, so hidden pixels are cheap.
            let mut seen = seen.clone();
            seen.sort_by(|a, b| a.1.total_cmp(&b.1));
            // Pieces of the map without anything within 120 m use a shorter shader. Buildings may stand over their edge a little.
            let far = seen.partition_point(|x| x.1 < if self.fine() { 160.0 } else { f32::MAX });
            p.set_pipeline(&self.pipes.facade);
            for (k, (i, d)) in seen.iter().enumerate() {
                if k == far {
                    p.set_pipeline(&self.pipes.facade_far);
                }
                for s in 0..SHAPES {
                    self.solids(&mut p, *i, s, 0, &mut n);
                    if *d < 650.0 * reach {
                        self.solids(&mut p, *i, s, 1, &mut n);
                    }
                }
            }
            p.set_pipeline(&self.pipes.inst);
            p.set_vertex_buffer(1, self.insts.buf.slice(..));
            for (m, s, lod, range) in runs.iter().chain(&local) {
                self.thing(&mut p, *m, *s, *lod, range.clone(), &mut n);
            }
            for (i, d) in &seen {
                for k in 0..3 {
                    let sorted = *d < 190.0 * reach && !assets::kit().models[Model::Acacia as usize + k].is_empty();
                    if *d < 2600.0 * reach && !sorted {
                        self.wood(&mut p, *i, k, if *d > 1100.0 * reach { SPECK } else { (*d > 190.0 * reach) as usize }, &mut n);
                    }
                }
                if *d >= 190.0 * reach {
                    self.props(&mut p, *i, FAR, *d < 450.0 * reach, Some(*d), &mut n);
                }
            }
            p.set_pipeline(&self.pipes.stat);
            for (k, (i, d)) in seen.iter().enumerate() {
                if k == far {
                    p.set_pipeline(&self.pipes.stat_far);
                }
                mesh_draw(&mut p, &self.chunks[*i].base, &mut n);
                if *d < 1100.0 * reach {
                    mesh_draw(&mut p, &self.chunks[*i].detail, &mut n);
                }
            }
            for (b, lo, hi, ..) in self.tiles.iter().filter(|t| visible(&planes, t.1, t.2)) {
                let d = gap(eye, *lo, *hi);
                p.set_pipeline(if self.fine() && d > 160.0 { &self.pipes.stat_far } else { &self.pipes.stat });
                let lod = [500.0, 1500.0, 3200.0].iter().filter(|x| d > **x * reach).count();
                // Skirts hang 8 m, so anything lower holds water. Rough steps would put teeth in its banks, and swallow distant roads.
                let lod = if lo.z < -8.2 || reach >= 1.0 { lod.min(1) } else { lod };
                let ix = &self.tile_ix[lod];
                p.set_vertex_buffer(0, b.buf.slice(..));
                p.set_index_buffer(ix.buf.slice(..), IndexFormat::Uint32);
                p.draw_indexed(0..ix.count, 0, 0..1);
                n.draws += 1;
                n.triangles += ix.count as u64 / 3;
            }
            p.set_pipeline(&self.pipes.stat);
            mesh_draw(&mut p, &self.apron, &mut n);
            if self.fine() {
                p.set_pipeline(&self.pipes.wear);
                for (i, _) in seen.iter().filter(|x| x.1 < 190.0) {
                    mesh_draw(&mut p, &self.chunks[*i].wear, &mut n);
                }
            }
            p.set_pipeline(&self.pipes.sky);
            p.draw(0..3, 0..1);
            p.set_pipeline(&self.pipes.water);
            mesh_draw(&mut p, &self.water, &mut n);
        }
        if self.quality.occlusion {
            {
                let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("occlusion"), timestamp_writes: timer.as_mut().and_then(|t| t.pass("occlusion")), color_attachments: &[colour(&t.ao, true)], ..Default::default() });
                p.set_pipeline(&self.pipes.ao);
                p.set_bind_group(0, &self.bind0, &[]);
                p.set_bind_group(1, &t.ao_bind, &[]);
                p.draw(0..3, 0..1);
            }
            let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("shade"), timestamp_writes: timer.as_mut().and_then(|t| t.pass("shade")), color_attachments: &[colour(&t.scene, false)], ..Default::default() });
            p.set_pipeline(&self.pipes.shade);
            p.set_bind_group(0, &self.bind0, &[]);
            p.set_bind_group(1, &t.shade_bind, &[]);
            p.draw(0..3, 0..1);
        }
        {
            // See-through things, after occlusion so they stay clean.
            let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("overlay"), timestamp_writes: timer.as_mut().and_then(|t| t.pass("overlay")), color_attachments: &[colour(&t.scene, false)], depth_stencil_attachment: Some(RenderPassDepthStencilAttachment { view: &t.depth, depth_ops: Some(Operations { load: LoadOp::Load, store: StoreOp::Store }), stencil_ops: None }), ..Default::default() });
            p.set_bind_group(0, &self.bind0, &[]);
            p.set_bind_group(1, &self.shadow_bind, &[]);
            if self.glows.count > 0 {
                p.set_pipeline(&self.pipes.glow);
                p.set_vertex_buffer(0, self.glows.buf.slice(..));
                p.draw(0..6, 0..self.glows.count);
            }
            if view.overlay > 0.0 {
                p.set_pipeline(&self.pipes.lane);
                for (i, _) in &seen {
                    mesh_draw(&mut p, &self.chunks[*i].lanes, &mut n);
                }
            }
            if self.lines.count > 0 {
                p.set_vertex_buffer(0, self.lines.buf.slice(..));
                for pipe in [&self.pipes.faint, &self.pipes.line] {
                    p.set_pipeline(pipe);
                    p.draw(0..self.lines.count, 0..1);
                }
            }
            if view.weather.y > 0.05 {
                p.set_pipeline(&self.pipes.rain);
                p.draw(0..6, 0..(view.weather.y * 5000.0) as u32);
            }
        }
        {
            let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("resolve"), timestamp_writes: timer.as_mut().and_then(|t| t.pass("resolve")), color_attachments: &[colour(&t.history[self.flip], true)], ..Default::default() });
            p.set_pipeline(&self.pipes.resolve);
            p.set_bind_group(0, &self.bind0, &[]);
            p.set_bind_group(1, &t.resolve_bind[self.flip], &[]);
            p.draw(0..3, 0..1);
        }
        {
            let mut p = enc.begin_render_pass(&RenderPassDescriptor { label: Some("final"), timestamp_writes: timer.as_mut().and_then(|t| t.pass("final")), color_attachments: &[colour(out, true)], ..Default::default() });
            p.set_pipeline(&self.pipes.last);
            p.set_bind_group(0, &self.bind0, &[]);
            p.set_bind_group(1, &t.final_bind[self.flip], &[]);
            p.draw(0..3, 0..1);
        }
        if let Some(t) = &mut timer {
            t.close(enc);
        }
        self.timer = timer;
        self.flip ^= 1;
        self.fresh = false;
        self.counts = n;
    }
    /// Whether surfaces are drawn with their fine parts. They go with the detailed models, and with ambient occlusion, which
    /// is what the watch over frame times gives up first when a smaller picture was not enough.
    fn fine(&self) -> bool {
        self.quality.occlusion && detailed()
    }
    /// Forget the past picture, after a jump of the camera.
    pub fn cut(&mut self) {
        self.fresh = true;
    }
    fn solids(&self, p: &mut RenderPass, chunk: usize, shape: usize, near: usize, n: &mut Counts) {
        let b = &self.chunks[chunk].parts[shape][near];
        if b.count > 0 {
            p.set_vertex_buffer(1, b.buf.slice(..));
            inst_draw(p, &self.shapes[shape], 0..b.count, n);
        }
    }
    fn wood(&self, p: &mut RenderPass, chunk: usize, kind: usize, lod: usize, n: &mut Counts) {
        let b = &self.chunks[chunk].trees[kind];
        if b.count > 0 {
            p.set_vertex_buffer(1, b.buf.slice(..));
            for (s, r) in self.chunks[chunk].tree_runs[kind].iter().enumerate().filter(|x| !x.1.is_empty()) {
                self.thing(p, Model::Acacia as usize + kind, s, lod, r.clone(), n);
            }
        }
    }
    /// Draws one variant at a level, or the nearest level it has.
    fn thing(&self, p: &mut RenderPass, model: usize, sort: usize, level: usize, range: std::ops::Range<u32>, n: &mut Counts) {
        let l = &self.models[model][sort];
        if let Some(m) = l[level].as_ref().or(l[if level == SPECK { FAR } else { NEAR }].as_ref()) {
            if let Some(t) = &self.tally {
                let mut t = t.lock().unwrap();
                let e = t.entry((model, level)).or_default();
                *e = (e.0 + m[1].count as u64 / 3 * range.len() as u64, e.1 + range.len() as u64);
            }
            inst_draw(p, m, range, n);
        }
    }
    /// `away` is the distance to the piece of the map, or nothing when shadows are drawn.
    fn props(&self, p: &mut RenderPass, chunk: usize, level: usize, small: bool, away: Option<f32>, n: &mut Counts) {
        let c = &self.chunks[chunk];
        if c.props.count > 0 {
            p.set_vertex_buffer(1, c.props.buf.slice(..));
            // How long a thing is that covers two and a half points of the picture from here.
            let least = away.map_or(0.0, |d| d / self.quality.reach * 2.5 * 2.0 * (camera::FOV * 0.5).tan() / self.targets.as_ref().map_or(720.0, |t| t.size.1 as f32));
            for (k, _, r, _) in c.prop_runs.iter().filter(|r| (r.1 || small) && r.3 >= least && (away.is_some() || !assets::kit().sizes[r.0 as usize].1)) {
                self.thing(p, Model::COUNT + *k as usize, 0, level, r.clone(), n);
            }
        }
    }
    /// An empty paved yard instead of a city, for looking at models.
    pub fn stage(&mut self) {
        let mut m = Mesh::default();
        m.quad([vec3(-400.0, -400.0, 0.0), vec3(400.0, -400.0, 0.0), vec3(400.0, 400.0, 0.0), vec3(-400.0, 400.0, 0.0)], Mat::Concrete, rgb(0x9a958c));
        self.apron[0].set(&self.device, &self.queue, &m.v);
        self.apron[1].set(&self.device, &self.queue, &m.i);
    }
}

/// Whether there are any detailed models, and they are turned on.
fn detailed() -> bool {
    let kit = assets::kit();
    !(kit.props.is_empty() && kit.models.iter().all(|m| m.is_empty()))
}
fn colour(view: &TextureView, clear: bool) -> Option<RenderPassColorAttachment<'_>> {
    Some(RenderPassColorAttachment { view, depth_slice: None, resolve_target: None, ops: Operations { load: if clear { LoadOp::Clear(Color::BLACK) } else { LoadOp::Load }, store: StoreOp::Store } })
}
fn depth_at(view: &TextureView, clear: f32) -> RenderPassDepthStencilAttachment<'_> {
    RenderPassDepthStencilAttachment { view, depth_ops: Some(Operations { load: LoadOp::Clear(clear), store: StoreOp::Store }), stencil_ops: None }
}
fn mesh_draw(p: &mut RenderPass, m: &[Bag; 2], n: &mut Counts) {
    if m[1].count > 0 {
        p.set_vertex_buffer(0, m[0].buf.slice(..));
        p.set_index_buffer(m[1].buf.slice(..), IndexFormat::Uint32);
        p.draw_indexed(0..m[1].count, 0, 0..1);
        n.draws += 1;
        n.triangles += m[1].count as u64 / 3;
    }
}
fn inst_draw(p: &mut RenderPass, m: &[Bag; 2], range: std::ops::Range<u32>, n: &mut Counts) {
    p.set_vertex_buffer(0, m[0].buf.slice(..));
    p.set_index_buffer(m[1].buf.slice(..), IndexFormat::Uint32);
    n.draws += 1;
    n.triangles += m[1].count as u64 / 3 * range.len() as u64;
    p.draw_indexed(0..m[1].count, 0, range);
}
fn chunk_of(p: Vec2) -> usize {
    let f = |v: f32| (((v + HALF) / CHUNK).max(0.0) as usize).min(CHUNKS - 1);
    f(p.y) * CHUNKS + f(p.x)
}
/// Planes of the view, pointing inwards. No far plane.
fn frustum(m: &Mat4) -> Vec<Vec4> {
    let r = |i| m.row(i);
    vec![r(3) + r(0), r(3) - r(0), r(3) + r(1), r(3) - r(1), r(3) - r(2)]
}
fn frustum_box(m: &Mat4) -> Vec<Vec4> {
    let r = |i| m.row(i);
    vec![r(3) + r(0), r(3) - r(0), r(3) + r(1), r(3) - r(1)]
}
fn visible(planes: &[Vec4], lo: Vec3, hi: Vec3) -> bool {
    planes.iter().all(|p| {
        let q = vec3(if p.x > 0.0 { hi.x } else { lo.x }, if p.y > 0.0 { hi.y } else { lo.y }, if p.z > 0.0 { hi.z } else { lo.z });
        p.truncate().dot(q) + p.w > 0.0
    })
}
fn gap(p: Vec3, lo: Vec3, hi: Vec3) -> f32 {
    p.distance(p.clamp(lo, hi))
}

/// The longest side of a prop as it stands. Fields have no size here, for they give the far land its colours, and worn borders melt
/// into the ground a little sooner than things that stand up.
fn width(p: &Placed) -> f32 {
    let kit = assets::kit();
    let (half, flat) = kit.sizes[p.prop as usize];
    if flat && kit.props[p.prop as usize].0 == "yard_bed" {
        return f32::MAX;
    }
    let long = (half * p.inst.size().abs() * 2.0).max_element();
    if flat { long.min(2.8) } else { long }
}
/// Closed loops of roundabout road.
fn rings(w: &World) -> Vec<Vec<SegId>> {
    let mut out = vec![];
    let mut used = std::collections::BTreeSet::new();
    for (s, _) in w.net.segs().iter().filter(|(k, _)| w.net.road(*k).class == lwr_world::RoadClass::Ring) {
        if used.contains(&s) {
            continue;
        }
        let mut list = vec![s];
        let start = w.net.seg(s).a;
        let mut at = w.net.seg(s).b;
        while at != start && list.len() < 40 {
            let Some(n) = w.net.node(at).segs().iter().copied().find(|x| w.net.seg(*x).a == at && w.net.road(*x).class == lwr_world::RoadClass::Ring && !list.contains(x)) else { break };
            list.push(n);
            at = w.net.seg(n).b;
        }
        used.extend(list.iter().copied());
        if at == start {
            out.push(list);
        }
    }
    out
}

/// Unit solids: x and y from -1 to 1, z from 0 to 1.
fn shape_meshes() -> Vec<Mesh> {
    let c = [255; 4];
    let mut b = Mesh::default();
    b.block(Vec3::ZERO, Vec2::X, vec3(1.0, 1.0, 0.5), Mat::Matte, c);
    let mut g = Mesh::default();
    let (e, f) = (-0.02, 0.0);
    let p = |x: f32, y: f32, z: f32| vec3(x, y, z);
    g.quad([p(1.0, -1.0, f), p(1.0, 1.0, f), p(0.0, 1.0, 1.0), p(0.0, -1.0, 1.0)], Mat::Matte, c);
    g.quad([p(-1.0, 1.0, f), p(-1.0, -1.0, f), p(0.0, -1.0, 1.0), p(0.0, 1.0, 1.0)], Mat::Matte, c);
    g.tri([p(1.0, 1.0, f), p(-1.0, 1.0, f), p(0.0, 1.0, 1.0)], Mat::Matte, c);
    g.tri([p(-1.0, -1.0, f), p(1.0, -1.0, f), p(0.0, -1.0, 1.0)], Mat::Matte, c);
    g.quad([p(-1.0, 1.0, e), p(1.0, 1.0, e), p(1.0, -1.0, e), p(-1.0, -1.0, e)], Mat::Matte, c);
    let mut h = Mesh::default();
    let k = [p(1.0, -1.0, 0.0), p(1.0, 1.0, 0.0), p(-1.0, 1.0, 0.0), p(-1.0, -1.0, 0.0)];
    for i in 0..4 {
        h.tri([k[i], k[(i + 1) % 4], p(0.0, 0.0, 1.0)], Mat::Matte, c);
    }
    h.quad([p(-1.0, 1.0, e), p(1.0, 1.0, e), p(1.0, -1.0, e), p(-1.0, -1.0, e)], Mat::Matte, c);
    let mut d = Mesh::default();
    d.drum(Vec3::ZERO, 1.0, 1.0, 1.0, 14, Mat::Matte, c);
    vec![b, g, h, d]
}
