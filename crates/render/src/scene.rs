//! What moves: vehicles, people, signals and drawn lines, gathered for one frame.
use crate::mesh::rgb;
use crate::models::*;
use bytemuck::{Pod, Zeroable};
use lwr_core::geom::left_of;
use lwr_core::*;
use lwr_traffic::{Flow, Phase, Vehicle};
use lwr_world::{Control, LaneGraph, World};

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
pub struct LineVert {
    pub pos: [f32; 3],
    pub col: [u8; 4],
}
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
pub struct Glow {
    pub pos: [f32; 3],
    pub dir: [f32; 2],
    pub size: [f32; 2],
    /// Alpha 1 for a round pool, 0 for a cone.
    pub col: [u8; 4],
}

/// One frame's worth of moving things.
#[derive(Default)]
pub struct Scene {
    /// By model, then near, far or close. The renderer moves near ones to close itself.
    /// Numbers from `Model::COUNT` on are props.
    pub models: Vec<[Vec<Inst>; 3]>,
    pub glows: Vec<Glow>,
    pub lines: Vec<LineVert>,
}

/// Where a vehicle is at one moment, enough to draw it.
#[derive(Clone, Copy, Debug)]
pub struct Pose {
    pub id: VehId,
    pub pos: Vec3,
    pub dir: Vec2,
    pub pitch: f32,
    pub class: VehClass,
    pub seed: u64,
    pub len: f32,
    pub flags: u32,
}

pub fn colour_of(class: VehClass, seed: u64) -> [u8; 4] {
    let c = lwr_people::names::COLOURS[lwr_people::names::colour(class, seed)].1;
    [c[0], c[1], c[2], 255]
}

/// Poses of everything on the road.
pub fn poses(f: &Flow, g: &LaneGraph, night: bool) -> Vec<Pose> {
    f.veh.iter().filter(|(_, v)| v.track != lwr_traffic::TRACK_NONE).map(|(id, v)| pose(f, g, id, v, night)).collect()
}
fn pose(f: &Flow, g: &LaneGraph, id: VehId, v: &Vehicle, night: bool) -> Pose {
    let (pos, dir) = f.pos(g, v);
    let nl = g.lanes.len() as u32;
    let path = if v.track < nl { &g.lanes[v.track as usize].path } else { &g.conns[(v.track - nl) as usize].path };
    let mid = v.s - v.len * 0.5;
    let (a, b) = (path.at((mid - 2.0).max(0.0)), path.at((mid + 2.0).min(path.len())));
    let run = a.truncate().distance(b.truncate());
    let mut flags = STRETCH;
    if v.a < -0.6 || v.v < 0.3 {
        flags |= BRAKE;
    }
    if night {
        flags |= LIGHTS;
    }
    if v.siren {
        flags |= SIREN;
    }
    // Indicators: turning now, about to turn, or wanting the next lane.
    let turn = if v.track >= nl {
        Some(g.conns[(v.track - nl) as usize].turn)
    } else {
        let lane = &g.lanes[v.track as usize];
        let next = (lane.len - v.s < 45.0).then(|| f.turn_of(g, v)).flatten();
        match v.want {
            1 => Some(Turn::Left),
            -1 => Some(Turn::Right),
            _ => next,
        }
    };
    match turn {
        Some(Turn::Left) => flags |= LEFT,
        Some(Turn::Right | Turn::UTurn) => flags |= RIGHT,
        _ => {}
    }
    Pose { id, pos, dir, pitch: if run > 1.0 { ((b.z - a.z) / run).atan() } else { 0.0 }, class: v.class, seed: v.seed, len: v.len, flags }
}

impl Scene {
    pub fn clear(&mut self) {
        self.models.resize_with(Model::COUNT, Default::default);
        self.models.iter_mut().for_each(|m| m.iter_mut().for_each(|v| v.clear()));
        self.glows.clear();
        self.lines.clear();
    }
    pub fn add(&mut self, m: Model, near: bool, i: Inst) {
        self.models[m as usize][!near as usize].push(i);
    }

    pub fn vehicle(&mut self, p: &Pose, eye: Vec3, night: f32, picked: bool) {
        let d = p.pos.distance(eye);
        let m = Model::of(p.class, p.seed);
        let i = Inst { pos: p.pos.to_array(), scale: p.len / m.length(), dir: p.dir.to_array(), pitch: p.pitch, flags: p.flags | if picked { PICKED } else { 0 }, col: colour_of(p.class, p.seed) };
        self.add(m, d < 170.0, i);
        if night > 0.3 && d < 420.0 && p.flags & LIGHTS != 0 {
            let front = p.pos + (p.dir * (p.len * 0.5 + 11.0)).extend(0.1 + p.pitch * 11.0);
            let k = night * (1.0 - d / 420.0);
            self.glows.push(Glow { pos: front.to_array(), dir: p.dir.to_array(), size: [11.0, 6.0], col: [(62.0 * k) as u8, (57.0 * k) as u8, (46.0 * k) as u8, 0] });
        }
    }

    /// Parked cars along the kerb, more of them where parking is full.
    pub fn parked(&mut self, bays: &[(Vec3, Vec2)], eye: Vec3, reach: f32, full: impl Fn(Vec2) -> f32) {
        for (p, d) in bays {
            let dist = p.distance(eye);
            if dist > reach {
                continue;
            }
            let h = hash2(p.x.to_bits() as u64, p.y.to_bits() as u64);
            if rng::unit(h) > full(p.truncate()) {
                continue;
            }
            let m = [Model::Hatch, Model::Saloon, Model::Suv, Model::Pickup][(h >> 9) as usize % 4];
            self.add(m, dist < 120.0, Inst { pos: p.to_array(), scale: 1.0, dir: d.to_array(), pitch: 0.0, flags: STRETCH, col: colour_of(VehClass::Car, hash2(h, 7)) });
        }
    }

    /// A detailed prop that is not part of the standing city.
    fn prop(&mut self, name: &str, near: bool, at: Vec3, dir: Vec2, flags: u32) {
        let Some(p) = crate::assets::prop(name) else { return };
        let m = Model::COUNT + p as usize;
        if self.models.len() <= m {
            self.models.resize_with(m + 1, Default::default);
        }
        self.models[m][!near as usize].push(Inst { pos: at.to_array(), scale: 1.0, dir: dir.to_array(), pitch: 0.0, flags, col: [255; 4] });
    }
    /// Speed limit signs after junctions. They are looked up for every picture, because a limit can change while the road stays.
    fn limits(&mut self, w: &World, g: &LaneGraph, eye: Vec3) {
        use lwr_world::RoadClass;
        const REACH: f32 = 230.0;
        if eye.z > REACH || crate::assets::prop("street_speed").is_none() {
            return;
        }
        for id in g.grid.query(&lwr_core::grid::Aabb::around(eye.truncate(), REACH)) {
            let (rt, seg) = (w.net.road(id), w.net.seg(id));
            let Some(q) = g.seg(id) else { continue };
            // Side streets keep to the general limit: only some of them have a sign.
            if matches!(rt.class, RoadClass::Path | RoadClass::Ring) || matches!(seg.structure, Structure::Tunnel | Structure::Bridge) || rt.class == RoadClass::Local && seg.curve.at(0.5).x as i32 % 5 != 0 {
                continue;
            }
            let body = q.centre.len() - q.trim[0] - q.trim[1];
            if body < 70.0 {
                continue;
            }
            for (end, link) in q.links.iter().enumerate().filter(|l| *l.1 != NO_IX) {
                let ahead = end == 0;
                if w.net.node(if ahead { seg.a } else { seg.b }).segs().len() < 3 || g.links[*link as usize].lanes.is_empty() {
                    continue;
                }
                let s = if ahead { q.trim[0] + 24.5 } else { q.centre.len() - q.trim[1] - 24.5 };
                let (p, d) = (q.centre.at(s), q.centre.dir(s) * if ahead { 1.0 } else { -1.0 });
                let (l, r) = rt.carriageway();
                let kerb = if ahead { l } else { r };
                let walk = rt.has_pavement();
                let off = if rt.half() - kerb > 0.5 { kerb + 0.4 } else { rt.half() + 0.4 };
                let at = p + (left_of(d) * off).extend(if walk { crate::roads::KERB } else { -0.05 });
                let far = at.distance(eye);
                if far > REACH {
                    continue;
                }
                let v = w.net.limit(id).round() as u32;
                let name = match v {
                    20 | 30 | 40 | 50 | 60 | 70 | 80 | 100 | 120 => format!("street_speed_{v}"),
                    _ => "street_speed".into(),
                };
                self.prop(&name, far < 150.0, at, d, 0);
            }
        }
    }
    pub fn signals(&mut self, w: &World, g: &LaneGraph, f: &Flow, eye: Vec3) {
        self.limits(w, g, eye);
        for (n, l) in &f.lights {
            let node = w.net.node(*n);
            let Control::Signals(_) = &node.control else { continue };
            if node.pos.distance(eye.truncate()) > 650.0 {
                continue;
            }
            let Some(j) = g.junction(*n) else { continue };
            let mut seen: Vec<u32> = vec![];
            for c in &j.conns {
                let c = &g.conns[*c as usize];
                let link = g.lanes[c.from as usize].link;
                if seen.contains(&link) {
                    continue;
                }
                seen.push(link);
                let k = &g.links[link as usize];
                // Green when any movement from this road may go.
                let mine = k.lanes.clone().flat_map(|x| g.lanes[x as usize].conns.iter()).any(|c| g.conns[*c as usize].green & 1 << l.stage != 0);
                let state = match l.phase {
                    _ if !mine => 1,
                    Phase::Green => 3,
                    Phase::Amber => 2,
                    Phase::Red => 1,
                };
                let first = &g.lanes[k.lanes.start as usize];
                let last = &g.lanes[k.lanes.end as usize - 1];
                let d = first.path.end_dir();
                let side = left_of(d);
                let near = first.path.end().distance(eye) < 190.0;
                // Over wide roads an arm carries a second and third head.
                let wide = match k.lanes.len() {
                    0 | 1 => None,
                    2 => Some("street_signal_mast"),
                    _ => Some("street_signal_mast_3"),
                }
                .filter(|n| w.net.road(first.seg).class == lwr_world::RoadClass::Arterial && crate::assets::prop(n).is_some());
                for (lane, s) in [(first, 1.0f32), (last, -1.0)] {
                    if s < 0.0 && k.lanes.len() < 2 {
                        continue;
                    }
                    let p = lane.path.end() + (side * s * (lane.width * 0.5 + 0.55) + d * 0.6).extend(0.1);
                    if let Some(name) = wide.filter(|_| s > 0.0) {
                        self.prop(name, near, p, d, state << SIGNAL_SHIFT);
                        continue;
                    }
                    self.add(Model::SignalHead, near, Inst { pos: p.to_array(), scale: 1.0, dir: d.to_array(), pitch: 0.0, flags: state << SIGNAL_SHIFT, col: [255; 4] });
                }
            }
        }
    }

    pub fn stops(&mut self, w: &World, g: &LaneGraph, t: &lwr_traffic::transit::Transit, eye: Vec3) {
        for s in t.stops.values() {
            if s.pos.distance(eye.truncate()) > 700.0 {
                continue;
            }
            let id = s.seg;
            let Some(q) = g.seg(id) else { continue };
            let along = q.centre.nearest(s.pos).0;
            let (p, d) = (q.centre.at(along), q.centre.dir(along));
            let left = d.dot(s.dir) >= 0.0;
            let half = w.net.road(id).half();
            let l = left_of(d) * if left { 1.0 } else { -1.0 };
            let dir = if left { -d } else { d };
            let at = p + (l * (half - 0.2)).extend(0.13);
            self.add(Model::Shelter, at.distance(eye) < 190.0, Inst { pos: at.to_array(), scale: 1.0, dir: dir.to_array(), pitch: 0.0, flags: 0, col: [47, 127, 143, 255] });
            self.prop("litter_bin", at.distance(eye) < 150.0, at - (dir * 2.75 + l * 0.1).extend(0.0), dir, 0);
            // Those who wait.
            for k in 0..s.waiting.len().min(14) {
                let h = hash2(at.x.to_bits() as u64, k as u64);
                let q = at + (dir * (rng::unit(h) * 5.0 - 2.5) + -l * (0.5 - rng::unit(hash2(h, 1)) * 0.9)).extend(0.0);
                let a = rng::unit(hash2(h, 2)) * 6.28;
                self.add(Model::Person, true, Inst { pos: q.to_array(), scale: 0.94 + 0.12 * rng::unit(hash2(h, 4)), dir: [a.cos(), a.sin()], pitch: 0.0, flags: 0, col: cloth(h) });
            }
        }
    }

    /// People out walking near the camera. They are scenery: where they are depends only on the time.
    pub fn walkers(&mut self, w: &World, g: &LaneGraph, eye: Vec3, look: Vec2, time: f32, hour: f32, calm: bool) {
        let reach = 190.0;
        if eye.z > 260.0 {
            return;
        }
        let busy = if (6.0..20.5).contains(&hour) { 1.0 } else { 0.18 };
        for s in g.grid.query(&lwr_core::grid::Aabb::around(look, reach)) {
            let rt = w.net.road(s);
            let Some(q) = g.seg(s) else { continue };
            if w.net.seg(s).structure == Structure::Tunnel || !(rt.has_pavement() || rt.class == lwr_world::RoadClass::Path) {
                continue;
            }
            let len = q.centre.len() - q.trim[0] - q.trim[1];
            if len < 8.0 {
                continue;
            }
            let mid = q.centre.pos(q.centre.len() * 0.5);
            let c = w.areas.at(mid);
            let crowd = match c.kind {
                AreaType::Commercial => 0.09,
                AreaType::Residential => 0.04,
                _ => 0.02,
            } * busy;
            let n = (len * crowd) as u64;
            for k in 0..n {
                let h = hash3(q.centre.start().x.to_bits() as u64, q.centre.start().y.to_bits() as u64, k);
                let speed = 1.1 + 0.5 * rng::unit(h);
                let along = (rng::unit(hash2(h, 1)) * 2.0 * len + if calm { 0.0 } else { time * speed }) % (2.0 * len);
                let (s, back) = if along > len { (2.0 * len - along, true) } else { (along, false) };
                let s = s + q.trim[0];
                let (p, d) = (q.centre.at(s), q.centre.dir(s));
                let side = if h & 64 == 0 { 1.0 } else { -1.0 };
                let (cl, cr) = rt.carriageway();
                let edge = if side > 0.0 { cl } else { cr };
                let off = (edge + 0.4 + rng::unit(hash2(h, 2)) * (rt.half() - edge - 0.6).max(0.1)) * side;
                let pos = p + (left_of(d) * off).extend(crate::roads::KERB);
                if pos.distance(eye) > 330.0 {
                    continue;
                }
                let dir = if back { -d } else { d };
                self.add(Model::Person, pos.distance(eye) < 90.0, Inst { pos: pos.to_array(), scale: 0.92 + 0.14 * rng::unit(hash2(h, 4)), dir: dir.to_array(), pitch: (time * speed * 5.0).sin() * 0.03, flags: 0, col: cloth(h) });
            }
        }
    }

    /// People, animals and games in the yards.
    pub fn yards(&mut self, spots: &[crate::yards::Spot], eye: Vec3, time: f32, hour: f32) {
        use crate::yards::Life;
        let day = (6.5..18.8).contains(&hour);
        for (k, s) in spots.iter().enumerate() {
            let d = s.pos.distance(eye);
            if d > if s.life == Life::Truck { 700.0 } else { 330.0 } {
                continue;
            }
            let h = hash2(s.pos.x.to_bits() as u64, s.pos.y.to_bits() as u64);
            let near = d < 90.0;
            let still = |pos: Vec3, scale: f32, dir: Vec2, col| Inst { pos: pos.to_array(), scale, dir: dir.to_array(), pitch: 0.0, flags: 0, col };
            // Not everybody is out at every hour.
            let out = if day { rng::unit(hash2(h, hour as u64 / 2)) < 0.8 } else { h % 9 == 0 };
            match s.life {
                Life::Truck => {
                    let m = if h % 5 == 0 { Model::Tanker } else { Model::Lorry };
                    self.add(m, d < 170.0, Inst { flags: STRETCH, ..still(s.pos, 1.0, s.dir, colour_of(VehClass::Lorry, h)) });
                }
                Life::Cow => {
                    let t = time * 0.05 + rng::unit(h) * 60.0;
                    let a = rng::unit(hash2(h, t as u64)) * 6.28;
                    self.add(Model::Cow, near, still(s.pos, 0.85 + 0.3 * rng::unit(hash2(h, 3)), Vec2::from_angle(a), rgb([0x7a4a30, 0xd8ccb8, 0x3a3230, 0xa87a50][h as usize % 4])));
                }
                Life::Stand | Life::Child if out => {
                    let child = s.life == Life::Child;
                    // Children run in small circles; everybody else shifts from foot to foot.
                    let (pos, dir) = if child {
                        let a = time * (0.7 + 0.6 * rng::unit(hash2(h, 6))) + rng::unit(h) * 6.28;
                        let r = 0.8 + 1.6 * rng::unit(hash2(h, 5));
                        (s.pos + (Vec2::from_angle(a) * r).extend(0.06 * (time * 9.0 + h as f32 % 7.0).sin().abs()), Vec2::from_angle(a + 1.57))
                    } else {
                        (s.pos, (s.dir + Vec2::from_angle(time * 0.3 + rng::unit(h) * 6.28) * 0.35).normalize_or(Vec2::X))
                    };
                    self.add(Model::Person, near, still(pos, if child { 0.66 } else { 0.94 + 0.12 * rng::unit(hash2(h, 4)) }, dir, cloth(h)));
                }
                Life::Player if day => {
                    // The ball wanders over the pitch and everyone goes after it, each keeping a place.
                    let team = spots[k.saturating_sub(13)..=k].iter().rev().take_while(|o| o.life == Life::Player && o.size == s.size).count();
                    let no = team - 1;
                    let seed = hash2(s.size.x.to_bits() as u64, (spots[k + 1 - team].pos.x * 8.0) as i64 as u64);
                    let y = left_of(s.dir);
                    let mid = spots[k + 1 - team].pos.truncate() - s.dir * (-s.size.x * 0.4) - y * (s.size.y * 0.3);
                    let ball = |t: f32| {
                        let n = |i: u64| rng::noise(seed ^ i, t * 0.22, 0.5);
                        s.dir * (n(1) * s.size.x * 1.5).clamp(-s.size.x * 0.8, s.size.x * 0.8) + y * (n(2) * s.size.y * 1.6).clamp(-s.size.y * 0.85, s.size.y * 0.85)
                    };
                    let b = ball(time);
                    let place = |t: f32| {
                        let home = s.pos.truncate() - mid;
                        let pull = 0.35 + 0.5 * rng::unit(hash2(seed, no as u64));
                        home.lerp(ball(t - 0.4), pull) + Vec2::from_angle(rng::unit(hash2(h, 1)) * 6.28 + t * 0.4) * (1.4 + 1.6 * rng::unit(hash2(h, 2)))
                    };
                    let (p, was) = (place(time), place(time - 0.25));
                    let dir = (p - was).normalize_or(s.dir);
                    let run = (p - was).length() * 4.0;
                    let shirt = if no < 7 { rgb(0xc8322b) } else { rgb(0xf0ece4) };
                    self.add(Model::Person, near, Inst { pitch: (time * 9.0 + no as f32).sin() * 0.05 * run.min(3.0), ..still((mid + p).extend(s.pos.z), 0.95, dir, shirt) });
                    if no == 0 {
                        self.add(Model::Ball, true, still((mid + b).extend(s.pos.z + (time * 1.7).sin().max(0.0) * 0.9), 1.0, Vec2::X, [255; 4]));
                    }
                }
                _ => {}
            }
        }
    }
    /// Boats, birds and chimney smoke.
    pub fn wild(&mut self, w: &World, eye: Vec3, look: Vec2, time: f32, hour: f32) {
        let day = (5.8..19.2).contains(&hour);
        let river = w.terrain.river();
        let len = river.len();
        let on_water = |s: &mut Self, pos: Vec2, dir: Vec2, h: u64| {
            if pos.extend(0.0).distance(eye) > 1700.0 || w.terrain.height(pos) > -0.6 {
                return;
            }
            let ferry = h % 3 == 0;
            let bob = (time * 1.1 + h as f32 % 9.0).sin() * 0.05;
            s.add(if ferry { Model::Boat } else { Model::Canoe }, pos.extend(0.0).distance(eye) < 200.0, Inst { pos: [pos.x, pos.y, bob], scale: 1.0, dir: dir.to_array(), pitch: bob * 0.4, flags: 0, col: if ferry { rgb([0x2c5fa0, 0xc8452f, 0x2f7f5a, 0xe8e4da][(h >> 5) as usize % 4]) } else { cloth(h) } });
        };
        for k in 0..26u64 {
            let h = hash2(w.seed ^ 0xb0a7, k);
            if !day && h % 4 != 0 {
                continue;
            }
            let speed = if h % 3 == 0 { 3.2 } else { 0.7 };
            let along = (rng::unit(h) * 2.0 * len + time * speed) % (2.0 * len);
            let (s, back) = if along > len { (2.0 * len - along, true) } else { (along, false) };
            let d = river.dir(s);
            let off = (rng::unit(hash2(h, 1)) - 0.5) * w.terrain.spec.river_width * 0.45;
            on_water(self, river.pos(s) + left_of(d) * off, if back { -d } else { d }, h);
        }
        let (c, r) = (Vec2::from(w.terrain.spec.lake_centre), Vec2::from(w.terrain.spec.lake_radius));
        for k in 0..16u64 {
            let h = hash2(w.seed ^ 0x1a4e, k);
            let ring = 0.25 + 0.55 * rng::unit(hash2(h, 1));
            let a = rng::unit(h) * 6.28 + time * if h % 3 == 0 { 0.006 } else { 0.0012 };
            let p = c + Vec2::from_angle(a) * r * ring;
            on_water(self, p, (Vec2::from_angle(a + 1.57) * r).normalize_or(Vec2::X), h);
        }
        // Egrets circling in loose flocks.
        if day && eye.z < 900.0 {
            for f in 0..5u64 {
                let h = hash2(w.seed ^ 0xb12d, f);
                let cell = (look / 700.0).round() * 700.0 + (vec2(rng::unit(h), rng::unit(hash2(h, 1))) - 0.5) * 1100.0;
                let high = 34.0 + 40.0 * rng::unit(hash2(h, 2)) + w.terrain.height(cell).max(0.0);
                let (r, sp) = (45.0 + 70.0 * rng::unit(hash2(h, 3)), 0.09 + 0.05 * rng::unit(hash2(h, 4)));
                for b in 0..7 + h % 8 {
                    let q = hash2(h, b + 20);
                    let a = time * sp + rng::unit(h) * 6.28 - b as f32 * 0.07;
                    let p = cell + Vec2::from_angle(a) * (r + (rng::unit(q) - 0.5) * 16.0);
                    let z = high + (rng::unit(hash2(q, 1)) - 0.5) * 9.0 + (time * 0.5 + b as f32).sin();
                    self.add(Model::Bird, true, Inst { pos: [p.x, p.y, z], scale: 1.3 + 0.35 * (time * 7.0 + b as f32 * 1.7).sin(), dir: Vec2::from_angle(a + 1.57).to_array(), pitch: 0.0, flags: 0, col: [255; 4] });
                }
            }
        }
        // Works that are running.
        for b in w.buildings.values().filter(|b| b.site.as_ref().is_some_and(|s| s.0 == lwr_world::SiteKind::Factory) && b.obb.c.extend(0.0).distance(eye) < 2600.0) {
            let front = if b.left { -left_of(b.obb.dir) } else { left_of(b.obb.dir) };
            for i in 0..3 {
                let p = b.obb.c + front * (-b.obb.half.y * 0.75 + i as f32 * 6.0) + left_of(front) * b.obb.half.x * 0.85;
                let top = b.ground + (b.height + 0.4) * 2.4 - i as f32 * 4.0;
                for k in 0..9 {
                    let t = (time * 0.11 + k as f32 / 9.0 + i as f32 * 0.04).fract();
                    let wind = vec2(0.86, 0.5) * t * t * 46.0;
                    let grey = (188.0 + 55.0 * t) as u8;
                    self.add(Model::Puff, false, Inst { pos: [p.x + wind.x, p.y + wind.y, top + t * 30.0], scale: (0.9 + t * 5.0) * (1.0 - t).powf(0.4), dir: [1.0, 0.0], pitch: 0.0, flags: 0, col: [grey, grey, grey, 255] });
                }
            }
        }
    }

    // ------------------------------------------------------------------ drawn lines
    fn strip(&mut self, a: [Vec3; 2], b: [Vec3; 2], c: [u8; 4]) {
        let v = |p: Vec3| LineVert { pos: p.to_array(), col: c };
        self.lines.extend([v(a[0]), v(a[1]), v(b[1]), v(a[0]), v(b[1]), v(b[0])]);
    }
    /// A band along a path, `half` metres either side.
    pub fn band(&mut self, path: &Path, offset: f32, half: f32, lift: f32, c: [u8; 4]) {
        let mut prev: Option<[Vec3; 2]> = None;
        for (p, s) in path.points().iter().zip(path.distances()) {
            let l = left_of(path.dir(*s));
            let q = [*p + (l * (offset + half)).extend(lift), *p + (l * (offset - half)).extend(lift)];
            if let Some(a) = prev {
                self.strip(a, q, c);
            }
            prev = Some(q);
        }
    }
    pub fn segment(&mut self, a: Vec3, b: Vec3, half: f32, c: [u8; 4]) {
        let l = (left_of((b - a).truncate().normalize_or(Vec2::X)) * half).extend(0.0);
        self.strip([a + l, a - l], [b + l, b - l], c);
    }
    pub fn ring(&mut self, centre: Vec3, r: f32, half: f32, c: [u8; 4]) {
        let n = ((r * 1.5) as usize).clamp(16, 96);
        let p = |i: usize, r: f32| {
            let a = i as f32 / n as f32 * std::f32::consts::TAU;
            centre + vec3(a.cos() * r, a.sin() * r, 0.0)
        };
        for i in 0..n {
            self.strip([p(i, r - half), p(i, r + half)], [p(i + 1, r - half), p(i + 1, r + half)], c);
        }
    }
    pub fn disc(&mut self, centre: Vec3, r: f32, c: [u8; 4]) {
        self.ring(centre, r * 0.5, r * 0.5, c);
    }
    pub fn outline(&mut self, pts: &[Vec3], half: f32, c: [u8; 4]) {
        for i in 0..pts.len() {
            self.segment(pts[i], pts[(i + 1) % pts.len()], half, c);
        }
    }
    /// Arrow heads along a path to show direction.
    pub fn chevrons(&mut self, path: &Path, every: f32, size: f32, shift: f32, c: [u8; 4]) {
        let mut s = every * 0.5 + shift % every;
        while s < path.len() {
            let (p, d) = (path.at(s), path.dir(s));
            let l = left_of(d);
            let v = |x: f32, y: f32| LineVert { pos: (p + (d * x + l * y).extend(0.12)).to_array(), col: c };
            self.lines.extend([v(size, 0.0), v(-size * 0.6, size * 0.8), v(-size * 0.6, -size * 0.8)]);
            s += every;
        }
    }
}
fn cloth(h: u64) -> [u8; 4] {
    rgb([0xb8433a, 0x2f5f9a, 0xe0c24a, 0x3f7f5a, 0xe8e4da, 0x7a4a8a, 0xd98a3a, 0x3a3f4a, 0x9a5a3a, 0x4fa0a8][(h >> 13) as usize % 10])
}
