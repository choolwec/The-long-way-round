//! What the player is holding, and turning clicks on the ground into work on the network.
use crate::settings::Act;
use lwr_city::Game;
use lwr_city::edit::Quote;
use lwr_core::geom::{left_of, turn_angle};
use lwr_core::*;
use lwr_world::edit::{self, Anchor, Blueprint, Built, RoadPlan};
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
    Change { segs: Vec<SegId>, road: RoadIx },
    Remove(Vec<SegId>),
    Move(NodeId, Vec2),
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
            Self::Move(..) => "Moving a junction".into(),
            Self::Design { design, .. } => design.name.clone(),
        }
    }
    pub fn apply(&self, net: &mut Network, terrain: &Terrain, tuning: &Tuning) -> Result<Built, String> {
        match self {
            Self::Road(p) => edit::build_road(net, terrain, p),
            Self::Grid { corner, u, v, blocks, road } => edit::build_grid(net, terrain, *corner, *u, *v, *blocks, *road),
            Self::Beside { along, road, offset, reverse } => edit::build_parallel(net, terrain, along, *road, *offset, *reverse),
            Self::Place { template, params, at, replace } => template::place(net, terrain, tuning, template, params, *at, *replace).map(|p| Built { segs: p.segs, cost: p.cost, notes: vec![] }),
            Self::Change { segs, road } => {
                let mut b = Built::default();
                for s in segs {
                    b.cost += edit::upgrade(net, *s, *road)?;
                    b.segs.push(*s);
                }
                Ok(b)
            }
            Self::Remove(segs) => {
                for s in segs {
                    edit::remove(net, *s)?;
                }
                Ok(Built::default())
            }
            Self::Move(n, to) => {
                edit::move_node(net, terrain, *n, *to)?;
                Ok(Built { segs: net.node(*n).segs().to_vec(), ..Default::default() })
            }
            Self::Design { design, at, angle } => design.place(net, *at, *angle),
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
    pub quote: Quote,
    pub trouble: Option<String>,
}
pub fn ghosts(net: &Network, terrain: &Terrain, segs: &[SegId]) -> Vec<Ghost> {
    segs.iter().filter(|s| net.segs().contains(**s)).map(|s| Ghost { path: net.centre(terrain, *s), half: net.road(*s).half(), structure: net.seg(*s).structure }).collect()
}
pub fn preview(g: &mut Game, op: &Op) -> Preview {
    let tuning = g.tuning.clone();
    let r = g.trial(|net, t| op.apply(net, t, &tuning), |net, t, b| ghosts(net, t, &b.segs));
    match r {
        Ok((quote, ghosts)) => {
            let trouble = (!g.money.can_pay(quote.total())).then(|| format!("This costs {}, more than the budget holds.", text::money(quote.total())));
            Preview { ghosts, quote, trouble }
        }
        Err(e) => Preview { trouble: Some(e), ..Default::default() },
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Line {
    Straight,
    Curve,
    Grid,
    Beside,
}
impl Line {
    pub const ALL: [Self; 4] = [Self::Straight, Self::Curve, Self::Grid, Self::Beside];
    pub fn name(self) -> &'static str {
        ["Straight", "Curve", "Grid", "Parallel"][self as usize]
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
            Self::Road => "Click where the road starts, then where it ends. Right-click stops.",
            Self::Junction => "Choose a layout, then click an existing junction to rebuild it, or open ground.",
            Self::Change => "Click a road to give it the chosen type. Hold Shift to change the whole street.",
            Self::Move => "Drag a junction to a new place. Its roads follow.",
            Self::Demolish => "Click a road to remove it. Local streets belong to the council and stay.",
            Self::Buses => "Click beside a road to place a stop, then join stops into a line.",
            Self::Designs => "Drag a box to copy roads as a design, or place a saved one.",
        }
    }
}

/// The settings and half-finished work of every tool.
pub struct Bench {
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
            shown: Default::default(),
            key: String::new(),
        }
    }
    pub fn take(&mut self, t: Tool) {
        self.tool = t;
        self.drop_work();
    }
    pub fn drop_work(&mut self) {
        self.points.clear();
        self.box_from = None;
        self.dragging = None;
        self.shown = Default::default();
        self.key.clear();
        self.from_height = self.height;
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
        let net = &g.world.net;
        if self.snap_roads && !free {
            let a = Anchor::snap(net, &g.graph, p, 9.0);
            let level = match a {
                Anchor::Free(_) => f32::MAX,
                Anchor::Node(n) => net.node(n).elev,
                Anchor::Seg(s, t) => net.node(net.seg(s).a).elev * (1.0 - t) + net.node(net.seg(s).b).elev * t,
            };
            // A raised road passes over what lies below; it does not join it.
            if (level - self.height).abs() < 2.5 {
                return a;
            }
        }
        let mut q = p;
        if self.snap_angle && !free && !self.points.is_empty() {
            q = self.straighten(net, p);
        }
        Anchor::Free(q)
    }
    /// Turns the line being drawn to the nearest 15 degrees from the road it leaves, and rounds its length.
    fn straighten(&self, net: &Network, p: Vec2) -> Vec2 {
        let a = self.points.last().unwrap().0;
        let o = a.pos(net);
        let d = p - o;
        if d.length() < 12.0 {
            return p;
        }
        let base = match a {
            Anchor::Node(n) => net.node(n).segs().first().map(|s| net.seg(*s).dir_from(n)),
            Anchor::Seg(s, t) => Some(net.seg(s).curve.dir(t)),
            Anchor::Free(_) => None,
        }
        .unwrap_or(Vec2::X);
        let step = std::f32::consts::PI / 12.0;
        let turn = turn_angle(base, d);
        let near = (turn / step).round() * step;
        if (turn - near).abs() > 0.045 {
            return p;
        }
        o + geom::rotate(base.normalize(), near) * (d.length() / 5.0).round() * 5.0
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
                Some(Op::Place { template: self.template, params: Params { elev: self.height, ..self.params.clone() }, at: p, replace })
            }
            Tool::Change => Some(Op::Change { segs: vec![self.road_at(g, p)?], road: self.road }),
            Tool::Demolish => Some(Op::Remove(vec![self.road_at(g, p)?])),
            Tool::Move => Some(Op::Move(self.dragging?, p)),
            Tool::Designs => Some(Op::Design { design: self.design.clone()?, at: p, angle: self.angle }),
            _ => None,
        }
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
        let Some(mut op) = p.and_then(|p| self.op(g, p, free)) else {
            self.shown = Default::default();
            self.key.clear();
            return None;
        };
        if street && let Op::Change { segs, road } = &mut op {
            let all = self.whole_street(g, segs[0]);
            *segs = all.into_iter().filter(|s| g.world.net.seg(*s).road != *road).collect();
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
/// Rounds places to half a metre so that a trembling hand does not redo the sums.
fn short(op: &Op) -> String {
    let r = |p: Vec2| (p * 2.0).round();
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
        Op::Move(n, p) => format!("{n:?}{:?}", r(*p)),
        Op::Design { design, at, angle } => format!("{}{:?}{angle}", design.name, r(*at)),
        o => format!("{o:?}"),
    }
}
