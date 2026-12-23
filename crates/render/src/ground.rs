//! Terrain fitted to the roads, land colours and water.
use crate::mesh::*;
use bytemuck::{Pod, Zeroable};
use lwr_core::geom::{Obb, left_of};
use lwr_core::grid::Aabb;
use lwr_core::*;
use lwr_world::terrain::{HALF, N, STEP};
use lwr_world::graph::SegGeom;
use lwr_world::roads::{StripKind, Surface};
use lwr_world::{AreaMap, LaneGraph, RoadClass, World};
use rayon::prelude::*;

/// Tiles along one side; each has `CELLS` grid cells a side.
pub const TILES: usize = 10;
pub const CELLS: usize = (N - 1) / TILES;
/// Vertices along a tile side, with a ring that hangs down to hide cracks.
const SIDE: usize = CELLS + 3;
pub const STEPS: [usize; 4] = [1, 2, 5, 10];
/// How far around a field the land knows of it, metres. Soil is turned in the first dozen; the rest is for what lies between vertices.
pub const TURNED: f32 = 40.0;

#[repr(C)]
#[derive(Clone, Copy, Debug, Pod, Zeroable)]
pub struct WaterVert {
    pub pos: [f32; 2],
    pub depth: f32,
}

/// Height a tunnel needs under the ground before it can be roofed.
pub const ROOF: f32 = 6.2;
/// The parts of a tunnel that lie open, from each end that meets a road in daylight to its mouth.
pub fn cuts(w: &World, q: &SegGeom, id: SegId) -> Vec<(f32, f32)> {
    let s = w.net.seg(id);
    let c = &q.centre;
    let mut v = vec![];
    for (n, front) in [(s.a, true), (s.b, false)] {
        // Only where the road comes up into the open.
        if w.net.node(n).elev < -3.0 || w.net.node(n).segs().iter().all(|o| *o == id || w.net.seg(*o).structure == Structure::Tunnel) {
            continue;
        }
        let far = c.len() * 0.48;
        let at = |d: f32| if front { d } else { c.len() - d };
        let deep = |d: f32| {
            let p = c.at(at(d));
            w.terrain.height(p.truncate()) - p.z > ROOF
        };
        let trim = if front { q.trim[0] } else { q.trim[1] };
        let mut d = trim + 0.5;
        while d < far && !deep(d) {
            d += 2.0;
        }
        v.push(if front { (trim.min(d - 0.4), d) } else { (c.len() - d, c.len() - trim.min(d - 0.4)) });
    }
    v
}

pub struct Ground {
    pub height: Vec<f32>,
}

impl Ground {
    /// Cuts and fills the land to meet every road.
    pub fn new(w: &World, g: &LaneGraph) -> Self {
        let t = &w.terrain;
        let mut height: Vec<f32> = (0..N * N).map(|i| t.sample(i % N, i / N)).collect();
        // Height of the nearest road, by distance to its edge.
        let mut near: Vec<(f32, f32)> = vec![(f32::MAX, 0.0); N * N];
        let mut low: Vec<f32> = vec![f32::MAX; N * N];
        let roads: Vec<_> = w
            .net
            .segs()
            .iter()
            .filter(|(_, s)| s.structure != Structure::Tunnel)
            .filter_map(|(id, s)| {
                let q = g.seg(id)?;
                let half = w.net.road(id).half();
                Some((q, half, s.structure == Structure::Bridge, Aabb::of(q.centre.points().iter().map(|p| p.truncate())).grow(half + 30.0)))
            })
            .collect();
        const BAND: usize = 16;
        near.par_chunks_mut(N * BAND).zip(low.par_chunks_mut(N * BAND)).enumerate().for_each(|(band, (near, low))| {
            let first = band * BAND;
            let ix = |v: f32| (((v + HALF) / STEP).floor().max(0.0) as usize).min(N - 1);
            for (q, half, bridge, bb) in &roads {
                for y in ix(bb.min.y).max(first)..(ix(bb.max.y) + 1).min(first + near.len() / N) {
                    for x in ix(bb.min.x)..=ix(bb.max.x) {
                        let p = vec2(x as f32 * STEP - HALF, y as f32 * STEP - HALF);
                        let (along, d) = q.centre.nearest(p);
                        let d = d - half;
                        let z = q.centre.at(along).z;
                        let k = (y - first) * N + x;
                        if *bridge {
                            // A bridge only needs headroom beneath it.
                            if d < 17.0 {
                                low[k] = low[k].min(z - 1.7);
                            }
                            continue;
                        }
                        if d < 17.0 {
                            low[k] = low[k].min(z - 0.22);
                        }
                        if d < near[k].0 {
                            near[k] = (d, z);
                        }
                    }
                }
            }
        });
        // Open cuts lead down to tunnel mouths.
        for (id, _) in w.net.segs().iter().filter(|(_, s)| s.structure == Structure::Tunnel) {
            let Some(q) = g.seg(id) else { continue };
            let half = w.net.road(id).half();
            for (a, b) in cuts(w, q, id) {
                let path = q.centre.sub(a, b);
                let bb = Aabb::of(path.points().iter().map(|p| p.truncate())).grow(half + STEP);
                let ix = |v: f32| (((v + HALF) / STEP).floor().max(0.0) as usize).min(N - 1);
                for y in ix(bb.min.y)..=ix(bb.max.y) {
                    for x in ix(bb.min.x)..=ix(bb.max.x) {
                        let p = vec2(x as f32 * STEP - HALF, y as f32 * STEP - HALF);
                        let (along, d) = path.nearest(p);
                        let past = (p - path.at(along).truncate()).dot(path.dir(along));
                        if d < half + STEP * 0.75 && past.abs() < STEP * 0.3 {
                            low[y * N + x] = low[y * N + x].min(path.at(along).z - 0.3);
                        }
                    }
                }
            }
        }
        for k in 0..N * N {
            let (d, z) = near[k];
            if d < 26.0 {
                let f = ((26.0 - d) / 22.0).clamp(0.0, 1.0);
                let f = f * f * (3.0 - 2.0 * f);
                height[k] += (z - 0.3 - height[k]) * f;
            }
            height[k] = height[k].min(low[k]);
        }
        Self { height }
    }
    fn at(&self, x: isize, y: isize) -> f32 {
        let c = |v: isize| v.clamp(0, N as isize - 1) as usize;
        self.height[c(y) * N + c(x)]
    }
    pub fn sample(&self, p: Vec2) -> f32 {
        let q = ((p + Vec2::splat(HALF)) / STEP).clamp(Vec2::ZERO, Vec2::splat((N - 1) as f32 - 0.001));
        let (x, y) = (q.x as isize, q.y as isize);
        let f = q - vec2(x as f32, y as f32);
        let a = self.at(x, y) + (self.at(x + 1, y) - self.at(x, y)) * f.x;
        let b = self.at(x, y + 1) + (self.at(x + 1, y + 1) - self.at(x, y + 1)) * f.x;
        a + (b - a) * f.y
    }

    /// Ground covered by a tile.
    pub fn tile_box(k: usize) -> Aabb {
        let side = CELLS as f32 * STEP;
        let lo = vec2((k % TILES) as f32, (k / TILES) as f32) * side - Vec2::splat(HALF);
        Aabb { min: lo, max: lo + Vec2::splat(side) }
    }
    pub fn tile(&self, w: &World, g: &LaneGraph, tx: usize, ty: usize, fields: &[Obb]) -> Vec<Vert> {
        let mut v = Vec::with_capacity(SIDE * SIDE);
        for j in 0..SIDE {
            for i in 0..SIDE {
                let ci = (i as isize - 1).clamp(0, CELLS as isize);
                let cj = (j as isize - 1).clamp(0, CELLS as isize);
                let hang = i == 0 || j == 0 || i == SIDE - 1 || j == SIDE - 1;
                let (x, y) = ((tx * CELLS) as isize + ci, (ty * CELLS) as isize + cj);
                let p = vec2(x as f32 * STEP - HALF, y as f32 * STEP - HALF);
                let z = self.at(x, y);
                let n = vec3(self.at(x - 1, y) - self.at(x + 1, y), self.at(x, y - 1) - self.at(x, y + 1), 2.0 * STEP).normalize();
                let (c, town) = land(w, p, z, n.z);
                let mut m = Mesh::default();
                m.vert(p.extend(if hang { z - 8.0 } else { z }), n, Mat::Grass, [c[0], c[1], c[2], (town * 255.0) as u8], turned(w, g, p, fields));
                v.push(m.v[0]);
            }
        }
        v
    }
    /// Index list for each detail level of a tile.
    pub fn indices() -> Vec<Vec<u32>> {
        STEPS
            .iter()
            .map(|s| {
                let at = |i: usize, j: usize| (j * SIDE + i) as u32;
                let mut line: Vec<usize> = (0..=CELLS / s).map(|k| k * s + 1).collect();
                line.insert(0, 0);
                line.push(SIDE - 1);
                let mut v = vec![];
                for b in line.windows(2) {
                    for a in line.windows(2) {
                        let (p, q, r, t) = (at(a[0], b[0]), at(a[1], b[0]), at(a[1], b[1]), at(a[0], b[1]));
                        v.extend([p, q, r, p, r, t]);
                    }
                }
                v
            })
            .collect()
    }

    /// The land beyond the map, so the horizon is not a cliff.
    pub fn apron(&self, w: &World) -> Mesh {
        let mut m = Mesh::default();
        let far = 3.4;
        let e = N - 1;
        let step = 5;
        let edge: Vec<(usize, usize)> = (0..e).step_by(step).map(|i| (i, 0)).chain((0..e).step_by(step).map(|i| (e, i))).chain((0..e).step_by(step).map(|i| (e - i, e))).chain((0..e).step_by(step).map(|i| (0, e - i))).collect();
        // One colour soon after the edge; stretched patches would show as rays.
        let dry = [107, 117, 56, 0];
        let ids: Vec<[u32; 3]> = edge
            .iter()
            .map(|(x, y)| {
                let p = vec2(*x as f32 * STEP - HALF, *y as f32 * STEP - HALF);
                let z = self.at(*x as isize, *y as isize);
                let (c, _) = land(w, p, z, 1.0);
                let out = z + if z > 1.0 { 25.0 + 60.0 * rng::fbm(77, p.x / 900.0, p.y / 900.0, 2).max(0.0) } else { 0.0 };
                [m.vert(p.extend(z), Vec3::Z, Mat::Grass, [c[0], c[1], c[2], 0], Vec2::ZERO), m.vert((p * 1.25).extend(z + (out - z) * 0.1), Vec3::Z, Mat::Grass, dry, Vec2::ZERO), m.vert((p * far).extend(out), Vec3::Z, Mat::Grass, dry, Vec2::ZERO)]
            })
            .collect();
        for i in 0..ids.len() {
            let (a, b) = (ids[i], ids[(i + 1) % ids.len()]);
            for k in 0..2 {
                m.i.extend([a[k], a[k + 1], b[k + 1], a[k], b[k + 1], b[k]]);
            }
        }
        m
    }

    pub fn water(&self) -> (Vec<WaterVert>, Vec<u32>) {
        const S: usize = 2;
        let n = (N - 1) / S;
        let wet: Vec<bool> = (0..n * n).into_par_iter().map(|k| (0..=S).any(|j| (0..=S).any(|i| self.at(((k % n) * S + i) as isize, ((k / n) * S + j) as isize) < 0.4))).collect();
        let mut v = vec![];
        let mut ix = vec![];
        let mut map = vec![u32::MAX; (n + 1) * (n + 1)];
        let mut vert = |x: usize, y: usize, v: &mut Vec<WaterVert>| {
            let k = y * (n + 1) + x;
            if map[k] == u32::MAX {
                map[k] = v.len() as u32;
                let mut p = vec2((x * S) as f32 * STEP - HALF, (y * S) as f32 * STEP - HALF);
                let depth = -self.at((x * S) as isize, (y * S) as isize);
                // Water at the edge runs on to the horizon.
                for a in 0..2 {
                    if p[a].abs() >= HALF - 1.0 {
                        p[a] *= 3.4;
                    }
                }
                v.push(WaterVert { pos: p.to_array(), depth });
            }
            map[k]
        };
        for y in 0..n {
            for x in 0..n {
                if wet[y * n + x] {
                    let (a, b, c, d) = (vert(x, y, &mut v), vert(x + 1, y, &mut v), vert(x + 1, y + 1, &mut v), vert(x, y + 1, &mut v));
                    ix.extend([a, b, c, a, c, d]);
                }
            }
        }
        (v, ix)
    }
}

/// How near the closest field is, `TURNED` at its edge, and the place across its rows. Nothing where it would reach a road or
/// where two fields would pull the rows different ways.
fn turned(w: &World, g: &LaneGraph, p: Vec2, fields: &[Obb]) -> Vec2 {
    let away = |o: &Obb| o.distance(p);
    let Some(o) = fields.iter().min_by(|a, b| away(a).total_cmp(&away(b))) else { return Vec2::ZERO };
    let mut far = away(o);
    if far >= TURNED {
        return Vec2::ZERO;
    }
    if let Some(other) = fields.iter().filter(|x| x.c != o.c).map(away).min_by(f32::total_cmp) {
        far = far.max(TURNED - other);
    }
    let road = g.nearest_seg(p, 45.0, |s| w.net.seg(s).structure != Structure::Tunnel && g.seg(s).is_some()).map_or(f32::MAX, |(s, _, d)| d - w.net.road(s).half());
    far = far.max(TURNED - road * 1.6);
    vec2((TURNED - far).max(0.0), (p - o.c).dot(o.dir))
}
/// Ground colour, and how built-up it is.
fn land(w: &World, p: Vec2, z: f32, up: f32) -> ([u8; 4], f32) {
    // Areas fade into each other.
    let mut c = Vec3::ZERO;
    let mut town = 0.0;
    let j = vec2(rng::noise(5, p.x / 60.0, p.y / 60.0), rng::noise(6, p.x / 60.0, p.y / 60.0)) * 26.0;
    for o in [vec2(-28.0, -28.0), vec2(28.0, -28.0), vec2(28.0, 28.0), vec2(-28.0, 28.0)] {
        let q = (p + o + j).clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0));
        let a = w.areas.cells[AreaMap::index(q)];
        let (k, t) = match a.kind {
            AreaType::Residential if a.level <= 1 => (vec3(0.57, 0.46, 0.32), 0.5),
            AreaType::Residential => (vec3(0.41, 0.47, 0.25), 0.3),
            AreaType::Commercial => (vec3(0.53, 0.50, 0.45), 0.9),
            AreaType::Industry => (vec3(0.55, 0.49, 0.42), 0.8),
            AreaType::Escarpment => (vec3(0.40, 0.45, 0.24), 0.0),
            AreaType::Water => (vec3(0.45, 0.47, 0.28), 0.0),
            AreaType::Countryside => (field(q), 0.0),
        };
        c += k * 0.25;
        town += t * 0.25;
    }
    // Damp green by the water, sand at the edge, red rock on steep slopes.
    let wet = (1.0 - (z - 1.5) / 7.0).clamp(0.0, 1.0);
    c = c.lerp(vec3(0.33, 0.44, 0.19), wet * 0.55 * (1.0 - town));
    c = c.lerp(vec3(0.72, 0.62, 0.45), ((1.6 - z) / 1.4).clamp(0.0, 1.0) * 0.8);
    c = c.lerp(vec3(0.50, 0.34, 0.25), ((0.95 - up) * 9.0).clamp(0.0, 1.0));
    c *= 0.94 + 0.1 * rng::fbm(8, p.x / 230.0, p.y / 230.0, 2);
    let f = |x: f32| (x.clamp(0.0, 1.0) * 255.0) as u8;
    ([f(c.x), f(c.y), f(c.z), 255], town)
}
/// Patchwork of fields and bush.
fn field(p: Vec2) -> Vec3 {
    let a = 0.35f32;
    let q = vec2(p.x * a.cos() - p.y * a.sin(), p.x * a.sin() + p.y * a.cos());
    if rng::fbm(41, p.x / 700.0, p.y / 700.0, 2) > 0.02 {
        return vec3(0.44, 0.45, 0.23);
    }
    let cell = (q / vec2(210.0, 130.0)).floor();
    match hash3(9, cell.x as i64 as u64, cell.y as i64 as u64) % 6 {
        0 => vec3(0.34, 0.46, 0.18),
        1 => vec3(0.67, 0.58, 0.32),
        2 => vec3(0.53, 0.36, 0.25),
        3 => vec3(0.40, 0.48, 0.21),
        4 => vec3(0.72, 0.63, 0.38),
        _ => vec3(0.56, 0.50, 0.28),
    }
}

/// Wild and garden trees, the same every time for the same map.
pub fn trees(w: &World, g: &LaneGraph, ground: &Ground, wanted: &(impl Fn(Vec2) -> bool + Sync), taken: &(impl Fn(Vec2) -> bool + Sync)) -> Vec<crate::roads::TreeSpot> {
    let gap = 16.0;
    let n = (2.0 * HALF / gap) as usize;
    (0..n * n)
        .into_par_iter()
        .filter_map(|k| {
            let h = hash2(w.seed ^ 0x7ee, k as u64);
            let p = vec2((k % n) as f32 + rng::unit(h), (k / n) as f32 + rng::unit(hash2(h, 1))) * gap - Vec2::splat(HALF);
            if !wanted(p) {
                return None;
            }
            let c = w.areas.cells[AreaMap::index(p.clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0)))];
            let thick = rng::fbm(41, p.x / 700.0, p.y / 700.0, 2) * 0.5 + rng::fbm(43, p.x / 160.0, p.y / 160.0, 2) * 0.5;
            let share = match c.kind {
                AreaType::Countryside => (0.10 + thick * 1.1).clamp(0.012, 0.6),
                AreaType::Escarpment => (0.28 + thick).clamp(0.05, 0.75),
                // Gardens everywhere, thickening into small groves.
                AreaType::Residential => [0.10, 0.26, 0.24, 0.20][c.level.min(3) as usize] + (thick * 1.6).max(0.0),
                AreaType::Commercial => 0.10 + (thick * 1.3).max(0.0),
                AreaType::Industry => 0.05 + (thick * 0.5).max(0.0),
                AreaType::Water => 0.0,
            };
            if rng::unit(hash2(h, 2)) > share {
                return None;
            }
            if taken(p) {
                return None;
            }
            let z = ground.sample(p);
            if z < 1.0 || w.terrain.slope(p) > 0.55 {
                return None;
            }
            if w.grid.query(&Aabb::around(p, 4.0)).into_iter().any(|b| w.buildings[b].obb.distance(p) < 2.6) {
                return None;
            }
            if g.nearest_seg(p, 24.0, |s| w.net.seg(s).structure != Structure::Tunnel && g.seg(s).is_some_and(|q| q.centre.nearest(p).1 < w.net.road(s).half() + 2.5)).is_some() {
                return None;
            }
            let r = rng::unit(hash2(h, 3));
            let by_water = z < 5.0;
            let kind = match c.kind {
                AreaType::Countryside => if by_water && r < 0.4 { 2 } else if r < 0.72 { 0 } else { 1 },
                AreaType::Escarpment => if by_water && r < 0.5 { 2 } else if r < 0.4 { 0 } else { 1 },
                _ => if r < 0.2 { 2 } else if r < 0.4 { 0 } else { 1 },
            };
            Some(crate::roads::TreeSpot { pos: p.extend(z - 0.1), kind, size: 0.75 + 0.6 * rng::unit(hash2(h, 4)), seed: h })
        })
        .collect()
}

/// What use has left on a road: laid over the finished surface, which it darkens or tints.
#[repr(C)]
#[derive(Clone, Copy, Debug, Pod, Zeroable)]
pub struct WearVert {
    pub pos: [f32; 3],
    /// Across and along, in centimetres.
    pub at: [i16; 2],
    /// Half its width and length, in centimetres.
    pub size: [i16; 2],
    /// Kind of mark, a number of its own, and strength.
    pub kind: [u8; 4],
}
/// Kinds of mark; the numbers are shared with `fs_wear`.
#[derive(Clone, Copy, PartialEq)]
enum Mark {
    /// Wheel tracks in a lane, with oil and rubber towards the stop line.
    Tracks = 0,
    /// Wheel tracks through a junction.
    Turn = 1,
    Ruts = 2,
    Patch = 3,
    Cover = 4,
    /// Where tar or soil meets the grass.
    Verge = 5,
    Gutter = 6,
    /// Drips under parked engines.
    Bays = 7,
}
#[derive(Default)]
pub struct Wear {
    pub v: Vec<WearVert>,
    pub i: Vec<u32>,
}
impl Wear {
    /// A band along a path. `cols` are offsets to the left with a height; `zero` is the offset and `from` the place along
    /// that the pattern is measured from, `way` the direction in which it is measured.
    #[allow(clippy::too_many_arguments)]
    fn band(&mut self, path: &Path, cols: &[(f32, f32)], zero: (f32, f32), from: f32, way: f32, size: Vec2, kind: Mark, seed: u64, strength: f32) {
        let cm = |x: f32| (x * 100.0).clamp(-32000.0, 32000.0) as i16;
        let n = cols.len() as u32;
        for (k, (p, s)) in path.points().iter().zip(path.distances()).enumerate() {
            let l = left_of(path.dir(*s));
            let start = self.v.len() as u32;
            for (o, z) in cols {
                self.v.push(WearVert { pos: (*p + (l * *o).extend(*z + 0.03)).to_array(), at: [cm((*o - zero.0) * zero.1), cm((s - from) * way)], size: [cm(size.x), cm(size.y)], kind: [kind as u8, seed as u8, (strength * 255.0) as u8, 0] });
            }
            if k > 0 {
                for c in 0..n - 1 {
                    let (a, b) = (start - n + c, start + c);
                    self.i.extend([a, a + 1, b + 1, a, b + 1, b]);
                }
            }
        }
    }
    pub fn segment(&mut self, w: &World, g: &LaneGraph, id: SegId) {
        let (Some(q), seg, rt) = (g.seg(id), w.net.seg(id), w.net.road(id)) else { return };
        if seg.structure == Structure::Tunnel || rt.class == RoadClass::Path {
            return;
        }
        let len = q.centre.len();
        let body = q.centre.sub(q.trim[0], (len - q.trim[1]).max(q.trim[0] + 0.05));
        let len = body.len();
        let seed = hash2(q.centre.start().x.to_bits() as u64, q.centre.start().y.to_bits() as u64);
        let dirt = rt.surface == Surface::Dirt;
        let tar = matches!(rt.surface, Surface::Asphalt | Surface::Heavy);
        for l in q.links.iter().filter(|l| **l != NO_IX) {
            let link = &g.links[*l as usize];
            let halt = w.net.node(link.to).segs().len() > 2 || w.net.node(link.to).crossing;
            for x in link.lanes.clone() {
                let lane = &g.lanes[x as usize];
                let h = lane.width * 0.5;
                // Heavy traffic goes on the lane by the kerb.
                let k = if dirt { 1.0 } else if rt.class == RoadClass::Local { 0.6 } else { 0.8 + 0.2 * rng::unit(hash2(seed, x as u64 & 1)) };
                self.band(&lane.path, &[(h, 0.0), (-h, 0.0)], (0.0, 1.0), if halt { lane.len } else { lane.len + 300.0 }, -1.0, vec2(h, lane.len), if dirt { Mark::Ruts } else { Mark::Tracks }, hash2(seed, x as u64), k);
            }
        }
        // The edges.
        let town = matches!(w.areas.cells[AreaMap::index(body.pos(body.len() * 0.5).clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0)))].kind, AreaType::Commercial | AreaType::Industry) as u32 as f32;
        let half = rt.half();
        let (cl, cr) = rt.carriageway();
        for (side, c) in [(1.0f32, cl), (-1.0, cr)] {
            let mut cols: Vec<(f32, f32)> = if rt.has_pavement() {
                vec![(c - 1.0, 0.0), (c - 0.02, 0.0)]
            } else if seg.structure == Structure::Bridge {
                continue;
            } else {
                let mut v = vec![(c - 1.1, 0.0), (c, 0.0)];
                if half > c + 0.1 {
                    v.push((half, 0.0));
                }
                v.push((half + 2.5, -1.05));
                v
            };
            cols.iter_mut().for_each(|x| x.0 *= side);
            if side > 0.0 {
                cols.reverse();
            }
            self.band(&body, &cols, (c * side, side), 0.0, 1.0, vec2(dirt as u32 as f32, town), if rt.has_pavement() { Mark::Gutter } else { Mark::Verge }, seed, 1.0);
            // Behind a pavement the grass is worn too.
            if rt.has_pavement() && seg.structure == Structure::Ground {
                let z = if rt.surface == Surface::Dirt { 0.0 } else { crate::roads::KERB };
                let mut cols = [(half * side, z), ((half + 2.5) * side, -1.05)];
                if side > 0.0 {
                    cols.reverse();
                }
                self.band(&body, &cols, (half * side, side), 0.0, 1.0, vec2(dirt as u32 as f32, town), Mark::Verge, seed ^ 1, if dirt || town > 0.0 { 1.0 } else { 0.7 });
            }
        }
        if !tar {
            return;
        }
        if !seg.parking_removed {
            for (s, c) in rt.placed().filter(|s| s.0.kind == StripKind::Parking) {
                let h = s.width * 0.5;
                self.band(&body, &[(c + h, 0.0), (c - h, 0.0)], (c, 1.0), 7.0, 1.0, vec2(h, 0.0), Mark::Bays, seed, 1.0);
            }
        }
        // Mended trenches and holes, and lids of drains.
        let mut r = Rng::new(seed ^ 0x3a7);
        let mut at = r.range(8.0, 40.0);
        while at < len - 12.0 {
            let whole = r.chance(0.4);
            let (a, b) = if r.chance(0.5) { (-cr, if whole { cl } else { 0.0 }) } else { (if whole { -cr } else { 0.0 }, cl) };
            match r.below(5) {
                // Across the road, for a pipe.
                0 | 1 => {
                    let h = r.range(0.35, 0.65);
                    self.piece(&body, at - h, at + h, (a + b) * 0.5, (b - a) * 0.5 - 0.05, Mark::Patch, r.u64());
                }
                // Along it, for a cable.
                2 => {
                    let l = r.range(5.0, 16.0).min(len * 0.2);
                    self.piece(&body, at - l, at + l, r.range(-cr + 1.0, cl - 1.0), r.range(0.3, 0.5), Mark::Patch, r.u64());
                }
                _ => {
                    let (l, h) = (r.range(0.6, 1.9), r.range(0.4, 0.95));
                    self.piece(&body, at - l, at + l, r.range(-cr + 1.2, cl - 1.2), h, Mark::Patch, r.u64());
                }
            }
            if rt.has_pavement() && r.chance(0.6) {
                self.piece(&body, at + 5.6, at + 6.4, r.range(-cr + 1.2, cl - 1.2), 0.4, Mark::Cover, r.u64());
            }
            at += r.range(14.0, 75.0);
        }
    }
    #[allow(clippy::too_many_arguments)]
    fn piece(&mut self, body: &Path, a: f32, b: f32, off: f32, half: f32, kind: Mark, seed: u64) {
        let p = body.sub(a.max(0.0), b.min(body.len()));
        let l = p.len() * 0.5;
        self.band(&p, &[(off + half, 0.0), (off - half, 0.0)], (off, 1.0), l, 1.0, vec2(half, l), kind, seed, 1.0);
    }
    pub fn junction(&mut self, w: &World, g: &LaneGraph, n: NodeId) {
        let Some(j) = g.junction(n) else { return };
        for c in &j.conns {
            let k = &g.conns[*c as usize];
            let rt = w.net.road(g.lanes[k.from as usize].seg);
            if rt.class == RoadClass::Path || w.net.seg(g.lanes[k.from as usize].seg).structure == Structure::Tunnel {
                continue;
            }
            // Where the turns share the road, each leaves a fainter trace.
            let share = 1.0 / (g.lanes[k.from as usize].conns.len().max(1) as f32).sqrt();
            let kind = if rt.surface == Surface::Dirt { Mark::Ruts } else { Mark::Turn };
            self.band(&k.path, &[(1.3, 0.0), (-1.3, 0.0)], (0.0, 1.0), k.len + 300.0, -1.0, vec2(1.3, k.len), kind, *c as u64, share * if kind == Mark::Ruts { 0.6 } else { 0.9 });
        }
    }
}
