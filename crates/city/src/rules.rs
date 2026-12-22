//! The mayor's rules and the player's temporary measures (C39).
use crate::game::Topic;
use crate::*;
use lwr_core::*;
use lwr_world::{Ban, Control, RoadClass, SiteKind};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum RuleState {
    Announced,
    /// In force.
    Active,
    /// The player's work was checked and found lacking; checked again every six months.
    Overdue,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ActiveRule {
    pub id: String,
    pub told: f64,
    pub start: f64,
    pub state: RuleState,
    pub at: Vec2,
    pub source: u32,
    pub checked: f64,
}
impl ActiveRule {
    pub fn def(&self) -> &'static RuleDef {
        rules().iter().find(|r| r.id == self.id).unwrap()
    }
}

/// Bans made by rules carry numbers from here; the player's own are 0.
const RULE_SOURCE: u32 = 100;
const EVENT_SOURCE: u32 = 10_000;
const TEMP_SOURCE: u32 = 20_000;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum TempKind {
    /// Shut to general traffic; buses and emergency vehicles may pass.
    Close,
    /// Kerb lanes kept for buses, minibuses and taxis.
    BusLane,
    /// Longer, more flexible greens at a signalled junction.
    EventSignals,
}
impl TempKind {
    pub fn name(self) -> &'static str {
        ["Temporary closure", "Temporary bus lane", "Event signal mode"][self as usize]
    }
    pub fn cost(self) -> Money {
        Money::zmw([90_000, 60_000, 40_000][self as usize])
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Temp {
    pub kind: TempKind,
    pub seg: Option<SegId>,
    pub node: Option<NodeId>,
    pub until: f64,
    /// Signal plan to put back.
    pub old: Option<Control>,
    pub source: u32,
}

/// Marks a bus lane that is only lent.
const TEMP_HOURS: (u8, u8) = (0, 24);
/// Longer, more flexible greens.
fn event_mode(p: &mut lwr_world::SignalPlan) {
    p.actuated = true;
    p.stages.iter_mut().filter(|s| !s.walk).for_each(|s| {
        s.max = (s.max * 1.6).min(110.0);
        s.green *= 1.3;
    });
}

impl Game {
    pub(crate) fn rule_place(&self, d: &RuleDef) -> Vec2 {
        if d.at == "bridge" {
            // The bridge the most lorries use.
            return self.busiest_bridge().map_or(Vec2::ZERO, |s| self.world.net.seg(s).curve.at(0.5));
        }
        if let Some(s) = self.segs_named(&d.at).first() {
            return self.world.net.seg(*s).curve.at(0.5);
        }
        self.find_place(&d.at).map_or(Vec2::ZERO, |p| p.1)
    }
    pub fn segs_named(&self, name: &str) -> Vec<SegId> {
        self.world.net.segs().keys().filter(|s| self.world.road_name(*s) == name).collect()
    }
    pub fn busiest_bridge(&self) -> Option<SegId> {
        let flow = |s: &SegId| self.graph.seg(*s).map_or(0.0, |q| q.links.iter().filter(|l| **l != NO_IX).map(|l| self.traffic.flow.stats.link_flow[*l as usize]).sum::<f32>());
        self.world
            .net
            .segs()
            .iter()
            .filter(|(id, s)| {
                // Over water, not over another road.
                s.structure == Structure::Bridge && self.world.net.road(*id).class != RoadClass::Path && (1..8).any(|i| self.world.terrain.is_water(s.curve.at(i as f32 / 8.0)))
            })
            .map(|x| x.0)
            .max_by(|a, b| flow(a).total_cmp(&flow(b)))
    }
    fn rule_segs(&self, d: &RuleDef, at: Vec2) -> Vec<SegId> {
        let mid = |s: SegId| self.world.net.seg(s).curve.at(0.5);
        let all = self.world.net.segs().keys();
        match (&d.effect, d.at.as_str()) {
            (_, "bridge") => all.filter(|s| self.world.net.seg(*s).structure == Structure::Bridge && mid(*s).distance(at) < 60.0).collect(),
            (_, "schools") => {
                let schools: Vec<Vec2> = self.sites().filter(|s| s.1 == SiteKind::School).map(|s| s.3).collect();
                all.filter(|s| self.world.net.road(*s).class < RoadClass::Ramp && schools.iter().any(|p| p.distance(mid(*s)) < d.radius)).collect()
            }
            _ if d.radius == 0.0 => self.segs_named(&d.at),
            // Motorways pass above local rules.
            (Effect::Limit { .. }, _) => all.filter(|s| self.world.net.road(*s).class <= RoadClass::Local && mid(*s).distance(at) < d.radius).collect(),
            _ => all.filter(|s| !matches!(self.world.net.road(*s).class, RoadClass::Motorway | RoadClass::Ramp) && mid(*s).distance(at) < d.radius).collect(),
        }
    }
    /// Writes every rule, closure and temporary measure into the road network afresh.
    pub(crate) fn enforce(&mut self) {
        let ids: Vec<SegId> = self.world.net.segs().iter().filter(|(_, s)| s.bans.iter().any(|b| b.source != 0)).map(|x| x.0).collect();
        for s in ids {
            self.world.net.edit_seg(s).bans.retain(|b| b.source == 0);
        }
        self.traffic.flow.costs.cordons.clear();
        for r in self.rules.clone().iter().filter(|r| r.state != RuleState::Announced) {
            let d = r.def();
            match &d.effect {
                Effect::Ban { classes, hours } => {
                    let deny = classes.iter().fold(ClassMask::NONE, |m, c| m.or(c.mask()));
                    let hours = (*hours != [0, 24]).then_some((hours[0], hours[1]));
                    for s in self.rule_segs(d, r.at) {
                        self.world.net.edit_seg(s).bans.push(Ban { deny, hours, source: r.source });
                    }
                }
                Effect::Limit { kmh } => {
                    for s in self.rule_segs(d, r.at) {
                        if self.world.net.limit(s) > *kmh {
                            self.world.net.edit_seg(s).limit = Some(*kmh);
                        }
                    }
                }
                Effect::NoParking => {
                    for s in self.rule_segs(d, r.at) {
                        self.world.net.edit_seg(s).parking_removed = true;
                    }
                }
                Effect::Charge { price } => self.traffic.flow.costs.cordons.push((r.at, d.radius, *price)),
                _ => {}
            }
        }
        let general = ClassMask::ALL.0 & !(VehClass::Emergency.mask().0 | VehClass::Recovery.mask().0);
        for (i, e) in self.director.running.clone().iter().enumerate() {
            let shut: Vec<SegId> = e.shut.iter().copied().filter(|s| self.world.net.segs().contains(*s)).collect();
            for s in shut {
                let keep_buses = !e.def().shut;
                let deny = if keep_buses { general & !VehClass::Bus.mask().0 } else { general };
                self.world.net.edit_seg(s).bans.push(Ban { deny: ClassMask(deny), hours: None, source: EVENT_SOURCE + i as u32 });
            }
        }
        for t in self.director.temps.clone().iter().filter(|t| t.kind == TempKind::Close) {
            if let Some(s) = t.seg.filter(|s| self.world.net.segs().contains(*s)) {
                self.world.net.edit_seg(s).bans.push(Ban { deny: ClassMask(general & !VehClass::Bus.mask().0), hours: None, source: t.source });
            }
        }
    }

    pub(crate) fn announce_rule(&mut self, d: &'static RuleDef) {
        let lead = (d.notice as f32 * self.difficulty.notice).round().max(2.0) as f64;
        let start = (self.now() + lead).floor();
        let at = self.rule_place(d);
        let source = RULE_SOURCE + self.director.rule_no;
        self.director.rule_no += 1;
        self.rules.push(ActiveRule { id: d.id.clone(), told: self.now(), start, state: RuleState::Announced, at, source, checked: 0.0 });
        let date = text::date(Clock { t: start });
        let what = if d.effect.needs_work() { format!("{} You have until {date} to make the changes.", d.text) } else { format!("{} It starts on {date}. Traffic will look for other ways.", d.text) };
        let who = self.director.mayor.name.clone();
        self.tell(Topic::Rule, format!("Mayor {who}: {}", d.title), what, Some(at), true);
    }
    /// Whether the player has done what a rule asks, with the state of play in words.
    pub fn compliance(&self, d: &RuleDef, at: Vec2) -> Option<(bool, String)> {
        Some(match &d.effect {
            Effect::BusLanes { share } => {
                let (mut all, mut with) = (0.0, 0.0);
                for s in self.segs_named(&d.at) {
                    let len = self.world.net.seg(s).curve.length();
                    all += len;
                    let lanes = self.graph.seg(s).map(|q| q.links).into_iter().flatten().filter(|l| *l != NO_IX).flat_map(|l| self.graph.links[l as usize].lanes.clone()).any(|l| !self.graph.lanes[l as usize].mask.has(VehClass::Car));
                    if lanes {
                        with += len;
                    }
                }
                let p = if all > 0.0 { with / all } else { 1.0 };
                (p >= *share, format!("{:.0}% of {} has bus lanes; {:.0}% is required.", p * 100.0, d.at, share * 100.0))
            }
            Effect::OneWay { streets } => {
                let n = self.world.net.segs().iter().filter(|(id, s)| self.world.net.road(*id).one_way() && matches!(self.world.net.road(*id).class, RoadClass::Local | RoadClass::Collector) && s.curve.at(0.5).distance(at) < d.radius).count() as u32;
                (n >= *streets, format!("{n} of {streets} one-way streets are in place."))
            }
            Effect::Crossings { count } => {
                let n = self.foot_crossings(at, d.radius);
                (n >= *count, format!("{n} of {count} crossings are in place."))
            }
            Effect::TollCap { price } => {
                let worst = self.world.net.segs().values().filter_map(|s| s.toll).map(|t| t.price[0]).fold(0.0, f32::max);
                (worst <= *price, format!("The highest car toll is {}; the ceiling is {}.", text::money(Money::from_f64(worst as f64)), text::money(Money::from_f64(*price as f64))))
            }
            Effect::BlackSpots { crashes } => {
                let mut worst = (0, None);
                for c in &self.crashes {
                    if let Some(n) = c.node.filter(|n| self.world.net.nodes().contains(*n)) {
                        let k = self.crashes_at(n, 12.0);
                        if k > worst.0 {
                            worst = (k, Some(n));
                        }
                    }
                }
                let name = worst.1.map_or("no junction".into(), |n| self.world.node_name(n));
                (worst.0 < *crashes as usize, format!("The most crashes in a year: {} at {name}.", worst.0))
            }
            _ => return None,
        })
    }

    pub(crate) fn month_rules(&mut self) {
        let now = self.now();
        let mut dirty = false;
        // After three failed checks the council gives up on the rule, and thinks less of the player.
        let gone = |r: &ActiveRule| r.state == RuleState::Overdue && now - r.start >= 17.9;
        while let Some(i) = self.rules.iter().position(gone) {
            let r = self.rules.remove(i);
            let title = r.def().title.clone();
            self.reputation.add(now, -1.5, format!("Never met the rule: {title}"));
            self.tell(Topic::Rule, format!("{title}: abandoned"), "The council has stopped asking. It will not forget, but there are no more penalties.", Some(r.at), false);
            dirty = true;
        }
        for i in 0..self.rules.len() {
            let r = self.rules[i].clone();
            let d = r.def();
            if now + 0.01 < r.start {
                continue;
            }
            match r.state {
                RuleState::Announced => match self.compliance(d, r.at) {
                    None => {
                        self.rules[i].state = RuleState::Active;
                        self.tell(Topic::Rule, format!("{} now in force", d.title), d.text.clone(), Some(r.at), false);
                        dirty = true;
                    }
                    Some((ok, how)) => dirty |= self.judge_rule(i, ok, how),
                },
                RuleState::Overdue if now - r.checked >= 6.0 => {
                    if let Some((ok, how)) = self.compliance(d, r.at) {
                        dirty |= self.judge_rule(i, ok, how);
                    }
                }
                _ => {}
            }
        }
        if dirty {
            self.rebuild();
        }
    }
    fn judge_rule(&mut self, i: usize, ok: bool, how: String) -> bool {
        let d = self.rules[i].def();
        let now = self.now();
        let again = self.rules[i].state == RuleState::Overdue;
        self.rules[i].checked = now;
        if ok {
            self.rules[i].state = RuleState::Active;
            self.reputation.add(now, if again { 0.5 } else { 2.0 }, format!("Met the rule: {}", d.title));
            self.tell(Topic::Rule, format!("{}: requirements met", d.title), how, Some(self.rules[i].at), false);
        } else {
            self.rules[i].state = RuleState::Overdue;
            let fine = Money::zmw(400_000);
            self.money.add(Item::Penalties, -fine);
            self.reputation.add(now, if again { -0.4 } else { -2.0 }, format!("Missed the rule: {}", d.title));
            self.tell(Topic::Rule, format!("{}: requirements not met", d.title), format!("{how} The council has withheld {} and will check again in six months.", text::money(fine)), Some(self.rules[i].at), true);
        }
        true
    }
    pub(crate) fn repeal(&mut self, i: usize) {
        let r = self.rules.remove(i);
        let d = r.def();
        for s in self.rule_segs(d, r.at) {
            match d.effect {
                Effect::Limit { .. } => self.world.net.edit_seg(s).limit = None,
                Effect::NoParking => self.world.net.edit_seg(s).parking_removed = false,
                _ => {}
            }
        }
        self.tell(Topic::Rule, format!("{} repealed", d.title), "The new council has dropped the rule. Traffic will drift back.", Some(r.at), true);
        self.rebuild();
    }

    // ------------------------------------------------------------------ temporary measures
    pub fn add_temp(&mut self, kind: TempKind, seg: Option<SegId>, node: Option<NodeId>, days: u32) -> Result<(), String> {
        let cost = Money(kind.cost().0 * days as i64);
        if !self.money.can_pay(cost) {
            return Err("The budget cannot cover this.".into());
        }
        let same = |t: &Temp| t.kind == kind && t.seg == seg && t.node == node;
        if self.director.temps.iter().any(same) {
            return Err("This measure is already in place here.".into());
        }
        let source = TEMP_SOURCE + self.director.rule_no;
        self.director.rule_no += 1;
        let mut t = Temp { kind, seg, node, until: self.now() + days as f64, old: None, source };
        match kind {
            TempKind::EventSignals => {
                let n = node.ok_or("Choose a junction.")?;
                let c = &mut self.world.net.edit_node(n).control;
                let old = c.clone();
                let Control::Signals(p) = c else { return Err("This junction has no signals.".into()) };
                event_mode(p);
                t.old = Some(old);
            }
            TempKind::BusLane => {
                let s = seg.ok_or("Choose a road.")?;
                let n = self.world.net.road(s).lanes().len();
                if [true, false].iter().all(|f| self.world.net.road(s).count(*f) < 2) {
                    return Err("The road needs at least two lanes in one direction.".into());
                }
                let lanes = self.world.net.road(s).lanes();
                let many: Vec<bool> = lanes.iter().map(|l| l.idx == 0 && self.world.net.road(s).count(l.forward) > 1).collect();
                let x = self.world.net.edit_seg(s);
                x.rules.resize(n, Default::default());
                for (r, k) in x.rules.iter_mut().zip(many) {
                    // A lane the player already keeps for buses stays theirs.
                    if k && r.mask != Some(ClassMask::TRANSIT) {
                        r.mask = Some(ClassMask::TRANSIT);
                        r.hours = Some(TEMP_HOURS);
                    }
                }
            }
            TempKind::Close => {
                seg.ok_or("Choose a road.")?;
            }
        }
        self.money.add(Item::Measures, -cost);
        self.director.temps.push(t);
        self.rebuild();
        Ok(())
    }
    pub(crate) fn end_temps(&mut self) {
        let now = self.now();
        if !self.director.temps.iter().any(|t| t.until <= now) {
            return;
        }
        let (over, keep): (Vec<Temp>, Vec<Temp>) = std::mem::take(&mut self.director.temps).into_iter().partition(|t| t.until <= now);
        self.director.temps = keep;
        for t in over {
            if let (Some(n), Some(old)) = (t.node.filter(|n| self.world.net.nodes().contains(*n)), t.old) {
                let now = self.world.net.node(n).control.clone();
                let mut lent = old.clone();
                if let Control::Signals(p) = &mut lent {
                    event_mode(p);
                }
                if now == lent {
                    self.world.net.edit_node(n).control = old;
                } else if let (Control::Signals(mut p), Control::Signals(lent), Control::Signals(old)) = (now, lent, old) {
                    // The junction has changed since: only what the event altered goes back.
                    for ((s, l), o) in p.stages.iter_mut().zip(&lent.stages).zip(&old.stages) {
                        if s.max == l.max && s.green == l.green {
                            (s.max, s.green) = (o.max, o.green);
                        }
                    }
                    self.world.net.edit_node(n).control = Control::Signals(p);
                }
                self.world.net.light(n);
            }
            if t.kind == TempKind::BusLane
                && let Some(s) = t.seg.filter(|s| self.world.net.segs().contains(*s))
            {
                self.world.net.edit_seg(s).rules.iter_mut().filter(|r| r.mask == Some(ClassMask::TRANSIT) && r.hours == Some(TEMP_HOURS)).for_each(|r| (r.mask, r.hours) = (None, None));
            }
            self.tell(Topic::Network, format!("{} has ended", t.kind.name()), "The road is back to normal.", None, false);
        }
        self.rebuild();
    }
}
