//! What the player is holding, and turning clicks on the ground into work on the network.
use crate::settings::Act;
use lwr_city::Game;
use lwr_city::edit::Quote;
use lwr_core::geom::{cross, left_of, rotate, turn_angle};
use lwr_core::*;
use lwr_world::edit::{self, Anchor, Blueprint, Built, RoadPlan};
use lwr_world::shape;
use lwr_world::template::{self, Params, Template};
use lwr_world::{Network, RoadIx, Terrain};
use std::sync::Arc;

/// One piece of work, kept as data so that the preview and the real thing cannot differ.
#[derive(Clone, Debug)]
pub enum Op {
    Road(RoadPlan),
    Grid { corner: Vec2, u: Vec2, v: Vec2, blocks: (usize, usize), road: RoadIx },
    Beside { along: Vec<SegId>, road: RoadIx, offset: f32, reverse: bool },
    Place { template: &'static Template, params: Params, at: Vec2, replace: Option<NodeId> },
    /// `turn` lists one-way roads that are to run the other way.
    Change { segs: Vec<SegId>, road: RoadIx, turn: Vec<SegId> },
    Remove(Vec<SegId>),
    /// A new place and, if given, a new height.
    Move(NodeId, Vec2, Option<f32>),
    Bend(SegId, Vec2),
    Design { design: Arc<Blueprint>, at: Vec2, angle: f32 },
}
impl Op {
    pub fn name(&self) -> String {
        match self {
            Self::Road(_) => "Road".into(),
            Self::Grid { .. } => "Street grid".into(),
            Self::Beside { .. } => "Parallel road".into(),
            Self::Place { template, .. } => template.name.clone(),
            Self::Change { .. } => "Change of road type".into(),
            Self::Remove(_) => "Demolition".into(),
            Self::Move(_, _, None) => "Moving a junction".into(),
            Self::Move(..) => "Height of a junction".into(),
            Self::Bend(..) => "Bending a road".into(),
            Self::Design { design, .. } => design.name.clone(),
        }
    }
    pub fn apply(&self, net: &mut Network, terrain: &Terrain, tuning: &Tuning) -> Result<Built, String> {
        match self {
            Self::Road(p) => edit::build_road(net, terrain, p),
            Self::Grid { corner, u, v, blocks, road } => edit::build_grid(net, terrain, *corner, *u, *v, *blocks, *road),
            Self::Beside { along, road, offset, reverse } => edit::build_parallel(net, terrain, along, *road, *offset, *reverse),
            Self::Place { template, params, at, replace } => shape::place_joined(net, terrain, tuning, template, params, *at, *replace),
            Self::Change { segs, road, turn } => {
                let mut b = Built::default();
                for s in segs {
                    let same = net.segs().get(*s).is_some_and(|x| x.road == *road);
                    if !(same && turn.contains(s)) {
                        b.cost += edit::upgrade(net, *s, *road)?;
                    }
                    if turn.contains(s) {
                        edit::reverse(net, *s)?;
                    }
                    b.segs.push(*s);
                }
                Ok(b)
            }
            Self::Remove(segs) => {
                edit::remove_all(net, segs)?;
                Ok(Built::default())
            }
            Self::Move(n, to, elev) => shape::move_node(net, terrain, *n, *to, *elev),
            Self::Bend(s, to) => shape::bend(net, terrain, *s, *to),
            Self::Design { design, at, angle } => design.place(net, terrain, *at, *angle),
        }
    }
}

/// How the planned work will look.
#[derive(Clone, Debug)]
pub struct Ghost {
    pub path: Path,
    pub half: f32,
    pub structure: Structure,
}
#[derive(Clone, Debug, Default)]
pub struct Preview {
    pub ghosts: Vec<Ghost>,
    /// Roads that make room for the work.
    pub gone: Vec<Ghost>,
    /// Only the size of what is in hand, before anything has been clicked.
    pub sample: bool,
    pub quote: Quote,
    pub trouble: Option<String>,
    /// Steepest part, as a share.
    pub grade: f32,
    /// Tightest bend, metres.
    pub radius: Option<f32>,
}
fn steepest(v: &[Ghost]) -> f32 {
    v.iter().filter(|g| g.structure == Structure::Ground).flat_map(|g| g.path.points().windows(2)).map(|w| (w[1].z - w[0].z).abs() / w[0].truncate().distance(w[1].truncate()).max(2.0)).fold(0.0, f32::max)
}
pub fn ghosts(net: &Network, terrain: &Terrain, segs: &[SegId]) -> Vec<Ghost> {
    segs.iter().filter(|s| net.segs().contains(**s)).map(|s| Ghost { path: net.centre(terrain, *s), half: net.road(*s).half(), structure: net.seg(*s).structure }).collect()
}
fn on_ground(terrain: &Terrain, c: &Bezier, half: f32, elev: (f32, f32)) -> Ghost {
    let k = (c.length() / 8.0).ceil().clamp(1.0, 80.0);
    let path = Path::flat((0..=k as usize).map(|i| c.at(i as f32 / k)));
    let len = path.len().max(1.0);
    Ghost { path: path.map_z(|d, p| terrain.road_height(p.truncate()) + elev.0 + (elev.1 - elev.0) * d / len), half, structure: Structure::Ground }
}
/// The ground the work would take, for when it cannot be built as it is.
fn outline(g: &Game, op: &Op) -> Vec<Ghost> {
    let (net, land) = (&g.world.net, &g.world.terrain);
    let mut alone = Network::default();
    alone.lib = net.lib.clone();
    let made = match op {
        Op::Road(p) => {
            let (a, b) = (p.a.pos(net), p.b.pos(net));
            let c = p.bend.map_or(Bezier::line(a, b), |m| Bezier([a, a.lerp(m, 2.0 / 3.0), b.lerp(m, 2.0 / 3.0), b]));
            return vec![on_ground(land, &c, net.lib.get(p.road).half(), p.elev)];
        }
        Op::Beside { along, road, offset, .. } => return along.iter().filter_map(|s| g.graph.seg(*s)).map(|q| Ghost { path: q.centre.offset(*offset), half: net.lib.get(*road).half(), structure: Structure::Ground }).collect(),
        Op::Change { segs, road, .. } => return ghosts(net, land, segs).into_iter().map(|x| Ghost { half: net.lib.get(*road).half(), ..x }).collect(),
        Op::Place { template, params, at, replace } => {
            let at = replace.and_then(|n| net.nodes().get(n)).map_or(*at, |n| n.pos);
            template::place(&mut alone, &Terrain::flat(), &g.tuning, template, params, at, None).map(|p| p.segs)
        }
        Op::Design { design, at, angle } => design.place(&mut alone, &Terrain::flat(), *at, *angle).map(|b| b.segs),
        Op::Grid { corner, u, v, blocks, road } => edit::build_grid(&mut alone, &Terrain::flat(), *corner, *u, *v, *blocks, *road).map(|b| b.segs),
        Op::Remove(_) | Op::Move(..) | Op::Bend(..) => return vec![],
    };
    made.map(|segs| ghosts(&alone, land, &segs)).unwrap_or_default()
}
pub fn preview(g: &mut Game, op: &Op) -> Preview {
    let tuning = g.tuning.clone();
    let r = g.trial(|net, t| op.apply(net, t, &tuning), |net, t, b| {
        let bend = b.segs.iter().filter_map(|s| net.segs().get(*s)).filter(|s| !s.curve.is_straight()).map(|s| s.curve.min_radius()).min_by(f32::total_cmp);
        let grade = b.segs.iter().filter_map(|s| Some((*s, net.segs().get(*s)?))).filter(|(_, s)| s.structure != Structure::Ground).map(|(_, s)| (net.node_z(t, s.a) - net.node_z(t, s.b)).abs() / s.curve.length().max(1.0)).fold(0.0, f32::max);
        (ghosts(net, t, &b.segs), bend, grade)
    });
    match r {
        Ok((quote, (ghosts, radius, grade))) => {
            let trouble = (!g.money.can_pay(quote.total())).then(|| format!("This costs {}, more than the budget holds.", text::money(quote.total())));
            let gone = quote.taken.iter().map(|t| on_ground(&g.world.terrain, &t.curve, t.half, t.elev)).collect();
            Preview { grade: steepest(&ghosts).max(grade), ghosts, gone, quote, trouble, radius, sample: false }
        }
        Err(e) => Preview { trouble: Some(e), ghosts: outline(g, op), ..Default::default() },
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Line {
    Straight,
    /// One click for each bend; every piece runs on from the last.
    Smooth,
    Curve,
    Grid,
    Beside,
}
impl Line {
    pub const ALL: [Self; 5] = [Self::Straight, Self::Smooth, Self::Curve, Self::Grid, Self::Beside];
    pub fn name(self) -> &'static str {
        ["Straight", "Smooth", "Curve", "Grid", "Parallel"][self as usize]
    }
    pub fn text(self) -> &'static str {
        [
            "Click the start, then the end. Keep clicking to carry on.",
            "Click the start, then each place the road should pass. Every piece runs on from the last without a corner.",
            "Click the start, the point to bend towards, then the end.",
            "Click one corner, then the end of the first side, then the opposite side.",
            "Click a road to build another beside it.",
        ][self as usize]
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum Tool {
    Look,
    Road,
    Junction,
    Change,
    Move,
    Demolish,
    Buses,
    Designs,
}
impl Tool {
    pub const ALL: [(Self, Act); 8] = [(Self::Look, Act::Inspect), (Self::Road, Act::Road), (Self::Junction, Act::Junction), (Self::Change, Act::Change), (Self::Move, Act::Move), (Self::Demolish, Act::Demolish), (Self::Buses, Act::Transit), (Self::Designs, Act::Designs)];
    pub fn name(&self) -> &'static str {
        match self {
            Self::Look => "Look",
            Self::Road => "Roads",
            Self::Junction => "Junctions",
            Self::Change => "Change type",
            Self::Move => "Move",
            Self::Demolish => "Demolish",
            Self::Buses => "Buses",
            Self::Designs => "Designs",
        }
    }
    pub fn text(&self) -> &'static str {
        match self {
            Self::Look => "Click any vehicle, road, junction, building or stop to find out about it.",
            Self::Road => "Draw new roads. They join what they cross, pass over or under what is well above or below, and take the place of what they cover. Red shows what will go.",
            Self::Junction => "Choose a layout, then click an existing junction to rebuild it, or anywhere else. Roads in its way are cleared. Red shows what will go.",
            Self::Change => "Click a road to give it the chosen type. Hold the button and sweep to change several; one-way roads then follow your hand. Shift takes the whole street.",
            Self::Move => "Drag a junction to move it, or the middle of a road to bend it.",
            Self::Demolish => "Click a road to remove it, or hold the button and sweep over several. Shift takes the whole street. Council streets stay.",
            Self::Buses => "Click beside a road to place a stop, then join stops into a line.",
            Self::Designs => "Drag a box to copy roads as a design, or place a saved one.",
        }
    }
}

/// The settings and half-finished work of every tool.
pub struct Bench {
    /// Where something was just placed: nothing more is planned until the pointer has moved on.
    pub just: Option<Vec2>,
    pub tool: Tool,
    pub line: Line,
    pub road: RoadIx,
    pub class_tab: usize,
    /// Metres above the ground of the end being drawn.
    pub height: f32,
    pub from_height: f32,
    pub structure: Option<Structure>,
    pub snap_angle: bool,
    pub snap_roads: bool,
    pub points: Vec<(Anchor, f32)>,
    pub blocks: (usize, usize),
    pub offset: f32,
    pub reverse: bool,
    pub template: &'static Template,
    pub family_tab: usize,
    pub params: Params,
    pub design: Option<Arc<Blueprint>>,
    pub angle: f32,
    pub box_from: Option<Vec2>,
    pub dragging: Option<NodeId>,
    pub bending: Option<SegId>,
    /// Where the drag began, and how far the junction has been lifted.
    pub pressed: Vec2,
    pub lift: f32,
    /// The junction is being raised or lowered with keys, and a click builds it.
    pub by_key: bool,
    /// Roads swept over with the button held, and whether each runs against the hand.
    pub sweep: Vec<(SegId, bool)>,
    /// How near the pointer must be to a guide line, metres. Grows with the view.
    pub reach: f32,
    /// Lines the pointer is held to, for drawing.
    pub guides: Vec<(Vec2, Vec2)>,
    /// Angle between the road being drawn and the one it leaves.
    pub corner: Option<f32>,
    pub recent: Vec<RoadIx>,
    /// The way the player is looking.
    pub ahead: Vec2,
    /// The latest preview and what it was made for.
    pub shown: Preview,
    key: String,
}
impl Bench {
    pub fn new(g: &Game) -> Self {
        Self {
            tool: Tool::Look,
            line: Line::Straight,
            road: g.world.net.lib.ix("coll_2"),
            class_tab: 1,
            height: 0.0,
            from_height: 0.0,
            structure: None,
            snap_angle: true,
            snap_roads: true,
            points: vec![],
            blocks: (3, 3),
            offset: 24.0,
            reverse: true,
            template: template::find("r_2").unwrap(),
            family_tab: 1,
            params: Params::default(),
            design: None,
            angle: 0.0,
            box_from: None,
            dragging: None,
            bending: None,
            pressed: Vec2::ZERO,
            just: None,
            lift: 0.0,
            by_key: false,
            sweep: vec![],
            reach: 5.0,
            guides: vec![],
            corner: None,
            recent: vec![],
            ahead: Vec2::Y,
            shown: Default::default(),
            key: String::new(),
        }
    }
    pub fn take(&mut self, t: Tool) {
        if t == Tool::Junction && self.tool != t {
            // A height set for a bridge must not lift the next roundabout.
            self.height = 0.0;
        }
        self.tool = t;
        self.drop_work();
    }
    pub fn drop_work(&mut self) {
        self.points.clear();
        self.box_from = None;
        self.dragging = None;
        self.bending = None;
        self.lift = 0.0;
        self.by_key = false;
        self.sweep.clear();
        self.guides.clear();
        self.corner = None;
        self.shown = Default::default();
        self.key.clear();
        self.from_height = self.height;
    }
    /// Lets go of anything that is no longer there: the city changes, and undo takes roads away.
    pub fn tidy(&mut self, g: &Game) {
        let net = &g.world.net;
        let there = |a: &Anchor| match a {
            Anchor::Free(_) => true,
            Anchor::Node(n) => net.nodes().contains(*n),
            Anchor::Seg(s, _) => net.segs().contains(*s),
        };
        if !self.points.iter().all(|p| there(&p.0)) {
            self.points.clear();
            self.key.clear();
        }
        self.sweep.retain(|s| net.segs().contains(s.0));
        self.dragging = self.dragging.filter(|n| net.nodes().contains(*n));
        self.bending = self.bending.filter(|s| net.segs().contains(*s));
    }
    /// Nothing is half done.
    pub fn idle(&self) -> bool {
        self.points.is_empty() && self.box_from.is_none() && self.dragging.is_none() && self.bending.is_none() && self.sweep.is_empty()
    }
    pub fn pick_road(&mut self, i: RoadIx) {
        self.road = i;
        self.key.clear();
    }
    /// Remembers what was built last, newest first.
    pub fn used(&mut self, i: RoadIx) {
        self.recent.retain(|x| *x != i);
        self.recent.insert(0, i);
        self.recent.truncate(8);
    }
    pub fn choose(&mut self, t: &'static Template) {
        self.template = t;
        self.params.arms = t.arms.map_or(4, |a| a[0]);
        self.params.scale = t.size[0];
        self.params.roads.clear();
        self.key.clear();
    }

    /// Where a click at `p` would attach.
    pub fn anchor(&self, g: &Game, p: Vec2, free: bool) -> Anchor {
        self.aim(g, p, free).0
    }
    /// Where a click at `p` would attach, and the guide lines that decided it.
    pub fn aim(&self, g: &Game, p: Vec2, free: bool) -> (Anchor, Vec<(Vec2, Vec2)>) {
        let net = &g.world.net;
        let from = self.points.last().map(|a| a.0);
        // Drawing freely still joins a road when the pointer is right on it.
        if self.snap_roads {
            let a = Anchor::snap(net, &g.graph, p, if free { 1.0 } else { 9.0 });
            let level = match a {
                Anchor::Free(_) => f32::MAX,
                Anchor::Node(n) => net.node(n).elev,
                Anchor::Seg(s, t) => net.node(net.seg(s).a).elev * (1.0 - t) + net.node(net.seg(s).b).elev * t,
            };
            // A raised road passes over what lies below; it does not join it.
            // The open end of one is carried on from, whatever its height.
            let end = matches!(a, Anchor::Node(n) if net.node(n).segs().len() == 1);
            if (level - self.height).abs() < 2.5 || end {
                // Meet the road squarely when the pointer is near that point.
                if self.snap_angle && !free && let (Anchor::Seg(s, _), Some(o)) = (a, from) {
                    let o = o.pos(net);
                    let (t, q) = edit::nearest_on(&net.seg(s).curve, o);
                    if q.distance(p) < self.reach.max(net.road(s).half()) && (0.03..0.97).contains(&t) && q.distance(o) > 10.0 {
                        return (Anchor::Seg(s, t), vec![(o, q)]);
                    }
                }
                return (a, vec![]);
            }
        }
        if !self.snap_angle || free {
            return (Anchor::Free(p), vec![]);
        }
        let own = from.and_then(|a| self.straighten(net, a, p));
        let skip = match from {
            Some(Anchor::Node(n)) => Some(n),
            _ => None,
        };
        let (q, lines) = self.align(g, p, own, skip);
        (Anchor::Free(q), lines)
    }
    /// The direction in steps of 15 degrees from the road the line leaves, when the pointer is close to one.
    fn straighten(&self, net: &Network, a: Anchor, p: Vec2) -> Option<(Vec2, Vec2)> {
        let o = a.pos(net);
        let d = p - o;
        if d.length() < 12.0 {
            return None;
        }
        let bases: Vec<Vec2> = match a {
            Anchor::Node(n) => net.node(n).segs().iter().map(|s| net.seg(*s).dir_from(n)).collect(),
            Anchor::Seg(s, t) => vec![net.seg(s).curve.dir(t)],
            Anchor::Free(_) => vec![],
        };
        let step = std::f32::consts::PI / 12.0;
        let bases = if bases.is_empty() { vec![Vec2::X] } else { bases };
        let best = bases.iter().map(|b| {
            let turn = turn_angle(*b, d);
            let near = (turn / step).round() * step;
            // Right angles and straight on pull harder than the rest.
            let square = (near / (step * 6.0)).round() * step * 6.0;
            let pull = if (near - square).abs() < 0.01 { 0.085 } else { 0.04 };
            ((turn - near).abs() / pull, rotate(b.normalize_or(Vec2::X), near))
        });
        best.min_by(|a, b| a.0.total_cmp(&b.0)).filter(|b| b.0 < 1.0).map(|b| (o, b.1))
    }
    /// Holds a point to `own`, a line already chosen, and to lines that carry on or cross nearby roads.
    fn align(&self, g: &Game, p: Vec2, own: Option<(Vec2, Vec2)>, skip: Option<NodeId>) -> (Vec2, Vec<(Vec2, Vec2)>) {
        const FAR: f32 = 220.0;
        let net = &g.world.net;
        let mut lines: Vec<(f32, Vec2, Vec2)> = vec![];
        for s in g.graph.grid.query(&lwr_core::grid::Aabb::around(p, FAR)) {
            let Some(x) = net.segs().get(s) else { continue };
            for n in [x.a, x.b] {
                if Some(n) == skip || skip.is_some_and(|k| x.a == k || x.b == k) {
                    continue;
                }
                let o = net.node(n).pos;
                let away = o.distance(p);
                if !(15.0..FAR).contains(&away) {
                    continue;
                }
                let u = x.dir_from(n);
                for (v, w) in [(u, 1.0), (left_of(u), 1.25)] {
                    let off = cross(v, p - o).abs();
                    if off < self.reach * if own.is_some() { 1.6 } else { 1.0 } {
                        lines.push((off * w + away * 0.006, o, v));
                    }
                }
            }
        }
        lines.sort_by(|a, b| a.0.total_cmp(&b.0));
        let meet = |a: (Vec2, Vec2), b: (Vec2, Vec2)| {
            let k = cross(a.1, b.1);
            (k.abs() > 0.2).then(|| a.0 + a.1 * (cross(b.0 - a.0, b.1) / k))
        };
        let first = own.or_else(|| lines.first().map(|l| (l.1, l.2)));
        let Some(first) = first else { return (p, vec![]) };
        for l in &lines {
            if let Some(q) = meet(first, (l.1, l.2)).filter(|q| q.distance(p) < self.reach * 1.6) {
                return (q, vec![(first.0, q), (l.1, q)]);
            }
        }
        let along = first.1.dot(p - first.0);
        let along = if own.is_some() { (along / 5.0).round() * 5.0 } else { along };
        let q = first.0 + first.1 * along;
        (q, vec![(first.0, q)])
    }
    /// The way a smooth road leaves its start: on from the road there, or square to one it joins part-way.
    fn leave(&self, net: &Network, a: Anchor, p: Vec2) -> Option<Vec2> {
        let d = p - a.pos(net);
        let ways: Vec<Vec2> = match a {
            Anchor::Free(_) => vec![],
            Anchor::Seg(s, t) => {
                let u = left_of(net.seg(s).curve.dir(t));
                vec![u, -u]
            }
            Anchor::Node(n) => {
                let out: Vec<Vec2> = net.node(n).segs().iter().map(|s| net.seg(*s).dir_from(n)).collect();
                let mut v: Vec<Vec2> = out.iter().map(|u| -*u).collect();
                if out.len() > 1 {
                    v.extend(out.iter().flat_map(|u| [left_of(*u), -left_of(*u)]));
                }
                v.retain(|u| out.iter().all(|o| turn_angle(*u, *o).abs() > 0.4));
                v
            }
        };
        ways.into_iter().min_by(|a, b| turn_angle(*a, d).abs().total_cmp(&turn_angle(*b, d).abs()))
    }
    /// Where the two tangents of an even curve from `a` to `p` meet.
    fn bend_point(&self, net: &Network, a: Anchor, p: Vec2) -> Option<Vec2> {
        let u = self.leave(net, a, p)?;
        let o = a.pos(net);
        let d = p - o;
        let l = d.length();
        if l < 5.0 || cross(u, d).abs() < l * 0.015 && u.dot(d) > 0.0 {
            return None;
        }
        let c = u.dot(d);
        let t = if c > l * 0.34 { l * l / (2.0 * c) } else { l * 1.5 };
        Some(o + u * t)
    }

    /// A short piece of the road in hand where the pointer is, so that its width is seen before anything is clicked.
    fn sample(&self, g: &Game, p: Vec2, free: bool) -> Preview {
        const LONG: f32 = 44.0;
        let net = &g.world.net;
        let half = net.lib.get(self.road).half();
        let from = self.points.last().map(|a| a.0.pos(net));
        let (a, b) = match (self.anchor(g, p, free), from) {
            // Too close to the first click to be a road yet.
            (a, Some(o)) => {
                let d = (a.pos(net) - o).normalize_or(self.ahead);
                (o, o + d * LONG)
            }
            (Anchor::Free(q), None) => (q - self.ahead * LONG * 0.5, q + self.ahead * LONG * 0.5),
            (a, None) => {
                let o = a.pos(net);
                (o, o + self.leave(net, a, o + self.ahead * LONG).unwrap_or(self.ahead) * LONG)
            }
        };
        Preview { ghosts: vec![on_ground(&g.world.terrain, &Bezier::line(a, b), half, (self.height, self.height))], sample: true, ..Default::default() }
    }

    /// The work a click would do now, if there is enough to go on.
    pub fn op(&self, g: &Game, p: Vec2, free: bool) -> Option<Op> {
        let net = &g.world.net;
        match self.tool {
            Tool::Road => match self.line {
                Line::Straight => {
                    let (a, e) = *self.points.first()?;
                    Some(Op::Road(RoadPlan { road: self.road, a, b: self.anchor(g, p, free), bend: None, elev: (e, self.height), structure: self.structure }))
                }
                Line::Smooth => {
                    let (a, e) = *self.points.first()?;
                    let b = self.anchor(g, p, free);
                    Some(Op::Road(RoadPlan { road: self.road, a, b, bend: self.bend_point(net, a, b.pos(net)), elev: (e, self.height), structure: self.structure }))
                }
                Line::Curve => {
                    let (a, e) = *self.points.first()?;
                    match self.points.get(1) {
                        Some((m, _)) => Some(Op::Road(RoadPlan { road: self.road, a, b: self.anchor(g, p, free), bend: Some(m.pos(net)), elev: (e, self.height), structure: self.structure })),
                        None => Some(Op::Road(RoadPlan { road: self.road, a, b: Anchor::Free(p), bend: None, elev: (e, self.height), structure: self.structure })),
                    }
                }
                Line::Grid => {
                    let c = self.points.first()?.0.pos(net);
                    match self.points.get(1) {
                        Some((b, _)) => {
                            let u = b.pos(net) - c;
                            let l = left_of(u.normalize_or(Vec2::X));
                            Some(Op::Grid { corner: c, u, v: l * l.dot(p - c), blocks: self.blocks, road: self.road })
                        }
                        None => Some(Op::Road(RoadPlan { road: self.road, a: self.points[0].0, b: Anchor::Free(p), bend: None, elev: (0.0, 0.0), structure: None })),
                    }
                }
                Line::Beside => {
                    let s = self.road_at(g, p)?;
                    let q = g.graph.seg(s)?;
                    let (d, _) = q.centre.nearest(p);
                    let left = turn_angle(q.centre.dir(d), p - q.centre.pos(d)) >= 0.0;
                    let gap = net.road(s).half() + net.lib.get(self.road).half() + self.offset;
                    Some(Op::Beside { along: vec![s], road: self.road, offset: if left { gap } else { -gap }, reverse: self.reverse })
                }
            },
            Tool::Junction => {
                let replace = if self.template.adaptive { self.junction_at(g, p, 26.0) } else { None };
                let mut params = Params { elev: self.height, ..self.params.clone() };
                let mut at = p;
                if replace.is_none() && self.snap_roads && !free {
                    let ports = self.template_ports(net);
                    if let Some((c, a)) = shape::dock(net, &ports, p, params.angle, 32.0) {
                        (at, params.angle) = (c, a);
                    }
                }
                Some(Op::Place { template: self.template, params, at, replace })
            }
            Tool::Change if !self.sweep.is_empty() => {
                let one = net.lib.get(self.road).one_way();
                let turn = self.sweep.iter().filter(|x| x.1 && one).map(|x| x.0).collect();
                Some(Op::Change { segs: self.sweep.iter().map(|x| x.0).collect(), road: self.road, turn })
            }
            Tool::Change => Some(Op::Change { segs: vec![self.road_at(g, p)?], road: self.road, turn: vec![] }),
            Tool::Demolish if !self.sweep.is_empty() => Some(Op::Remove(self.sweep.iter().map(|x| x.0).collect())),
            Tool::Demolish => Some(Op::Remove(vec![self.road_at(g, p)?])),
            Tool::Move => {
                let d = p - self.pressed;
                let still = self.by_key || d.length() < 1.5;
                if let Some(n) = self.dragging {
                    let x = net.nodes().get(n)?;
                    let lift = (self.lift != 0.0).then_some(x.elev + self.lift);
                    if still && lift.is_none() {
                        return None;
                    }
                    let to = if still { x.pos } else if free { x.pos + d } else { self.align(g, x.pos + d, None, Some(n)).0 };
                    return Some(Op::Move(n, to, lift));
                }
                let s = self.bending?;
                (!still).then_some(Op::Bend(s, net.segs().get(s)?.curve.at(0.5) + d))
            }
            Tool::Designs => {
                let design = self.design.clone()?;
                let (mut at, mut angle) = (p, self.angle);
                if self.snap_roads && !free && let Some((c, a)) = shape::dock(net, &design.ports(), p, angle, 32.0) {
                    (at, angle) = (c, a);
                }
                Some(Op::Design { design, at, angle })
            }
            _ => None,
        }
    }
    /// The loose ends of the chosen layout about its centre, before it is turned.
    fn template_ports(&self, net: &Network) -> shape::Ports {
        let mut alone = Network::default();
        alone.lib = net.lib.clone();
        let p = Params { angle: 0.0, elev: self.height, ..self.params.clone() };
        template::place(&mut alone, &Terrain::flat(), &Tuning::default(), self.template, &p, Vec2::ZERO, None).map(|x| shape::ports_of(&alone, &x.segs)).unwrap_or_default()
    }
    /// Adds the road under the pointer to the sweep.
    pub fn sweep_over(&mut self, g: &Game, p: Vec2) {
        let net = &g.world.net;
        // Crossing a junction must not pick up its side roads.
        if !self.sweep.is_empty() && self.junction_at(g, p, 60.0).is_some_and(|n| net.node(n).pos.distance(p) < net.node(n).segs().iter().map(|s| net.road(*s).half()).fold(0.0, f32::max) + 5.0) {
            return;
        }
        let Some(s) = self.road_at(g, p).filter(|s| edit::may_edit(net, *s).is_ok()) else { return };
        if self.sweep.last().is_some_and(|x| x.0 == s) {
            return;
        }
        if let Some(i) = self.sweep.iter().position(|x| x.0 == s) {
            // Going back over a road takes the later ones off again.
            self.sweep.truncate(i + 1);
            return;
        }
        let x = net.seg(s);
        let mut against = false;
        if let Some((l, was)) = self.sweep.last_mut() {
            let y = net.seg(*l);
            if x.b == y.a || x.b == y.b {
                against = true;
            }
            if self_first(y, x) {
                *was = true;
            }
        }
        self.sweep.push((s, against));
    }
    pub fn road_at(&self, g: &Game, p: Vec2) -> Option<SegId> {
        g.graph.nearest_seg(p, 30.0, |s| g.world.net.segs().contains(s)).filter(|x| x.2 < g.world.net.road(x.0).half() + 6.0).map(|x| x.0)
    }
    pub fn junction_at(&self, g: &Game, p: Vec2, r: f32) -> Option<NodeId> {
        let net = &g.world.net;
        let near = g.graph.grid.query(&lwr_core::grid::Aabb::around(p, r + 10.0));
        let ends = near.into_iter().filter_map(|s| net.segs().get(s)).flat_map(|s| [s.a, s.b]);
        ends.map(|n| (net.node(n).pos.distance(p), n)).filter(|x| x.0 < r && net.node(x.1).segs().len() >= 3).min_by(|a, b| a.0.total_cmp(&b.0)).map(|x| x.1)
    }
    /// All pieces of the same street, joined end to end.
    pub fn whole_street(&self, g: &Game, s: SegId) -> Vec<SegId> {
        let net = &g.world.net;
        let name = net.seg(s).name;
        let mut v = vec![s];
        let mut i = 0;
        while i < v.len() && v.len() < 200 {
            let x = net.seg(v[i]);
            for n in [x.a, x.b] {
                for o in net.node(n).segs() {
                    if net.seg(*o).name == name && !v.contains(o) && edit::may_edit(net, *o).is_ok() {
                        v.push(*o);
                    }
                }
            }
            i += 1;
        }
        v
    }

    /// Works the preview out again when something it depends on has moved. Returns the work it is for.
    pub fn refresh(&mut self, g: &mut Game, p: Option<Vec2>, free: bool, street: bool) -> Option<Op> {
        if let Some((q, p)) = self.just.zip(p) {
            if q.distance(p) < 12.0 {
                self.shown = Default::default();
                self.key.clear();
                return None;
            }
            self.just = None;
        }
        let op = p.and_then(|p| self.op(g, p, free));
        // A click here would be no road at all yet, so there is nothing to refuse.
        let op = op.filter(|op| !matches!(op, Op::Road(r) if r.a.pos(&g.world.net).distance(r.b.pos(&g.world.net)) < edit::MIN_LEN));
        let Some(mut op) = op else {
            self.shown = p.filter(|_| self.tool == Tool::Road).map(|p| self.sample(g, p, free)).unwrap_or_default();
            self.key.clear();
            self.corner = None;
            self.guides = p.filter(|_| self.tool == Tool::Road).map(|p| self.aim(g, p, free).1).unwrap_or_default();
            return None;
        };
        match &mut op {
            Op::Change { segs, road, turn } => {
                if street {
                    *segs = self.whole_street(g, segs[0]);
                }
                if segs.len() > 1 {
                    segs.retain(|s| g.world.net.seg(*s).road != *road || turn.contains(s));
                }
                if segs.is_empty() {
                    self.shown = Preview { trouble: Some("These roads are already this type.".into()), ..Default::default() };
                    self.key.clear();
                    return None;
                }
            }
            Op::Remove(segs) if street => *segs = self.whole_street(g, segs[0]),
            _ => {}
        }
        if self.tool == Tool::Road && let Some(p) = p {
            self.guides = self.aim(g, p, free).1;
        }
        self.corner = None;
        if let Op::Road(r) = &op {
            let net = &g.world.net;
            let (o, e) = (r.a.pos(net), r.bend.unwrap_or(r.b.pos(net)));
            let base = match r.a {
                Anchor::Node(n) => net.nodes().get(n).and_then(|x| x.segs().iter().map(|s| turn_angle(net.seg(*s).dir_from(n), e - o).abs()).min_by(f32::total_cmp)),
                Anchor::Seg(s, t) => net.segs().get(s).map(|x| turn_angle(x.curve.dir(t), e - o).abs()).map(|a| a.min(std::f32::consts::PI - a)),
                Anchor::Free(_) => None,
            };
            self.corner = base.map(f32::to_degrees);
        }
        let key = format!("{}{:?}", g.changed, short(&op));
        if key != self.key {
            self.shown = preview(g, &op);
            if let Op::Remove(segs) = &op {
                // Show what will go.
                let gone = ghosts(&g.world.net, &g.world.terrain, segs);
                self.shown.ghosts = gone;
            }
            self.key = key;
        }
        Some(op)
    }
}
/// Whether the first road of a sweep, which had no direction yet, runs against the way to the next.
fn self_first(first: &lwr_world::Segment, next: &lwr_world::Segment) -> bool {
    first.a == next.a || first.a == next.b
}
/// Rounds places to half a metre so that a trembling hand does not redo the sums.
fn short(op: &Op) -> String {
    let r = |p: Vec2| (p * 20.0).round();
    match op {
        Op::Road(p) => {
            let a = |x: Anchor| match x {
                Anchor::Free(p) => format!("{:?}", r(p)),
                Anchor::Node(n) => format!("{n:?}"),
                Anchor::Seg(s, t) => format!("{s:?}{:.3}", t),
            };
            format!("{}{}{:?}{:?}{:?}{}", a(p.a), a(p.b), p.bend.map(r), p.elev, p.structure, p.road)
        }
        Op::Grid { corner, u, v, blocks, road } => format!("{:?}{:?}{:?}{blocks:?}{road}", r(*corner), r(*u), r(*v)),
        Op::Place { template, params, at, replace } => format!("{}{params:?}{:?}{replace:?}", template.id, replace.map_or(r(*at / 2.0), |_| Vec2::ZERO)),
        Op::Move(n, p, z) => format!("{n:?}{:?}{z:?}", r(*p)),
        Op::Bend(s, p) => format!("{s:?}{:?}", r(*p)),
        Op::Design { design, at, angle } => format!("{}{:?}{angle}", design.name, r(*at)),
        o => format!("{o:?}"),
    }
}
