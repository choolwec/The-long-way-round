//! Road network: nodes and segments, with an undo journal (C8, C12 storage).
use crate::roads::{RoadIx, RoadLib, RoadType};
use crate::terrain::Terrain;
use lwr_core::geom::turn_angle;
use lwr_core::*;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Owner {
    /// Built and kept by the authority; the player cannot edit it.
    Authority,
    /// Authored trunk roads; the player may change them.
    Skeleton,
    #[default]
    Player,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Sign {
    #[default]
    Auto,
    Major,
    GiveWay,
    Stop,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub enum Merge {
    /// The minor stream waits for a gap.
    #[default]
    Yield,
    /// Streams take turns.
    Zipper,
    /// A signal lets one vehicle go every so many seconds.
    Meter(f32),
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Stage {
    /// Which approaches go, and for which turns.
    pub moves: Vec<(SegId, TurnMask)>,
    pub green: f32,
    pub min: f32,
    pub max: f32,
    /// People cross during this stage.
    pub walk: bool,
}
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct SignalPlan {
    pub stages: Vec<Stage>,
    /// Extends and cuts greens from detected traffic; otherwise fixed times.
    pub actuated: bool,
    pub offset: f32,
    pub bus_priority: bool,
}
/// Amber and all red after each green, near enough for keeping step.
const CHANGE: f32 = 4.5;
impl SignalPlan {
    fn time(&self) -> f32 {
        self.stages.iter().map(|s| s.green + CHANGE).sum()
    }
    /// A plan on a green wave keeps its cycle when a stage comes or goes: the street's stage takes up the difference.
    fn keep_time(&mut self, was: f32) {
        let now = self.time();
        if self.offset > 0.0
            && let Some(s) = self.stages.first_mut()
        {
            s.green = (s.green + was - now).max(8.0);
        }
    }
    pub fn cycle(&self, t: &Tuning) -> f32 {
        self.stages.iter().map(|s| s.green + t.amber + t.all_red).sum()
    }
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub enum Control {
    /// Priority worked out from road class and shape.
    #[default]
    Auto,
    AllWayStop,
    Signals(SignalPlan),
}

/// A hand-drawn lane connector: (road in, lane) to (road out, lane).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct LaneLink {
    pub from: (SegId, u8),
    pub to: (SegId, u8),
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Node {
    pub pos: Vec2,
    /// Metres above the ground.
    pub elev: f32,
    pub control: Control,
    pub merge: Merge,
    /// Length of the junction's merge taper; None is worked out from the shape.
    pub taper: Option<f32>,
    pub keep_clear: bool,
    pub allow_uturn: bool,
    /// People cross here.
    pub crossing: bool,
    pub bans: Vec<(SegId, SegId)>,
    /// Replaces the automatic connectors of every lane it mentions.
    pub links: Vec<LaneLink>,
    pub group: Option<GroupId>,
    pub(crate) segs: Vec<SegId>,
}
impl Node {
    pub fn segs(&self) -> &[SegId] {
        &self.segs
    }
    pub(crate) fn swap_seg(&mut self, old: SegId, new: SegId) {
        let f = |s: &mut SegId| {
            if *s == old {
                *s = new
            }
        };
        self.bans.iter_mut().for_each(|(a, b)| {
            f(a);
            f(b)
        });
        self.links.iter_mut().for_each(|l| {
            f(&mut l.from.0);
            f(&mut l.to.0)
        });
        if let Control::Signals(p) = &mut self.control {
            p.stages.iter_mut().for_each(|s| s.moves.iter_mut().for_each(|(a, _)| f(a)));
        }
    }
    fn forget_seg(&mut self, s: SegId) {
        self.segs.retain(|x| *x != s);
        self.bans.retain(|(a, b)| *a != s && *b != s);
        self.links.retain(|l| l.from.0 != s && l.to.0 != s);
        if let Control::Signals(p) = &mut self.control {
            let was = p.time();
            p.stages.iter_mut().for_each(|st| st.moves.retain(|(a, _)| *a != s));
            p.stages.retain(|st| st.walk || !st.moves.is_empty());
            p.keep_time(was);
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct LaneRule {
    pub arrows: Option<TurnMask>,
    pub mask: Option<ClassMask>,
    /// Hours during which `mask` applies; always when None.
    pub hours: Option<(u8, u8)>,
    /// Length of solid line to the right-hand neighbour, measured back from the stop line.
    pub solid: Option<f32>,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct End {
    pub sign: Sign,
    /// Distance before the junction at which drivers pick their turn lane.
    pub choice: Option<f32>,
    /// Advance sign gantry: more drivers choose early.
    pub gantry: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct TollGate {
    /// Kwacha per class.
    pub price: [f32; 9],
    /// Booth lanes stop vehicles; free-flow lanes do not.
    pub booths: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Ban {
    /// Classes kept out.
    pub deny: ClassMask,
    pub hours: Option<(u8, u8)>,
    /// Rule that made it, so it can be lifted; 0 is the player's own.
    pub source: u32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Segment {
    pub a: NodeId,
    pub b: NodeId,
    pub curve: Bezier,
    pub road: RoadIx,
    pub structure: Structure,
    pub owner: Owner,
    /// km/h; the road type's own limit when None.
    pub limit: Option<f32>,
    pub no_overtaking: bool,
    pub toll: Option<TollGate>,
    pub bans: Vec<Ban>,
    /// Rules per lane: forward lanes from the kerb, then backward lanes from the kerb.
    pub rules: Vec<LaneRule>,
    /// At node a and node b.
    pub ends: [End; 2],
    pub parking_removed: bool,
    pub name: u32,
    pub built: f32,
}
impl Segment {
    pub fn other(&self, n: NodeId) -> NodeId {
        if self.a == n { self.b } else { self.a }
    }
    /// Direction leaving node `n` along the segment.
    pub fn dir_from(&self, n: NodeId) -> Vec2 {
        if self.a == n { self.curve.dir(0.0) } else { -self.curve.dir(1.0) }
    }
    pub fn end_ix(&self, n: NodeId) -> usize {
        if self.a == n { 0 } else { 1 }
    }
}

#[derive(Clone, Debug, Default)]
struct Journal {
    nodes: BTreeMap<NodeId, Option<Node>>,
    segs: BTreeMap<SegId, Option<Segment>>,
}
/// Everything needed to reverse one player action.
#[derive(Clone, Debug, Default)]
pub struct Undo(Journal, Left);
/// The shape in which an action left everything it touched.
#[derive(Clone, Debug, Default, PartialEq)]
struct Left {
    nodes: BTreeMap<NodeId, Option<(Vec2, f32, Vec<SegId>)>>,
    segs: BTreeMap<SegId, Option<(NodeId, NodeId, [Vec2; 4], RoadIx)>>,
}
impl Undo {
    pub fn is_empty(&self) -> bool {
        self.0.nodes.is_empty() && self.0.segs.is_empty()
    }
    pub fn touched_nodes(&self) -> impl Iterator<Item = NodeId> + '_ {
        self.0.nodes.keys().copied()
    }
    pub fn touched_segs(&self) -> impl Iterator<Item = SegId> + '_ {
        self.0.segs.keys().copied()
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Network {
    nodes: Slab<NodeId, Node>,
    segs: Slab<SegId, Segment>,
    pub lib: RoadLib,
    next_name: u32,
    next_group: u32,
    #[serde(skip)]
    journal: Option<Journal>,
}

impl Network {
    pub fn nodes(&self) -> &Slab<NodeId, Node> {
        &self.nodes
    }
    pub fn segs(&self) -> &Slab<SegId, Segment> {
        &self.segs
    }
    pub fn node(&self, n: NodeId) -> &Node {
        &self.nodes[n]
    }
    pub fn seg(&self, s: SegId) -> &Segment {
        &self.segs[s]
    }
    pub fn road(&self, s: SegId) -> &RoadType {
        self.lib.get(self.segs[s].road)
    }
    pub fn limit(&self, s: SegId) -> f32 {
        self.segs[s].limit.unwrap_or(self.road(s).speed)
    }

    // ----- undo -----
    pub fn begin(&mut self) {
        self.journal = Some(Journal::default());
    }
    pub fn commit(&mut self) -> Undo {
        let j = self.journal.take().unwrap_or_default();
        let left = self.shape_of(&j);
        Undo(j, left)
    }
    fn shape_of(&self, j: &Journal) -> Left {
        Left {
            nodes: j
                .nodes
                .keys()
                .map(|n| {
                    let shape = self.nodes.get(*n).map(|x| {
                        let mut s = x.segs.clone();
                        s.sort();
                        (x.pos, x.elev, s)
                    });
                    (*n, shape)
                })
                .collect(),
            segs: j.segs.keys().map(|s| (*s, self.segs.get(*s).map(|x| (x.a, x.b, x.curve.0, x.road)))).collect(),
        }
    }
    /// Whether nothing the action touched has changed shape since, so that it can be reversed.
    pub fn can_revert(&self, u: &Undo) -> bool {
        self.shape_of(&u.0) == u.1
    }
    /// Keeps the slots of these actions free, so that whatever they removed can come back.
    pub fn hold<'a>(&mut self, u: impl Iterator<Item = &'a Undo> + Clone) {
        self.segs.hold(u.clone().flat_map(|u| u.0.segs.keys().copied()));
        self.nodes.hold(u.flat_map(|u| u.0.nodes.keys().copied()));
    }
    /// Reverses an action and returns the action that would redo it.
    pub fn revert(&mut self, u: Undo) -> Undo {
        self.begin();
        // Clear every slot first: an old and a new object may share one.
        for id in u.0.segs.keys() {
            self.log_seg(*id);
            self.segs.remove(*id);
        }
        for id in u.0.nodes.keys() {
            self.log_node(*id);
            self.nodes.remove(*id);
        }
        for (id, old) in u.0.segs {
            if let Some(s) = old {
                self.segs.restore(id, s);
            }
        }
        for (id, old) in u.0.nodes {
            if let Some(n) = old {
                self.nodes.restore(id, n);
            }
        }
        self.commit()
    }
    pub fn rollback(&mut self) {
        let u = self.commit();
        self.revert(u);
    }
    fn log_node(&mut self, n: NodeId) {
        let old = self.nodes.get(n).cloned();
        if let Some(j) = &mut self.journal {
            j.nodes.entry(n).or_insert(old);
        }
    }
    fn log_seg(&mut self, s: SegId) {
        let old = self.segs.get(s).cloned();
        if let Some(j) = &mut self.journal {
            j.segs.entry(s).or_insert(old);
        }
    }

    /// Gives every road that arrives at signals a green, where work has left one without.
    pub fn light_all(&mut self) {
        let ids: Vec<NodeId> = self.journal.iter().flat_map(|j| j.nodes.keys().copied()).collect();
        ids.into_iter().for_each(|n| self.light(n));
    }
    pub fn light(&mut self, n: NodeId) {
        let Some(node) = self.nodes.get(n) else { return };
        let Control::Signals(p) = &node.control else { return };
        let dark: Vec<SegId> = node.segs.iter().copied().filter(|s| self.road(*s).count(self.segs[*s].b == n) > 0 && !p.stages.iter().any(|t| t.moves.iter().any(|m| m.0 == *s))).collect();
        if dark.is_empty() && p.stages.iter().all(|t| t.moves.iter().all(|m| node.segs.contains(&m.0))) {
            return;
        }
        let dirs: BTreeMap<SegId, Vec2> = node.segs.iter().map(|s| (*s, self.segs[*s].dir_from(n))).collect();
        let Control::Signals(p) = &mut self.edit_node(n).control else { return };
        let was = p.time();
        p.stages.iter_mut().for_each(|t| t.moves.retain(|m| dirs.contains_key(&m.0)));
        for s in dark {
            // With the road opposite if there is one, otherwise in a stage of its own.
            let facing = p.stages.iter_mut().filter(|t| !t.walk).find_map(|t| {
                let m = t.moves.iter().find(|m| lwr_core::geom::turn_angle(dirs[&m.0], dirs[&s]).abs() > 2.4)?.1;
                (t.moves.len() == 1).then_some((t, m))
            });
            match facing {
                Some((t, m)) => t.moves.push((s, m | 0b111)),
                None => p.stages.push(Stage { moves: vec![(s, TURNS_ALL)], green: 15.0, min: 6.0, max: 35.0, walk: false }),
            }
        }
        p.stages.retain(|t| t.walk || !t.moves.is_empty());
        p.keep_time(was);
    }

    // ----- changes -----
    pub fn add_node(&mut self, pos: Vec2, elev: f32) -> NodeId {
        let id = self.nodes.insert(Node { pos, elev, ..Default::default() });
        if let Some(j) = &mut self.journal {
            j.nodes.entry(id).or_insert(None);
        }
        id
    }
    pub fn edit_node(&mut self, n: NodeId) -> &mut Node {
        self.log_node(n);
        &mut self.nodes[n]
    }
    pub fn edit_seg(&mut self, s: SegId) -> &mut Segment {
        self.log_seg(s);
        &mut self.segs[s]
    }
    pub fn new_name(&mut self) -> u32 {
        self.next_name += 1;
        self.next_name
    }
    pub fn new_group(&mut self) -> GroupId {
        self.next_group += 1;
        lwr_core::slab::Key::new(self.next_group, 1)
    }
    pub fn add_seg(&mut self, a: NodeId, b: NodeId, curve: Bezier, road: RoadIx, owner: Owner) -> SegId {
        let name = self.new_name();
        let id = self.segs.insert(Segment { a, b, curve, road, structure: Structure::Ground, owner, limit: None, no_overtaking: false, toll: None, bans: vec![], rules: vec![], ends: Default::default(), parking_removed: false, name, built: 0.0 });
        if let Some(j) = &mut self.journal {
            j.segs.entry(id).or_insert(None);
        }
        self.edit_node(a).segs.push(id);
        self.edit_node(b).segs.push(id);
        id
    }
    /// Removes a segment, and its end nodes if nothing else uses them.
    pub fn remove_seg(&mut self, s: SegId) {
        self.log_seg(s);
        let Some(seg) = self.segs.remove(s) else { return };
        for n in [seg.a, seg.b] {
            if self.nodes.contains(n) {
                self.edit_node(n).forget_seg(s);
                if self.nodes[n].segs.is_empty() {
                    self.log_node(n);
                    self.nodes.remove(n);
                }
            }
        }
    }
    /// Cuts a segment at curve parameter `t`. The first part keeps the old id.
    pub fn split(&mut self, s: SegId, t: f32) -> (NodeId, SegId) {
        let old = self.segs[s].clone();
        let (l, r) = old.curve.split(t);
        let elev = self.nodes[old.a].elev * (1.0 - t) + self.nodes[old.b].elev * t;
        let n = self.add_node(l.0[3], elev);
        let mut second = old.clone();
        second.a = n;
        second.curve = r;
        second.toll = None;
        second.ends[0] = End::default();
        let id = self.segs.insert(second);
        if let Some(j) = &mut self.journal {
            j.segs.entry(id).or_insert(None);
        }
        let first = self.edit_seg(s);
        first.b = n;
        first.curve = l;
        first.ends[1] = End::default();
        let far = self.edit_node(old.b);
        if let Some(x) = far.segs.iter_mut().rev().find(|x| **x == s) {
            *x = id;
        }
        far.swap_seg(s, id);
        let mid = self.edit_node(n);
        mid.segs = vec![s, id];
        (n, id)
    }
    /// Makes one junction of two: every road at `gone` ends at `keep` instead, and a road between the two goes.
    pub fn weld(&mut self, keep: NodeId, gone: NodeId) {
        let Some(old) = self.nodes.get(gone).cloned() else { return };
        if keep == gone {
            return;
        }
        for s in &old.segs {
            if self.segs[*s].other(gone) == keep || self.segs[*s].a == self.segs[*s].b {
                self.remove_seg(*s);
            }
        }
        let Some(old) = self.nodes.get(gone).cloned() else { return };
        let to = self.nodes[keep].pos;
        for s in &old.segs {
            let g = self.edit_seg(*s);
            let straight = g.curve.is_straight();
            if g.a == gone {
                let d = to - g.curve.0[0];
                g.a = keep;
                g.curve.0[0] = to;
                g.curve.0[1] += d;
            } else {
                let d = to - g.curve.0[3];
                g.b = keep;
                g.curve.0[3] = to;
                g.curve.0[2] += d;
            }
            if straight {
                g.curve = Bezier::line(g.curve.0[0], g.curve.0[3]);
            }
        }
        let k = self.edit_node(keep);
        if k.segs.is_empty() || matches!(k.control, Control::Auto) {
            k.control = old.control;
        }
        k.segs.extend(&old.segs);
        k.bans.extend(old.bans);
        k.links.extend(old.links);
        k.crossing |= old.crossing;
        self.log_node(gone);
        self.nodes.remove(gone);
    }
    /// Joins two collinear segments of the same type that meet at a plain node.
    pub fn heal(&mut self, n: NodeId) -> bool {
        let Some(node) = self.nodes.get(n) else { return false };
        let [s1, s2] = node.segs[..] else { return false };
        if s1 == s2 || node.group.is_some() {
            return false;
        }
        let (x, y) = (&self.segs[s1], &self.segs[s2]);
        if x.b != n || y.a != n || x.road != y.road || x.structure != y.structure || x.owner != y.owner || x.a == y.b || !x.curve.is_straight() || !y.curve.is_straight() || turn_angle(x.curve.dir(1.0), y.curve.dir(0.0)).abs() > 0.02 || x.limit != y.limit || x.bans != y.bans || x.toll.is_some() || y.toll.is_some() {
            return false;
        }
        let y = y.clone();
        self.log_seg(s2);
        self.segs.remove(s2);
        let first = self.edit_seg(s1);
        first.curve = Bezier::line(first.curve.0[0], y.curve.0[3]);
        first.b = y.b;
        first.ends[1] = y.ends[1];
        let far = self.edit_node(y.b);
        if let Some(e) = far.segs.iter_mut().find(|e| **e == s2) {
            *e = s1;
        }
        far.swap_seg(s2, s1);
        self.log_node(n);
        self.nodes.remove(n);
        true
    }

    // ----- shape -----
    pub fn node_z(&self, t: &Terrain, n: NodeId) -> f32 {
        let n = &self.nodes[n];
        t.road_height(n.pos) + n.elev
    }
    /// Centre line with height.
    pub fn centre(&self, t: &Terrain, s: SegId) -> Path {
        let g = &self.segs[s];
        let (za, zb) = (self.node_z(t, g.a), self.node_z(t, g.b));
        let (ea, eb) = (self.nodes[g.a].elev, self.nodes[g.b].elev);
        let len = g.curve.length();
        let straight = g.curve.is_straight();
        let n = ((len / if straight { 12.0 } else { 5.0 }).ceil() as usize).clamp(1, 120);
        let p = Path::flat((0..=n).map(|i| g.curve.at(i as f32 / n as f32)));
        let l = p.len();
        p.map_z(|d, q| {
            let u = d / l;
            let sm = u * u * (3.0 - 2.0 * u);
            let ground = t.road_height(q.truncate());
            match g.structure {
                Structure::Ground => ground + ea + (eb - ea) * sm,
                Structure::Bridge => (za + (zb - za) * sm).max(if ea.min(eb) < 0.5 { crate::terrain::WATER_LEVEL + 1.6 } else { f32::MIN }),
                Structure::Tunnel => {
                    let ramp = (d.min(l - d) / 60.0).clamp(0.0, 1.0);
                    let r = ramp * ramp * (3.0 - 2.0 * ramp);
                    (za + (zb - za) * sm).min(t.height(q.truncate()) - 8.0) * r + (za + (zb - za) * sm) * (1.0 - r)
                }
            }
        })
    }
    /// Checks internal links; used by tests and after loading.
    pub fn check(&self) -> Result<(), String> {
        for (id, s) in self.segs.iter() {
            for (n, p) in [(s.a, s.curve.0[0]), (s.b, s.curve.0[3])] {
                let node = self.nodes.get(n).ok_or(format!("{id:?} refers to a missing node"))?;
                if !node.segs.contains(&id) {
                    return Err(format!("{n:?} does not list {id:?}"));
                }
                if node.pos.distance(p) > 0.6 {
                    return Err(format!("{id:?} ends {} m from its node", node.pos.distance(p)));
                }
            }
        }
        for (id, n) in self.nodes.iter() {
            if n.segs.is_empty() || n.segs.iter().any(|s| !self.segs.contains(*s)) {
                return Err(format!("{id:?} has a missing segment"));
            }
        }
        Ok(())
    }
}

/// Fictional road names, made from the name number.
pub fn road_name(name: u32, seed: u64, class: crate::roads::RoadClass) -> String {
    use crate::roads::RoadClass::*;
    const A: [&str; 40] = ["Mwanza", "Chilenga", "Kapiri", "Lufwa", "Mulenje", "Nsanka", "Kalamo", "Chipende", "Mutale", "Lubani", "Musenga", "Kafwala", "Ndola Gate", "Mubanga", "Chisomo", "Lweni", "Katongo", "Mwila", "Jacaranda", "Mopane", "Baobab", "Msasa", "Kingfisher", "Fish Eagle", "Lechwe", "Kudu", "Sable", "Acacia", "Marula", "Mukwa", "Old Mill", "Station", "Market", "Harbour", "Cathedral", "Quarry", "Copper", "Millers", "Lakeview", "Independence"];
    let h = hash2(seed, name as u64);
    let b = match class {
        Motorway => return format!("M{} Motorway", 1 + name % 3),
        Arterial => ["Road", "Avenue", "Way"][(h >> 8) as usize % 3],
        Rural => ["Road", "Lane"][(h >> 8) as usize % 2],
        Ramp | Ring => return "Slip road".into(),
        _ => ["Street", "Road", "Close", "Crescent", "Drive"][(h >> 8) as usize % 5],
    };
    format!("{} {b}", A[h as usize % A.len()])
}
