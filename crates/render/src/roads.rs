//! Road surfaces, kerbs, markings, bridges and street furniture, made from the lane graph.
use crate::mesh::*;
use bytemuck::{Pod, Zeroable};
use lwr_core::geom::{left_of, rotate};
use lwr_core::*;
use lwr_world::graph::{Junction, SegGeom};
use lwr_world::roads::{StripKind, Surface};
use lwr_world::{Control, LaneGraph, Network, RoadClass, Segment, Terrain};

pub const KERB: f32 = 0.13;
const WHITE: [u8; 4] = [226, 226, 218, 255];
const YELLOW: [u8; 4] = [226, 176, 52, 255];
const CONCRETE: [u8; 4] = [158, 154, 146, 255];
const KERBSTONE: [u8; 4] = [172, 168, 160, 255];
const PAVING: [u8; 4] = [150, 138, 126, 255];
const GRASS: [u8; 4] = [110, 118, 62, 255];
/// The watered lawn on the island of a roundabout.
const LAWN: [u8; 4] = [88, 122, 54, 255];

/// Overlay ribbon: a lane or connector with its number, coloured from a table each frame.
#[repr(C)]
#[derive(Clone, Copy, Debug, Pod, Zeroable)]
pub struct LaneVert {
    pub pos: [f32; 3],
    pub id: u32,
}

#[derive(Clone, Copy, Debug)]
pub struct TreeSpot {
    pub pos: Vec3,
    pub kind: u8,
    pub size: f32,
    pub seed: u64,
}

#[derive(Default)]
pub struct RoadMesh {
    /// Seen from any distance.
    pub base: Mesh,
    /// Markings, kerbs, posts: only near the camera.
    pub detail: Mesh,
    pub lanes: Vec<LaneVert>,
    pub lane_ix: Vec<u32>,
    pub trees: Vec<TreeSpot>,
    /// Detailed props along the road.
    pub props: Vec<crate::assets::Placed>,
    /// Spaces along the kerb where cars may stand: place and heading.
    pub bays: Vec<(Vec3, Vec2)>,
    /// Street lamp heads, for pools of light.
    pub lamps: Vec<Vec3>,
}

struct Span {
    a: (f32, f32),
    b: (f32, f32),
    m: Mat,
    c: [u8; 4],
}
fn span(a: (f32, f32), b: (f32, f32), m: Mat, c: [u8; 4]) -> Span {
    Span { a, b, m, c }
}

/// Pulls a cross-section along a path. Spans run from left to right, seen from above.
fn loft(out: &mut Mesh, path: &Path, spans: &[Span], start: f32) {
    let pts = path.points();
    let dist = path.distances();
    let n = pts.len();
    let side: Vec<Vec2> = (0..n)
        .map(|i| {
            let d0 = if i > 0 { (pts[i] - pts[i - 1]).truncate().normalize_or_zero() } else { (pts[1] - pts[0]).truncate().normalize_or_zero() };
            let d1 = if i + 1 < n { (pts[i + 1] - pts[i]).truncate().normalize_or_zero() } else { d0 };
            let m = (d0 + d1).normalize_or(d0);
            left_of(m) / m.dot(d0).max(0.5)
        })
        .collect();
    for s in spans {
        let mut prev = [0u32; 2];
        for i in 0..n {
            let at = |o: (f32, f32)| pts[i] + (side[i] * o.0).extend(o.1);
            let (p, q) = (at(s.a), at(s.b));
            let f = if i + 1 < n { pts[i + 1] - pts[i] } else { pts[i] - pts[i - 1] };
            let nrm = f.cross(p - q).normalize_or(Vec3::Z);
            let l = start + dist[i];
            // Upright faces are measured by height.
            let across = |o: (f32, f32)| if (s.a.0 - s.b.0).abs() < 0.02 { o.1 } else { o.0 };
            let k = [out.vert(p, nrm, s.m, s.c, vec2(l, across(s.a))), out.vert(q, nrm, s.m, s.c, vec2(l, across(s.b)))];
            if i > 0 {
                out.i.extend([prev[0], prev[1], k[1], prev[0], k[1], k[0]]);
            }
            prev = k;
        }
    }
}
fn stripe(out: &mut Mesh, path: &Path, from: f32, to: f32, off: f32, width: f32, c: [u8; 4]) {
    if to - from < 0.05 {
        return;
    }
    let p = path.sub(from.max(0.0), to.min(path.len()));
    loft(out, &p, &[span((off + width * 0.5, 0.012), (off - width * 0.5, 0.012), Mat::Paint, c)], 0.0);
}
fn dashes(out: &mut Mesh, path: &Path, from: f32, to: f32, off: f32, width: f32, on: f32, gap: f32, c: [u8; 4]) {
    let mut s = from + gap * 0.5;
    while s < to {
        stripe(out, path, s, (s + on).min(to), off, width, c);
        s += on + gap;
    }
}

/// Marks on the ground at a point, in local coordinates: x forward, y left.
struct Pad<'a> {
    out: &'a mut Mesh,
    o: Vec3,
    d: Vec2,
    /// Climb per metre forward.
    grade: f32,
}
impl Pad<'_> {
    fn at(&self, p: [f32; 2]) -> Vec3 {
        self.o + (self.d * p[0] + left_of(self.d) * p[1]).extend(p[0] * self.grade + 0.014)
    }
    fn quad(&mut self, p: [[f32; 2]; 4], c: [u8; 4]) {
        let q = p.map(|x| self.at(x));
        self.out.quad(q, Mat::Paint, c);
    }
    fn tri(&mut self, p: [[f32; 2]; 3], c: [u8; 4]) {
        let q = p.map(|x| self.at(x));
        self.out.tri(q, Mat::Paint, c);
    }
    /// Turn arrows, tip about 5 m past the origin.
    fn arrow(&mut self, turns: TurnMask) {
        let c = WHITE;
        self.quad([[0.0, -0.08], [2.9, -0.08], [2.9, 0.08], [0.0, 0.08]], c);
        if turns & Turn::Ahead.bit() != 0 || turns == 0 {
            self.quad([[2.9, -0.08], [3.6, -0.08], [3.6, 0.08], [2.9, 0.08]], c);
            self.tri([[3.6, -0.34], [5.0, 0.0], [3.6, 0.34]], c);
        }
        for (t, s) in [(Turn::Left, 1.0f32), (Turn::Right, -1.0)] {
            if turns & t.bit() != 0 {
                let y = |v: f32| v * s;
                let mut q = |a: [[f32; 2]; 4]| if s > 0.0 { self.quad(a, c) } else { self.quad([a[3], a[2], a[1], a[0]], c) };
                q([[2.0, y(0.08)], [2.9, y(0.62)], [2.75, y(0.72)], [1.75, y(0.08)]]);
                let (a, b, e) = ([2.35, y(0.62)], [3.3, y(0.62)], [2.82, y(1.25)]);
                if s > 0.0 { self.tri([a, b, e], c) } else { self.tri([b, a, e], c) }
            }
        }
        if turns & Turn::UTurn.bit() != 0 {
            self.quad([[1.9, -0.75], [2.05, -0.75], [2.05, 0.08], [1.9, 0.08]], c);
            self.tri([[1.98, -1.05], [1.2, -0.72], [1.98, -0.45]], c);
        }
    }
}

/// Colours of kiosks and umbrellas.
const BRIGHT: [u32; 6] = [0xc8452f, 0x2f7f5a, 0x2c62a0, 0xd9a32a, 0x7a3f82, 0x1f8c94];

/// Power lines keep to the same side of the compass, so that they run on from road to road.
fn pole_side(d: Vec2) -> f32 {
    if left_of(d).dot(vec2(0.35, 0.94)) > 0.0 { 1.0 } else { -1.0 }
}

pub struct Maker<'a> {
    pub net: &'a Network,
    pub g: &'a LaneGraph,
    pub terrain: &'a Terrain,
    /// Open stretches in front of tunnel mouths.
    pub cuts: &'a std::collections::HashMap<SegId, Vec<(f32, f32)>>,
    /// Roads by night: whether an area is lit.
    pub urban: &'a (dyn Fn(Vec2) -> bool + Sync),
}

impl Maker<'_> {
    pub fn segment(&self, id: SegId, out: &mut RoadMesh) {
        let (Some(q), seg) = (self.g.seg(id), self.net.seg(id)) else { return };
        let rt = self.net.road(id);
        let len = q.centre.len();
        self.ribbons(q, out);
        if seg.structure == Structure::Tunnel {
            self.portals(id, q, out);
            return;
        }
        let body = q.centre.sub(q.trim[0], (len - q.trim[1]).max(q.trim[0] + 0.05));
        let half = rt.half();
        let bridge = seg.structure == Structure::Bridge;
        if rt.class == RoadClass::Path {
            self.footbridge(&body, half, out);
            return;
        }
        // Surface: one span per run of strips of the same kind.
        let (asphalt, tint) = match rt.surface {
            Surface::Asphalt => (Mat::Asphalt, [74, 74, 76, 255]),
            Surface::Heavy => (Mat::Asphalt, [92, 90, 88, 255]),
            Surface::Paved => (Mat::Paving, [142, 104, 86, 255]),
            Surface::Dirt => (Mat::Dirt, [150, 104, 72, 255]),
        };
        let mut base = vec![];
        let mut fine = vec![];
        let strips: Vec<_> = rt.placed().collect();
        let high = |k: StripKind| matches!(k, StripKind::Pavement | StripKind::Median) || k == StripKind::Verge && rt.has_pavement();
        let z = |k: StripKind| if high(k) { KERB } else { 0.0 };
        for (i, (s, c)) in strips.iter().enumerate() {
            let (l, r) = (c + s.width * 0.5, c - s.width * 0.5);
            let h = z(s.kind);
            let (m, col) = match s.kind {
                StripKind::Pavement if rt.class == RoadClass::Local && s.width < 1.7 => (Mat::Dirt, [156, 120, 92, 255]),
                StripKind::Pavement => (Mat::Paving, PAVING),
                StripKind::Verge => (Mat::Grass, GRASS),
                StripKind::Median if s.width >= 2.0 => (Mat::Grass, GRASS),
                StripKind::Median => (Mat::Concrete, CONCRETE),
                StripKind::Shoulder => (asphalt, shade(tint, 1.12)),
                StripKind::Parking => (asphalt, shade(tint, 1.08)),
                _ if s.mask == ClassMask::TRANSIT || s.mask == ClassMask::BUS_ONLY => (asphalt, [128, 62, 54, 255]),
                _ => (asphalt, tint),
            };
            let same = base.last_mut().filter(|b: &&mut Span| b.m == m && b.c == col && (b.b.1 - h).abs() < 0.01 && (b.b.0 - l).abs() < 0.01);
            if let Some(b) = same { b.b.0 = r } else { base.push(span((l, h), (r, h), m, col)) }
            // Kerb face towards the lower neighbour.
            if let Some((n, _)) = strips.get(i + 1) {
                let (a, b) = (h, z(n.kind));
                if (a - b).abs() > 0.01 {
                    fine.push(span((r, a), (r, b), Mat::Concrete, KERBSTONE));
                }
            }
        }
        let edge = [z(strips[0].0.kind), z(strips[strips.len() - 1].0.kind)];
        if bridge {
            let c = CONCRETE;
            base.extend([
                span((half + 0.35, edge[0] - 1.2), (half + 0.35, 0.95), Mat::Concrete, c),
                span((half + 0.35, 0.95), (half + 0.05, 0.95), Mat::Concrete, c),
                span((half + 0.05, 0.95), (half + 0.05, edge[0]), Mat::Concrete, c),
                span((-half - 0.05, edge[1]), (-half - 0.05, 0.95), Mat::Concrete, c),
                span((-half - 0.05, 0.95), (-half - 0.35, 0.95), Mat::Concrete, c),
                span((-half - 0.35, 0.95), (-half - 0.35, edge[1] - 1.2), Mat::Concrete, c),
                span((-half - 0.35, -1.2), (half + 0.35, -1.2), Mat::Concrete, shade(c, 0.7)),
            ]);
            self.piers(&body, half, out);
        } else {
            // Shoulders of earth hide the join with the ground.
            base.push(span((half + 2.6, -1.1), (half, edge[0]), Mat::Grass, GRASS));
            base.push(span((-half, edge[1]), (-half - 2.6, -1.1), Mat::Grass, GRASS));
        }
        loft(&mut out.base, &body, &base, q.trim[0]);
        loft(&mut out.detail, &body, &fine, q.trim[0]);
        self.markings(id, seg, q, &body, out);
        self.furniture(id, seg, q, &body, out);
    }

    fn ribbons(&self, q: &SegGeom, out: &mut RoadMesh) {
        for l in q.links.iter().filter(|l| **l != NO_IX) {
            for x in self.g.links[*l as usize].lanes.clone() {
                let lane = &self.g.lanes[x as usize];
                ribbon(out, &lane.path, lane.width * 0.42, x);
            }
        }
    }

    fn markings(&self, id: SegId, seg: &Segment, q: &SegGeom, body: &Path, out: &mut RoadMesh) {
        let rt = self.net.road(id);
        if matches!(rt.surface, Surface::Dirt) || matches!(rt.class, RoadClass::Path) {
            return;
        }
        let len = body.len();
        let o = &mut out.detail;
        let strips: Vec<_> = rt.placed().collect();
        // Centre line where the two directions touch.
        for w in strips.windows(2) {
            if w[0].0.kind == StripKind::Forward && w[1].0.kind == StripKind::Back {
                let x = w[1].1 + w[1].0.width * 0.5;
                let hold = if rt.class == RoadClass::Local { 12.0f32 } else { 28.0 }.min(len * 0.5);
                let wide = rt.count(true) > 1 || rt.count(false) > 1;
                if seg.no_overtaking || wide {
                    let gap = if wide { 0.14 } else { 0.0 };
                    stripe(o, body, 0.0, len, x + gap, 0.11, WHITE);
                    if wide {
                        stripe(o, body, 0.0, len, x - gap, 0.11, WHITE);
                    }
                } else if rt.class != RoadClass::Local || len > 40.0 {
                    let solid = |n: NodeId| self.net.node(n).segs().len() > 2;
                    let (a, b) = (if solid(seg.a) { hold } else { 0.0 }, if solid(seg.b) { hold } else { 0.0 });
                    stripe(o, body, 0.0, a, x, 0.11, WHITE);
                    stripe(o, body, len - b, len, x, 0.11, WHITE);
                    dashes(o, body, a, len - b, x, 0.11, 3.0, 6.0, WHITE);
                }
            }
        }
        // Yellow edges on open roads.
        if matches!(rt.class, RoadClass::Motorway | RoadClass::Rural | RoadClass::Ramp) || strips.iter().any(|s| s.0.kind == StripKind::Shoulder) {
            for (i, (s, c)) in strips.iter().enumerate().filter(|x| x.1.0.is_lane()) {
                if i == 0 || !strips[i - 1].0.is_lane() {
                    stripe(o, body, 0.0, len, c + s.width * 0.5 - 0.1, 0.13, YELLOW);
                }
                if i + 1 == strips.len() || !strips[i + 1].0.is_lane() {
                    stripe(o, body, 0.0, len, c - s.width * 0.5 + 0.1, 0.13, YELLOW);
                }
            }
        }
        // Parking bays.
        if !seg.parking_removed {
            for (s, c) in strips.iter().filter(|s| s.0.kind == StripKind::Parking) {
                let left = *c > 0.0;
                let n = ((len - 14.0) / 6.5).floor().max(0.0) as usize;
                for k in 0..=n {
                    let d = 7.0 + k as f32 * 6.5;
                    if d > len - 6.0 {
                        break;
                    }
                    let inner = if left { c - s.width * 0.5 } else { c + s.width * 0.5 };
                    let (p, dir) = (body.at(d), body.dir(d));
                    let m = p + (left_of(dir) * c).extend(0.0);
                    let mut pad = Pad { out: o, o: m, d: dir, grade: 0.0 };
                    let h = s.width * 0.5;
                    pad.quad([[-0.05, -h], [0.05, -h], [0.05, h], [-0.05, h]], WHITE);
                    let _ = inner;
                    if k < n {
                        let e = body.at(d + 3.25);
                        let dir = body.dir(d + 3.25);
                        out.bays.push((e + (left_of(dir) * c).extend(0.0), if left { dir } else { -dir }));
                    }
                }
            }
        }
        // Lane by lane.
        for l in q.links.iter().filter(|l| **l != NO_IX) {
            let link = &self.g.links[*l as usize];
            let node = self.net.node(link.to);
            let joint = node.segs().len() <= 2 && !node.crossing;
            let signals = matches!(node.control, Control::Signals(_));
            let many = link.lanes.len() > 1;
            for x in link.lanes.clone() {
                let lane = &self.g.lanes[x as usize];
                let n = lane.len;
                if lane.right != NO_IX {
                    let solid = lane.solid_right.min(n);
                    let (on, gap) = if rt.class == RoadClass::Motorway { (4.0, 8.0) } else { (2.0, 4.0) };
                    dashes(o, &lane.path, 0.0, n - solid, -lane.width * 0.5, 0.11, on, gap, WHITE);
                    stripe(o, &lane.path, n - solid, n, -lane.width * 0.5, 0.11, WHITE);
                }
                if rt.class == RoadClass::Ring && lane.conns.len() < 2 && !signals {
                    continue;
                }
                let end = Pad { out: o, o: lane.path.at(n - 0.2), d: lane.path.end_dir(), grade: 0.0 };
                let mut end = end;
                let w = lane.width * 0.5 - 0.1;
                let conns = || lane.conns.iter().map(|c| &self.g.conns[*c as usize]);
                let stop = conns().any(|c| c.stop) || signals;
                let yields = conns().any(|c| c.rank >= 4) && conns().all(|c| c.rank >= 4);
                if !joint && stop {
                    end.quad([[-0.45, -w], [0.0, -w], [0.0, w], [-0.45, w]], WHITE);
                } else if !joint && yields {
                    let k = (w * 2.0 / 0.9).floor().max(1.0);
                    for i in 0..k as i32 {
                        let y = -w + (i as f32 + 0.2) * 2.0 * w / k;
                        end.quad([[-0.25, y], [0.0, y], [0.0, y + 0.55], [-0.25, y + 0.55]], WHITE);
                    }
                }
                // Arrows where lanes differ.
                let all = conns().fold(0, |a, c| a | c.turn.bit());
                if !joint && many && all != 0 && n > 22.0 && !matches!(rt.class, RoadClass::Ring) {
                    for d in [7.0, 34.0, 61.0] {
                        if n > d + 14.0 {
                            let s = n - d - 5.0;
                            let z = lane.path.at((s + 5.0).min(n)).z - lane.path.at(s).z;
                            Pad { out: o, o: lane.path.at(s), d: lane.path.dir(s), grade: z / 5.0 }.arrow(all);
                        }
                    }
                }
                let bus = lane.rule_mask.map(|m| m.0).unwrap_or(lane.mask);
                if (bus == ClassMask::TRANSIT || bus == ClassMask::BUS_ONLY) && lane.rule_mask.is_some() {
                    let p = lane.path.sub(1.0, n - 1.0);
                    loft(o, &p, &[span((w, 0.006), (-w, 0.006), Mat::Asphalt, [128, 62, 54, 255])], 0.0);
                }
            }
        }
    }

    fn furniture(&self, id: SegId, seg: &Segment, q: &SegGeom, body: &Path, out: &mut RoadMesh) {
        let rt = self.net.road(id);
        let len = body.len();
        let half = rt.half();
        let mid = body.pos(len * 0.5);
        let town = (self.urban)(mid);
        let seed = hash2(q.centre.start().x.to_bits() as u64, q.centre.start().y.to_bits() as u64);
        let bridge = seg.structure == Structure::Bridge;
        // Where along the road something stands already, and how far to the left.
        let mut taken: Vec<(f32, f32)> = vec![];
        // Lamps.
        let lit = town && rt.surface != Surface::Dirt || matches!(rt.class, RoadClass::Ring | RoadClass::Motorway) || half > 9.0;
        if lit && len > 12.0 && rt.class != RoadClass::Path {
            let gap = if rt.class == RoadClass::Motorway { 44.0 } else { 34.0 };
            let n = (len / gap).round().max(1.0) as usize;
            let both = half > 9.0;
            for k in 0..n {
                let s = (k as f32 + 0.5) * len / n as f32;
                for side in if both { vec![1.0, -1.0] } else { vec![if k % 2 == 0 { 1.0f32 } else { -1.0 }] } {
                    taken.push((s, (half - 0.35) * side));
                    let (p, d) = (body.at(s), body.dir(s));
                    let off = half - 0.35;
                    let foot = p + (left_of(d) * off * side).extend(KERB);
                    self.lamp(foot, -left_of(d) * side, if both { 9.0 } else { 7.0 }, out);
                }
            }
        }
        // Street trees on verges and wide medians.
        if !bridge {
            for (s, c) in rt.placed().filter(|s| matches!(s.0.kind, StripKind::Verge | StripKind::Median) && s.0.width >= 1.0) {
                if rt.surface == Surface::Dirt || rt.class == RoadClass::Ring || rt.class == RoadClass::Rural {
                    continue;
                }
                let mut d = 9.0;
                let mut k = 0u64;
                while d < len - 12.0 {
                    let h = hash3(seed, k, (c * 10.0) as i64 as u64);
                    if rng::unit(h) < 0.62 {
                        let p = body.at(d) + (left_of(body.dir(d)) * c).extend(KERB);
                        taken.push((d, c));
                        out.trees.push(TreeSpot { pos: p, kind: if s.kind == StripKind::Median { 2 } else { (seed % 2) as u8 }, size: 0.55 + 0.25 * rng::unit(hash2(h, 1)), seed: h });
                    }
                    d += 13.0 + 8.0 * rng::unit(hash2(h, 2));
                    k += 1;
                }
            }
        }
        // Barriers on fast roads.
        if matches!(rt.class, RoadClass::Motorway) && !bridge {
            let rail = |x: f32| [span((x + 0.03, 0.42), (x + 0.03, 0.78), Mat::Metal, rgb(0xa9adb1)), span((x - 0.03, 0.78), (x - 0.03, 0.42), Mat::Metal, rgb(0xa9adb1))];
            for (s, c) in rt.placed().filter(|s| s.0.kind == StripKind::Median) {
                // Beside the trees, not through them.
                if self.rails(body, c + if s.width > 3.0 { 0.75 } else { 0.0 }, KERB, 0.0, len, out) {
                    continue;
                }
                loft(&mut out.detail, body, &rail(c), 0.0);
                let mut d = 2.0;
                while d < len {
                    let p = body.at(d) + (left_of(body.dir(d)) * c).extend(0.0);
                    out.detail.block(p, body.dir(d), vec3(0.05, 0.05, 0.36), Mat::Metal, rgb(0x8b8f93));
                    d += 6.0;
                }
            }
        }
        if !bridge {
            self.verges(seg, body, half, &mut taken, out);
            if town && rt.surface == Surface::Asphalt && rt.has_pavement() {
                self.ironwork(rt, body, seed, out);
            }
            if town && !matches!(rt.class, RoadClass::Ring | RoadClass::Path) && rt.surface != Surface::Dirt && rt.has_pavement() {
                self.pavement(rt, body, half, seed, &taken, out);
            }
            if !lit {
                self.power(id, out);
            }
            if town && rt.surface == Surface::Dirt && len > 60.0 && rng::unit(hash2(seed, 0x7e11)) < 0.3 {
                // A trader at the side of the track, across from the poles.
                let s = 20.0 + (len - 40.0) * rng::unit(hash2(seed, 0x7e12));
                let (p, d) = (body.at(s), body.dir(s));
                let l = left_of(d) * -pole_side(d);
                self.prop(out, false, "street_vendor", p + (l * (half + 0.1)).extend(-0.05), -l, Vec3::ONE, rgb(BRIGHT[seed as usize % 6]));
            }
        }
        // Signs, gantries, tolls.
        for (k, l) in q.links.iter().enumerate().filter(|l| *l.1 != NO_IX) {
            let link = &self.g.links[*l as usize];
            let first = &self.g.lanes[link.lanes.start as usize];
            if seg.ends[if k == 0 { 1 } else { 0 }].gantry && link.len > 60.0 {
                let s = (link.len - 90.0).max(link.len * 0.3);
                self.gantry(id, link, s, out);
            }
            if link.lanes.is_empty() {
                continue;
            }
            let node = self.net.node(link.to);
            let give = first.conns.iter().any(|c| self.g.conns[*c as usize].rank >= 4) && !matches!(node.control, Control::Signals(_));
            let stop = first.conns.iter().any(|c| self.g.conns[*c as usize].stop);
            if node.segs().len() > 2 && (give || stop) && link.len > 15.0 && link.class != RoadClass::Ring {
                let d = first.path.end_dir();
                let foot = first.path.at(first.len - 1.5) + (left_of(d) * (first.width * 0.5 + 0.6)).extend(KERB);
                // Detailed signs stand beyond parked cars and the shoulder.
                let edge = if k == 0 { rt.carriageway().0 } else { rt.carriageway().1 };
                let s = if k == 0 { len - 1.5 } else { 1.5 };
                let by_kerb = body.at(s) + (left_of(d) * (edge + 0.4)).extend(if rt.has_pavement() { KERB } else { 0.0 });
                self.sign(foot, by_kerb, d, stop, out);
            }
            if link.len > 70.0 && rt.has_pavement() && node.crossing && node.segs().len() > 2 && !matches!(node.control, Control::Signals(_)) && !bridge {
                let s = body.len() - 21.0;
                let (p, d) = if k == 0 { (body.at(s), body.dir(s)) } else { (body.at(21.0), -body.dir(21.0)) };
                let edge = if k == 0 { rt.carriageway().0 } else { rt.carriageway().1 };
                self.prop(out, false, "street_crossing", p + (left_of(d) * (edge + 0.4)).extend(KERB), d, Vec3::ONE, [255; 4]);
            }
            if link.class != RoadClass::Ring && node.segs().len() > 2 {
                self.chevron(link.to, first.path.end().z, first.path.end_dir(), out);
            }
            if let Some(t) = &seg.toll {
                self.toll(link, t.booths, k == 1 && !rt.has_median(), out);
            }
        }
    }
    /// Places a detailed prop with its forward side towards `dir`. Returns false when there is no such prop, so that the
    /// caller can draw it the old way.
    fn prop(&self, out: &mut RoadMesh, always: bool, name: &str, at: Vec3, dir: Vec2, size: Vec3, col: [u8; 4]) -> bool {
        let Some(prop) = crate::assets::prop(name) else { return false };
        out.props.push(crate::assets::Placed { prop, always, inst: crate::models::Inst::sized(at, dir, size, col) });
        true
    }
    /// A prop laid between two places, one of them higher perhaps. `long` is its length in the file.
    fn between(&self, out: &mut RoadMesh, name: &str, a: Vec3, b: Vec3, long: f32) -> bool {
        let Some(prop) = crate::assets::prop(name) else { return false };
        let run = (b - a).truncate();
        let inst = crate::models::Inst { pos: ((a + b) * 0.5).to_array(), scale: a.distance(b) / long, dir: run.normalize_or(Vec2::X).to_array(), pitch: (b.z - a.z).atan2(run.length()), flags: crate::models::STRETCH, col: [255; 4] };
        out.props.push(crate::assets::Placed { prop, always: false, inst });
        true
    }
    /// Lengths of crash barrier, `off` metres left of the middle and `up` metres above the road.
    fn rails(&self, body: &Path, off: f32, up: f32, from: f32, to: f32, out: &mut RoadMesh) -> bool {
        let n = ((to - from) / 6.0).round().max(1.0) as usize;
        let at = |i: usize| {
            let s = from + (to - from) * i as f32 / n as f32;
            body.at(s) + (left_of(body.dir(s)) * off).extend(up)
        };
        (0..n).all(|i| self.between(out, "street_guardrail", at(i), at(i + 1), 6.0))
    }
    /// What only detailed models show beside the road: crash barriers on banks and bends, marker posts, railings and keep-left signs.
    fn verges(&self, seg: &Segment, body: &Path, half: f32, taken: &mut Vec<(f32, f32)>, out: &mut RoadMesh) {
        let rt = self.net.lib.get(seg.road);
        let len = body.len();
        let strips: Vec<_> = rt.placed().collect();
        let open = matches!(rt.class, RoadClass::Motorway | RoadClass::Rural | RoadClass::Ramp) && rt.surface != Surface::Dirt && !rt.has_pavement();
        if open {
            for side in [1.0f32, -1.0] {
                let edge = if side > 0.0 { strips[0].0 } else { strips[strips.len() - 1].0 };
                let off = side * if edge.kind == StripKind::Verge { half - 0.45 } else { half + 0.25 };
                // Banks and the outside of bends, well away from slip roads.
                let near = if rt.class == RoadClass::Motorway { 48.0 } else { 26.0 };
                let steep = |s: f32| {
                    let (p, d) = (body.at(s), body.dir(s));
                    let l = left_of(d) * side;
                    let bend = (body.dir((s + 12.0).min(len)) - body.dir((s - 12.0).max(0.0))).dot(l);
                    bend < -0.075 || self.terrain.height(p.truncate() + l * (half + 13.0)) < p.z - 2.2
                };
                let mut s = near;
                let mut run: Option<f32> = None;
                let mut free = 0.0f32;
                while s < len {
                    let want = s < len - near && steep(s);
                    match (want, run) {
                        (true, None) => run = Some(s),
                        (false, Some(a)) => {
                            if s - a > 20.0 {
                                self.rails(body, off, 0.0, a, s, out);
                                free = s;
                            }
                            run = None;
                        }
                        _ => {}
                    }
                    if run.is_none() && s - free > 47.0 && s < len - 14.0 {
                        let (p, d) = (body.at(s), body.dir(s));
                        self.prop(out, false, "street_kerb_post", p + (left_of(d) * off).extend(-0.02), d * side, Vec3::ONE, [255; 4]);
                        free = s;
                    }
                    s += 12.0;
                }
            }
        }
        for (end, node) in [(0, seg.a), (1, seg.b)] {
            let node = self.net.node(node);
            if node.segs().len() < 3 || len < 34.0 {
                continue;
            }
            // Metres from the junction, and the way the road leaves it.
            let at = |s: f32| if end == 0 { (body.at(s), body.dir(s)) } else { (body.at(len - s), -body.dir(len - s)) };
            let turn = if end == 0 { 1.0f32 } else { -1.0 };
            for w in strips.windows(3).filter(|w| w[0].0.kind == StripKind::Forward && w[1].0.kind == StripKind::Median && w[2].0.kind == StripKind::Back && w[1].0.width >= 1.4) {
                let (p, d) = at(1.3);
                self.prop(out, false, "street_keep_left", p + (left_of(d) * w[1].1 * turn).extend(KERB), d, Vec3::ONE, [255; 4]);
            }
            if rt.has_pavement() && matches!(rt.class, RoadClass::Arterial | RoadClass::Collector) && matches!(node.control, Control::Signals(_)) {
                let (l, r) = rt.carriageway();
                for off in [l + 0.22, -r - 0.22] {
                    for k in 0..3 {
                        let place = |s: f32| {
                            let (p, d) = at(s);
                            p + (left_of(d) * off * turn).extend(KERB)
                        };
                        self.between(out, "street_railing", place(3.4 + k as f32 * 2.0), place(5.4 + k as f32 * 2.0), 2.0);
                    }
                    let s = if end == 0 { 6.4 } else { len - 6.4 };
                    taken.push((s, off));
                }
            }
        }
    }
    /// Benches, bins, kiosks and the like. A few to a street, always the same at the same place, and clear of junctions, lamps and trees.
    fn pavement(&self, rt: &lwr_world::RoadType, body: &Path, half: f32, seed: u64, taken: &[(f32, f32)], out: &mut RoadMesh) {
        let len = body.len();
        let mut r = Rng::new(seed ^ 0x57ee7);
        let strips: Vec<_> = rt.placed().map(|s| s.0).collect();
        let (l, rr) = rt.carriageway();
        let main = rt.class != RoadClass::Local;
        // The speed limit signs of `Scene` stand here.
        let signs = [(24.5, l + 0.4), (len - 24.5, -rr - 0.4)];
        let taken = [taken, &signs].concat();
        for side in [1.0f32, -1.0] {
            let kerb = if side > 0.0 { l } else { rr };
            let mut outer = strips.clone();
            if side < 0.0 {
                outer.reverse();
            }
            let walk = outer.first().filter(|s| s.kind == StripKind::Pavement).map_or(0.0, |s| s.width);
            let green = outer.get(1).filter(|s| s.kind == StripKind::Verge).map_or(0.0, |s| s.width);
            if walk < 1.4 {
                continue;
            }
            let mut s = 14.0 + r.range(0.0, 22.0);
            while s < len - 13.0 {
                let end = s.min(len - s);
                let (p, d) = (body.at(s), body.dir(s));
                let across = left_of(d) * side;
                // Things stand in the green strip where there is one, and otherwise close to the kerb.
                let off = if green > 0.0 { kerb + green * 0.5 } else { kerb + 0.36 };
                let free = |s: f32, off: f32, room: f32| taken.iter().all(|t| (t.0 - s).abs() > room || (t.1 - off * side).abs() > 1.3);
                let at = |off: f32| p + (across * off).extend(KERB);
                let mut put = |name: &str, at: Vec3, dir: Vec2, c: u32| self.prop(out, false, name, at, dir, Vec3::ONE, rgb(c));
                if !free(s, off, 2.2) {
                    s += 2.5;
                    continue;
                }
                let wide = walk >= 1.9;
                let deep = walk + green >= 2.9;
                // Side streets have only the small things.
                let k = if main { r.f32() } else { r.range(0.48, 1.0) };
                if main && end > 26.0 && k < 0.10 {
                    // A kiosk needs a deep verge, or the back of a pavement that leaves room to pass.
                    let c = BRIGHT[r.below(6)];
                    if green >= 1.4 {
                        put("street_kiosk", at(off), across, c);
                    } else if deep && free(s, half - 0.35, 2.4) {
                        put("street_kiosk", at(half - 0.35), -across, c);
                    }
                } else if main && end > 20.0 && k < 0.17 && deep && free(s, half - 0.4, 2.4) {
                    put("street_vendor", at(half - 0.4), -across, BRIGHT[r.below(6)]);
                } else if main && end > 26.0 && k < 0.25 && green >= 0.9 {
                    put(["street_advert", "street_advert_2", "street_advert_3"][r.below(3)], at(off + 0.2), d, 0xffffff);
                } else if k < 0.42 && green > 0.0 {
                    put("street_bench", at(off), across, 0xffffff);
                    let (p, d) = (body.at(s + 1.5), body.dir(s + 1.5));
                    put("litter_bin", p + (left_of(d) * side * off).extend(KERB), d, 0xffffff);
                } else if k < 0.48 && green >= 1.4 {
                    put("street_bicycle_rack", at(off), d, 0xffffff);
                } else if k < 0.58 && wide {
                    put("street_planter", at(off), d, 0xffffff);
                } else if k < 0.66 && wide && end > 20.0 {
                    put("street_cabinet", at(off), across, 0xffffff);
                } else if k < 0.69 && wide {
                    put("street_letter_box", at(off), across, 0xffffff);
                } else if k < 0.80 {
                    put("street_hydrant", at(off), across, 0xffffff);
                } else {
                    put("litter_bin", at(off), across, 0xffffff);
                }
                s += if main { r.range(13.0, 34.0) } else { r.range(24.0, 60.0) };
            }
        }
    }
    /// Manhole covers in the lanes and drains at the kerb. They lie flat.
    fn ironwork(&self, rt: &lwr_world::RoadType, body: &Path, seed: u64, out: &mut RoadMesh) {
        let len = body.len();
        let mut r = Rng::new(seed ^ 0x1207);
        let flat = |out: &mut RoadMesh, name: &str, s: f32, off: f32, long: f32| {
            let at = |s: f32| body.at(s) + (left_of(body.dir(s)) * off).extend(0.002);
            self.between(out, name, at(s - long * 0.5), at(s + long * 0.5), long);
        };
        let lanes: Vec<f32> = rt.placed().filter(|s| s.0.is_lane()).map(|s| s.1).collect();
        let mut s = r.range(8.0, 45.0);
        while s < len - 6.0 {
            flat(out, "street_manhole", s, lanes[r.below(lanes.len())] + r.range(-0.5, 0.5), 0.84);
            s += r.range(38.0, 75.0);
        }
        let (left, right) = rt.carriageway();
        for off in [left - 0.23, -right + 0.23] {
            let mut s = r.range(5.0, 45.0);
            while s < len - 4.0 {
                flat(out, "street_drain", s, off, 0.66);
                s += r.range(65.0, 95.0);
            }
        }
    }
    /// Feet of the poles along a road without lamps, in town or on its edge, with the way the road runs.
    fn poles(&self, id: SegId) -> Vec<(Vec3, Vec2)> {
        let (Some(q), seg, rt) = (self.g.seg(id), self.net.seg(id), self.net.road(id)) else { return vec![] };
        let len = q.centre.len() - q.trim[0] - q.trim[1];
        if len < 24.0 || seg.structure != Structure::Ground || !matches!(rt.class, RoadClass::Local | RoadClass::Collector | RoadClass::Rural) || rt.half() > 9.0 {
            return vec![];
        }
        let mid = q.centre.pos(q.centre.len() * 0.5);
        let town = (self.urban)(mid);
        if town && rt.surface != Surface::Dirt || !town && ![(280.0, 0.0), (-280.0, 0.0), (0.0, 280.0), (0.0, -280.0)].iter().any(|v| (self.urban)(mid + Vec2::from(*v))) {
            return vec![];
        }
        // Not in every lane, but always along the same side of a road.
        if town && hash2(q.centre.start().x.to_bits() as u64, q.centre.end().y.to_bits() as u64) % 5 < 2 {
            return vec![];
        }
        let n = (len / 40.0).round().max(1.0) as usize;
        (0..n)
            .map(|k| {
                let s = q.trim[0] + (k as f32 + 0.5) * len / n as f32;
                let d = q.centre.dir(s);
                let l = left_of(d);
                (q.centre.at(s) + (l * pole_side(d) * (rt.half() + 0.5)).extend(-0.22), d)
            })
            .collect()
    }
    /// Poles and wires on the edge of town, and on across the junction where the road goes straight on.
    fn power(&self, id: SegId, out: &mut RoadMesh) {
        if crate::assets::prop("street_power_pole").is_none() {
            return;
        }
        const HIGH: Vec3 = vec3(0.0, 0.0, 8.32);
        let feet = self.poles(id);
        for (p, d) in &feet {
            let h = hash2(p.x.to_bits() as u64, p.y.to_bits() as u64);
            self.prop(out, false, if h % 6 == 0 { "street_power_pole_2" } else { "street_power_pole" }, *p, *d, Vec3::ONE, [255; 4]);
        }
        for w in feet.windows(2) {
            self.between(out, "street_wire", w[0].0 + HIGH, w[1].0 + HIGH, 40.0);
        }
        let seg = self.net.seg(id);
        for (n, last) in [(seg.a, feet.first()), (seg.b, feet.last())] {
            let (Some(last), node) = (last, self.net.node(n)) else { continue };
            let away = seg.dir_from(n);
            let on = node.segs().iter().filter(|o| **o != id).map(|o| (*o, self.net.seg(*o))).find(|(_, o)| o.dir_from(n).dot(away) < -0.93);
            let Some((o, other)) = on else { continue };
            // One of the two draws the wire between them.
            if (other.curve.at(0.5) - seg.curve.at(0.5)).dot(vec2(0.77, 0.64)) < 0.0 {
                continue;
            }
            let theirs = self.poles(o);
            let first = if other.a == n { theirs.first() } else { theirs.last() };
            if let Some(f) = first.filter(|f| f.0.distance(last.0) < 85.0) {
                self.between(out, "street_wire", last.0 + HIGH, f.0 + HIGH, 40.0);
            }
        }
    }
    /// The board on the island of a roundabout, opposite a road that comes in.
    fn chevron(&self, n: NodeId, z: f32, d: Vec2, out: &mut RoadMesh) {
        let node = self.net.node(n);
        let Some(ring) = node.segs().iter().find(|s| self.net.road(**s).class == RoadClass::Ring) else { return };
        let seg = self.net.seg(*ring);
        // Traffic runs clockwise, so the island is on the right of the ring.
        let inward = -left_of(seg.curve.dir(if seg.a == n { 0.0 } else { 1.0 }));
        let p = node.pos + inward * (self.net.road(*ring).half() + 1.3);
        // Not where another road runs through the island.
        let here = |s: &SegId| self.net.road(*s).class == RoadClass::Ring || node.segs().contains(s) && self.net.seg(*s).dir_from(n).dot(inward) < 0.2;
        let free = self.g.nearest_seg(p, 16.0, |s| !here(&s)).is_none_or(|x| x.2 > self.net.road(x.0).half() + 1.2);
        if d.dot(inward) > 0.3 && free {
            self.prop(out, false, "street_chevron", p.extend(z + 0.08), d, Vec3::splat(1.25), [255; 4]);
        }
    }
    fn lamp(&self, foot: Vec3, arm: Vec2, h: f32, out: &mut RoadMesh) {
        if self.prop(out, false, if h > 8.0 { "street_lamp_tall" } else { "street_lamp" }, foot, arm, Vec3::ONE, [255; 4]) {
            out.lamps.push(foot + (arm * 1.5).extend(h));
            return;
        }
        let c = rgb(0x6d7378);
        out.detail.drum(foot, 0.09, 0.05, h, 5, Mat::Metal, c);
        let head = foot + (arm * 1.5).extend(h);
        out.detail.block(foot + (arm * 0.75).extend(h - 0.06), arm, vec3(0.75, 0.035, 0.035), Mat::Metal, c);
        out.detail.block(head - Vec3::Z * 0.1, arm, vec3(0.32, 0.13, 0.05), Mat::Lamp, [255, 214, 150, 255]);
        out.lamps.push(head);
    }
    fn sign(&self, foot: Vec3, by_kerb: Vec3, d: Vec2, stop: bool, out: &mut RoadMesh) {
        if self.prop(out, false, if stop { "street_stop" } else { "street_give_way" }, by_kerb, d, Vec3::ONE, [255; 4]) {
            return;
        }
        let o = &mut out.detail;
        o.drum(foot, 0.035, 0.035, 2.3, 4, Mat::Metal, rgb(0x9a9ea2));
        let c = foot + Vec3::Z * 2.35 - (d * 0.05).extend(0.0);
        let l = left_of(d).extend(0.0);
        let face = |o: &mut Mesh, r: f32, k: usize, turn: f32, col: [u8; 4], out: f32| {
            let p = |i: usize| {
                let a = turn + i as f32 / k as f32 * std::f32::consts::TAU;
                c - (d * out).extend(0.0) + l * (a.cos() * r) + Vec3::Z * (a.sin() * r)
            };
            for i in 0..k {
                // Drivers come from behind the sign's back, so both faces are drawn.
                o.tri([p(i + 1), p(i), c - (d * out).extend(0.0)], Mat::Matte, col);
                o.tri([p(i), p(i + 1), c - (d * out).extend(0.0)], Mat::Matte, if out > 0.0 { col } else { rgb(0x8b8f93) });
            }
        };
        let red = rgb(0xc02a26);
        if stop {
            face(o, 0.42, 8, std::f32::consts::PI / 8.0, red, 0.0);
            face(o, 0.34, 8, std::f32::consts::PI / 8.0, rgb(0xd4352f), 0.012);
        } else {
            let down = -std::f32::consts::FRAC_PI_2;
            face(o, 0.52, 3, down, red, 0.0);
            face(o, 0.32, 3, down, rgb(0xf2f0ea), 0.012);
        }
    }
    fn gantry(&self, id: SegId, link: &lwr_world::Link, s: f32, out: &mut RoadMesh) {
        let lanes: Vec<_> = link.lanes.clone().map(|x| &self.g.lanes[x as usize]).collect();
        let (Some(first), Some(last)) = (lanes.first(), lanes.last()) else { return };
        let _ = id;
        let d = first.path.dir(s);
        let l = left_of(d);
        let a = first.path.at(s) + (l * (first.width * 0.5 + 1.1)).extend(0.0);
        let b = last.path.at(s) - (l * (last.width * 0.5 + 0.8)).extend(0.0);
        let made = self.portal(a, b, d, out);
        if !made {
            let grey = rgb(0x7c8287);
            for p in [a, b] {
                out.detail.block(p, d, vec3(0.16, 0.16, 3.3), Mat::Metal, grey);
            }
            let m = (a + b) * 0.5;
            out.detail.block(m + Vec3::Z * 6.4, l, vec3(a.distance(b) * 0.5, 0.18, 0.18), Mat::Metal, grey);
        }
        for lane in &lanes {
            let mut p = lane.path.at(s) + Vec3::Z * 5.5;
            let w = lane.width * 0.42;
            // The detailed board hangs in front of the beam.
            if made && self.prop(out, false, "street_gantry_panel", p - (d * 0.43).extend(0.0), d, vec3(1.0, w * 2.0 / 2.9, 1.0), [255; 4]) {
                p -= (d * 0.425).extend(0.0);
            } else {
                out.detail.block(p, d, vec3(0.06, w, 0.85), Mat::Matte, rgb(0x1d6b3c));
            }
            let o = &mut out.detail;
            // Arrow on the board.
            let turns = lane.conns.iter().fold(0, |a, c| a | self.g.conns[*c as usize].turn.bit());
            let front = p - (d * 0.075).extend(-0.85);
            let q = |y: f32, z: f32| front + (l * y).extend(z);
            let mut bar = |a: [f32; 2], b: [f32; 2]| o.quad([q(b[0], a[1]), q(a[0], a[1]), q(a[0], b[1]), q(b[0], b[1])], Mat::Matte, WHITE);
            bar([-0.06, -0.6], [0.06, 0.2]);
            let mut head = |x: f32, z: f32, dx: f32, dz: f32| {
                let side = [-dz, dx];
                let t = [q(x + dx * 0.4, z + dz * 0.4), q(x + side[0] * 0.24, z + side[1] * 0.24), q(x - side[0] * 0.24, z - side[1] * 0.24)];
                o.tri(t, Mat::Matte, WHITE);
                o.tri([t[0], t[2], t[1]], Mat::Matte, WHITE);
            };
            if turns & Turn::Ahead.bit() != 0 || turns == 0 {
                head(0.0, 0.2, 0.0, 1.0);
            }
            if turns & Turn::Left.bit() != 0 {
                head(0.12, -0.05, 1.0, 0.25);
            }
            if turns & Turn::Right.bit() != 0 {
                head(-0.12, -0.05, -1.0, 0.25);
            }
        }
    }
    /// Two posts and a beam across the road, at 6.1 to 6.8 m.
    fn portal(&self, a: Vec3, b: Vec3, d: Vec2, out: &mut RoadMesh) -> bool {
        if !["street_gantry_post", "street_gantry_beam"].iter().all(|n| crate::assets::prop(n).is_some()) {
            return false;
        }
        for p in [a, b] {
            self.prop(out, false, "street_gantry_post", p, d, Vec3::ONE, [255; 4]);
        }
        let n = (a.distance(b) / 1.5).round().max(1.0);
        for k in 0..n as usize {
            self.prop(out, false, "street_gantry_beam", a.lerp(b, (k as f32 + 0.5) / n) + Vec3::Z * 6.1, d, vec3(1.0, a.distance(b) / n / 1.5, 1.0), [255; 4]);
        }
        true
    }
    /// `shared`: the last island stands on the line between the two directions, and the other one has built it.
    fn toll(&self, link: &lwr_world::Link, booths: bool, shared: bool, out: &mut RoadMesh) {
        let s = link.len * 0.5;
        let lanes: Vec<_> = link.lanes.clone().map(|x| &self.g.lanes[x as usize]).collect();
        let (Some(a), Some(b)) = (lanes.first(), lanes.last()) else { return };
        let d = a.path.dir(s);
        let l = left_of(d);
        let mid = (a.path.at(s) + b.path.at(s)) * 0.5;
        let wide = a.path.at(s).distance(b.path.at(s)) * 0.5 + a.width;
        if booths && ["street_toll_booth", "street_toll_island", "street_toll_canopy", "street_barrier_arm"].iter().all(|n| crate::assets::prop(n).is_some()) {
            self.prop(out, true, "street_toll_canopy", mid + Vec3::Z * 5.0, d, vec3(1.0, (wide + 0.8) / 4.0, 1.0), [255; 4]);
            self.prop(out, false, "street_toll_island", a.path.at(s) + (l * (a.width * 0.5 + 0.1)).extend(0.0), d, Vec3::ONE, [255; 4]);
            for (k, lane) in lanes.iter().enumerate() {
                let p = lane.path.at(s) - (l * lane.width * 0.5).extend(0.0);
                if !(shared && k + 1 == lanes.len()) {
                    self.prop(out, false, "street_toll_booth", p, d, Vec3::ONE, [255; 4]);
                }
                self.prop(out, false, "street_barrier_arm", p + (d * 1.7).extend(0.2), d, Vec3::ONE, [255; 4]);
            }
            return;
        }
        if !booths {
            let foot = |lane: &lwr_world::Lane, y: f32| lane.path.at(s) + (l * y * (lane.width * 0.5 + 0.7)).extend(0.0);
            if crate::assets::prop("street_toll_reader").is_some() && self.portal(foot(a, 1.0), foot(b, -1.0), d, out) {
                for lane in &lanes {
                    self.prop(out, false, "street_toll_reader", lane.path.at(s) + Vec3::Z * 5.52, d, Vec3::ONE, [255; 4]);
                }
                return;
            }
        }
        let o = &mut out.detail;
        if booths {
            o.block(mid + Vec3::Z * 5.0, d, vec3(4.5, wide + 0.8, 0.3), Mat::Roof, rgb(0x2f6f8f));
            for k in 0..=lanes.len() {
                let y = if k == 0 { a.width * 0.5 + 0.1 } else { 0.0 };
                let p = if k == 0 { a.path.at(s) + (l * y).extend(0.0) } else { lanes[k - 1].path.at(s) - (l * lanes[k - 1].width * 0.5).extend(0.0) };
                o.block(p, d, vec3(5.0, 0.28, 0.09), Mat::Concrete, KERBSTONE);
                o.drum(p + (d * 2.6).extend(0.0), 0.12, 0.12, 5.0, 6, Mat::Metal, rgb(0xd8dadc));
                o.drum(p - (d * 2.6).extend(0.0), 0.12, 0.12, 5.0, 6, Mat::Metal, rgb(0xd8dadc));
                if k > 0 {
                    o.block(p + Vec3::Z * 0.1, d, vec3(0.95, 0.3, 1.2), Mat::Body, rgb(0xe9e4d6));
                    o.block(p + Vec3::Z * 1.1, d, vec3(0.97, 0.32, 0.45), Mat::Glass, rgb(0x2a3a44));
                    let arm = p + (d * 1.5).extend(1.0);
                    o.block(arm + (l * 1.2).extend(0.0), l, vec3(1.2, 0.04, 0.05), Mat::Matte, rgb(0xd13a30));
                }
            }
        } else {
            for (y, lane) in [(1.0f32, a), (-1.0, b)] {
                let p = lane.path.at(s) + (l * y * (lane.width * 0.5 + 0.7)).extend(0.0);
                o.block(p, d, vec3(0.18, 0.18, 3.0), Mat::Metal, rgb(0x5b6570));
            }
            o.block(mid + Vec3::Z * 5.9, l, vec3(wide, 0.22, 0.2), Mat::Metal, rgb(0x5b6570));
            for lane in &lanes {
                o.block(lane.path.at(s) + Vec3::Z * 5.5, d, vec3(0.3, 0.2, 0.18), Mat::Lamp, [90, 200, 255, 255]);
            }
        }
    }
    fn piers(&self, body: &Path, half: f32, out: &mut RoadMesh) {
        let len = body.len();
        let n = (len / 32.0).floor() as usize;
        for k in 1..=n {
            let s = k as f32 * len / (n + 1) as f32;
            let (p, d) = (body.at(s), body.dir(s));
            let ground = self.terrain.height(p.truncate()).min(p.z);
            let h = p.z - 1.2 - ground + 1.0;
            // No column where another road passes below.
            let clear = |q: Vec2| self.g.nearest_seg(q, 16.0, |x| self.net.seg(x).structure == Structure::Ground && self.g.seg(x).is_some_and(|c| c.centre.nearest(q).1 < self.net.road(x).half() + 0.8 && c.centre.at(c.centre.nearest(q).0).z < p.z - 3.0)).is_none();
            if h < 2.0 {
                continue;
            }
            let ys = if half > 7.0 { vec![half * 0.55, -half * 0.55] } else { vec![0.0] };
            for y in ys {
                let q = p.truncate() + left_of(d) * y;
                if clear(q) {
                    out.base.drum(q.extend(ground - 1.0), 0.75, 0.75, h, 8, Mat::Concrete, shade(CONCRETE, 0.9));
                }
            }
            out.base.block((p.truncate()).extend(p.z - 1.9), d, vec3(0.8, half * 0.85, 0.36), Mat::Concrete, shade(CONCRETE, 0.86));
        }
    }
    fn portals(&self, id: SegId, q: &SegGeom, out: &mut RoadMesh) {
        let c = &q.centre;
        let half = self.net.road(id).half();
        let col = shade(CONCRETE, 0.95);
        let dark = [26, 26, 28, 255];
        for (a, b) in self.cuts.get(&id).cloned().unwrap_or_default() {
            let front = a < c.len() * 0.5;
            // Road going down between walls.
            let path = c.sub(a, b);
            loft(&mut out.base, &path, &[span((half, 0.0), (-half, 0.0), Mat::Asphalt, [74, 74, 76, 255])], a);
            let mut d = 0.0;
            while d < path.len() - 0.1 {
                let e = (d + 4.0).min(path.len());
                let piece = path.sub(d, e);
                let m = piece.at(piece.len() * 0.5);
                let h = (self.terrain.height(m.truncate()) - m.z).max(0.0) + 0.7;
                loft(&mut out.base, &piece, &[
                    span((half + 0.45, h - 1.6), (half + 0.45, h), Mat::Concrete, col),
                    span((half + 0.45, h), (half, h), Mat::Concrete, col),
                    span((half, h), (half, 0.0), Mat::Concrete, col),
                    span((-half, 0.0), (-half, h), Mat::Concrete, col),
                    span((-half, h), (-half - 0.45, h), Mat::Concrete, col),
                    span((-half - 0.45, h), (-half - 0.45, h - 1.6), Mat::Concrete, col),
                ], 0.0);
                d = e;
            }
            // The mouth.
            let at = if front { b } else { a };
            let (p, d) = (c.at(at), if front { c.dir(at) } else { -c.dir(at) });
            let l = left_of(d).extend(0.0);
            for y in [half + 0.5, -half - 0.5] {
                out.base.block(p + l * y + Vec3::Z * 2.6, d, vec3(1.0, 0.7, 3.4), Mat::Concrete, col);
            }
            out.base.block(p + Vec3::Z * 6.2, d, vec3(1.2, half + 1.8, 0.9), Mat::Concrete, col);
            // The dark inside, which also hides the ground behind.
            out.base.block(p + d.extend(0.0) * 1.6 + Vec3::Z * 2.8, d, vec3(0.1, half + 0.2, 2.9), Mat::Matte, dark);
            let deep = if front { c.sub(b, (b + 30.0).min(c.len())) } else { c.sub((a - 30.0).max(0.0), a) };
            loft(&mut out.base, &deep, &[span((half, 0.0), (-half, 0.0), Mat::Matte, dark), span((half, 5.6), (half, 0.0), Mat::Matte, dark), span((-half, 0.0), (-half, 5.6), Mat::Matte, dark), span((-half, 5.6), (half, 5.6), Mat::Matte, dark)], 0.0);
        }
    }
    fn footbridge(&self, body: &Path, half: f32, out: &mut RoadMesh) {
        let c = rgb(0x8a6f58);
        let rail = rgb(0x4a6a78);
        loft(&mut out.base, body, &[
            span((half, 0.0), (-half, 0.0), Mat::Concrete, CONCRETE),
            span((half, -0.5), (half, 0.0), Mat::Metal, rail),
            span((-half, 0.0), (-half, -0.5), Mat::Metal, rail),
            span((-half, -0.5), (half, -0.5), Mat::Concrete, c),
            span((half, 1.0), (half, 1.1), Mat::Metal, rail),
            span((half, 1.1), (half, 1.0), Mat::Metal, rail),
            span((-half, 1.0), (-half, 1.1), Mat::Metal, rail),
            span((-half, 1.1), (-half, 1.0), Mat::Metal, rail),
        ], 0.0);
        let mut d = 0.5;
        while d < body.len() {
            let (p, f) = (body.at(d), body.dir(d));
            for y in [half, -half] {
                out.detail.block(p + (left_of(f) * y).extend(0.0), f, vec3(0.03, 0.03, 0.55), Mat::Metal, rail);
            }
            d += 2.0;
        }
        self.piers(body, half, out);
    }

    // ------------------------------------------------------------------ junctions
    pub fn junction(&self, n: NodeId, out: &mut RoadMesh) {
        let Some(j) = self.g.junction(n) else { return };
        for c in &j.conns {
            let k = &self.g.conns[*c as usize];
            ribbon(out, &k.path, 1.2, self.g.lanes.len() as u32 + *c);
        }
        let node = self.net.node(n);
        if j.arms.is_empty() || j.arms.iter().all(|a| self.net.seg(a.seg).structure == Structure::Tunnel) {
            return;
        }
        let raised = j.arms.iter().any(|a| self.net.seg(a.seg).structure == Structure::Bridge);
        let edges: Vec<ArmEdge> = j.arms.iter().filter_map(|a| self.arm_edge(a)).collect();
        if edges.len() < 2 {
            if let Some(e) = edges.first() {
                self.dead_end(e, out);
            }
            return;
        }
        let path_only = j.arms.iter().all(|a| self.net.road(a.seg).class == RoadClass::Path);
        let wearing = j.arms.iter().map(|a| self.net.road(a.seg)).max_by_key(|r| r.class).unwrap();
        let (mat, tint) = match wearing.surface {
            Surface::Dirt => (Mat::Dirt, [150, 104, 72, 255]),
            Surface::Paved => (Mat::Paving, [142, 104, 86, 255]),
            _ if path_only => (Mat::Concrete, CONCRETE),
            _ => (Mat::Asphalt, [74, 74, 76, 255]),
        };
        let mut inner: Vec<Vec3> = vec![];
        let k = edges.len();
        for i in 0..k {
            let (a, b) = (&edges[i], &edges[(i + 1) % k]);
            inner.push(a.right);
            inner.push(a.left);
            let low = corner(a.left, a.dir, b.right, b.dir);
            let high = corner(a.outer_left, a.dir, b.outer_right, b.dir);
            // Pavement round the corner, or a grass edge on open roads.
            let paved = a.pave_left || b.pave_right;
            let (m, c, h) = if paved { (Mat::Paving, PAVING, KERB) } else { (Mat::Grass, GRASS, 0.0) };
            let steps = low.len();
            for s in 0..steps - 1 {
                let up = |p: Vec3| p + Vec3::Z * h;
                let (l0, l1, h0, h1) = (low[s], low[s + 1], high[s], high[s + 1]);
                if l0.distance(h0) + l1.distance(h1) > 0.05 {
                    out.base.quad([up(l0), up(h0), up(h1), up(l1)], m, c);
                    if paved {
                        out.detail.quad([up(l0), up(l1), l1, l0], Mat::Concrete, KERBSTONE);
                    }
                }
                // Skirt or deck edge outside.
                let away = |p: Vec3, q: Vec3| {
                    let t = (q - p).truncate().normalize_or_zero();
                    vec2(-t.y, t.x)
                };
                let o = -away(h0, h1);
                if raised {
                    let low0 = h0 - Vec3::Z * 1.2;
                    let low1 = h1 - Vec3::Z * 1.2;
                    if h0.distance(h1) > 0.3 {
                        out.base.quad([low1, low0, up(h0), up(h1)], Mat::Concrete, CONCRETE);
                    }
                } else if h0.distance(h1) > 0.05 {
                    let e = (o * 2.6).extend(-1.1);
                    out.base.quad([up(h1), up(h0), h0 + e, h1 + e], Mat::Grass, GRASS);
                }
            }
            inner.extend(&low[1..steps - 1]);
        }
        let centre = node.pos.extend(edges.iter().map(|e| e.mid.z).sum::<f32>() / k as f32);
        let start = out.base.v.len() as u32;
        out.base.vert(centre, Vec3::Z, mat, tint, centre.truncate());
        for p in &inner {
            out.base.vert(*p, Vec3::Z, mat, tint, p.truncate());
        }
        let m = inner.len() as u32;
        for i in 0..m {
            out.base.i.extend([start, start + 1 + i, start + 1 + (i + 1) % m]);
        }
        if raised {
            for i in 0..inner.len() {
                let d = Vec3::Z * 1.2;
                out.base.tri([centre - d, inner[(i + 1) % inner.len()] - d, inner[i] - d], Mat::Concrete, shade(CONCRETE, 0.7));
            }
        }
        // Merges and slip roads can leave the outline: pave under every path.
        if mat == Mat::Asphalt {
            for c in &j.conns {
                let c = &self.g.conns[*c as usize];
                loft(&mut out.base, &c.path, &[span((1.9, -0.012), (-1.9, -0.012), mat, tint)], 0.0);
            }
        }
        self.junction_marks(n, j, &edges, &inner, centre, out);
    }
    fn junction_marks(&self, n: NodeId, j: &Junction, edges: &[ArmEdge], inner: &[Vec3], centre: Vec3, out: &mut RoadMesh) {
        let node = self.net.node(n);
        if node.crossing {
            for e in edges.iter().filter(|e| e.pave_left || e.pave_right) {
                let w = e.left.distance(e.right);
                let count = (w / 1.0).floor().max(2.0) as i32;
                let mut pad = Pad { out: &mut out.detail, o: e.mid, d: e.dir, grade: 0.0 };
                let from = left_of(e.dir).dot((e.right - e.mid).truncate());
                for i in 0..count {
                    let y = from + (i as f32 + 0.25) * w / count as f32;
                    pad.quad([[-3.2, y], [-0.7, y], [-0.7, y + 0.5], [-3.2, y + 0.5]], WHITE);
                }
            }
        }
        if node.keep_clear {
            // Yellow hatching, clipped to the junction outline.
            let poly: Vec<Vec2> = inner.iter().map(|p| centre.truncate() + (p.truncate() - centre.truncate()) * 0.86).collect();
            let d = edges[0].dir;
            for turn in [0.785, -0.785] {
                let f = rotate(d, turn);
                let l = left_of(f);
                for k in -14..=14 {
                    let o = centre.truncate() + l * k as f32 * 1.9;
                    let mut cuts: Vec<f32> = vec![];
                    for i in 0..poly.len() {
                        let (a, b) = (poly[i] - o, poly[(i + 1) % poly.len()] - o);
                        let (sa, sb) = (a.dot(l), b.dot(l));
                        if (sa > 0.0) != (sb > 0.0) {
                            cuts.push(a.lerp(b, sa / (sa - sb)).dot(f));
                        }
                    }
                    cuts.sort_by(f32::total_cmp);
                    for c in cuts.chunks_exact(2) {
                        let p = |x: f32, y: f32| (o + f * x + l * y).extend(centre.z + 0.014);
                        out.detail.quad([p(c[0], -0.07), p(c[1], -0.07), p(c[1], 0.07), p(c[0], 0.07)], Mat::Paint, YELLOW);
                    }
                }
            }
        }
        // The island of a roundabout is planted by its ring; mini islands get a painted dot.
        let _ = j;
    }
    fn dead_end(&self, e: &ArmEdge, out: &mut RoadMesh) {
        // A closed end gets a row of bollards.
        let w = e.outer_left.distance(e.outer_right);
        let l = left_of(e.dir);
        if e.gate {
            return;
        }
        for i in 0..(w / 1.8) as i32 {
            let p = e.outer_right + (l * (0.9 + i as f32 * 1.8)).extend(0.0) + (e.dir * 0.4).extend(0.0);
            if self.prop(out, false, "street_bollard", p, e.dir, Vec3::ONE, if i % 2 == 0 { rgb(0xc7372f) } else { rgb(0xe8e6de) }) {
                continue;
            }
            out.detail.drum(p, 0.1, 0.08, 0.8, 5, Mat::Matte, if i % 2 == 0 { rgb(0xc7372f) } else { rgb(0xe8e6de) });
        }
    }
    fn arm_edge(&self, a: &lwr_world::graph::Arm) -> Option<ArmEdge> {
        let q = self.g.seg(a.seg)?;
        let rt = self.net.road(a.seg);
        let len = q.centre.len();
        let s = if a.end == 0 { q.trim[0] } else { len - q.trim[1] };
        let mid = q.centre.at(s);
        let f = q.centre.dir(s);
        let (dir, (l, r)) = if a.end == 0 { (f, rt.carriageway()) } else { (-f, { let c = rt.carriageway(); (c.1, c.0) }) };
        let side = left_of(dir);
        let off = |x: f32| mid + (side * x).extend(0.0);
        let half = rt.half();
        let at_edge = mid.truncate().abs().max_element() > lwr_world::terrain::HALF - 60.0;
        let pave = |outer: f32, inner: f32| outer - inner > 0.3 && rt.has_pavement();
        Some(ArmEdge { mid, dir, left: off(l), right: off(-r), outer_left: off(half), outer_right: off(-half), pave_left: pave(half, l), pave_right: pave(half, r), gate: at_edge })
    }

    /// Grass, planting or water on the island of a roundabout.
    pub fn island(&self, ring: &[SegId], out: &mut RoadMesh) {
        let pts: Vec<Vec3> = ring.iter().filter_map(|s| self.g.seg(*s).map(|q| (q, self.net.road(*s).half()))).flat_map(|(q, h)| q.centre.points().iter().enumerate().map(move |(i, p)| *p - (left_of(q.centre.dir(q.centre.distances()[i])) * h).extend(0.0)).collect::<Vec<_>>()).collect();
        if pts.len() < 6 {
            return;
        }
        let c = pts.iter().sum::<Vec3>() / pts.len() as f32;
        let mut order: Vec<Vec3> = pts.clone();
        order.sort_by(|a, b| {
            let g = |p: &Vec3| (p.y - c.y).atan2(p.x - c.x);
            g(a).total_cmp(&g(b))
        });
        let r = pts.iter().map(|p| p.distance(c)).fold(f32::MAX, f32::min);
        // A road may run across the middle; the island then lies flat, with grass only beside it.
        if self.g.nearest_seg(c.truncate(), r * 0.8, |s| !ring.contains(&s)).is_some_and(|x| x.2 < r * 0.7 && self.net.seg(x.0).structure == Structure::Ground && (self.g.seg(x.0).unwrap().centre.at(x.1).z - c.z).abs() < 3.0) {
            return;
        }
        let h = if r < 6.0 { 0.12 } else { 0.35 };
        for i in 0..order.len() {
            let (a, b) = (order[i], order[(i + 1) % order.len()]);
            let up = Vec3::Z * h;
            let (ia, ib) = (a.lerp(c, 0.12) + up, b.lerp(c, 0.12) + up);
            out.base.quad([a, b, ib, ia], Mat::Concrete, KERBSTONE);
            out.base.tri([ia, ib, c + up * 1.6], if r < 6.0 { Mat::Paving } else { Mat::Grass }, if r < 6.0 { PAVING } else { LAWN });
        }
        if r > 9.0 {
            let n = (r / 4.0) as u64;
            for i in 0..n {
                let h2 = hash3(c.x.to_bits() as u64, c.y.to_bits() as u64, i);
                let a = i as f32 / n as f32 * std::f32::consts::TAU;
                let d = r * (0.25 + 0.35 * rng::unit(h2));
                out.trees.push(TreeSpot { pos: c + vec3(a.cos() * d, a.sin() * d, h), kind: (h2 >> 8 & 1) as u8 + 1, size: 0.6 + 0.3 * rng::unit(hash2(h2, 3)), seed: h2 });
            }
        }
    }
}

struct ArmEdge {
    mid: Vec3,
    /// Leaving the junction.
    dir: Vec2,
    left: Vec3,
    right: Vec3,
    outer_left: Vec3,
    outer_right: Vec3,
    pave_left: bool,
    pave_right: bool,
    /// Edge of the map.
    gate: bool,
}

/// A rounded corner from one road edge to the next, always the same number of points.
fn corner(a: Vec3, da: Vec2, b: Vec3, db: Vec2) -> Vec<Vec3> {
    const N: usize = 7;
    let (p, q) = (a.truncate(), b.truncate());
    let den = lwr_core::geom::cross(da, db);
    let mut c = (p + q) * 0.5;
    if den.abs() > 0.05 {
        // Follow both edges back towards the junction until they meet.
        let s = lwr_core::geom::cross(q - p, db) / den;
        let t = lwr_core::geom::cross(q - p, da) / den;
        if s < 0.5 && t < 0.5 && s > -70.0 && t > -70.0 {
            c = p + da * s;
        }
    }
    (0..N)
        .map(|i| {
            let t = i as f32 / (N - 1) as f32;
            (p * (1.0 - t) * (1.0 - t) + c * 2.0 * t * (1.0 - t) + q * t * t).extend(a.z + (b.z - a.z) * t)
        })
        .collect()
}

fn ribbon(out: &mut RoadMesh, path: &Path, half: f32, id: u32) {
    let mut prev = [0u32; 2];
    for (i, (p, s)) in path.points().iter().zip(path.distances()).enumerate() {
        let l = left_of(path.dir(*s)) * half;
        let k = [out.lanes.len() as u32, out.lanes.len() as u32 + 1];
        out.lanes.push(LaneVert { pos: (*p + l.extend(0.05)).to_array(), id });
        out.lanes.push(LaneVert { pos: (*p - l.extend(-0.05)).to_array(), id });
        if i > 0 {
            out.lane_ix.extend([prev[0], prev[1], k[1], prev[0], k[1], k[0]]);
        }
        prev = k;
    }
}
