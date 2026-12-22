//! City programmes: things money can buy besides roads. Each has a price to set up, a monthly cost
//! and a real effect on how people travel.
use crate::extra::Running;
use crate::game::Topic;
use crate::*;
use lwr_core::*;
use lwr_world::Control;

pub struct Programme {
    pub id: &'static str,
    pub title: &'static str,
    pub text: &'static str,
    pub setup: i64,
    pub month: i64,
}
pub const PROGRAMMES: [Programme; 10] = [
    Programme { id: "recovery", title: "Recovery patrols", text: "Tow trucks wait beside the main roads. They set out at once after a crash or breakdown, and clear it in little more than half the time.", setup: 2_000_000, month: 90_000 },
    Programme { id: "safety", title: "Safer drivers", text: "Checks, training and advice for drivers. About a third fewer crashes.", setup: 1_500_000, month: 110_000 },
    Programme { id: "control", title: "Traffic control centre", text: "Engineers retime the three signalled junctions that waste the most time, every month. They may replace timings you have set.", setup: 6_000_000, month: 140_000 },
    Programme { id: "stagger", title: "Staggered hours", text: "Employers let people start earlier or later. The rush lasts longer, but its peak is lower.", setup: 1_000_000, month: 70_000 },
    Programme { id: "home", title: "Work from home", text: "Firms are helped to let their staff work at home. One commute in eight does not happen.", setup: 3_000_000, month: 120_000 },
    Programme { id: "school", title: "Walking school buses", text: "Volunteers walk children to school in groups, so most parents need not drive them there.", setup: 800_000, month: 60_000 },
    Programme { id: "fares", title: "Half-price bus fares", text: "Fares are halved. More people choose the bus, and each brings in less. It needs bus lines that go where people go.", setup: 500_000, month: 40_000 },
    Programme { id: "freight", title: "Night deliveries", text: "Shops take deliveries before dawn. About half of all delivery rounds leave the daytime roads.", setup: 1_200_000, month: 80_000 },
    Programme { id: "news", title: "Live travel news", text: "Signs and radio tell drivers about queues. They choose their routes better, and some of them will find your quiet streets.", setup: 2_500_000, month: 60_000 },
    Programme { id: "trees", title: "Quiet surfacing and trees", text: "Softer road surfaces and rows of trees take a fifth off the noise that homes hear.", setup: 5_000_000, month: 100_000 },
];

impl Game {
    pub fn has(&self, id: &str) -> bool {
        self.extra.programmes.iter().any(|p| p.id == id)
    }
    pub fn programme_costs(&self) -> Money {
        Money::zmw(PROGRAMMES.iter().filter(|p| self.has(p.id)).map(|p| p.month).sum())
    }
    pub fn start_programme(&mut self, id: &str) -> Result<(), String> {
        let p = PROGRAMMES.iter().find(|p| p.id == id).ok_or("There is no such programme.")?;
        if self.has(id) {
            return Err("This programme is already running.".into());
        }
        let cost = Money::zmw(p.setup);
        if !self.money.can_pay(cost) {
            return Err(format!("Setting this up costs {}, more than the budget holds.", text::money(cost)));
        }
        self.money.add(Item::Measures, -cost);
        self.extra.programmes.push(Running { id: id.into(), since: self.now() });
        self.set_policy();
        Ok(())
    }
    pub fn stop_programme(&mut self, id: &str) {
        self.extra.programmes.retain(|p| p.id != id);
        self.set_policy();
    }
    /// Hands the effects to the traffic simulation.
    pub(crate) fn set_policy(&mut self) {
        self.traffic.policy = lwr_traffic::Policy { stagger: self.has("stagger"), work_at_home: self.has("home"), walk_to_school: self.has("school"), fares: if self.has("fares") { 0.5 } else { 1.0 }, night_freight: self.has("freight"), news: self.has("news") };
    }
    pub(crate) fn month_programmes(&mut self) {
        let cost = self.programme_costs();
        self.money.add(Item::Measures, -cost);
        if self.has("control") {
            self.retime();
        }
    }
    fn retime(&mut self) {
        let busy: Vec<NodeId> = self.director.temps.iter().filter_map(|t| t.node).collect();
        let list: Vec<NodeId> = self.worst_junctions(60).into_iter().map(|x| x.0).filter(|n| self.has_signals(*n) && !busy.contains(n)).take(3).collect();
        let mut names = vec![];
        for n in list {
            let Some((p, _)) = self.suggest_timings(n) else { continue };
            if matches!(&self.world.net.node(n).control, Control::Signals(old) if *old == p) {
                continue;
            }
            self.world.net.edit_node(n).control = Control::Signals(p);
            names.push(self.world.node_name(n));
        }
        if !names.is_empty() {
            self.rebuild();
            self.tell(Topic::Network, "Signals retimed", format!("The traffic control centre has new timings for {}.", names.join("; ")), None, false);
        }
    }
}
