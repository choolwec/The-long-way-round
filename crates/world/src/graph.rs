//! Lane graph built from the network (C10) and junction conflict tables.
use crate::net::*;
use crate::roads::{RoadClass, StripKind};
use crate::terrain::Terrain;
use lwr_core::geom::{left_of, turn_angle};
use lwr_core::grid::{Aabb, Grid};
use lwr_core::*;
use rayon::prelude::*;

pub type LinkIx = u32;

#[derive(Clone, Debug)]
pub struct Lane {
    pub link: LinkIx,
    pub seg: SegId,
    pub forward: bool,
    pub idx: u8,
    pub path: Path,
    pub len: f32,
    pub width: f32,
    /// m/s
    pub speed: f32,
    pub mask: ClassMask,
    pub rule_mask: Option<(ClassMask, (u8, u8))>,
    pub bans: Vec<Ban>,
    /// Neighbours in the same direction; NO_IX when none or behind a barrier.
    pub left: LaneIx,
    pub right: LaneIx,
    /// Metres before the end of the lane where the line on that side is solid.
    pub solid_left: f32,
    pub solid_right: f32,
    /// Turns painted on the lane.
    pub arrows: TurnMask,
    pub conns: Vec<ConnIx>,
    /// Connectors arriving at the lane's start.
    pub arrivals: Vec<ConnIx>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ConflictKind {
    Cross,
    Merge,
}
#[derive(Clone, Copy, Debug)]
pub struct Conflict {
    pub other: ConnIx,
    /// Distance along this connector, and along the other, to the meeting point.
    pub at: f32,
    pub other_at: f32,
    pub kind: ConflictKind,
}

#[derive(Clone, Debug)]
pub struct Conn {
    pub node: NodeId,
    pub from: LaneIx,
    pub to: LaneIx,
    pub turn: Turn,
    pub path: Path,
    pub len: f32,
    pub speed: f32,
    pub conflicts: Vec<Conflict>,
    /// Lower goes first. Equal ranks go in order of arrival.
    pub rank: u8,
    /// Must stop at the line before entering.
    pub stop: bool,
    /// Signal stages in which this connector is green.
    pub green: u32,
    pub metered: f32,
    pub keep_clear: bool,
}

/// One direction of a segment: the unit of routing.
#[derive(Clone, Debug)]
pub struct Link {
    pub seg: SegId,
    pub forward: bool,
    pub lanes: std::ops::Range<LaneIx>,
    pub from: NodeId,
    pub to: NodeId,
    pub len: f32,
    pub speed: f32,
    /// (next link, turn, classes)
    pub outs: Vec<(LinkIx, Turn, ClassMask)>,
    pub choice: f32,
    pub gantry: bool,
    pub class: RoadClass,
}

#[derive(Clone, Copy, Debug)]
pub struct Arm {
    pub seg: SegId,
    /// 0 when the segment starts at the node, 1 when it ends there.
    pub end: usize,
    /// Pointing away from the node.
    pub dir: Vec2,
    /// Distance from the node at which the road proper begins.
    pub trim: f32,
    pub half: f32,
}

#[derive(Clone, Debug, Default)]
pub struct Junction {
    /// Anticlockwise by angle.
    pub arms: Vec<Arm>,
    pub conns: Vec<ConnIx>,
    pub z: f32,
}

#[derive(Clone, Debug)]
pub struct SegGeom {
    pub centre: Path,
    pub trim: [f32; 2],
    pub links: [LinkIx; 2],
}

#[derive(Clone, Debug)]
pub struct LaneGraph {
    pub lanes: Vec<Lane>,
    pub conns: Vec<Conn>,
    pub links: Vec<Link>,
    /// By segment slot.
    pub segs: Vec<Option<SegGeom>>,
    /// By node slot.
    pub nodes: Vec<Option<Junction>>,
    pub grid: Grid<SegId>,
    /// Classes allowed in each lane right now.
    pub open: Vec<ClassMask>,
    pub version: u64,
}

pub fn in_hours(h: f32, (a, b): (u8, u8)) -> bool {
    let (a, b) = (a as f32, b as f32);
    if a <= b { h >= a && h < b } else { h >= a || h < b }
}

const LATERAL: f32 = 2.6;

struct Build<'a> {
    net: &'a Network,
    terrain: &'a Terrain,
    tuning: &'a Tuning,
    g: LaneGraph,
}

impl LaneGraph {
    pub fn build(net: &Network, terrain: &Terrain, tuning: &Tuning) -> Self {
        let g = Self { lanes: vec![], conns: vec![], links: vec![], segs: vec![None; net.segs().capacity()], nodes: vec![None; net.nodes().capacity()], grid: Grid::new(120.0), open: vec![], version: 0 };
        let mut b = Build { net, terrain, tuning, g };
        b.segments();
        b.junctions();
        b.g.set_hour(12.0);
        b.g
    }
    /// Applies time-of-day restrictions.
    pub fn set_hour(&mut self, h: f32) {
        self.open = self.lanes.iter().map(|l| l.mask_at(h)).collect();
    }
    pub fn seg(&self, s: SegId) -> Option<&SegGeom> {
        use lwr_core::slab::Key;
        self.segs.get(s.slot())?.as_ref()
    }
    pub fn junction(&self, n: NodeId) -> Option<&Junction> {
        use lwr_core::slab::Key;
        self.nodes.get(n.slot())?.as_ref()
    }
    pub fn link_of(&self, s: SegId, forward: bool) -> Option<LinkIx> {
        let l = self.seg(s)?.links[!forward as usize];
        (l != NO_IX).then_some(l)
    }
    /// Closest segment within `r`: (segment, distance along the centre line, distance away).
    pub fn nearest_seg(&self, p: Vec2, r: f32, ok: impl Fn(SegId) -> bool) -> Option<(SegId, f32, f32)> {
        let mut best: Option<(SegId, f32, f32)> = None;
        for s in self.grid.query(&Aabb::around(p, r)) {
            if !ok(s) {
                continue;
            }
            let (d, away) = self.seg(s)?.centre.nearest(p);
            if away <= r && best.is_none_or(|b| away < b.2) {
                best = Some((s, d, away));
            }
        }
        best
    }
}
impl Lane {
    pub fn mask_at(&self, h: f32) -> ClassMask {
        let mut m = self.mask;
        if let Some((r, hours)) = self.rule_mask
            && in_hours(h, hours)
        {
            m = m.and(r);
        }
        for b in &self.bans {
            if b.hours.is_none_or(|x| in_hours(h, x)) {
                m = ClassMask(m.0 & !b.deny.0);
            }
        }
        m
    }
}

impl Build<'_> {
    fn trims(&self, n: NodeId) -> Vec<Arm> {
        let node = self.net.node(n);
        let mut arms: Vec<Arm> = Vec::new();
        for &s in node.segs() {
            let seg = self.net.seg(s);
            let half = self.net.road(s).half();
            for end in 0..2 {
                if [seg.a, seg.b][end] == n && !arms.iter().any(|a| a.seg == s && a.end == end) {
                    let dir = if end == 0 { seg.curve.dir(0.0) } else { -seg.curve.dir(1.0) };
                    arms.push(Arm { seg: s, end, dir, trim: 0.0, half });
                }
            }
        }
        arms.sort_by(|a, b| a.dir.y.atan2(a.dir.x).total_cmp(&b.dir.y.atan2(b.dir.x)).then(a.seg.cmp(&b.seg)));
        let k = arms.len();
        for i in 0..k {
            let mut t: f32 = if k > 2 || node.crossing { 3.5 } else { 0.0 };
            for j in (0..k).filter(|j| *j != i) {
                let ang = turn_angle(arms[i].dir, arms[j].dir).abs();
                let (wi, wj) = (arms[i].half, arms[j].half);
                if ang > 2.95 {
                    t = t.max((wi - wj).abs() * 1.2);
                } else {
                    // Where the facing edges of the two roads meet.
                    let e = (wj + wi * ang.cos()) / ang.sin().max(0.12);
                    t = t.max(e + if k > 2 { 3.0 * (ang.sin()).max(0.2) } else { 0.5 });
                }
            }
            let len = self.net.seg(arms[i].seg).curve.length();
            let t = node.taper.map_or(t.min(42.0), |x| t.min(42.0).max(x));
            arms[i].trim = t.clamp(0.0, len * 0.42);
        }
        arms
    }

    fn segments(&mut self) {
        use lwr_core::slab::Key;
        let trims: Vec<(NodeId, Vec<Arm>)> = self.net.nodes().keys().collect::<Vec<_>>().into_par_iter().map(|n| (n, self.trims(n))).collect();
        let mut trim = vec![[0.0f32; 2]; self.net.segs().capacity()];
        for (n, arms) in trims {
            for a in &arms {
                trim[a.seg.slot()][a.end] = a.trim;
            }
            self.g.nodes[n.slot()] = Some(Junction { arms, conns: vec![], z: self.net.node_z(self.terrain, n) });
        }
        let centres: Vec<(SegId, Path)> = self.net.segs().keys().collect::<Vec<_>>().into_par_iter().map(|s| (s, self.net.centre(self.terrain, s))).collect();
        for (s, centre) in centres {
            let seg = self.net.seg(s);
            let road = self.net.road(s);
            let trim = trim[s.slot()];
            let body = centre.sub(trim[0], centre.len() - trim[1]);
            let radius = seg.curve.min_radius();
            let speed = (self.net.limit(s) / 3.6).min((2.6 * radius).sqrt()).max(4.0);
            let slots = road.lanes();
            let nf = slots.iter().filter(|l| l.forward).count();
            let mut links = [NO_IX; 2];
            for fwd in [true, false] {
                let base = self.g.lanes.len() as LaneIx;
                let dir_slots: Vec<_> = slots.iter().filter(|l| l.forward == fwd).collect();
                let n = dir_slots.len();
                if n == 0 {
                    continue;
                }
                let link = self.g.links.len() as LinkIx;
                links[!fwd as usize] = link;
                let class = road.class;
                for (i, sl) in dir_slots.iter().enumerate() {
                    let rule = seg.rules.get(if fwd { i } else { nf + i }).copied().unwrap_or_default();
                    let mut path = body.offset(sl.offset);
                    if !fwd {
                        path = path.reversed();
                    }
                    let len = path.len();
                    let auto_solid = if class >= RoadClass::Collector { (len * 0.3).min(18.0) } else { 0.0 };
                    let solid = |k: usize| -> f32 {
                        let r = seg.rules.get(if fwd { k } else { nf + k }).and_then(|r| r.solid);
                        r.unwrap_or(auto_solid).min(len)
                    };
                    let (mask, rule_mask) = match (rule.mask, rule.hours) {
                        (Some(m), None) => (m, None),
                        (Some(m), Some(h)) => (sl.mask, Some((m, h))),
                        _ => (sl.mask, None),
                    };
                    self.g.lanes.push(Lane {
                        link,
                        seg: s,
                        forward: fwd,
                        idx: i as u8,
                        len,
                        path,
                        width: sl.width,
                        speed,
                        mask,
                        rule_mask,
                        bans: seg.bans.clone(),
                        left: if i > 0 && !dir_slots[i - 1].barrier_right { base + i as u32 - 1 } else { NO_IX },
                        right: if i + 1 < n && !sl.barrier_right { base + i as u32 + 1 } else { NO_IX },
                        solid_left: if i > 0 { solid(i - 1) } else { 0.0 },
                        solid_right: solid(i),
                        arrows: rule.arrows.unwrap_or(0),
                        conns: vec![],
                        arrivals: vec![],
                    });
                }
                let end = seg.ends[fwd as usize];
                self.g.links.push(Link {
                    seg: s,
                    forward: fwd,
                    lanes: base..base + n as u32,
                    from: if fwd { seg.a } else { seg.b },
                    to: if fwd { seg.b } else { seg.a },
                    len: body.len(),
                    speed,
                    outs: vec![],
                    choice: end.choice.unwrap_or(speed * self.tuning.choice_seconds).max(20.0),
                    gantry: end.gantry,
                    class,
                });
            }
            self.g.grid.insert(s, Aabb::of(centre.points().iter().map(|p| p.truncate())).grow(road.half()));
            self.g.segs[s.slot()] = Some(SegGeom { centre, trim, links });
        }
    }

    fn junctions(&mut self) {
        use lwr_core::slab::Key;
        let ids: Vec<NodeId> = self.net.nodes().keys().collect();
        let built: Vec<(NodeId, Vec<Conn>)> = ids.into_par_iter().map(|n| (n, self.connect(n))).collect();
        for (n, conns) in built {
            let base = self.g.conns.len() as ConnIx;
            for (i, mut c) in conns.into_iter().enumerate() {
                c.conflicts.iter_mut().for_each(|x| x.other += base);
                let ix = base + i as ConnIx;
                let (f, t) = (c.from as usize, c.to as usize);
                self.g.lanes[f].conns.push(ix);
                self.g.lanes[t].arrivals.push(ix);
                self.g.lanes[f].arrows |= c.turn.bit();
                let (lf, lt) = (self.g.lanes[f].link as usize, self.g.lanes[t].link);
                let m = self.g.lanes[f].mask.and(self.g.lanes[t].mask);
                let outs = &mut self.g.links[lf].outs;
                match outs.iter_mut().find(|o| o.0 == lt) {
                    Some(o) => o.2 = o.2.or(m),
                    None => outs.push((lt, c.turn, m)),
                }
                self.g.conns.push(c);
                self.g.nodes[n.slot()].as_mut().unwrap().conns.push(ix);
            }
        }
    }

    /// Links arriving at and leaving a node, by arm.
    fn arm_links(&self, j: &Junction) -> (Vec<(usize, LinkIx)>, Vec<(usize, LinkIx)>) {
        let (mut ins, mut outs) = (vec![], vec![]);
        for (i, a) in j.arms.iter().enumerate() {
            let l = self.g.seg(a.seg).unwrap().links;
            // Forward traffic leaves the node at end 0 and arrives at end 1.
            let (inn, out) = if a.end == 0 { (l[1], l[0]) } else { (l[0], l[1]) };
            if inn != NO_IX {
                ins.push((i, inn));
            }
            if out != NO_IX {
                outs.push((i, out));
            }
        }
        (ins, outs)
    }

    fn connect(&self, n: NodeId) -> Vec<Conn> {
        use lwr_core::slab::Key;
        let node = self.net.node(n);
        let j = self.g.nodes[n.slot()].as_ref().unwrap();
        let (ins, outs) = self.arm_links(j);
        let class = |arm: usize| self.net.road(j.arms[arm].seg).class;
        let mut pairs: Vec<(usize, LaneIx, LaneIx, Turn)> = Vec::new();

        for &(ia, il) in &ins {
            // Exits with their angle; positive is left.
            let heading = -j.arms[ia].dir;
            let mut exits: Vec<(usize, LinkIx, f32)> = outs
                .iter()
                .filter(|(oa, _)| *oa != ia && !node.bans.contains(&(j.arms[ia].seg, j.arms[*oa].seg)))
                .map(|&(oa, ol)| (oa, ol, turn_angle(heading, j.arms[oa].dir)))
                .collect();
            // Doubling straight back is not a turn unless it is the only way on.
            if exits.iter().any(|e| e.2.abs() < 2.6) || (outs.iter().any(|(oa, _)| *oa == ia)) {
                exits.retain(|e| e.2.abs() < 2.6);
            }
            // Never cut across a motorway.
            if class(ia) == RoadClass::Motorway {
                let keep: Vec<_> = exits.iter().copied().filter(|e| e.2 > -0.6 || class(e.0) == RoadClass::Motorway).collect();
                if !keep.is_empty() {
                    exits = keep;
                }
            }
            let own_out = outs.iter().find(|(oa, _)| *oa == ia).map(|x| x.1);
            if (exits.is_empty() || node.allow_uturn)
                && let Some(ol) = own_out
            {
                exits.push((ia, ol, -std::f32::consts::PI));
            }
            exits.sort_by(|a, b| b.2.total_cmp(&a.2));
            if exits.is_empty() {
                continue;
            }
            let straight = exits.iter().map(|e| e.2.abs()).fold(f32::MAX, f32::min);
            let turn_of = |e: &(usize, LinkIx, f32)| {
                if e.0 == ia || e.2.abs() > 2.9 {
                    Turn::UTurn
                } else if e.2.abs() <= straight + 1e-4 && e.2.abs() < 0.95 {
                    Turn::Ahead
                } else if e.2 > 0.0 {
                    Turn::Left
                } else {
                    Turn::Right
                }
            };
            self.allocate(node, j, ia, il, &exits, &turn_of, &ins, &mut pairs);
        }

        let ranks = self.ranks(node, j, &ins, &outs);
        let plan = if let Control::Signals(p) = &node.control { Some(p) } else { None };
        let mut conns: Vec<Conn> = pairs
            .iter()
            .map(|&(arm, from, to, turn)| {
                let (f, t) = (&self.g.lanes[from as usize], &self.g.lanes[to as usize]);
                let (a, b) = (f.path.end(), t.path.start());
                let bez = Bezier::smooth(a.truncate(), f.path.end_dir(), b.truncate(), t.path.start_dir());
                let flat = Path::flat(bez.flatten(1.5));
                let l = flat.len();
                let path = flat.map_z(|d, _| a.z + (b.z - a.z) * d / l);
                let seg = j.arms[arm].seg;
                let green = plan.map_or(u32::MAX, |p| p.stages.iter().enumerate().filter(|(_, s)| s.moves.iter().any(|(m, k)| *m == seg && k & turn.bit() != 0)).fold(0, |g, (i, _)| g | 1 << i));
                let (base, stop) = ranks[arm];
                let turn_rank = match turn {
                    Turn::Ahead => 0,
                    Turn::Left => 1,
                    Turn::Right => 2,
                    Turn::UTurn => 3,
                };
                Conn {
                    node: n,
                    from,
                    to,
                    turn,
                    len: path.len(),
                    speed: f.speed.max(t.speed).min((2.4 * bez.min_radius()).sqrt()).max(3.0),
                    path,
                    conflicts: vec![],
                    rank: base * 4 + turn_rank,
                    stop,
                    green,
                    metered: if let Merge::Meter(s) = node.merge && base > 0 { s } else { 0.0 },
                    keep_clear: node.keep_clear,
                }
            })
            .collect();
        for x in 0..conns.len() {
            for y in x + 1..conns.len() {
                let (a, b) = (&conns[x], &conns[y]);
                if a.from == b.from {
                    continue;
                }
                let hit = if a.to == b.to {
                    Some((a.len, b.len, ConflictKind::Merge))
                } else if pairs[x].0 == pairs[y].0 {
                    a.path.crossing(&b.path).map(|(s, o)| (s, o, ConflictKind::Cross))
                } else if let Some((s, o)) = a.path.crossing(&b.path) {
                    Some((s, o, ConflictKind::Cross))
                } else {
                    let (s, o, d) = a.path.closest(&b.path);
                    // Lanes that merely run side by side at their ends do not conflict.
                    let parallel = a.path.dir(s).dot(b.path.dir(o)).abs() > 0.97;
                    (d < if parallel { 1.6 } else { LATERAL }).then_some((s, o, ConflictKind::Cross))
                };
                if let Some((s, o, kind)) = hit {
                    conns[x].conflicts.push(Conflict { other: y as ConnIx, at: s, other_at: o, kind });
                    conns[y].conflicts.push(Conflict { other: x as ConnIx, at: o, other_at: s, kind });
                }
            }
        }
        conns
    }

    /// (rank, must stop) per arm.
    fn ranks(&self, node: &Node, j: &Junction, ins: &[(usize, LinkIx)], outs: &[(usize, LinkIx)]) -> Vec<(u8, bool)> {
        let k = j.arms.len();
        let class = |a: usize| self.net.road(j.arms[a].seg).class;
        let mut r = vec![(0u8, false); k];
        match &node.control {
            Control::Signals(_) => return r,
            Control::AllWayStop => return vec![(1, true); k],
            Control::Auto => {}
        }
        if ins.len() >= 2 {
            let ring = ins.iter().any(|(a, _)| class(*a) == RoadClass::Ring);
            if ring {
                for &(a, _) in ins {
                    r[a].0 = if class(a) == RoadClass::Ring { 0 } else { 2 };
                }
            } else if node.merge == Merge::Zipper {
                r.iter_mut().for_each(|x| x.0 = 1);
            } else if k > 2 {
                // Class dominates; then width; ramps always give way to what they join.
                let score = |a: usize| {
                    let rd = self.net.road(j.arms[a].seg);
                    let c = if rd.class == RoadClass::Ramp { 0 } else { rd.class as i32 * 10 };
                    c + (rd.count(true) + rd.count(false)) as i32
                };
                let mut best: Vec<usize> = ins.iter().map(|x| x.0).collect();
                let top = best.iter().map(|a| score(*a)).max().unwrap();
                best.retain(|a| score(*a) == top);
                if best.len() > 2 {
                    // Equal roads: the straightest pair is the main road.
                    let mut pick = (f32::MAX, best[0], best[1]);
                    for (x, &a) in best.iter().enumerate() {
                        for &b in &best[x + 1..] {
                            let bend = std::f32::consts::PI - turn_angle(j.arms[a].dir, j.arms[b].dir).abs();
                            if bend < pick.0 - 0.08 {
                                pick = (bend, a, b);
                            }
                        }
                    }
                    best = vec![pick.1, pick.2];
                }
                for &(a, _) in ins {
                    r[a].0 = if best.contains(&a) { 0 } else { 2 };
                }
                let _ = outs;
            }
        }
        for (a, arm) in j.arms.iter().enumerate() {
            match self.net.seg(arm.seg).ends[arm.end].sign {
                Sign::Auto => {}
                Sign::Major => r[a] = (0, false),
                Sign::GiveWay => r[a] = (2, false),
                Sign::Stop => r[a] = (2, true),
            }
        }
        r
    }

    /// Chooses which lane feeds which lane for one approach.
    #[allow(clippy::too_many_arguments)]
    fn allocate(&self, node: &Node, j: &Junction, ia: usize, il: LinkIx, exits: &[(usize, LinkIx, f32)], turn_of: &dyn Fn(&(usize, LinkIx, f32)) -> Turn, ins: &[(usize, LinkIx)], out: &mut Vec<(usize, LaneIx, LaneIx, Turn)>) {
        let g = &self.g;
        let seg = j.arms[ia].seg;
        let all: Vec<LaneIx> = g.links[il as usize].lanes.clone().collect();
        let car = |l: &LaneIx| g.lanes[*l as usize].mask.has(VehClass::Car);
        let general: Vec<LaneIx> = all.iter().copied().filter(car).collect();
        let lanes = if general.is_empty() { all.clone() } else { general.clone() };
        let exit_lanes = |ol: LinkIx, cars: bool| -> Vec<LaneIx> {
            let v: Vec<LaneIx> = g.links[ol as usize].lanes.clone().filter(|l| !cars || car(l)).collect();
            if v.is_empty() { g.links[ol as usize].lanes.clone().collect() } else { v }
        };
        let start = out.len();
        let n = lanes.len();
        let mut push = |f: LaneIx, t: LaneIx, turn: Turn| {
            let dup = out[start..].iter().any(|x: &(usize, LaneIx, LaneIx, Turn)| x.1 == f && x.2 == t);
            if !dup && !g.lanes[f as usize].mask.and(g.lanes[t as usize].mask).is_empty() {
                out.push((ia, f, t, turn));
            }
        };
        let lateral = |f: LaneIx, t: LaneIx| {
            // Sideways distance between where a lane ends and where the next begins.
            let (a, b) = (&g.lanes[f as usize].path, &g.lanes[t as usize].path);
            (b.start() - a.end()).truncate().dot(left_of((a.end_dir() + b.start_dir()).normalize_or(a.end_dir()))).abs()
        };
        // Another stream runs into the same exit: feed only as many lanes as this approach has.
        let shared = |e: &(usize, LinkIx, f32)| ins.iter().any(|(a, _)| *a != ia && *a != e.0 && turn_angle(-j.arms[*a].dir, j.arms[e.0].dir).abs() < 0.9);
        // Zero: exit not shared. Otherwise this approach keeps to the left (1), right (-1) or middle (2) of it.
        let share = std::cell::Cell::new(0i8);
        let side = |e: &(usize, LinkIx, f32)| if !shared(e) { 0 } else if e.2 > 0.12 { 1 } else if e.2 < -0.12 { -1 } else { 2 };
        // Links two ordered lane groups one to one, spreading or narrowing by position.
        let zip = |from: &[LaneIx], to: &[LaneIx], turn: Turn, push: &mut dyn FnMut(LaneIx, LaneIx, Turn)| {
            if from.is_empty() || to.is_empty() {
                return;
            }
            let (a, b) = (from.len(), to.len());
            if a == b {
                from.iter().zip(to).for_each(|(f, t)| push(*f, *t, turn));
            } else if a < b {
                // Slide the group to the closest fit, then feed the spare lanes from the nearest edge lane.
                let k = (0..=b - a).min_by(|x, y| {
                    let c = |k: usize| (0..a).map(|i| lateral(from[i], to[i + k])).sum::<f32>();
                    c(*x).total_cmp(&c(*y))
                });
                let k = match share.get() {
                    1 => 0,
                    -1 => b - a,
                    _ => k.unwrap(),
                };
                for (i, t) in to.iter().enumerate().filter(|(i, _)| share.get() == 0 || (k..k + a).contains(i)) {
                    push(from[i.saturating_sub(k).min(a - 1)], *t, turn);
                }
            } else {
                let k = (0..=a - b).min_by(|x, y| {
                    let c = |k: usize| (0..b).map(|i| lateral(from[i + k], to[i])).sum::<f32>();
                    c(*x).total_cmp(&c(*y))
                });
                let k = k.unwrap();
                for (i, f) in from.iter().enumerate() {
                    push(*f, to[i.saturating_sub(k).min(b - 1)], turn);
                }
            }
        };
        let rule = |l: LaneIx| {
            let lane = &g.lanes[l as usize];
            if lane.arrows == 0 { None } else { Some(lane.arrows) }
        };
        let handmade = |l: LaneIx| node.links.iter().any(|x| x.from == (seg, g.lanes[l as usize].idx));

        // Hand-drawn connectors first.
        for l in &all {
            for link in node.links.iter().filter(|x| x.from == (seg, g.lanes[*l as usize].idx)) {
                if let Some(e) = exits.iter().find(|e| j.arms[e.0].seg == link.to.0)
                    && let Some(t) = g.links[e.1 as usize].lanes.clone().nth(link.to.1 as usize)
                {
                    push(*l, t, turn_of(e));
                }
            }
        }
        let auto: Vec<LaneIx> = lanes.iter().copied().filter(|l| !handmade(*l)).collect();
        if !auto.is_empty() {
            let any_rule = auto.iter().any(|l| rule(*l).is_some());
            let real: Vec<_> = exits.iter().filter(|e| e.0 != ia).collect();
            let total: usize = real.iter().map(|e| exit_lanes(e.1, true).len()).sum();
            let gentle = real.len() > 1 && real.iter().all(|e| e.2.abs() < 0.9);
            // Streams of other approaches running the same way towards the same exit.
            let merging: Vec<&(usize, LinkIx)> = if real.len() == 1 { ins.iter().filter(|(a, _)| *a != real[0].0 && turn_angle(-j.arms[*a].dir, j.arms[real[0].0].dir).abs() < 0.9).collect() } else { vec![] };
            let merge_total: usize = merging.iter().map(|(_, l)| exit_lanes(*l, true).len()).sum();
            if any_rule {
                for e in exits {
                    let turn = turn_of(e);
                    share.set(side(e));
                    let from: Vec<LaneIx> = auto.iter().copied().filter(|l| rule(*l).is_none_or(|r| r & turn.bit() != 0)).collect();
                    let to = exit_lanes(e.1, true);
                    self.turn_group(&from, &to, turn, &zip, &mut push);
                }
            } else if gentle && total == n {
                // Diverge with lanes to spare for nobody: each branch takes its own lanes.
                let mut i = 0;
                for e in &real {
                    let to = exit_lanes(e.1, true);
                    zip(&auto[i.min(auto.len())..(i + to.len()).min(auto.len())], &to, turn_of(e), &mut push);
                    i += to.len();
                }
            } else if merging.len() > 1 && merge_total == exit_lanes(real[0].1, true).len() {
                // Merge with a lane for everyone: keep the streams side by side.
                let mut order: Vec<(f32, LinkIx)> = merging.iter().map(|(a, l)| (turn_angle(j.arms[real[0].0].dir, -j.arms[*a].dir), *l)).collect();
                // A stream pointing further right comes from the left.
                order.sort_by(|a, b| a.0.total_cmp(&b.0));
                let mut i = 0;
                for (_, l) in order {
                    let c = exit_lanes(l, true).len();
                    if l == il {
                        zip(&auto, &exit_lanes(real[0].1, true)[i..i + c], turn_of(real[0]), &mut push);
                    }
                    i += c;
                }
            } else if real.len() <= 1 {
                for e in exits {
                    let to = exit_lanes(e.1, true);
                    share.set(side(e));
                    if e.0 == ia && real.is_empty() {
                        // Nowhere to go but back: lanes turn side by side.
                        auto.iter().enumerate().for_each(|(i, f)| push(*f, to[i.min(to.len() - 1)], Turn::UTurn));
                    } else if e.0 == ia {
                        push(*auto.last().unwrap(), *to.last().unwrap(), Turn::UTurn);
                    } else {
                        zip(&auto, &to, turn_of(e), &mut push);
                    }
                }
            } else {
                let kinds: Vec<Turn> = exits.iter().map(turn_of).collect();
                let has = |t: Turn| kinds.contains(&t);
                let m = auto.len();
                let ring_exit = self.net.road(seg).class == RoadClass::Ring;
                for (e, turn) in exits.iter().zip(&kinds) {
                    let to = exit_lanes(e.1, true);
                    share.set(side(e));
                    let from: Vec<LaneIx> = match turn {
                        Turn::Ahead => {
                            let hi = if m >= 3 && has(Turn::Right) { m - 1 } else { m };
                            let lo = if m >= 4 && has(Turn::Left) && has(Turn::Right) { 1 } else { 0 };
                            auto[lo..hi].to_vec()
                        }
                        Turn::Left => {
                            let c = if !has(Turn::Ahead) { m.div_ceil(2) } else if ring_exit { to.len().min(m) } else { 1 };
                            auto[..c].to_vec()
                        }
                        Turn::Right => {
                            let c = if !has(Turn::Ahead) { (m / 2).max(1) } else if m >= 5 && to.len() >= 2 { 2 } else { 1 };
                            auto[m - c..].to_vec()
                        }
                        Turn::UTurn => vec![auto[m - 1]],
                    };
                    self.turn_group(&from, &to, *turn, &zip, &mut push);
                }
            }
        }
        // A lane left without an exit follows its neighbour.
        for (i, l) in auto.iter().enumerate() {
            if out[start..].iter().any(|x| x.1 == *l) {
                continue;
            }
            let near = (0..auto.len()).filter(|k| *k != i).min_by_key(|k| k.abs_diff(i)).and_then(|k| out[start..].iter().rev().find(|x| x.1 == auto[k]).copied());
            if let Some((_, _, t, turn)) = near {
                let lanes = &g.links[g.lanes[t as usize].link as usize].lanes;
                let t = if i > 0 && t + 1 < lanes.end && car(&(t + 1)) { t + 1 } else { t };
                out.push((ia, *l, t, turn));
            }
        }
        let mut push = |f: LaneIx, t: LaneIx, turn: Turn| {
            if !g.lanes[f as usize].mask.and(g.lanes[t as usize].mask).is_empty() {
                out.push((ia, f, t, turn));
            }
        };
        // Reserved lanes (bus, taxi): straight on into a reserved lane if there is one, plus turns.
        for l in all.iter().copied().filter(|l| !car(l) && !general.is_empty() && !handmade(*l)) {
            let kerb = g.lanes[l as usize].idx == 0;
            for e in exits.iter().filter(|e| e.0 != ia) {
                let turn = turn_of(e);
                let to: Vec<LaneIx> = g.links[e.1 as usize].lanes.clone().collect();
                let best = to.iter().copied().filter(|t| !car(t)).min_by(|a, b| lateral(l, *a).total_cmp(&lateral(l, *b)));
                let t = match turn {
                    Turn::Left if !kerb => continue,
                    Turn::Right if kerb => continue,
                    Turn::Left => best.unwrap_or(to[0]),
                    Turn::Right => best.unwrap_or(*to.last().unwrap()),
                    _ => best.unwrap_or_else(|| to.iter().copied().min_by(|a, b| lateral(l, *a).total_cmp(&lateral(l, *b))).unwrap()),
                };
                push(l, t, turn);
            }
        }
        // Rules and hand-drawn lanes can still leave one with nowhere to go: it takes the exit most nearly ahead that it may use.
        for l in all.iter().copied() {
            if out[start..].iter().any(|x| x.1 == l) {
                continue;
            }
            let mask = g.lanes[l as usize].mask;
            let ways = exits.iter().filter(|e| e.0 != ia).flat_map(|e| g.links[e.1 as usize].lanes.clone().map(move |t| (e, t))).filter(|(_, t)| !mask.and(g.lanes[*t as usize].mask).is_empty());
            if let Some((e, t)) = ways.min_by(|a, b| (a.0.2.abs(), lateral(l, a.1)).partial_cmp(&(b.0.2.abs(), lateral(l, b.1))).unwrap()) {
                out.push((ia, l, t, turn_of(e)));
            }
        }
    }

    fn turn_group(&self, from: &[LaneIx], to: &[LaneIx], turn: Turn, zip: &dyn Fn(&[LaneIx], &[LaneIx], Turn, &mut dyn FnMut(LaneIx, LaneIx, Turn)), push: &mut dyn FnMut(LaneIx, LaneIx, Turn)) {
        if from.is_empty() || to.is_empty() {
            return;
        }
        let (a, b) = (from.len(), to.len());
        match turn {
            Turn::Ahead => {
                if a <= b {
                    zip(from, to, turn, push)
                } else {
                    // More lanes than the exit has: the spare kerb lanes merge.
                    from.iter().enumerate().for_each(|(i, f)| push(*f, to[i.saturating_sub(a - b)], turn));
                }
            }
            Turn::Left => from.iter().enumerate().for_each(|(i, f)| push(*f, to[i.min(b - 1)], turn)),
            _ => from.iter().rev().enumerate().for_each(|(i, f)| push(*f, to[b - 1 - i.min(b - 1)], turn)),
        }
    }
}

/// Free kerbside parking spaces on a segment, both sides.
pub fn parking_spaces(net: &Network, s: SegId, len: f32) -> u32 {
    if net.seg(s).parking_removed {
        return 0;
    }
    net.road(s).strips.iter().filter(|x| x.kind == StripKind::Parking).count() as u32 * (len / 6.5) as u32
}

/// Roads arrive but none leaves.
pub fn no_way_out(g: &LaneGraph, j: &Junction) -> bool {
    !j.arms.iter().any(|a| g.seg(a.seg).is_some_and(|s| s.links[(a.end == 1) as usize] != NO_IX))
}

/// Problems that would leave drivers stuck, in plain words.
pub fn faults(g: &LaneGraph, net: &Network) -> Vec<String> {
    let mut v = Vec::new();
    for (i, l) in g.lanes.iter().enumerate() {
        if !(l.len.is_finite() && l.len > 0.0) {
            v.push(format!("lane {i} has no length"));
        }
        let link = &g.links[l.link as usize];
        let node = net.node(link.to);
        // A one-way road may simply end at the edge of a template; that is a port, not a fault.
        // Nor is a place where only one-way roads arrive: the player is warned about that separately.
        if l.conns.is_empty() && node.segs().len() > 1 && !g.junction(link.to).is_some_and(|j| no_way_out(g, j)) {
            v.push(format!("lane {} of {:?} ({}) at {:?} leads nowhere", l.idx, l.seg, net.road(l.seg).id, node.pos));
        }
        for c in &l.conns {
            let c = &g.conns[*c as usize];
            if l.mask.and(g.lanes[c.to as usize].mask).is_empty() {
                v.push(format!("lane {i} joins a lane its traffic may not use"));
            }
        }
    }
    for (i, c) in g.conns.iter().enumerate() {
        for x in &c.conflicts {
            if !g.conns[x.other as usize].conflicts.iter().any(|y| y.other == i as ConnIx) {
                v.push(format!("conflict between {i} and {} is one-sided", x.other));
            }
        }
    }
    v
}
