//! The whole map: terrain, areas, network and buildings; plus the infill generator (C9a).
use crate::area::{AreaMap, AreaSeed, CELL, CELLS, Cell};
use crate::graph::LaneGraph;
use crate::net::*;
use crate::roads::{RoadClass, RoadIx};
use crate::signals::{PlanStyle, plan_for};
use crate::template;
use crate::terrain::{HALF, Terrain, TerrainSpec};
use lwr_core::geom::{Obb, left_of, turn_angle};
use lwr_core::grid::{Aabb, Grid};
use lwr_core::slab::Key;
use lwr_core::*;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum SiteKind {
    Stadium,
    Hospital,
    University,
    School,
    Market,
    Depot,
    Factory,
    BusStation,
    FireStation,
    Offices,
    Lodge,
}
impl SiteKind {
    pub fn name(self) -> &'static str {
        ["Stadium", "Hospital", "University", "School", "Market", "Freight depot", "Factory", "Bus station", "Fire station", "Civic offices", "Lodge"][self as usize]
    }
    /// Frontage, depth, height, jobs, visitors a day.
    fn form(self) -> (f32, f32, f32, u16, u16) {
        match self {
            Self::Stadium => (74.0, 74.0, 22.0, 60, 40),
            Self::Hospital => (56.0, 40.0, 20.0, 500, 700),
            Self::University => (60.0, 44.0, 16.0, 350, 1400),
            Self::School => (46.0, 28.0, 8.0, 70, 650),
            Self::Market => (50.0, 40.0, 6.0, 180, 900),
            Self::Depot => (70.0, 46.0, 11.0, 220, 60),
            Self::Factory => (74.0, 56.0, 18.0, 700, 40),
            Self::BusStation => (54.0, 34.0, 7.0, 60, 900),
            Self::FireStation => (26.0, 20.0, 9.0, 40, 5),
            Self::Offices => (48.0, 34.0, 26.0, 600, 500),
            Self::Lodge => (44.0, 26.0, 9.0, 60, 220),
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Building {
    pub kind: AreaType,
    pub level: u8,
    /// Facade family, 0 to 7.
    pub style: u8,
    pub seed: u64,
    pub obb: Obb,
    pub ground: f32,
    pub height: f32,
    /// Access road and position along it (0 to 1).
    pub seg: SegId,
    pub t: f32,
    /// On the left of the access road.
    pub left: bool,
    pub homes: u16,
    pub jobs: u16,
    /// Shoppers, pupils, patients and guests on a normal day.
    pub visits: u16,
    pub cell: u32,
    pub site: Option<(SiteKind, String)>,
    /// Calendar time at which building work ends; 0 for the original city.
    pub ready: f64,
}

#[derive(Deserialize)]
struct MapFile {
    seed: u64,
    terrain: TerrainSpec,
    areas: Vec<AreaSeed>,
    interchanges: Vec<Ich>,
    roads: Vec<Sk>,
    sites: Vec<SiteAt>,
}
#[derive(Deserialize)]
struct Ich {
    id: String,
    template: String,
    at: [f32; 2],
    angle: f32,
}
#[derive(Deserialize)]
struct Sk {
    name: String,
    #[serde(rename = "type")]
    ty: String,
    pts: Vec<Pt>,
}
#[derive(Deserialize, Clone)]
#[serde(untagged)]
enum Pt {
    Lattice([i32; 2]),
    Ref(String),
}
#[derive(Deserialize)]
struct SiteAt {
    kind: SiteKind,
    name: String,
    at: [f32; 2],
}

#[derive(Clone, Debug)]
pub struct World {
    pub terrain: Terrain,
    pub areas: AreaMap,
    pub area_seeds: Vec<AreaSeed>,
    pub net: Network,
    pub buildings: Slab<BuildingId, Building>,
    pub grid: Grid<BuildingId>,
    pub gateways: Vec<NodeId>,
    pub road_names: BTreeMap<u32, String>,
    pub seed: u64,
}

/// The part of the world that is stored in a saved game; terrain is regenerated.
#[derive(Serialize, Deserialize)]
pub struct WorldSave {
    pub areas: AreaMap,
    pub net: Network,
    pub buildings: Slab<BuildingId, Building>,
    pub gateways: Vec<NodeId>,
    pub road_names: BTreeMap<u32, String>,
    pub seed: u64,
}

type V = (i32, i32);

fn map_file() -> MapFile {
    serde_json::from_str(include_str!("../data/map.json")).expect("map.json")
}

/// Lattice corner, bent by smooth noise so the city does not look ruled.
fn lattice(seed: u64, v: V) -> Vec2 {
    let p = vec2(v.0 as f32, v.1 as f32) * CELL;
    let w = |s: u64| 34.0 * rng::fbm(seed + s, p.x / 900.0, p.y / 900.0, 2);
    let edge = (1.0 - p.abs().max_element() / HALF).clamp(0.0, 0.2) * 5.0;
    p + vec2(w(11), w(12)) * edge
}

impl World {
    pub fn generate(seed: u64) -> Self {
        let m = map_file();
        // The land is authored; the game seed changes people, change and events.
        let terrain = Terrain::generate(&m.terrain, m.seed);
        let areas = AreaMap::generate(&m.areas, &terrain);
        let mut w = Self { terrain, areas, area_seeds: m.areas.clone(), net: Network::default(), buildings: Slab::new(), grid: Grid::new(60.0), gateways: vec![], road_names: BTreeMap::new(), seed };
        let tune = Tuning::default();
        let mut ports: BTreeMap<String, NodeId> = BTreeMap::new();
        for i in &m.interchanges {
            let t = template::find(&i.template).expect("map template");
            let p = template::Params { scale: 1.0, angle: i.angle.to_radians(), arms: 4, ..Default::default() };
            let placed = template::place(&mut w.net, &w.terrain, &tune, t, &p, Vec2::from(i.at), None).expect("map interchange");
            for s in placed.segs {
                w.net.edit_seg(s).owner = Owner::Skeleton;
            }
            for (k, n) in placed.ports.into_iter().enumerate() {
                ports.insert(format!("{}.{k}", i.id), n);
            }
        }
        let mut corners: BTreeMap<V, NodeId> = BTreeMap::new();
        for r in &m.roads {
            w.skeleton(r, &ports, &mut corners);
        }
        w.streets(&(0..CELLS * CELLS).collect(), &mut corners);
        w.signalise(&tune);
        for s in &m.sites {
            w.place_site(s.kind, &s.name, Vec2::from(s.at));
        }
        w.fill(&(0..CELLS * CELLS).collect(), 0.0);
        w
    }

    fn skeleton(&mut self, r: &Sk, ports: &BTreeMap<String, NodeId>, corners: &mut BTreeMap<V, NodeId>) {
        let road = self.net.lib.ix(&r.ty);
        let mut nodes: Vec<NodeId> = vec![];
        let mut last: Option<V> = None;
        for p in &r.pts {
            match p {
                Pt::Ref(s) if s.starts_with('@') => {
                    let v: Vec<f32> = s[1..].split(',').map(|x| x.parse().expect("map point")).collect();
                    let q = vec2(v[0], v[1]);
                    let n = self.net.add_node(q, 0.0);
                    if q.abs().max_element() > HALF - 1.0 {
                        self.gateways.push(n);
                    }
                    nodes.push(n);
                    last = None;
                }
                Pt::Ref(s) => {
                    nodes.push(ports[s]);
                    last = None;
                }
                Pt::Lattice([x, y]) => {
                    let to = (*x, *y);
                    let from = last.unwrap_or(to);
                    let d = (to.0 - from.0, to.1 - from.1);
                    let k = d.0.abs().max(d.1.abs());
                    for i in if last.is_some() { 1..=k } else { 0..=0 } {
                        let v = if k == 0 { to } else { (from.0 + d.0 * i / k, from.1 + d.1 * i / k) };
                        let pos = lattice(self.terrain.seed, v);
                        // Bridges need their ends on dry land, so corners in the river are skipped.
                        if self.wet(pos, 20.0) {
                            continue;
                        }
                        let net = &mut self.net;
                        nodes.push(*corners.entry(v).or_insert_with(|| net.add_node(pos, 0.0)));
                    }
                    last = Some(to);
                }
            }
        }
        let name = self.net.new_name();
        self.road_names.insert(name, r.name.clone());
        let pos: Vec<Vec2> = nodes.iter().map(|n| self.net.node(*n).pos).collect();
        let k = nodes.len();
        let tangent = |i: usize| -> Vec2 {
            if let Some(s) = self.net.node(nodes[i]).segs().first()
                && (i == 0 || i == k - 1)
                && self.net.node(nodes[i]).group.is_some()
            {
                // Continue straight out of an interchange.
                let d = -self.net.seg(*s).dir_from(nodes[i]);
                return if i == 0 { d } else { -d };
            }
            if i == 0 {
                (pos[1] - pos[0]).normalize()
            } else if i == k - 1 {
                (pos[k - 1] - pos[k - 2]).normalize()
            } else {
                let (u, v) = (pos[i] - pos[i - 1], pos[i + 1] - pos[i]);
                (u.normalize() * v.length() + v.normalize() * u.length()).normalize()
            }
        };
        let dirs: Vec<Vec2> = (0..k).map(tangent).collect();
        for i in 1..k {
            let c = Bezier::smooth(pos[i - 1], dirs[i - 1], pos[i], dirs[i]);
            let s = self.net.add_seg(nodes[i - 1], nodes[i], c, road, Owner::Skeleton);
            let wet = (1..24).any(|j| self.terrain.height(c.at(j as f32 / 24.0)) < 1.0);
            let e = self.net.edit_seg(s);
            e.name = name;
            if wet {
                e.structure = Structure::Bridge;
            }
        }
    }
    fn wet(&self, p: Vec2, r: f32) -> bool {
        [vec2(0.0, 0.0), vec2(r, 0.0), vec2(-r, 0.0), vec2(0.0, r), vec2(0.0, -r)].iter().any(|o| self.terrain.height(p + *o) < 0.6)
    }

    /// Lays local streets around the given cells where none exist yet.
    fn streets(&mut self, cells: &BTreeSet<usize>, corners: &mut BTreeMap<V, NodeId>) -> Vec<SegId> {
        let seed = self.terrain.seed;
        let half = CELLS as i32 / 2;
        let cell = |x: i32, y: i32| -> Option<Cell> { ((-half..half).contains(&x) && (-half..half).contains(&y)).then(|| self.areas.cells[((y + half) as usize) * CELLS + (x + half) as usize]) };
        let mut edges: BTreeSet<(V, V)> = BTreeSet::new();
        for &c in cells {
            let (x, y) = ((c % CELLS) as i32 - half, (c / CELLS) as i32 - half);
            for (a, b) in [((x, y), (x + 1, y)), ((x, y + 1), (x + 1, y + 1)), ((x, y), (x, y + 1)), ((x + 1, y), (x + 1, y + 1))] {
                edges.insert((a, b));
            }
        }
        // Roads already present, for clearance.
        let mut have: Grid<SegId> = Grid::new(120.0);
        for (id, s) in self.net.segs().iter() {
            have.insert(id, Aabb::of(s.curve.0).grow(self.net.road(id).half() + 14.0));
        }
        let mut made = vec![];
        let mut plan: Vec<(V, V, RoadIx)> = vec![];
        for (a, b) in edges {
            let across = a.1 == b.1;
            let sides = if across { [cell(a.0, a.1), cell(a.0, a.1 - 1)] } else { [cell(a.0, a.1), cell(a.0 - 1, a.1)] };
            let Some(best) = sides.iter().flatten().filter(|c| c.urban()).max_by_key(|c| (c.kind == AreaType::Commercial, c.level)) else { continue };
            let h = (hash3(seed, (a.0 * 1000 + a.1) as u64, across as u64) % 1000) as f32 / 1000.0;
            let (road, drop) = match (best.kind, best.level) {
                (AreaType::Commercial, 3) => ("local_2_park", 0.0),
                (AreaType::Commercial, _) => ("local_2_park", 0.08),
                (AreaType::Industry, _) => ("coll_2", if (if across { a.1 } else { a.0 }).rem_euclid(2) == 0 { 0.0 } else { 1.0 }),
                (AreaType::Residential, 1) => ("informal", 0.28),
                (AreaType::Residential, 2) => ("local_2", 0.24),
                (AreaType::Residential, _) => ("local_2_park", 0.12),
                _ => ("local_narrow", 0.42),
            };
            if h < drop {
                continue;
            }
            // Main roads keep their side roads apart.
            let busy = |v: V| corners.get(&v).and_then(|n| self.net.nodes().get(*n)).map_or(RoadClass::Path, |n| n.segs().iter().map(|s| self.net.road(*s).class).max().unwrap_or(RoadClass::Path));
            let (ca, cb) = (busy(a), busy(b));
            if [(ca, a), (cb, b)].iter().any(|(c, v)| *c >= RoadClass::Arterial && (v.0 + v.1).rem_euclid(2) != 0) || ca >= RoadClass::Collector && cb >= RoadClass::Collector {
                continue;
            }
            let place = |v: V| corners.get(&v).map_or_else(|| self.corner(v, cell), |n| self.net.node(*n).pos);
            let (pa, pb) = (place(a), place(b));
            let dry = (0..=6).all(|i| !self.wet(pa.lerp(pb, i as f32 / 6.0), 14.0));
            let grade = (self.terrain.height(pa) - self.terrain.height(pb)).abs() / pa.distance(pb);
            if !dry || grade > 0.17 {
                continue;
            }
            let (na, nb) = (corners.get(&a), corners.get(&b));
            let clash = have.query(&Aabb::of([pa, pb])).into_iter().any(|s| {
                let g = self.net.seg(s);
                if Some(&g.a) == na || Some(&g.b) == na || Some(&g.a) == nb || Some(&g.b) == nb {
                    return false;
                }
                let line = Path::flat(g.curve.flatten(10.0));
                (0..=8).any(|i| line.nearest(pa.lerp(pb, i as f32 / 8.0)).1 < self.net.road(s).half() + 12.0)
            });
            if !clash {
                plan.push((a, b, self.net.lib.ix(road)));
            }
        }
        // Keep only streets that connect to the road network.
        let mut ok: BTreeSet<V> = corners.iter().filter(|(_, n)| self.net.nodes().get(**n).is_some_and(|n| !n.segs().is_empty())).map(|(v, _)| *v).collect();
        loop {
            let before = ok.len();
            for (a, b, _) in &plan {
                if ok.contains(a) || ok.contains(b) {
                    ok.insert(*a);
                    ok.insert(*b);
                }
            }
            if ok.len() == before {
                break;
            }
        }
        for (a, b, road) in plan.into_iter().filter(|(a, _, _)| ok.contains(a)) {
            let mut id = |v: V, w: &mut Self| *corners.entry(v).or_insert_with(|| {
                let p = w.corner(v, |x, y| ((-half..half).contains(&x) && (-half..half).contains(&y)).then(|| w.areas.cells[((y + half) as usize) * CELLS + (x + half) as usize]));
                w.net.add_node(p, 0.0)
            });
            let (na, nb) = (id(a, self), id(b, self));
            let c = Bezier::line(self.net.node(na).pos, self.net.node(nb).pos);
            made.push(self.net.add_seg(na, nb, c, road, Owner::Authority));
        }
        made
    }
    /// Street corner position; informal areas are less regular.
    fn corner(&self, v: V, cell: impl Fn(i32, i32) -> Option<Cell>) -> Vec2 {
        let seed = self.terrain.seed;
        let c = cell(v.0, v.1);
        let j = match c.map(|c| (c.kind, c.level)) {
            Some((AreaType::Residential, 1)) => 26.0,
            Some((AreaType::Residential, 2)) => 13.0,
            Some((AreaType::Escarpment, _)) => 24.0,
            Some((AreaType::Residential, _)) => 5.0,
            _ => 0.0,
        };
        let h = hash3(seed + 5, v.0 as i64 as u64, v.1 as i64 as u64);
        lattice(seed, v) + vec2((h % 1000) as f32 / 500.0 - 1.0, (h / 1000 % 1000) as f32 / 500.0 - 1.0) * j
    }

    /// Main crossroads start with plain two-stage lights: serviceable, and the player's to improve.
    fn signalise(&mut self, tune: &Tuning) {
        let ids: Vec<NodeId> = self
            .net
            .nodes()
            .iter()
            .filter(|(_, n)| n.group.is_none() && n.segs().len() >= 3)
            .filter(|(_, n)| {
                let c: Vec<RoadClass> = n.segs().iter().map(|s| self.net.road(*s).class).collect();
                c.contains(&RoadClass::Arterial) && c.iter().filter(|c| **c >= RoadClass::Collector).count() >= 3
            })
            .map(|(id, _)| id)
            .collect();
        let g = LaneGraph::build(&self.net, &self.terrain, tune);
        for n in ids {
            let plan = plan_for(&g, n, PlanStyle::Simple, false);
            self.net.edit_node(n).control = Control::Signals(plan);
            self.net.edit_node(n).crossing = true;
        }
    }

    pub fn road_name(&self, s: SegId) -> String {
        let seg = self.net.seg(s);
        self.road_names.get(&seg.name).cloned().unwrap_or_else(|| road_name(seg.name, self.terrain.seed, self.net.road(s).class))
    }
    pub fn node_name(&self, n: NodeId) -> String {
        let node = self.net.node(n);
        let mut names: Vec<(std::cmp::Reverse<RoadClass>, String)> = node.segs().iter().map(|s| (std::cmp::Reverse(self.net.road(*s).class), self.road_name(*s))).filter(|x| x.1 != "Slip road").collect();
        names.sort();
        names.dedup_by(|a, b| a.1 == b.1);
        match &names[..] {
            [] => "Interchange".into(),
            [a] => format!("{} junction", a.1),
            [a, b, ..] => format!("{} and {}", a.1, b.1),
        }
    }
    /// Named district nearest to a point.
    pub fn district(&self, p: Vec2) -> &str {
        self.area_seeds.iter().map(|a| (((p - Vec2::from(a.centre)) / Vec2::from(a.radius)).length(), a)).filter(|x| x.0 < 1.6).min_by(|a, b| a.0.total_cmp(&b.0)).map_or("the countryside", |x| x.1.name.as_str())
    }

    // ----- buildings -----
    pub fn add_building(&mut self, b: Building) -> BuildingId {
        let bb = Aabb::of(b.obb.corners());
        let id = self.buildings.insert(b);
        self.grid.insert(id, bb);
        id
    }
    pub fn remove_building(&mut self, id: BuildingId) -> Option<Building> {
        let b = self.buildings.remove(id)?;
        self.grid.remove(id, Aabb::of(b.obb.corners()));
        Some(b)
    }
    pub fn building_at(&self, p: Vec2) -> Option<BuildingId> {
        self.grid.query(&Aabb::around(p, 0.5)).into_iter().find(|b| self.buildings[*b].obb.contains(p))
    }
    fn free(&self, o: &Obb, roads: &Grid<SegId>, lines: &BTreeMap<SegId, (Path, f32)>, own: SegId) -> bool {
        let bb = Aabb::of(o.corners());
        if self.grid.query(&bb).into_iter().any(|b| self.buildings[b].obb.overlaps(o)) {
            return false;
        }
        let pts = o.corners().into_iter().chain([o.c]).chain((0..4).map(|i| (o.corners()[i] + o.corners()[(i + 1) % 4]) * 0.5));
        let pts: Vec<Vec2> = pts.collect();
        if pts.iter().any(|p| !Terrain::in_bounds(*p) || self.terrain.height(*p) < 0.8) {
            return false;
        }
        roads.query(&bb.grow(4.0)).into_iter().all(|s| {
            let (path, half) = &lines[&s];
            let pad = if s == own { 0.3 } else { 2.0 };
            pts.iter().all(|p| path.nearest(*p).1 > half + pad) && !path.points().iter().any(|p| o.contains(p.truncate()))
        })
    }
    fn road_index(&self, near: Option<&Aabb>) -> (Grid<SegId>, BTreeMap<SegId, (Path, f32)>) {
        let mut g = Grid::new(100.0);
        let mut m = BTreeMap::new();
        for (id, s) in self.net.segs().iter() {
            let half = self.net.road(id).half();
            let bb = Aabb::of(s.curve.0).grow(half);
            if near.is_some_and(|n| !n.overlaps(&bb)) || s.structure == Structure::Tunnel {
                continue;
            }
            g.insert(id, bb);
            m.insert(id, (Path::flat(s.curve.flatten(6.0)), half));
        }
        (g, m)
    }

    pub fn place_site(&mut self, kind: SiteKind, name: &str, at: Vec2) -> Option<BuildingId> {
        let (w, d, h, jobs, visits) = kind.form();
        let near = Aabb::around(at, 500.0);
        let (roads, lines) = self.road_index(Some(&near));
        let mut best: Option<(f32, Building)> = None;
        for (&s, (path, half)) in &lines {
            let class = self.net.road(s).class;
            if !matches!(class, RoadClass::Local | RoadClass::Collector | RoadClass::Rural) || self.net.seg(s).structure != Structure::Ground {
                continue;
            }
            for k in 1..6 {
                let l = path.len() * k as f32 / 6.0;
                for left in [true, false] {
                    let dir = path.dir(l);
                    let out = if left { left_of(dir) } else { -left_of(dir) };
                    let o = Obb { c: path.pos(l) + out * (half + 5.0 + d * 0.5), dir, half: vec2(w, d) * 0.5 };
                    let dist = o.c.distance(at);
                    if best.as_ref().is_some_and(|b| b.0 <= dist) {
                        continue;
                    }
                    // A site may take over ordinary buildings, not other sites.
                    let bb = Aabb::of(o.corners());
                    let blocked = self.grid.query(&bb).into_iter().any(|b| self.buildings[b].site.is_some() && self.buildings[b].obb.overlaps(&o));
                    let saved = std::mem::replace(&mut self.grid, Grid::new(60.0));
                    let ok = !blocked && self.free(&o, &roads, &lines, s);
                    self.grid = saved;
                    if ok {
                        let cell = AreaMap::index(o.c);
                        let b = Building { kind: self.areas.cells[cell].kind, level: self.areas.cells[cell].level.max(1), style: 0, seed: hash2(self.seed, cell as u64), obb: o, ground: self.terrain.height(o.c), height: h, seg: s, t: l / path.len(), left, homes: 0, jobs, visits, cell: cell as u32, site: Some((kind, name.into())), ready: 0.0 };
                        best = Some((dist, b));
                    }
                }
            }
        }
        let b = best?.1;
        for id in self.grid.query(&Aabb::of(b.obb.corners())) {
            if self.buildings[id].obb.overlaps(&b.obb) {
                self.remove_building(id);
            }
        }
        Some(self.add_building(b))
    }

    /// Fills free frontage inside the given cells. `now` marks new buildings as under construction.
    pub fn fill(&mut self, cells: &BTreeSet<usize>, now: f64) -> Vec<BuildingId> {
        let whole = cells.len() > 400;
        let bb = Aabb::of(cells.iter().flat_map(|c| [AreaMap::centre(*c)])).grow(180.0);
        let (roads, lines) = self.road_index((!whole).then_some(&bb));
        let mut made = vec![];
        for (&s, (path, half)) in &lines {
            let class = self.net.road(s).class;
            let seg = self.net.seg(s);
            if seg.structure != Structure::Ground || !matches!(class, RoadClass::Local | RoadClass::Collector | RoadClass::Arterial | RoadClass::Rural) || seg.owner == Owner::Player && class > RoadClass::Collector {
                continue;
            }
            for left in [true, false] {
                let mut r = Rng::new(hash3(self.terrain.seed, s.slot() as u64, left as u64));
                let mut l = 8.0 + r.range(0.0, 4.0);
                while l < path.len() - 8.0 {
                    let dir = path.dir(l);
                    let out = if left { left_of(dir) } else { -left_of(dir) };
                    let cell = AreaMap::index(path.pos(l) + out * (half + 14.0));
                    let c = self.areas.cells[cell];
                    let seed = hash3(r.u64(), cell as u64, c.version as u64);
                    let Some(lot) = lot(c, class, &mut Rng::new(seed)) else {
                        l += 30.0;
                        continue;
                    };
                    let mid = l + lot.front * 0.5 + lot.gap * 0.5;
                    l += lot.front + lot.gap;
                    if !cells.contains(&cell) || mid + lot.front * 0.5 > path.len() - 5.0 || lot.skip {
                        continue;
                    }
                    let dir = lwr_core::geom::rotate(path.dir(mid), lot.twist);
                    let o = Obb { c: path.pos(mid) + out * (half + lot.setback + lot.depth * 0.5), dir, half: vec2(lot.front, lot.depth) * 0.5 };
                    if self.free(&o, &roads, &lines, s) && self.terrain.slope(o.c) < 0.3 {
                        let ready = if now > 0.0 { now + 1.0 + (seed % 100) as f64 / 80.0 } else { 0.0 };
                        let ground = o.corners().iter().map(|p| self.terrain.height(*p)).fold(f32::MAX, f32::min);
                        made.push(self.add_building(Building { kind: c.kind, level: c.level, style: lot.style, seed, obb: o, ground, height: lot.height, seg: s, t: mid / path.len(), left, homes: lot.homes, jobs: lot.jobs, visits: lot.visits, cell: cell as u32, site: None, ready }));
                    }
                }
            }
        }
        made
    }

    /// Changes an area cell: clears its ordinary buildings, adds streets if it had none, and rebuilds.
    /// Returns the number of buildings removed and added.
    pub fn change_cell(&mut self, i: usize, kind: AreaType, level: u8, now: f64) -> (usize, usize) {
        let was = self.areas.cells[i];
        self.areas.cells[i] = Cell { kind, level: level.clamp(1, kind.max_level().max(1)), version: was.version.wrapping_add(1) };
        let old: Vec<BuildingId> = self.buildings.iter().filter(|(_, b)| b.cell as usize == i && b.site.is_none()).map(|(k, _)| k).collect();
        for b in &old {
            self.remove_building(*b);
        }
        let set = BTreeSet::from([i]);
        if self.areas.cells[i].urban() && !was.urban() {
            let mut corners = self.corners_near(i);
            self.streets(&set, &mut corners);
        }
        let new = self.fill(&set, now);
        (old.len(), new.len())
    }
    /// Existing nodes that sit at street corners around a cell.
    fn corners_near(&self, i: usize) -> BTreeMap<V, NodeId> {
        let half = CELLS as i32 / 2;
        let (x, y) = ((i % CELLS) as i32 - half, (i / CELLS) as i32 - half);
        let mut m = BTreeMap::new();
        for v in (-1..=2).flat_map(|a| (-1..=2).map(move |b| (x + a, y + b))) {
            let p = lattice(self.terrain.seed, v);
            let near = self.net.nodes().iter().filter(|(_, n)| n.group.is_none() && n.elev.abs() < 1.0 && n.segs().len() < 5).map(|(k, n)| (n.pos.distance(p), k)).min_by(|a, b| a.0.total_cmp(&b.0));
            if let Some((d, n)) = near
                && d < 42.0
                && !m.values().any(|x| *x == n)
                && self.net.node(n).segs().iter().all(|s| self.net.road(*s).class < RoadClass::Ring)
            {
                m.insert(v, n);
            }
        }
        m
    }

    /// Removes buildings a road now covers and finds a new access road for any left without one.
    /// Returns the number demolished and the compensation due.
    pub fn after_edit(&mut self, new: &[SegId]) -> (usize, f64) {
        let mut gone: BTreeSet<BuildingId> = BTreeSet::new();
        for s in new.iter().filter(|s| self.net.segs().contains(**s)) {
            let seg = self.net.seg(*s);
            if seg.structure == Structure::Tunnel {
                continue;
            }
            let clear = self.net.road(*s).half() + 0.5;
            let path = Path::flat(seg.curve.flatten(5.0));
            for b in self.grid.query(&Aabb::of(seg.curve.0).grow(clear)) {
                let o = &self.buildings[b].obb;
                let n = (path.len() / 4.0).ceil() as usize;
                if (0..=n).any(|i| o.distance(path.pos(path.len() * i as f32 / n as f32)) < clear) {
                    gone.insert(b);
                }
            }
        }
        let mut cost = 0.0;
        for b in &gone {
            if let Some(b) = self.remove_building(*b) {
                cost += compensation(&b);
            }
        }
        let lost: Vec<BuildingId> = self.buildings.iter().filter(|(_, b)| !self.net.segs().contains(b.seg) || self.net.seg(b.seg).curve.at(b.t).distance(b.obb.c) > 90.0).map(|(k, _)| k).collect();
        if !lost.is_empty() {
            let (_, lines) = self.road_index(None);
            for id in lost {
                let c = self.buildings[id].obb.c;
                let best = lines
                    .iter()
                    .filter(|(s, _)| self.net.seg(**s).structure == Structure::Ground && !matches!(self.net.road(**s).class, RoadClass::Motorway | RoadClass::Ramp | RoadClass::Ring | RoadClass::Path))
                    .map(|(s, (p, _))| (p.nearest(c), *s, p.len()))
                    .min_by(|a, b| a.0.1.total_cmp(&b.0.1));
                match best {
                    Some(((d, away), s, len)) if away < 140.0 => {
                        let seg = self.net.seg(s);
                        let t = d / len;
                        let left = turn_angle(seg.curve.dir(t), c - seg.curve.at(t)) > 0.0;
                        let b = &mut self.buildings[id];
                        (b.seg, b.t, b.left) = (s, t, left);
                    }
                    _ => {
                        if let Some(b) = self.remove_building(id) {
                            cost += compensation(&b);
                        }
                    }
                }
            }
        }
        (gone.len(), cost)
    }

    pub fn save(&self) -> WorldSave {
        WorldSave { areas: self.areas.clone(), net: self.net.clone(), buildings: self.buildings.clone(), gateways: self.gateways.clone(), road_names: self.road_names.clone(), seed: self.seed }
    }
    pub fn load(s: WorldSave) -> Self {
        let m = map_file();
        let mut grid = Grid::new(60.0);
        for (id, b) in s.buildings.iter() {
            grid.insert(id, Aabb::of(b.obb.corners()));
        }
        let mut gateways = s.gateways;
        gateways.retain(|n| s.net.nodes().contains(*n));
        Self { terrain: Terrain::generate(&m.terrain, m.seed), areas: s.areas, area_seeds: m.areas, net: s.net, buildings: s.buildings, grid, gateways, road_names: s.road_names, seed: s.seed }
    }
}

/// What the player pays when a road takes a building, in kwacha.
pub fn compensation(b: &Building) -> f64 {
    let base = 60_000.0 + b.homes as f64 * 45_000.0 + b.jobs as f64 * 9_000.0;
    if b.site.is_some() { base * 6.0 + 5_000_000.0 } else { base }
}

struct Lot {
    front: f32,
    depth: f32,
    height: f32,
    setback: f32,
    gap: f32,
    twist: f32,
    style: u8,
    homes: u16,
    jobs: u16,
    visits: u16,
    skip: bool,
}

fn lot(c: Cell, class: RoadClass, r: &mut Rng) -> Option<Lot> {
    let mut l = Lot { front: 0.0, depth: 0.0, height: 0.0, setback: 3.0, gap: 3.0, twist: 0.0, style: 0, homes: 0, jobs: 0, visits: 0, skip: false };
    let arterial = class >= RoadClass::Arterial;
    match (c.kind, c.level) {
        (AreaType::Residential, 1) => {
            (l.front, l.depth, l.height) = (r.range(6.0, 10.0), r.range(6.0, 9.0), r.range(2.7, 3.4));
            (l.setback, l.gap, l.twist, l.style) = (r.range(1.0, 5.0), r.range(1.5, 6.0), r.range(-0.12, 0.12), 0);
            l.homes = 1;
            if r.chance(0.12) {
                (l.jobs, l.visits) = (2, 25);
            }
            l.skip = r.chance(0.08);
        }
        (AreaType::Residential, 2) => {
            (l.front, l.depth, l.height) = (r.range(10.0, 15.0), r.range(8.0, 11.0), if r.chance(0.35) { 6.2 } else { 3.4 });
            (l.setback, l.gap, l.style) = (r.range(5.0, 8.0), r.range(5.0, 9.0), 1);
            l.homes = 1;
            l.skip = arterial && r.chance(0.5);
        }
        (AreaType::Residential, _) => {
            let floors = r.int(3, 6);
            (l.front, l.depth, l.height) = (r.range(20.0, 30.0), r.range(12.0, 15.0), floors as f32 * 3.1);
            (l.setback, l.gap, l.style) = (r.range(4.0, 7.0), r.range(5.0, 10.0), 2);
            l.homes = floors as u16 * 4;
            if r.chance(0.2) {
                (l.jobs, l.visits) = (6, 60);
            }
        }
        (AreaType::Commercial, 1) => {
            (l.front, l.depth, l.height) = (r.range(11.0, 17.0), r.range(12.0, 18.0), r.range(4.0, 8.0));
            (l.setback, l.gap, l.style) = (1.0, r.range(0.4, 2.5), 3);
            (l.jobs, l.visits) = (r.int(5, 14) as u16, r.int(60, 160) as u16);
        }
        (AreaType::Commercial, 2) => {
            let floors = r.int(3, 7);
            (l.front, l.depth, l.height) = (r.range(18.0, 27.0), r.range(16.0, 24.0), floors as f32 * 3.5);
            (l.setback, l.gap, l.style) = (1.0, r.range(1.0, 5.0), if r.chance(0.6) { 3 } else { 4 });
            (l.jobs, l.visits) = (floors as u16 * 14, r.int(80, 220) as u16);
        }
        (AreaType::Commercial, _) => {
            let floors = if r.chance(0.35) { r.int(14, 28) } else { r.int(6, 13) };
            (l.front, l.depth, l.height) = (r.range(24.0, 34.0), r.range(22.0, 30.0), floors as f32 * 3.7);
            (l.setback, l.gap, l.style) = (2.0, r.range(2.0, 8.0), if floors > 13 { 5 } else { 4 });
            (l.jobs, l.visits) = (floors as u16 * 22, r.int(120, 420) as u16);
        }
        (AreaType::Industry, k) => {
            let s = k as f32;
            (l.front, l.depth, l.height) = (r.range(28.0, 34.0 + 10.0 * s), r.range(22.0, 28.0 + 7.0 * s), r.range(7.0, 9.0 + 2.0 * s));
            (l.setback, l.gap, l.style) = (r.range(8.0, 14.0), r.range(8.0, 16.0), 6);
            l.jobs = (25.0 * s + r.range(0.0, 30.0 * s)) as u16;
            l.visits = 4;
        }
        (AreaType::Escarpment, 2) => {
            (l.front, l.depth, l.height) = (r.range(11.0, 18.0), r.range(9.0, 12.0), r.range(3.4, 7.0));
            (l.setback, l.gap, l.twist, l.style) = (r.range(4.0, 8.0), r.range(8.0, 22.0), r.range(-0.08, 0.08), 7);
            l.homes = 1;
            if r.chance(0.25) {
                (l.homes, l.jobs, l.visits) = (0, 14, 70);
            }
        }
        (AreaType::Countryside, _) if matches!(class, RoadClass::Rural | RoadClass::Local) => {
            (l.front, l.depth, l.height) = (r.range(12.0, 20.0), r.range(9.0, 14.0), r.range(3.6, 6.0));
            (l.setback, l.gap, l.twist, l.style) = (r.range(14.0, 34.0), r.range(60.0, 220.0), r.range(-0.2, 0.2), 1);
            (l.homes, l.jobs) = (1, 3);
        }
        _ => return None,
    }
    Some(l)
}
