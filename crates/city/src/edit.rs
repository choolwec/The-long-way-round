//! Player changes to the network: price, checks, undo and redo.
use crate::game::ctx;
use crate::*;
use lwr_core::grid::Aabb;
use lwr_core::slab::Key;
use lwr_core::*;
use lwr_traffic::TRACK_NONE;
use lwr_world::edit::Built;
use lwr_world::{Building, LaneGraph, Network, Terrain};

const BROKEN: &str = "The roads would not join up properly this way. Try a slightly different place.";

/// An action that can be taken back.
pub struct Past {
    pub what: String,
    pub when: f64,
    pub(crate) net: lwr_world::Undo,
    pub(crate) paid: Money,
    pub(crate) compensation: Money,
    /// Buildings that were in the way.
    pub(crate) cleared: Vec<(BuildingId, Building)>,
    /// The bus network before the work, if some of it went with the roads.
    pub(crate) buses: Option<lwr_traffic::transit::Layout>,
    /// Road built, in kilometres.
    pub(crate) km: f32,
}

/// The result of trying an action without keeping it.
#[derive(Clone, Debug, Default)]
pub struct Quote {
    pub cost: Money,
    pub compensation: Money,
    pub buildings: usize,
    pub notes: Vec<String>,
    /// The buildings that have to go.
    pub hit: Vec<BuildingId>,
    /// Older roads that make room.
    pub taken: Vec<lwr_world::clear::Taken>,
}
impl Quote {
    pub fn total(&self) -> Money {
        self.cost + self.compensation
    }
}

impl Game {
    /// Tries an action and reports its price, or why it cannot be done. Nothing changes.
    pub fn quote(&mut self, f: impl FnOnce(&mut Network, &Terrain) -> Result<Built, String>) -> Result<(Quote, lwr_world::Undo), String> {
        self.world.net.begin();
        let r = f(&mut self.world.net, &self.world.terrain);
        let q = r.map(|b| {
            let hit = self.in_the_way(&b.segs);
            Quote { cost: Money::from_f64(b.cost), compensation: hit.iter().map(|b| Money::from_f64(lwr_world::world::compensation(&self.world.buildings[*b]))).sum(), buildings: hit.len(), notes: b.notes, hit, taken: b.taken }
        });
        let u = self.world.net.commit();
        let shape = self.world.net.revert(u);
        q.map(|q| (q, shape))
    }
    /// Price of an action and a look at the result, then everything is put back.
    pub fn trial<T>(&mut self, f: impl FnOnce(&mut Network, &Terrain) -> Result<Built, String>, look: impl FnOnce(&Network, &Terrain, &Built) -> T) -> Result<(Quote, T), String> {
        self.world.net.begin();
        let r = f(&mut self.world.net, &self.world.terrain).and_then(|b| self.world.net.check().map(|_| b).map_err(|_| BROKEN.into()));
        let r = r.and_then(|b| self.ways_out().map(|_| b)).and_then(|b| {
            let hit = self.in_the_way(&b.segs);
            if let Some(s) = hit.iter().find_map(|x| self.world.buildings[*x].site.as_ref()) {
                return Err(format!("{} is a landmark and has to stay. Go round it.", s.1));
            }
            let t = look(&self.world.net, &self.world.terrain, &b);
            Ok((Quote { cost: Money::from_f64(b.cost), compensation: hit.iter().map(|b| Money::from_f64(lwr_world::world::compensation(&self.world.buildings[*b]))).sum(), buildings: hit.len(), notes: b.notes, hit, taken: b.taken }, t))
        });
        self.world.net.rollback();
        r
    }
    /// Runs `f` on the network with an action applied, then takes it back. For previews.
    pub fn peek<T>(&mut self, edit: impl FnOnce(&mut Network, &Terrain) -> Result<Built, String>, look: impl FnOnce(&Network, &Built) -> T) -> Result<T, String> {
        self.world.net.begin();
        let r = edit(&mut self.world.net, &self.world.terrain).map(|b| look(&self.world.net, &b));
        self.world.net.rollback();
        r
    }
    /// The city lives off its roads to the outside, so each must stay where it is.
    fn ways_out(&self) -> Result<(), String> {
        let net = &self.world.net;
        let stays = |n: &NodeId| net.nodes().get(*n).is_some_and(|x| !x.segs().is_empty() && x.pos.abs().max_element() > lwr_world::terrain::HALF - 1.0);
        if self.world.gateways.iter().all(stays) { Ok(()) } else { Err("This is a way out of the region, so it has to stay. You may change its type.".into()) }
    }
    fn in_the_way(&self, segs: &[SegId]) -> Vec<BuildingId> {
        let mut v = vec![];
        for s in segs.iter().filter(|s| self.world.net.segs().contains(**s)) {
            let seg = self.world.net.seg(*s);
            if seg.structure == Structure::Tunnel {
                continue;
            }
            let clear = self.world.net.road(*s).half() + 0.5;
            let path = Path::flat(seg.curve.flatten(5.0));
            for b in self.world.grid.query(&Aabb::of(seg.curve.0).grow(clear)) {
                let o = &self.world.buildings[b].obb;
                let n = (path.len() / 4.0).ceil() as usize;
                if !v.contains(&b) && (0..=n).any(|i| o.distance(path.pos(path.len() * i as f32 / n as f32)) < clear) {
                    v.push(b);
                }
            }
        }
        v
    }

    /// Does an action for real: pays, clears buildings, rebuilds the lane graph and moves traffic over.
    pub fn build(&mut self, what: &str, f: impl FnOnce(&mut Network, &Terrain) -> Result<Built, String>) -> Result<Quote, String> {
        let before = self.losses();
        self.world.net.begin();
        let built = match f(&mut self.world.net, &self.world.terrain) {
            Ok(b) => b,
            Err(e) => {
                self.world.net.rollback();
                return Err(e);
            }
        };
        self.world.net.light_all();
        if self.world.net.check().is_err() {
            self.world.net.rollback();
            return Err(BROKEN.into());
        }
        if let Err(e) = self.ways_out() {
            self.world.net.rollback();
            return Err(e);
        }
        let hit = self.in_the_way(&built.segs);
        if let Some(b) = hit.iter().map(|b| &self.world.buildings[*b]).find(|b| b.site.is_some()) {
            let e = format!("{} is a landmark and has to stay. Go round it.", b.site.as_ref().unwrap().1);
            self.world.net.rollback();
            return Err(e);
        }
        let q = Quote { cost: Money::from_f64(built.cost), compensation: hit.iter().map(|b| Money::from_f64(lwr_world::world::compensation(&self.world.buildings[*b]))).sum(), buildings: hit.len(), notes: built.notes, hit: hit.clone(), taken: built.taken };
        if q.total() > Money::ZERO && !self.money.can_pay(q.total()) {
            self.world.net.rollback();
            return Err(format!("This costs {}, more than the budget holds.", text::money(q.total())));
        }
        let mut km = 0.0;
        for s in &built.segs {
            if self.world.net.segs().contains(*s) {
                km += self.world.net.seg(*s).curve.length() / 1000.0;
                let now = self.now() as f32;
                self.world.net.edit_seg(*s).built = now;
            }
        }
        self.built_km += km;
        let net = self.world.net.commit();
        let touched: Vec<SegId> = if built.segs.is_empty() { net.touched_segs().collect() } else { built.segs.clone() };
        let mut places: Vec<Vec2> = touched.iter().filter_map(|s| self.world.net.segs().get(*s)).map(|s| s.curve.at(0.5)).collect();
        if places.is_empty() {
            places = net.touched_nodes().filter_map(|n| self.world.net.nodes().get(n)).map(|n| n.pos).collect();
        }
        let cleared: Vec<(BuildingId, Building)> = hit.iter().filter_map(|b| self.world.remove_building(*b).map(|x| (*b, x))).collect();
        self.world.after_edit(&[]);
        self.money.add(Item::Construction, -q.cost);
        self.money.add(Item::Compensation, -q.compensation);
        if !cleared.is_empty() {
            self.dirty_dir = true;
            self.growth.anger(&self.world, cleared.iter().map(|c| c.1.obb.c));
        }
        self.note_work(what, &places, q.total(), before, self.now());
        self.undo.push(Past { what: what.into(), when: self.now(), net, paid: q.cost, compensation: q.compensation, cleared, buses: None, km });
        if self.undo.len() > 60 {
            self.undo.remove(0);
        }
        self.redo.clear();
        self.hold();
        let (buses, stops) = (self.traffic.transit.layout(), self.traffic.transit.stops.len());
        self.rebuild();
        if self.traffic.transit.stops.len() < stops
            && let Some(p) = self.undo.last_mut()
        {
            p.buses = Some(buses);
        }
        Ok(q)
    }

    /// Rebuilds everything derived from the road network.
    pub fn rebuild(&mut self) {
        self.enforce();
        let homes_changed = self.dirty_dir;
        let mut g = LaneGraph::build(&self.world.net, &self.world.terrain, &self.tuning);
        g.set_hour(self.hour_now().floor() + 0.5);
        g.version = self.graph.version + 1;
        let old = std::mem::replace(&mut self.graph, g);
        let notes = {
            let x = ctx!(self);
            self.traffic.rebuild(&old, &x)
        };
        for n in notes {
            self.tell(Topic::Network, "Bus stop removed", n, None, false);
        }
        self.settle_incidents();
        if homes_changed {
            self.refresh_directory();
        }
        self.changed += 1;
        self.scenery += 1;
    }

    pub fn can_undo(&self) -> Option<&str> {
        self.undo.last().map(|p| p.what.as_str())
    }
    pub fn can_redo(&self) -> Option<&str> {
        self.redo.last().map(|p| p.what.as_str())
    }
    /// Takes the last action back. None when there is none; an error when the city has built on it since.
    pub fn undo(&mut self) -> Option<Result<String, String>> {
        let p = self.undo.pop()?;
        let (what, when, paid) = (p.what.clone(), p.when, p.paid + p.compensation);
        let r = self.turn_back(p, true).map(|r| {
            self.forget_work(when, paid);
            self.redo.push(r);
            what
        });
        self.hold();
        Some(r)
    }
    pub fn redo(&mut self) -> Option<Result<String, String>> {
        let p = self.redo.pop()?;
        let price = p.paid + p.compensation;
        if price > Money::ZERO && !self.money.can_pay(price) {
            self.redo.push(p);
            return Some(Err(format!("This costs {}, more than the budget holds.", text::money(price))));
        }
        let what = p.what.clone();
        let r = self.turn_back(p, false).map(|r| {
            self.undo.push(r);
            what
        });
        self.hold();
        Some(r)
    }
    /// Keeps room for everything that undo and redo may bring back.
    pub(crate) fn hold(&mut self) {
        let Self { world, undo, redo, .. } = self;
        world.net.hold(undo.iter().chain(redo.iter()).map(|p| &p.net));
    }
    fn turn_back(&mut self, p: Past, undoing: bool) -> Result<Past, String> {
        let changed = |what: &str| Err(format!("The city has changed the roads here since, so this cannot be taken back: {what}."));
        if !self.world.net.can_revert(&p.net) {
            return changed(&p.what);
        }
        let back: Vec<SegId> = p.net.touched_segs().filter(|s| !self.world.net.segs().contains(*s)).collect();
        let net = self.world.net.revert(p.net);
        // Something may have been built where the road was.
        let new = undoing && self.in_the_way(&back).iter().any(|b| self.world.buildings[*b].ready > p.when);
        if new || self.world.net.check().is_err() {
            self.world.net.revert(net);
            return changed(&p.what);
        }
        let mut cleared = vec![];
        if undoing {
            for (id, b) in p.cleared {
                let bb = Aabb::of(b.obb.corners());
                let id = if self.world.buildings.restore(id, b.clone()) { id } else { self.world.buildings.insert(b.clone()) };
                self.world.grid.insert(id, bb);
                cleared.push((id, b));
            }
        } else {
            for (id, _) in p.cleared {
                if let Some(b) = self.world.remove_building(id) {
                    cleared.push((id, b));
                }
            }
        }
        self.world.after_edit(&[]);
        let sign = if undoing { 1 } else { -1 };
        self.money.add(Item::Construction, Money(p.paid.0 * sign));
        self.money.add(Item::Compensation, Money(p.compensation.0 * sign));
        if !cleared.is_empty() {
            self.dirty_dir = true;
        }
        self.built_km = (self.built_km + if undoing { -p.km } else { p.km }).max(0.0);
        let (was, stops) = (self.traffic.transit.layout(), self.traffic.transit.stops.len());
        self.rebuild();
        // Stops that go with the roads now are put back the next time round.
        let buses = if self.traffic.transit.stops.len() < stops { Some(was) } else { p.buses.clone() };
        if let Some(b) = &p.buses {
            self.traffic.transit.restore(b);
            self.traffic.transit.attach(&self.graph, &self.world.net);
            self.traffic.retry_lines();
        }
        Ok(Past { net, cleared, buses, km: p.km, what: p.what, when: p.when, paid: p.paid, compensation: p.compensation })
    }

    /// A short word on whether anything on the network is broken, for the status bar.
    pub fn faults(&self) -> Vec<String> {
        lwr_world::graph::faults(&self.graph, &self.world.net)
    }
    /// Vehicles whose route uses a segment.
    pub fn users_of(&self, s: SegId) -> Vec<VehId> {
        let Some(q) = self.graph.seg(s) else { return vec![] };
        let l = q.links;
        self.traffic.flow.veh.iter().filter(|(_, v)| v.track != TRACK_NONE && v.route.links.iter().any(|x| *x == l[0] || *x == l[1])).map(|v| v.0).collect()
    }
    pub fn building_key(b: BuildingId) -> usize {
        b.slot()
    }
}
