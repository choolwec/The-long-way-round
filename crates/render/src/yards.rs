//! What fills the land between buildings: parks, pitches, car parks, yards and farms.
//! All of it is scenery, and the same map always gets the same yards.
use std::sync::Arc;
use crate::assets::{self, Placed};
use crate::ground::Ground;
use crate::houses::*;
use crate::mesh::rgb;
use crate::models::Inst;
use crate::roads::TreeSpot;
use lwr_core::geom::Obb;
use lwr_core::grid::Aabb;
use lwr_core::*;
use lwr_world::terrain::HALF;
use lwr_world::{AreaMap, LaneGraph, World};
use rayon::prelude::*;
use std::f32::consts::PI;

const WHITE: [u8; 4] = [255; 4];

/// People and animals that belong to a yard. They are drawn only near the camera.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Life {
    /// Standing about and talking.
    Stand,
    Child,
    /// One side of a ball game; `size` is the half-length of the pitch.
    Player,
    Cow,
    /// A lorry at rest.
    Truck,
}
#[derive(Clone, Copy, Debug)]
pub struct Spot {
    pub pos: Vec3,
    pub dir: Vec2,
    pub life: Life,
    pub size: Vec2,
}

pub struct Yard {
    pub at: Vec2,
    pub parts: Parts,
    pub bays: Vec<(Vec3, Vec2)>,
    pub spots: Vec<Spot>,
    pub trees: Vec<TreeSpot>,
    /// Ground taken, so that wild trees keep off.
    pub obb: Obb,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Kind {
    CarPark,
    Park,
    Plaza,
    Playground,
    Pitch,
    Chapel,
    Plots,
    Stalls,
    Pool,
    Containers,
    Tanks,
    LorryPark,
    Heaps,
    Substation,
    Farm,
    Field,
    Solar,
    WaterTower,
    Mast,
    Fuel,
    Courts,
    Site,
}
use Kind::*;
impl Kind {
    fn flexes(self) -> bool {
        matches!(self, CarPark | Park | Plaza | Pitch | Plots | Field | LorryPark | Solar)
    }
    /// Half-depth and half-width, metres.
    fn size(self) -> Vec2 {
        let (a, b) = match self {
            CarPark => (15.0, 21.0),
            Park => (18.0, 21.0),
            Plaza => (10.0, 12.0),
            Playground => (8.0, 9.0),
            Pitch => (13.0, 20.0),
            Chapel => (13.0, 9.0),
            Plots => (9.0, 12.0),
            Stalls => (8.0, 11.0),
            Pool => (6.5, 8.0),
            Containers => (12.0, 17.0),
            Tanks => (11.0, 14.0),
            LorryPark => (13.0, 20.0),
            Heaps => (10.0, 14.0),
            Substation => (9.0, 11.0),
            Farm => (18.0, 21.0),
            Field => (21.0, 23.0),
            Solar => (17.0, 22.0),
            WaterTower => (5.0, 5.0),
            Mast => (4.0, 4.0),
            Fuel => (10.0, 14.0),
            Courts => (10.0, 18.0),
            Site => (7.0, 7.0),
        };
        vec2(a, b)
    }
}

const STEP: f32 = 38.0;
pub const LOTS: u32 = 16;
pub const GARDEN: u32 = 17;
pub const CROPS: u32 = 18;
pub const POOL: u32 = 19;
pub const COURT: u32 = 20;

/// Plots in map order, kept between changes so that only those near a change are worked out again.
pub type Plots = Vec<Option<Arc<Yard>>>;

pub fn all(w: &World, g: &LaneGraph, ground: &Ground, plots: &mut Plots, dirty: &[Aabb]) -> Vec<Arc<Yard>> {
    let n = (2.0 * HALF / STEP) as usize;
    let first = plots.is_empty();
    // First the plots, then what lies round the buildings of each square.
    plots.resize(2 * n * n, None);
    // A plot looks for a road up to 90 m away.
    let stale = |k: usize| {
        let mid = (vec2((k % n) as f32, (k / n) as f32) + Vec2::splat(0.5)) * STEP - Vec2::splat(HALF);
        first || dirty.iter().any(|b| b.grow(130.0).contains(mid))
    };
    let mut homes: Vec<Vec<BuildingId>> = vec![vec![]; n * n];
    let detail = assets::prop("yard_path").is_some();
    if detail {
        for (k, b) in w.buildings.iter() {
            let q = ((b.obb.c + Vec2::splat(HALF)) / STEP).clamp(Vec2::ZERO, Vec2::splat(n as f32 - 1.0));
            homes[q.y as usize * n + q.x as usize].push(k);
        }
    }
    let (first, second) = plots.split_at_mut(n * n);
    first.par_iter_mut().enumerate().filter(|(k, _)| stale(*k)).for_each(|(k, p)| *p = one(w, g, ground, k, n).map(Arc::new));
    second.par_iter_mut().enumerate().filter(|(k, _)| detail && stale(*k)).for_each(|(k, p)| *p = around(w, g, ground, k, n, &homes[k]).map(Arc::new));
    let mut v = plots[..n * n].to_vec();
    // A large yard may lean over into the next squares: the first one keeps the ground.
    for k in 0..n * n {
        let Some(o) = v[k].as_ref().map(|y| Obb { half: y.obb.half + 0.6, ..y.obb }) else { continue };
        let (i, j) = ((k % n) as i32, (k / n) as i32);
        let clash = (-2..=0).flat_map(|b| (-2..=2).map(move |a| (a, b))).filter(|(a, b)| *b < 0 || *a < 0).any(|(a, b)| {
            let (x, y) = (i + a, j + b);
            x >= 0 && y >= 0 && x < n as i32 && v[y as usize * n + x as usize].as_ref().is_some_and(|y| y.obb.overlaps(&o))
        });
        if clash {
            v[k] = None;
        }
    }
    // Yards push away the small things that would stand in them.
    let near = |k: usize| {
        let (i, j) = ((k % n) as i32, (k / n) as i32);
        let v = &v;
        (-2..=2).flat_map(move |b| (-2..=2).map(move |a| (i + a, j + b))).filter(move |(x, y)| (0..n as i32).contains(x) && (0..n as i32).contains(y)).filter_map(move |(x, y)| v[y as usize * n + x as usize].as_deref())
    };
    let small: Vec<Arc<Yard>> = plots[n * n..].par_iter().enumerate().filter_map(|(k, p)| {
        let p = p.as_ref()?;
        let kept: Vec<Obb> = near(k).map(|y| y.obb).collect();
        let free = |x: Vec3, room: f32| !kept.iter().any(|o| o.distance(x.truncate()) < room);
        let mut y = Yard { at: p.at, obb: p.obb, parts: Parts { props: p.parts.props.iter().filter(|q| free(q.inst.pos.into(), 1.7)).copied().collect(), ..Default::default() }, bays: p.bays.clone(), spots: vec![], trees: p.trees.clone() };
        y.bays.retain(|b| free(b.0, 3.0));
        y.trees.retain(|t| free(t.pos, 2.0));
        // The renderer tells yards apart by their place and size.
        y.obb.half = vec2(0.01 + y.parts.props.len() as f32 * 1e-4, 0.01);
        (y.parts.props.len() + y.bays.len() + y.trees.len() > 0).then(|| Arc::new(y))
    }).collect();
    v.into_iter().flatten().chain(small).collect()
}

fn one(w: &World, g: &LaneGraph, ground: &Ground, k: usize, n: usize) -> Option<Yard> {
    let mut r = Rng::new(hash2(w.seed ^ 0x9a7d, k as u64));
    let mid = (vec2((k % n) as f32, (k / n) as f32) + Vec2::splat(0.5)) * STEP - Vec2::splat(HALF);
    let c = w.areas.cells[AreaMap::index(mid.clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0)))];
    // First the pieces that suit the place, most wanted first, then small ones for tight corners.
    let (chance, list): (f32, &[(Kind, f32)]) = match c.kind {
        AreaType::Commercial => (0.97, &[(CarPark, 3.0), (Park, 2.4), (Plaza, 2.2), (Stalls, 1.2), (Fuel, 0.8), (Courts, 0.5), (Site, 0.3)]),
        AreaType::Residential if c.level <= 1 => (0.85, &[(Pitch, 1.6), (Plots, 2.4), (Stalls, 2.0), (Chapel, 0.8), (Playground, 0.6), (WaterTower, 0.8), (Fuel, 0.2)]),
        AreaType::Residential => (0.92, &[(Park, 2.4), (Playground, 1.6), (Pitch, 1.1), (CarPark, 1.3), (Pool, 1.6), (Plots, 0.7), (Chapel, 0.7), (Courts, 0.8), (Stalls, 0.5), (Fuel, 0.3)]),
        AreaType::Industry => (0.97, &[(Containers, 2.6), (LorryPark, 2.4), (Tanks, 1.5), (Heaps, 1.6), (Substation, 0.8), (CarPark, 0.9), (WaterTower, 0.3), (Mast, 0.3)]),
        AreaType::Countryside => (0.30, &[(Field, 3.2), (Farm, 1.5), (Plots, 0.6), (Solar, 0.25), (Mast, 0.12), (Pitch, 0.2)]),
        AreaType::Escarpment => (0.12, &[(Pool, 0.5), (Plaza, 0.3), (Farm, 0.4), (Mast, 0.1)]),
        AreaType::Water => return None,
    };
    if !r.chance(chance) {
        return None;
    }
    let weights: Vec<f32> = list.iter().map(|x| x.1).collect();
    let first = list[r.weighted(&weights)].0;
    let small: &[Kind] = match c.kind {
        AreaType::Commercial => &[Park, CarPark, Plaza, Stalls, Site],
        AreaType::Industry => &[LorryPark, Heaps, Substation, WaterTower],
        AreaType::Residential if c.level <= 1 => &[Plots, Stalls, Playground, WaterTower],
        AreaType::Residential => &[Park, Playground, Pool, Plots],
        _ => &[],
    };
    for (i, kind) in [first].into_iter().chain(small.iter().copied()).enumerate() {
        for turn in 0..if i == 0 { 9 } else { 6 } {
            // Some kinds may shrink to fit the gap.
            let k = if kind.flexes() { [1.0, 0.8, 0.62][turn % 3] } else { 1.0 };
            // Rows of parked vehicles keep their depth.
            let half = kind.size() * vec2(if matches!(kind, CarPark | LorryPark) { 1.0 } else { k }, k);
            let at = mid + if turn == 0 { Vec2::ZERO } else { vec2(r.range(-0.42, 0.42), r.range(-0.42, 0.42)) * STEP };
            let dir = match g.nearest_seg(at, 90.0, |s| w.net.seg(s).structure == Structure::Ground && g.seg(s).is_some()) {
                Some((s, _, _)) => {
                    let q = g.seg(s)?;
                    let (p, _) = q.centre.nearest(at);
                    // Face the road squarely.
                    let d = q.centre.dir(p);
                    let l = lwr_core::geom::left_of(d);
                    if (q.centre.pos(p) - at).dot(l) > 0.0 { l } else { -l }
                }
                None => Vec2::from_angle(r.range(0.0, 6.28)),
            };
            let o = Obb { c: at, dir, half };
            if let Some((lo, hi)) = fits(w, g, ground, &o) {
                let mut y = Yard { at, obb: o, parts: Default::default(), bays: vec![], spots: vec![], trees: vec![] };
                build(kind, &mut y, (lo, hi), &mut r, c.level, ground, turf(w, at));
                return Some(y);
            }
        }
    }
    None
}

/// What people keep round their buildings, and what grows where nobody has built: only small things, and only as detailed props.
fn around(w: &World, g: &LaneGraph, ground: &Ground, k: usize, n: usize, homes: &[BuildingId]) -> Option<Yard> {
    let mid = (vec2((k % n) as f32, (k / n) as f32) + Vec2::splat(0.5)) * STEP - Vec2::splat(HALF);
    let c = w.areas.cells[AreaMap::index(mid.clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0)))];
    let town = matches!(c.kind, AreaType::Residential | AreaType::Commercial);
    if homes.is_empty() && !town {
        return None;
    }
    let bb = Aabb::around(mid, STEP * 0.5 + 34.0);
    let houses: Vec<Obb> = w.grid.query(&bb).iter().map(|b| w.buildings[*b].obb).collect();
    let roads: Vec<_> = g.grid.query(&bb.grow(20.0)).into_iter().filter(|s| w.net.seg(*s).structure != Structure::Tunnel).filter_map(|s| g.seg(s).map(|q| (q, w.net.road(s).half()))).collect();
    let mut y = Yard { at: mid, obb: Obb { c: mid, dir: Vec2::X, half: Vec2::splat(0.01) }, parts: Default::default(), bays: vec![], spots: vec![], trees: vec![] };
    let mut used: Vec<(Vec2, f32)> = vec![];
    let to_road = |p: Vec2| roads.iter().map(|(q, h)| q.centre.nearest(p).1 - h).fold(f32::MAX, f32::min);
    let clear = |p: Vec2, room: f32| p.abs().max_element() < HALF - 8.0 && ground.sample(p) > 2.0 && !houses.iter().any(|b| b.distance(p) < room + 0.5) && to_road(p) > room + 1.6;
    let turf = turf(w, mid);
    let paved = c.kind == AreaType::Commercial;
    let (tint, trod) = (paint(turf.lerp(vec3(0.36, 0.48, 0.18), 0.45)), paint(turf.lerp(vec3(0.71, 0.60, 0.44), 0.7)));
    let Yard { parts, bays, trees, .. } = &mut y;
    // Puts one thing down if there is room for it.
    let put = |out: &mut Parts, used: &mut Vec<(Vec2, f32)>, name: &str, p: Vec2, dir: Vec2, room: f32, size: Vec3, c: [u8; 4]| {
        if !clear(p, room) || used.iter().any(|(q, r)| q.distance(p) < r + room) {
            return false;
        }
        used.push((p, room));
        Frame { out, o: p.extend(ground.sample(p)), x: dir, seed: 0 }.prop(false, name, [0.0; 3], 0.0, size, c)
    };
    let path = |out: &mut Parts, p: Vec2, dir: Vec2| {
        let (a, b) = (ground.sample(p - dir * 2.0), ground.sample(p + dir * 2.0));
        laid(&mut Frame { out, o: p.extend(0.0), x: dir, seed: 0 }, false, "yard_path", Vec3::Z * ((a + b) * 0.5 + 0.02), 0.0, ((b - a) / 4.0).atan(), trod);
    };
    // A worn way from one place to another, as far as nothing stands on it.
    let way = |out: &mut Parts, used: &mut Vec<(Vec2, f32)>, from: Vec2, to: Vec2, bend: f32| {
        let n = ((to - from).length() / 3.7).round().max(1.0);
        let at = |t: f32| from.lerp(to, t) + lwr_core::geom::left_of((to - from).normalize_or(Vec2::X)) * bend * (t * PI).sin();
        let spots: Vec<(Vec2, Vec2)> = (0..n as i32).map(|k| (at((k as f32 + 0.5) / n), (at((k as f32 + 1.0) / n) - at(k as f32 / n)).normalize_or(Vec2::X))).collect();
        if spots.iter().any(|(p, _)| houses.iter().any(|b| b.distance(*p) < 1.0) || to_road(*p) < 0.4 || used.iter().any(|(u, r)| *r > 0.8 && u.distance(*p) < r + 0.6)) {
            return false;
        }
        for (p, d) in spots {
            used.push((p, 0.6));
            path(out, p, d);
        }
        true
    };
    for b in homes.iter().map(|b| &w.buildings[*b]).filter(|b| b.site.is_none()) {
        let mut r = Rng::new(b.seed ^ 0x6a2d);
        let x = if b.left { -lwr_core::geom::left_of(b.obb.dir) } else { lwr_core::geom::left_of(b.obb.dir) };
        let side = lwr_core::geom::left_of(x);
        let (d, h) = (b.obb.half.y, b.obb.half.x);
        let at = |px: f32, py: f32| b.obb.c + x * px + side * py;
        let s = if r.chance(0.5) { 1.0f32 } else { -1.0 };
        let bloom = [0xd8456a, 0xe8b52f, 0x8a4fb0, 0xe86a2f, 0xf0ece0][r.below(5)];
        // From the door to the road.
        if b.style <= 2 && r.chance(0.8) {
            let py = if b.style == 1 { h * 0.62 } else { h * 0.2 * s };
            for i in 0..4 {
                let p = at(d + 2.4 + i as f32 * 3.9, py);
                if to_road(p) < 0.4 || houses.iter().any(|b| b.distance(p) < 1.0) {
                    break;
                }
                used.push((p, 0.6));
                path(parts, p, x);
            }
        }
        let green = rgb([0x4f7a2c, 0x5a7a34, 0x446a2a, 0x6a8038][r.below(4)]);
        match b.style {
            // Small houses: swept earth, a cooking place, washing, and vegetables where there is water.
            0 => {
                // The back of the plot, and the lane that runs behind the row.
                let n = ((h + 1.5) / 1.5) as i32;
                if r.chance(0.5) {
                    let name = ["yard_fence", "yard_hedge", "yard_low_wall"][r.weighted(&[2.0, 1.5, 1.0])];
                    let c = if name == "yard_hedge" { paint(turf.lerp(vec3(0.36, 0.48, 0.18), 0.7)) } else { WHITE };
                    for i in 0..n {
                        put(parts, &mut used, name, at(-d - 6.4, (i as f32 - (n - 1) as f32 * 0.5) * 3.0), x, 1.4, Vec3::ONE, c);
                    }
                    if r.chance(0.6) {
                        put(parts, &mut used, name, at(-d - 4.9, s * (n as f32 * 1.5)), side, 1.4, Vec3::ONE, c);
                    }
                }
                let lane = ((h * 2.0 + 3.0) / 3.7).ceil();
                way(parts, &mut used, at(-d - 8.4, -lane * 1.85), at(-d - 8.4, lane * 1.85), r.range(-0.7, 0.7));
                let list = [("yard_washing", 2.4, 2.6), ("yard_woodpile", 1.3, 2.4), ("yard_crop", 2.1, 1.6), ("yard_verge", 2.0, 1.4), ("yard_tap", 1.6, 0.35)];
                for (px, py) in [(-d - 3.0, s * h * 0.5), (r.range(-0.6, 0.6) * d, s * (h + 3.4)), (-d - 3.4, -s * h * 0.8)] {
                    if !r.chance(0.72) {
                        continue;
                    }
                    let (name, room, _) = list[r.weighted(&list.map(|x| x.2))];
                    let turn = if px < -d { x } else { side * s };
                    let c = if name == "yard_verge" { tint } else { green };
                    let long = if name == "yard_crop" { vec3(0.5, 0.45, 1.0) } else { Vec3::ONE };
                    put(parts, &mut used, name, at(px, py), turn, room, long, c);
                }
            }
            // Houses with a garden: a hedge at the back, washing, flowers and a car beside the house.
            1 => {
                if r.chance(0.6) {
                    let back = -d - 6.8;
                    let wall = r.chance(0.35);
                    let n = ((h + 2.6) / 2.25) as i32;
                    for i in 0..n {
                        put(parts, &mut used, if wall { "yard_low_wall" } else { "yard_hedge" }, at(back, (i as f32 - (n - 1) as f32 * 0.5) * 4.5), x, 1.5, vec3(1.0, 1.5, 1.0), green);
                    }
                }
                let list = [("yard_washing", 2.4, 2.4), ("yard_crop", 2.1, 1.6), ("yard_verge", 2.2, 1.4), ("yard_shrub_bed", 1.9, 1.0), ("yard_bench", 1.0, 0.8)];
                for (px, py) in [(-d - 3.0, s * h * 0.45), (-d - 3.0, -s * h * 0.6)] {
                    if r.chance(0.75) {
                        let (name, room, _) = list[r.weighted(&list.map(|x| x.2))];
                        let c = if name == "yard_shrub_bed" { rgb(bloom) } else if name == "yard_verge" { tint } else { green };
                        let size = if name == "yard_crop" { vec3(0.5, 0.45, 1.0) } else { Vec3::ONE };
                        put(parts, &mut used, name, at(px, py), if name == "yard_bench" { -x } else { x }, room, size, c);
                    }
                }
                let car = at(d * 0.3, -h - 2.6);
                if r.chance(0.2) && clear(car, 1.2) && clear(car - x * 2.0, 1.2) {
                    used.push((car, 2.4));
                    bays.push((car.extend(ground.sample(car) + 0.02), x));
                }
            }
            // Flats, shops and offices: hedges along the walls, benches, and cars behind.
            _ => {
                let flats = b.style == 2;
                for (px, py, turn) in [(-d - 2.2, 0.0, x), (0.0, h + 2.2, side), (0.0, -h - 2.2, side)] {
                    let long = if px == 0.0 { d } else { h };
                    let n = (long / 2.9) as i32;
                    let c = green;
                    if !r.chance(0.6) {
                        continue;
                    }
                    for i in 0..n {
                        let t = (i as f32 - (n - 1) as f32 * 0.5) * 5.2;
                        // A way through in the middle.
                        if n > 3 && i == n / 2 {
                            continue;
                        }
                        let p = if px == 0.0 { at(t, py) } else { at(px, t) };
                        put(parts, &mut used, "yard_hedge", p, turn, 1.5, vec3(1.0, 1.7, 0.85), c);
                    }
                }
                for i in 0..3 {
                    let p = at(-d - 6.0, (i as f32 - 1.0) * 5.2 * s);
                    if flats && i < 2 {
                        put(parts, &mut used, "yard_washing", p, x, 2.4, Vec3::ONE, WHITE);
                    } else if r.chance(0.3) {
                        put(parts, &mut used, "yard_bench", p, -x, 1.0, Vec3::ONE, WHITE);
                    } else {
                        put(parts, &mut used, "yard_shrub_bed", p, x, 1.9, Vec3::ONE, rgb(bloom));
                    }
                }
                let cars = r.chance(if flats { 0.18 } else { 0.07 });
                for i in 0..4 {
                    let p = at(-d - 9.5, (i as f32 - 1.5) * 2.7);
                    if cars && r.chance(0.7) && clear(p, 2.0) && !used.iter().any(|(q, r)| q.distance(p) < r + 1.0) {
                        used.push((p, 1.25));
                        bays.push((p.extend(ground.sample(p) + 0.02), x));
                    }
                }
            }
        }
    }
    // Ways between neighbours that do not follow the road.
    let mut r = Rng::new(hash2(w.seed ^ 0x51de, k as u64));
    for b in homes.iter().map(|b| &w.buildings[*b]).filter(|b| b.style <= 2 && b.site.is_none()) {
        let mut next: Vec<(f32, Vec2)> = houses.iter().map(|o| (o.c.distance(b.obb.c), o.c)).filter(|x| x.0 > 12.0 && x.0 < 52.0 && x.1.x > b.obb.c.x).collect();
        next.sort_by(|a, b| a.0.total_cmp(&b.0));
        let mut made = 0;
        for (long, c) in next.into_iter().take(12) {
            let d = (c - b.obb.c) / long;
            // From wall to wall.
            let out = |o: Vec2, d: Vec2| houses.iter().find(|h| h.c == o).map_or(3.0, |h| (h.half.x / d.dot(h.dir).abs().max(1e-3)).min(h.half.y / d.dot(lwr_core::geom::left_of(h.dir)).abs().max(1e-3)));
            let (from, to) = (b.obb.c + d * (out(b.obb.c, d) + 2.2), c - d * (out(c, d) + 2.2));
            if (to - from).dot(d) > 7.0 && made < if b.style == 0 { 2 } else { 1 } && way(parts, &mut used, from, to, r.range(-0.12, 0.12) * long) {
                made += 1;
            }
        }
    }
    // Vegetables where there is room for a few rows.
    for _ in 0..if c.kind == AreaType::Residential { 3 } else { 0 } {
        let p = mid + vec2(r.range(-0.5, 0.5), r.range(-0.5, 0.5)) * STEP;
        let near = houses.iter().min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
        let dir = near.map_or(Vec2::X, |b| b.dir);
        let side = lwr_core::geom::left_of(dir);
        if r.chance(if c.level <= 1 { 0.7 } else { 0.3 }) && [-3.0f32, 3.0].iter().all(|t| clear(p + dir * *t, 3.6)) && !used.iter().any(|(q, r)| q.distance(p) < r + 6.2) {
            used.push((p, 6.0));
            let (a, b) = (ground.sample(p - dir * 6.0), ground.sample(p + dir * 6.0));
            let mut f = Frame { out: parts, o: p.extend(0.0), x: dir, seed: 0 };
            let green = rgb([0x4f7a2c, 0x5f8a34, 0x6f8f3a][r.below(3)]);
            laid(&mut f, false, "yard_bed", Vec3::Z * ((a + b) * 0.5 + 0.04), 0.0, ((b - a) / 12.0).atan(), green);
            for t in [-3.0f32, 3.0] {
                let at = p + dir * t;
                // Maize this close stands like a dark hedge, so it is kept for plots and fields.
                let tall = if r.below(3) == 0 { 1.35 } else { 1.0 };
                Frame { out: parts, o: at.extend(ground.sample(at) + 0.08), x: side, seed: 0 }.prop(false, "yard_crop", [0.0; 3], 0.0, vec3(0.9, 0.85, tall), green);
            }
        }
    }
    // The open ground between: shrubs, trees and a seat in the shade.
    for _ in 0..if paved { 2 } else if town { 5 } else { 0 } {
        let p = mid + vec2(r.range(-0.5, 0.5), r.range(-0.5, 0.5)) * STEP;
        let dir = Vec2::from_angle(r.range(0.0, 6.28));
        if paved {
            // Beds and seats in a line, square to the nearest building.
            let near = houses.iter().min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
            let dir = near.map_or(dir, |b| if r.chance(0.5) { b.dir } else { lwr_core::geom::left_of(b.dir) });
            let bloom = rgb([0xd8456a, 0xe8b52f, 0x8a4fb0, 0xf0ece0][r.below(4)]);
            for (name, t) in [("yard_shrub_bed", -3.4f32), ("yard_bench", 0.0), ("yard_shrub_bed", 3.4)] {
                put(parts, &mut used, name, p + lwr_core::geom::left_of(dir) * t, dir, if t == 0.0 { 1.4 } else { 1.9 }, Vec3::ONE, bloom);
            }
        } else if !r.chance(0.04) {
            put(parts, &mut used, "yard_verge", p, dir, 1.8, vec3(r.range(1.4, 2.1), r.range(0.4, 0.6), r.range(0.9, 1.5)), tint);
        } else if clear(p, 2.6) && !used.iter().any(|(q, r)| q.distance(p) < r + 2.0) {
            used.push((p, 1.0));
            trees.push(TreeSpot { pos: p.extend(ground.sample(p) - 0.1), kind: [1, 1, 0, 2][r.below(4)], size: r.range(0.6, 1.0), seed: r.u64() });
            put(parts, &mut used, "yard_bench", p + dir * 2.2, dir, 1.0, Vec3::ONE, WHITE);
        }
    }
    Some(y)
}

/// Lowest and highest land under a free plot, or nothing if it is taken, wet or steep.
fn fits(w: &World, g: &LaneGraph, ground: &Ground, o: &Obb) -> Option<(f32, f32)> {
    let side = lwr_core::geom::left_of(o.dir);
    let (nx, ny) = ((o.half.x / 2.5).ceil() as i32, (o.half.y / 2.5).ceil() as i32);
    let bb = Aabb::of(o.corners()).grow(4.0);
    let houses = w.grid.query(&bb);
    let roads: Vec<_> = g.grid.query(&bb.grow(20.0)).into_iter().filter(|s| w.net.seg(*s).structure != Structure::Tunnel).filter_map(|s| g.seg(s).map(|q| (q, w.net.road(s).half()))).collect();
    let (mut lo, mut hi) = (f32::MAX, f32::MIN);
    for i in -nx..=nx {
        for j in -ny..=ny {
            let p = o.c + o.dir * (o.half.x * i as f32 / nx as f32) + side * (o.half.y * j as f32 / ny as f32);
            if p.abs().max_element() > HALF - 5.0 || houses.iter().any(|b| w.buildings[*b].obb.distance(p) < 3.2) || roads.iter().any(|(q, h)| q.centre.nearest(p).1 < h + 2.2) {
                return None;
            }
            if i.abs() == nx || j.abs() == ny || (i, j) == (0, 0) {
                let z = ground.sample(p);
                (lo, hi) = (lo.min(z), hi.max(z));
            }
        }
    }
    (lo > 2.0 && hi - lo < 1.5).then_some((lo, hi))
}

/// Colour of the land, as `ground.rs` paints it, for props that go over into it.
fn turf(w: &World, p: Vec2) -> Vec3 {
    let j = vec2(rng::noise(5, p.x / 60.0, p.y / 60.0), rng::noise(6, p.x / 60.0, p.y / 60.0)) * 26.0;
    let mut c = Vec3::ZERO;
    for o in [vec2(-28.0, -28.0), vec2(28.0, -28.0), vec2(28.0, 28.0), vec2(-28.0, 28.0)] {
        let q = (p + o + j).clamp(Vec2::splat(-HALF + 1.0), Vec2::splat(HALF - 1.0));
        let a = w.areas.cells[AreaMap::index(q)];
        c += 0.25 * match a.kind {
            AreaType::Residential if a.level <= 1 => vec3(0.57, 0.46, 0.32),
            AreaType::Residential => vec3(0.41, 0.47, 0.25),
            AreaType::Commercial => vec3(0.45, 0.45, 0.35),
            AreaType::Industry => vec3(0.52, 0.47, 0.38),
            AreaType::Escarpment => vec3(0.40, 0.45, 0.24),
            AreaType::Water => vec3(0.45, 0.47, 0.28),
            AreaType::Countryside => {
                let f = Vec2::from_angle(0.35).rotate(q) / vec2(210.0, 130.0);
                if rng::fbm(41, q.x / 700.0, q.y / 700.0, 2) > 0.02 {
                    vec3(0.44, 0.45, 0.23)
                } else {
                    [vec3(0.34, 0.46, 0.18), vec3(0.67, 0.58, 0.32), vec3(0.53, 0.36, 0.25), vec3(0.40, 0.48, 0.21), vec3(0.72, 0.63, 0.38), vec3(0.56, 0.50, 0.28)][(hash3(9, f.x.floor() as i64 as u64, f.y.floor() as i64 as u64) % 6) as usize]
                }
            }
        };
    }
    // The earth that shows through the grass.
    c.lerp(vec3(0.60, 0.42, 0.29), 0.14) * (0.94 + 0.1 * rng::fbm(8, p.x / 230.0, p.y / 230.0, 2))
}
fn paint(c: Vec3) -> [u8; 4] {
    let c = (c.clamp(Vec3::ZERO, Vec3::ONE) * 255.0).as_u8vec3();
    [c.x, c.y, c.z, 255]
}

fn build(kind: Kind, y: &mut Yard, (lo, hi): (f32, f32), r: &mut Rng, level: u8, ground: &Ground, turf: Vec3) {
    let (a, b) = (y.obb.half.x, y.obb.half.y);
    let (o, x) = (y.obb.c, y.obb.dir);
    let side = lwr_core::geom::left_of(x);
    // Ground level of the plot, and how far a slab reaches down.
    let z = hi + 0.06;
    let deep = hi - lo + 0.5;
    // With detailed props, farmland has no slab: everything stands on the land itself.
    let detail = assets::prop("yard_rim").is_some();
    let open = detail && matches!(kind, Field | Plots | Solar);
    let lie = |px: f32, py: f32| if open { ground.sample(o + x * px + side * py) - z } else { 0.0 };
    let world = |px: f32, py: f32, pz: f32| (o + x * px + side * py).extend(z + pz + lie(px, py));
    let seed = r.u64();
    let Yard { parts, bays, spots, trees, .. } = y;
    let mut f = Frame { out: parts, o: o.extend(z), x, seed: seed as u32 };
    // Yards of trodden earth: weeds creep in, and the earth is that of the land around.
    let worn = matches!(kind, Stalls | Playground | Chapel | Farm | WaterTower | Site | Heaps) || kind == Pitch && level <= 1;
    let slab = |f: &mut Frame, style: u32, c: u32, c2: u32| {
        if open {
            return;
        }
        let mut c = rgb(c);
        if detail {
            let k = (seed >> 9 & 3) as f32;
            let size = if k as u32 & 1 == 0 { vec3(a, b, 0.0) } else { vec3(b, a, 0.0) } / 10.0;
            f.prop(worn, if worn { "yard_rim_worn" } else { "yard_rim" }, [0.0; 3], k * PI * 0.5, size + Vec3::Z * (hi - lo + 0.3).max(0.8), paint(turf));
            if worn {
                c = paint(vec3(c[0] as f32, c[1] as f32, c[2] as f32).lerp(turf * 255.0, 0.4) / 255.0);
            }
        }
        // The bank of a worn yard has round corners.
        let k = if detail && worn { 0.94 } else { 1.0 };
        f.put(false, Shape::Box, [0.0, 0.0, -deep], [a * k, b * k], deep, style, c, rgb(c2))
    };
    let mut tree = |px: f32, py: f32, kind: u8, r: &mut Rng| trees.push(TreeSpot { pos: world(px, py, -0.1), kind, size: r.range(0.75, 1.2), seed: r.u64() });
    let mut life = |px: f32, py: f32, l: Life, d: Vec2| spots.push(Spot { pos: world(px, py, 0.02), dir: d, life: l, size: vec2(a, b) });
    let any = |r: &mut Rng| Vec2::from_angle(r.range(0.0, 6.28));
    // Choices for detailed props have their own numbers, so that the rest stays as it was.
    let mut q = Rng::new(seed ^ 0x7ad5);
    // Where people cannot stand: middle and radius.
    let mut full: Vec<(f32, f32, f32)> = vec![];
    const BRIGHT: [u32; 7] = [0xc8452f, 0x2f7f5a, 0x2c5fa0, 0xd9a32a, 0x7a3f82, 0x1f8c94, 0xe07a2f];
    match kind {
        CarPark => {
            slab(&mut f, LOTS, 0x55575a, 0xd8d8d2);
            // Two double rows with an aisle between them.
            for row in [-0.74f32, -0.18, 0.18, 0.74] {
                let mut py = -b + 1.9;
                while py < b - 1.2 {
                    if (py.abs() - b * 0.5).abs() > 0.01 {
                        bays.push((world(row * a, py, 0.02), x * if row < 0.0 && row > -0.5 || row > 0.5 { 1.0 } else { -1.0 }));
                    }
                    py += 2.6;
                }
            }
            for s in [1.0f32, -1.0] {
                f.prop(false, "yard_twin_lamp", [0.0, s * b * 0.5, 0.0], 0.0, Vec3::ONE, WHITE);
            }
            if !f.prop(false, "yard_pay_machine", [a - 1.2, b - 1.4, 0.0], 0.0, Vec3::ONE, rgb(0x2c5fa0)) {
                f.plain(false, [a - 1.2, b - 1.4, 0.0], [0.9, 0.9], 2.4, 0xd8d2c4);
                f.plain(true, [a - 1.2, b - 1.4, 2.4], [1.2, 1.2], 0.15, 0x2c5fa0);
            }
            f.plain(true, [a - 0.5, -b + 1.0, 0.0], [0.08, 0.08], 3.2, 0x7a8088);
            f.plain(true, [a - 0.5, -b + 1.0, 2.6], [0.06, 0.6], 1.1, 0x2c5fa0);
        }
        Park => {
            slab(&mut f, GARDEN, 0x4e6e32, 0xcdb58c);
            // A fountain, statue or bandstand in the middle.
            let middle = r.below(3);
            let detail = f.prop(middle < 2, ["yard_fountain", "yard_bandstand", "yard_statue"][middle], [0.0; 3], 0.0, Vec3::ONE, WHITE);
            match middle {
                _ if detail => full.push((0.0, 0.0, if middle == 2 { 1.9 } else { 3.6 })),
                0 => {
                    f.put(false, Shape::Drum, [0.0, 0.0, 0.0], [3.0, 3.0], 0.6, PLAIN, rgb(0xb8b0a4), rgb(0xb8b0a4));
                    f.put(true, Shape::Drum, [0.0, 0.0, 0.02], [2.6, 2.6], 0.62, POOL, rgb(0x4fa6bd), rgb(0x4fa6bd));
                    f.put(true, Shape::Drum, [0.0, 0.0, 0.6], [0.4, 0.4], 1.6, PLAIN, rgb(0xc9c2b4), rgb(0xc9c2b4));
                    f.put(true, Shape::Drum, [0.0, 0.0, 2.0], [1.1, 1.1], 0.2, PLAIN, rgb(0xc9c2b4), rgb(0xc9c2b4));
                }
                1 => {
                    for q in 0..6 {
                        let v = Vec2::from_angle(q as f32 * 1.047) * 2.9;
                        f.plain(true, [v.x, v.y, 0.4], [0.1, 0.1], 2.8, 0xe8e4da);
                    }
                    f.put(false, Shape::Drum, [0.0, 0.0, 0.0], [3.3, 3.3], 0.45, PLAIN, rgb(0xc4b59c), rgb(0xc4b59c));
                    f.put(false, Shape::Hip, [0.0, 0.0, 3.2], [3.4, 3.4], 1.6, TILES, rgb(0x8e4a35), rgb(0x8e4a35));
                }
                _ => {
                    f.plain(false, [0.0, 0.0, 0.0], [1.5, 1.5], 1.4, 0xa8a49c);
                    f.plain(false, [0.0, 0.0, 1.4], [0.35, 0.5], 2.4, 0x5f6a52);
                    f.plain(true, [0.0, 0.0, 3.8], [0.28, 0.28], 0.5, 0x5f6a52);
                }
            }
            for (sx, sy) in [(1.0f32, 1.0f32), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)] {
                let c = [0xd8456a, 0xe8b52f, 0x8a4fb0, 0xe86a2f][r.below(4)];
                if f.prop(false, "yard_flower_bed", [sx * 5.0, sy * 5.0, 0.0], sx * sy, Vec3::ONE, rgb(c)) {
                    full.push((sx * 5.0, sy * 5.0, 1.8));
                } else {
                    f.put(true, Shape::Box, [sx * 5.0, sy * 5.0, 0.0], [1.4, 1.4], 0.42, PLAIN, rgb(c), rgb(c));
                }
                if f.prop(false, "yard_bench", [sx * 2.0, sy * 8.0, 0.0], if sx > 0.0 { PI } else { 0.0 }, Vec3::ONE, WHITE) {
                    full.push((sx * 2.0, sy * 8.0, 0.8));
                    f.prop(false, "yard_lamp", [sx * 1.7, sy * 6.4, 0.0], 0.0, Vec3::ONE, WHITE);
                    if sx == sy {
                        f.prop(false, "litter_bin", [sx * 1.7, sy * 9.6, 0.0], 0.0, Vec3::ONE, WHITE);
                    }
                } else {
                    f.plain(true, [sx * 2.0, sy * 8.0, 0.4], [0.25, 0.9], 0.08, 0x8a6a48);
                    f.plain(true, [sx * 2.0, sy * 8.0, 0.0], [0.18, 0.7], 0.4, 0x5a5f64);
                }
                if a > 12.0 && b > 14.0 && q.chance(0.6) {
                    let (px, py) = (sx * a * q.range(0.55, 0.72), sy * b * q.range(0.6, 0.72));
                    if f.prop(false, "yard_picnic_table", [px, py, 0.0], q.range(0.0, 3.1), Vec3::ONE, WHITE) {
                        full.push((px, py, 1.4));
                    }
                }
                for _ in 0..3 {
                    let (px, py) = (sx * r.range(0.42, 0.92) * a, sy * r.range(0.42, 0.93) * b);
                    let kind = [1, 1, 0, 2][r.below(4)];
                    tree(px, py, kind, r);
                }
                for _ in 0..r.int(1, 3) {
                    let (px, py) = (sx * r.range(1.0, 7.0), sy * r.range(1.5, 14.0));
                    let d = any(r);
                    life(px, py, if r.chance(0.3) { Life::Child } else { Life::Stand }, d);
                }
            }
        }
        Plaza => {
            slab(&mut f, PLOT, 0xc9bda6, 0xc9bda6);
            for i in 0..3 {
                for j in 0..3 {
                    if r.chance(0.25) {
                        continue;
                    }
                    let (px, py) = ((i as f32 - 1.0) * a * 0.6, (j as f32 - 1.0) * b * 0.6);
                    let c = BRIGHT[r.below(7)];
                    umbrella(&mut f, px, py, c);
                    let set = f.prop(false, "yard_cafe_set", [px, py, 0.0], q.range(0.0, 6.28), Vec3::ONE, rgb(c));
                    if !set {
                        f.put(true, Shape::Drum, [px, py, 0.0], [0.6, 0.6], 0.75, PLAIN, rgb(0xe8e2d4), rgb(0xe8e2d4));
                    }
                    for _ in 0..r.int(0, 4) {
                        let d = any(r);
                        let far = if set { 1.55 } else { 1.1 };
                        life(px + d.x * far, py + d.y * far, Life::Stand, -(x * d.x + side * d.y));
                    }
                }
            }
            for s in [1.0f32, -1.0] {
                let c = BRIGHT[q.below(7)];
                if f.prop(false, "yard_planter", [a * 0.9 * s, 0.0, 0.0], 0.0, Vec3::ONE, rgb(c)) {
                    for t in [1.0f32, -1.0] {
                        f.prop(false, "yard_planter", [a * 0.9 * s, t * b * 0.58, 0.0], 0.0, Vec3::ONE, rgb(c));
                        f.prop(false, "yard_bench", [a * 0.9 * s, t * b * 0.29, 0.0], if s > 0.0 { PI } else { 0.0 }, Vec3::ONE, WHITE);
                        f.prop(false, "yard_lamp", [a * 0.9 * s, t * b * 0.76, 0.0], 0.0, Vec3::ONE, WHITE);
                    }
                } else {
                    f.plain(true, [a * 0.9 * s, 0.0, 0.0], [0.7, 0.7], 0.7, 0x9c9690);
                }
                f.prop(false, "litter_bin", [a * 0.9 * s, 1.6, 0.0], 0.0, Vec3::ONE, WHITE);
                tree(a * 0.9 * s, b * 0.9, 1, r);
                tree(a * 0.9 * s, -b * 0.9, 2, r);
            }
        }
        Playground => {
            slab(&mut f, PLOT, 0xd2b27a, 0xd2b27a);
            let c = BRIGHT[q.below(7)];
            let detail = f.prop(false, "yard_swing", [-4.4, -5.2, 0.0], 0.0, Vec3::ONE, rgb(c));
            if detail {
                border(&mut f, a, b, "yard_low_fence", 1.0, rgb(0x3f8f62), lie);
                for (name, px, py, turn, room) in [
                    ("yard_slide", 2.2, 5.6, 0.0, 1.6),
                    ("yard_climbing_frame", -4.6, 5.0, 0.4, 2.1),
                    ("yard_seesaw", 0.4, -5.2, PI * 0.5, 1.3),
                    ("yard_roundabout", 5.0, -5.6, 0.0, 1.6),
                    ("yard_sandpit", -5.0, 0.0, 0.0, 0.0),
                    ("yard_bench", 6.9, 3.0, PI, 0.7),
                    ("yard_bench", 6.9, -2.9, PI, 0.7),
                    ("litter_bin", 7.1, 1.7, 0.0, 0.4),
                    ("yard_lamp", 7.2, -1.7, 0.0, 0.4),
                ] {
                    if f.prop(false, name, [px, py, 0.0], turn, Vec3::ONE, rgb(BRIGHT[q.below(7)])) {
                        full.push((px, py, room));
                    }
                }
                full.push((-4.4, -5.2, 1.7));
            } else {
                fence(&mut f, a, b, 0x3f7f5a, 0.9);
            // Swings, a slide and a climbing frame.
            for s in [1.0f32, -1.0] {
                f.plain(true, [-a * 0.5, s * 2.4 - 3.0, 0.0], [0.7, 0.07], 2.3, 0xc8452f);
                f.plain(true, [-a * 0.5, s * 0.9 - 3.0, 0.45], [0.2, 0.3], 0.07, 0x33363a);
            }
            f.plain(true, [-a * 0.5, -3.0, 2.3], [0.08, 2.5], 0.1, 0xc8452f);
            f.plain(true, [a * 0.35, 3.4, 0.0], [0.8, 0.8], 1.9, 0x2c5fa0);
            f.put(true, Shape::Hip, [a * 0.35, 3.4, 3.1], [1.1, 1.1], 0.9, PLAIN, rgb(0xd9a32a), rgb(0xd9a32a));
            for k in 0..4 {
                f.plain(true, [a * 0.35, 1.9 - k as f32 * 0.75, 0.0], [0.4, 0.38], 1.5 - k as f32 * 0.4, 0xe0e4e4);
            }
            f.put(true, Shape::Drum, [a * 0.4, -4.5, 0.2], [1.5, 1.5], 0.12, PLAIN, rgb(0x7a3f82), rgb(0x7a3f82));
            }
            for _ in 0..r.int(3, 8) {
                let (px, py, d) = (r.range(-a, a) * 0.8, r.range(-b, b) * 0.8, any(r));
                life(px, py, if r.chance(0.75) { Life::Child } else { Life::Stand }, d);
            }
        }
        Pitch => {
            let dirt = level <= 1;
            slab(&mut f, PITCH, if dirt { 0x9a7450 } else { 0x4a6c30 }, 0xdcdcd2);
            for s in [1.0f32, -1.0] {
                if f.prop(false, if dirt { "yard_goal_wood" } else { "yard_goal" }, [0.0, s * b * 0.9, 0.0], -s * PI * 0.5, Vec3::ONE, WHITE) {
                    continue;
                }
                for q in [1.0f32, -1.0] {
                    f.plain(true, [q * 1.9, s * b * 0.9, 0.0], [0.06, 0.06], 2.1, 0xf2f2ee);
                }
                f.plain(true, [0.0, s * b * 0.9, 2.1], [1.95, 0.06], 0.1, 0xf2f2ee);
            }
            if !dirt && a > 12.0 {
                let c = BRIGHT[q.below(7)];
                for (sx, sy) in [(1.0f32, 1.0f32), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)] {
                    let p = vec2(sx * (a - 0.3), sy * b * 0.62);
                    f.prop(true, "yard_floodlight", [p.x, p.y, 0.0], (-p).to_angle(), Vec3::ONE, WHITE);
                }
                for sy in [1.0f32, -1.0] {
                    f.prop(false, "yard_small_stand", [-a + 0.4, sy * 3.6, 0.0], 0.0, Vec3::ONE, rgb(c));
                }
            }
            if r.chance(0.75) {
                for k in 0..14 {
                    life((k % 7) as f32 / 3.0 * a * 0.4 - a * 0.4, if k < 7 { b * 0.3 } else { -b * 0.3 }, Life::Player, x);
                }
                for _ in 0..r.int(4, 12) {
                    let (px, py) = (a * 0.97, r.range(-b, b) * 0.8);
                    life(px, py, Life::Stand, -x);
                }
            }
        }
        Chapel => {
            slab(&mut f, PLOT, 0xb09a78, 0xb09a78);
            let wall = rgb([0xeae4d6, 0xe0d2b4, 0xc98a62][r.below(3)]);
            let roof = rgb([0x8e4a35, 0x4f6f7a, 0x5d6a63][r.below(3)]);
            if f.prop(true, "yard_chapel", [0.0; 3], 0.0, Vec3::ONE, wall) {
                // A path to the door, with benches and flowers beside it.
                f.plain(false, [a - 1.0, 0.0, 0.0], [1.0, 1.4], 0.03, 0xc9bda6);
                for s in [1.0f32, -1.0] {
                    f.prop(false, "yard_bench", [a - 1.6, s * 4.6, 0.0], 0.0, Vec3::ONE, WHITE);
                    f.prop(false, "yard_flower_bed", [a - 2.0, s * 6.9, 0.0], 0.0, vec3(0.8, 0.8, 0.9), rgb([0xd8456a, 0xe8b52f, 0x8a4fb0][q.below(3)]));
                }
            } else {
                f.put(false, Shape::Box, [-2.0, 0.0, 0.0], [8.5, 4.6], 5.2, 1, wall, roof);
                f.put(false, Shape::Gable, [-2.0, 0.0, 5.2], [9.0, 5.0], 3.6, TILES, roof, wall);
                f.put(false, Shape::Box, [8.0, 0.0, 0.0], [1.9, 1.9], 9.5, PLAIN, wall, wall);
                f.put(false, Shape::Hip, [8.0, 0.0, 9.5], [2.1, 2.1], 4.2, TILES, roof, wall);
                f.plain(true, [8.0, 0.0, 13.4], [0.1, 0.1], 1.8, 0xf2f2ee);
                f.plain(true, [8.0, 0.0, 14.3], [0.1, 0.55], 0.2, 0xf2f2ee);
            }
            tree(a * 0.7, b * 0.85, 1, r);
            tree(-a * 0.8, -b * 0.85, 1, r);
            for _ in 0..r.int(2, 7) {
                let (py, d) = (r.range(-5.0, 5.0), any(r));
                life(a * 0.92, py, Life::Stand, d);
            }
        }
        Plots => {
            slab(&mut f, CROPS, 0x6a4a34, 0x3a5422);
            if !border(&mut f, a, b, "yard_fence", 0.85, WHITE, lie) {
                fence(&mut f, a, b, 0x8a6a48, 0.8);
            }
            if f.prop(false, "yard_shed", [-a * 0.8, b * 0.8, lie(-a * 0.8, b * 0.8)], 0.0, Vec3::ONE, rgb(BRIGHT[q.below(7)])) {
                full.push((-a * 0.8, b * 0.8, 1.7));
                let (px, py) = (a * q.range(0.1, 0.5), b * q.range(-0.4, 0.3));
                f.prop(false, "yard_scarecrow", [px, py, lie(px, py)], q.range(-0.8, 0.8), Vec3::ONE, rgb(BRIGHT[q.below(7)]));
            } else {
                f.put(true, Shape::Box, [-a * 0.8, b * 0.8, 0.0], [1.2, 1.3], 2.0, SHEET, rgb(0x8a8f92), rgb(0x8a8f92));
            }
            // A bed of each kind: greens, maize, beans.
            let (n, m) = (rows(a - 0.6), ((b * 2.0 - 1.4) / 3.0) as i32);
            for i in 0..if open { n } else { 0 } {
                let px = (i as f32 - (n - 1) as f32 * 0.5) * ROWS;
                beds(&mut f, px, -b + 1.0 + q.range(0.0, 0.8), if px > -a + 5.2 { b - 1.0 - q.range(0.0, 0.8) } else { b - 5.0 }, rgb(0x587a2e), lie);
            }
            for j in 0..m {
                let name = ["yard_crop", "yard_maize", "yard_crop", "yard_sunflower"][q.weighted(&[3.0, 2.0, 2.0, 0.6])];
                let c = rgb([0x4f7a2c, 0x5f8a34, 0x6f8f3a, 0x3f6a34][q.below(4)]);
                for i in 0..n {
                    let (px, py) = ((i as f32 - (n - 1) as f32 * 0.5) * ROWS, (j as f32 - (m - 1) as f32 * 0.5) * 3.0);
                    if px > -a + 5.2 || py < b - 5.5 {
                        // Beds with trodden earth between them.
                        let (px, py) = (px + q.range(-0.2, 0.2), py + q.range(-0.15, 0.15));
                        let z = lie(px, py) + 0.1;
                        crop(&mut f, name, px, py, z, 0.4, c);
                    }
                }
            }
            for _ in 0..r.int(1, 4) {
                let (px, py, d) = (r.range(-a, a) * 0.8, r.range(-b, b) * 0.8, any(r));
                life(px, py, Life::Stand, d);
            }
        }
        Stalls => {
            slab(&mut f, PLOT, 0xb08e66, 0xb08e66);
            for i in 0..3 {
                for j in 0..4 {
                    let (px, py) = ((i as f32 - 1.0) * a * 0.64, (j as f32 - 1.5) * b * 0.5);
                    if r.chance(0.2) {
                        if q.chance(0.7) {
                            f.prop(false, "yard_handcart", [px, py, 0.0], q.range(0.0, 6.28), Vec3::ONE, rgb(BRIGHT[q.below(7)]));
                        }
                        continue;
                    }
                    let c = BRIGHT[r.below(7)];
                    let shade = r.chance(0.5);
                    let name = if shade { "yard_stall_mat" } else { ["yard_stall", "yard_stall_cloth", "yard_stall_pots"][q.weighted(&[2.0, 1.0, 1.0])] };
                    let detail = f.prop(!shade, name, [px, py, 0.0], 0.0, Vec3::ONE, rgb(c));
                    if shade {
                        umbrella(&mut f, px - if detail { 0.3 } else { 0.0 }, py, c);
                    } else if !detail {
                        f.put(false, Shape::Gable, [px, py, 2.2], [1.5, 1.8], 0.7, SHEET, rgb(c), rgb(c));
                    }
                    // Tomatoes, mangoes, greens.
                    let fruit = [0xd8402a, 0xe8a52f, 0x5f9a3a, 0xe8d04a][r.below(4)];
                    if !detail {
                        f.plain(true, [px, py, 0.0], [0.6, 1.3], 0.8, 0x8a6a48);
                        f.plain(true, [px, py, 0.8], [0.5, 1.1], 0.18, fruit);
                    }
                    for _ in 0..r.int(1, 3) {
                        let (mut dx, dy) = (r.range(1.0, 1.5) * if r.chance(0.5) { 1.0 } else { -1.0 }, r.range(-1.2, 1.2));
                        if detail {
                            // Buyers in front of the goods, sellers behind them.
                            dx += if dx > 0.0 { if shade { 0.3 } else { 1.0 } } else if shade { 0.0 } else { 0.8 };
                        }
                        life(px + dx, py + dy, Life::Stand, x * if dx > 0.4 { -1.0 } else { 1.0 });
                    }
                }
            }
        }
        Pool => {
            slab(&mut f, PLOT, 0xcfc4ae, 0xcfc4ae);
            let c = BRIGHT[r.below(7)];
            if !f.prop(false, "yard_pool", [-0.6, 0.6, 0.0], 0.0, Vec3::ONE, rgb(c)) {
                f.put(false, Shape::Box, [0.0, 0.0, 0.0], [3.0, 4.6], 0.05, POOL, rgb(0x3fa3bf), rgb(0x3fa3bf));
            }
            let sets = [-1.6f32, 2.8].iter().all(|y| f.prop(false, "yard_pool_set", [4.6, *y, 0.0], PI, Vec3::ONE, rgb(c)));
            if !sets {
                for k in 0..3 {
                    f.plain(true, [4.6, -3.0 + k as f32 * 3.0, 0.0], [0.95, 0.35], 0.35, 0xf0ece0);
                }
            }
            umbrella(&mut f, if sets { 5.3 } else { 4.6 }, if sets { 0.6 } else { -1.5 }, c);
            wall(&mut f, a, b, 0xd6c9b0, 1.7);
            tree(-a * 0.8, b * 0.8, 2, r);
            tree(-a * 0.8, -b * 0.8, 2, r);
        }
        Containers => {
            slab(&mut f, PLOT, 0x8f8a82, 0x8f8a82);
            for i in 0..3 {
                for j in 0..5 {
                    let n = r.int(0, 4);
                    let (px, py) = ((i as f32 - 1.0) * 7.0, (j as f32 - 2.0) * 3.4 + (i % 2) as f32 * 0.5);
                    if n == 0 {
                        // Something small in the gaps.
                        let name = ["yard_forklift", "yard_pallets", ""][q.below(3)];
                        f.prop(false, name, [px + q.range(-1.5, 1.5), py, 0.0], if name == "yard_pallets" { PI * 0.5 } else { q.below(2) as f32 * PI }, Vec3::ONE, rgb(0xd9a32a));
                    }
                    for k in 0..n {
                        let c = rgb([0xb0452f, 0x2f6a9a, 0x3f8a5a, 0xc08a2f, 0x7a7a7a, 0x9a3f5a, 0x1f6f7f, 0xd8d4c8][r.below(8)]);
                        if f.prop(true, "yard_container", [px + q.range(-0.06, 0.06), py + q.range(-0.05, 0.05), k as f32 * 2.56], q.below(2) as f32 * PI, Vec3::ONE, c) {
                            continue;
                        }
                        f.put(false, Shape::Box, [px, py, k as f32 * 2.6], [3.05, 1.22], 2.55, SHEET, c, c);
                    }
                }
            }
            // The gantry that moves them.
            let c = rgb(0xe0a21f);
            if !f.prop(true, "yard_gantry", [0.0, 7.8, 0.0], q.below(2) as f32 * PI, Vec3::ONE, WHITE) {
                for s in [1.0f32, -1.0] {
                    f.put(false, Shape::Box, [s * 10.8, 7.8, 0.0], [0.4, 0.5], 13.0, SHEET, c, c);
                }
                f.put(false, Shape::Box, [0.0, 7.8, 13.0], [11.4, 0.7], 1.1, SHEET, c, c);
            }
        }
        Tanks => {
            slab(&mut f, PLOT, 0x9a948a, 0x9a948a);
            wall(&mut f, a, b, 0xb0a89c, 1.0);
            for (px, py) in [(-4.2, -7.0), (-4.2, 7.0), (4.6, -7.0), (4.6, 7.0), (0.0, 0.0)] {
                if r.chance(0.18) {
                    continue;
                }
                let c = rgb([0xdadcd8, 0xc4c8c4, 0xb8a890][r.below(3)]);
                let (w, h) = (r.range(2.6, 4.0), r.range(5.0, 10.0));
                if f.prop(true, "yard_tank", [px, py, 0.0], q.below(4) as f32 * PI * 0.5, vec3(w / 3.0, w / 3.0, h / 7.0), c) {
                    continue;
                }
                f.put(false, Shape::Drum, [px, py, 0.0], [w, w], h, PLAIN, c, c);
                f.plain(true, [px + w, py, 0.0], [0.12, 0.35], h + 0.9, 0x7a8088);
            }
            f.plain(true, [0.0, 0.0, 0.5], [0.18, b * 0.8], 0.3, 0xc8b02f);
        }
        LorryPark => {
            slab(&mut f, LOTS, 0x77736c, 0xc9c2b0);
            for k in 0..8 {
                let py = -b + 3.0 + k as f32 * 4.6;
                if py < b - 2.0 && a > 10.0 && r.chance(0.62) {
                    life(1.0, py, Life::Truck, if r.chance(0.8) { x } else { -x });
                }
            }
            if f.prop(false, "yard_hut", [-a + 2.2, b - 3.0, 0.0], 0.0, Vec3::ONE, rgb(BRIGHT[q.below(7)])) {
                f.prop(false, "yard_pallets", [-a + 1.6, b - 7.6, 0.0], 0.0, Vec3::ONE, WHITE);
                f.prop(true, "yard_floodlight", [-a + 0.6, 0.0, 0.0], 0.0, vec3(1.0, 1.0, 0.8), WHITE);
            } else {
                f.plain(false, [-a + 2.2, b - 3.0, 0.0], [1.8, 2.4], 3.0, 0xd0c8b4);
            }
            for _ in 0..r.int(1, 4) {
                let (py, d) = (r.range(-b, b) * 0.8, any(r));
                life(a * 0.8, py, Life::Stand, d);
            }
        }
        Heaps => {
            slab(&mut f, PLOT, 0x9a8a70, 0x9a8a70);
            // An excavator takes the place of one of the middle heaps.
            let dig = if q.chance(0.6) { q.below(2) } else { 9 };
            for i in 0..2 {
                for j in 0..3 {
                    let c = rgb([0xc8a86a, 0x8a8a88, 0x6a4a3a, 0xb0683a, 0x4a4a4c][r.below(5)]);
                    let s = r.range(2.2, 3.8);
                    let (px, py) = ((i as f32 - 0.5) * 9.6, (j as f32 - 1.0) * 8.6);
                    if (i, j) == (dig, 1) && f.prop(false, "yard_excavator", [px, py - 0.4, 0.0], PI * 0.5, Vec3::ONE, WHITE) {
                        continue;
                    }
                    if f.prop(false, "yard_heap", [px, py, 0.0], q.range(0.0, 6.28), vec3(s / 3.0, s / 3.0, s / 3.0), c) {
                        continue;
                    }
                    f.put(false, Shape::Hip, [(i as f32 - 0.5) * 9.6, (j as f32 - 1.0) * 8.6, 0.0], [s, s * 1.05], s * 0.75, THATCH, c, c);
                }
            }
            for k in 0..3 {
                let (px, py, h) = (r.range(-a, a) * 0.8, r.range(-b, b) * 0.85, r.range(0.6, 1.6));
                let (sx, sy) = ([1.0, -1.0, 1.0][k], [1.0, 1.0, -1.0][k]);
                if !f.prop(false, "yard_pallets", [sx * (a - 1.4), sy * 4.3, 0.0], q.range(-0.2, 0.2), Vec3::ONE, WHITE) {
                    f.plain(true, [px, py, 0.0], [0.6, 0.6], h, 0xb08a58);
                }
            }
        }
        Substation => {
            slab(&mut f, PLOT, 0xa8a298, 0xa8a298);
            if !border(&mut f, a, b, "yard_mesh_fence", 1.0, WHITE, lie) {
                fence(&mut f, a, b, 0x8a9094, 2.0);
            }
            for i in 0..2 {
                for j in 0..3 {
                    let (px, py) = ((i as f32 - 0.5) * 7.0, (j as f32 - 1.0) * 6.0);
                    if f.prop(false, "yard_transformer", [px, py, 0.0], if i == 0 { PI } else { 0.0 }, Vec3::ONE, WHITE) {
                        continue;
                    }
                    f.plain(false, [px, py, 0.0], [1.2, 1.5], 2.6, 0x7d8a86);
                    for q in 0..3 {
                        f.put(true, Shape::Drum, [px, py - 0.9 + q as f32 * 0.9, 2.6], [0.16, 0.16], 1.2, PLAIN, rgb(0x6a4030), rgb(0x6a4030));
                    }
                }
            }
            if !f.prop(true, "yard_pylon", [0.0; 3], 0.0, Vec3::ONE, WHITE) {
                for s in [1.0f32, -1.0] {
                    f.plain(false, [0.0, s * b * 0.8, 0.0], [0.25, 0.25], 9.0, 0x9aa0a4);
                }
                f.plain(false, [0.0, 0.0, 8.6], [0.15, b * 0.84], 0.3, 0x9aa0a4);
            }
        }
        Farm => {
            slab(&mut f, PLOT, 0xa88a5e, 0xa88a5e);
            let wall = rgb([0xe0d2b4, 0xd8b38c, 0xeae4d6][r.below(3)]);
            if !f.prop(true, "yard_farmhouse", [6.0, -10.0, 0.0], 0.0, Vec3::ONE, wall) {
                f.put(false, Shape::Box, [6.0, -10.0, 0.0], [4.5, 7.0], 3.2, 1, wall, rgb(0x8e4a35));
                f.put(false, Shape::Hip, [6.0, -10.0, 3.2], [5.4, 7.9], 2.6, TILES, rgb(0x8e4a35), wall);
            }
            let paint = [0xa8503a, 0x8f4a34, 0x5f7f86, 0x9a8a70][q.weighted(&[3.0, 2.0, 1.0, 1.0])];
            if !f.prop(true, "yard_barn", [-9.0, -9.0, 0.0], 0.0, Vec3::ONE, rgb(paint)) {
                f.put(false, Shape::Box, [-9.0, -9.0, 0.0], [5.0, 8.0], 4.6, 6, rgb(0xa8503a), rgb(0xe8e2d4));
                f.put(false, Shape::Gable, [-9.0, -9.0, 4.6], [5.4, 8.4], 2.8, SHEET, rgb(0x8f9498), wall);
            }
            // Between the barn and the kraal.
            for (name, px, py, turn) in [("yard_tractor", -1.0, -5.0, q.range(-0.5, 0.5)), ("yard_hay", -13.5, 9.5, 0.0), ("yard_windpump", -4.5, 14.0, q.range(-0.6, 0.6))] {
                if f.prop(false, name, [px, py, 0.0], turn, Vec3::ONE, rgb([0xb8402c, 0x2f6a9a, 0x3f7f4a][q.below(3)])) {
                    full.push((px, py, 2.2));
                }
            }
            for k in 0..r.int(1, 4) {
                if f.prop(true, "yard_grain_store", [-12.0 + k as f32 * 4.6, 3.6, 0.0], PI, Vec3::ONE, WHITE) {
                    continue;
                }
                f.put(false, Shape::Drum, [-12.0 + k as f32 * 4.6, 3.6, 0.0], [1.9, 1.9], 8.0, SHEET, rgb(0xc9ccce), rgb(0xc9ccce));
                f.put(false, Shape::Hip, [-12.0 + k as f32 * 4.6, 3.6, 8.0], [1.95, 1.95], 1.3, SHEET, rgb(0xb0b4b6), rgb(0xb0b4b6));
            }
            // The kraal.
            let c = rgb(0x7a5a3a);
            let pen = [vec2(1.0, 3.0), vec2(17.0, 3.0), vec2(17.0, 12.0), vec2(1.0, 12.0), vec2(1.0, 3.0)];
            let fenced = pen.windows(2).all(|w| row(&mut f, "yard_fence", w[0], w[1], 1.0, WHITE, lie));
            for (px, py, hx, hy) in [(9.0, 12.0, 8.0, 0.07), (9.0, 3.0, 8.0, 0.07), (1.0, 7.5, 0.07, 4.5), (17.0, 7.5, 0.07, 4.5)] {
                for h in [0.45, 0.95] {
                    if !fenced {
                        f.put(true, Shape::Box, [px, py, h], [hx, hy], 0.12, PLAIN, c, c);
                    }
                }
            }
            for _ in 0..r.int(4, 10) {
                let (px, py, d) = (r.range(2.5, 15.5), r.range(4.2, 10.8), any(r));
                life(px, py, Life::Cow, d);
            }
            for _ in 0..r.int(1, 4) {
                let (px, py, d) = (r.range(-2.0, 12.0), r.range(-2.0, 1.5), any(r));
                life(px, py, Life::Stand, d);
            }
            tree(14.0, -18.0, 1, r);
            tree(-15.0, 16.0, 0, r);
        }
        Field => {
            let sort = r.below(4);
            let (soil, green) = [(0x6a4a34, 0x587a2e), (0x7a5a3a, 0xb0923a), (0x5f4632, 0x44702c), (0x74543a, 0x7f9040)][sort];
            slab(&mut f, CROPS, soil, green);
            let n = rows(a);
            // Ripe maize is the colour of straw, and sunflowers have greener leaves than the field as a whole.
            let leaf = [green, 0x9c8a5c, green, 0x56702e][sort];
            // The rows are not all of one length, as the field follows its neighbours, a path or a stream.
            let ends = [q.range(0.0, 0.1), q.range(0.0, 0.1), q.range(-0.25, 0.25), q.range(-0.25, 0.25)];
            for i in 0..if open { n } else { 0 } {
                let px = (i as f32 - (n - 1) as f32 * 0.5) * ROWS;
                let t = (i as f32 + 0.5) / n as f32 * 2.0 - 1.0;
                let mut end = |s: usize| b * (1.0 - (ends[s] + ends[s + 2] * t + 0.16 * t.powi(4) + q.range(0.0, 0.06)).clamp(0.0, 0.42));
                let (from, to) = (-end(0), end(1));
                beds(&mut f, px, from, to, rgb(leaf), lie);
                let n = ((to - from) / 6.0).round();
                for k in 0..n as i32 {
                    let py = from + (to - from) * (k as f32 + 0.5) / n;
                    crop(&mut f, ["yard_maize", "yard_maize", "yard_crop", "yard_sunflower"][sort], px, py, lie(px, py) + 0.1, (to - from) / n / 6.0, rgb(leaf));
                }
                // Rough grass where the tractor turns.
                for (py, s) in [(from - 1.4, -1.0), (to + 1.4, 1.0)] {
                    if q.chance(0.55) {
                        f.prop(false, "yard_verge", [px, py + s * q.range(0.0, 0.6), lie(px, py)], PI * 0.5 + q.range(-0.2, 0.2), vec3(1.0, 1.0, q.range(0.8, 1.4)), paint(turf));
                    }
                }
            }
            for s in [1.0f32, -1.0] {
                for k in 0..if open && q.chance(0.7) { (b / 3.0) as i32 } else { 0 } {
                    let (px, py) = (s * (n as f32 * ROWS * 0.5 + 1.3), -b * 0.85 + k as f32 * 6.0);
                    if py < b * 0.9 && q.chance(0.7) {
                        f.prop(false, "yard_verge", [px, py, lie(px, py)], if s > 0.0 { 0.0 } else { PI } + q.range(-0.12, 0.12), vec3(1.0, 1.0, q.range(0.8, 1.6)), paint(turf));
                    }
                }
            }
            if r.chance(0.3) {
                // A sprinkler boom on wheels.
                let n = (b * 0.19).round().max(1.0);
                let long = b * 1.9 / n;
                if !(0..n as i32).all(|k| f.prop(false, "yard_pivot", [0.0, (k as f32 - (n - 1.0) * 0.5) * long, lie(0.0, (k as f32 - (n - 1.0) * 0.5) * long)], 0.0, vec3(1.0, long / 10.0, 1.0), WHITE)) {
                    f.plain(false, [0.0, 0.0, 2.6], [0.12, b * 0.95], 0.18, 0xc4c8ca);
                    for k in 0..4 {
                        f.plain(true, [0.0, (k as f32 - 1.5) * b * 0.6, 0.0], [0.5, 0.08], 2.6, 0xc4c8ca);
                    }
                }
            }
            for _ in 0..r.int(0, 4) {
                let (px, py, d) = (r.range(-a, a) * 0.8, r.range(-b, b) * 0.8, any(r));
                life(px, py, Life::Stand, d);
            }
        }
        Solar => {
            slab(&mut f, PLOT, 0x9a8f66, 0x9a8f66);
            if !border(&mut f, a, b, "yard_mesh_fence", 0.8, WHITE, lie) {
                fence(&mut f, a, b, 0x8a9094, 1.6);
            }
            for i in 0..6 {
                let px = -a + 3.0 + i as f32 * 5.6;
                let n = ((b * 1.8) / 5.0) as i32;
                if (0..n).all(|k| px > a - 1.6 || f.prop(false, "yard_solar_panel", [px, (k as f32 - (n - 1) as f32 * 0.5) * 5.0, lie(px, (k as f32 - (n - 1) as f32 * 0.5) * 5.0)], 0.0, Vec3::ONE, WHITE)) {
                    continue;
                }
                f.put(false, Shape::Box, [px, 0.0, 1.1], [1.4, b * 0.9], 0.12, COURT, rgb(0x1a2c4a), rgb(0x3c5878));
                f.plain(true, [px, 0.0, 0.0], [0.1, b * 0.85], 1.1, 0x9aa0a4);
            }
        }
        WaterTower => {
            slab(&mut f, PLOT, 0xb09a78, 0xb09a78);
            let c = [0x3f7f5a, 0x4a7f9a, 0xc9ccc4, 0x8a5a44][q.weighted(&[3.0, 2.0, 2.0, 1.0])];
            if !f.prop(true, "yard_water_tower", [0.0; 3], 0.0, Vec3::ONE, rgb(c)) {
                for (px, py) in [(1.5, 1.5), (1.5, -1.5), (-1.5, 1.5), (-1.5, -1.5)] {
                    f.plain(false, [px, py, 0.0], [0.13, 0.13], 7.0, 0x8a9094);
                }
                f.put(false, Shape::Drum, [0.0, 0.0, 7.0], [2.3, 2.3], 2.8, PLAIN, rgb(0x3f7f5a), rgb(0x3f7f5a));
                f.plain(true, [2.8, 0.0, 0.0], [0.3, 0.8], 0.9, 0x9c9690);
            }
            for _ in 0..r.int(2, 6) {
                let py = r.range(-2.5, 2.5);
                life(3.8, py, Life::Stand, -x);
            }
        }
        Mast => {
            slab(&mut f, PLOT, 0xa8a298, 0xa8a298);
            if !border(&mut f, a, b, "yard_mesh_fence", 0.9, WHITE, lie) {
                fence(&mut f, a, b, 0x8a9094, 1.8);
            }
            if !f.prop(true, "yard_mast", [0.0; 3], 0.0, Vec3::ONE, WHITE) {
                for k in 0..6 {
                    f.plain(false, [0.0, 0.0, k as f32 * 6.0], [0.55 - k as f32 * 0.07, 0.55 - k as f32 * 0.07], 6.0, if k % 2 == 0 { 0xc8322b } else { 0xf0ece4 });
                }
                f.put(true, Shape::Drum, [0.7, 0.0, 27.0], [0.9, 0.9], 0.7, PLAIN, rgb(0xe4e6e6), rgb(0xe4e6e6));
            }
        }
        Fuel => {
            slab(&mut f, PLOT, 0x7f7c76, 0x7f7c76);
            let c = BRIGHT[r.below(7)];
            let roof = f.prop(true, "yard_fuel_canopy", [2.6, 0.0, 0.0], 0.0, Vec3::ONE, rgb(c));
            if !roof {
                f.put(false, Shape::Box, [2.6, 0.0, 4.8], [4.6, 8.0], 0.9, PLAIN, rgb(c), rgb(c));
                f.plain(false, [2.6, 0.0, 4.75], [4.65, 8.05], 0.3, 0xf0ece4);
            }
            for s in [1.0f32, -1.0] {
                if !roof {
                    f.plain(false, [2.6, s * 5.0, 0.0], [0.25, 0.25], 4.8, 0xd8d8d4);
                }
                if !f.prop(false, "yard_pumps", [2.6, s * 4.0, 0.0], 0.0, Vec3::ONE, rgb(c)) {
                    for q in [1.8f32, 5.0] {
                        f.plain(true, [2.6, s * q, 0.0], [0.4, 0.55], 1.7, c);
                    }
                }
                bays.push((world(5.0, s * 4.0, 0.02), side));
                bays.push((world(0.2, s * 4.0, 0.02), side));
            }
            if !f.prop(true, "yard_fuel_shop", [-7.0, 0.0, 0.0], 0.0, Vec3::ONE, rgb(c)) {
                f.put(false, Shape::Box, [-7.0, 0.0, 0.0], [2.8, 9.0], 3.8, 3, rgb(0xe8e2d4), rgb(c));
            }
            // The sign stands across the road, so that drivers see it.
            if !f.prop(false, "yard_price_sign", [a - 1.0, b - 1.5, 0.0], PI * 0.5, Vec3::ONE, rgb(c)) {
                f.plain(false, [a - 1.0, b - 1.5, 0.0], [0.2, 0.9], 6.5, 0xd8d8d4);
                f.plain(false, [a - 1.0, b - 1.5, 4.4], [0.25, 1.3], 2.4, c);
            }
            for _ in 0..r.int(1, 4) {
                let (py, d) = (r.range(-7.0, 7.0), any(r));
                life(-3.4, py, Life::Stand, d);
            }
        }
        Courts => {
            slab(&mut f, COURT, 0x3f7f8a, 0xf2f2ee);
            if !border(&mut f, a, b, "yard_mesh_fence", 1.3, WHITE, lie) {
                fence(&mut f, a, b, 0x5f7a6a, 2.6);
            }
            let ball = q.below(3);
            for s in [1.0f32, -1.0] {
                // Tennis on both courts, or basketball on one of them.
                let detail = if ball == 0 && s > 0.0 {
                    let c = BRIGHT[q.below(7)];
                    [1.0f32, -1.0].iter().all(|t| f.prop(false, "yard_hoop", [0.0, s * b * 0.5 + t * b * 0.38, 0.0], -t * PI * 0.5, Vec3::ONE, rgb(c)))
                } else {
                    f.prop(false, "yard_net", [0.0, s * b * 0.5, 0.0], PI * 0.5, Vec3::ONE, WHITE)
                };
                if !detail {
                    f.plain(true, [0.0, s * b * 0.5, 0.0], [a * 0.7, 0.04], 1.0, 0xe8e8e2);
                }
                for q in [1.0f32, -1.0] {
                    let px = r.range(-3.0, 3.0);
                    life(px, s * b * 0.5 + q * 5.5, Life::Stand, side * -q);
                }
            }
        }
        Site => {
            slab(&mut f, PLOT, 0xb09a78, 0xb09a78);
            // A billboard on legs.
            let c = BRIGHT[r.below(7)];
            if !f.prop(true, ["yard_billboard", "yard_billboard_fruit"][q.below(2)], [a * 0.5, 0.0, 0.0], 0.0, Vec3::ONE, rgb(c)) {
                for s in [1.0f32, -1.0] {
                    f.plain(false, [a * 0.5, s * 2.6, 0.0], [0.15, 0.15], 4.0, 0x6a7076);
                }
                f.plain(false, [a * 0.5, 0.0, 4.0], [0.2, 4.4], 3.4, 0xf0ece0);
                f.plain(false, [a * 0.5 + 0.12, -1.6, 4.4], [0.14, 2.4], 2.6, c);
                f.plain(true, [a * 0.5 + 0.12, 2.5, 5.6], [0.14, 1.3], 0.5, 0x3d3f45);
                f.plain(true, [a * 0.5 + 0.12, 2.5, 4.7], [0.14, 1.3], 0.3, 0x3d3f45);
            }
            tree(-a * 0.6, b * 0.6, 1, r);
        }
    }
    // People keep off what stands there now.
    for s in spots.iter_mut().filter(|s| matches!(s.life, Life::Stand | Life::Child)) {
        let d = s.pos.truncate() - o;
        let mut p = vec2(d.dot(x), d.dot(side));
        for (px, py, room) in &full {
            let away = p - vec2(*px, *py);
            if away.length() < room + 0.3 {
                p = vec2(*px, *py) + away.normalize_or(Vec2::X) * (room + 0.3);
                s.pos = (o + x * p.x + side * p.y).extend(s.pos.z);
            }
        }
    }
}
fn umbrella(f: &mut Frame, x: f32, y: f32, c: u32) {
    if f.prop(false, "yard_umbrella", [x, y, 0.0], 0.0, Vec3::ONE, rgb(c)) {
        return;
    }
    f.plain(true, [x, y, 0.0], [0.05, 0.05], 2.2, 0xd8d2c4);
    f.put(false, Shape::Hip, [x, y, 2.1], [1.5, 1.5], 0.65, SHEET, rgb(c), rgb(c));
}
/// Depth of a patch of crops: four rows.
const ROWS: f32 = 5.71;
/// How many patches of crops fit in a plot of this half-depth.
fn rows(a: f32) -> i32 {
    (a * 2.0 / ROWS) as i32
}
/// A flat prop laid along the slope of the land; `tilt` lifts the end it points to.
fn laid(f: &mut Frame, always: bool, name: &str, at: Vec3, turn: f32, tilt: f32, c: [u8; 4]) {
    if let Some(prop) = assets::prop(name) {
        let pos = f.o + (f.x * at.x + lwr_core::geom::left_of(f.x) * at.y).extend(at.z);
        let dir = f.x.rotate(Vec2::from_angle(turn));
        f.out.props.push(Placed { prop, always, inst: Inst { pos: pos.to_array(), scale: 1.0, dir: dir.to_array(), pitch: tilt, flags: 0, col: c } });
    }
}
/// Tilled soil for four rows along y, in lengths that follow the land.
fn beds(f: &mut Frame, x: f32, from: f32, to: f32, c: [u8; 4], lie: impl Fn(f32, f32) -> f32) {
    let n = ((to - from) / 12.0).ceil().max(2.0);
    for k in 0..n as i32 {
        let y = from + 6.0 + (to - from - 12.0) * k as f32 / (n - 1.0);
        let (a, b) = (lie(x, y - 6.0), lie(x, y + 6.0));
        laid(f, true, "yard_bed", vec3(x, y, (a + b) * 0.5 + 0.05), PI * 0.5, ((b - a) / 12.0).atan(), c);
    }
}
/// Four rows of plants along y.
fn crop(f: &mut Frame, name: &str, x: f32, y: f32, z: f32, long: f32, c: [u8; 4]) {
    f.prop(false, name, [x, y, z], 0.0, vec3(1.0, long, 1.0), c);
}
/// A row of 3 m pieces of fence from one place to another, squeezed a little to fit.
fn row(f: &mut Frame, name: &str, from: Vec2, to: Vec2, h: f32, c: [u8; 4], lie: impl Fn(f32, f32) -> f32) -> bool {
    let d = to - from;
    let n = (d.length() / 3.0).round().max(1.0);
    (0..n as i32).all(|k| {
        let p = from + d * ((k as f32 + 0.5) / n);
        f.prop(false, name, [p.x, p.y, lie(p.x, p.y)], d.to_angle() - PI * 0.5, vec3(1.0, d.length() / n / 3.0, h), c)
    })
}
/// Fence round the plot, open at the front.
fn border(f: &mut Frame, a: f32, b: f32, name: &str, h: f32, c: [u8; 4], lie: impl Fn(f32, f32) -> f32) -> bool {
    let p = [vec2(a, b * 0.2), vec2(a, b), vec2(-a, b), vec2(-a, -b), vec2(a, -b), vec2(a, -b * 0.2)];
    p.windows(2).all(|w| row(f, name, w[0], w[1], h, c, &lie))
}
/// Posts and two rails round the plot, open at the front.
fn fence(f: &mut Frame, a: f32, b: f32, c: u32, h: f32) {
    for z in [h * 0.45, h] {
        f.plain(true, [-a, 0.0, z], [0.04, b], 0.07, c);
        for s in [1.0f32, -1.0] {
            f.plain(true, [0.0, s * b, z], [a, 0.04], 0.07, c);
            f.plain(true, [a, s * b * 0.6, z], [0.04, b * 0.4], 0.07, c);
        }
    }
    let n = (b / 2.5) as i32;
    for k in -n..=n {
        f.plain(true, [-a, k as f32 * b / n as f32, 0.0], [0.06, 0.06], h + 0.1, c);
    }
}
fn wall(f: &mut Frame, a: f32, b: f32, c: u32, h: f32) {
    f.plain(false, [-a, 0.0, 0.0], [0.12, b], h, c);
    for s in [1.0f32, -1.0] {
        f.plain(false, [0.0, s * b, 0.0], [a, 0.12], h, c);
        f.plain(false, [a, s * b * 0.6, 0.0], [0.12, b * 0.4], h, c);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn plots_kept_from_before_equal_plots_made_afresh() {
        let mut w = World::generate(5);
        let tune = Tuning::default();
        let g = LaneGraph::build(&w.net, &w.terrain, &tune);
        let mut kept = vec![];
        all(&w, &g, &Ground::new(&w, &g), &mut kept, &[]);
        let road = w.net.lib.ix("coll_2");
        let (a, b) = (vec2(-760.0, 2560.0), vec2(-560.0, 2600.0));
        let plan = lwr_world::edit::RoadPlan { road, a: lwr_world::edit::Anchor::Free(a), b: lwr_world::edit::Anchor::Free(b), bend: None, elev: (0.0, 0.0), structure: None };
        lwr_world::edit::build_road(&mut w.net, &w.terrain, &plan).unwrap();
        let g = LaneGraph::build(&w.net, &w.terrain, &tune);
        let land = Ground::new(&w, &g);
        let some = all(&w, &g, &land, &mut kept, &[Aabb::of([a, b]).grow(30.0)]);
        let fresh = all(&w, &g, &land, &mut vec![], &[]);
        assert_eq!(some.len(), fresh.len());
        assert!(some.iter().zip(&fresh).all(|(x, y)| x.at == y.at && x.obb.half == y.obb.half));
    }
}
