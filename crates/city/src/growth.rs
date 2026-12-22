//! City drift, growth pulled by roads, and harm done by them (C38).
use crate::game::Topic;
use crate::*;
use lwr_core::grid::Aabb;
use lwr_core::*;
use lwr_traffic::ZONES;
use lwr_world::area::CELLS;
use lwr_world::{AreaMap, Control, Owner, RoadClass, SiteKind, World};
use serde::{Deserialize, Serialize};

/// A planned change nobody can stop.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Drift {
    pub title: String,
    pub text: String,
    /// Month announced, month begun.
    pub told: u32,
    pub start: u32,
    pub announced: bool,
    /// Cells still to change, nearest first, with their new kind and level.
    pub queue: Vec<(u32, AreaType, u8)>,
    /// Cells changed each month.
    pub pace: u8,
    /// A site that closes and reopens somewhere else.
    pub site: Option<(String, [f32; 2])>,
    pub at: Vec2,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Zone {
    /// Journey ratio when first measured.
    pub base: f32,
    pub pressure: f32,
    /// Months spent above the threshold.
    pub since: u32,
    pub last_rise: i64,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Growth {
    pub zones: Vec<Zone>,
    /// Satisfaction of each cell with homes, 0 to 1; 0 where nobody lives.
    pub content: Vec<f32>,
    /// Noise and severance per cell, 0 to 1.
    pub noise: Vec<f32>,
    /// Fades month by month: demolition, closures and events nearby.
    pub upset: Vec<f32>,
    pub low: Vec<u8>,
    pub drifts: Vec<Drift>,
    /// Months at which building work finishes.
    pub sites_due: Vec<f64>,
    pub changed: Vec<(f64, u32, String)>,
    /// Share of the journeys people would like to make that they still set out on. Bad traffic keeps some at home.
    pub stay: f32,
}

fn disc(at: Vec2, r: f32) -> Vec<u32> {
    let mut v: Vec<(f32, u32)> = (0..CELLS * CELLS).map(|i| (AreaMap::centre(i).distance(at), i as u32)).filter(|x| x.0 < r).collect();
    v.sort_by(|a, b| a.0.total_cmp(&b.0));
    v.into_iter().map(|x| x.1).collect()
}

impl Growth {
    pub fn new(w: &World, seed: u64) -> Self {
        let n = w.areas.cells.len();
        let mut g = Self { zones: vec![Zone { last_rise: -12, ..Default::default() }; ZONES * ZONES], content: vec![0.0; n], noise: vec![0.0; n], upset: vec![0.0; n], low: vec![0; n], stay: 1.0, ..Default::default() };
        // The long changes are drawn up when the game begins, within bands, so every game differs.
        let mut r = Rng::new(seed ^ 0xd21f7);
        use AreaType::*;
        let mut add = |title: &str, text: &str, at: Vec2, radius: f32, kind: AreaType, level: u8, month: i32, lead: i32, pace: u8, site: Option<(&str, [f32; 2])>| {
            let at = at + vec2(r.range(-120.0, 120.0), r.range(-120.0, 120.0));
            let start = (month + r.int(-5, 5)).max(6) as u32 + LEAD as u32;
            let queue = disc(at, radius * r.range(0.85, 1.15)).into_iter().filter(|i| w.areas.cells[*i as usize].kind != Water).map(|i| (i, kind, level)).collect();
            g.drifts.push(Drift { title: title.into(), text: text.into(), told: start.saturating_sub(lead as u32), start, announced: false, queue, pace, site: site.map(|s| (s.0.into(), s.1)), at });
        };
        add("Homes planned east of Riverside", "Developers will build over the fields east of Riverside North.", vec2(1950.0, 900.0), 320.0, Residential, 2, 18, 8, 2, None);
        add("Southgate fills in", "Blocks of flats will replace houses in Southgate.", vec2(500.0, -1700.0), 330.0, Residential, 3, 34, 10, 2, None);
        add("Industry moves west", "Works in Kabwata will wind down while new sheds rise at Mill Hill.", vec2(-1850.0, 1350.0), 380.0, Industry, 3, 50, 18, 2, None);
        add("Old works make way", "Closed works at the north end of Kabwata will become shops and offices.", vec2(1500.0, -600.0), 300.0, Commercial, 2, 64, 12, 2, None);
        add("Westbank Market becomes a second centre", "Offices and shops are moving to Westbank, where rents are lower.", vec2(-1400.0, 50.0), 380.0, Commercial, 3, 78, 14, 2, None);
        add("The freight depot relocates", "Copperline will close its Kabwata depot and reopen beside the western road.", vec2(-2050.0, -500.0), 260.0, Industry, 2, 94, 20, 2, Some(("Copperline Freight Depot", [-2050.0, -500.0])));
        add("Chibolya rebuilt", "Permanent housing will replace the informal streets of Chibolya.", vec2(-650.0, 1700.0), 420.0, Residential, 2, 108, 14, 3, None);
        add("The northern suburb", "A new suburb will follow the Great North Road.", vec2(250.0, 2000.0), 430.0, Residential, 2, 128, 16, 2, None);
        add("The hospital moves", "The Central Hospital has outgrown its site and will move north of the river.", vec2(700.0, 1250.0), 180.0, Commercial, 1, 146, 24, 2, Some(("Central Hospital", [700.0, 1250.0])));
        add("Riverside rises", "Riverside North is the place to live, and its houses give way to towers.", vec2(1100.0, 650.0), 480.0, Residential, 3, 160, 12, 3, None);
        add("A business park by the motorway", "Warehouses and offices will gather around the southern interchange.", vec2(900.0, -2350.0), 360.0, Industry, 2, 180, 16, 2, None);
        add("The south coast of the lake", "Lodges and flats are planned along the shore.", vec2(-900.0, -1750.0), 330.0, Escarpment, 2, 198, 12, 2, None);
        g
    }
    pub fn building_due(&mut self, now: f64) -> bool {
        let n = self.sites_due.len();
        self.sites_due.retain(|t| *t > now);
        self.sites_due.len() < n
    }
    pub fn mean_content(&self) -> f32 {
        let v: Vec<f32> = self.content.iter().copied().filter(|c| *c > 0.0).collect();
        if v.is_empty() { 0.7 } else { v.iter().sum::<f32>() / v.len() as f32 }
    }
    /// Demolition is not forgotten quickly.
    pub fn anger(&mut self, w: &World, at: impl Iterator<Item = Vec2>) {
        let _ = w;
        for p in at {
            let i = AreaMap::index(p);
            self.upset[i] = (self.upset[i] + 0.12).min(0.6);
            for n in AreaMap::neighbours(i) {
                self.upset[n] = (self.upset[n] + 0.03).min(0.6);
            }
        }
    }
    pub fn disturb(&mut self, at: Vec2, r: f32, by: f32) {
        for i in disc(at, r) {
            self.upset[i as usize] = (self.upset[i as usize] + by).min(0.6);
        }
    }
}

impl Game {
    pub(crate) fn month_growth(&mut self) {
        let month = self.clock().day() as u32;
        let goal = (1.65 / self.city_ratio().max(0.1)).powf(1.4).clamp(0.4, 1.0);
        self.growth.stay += (goal - self.growth.stay) * 0.3;
        self.set_factors();
        self.measure_noise();
        self.run_drift(month);
        self.pull_growth(month as i64);
        self.lose_residents(month as i64);
        self.growth.upset.iter_mut().for_each(|u| *u *= 0.82);
        self.growth.changed.retain(|c| self.traffic.clock - c.0 < 24.0);
    }

    /// Noise and severance from the roads around each home, and what residents make of it all.
    fn measure_noise(&mut self) {
        let cells = self.world.areas.cells.len();
        let foot: Vec<Vec2> = self.world.net.nodes().values().filter(|n| n.crossing).map(|n| n.pos).chain(self.world.net.segs().iter().filter(|(s, _)| self.world.net.road(*s).class == RoadClass::Path).map(|(_, x)| x.curve.at(0.5))).collect();
        let soft = if self.has("trees") { 0.8 } else { 1.0 };
        for i in 0..cells {
            let c = self.world.areas.cells[i];
            if !matches!(c.kind, AreaType::Residential | AreaType::Commercial | AreaType::Escarpment) {
                (self.growth.content[i], self.growth.noise[i]) = (0.0, 0.0);
                continue;
            }
            let p = AreaMap::centre(i);
            let mut noise = 0.0;
            for s in self.graph.grid.query(&Aabb::around(p, 150.0)) {
                let Some(q) = self.graph.seg(s) else { continue };
                let seg = self.world.net.seg(s);
                if seg.structure == Structure::Tunnel {
                    continue;
                }
                let (_, away) = q.centre.nearest(p);
                let near = (1.0 - away / 170.0).max(0.0);
                let r = self.world.net.road(s);
                let class = match r.class {
                    RoadClass::Motorway => 0.30,
                    RoadClass::Arterial | RoadClass::Ramp | RoadClass::Ring => 0.12,
                    RoadClass::Collector | RoadClass::Rural => 0.05,
                    _ => 0.015,
                };
                let flow: f32 = q.links.iter().filter(|l| **l != NO_IX).map(|l| self.traffic.flow.hourly(self.traffic.flow.stats.link_flow[*l as usize])).sum();
                let speed = (self.world.net.limit(s) / 60.0).powi(2).min(2.5);
                noise += near * near * (class + flow / 9000.0) * (0.4 + 0.6 * speed) * (q.centre.len() / 90.0).min(1.5);
            }
            // People can cross and get about: some relief.
            let relief = foot.iter().filter(|f| f.distance(p) < 180.0).count().min(3) as f32 * 0.05;
            let noise = (noise * soft * self.tuning.harm_road_weight - relief).clamp(0.0, 1.0);
            self.growth.noise[i] = noise;
            let z = &self.traffic.access[lwr_traffic::zone_of(p)];
            let move_ = if z.trips > 3.0 { ((z.ratio - 1.2) / 2.5).clamp(0.0, 1.0) } else { 0.15 };
            let want = (0.95 - 0.55 * noise - 0.38 * move_ - self.growth.upset[i] - (1.0 - self.growth.stay) * 0.25).clamp(0.05, 1.0);
            let was = self.growth.content[i];
            self.growth.content[i] = if was == 0.0 { want } else { was + (want - was) * 0.3 };
        }
    }

    fn run_drift(&mut self, month: u32) {
        let now = self.now();
        let mut say = vec![];
        let mut work: Vec<(u32, AreaType, u8)> = vec![];
        let mut moves = vec![];
        for d in &mut self.growth.drifts {
            if !d.announced && month >= d.told {
                d.announced = true;
                let c = Clock { t: d.start as f64 };
                say.push((d.title.clone(), format!("{} Work is expected to begin on {}. This will happen whatever you build, so plan for the traffic it brings.", d.text, text::date(c)), d.at));
            }
            if month >= d.start && !d.queue.is_empty() {
                if let Some(s) = d.site.take() {
                    moves.push(s);
                }
                let n = (d.pace as usize).min(d.queue.len());
                work.extend(d.queue.drain(..n));
                if d.queue.is_empty() {
                    say.push((format!("{}: finished", d.title), "The last of the building sites is closing. Expect the new traffic to settle over the coming months.".into(), d.at));
                }
            }
        }
        self.growth.drifts.retain(|d| !d.queue.is_empty());
        for (t, x, at) in say {
            self.tell(Topic::Growth, t, x, Some(at), true);
        }
        for (name, to) in moves {
            self.move_site(&name, to.into());
        }
        let mut new_streets = false;
        for (i, kind, level) in work {
            let c = self.world.areas.cells[i as usize];
            if c.kind == AreaType::Water || c.kind == kind && c.level >= level {
                continue;
            }
            let was = c.urban();
            self.world.change_cell(i as usize, kind, level, now);
            new_streets |= !was;
            self.growth.sites_due.push(now + 2.3);
            self.growth.changed.push((now, i, "planned change".into()));
            self.dirty_dir = true;
        }
        // Industry that leaves goes from the oldest works.
        if new_streets {
            self.rebuild();
        } else {
            self.scenery += 1;
        }
    }
    fn move_site(&mut self, name: &str, to: Vec2) {
        let Some((id, b)) = self.world.buildings.iter().find(|(_, b)| b.site.as_ref().is_some_and(|s| s.1 == name)).map(|(i, b)| (i, b.clone())) else { return };
        let kind = b.site.as_ref().unwrap().0;
        if let Some(new) = self.world.place_site(kind, name, to) {
            self.world.remove_building(id);
            let at = self.world.buildings[new].obb.c;
            self.world.fill(&[b.cell as usize].into(), self.traffic.clock);
            self.dirty_dir = true;
            self.tell(Topic::Growth, format!("{name} has moved"), format!("It now stands in {}. Journeys to it will change at once.", self.world.district(at)), Some(at), true);
        }
    }

    /// Better access pulls building towards it, a year or more later and never more than one level a year.
    fn pull_growth(&mut self, month: i64) {
        let threshold = self.tuning.growth_threshold;
        let lag = self.tuning.growth_lag_months;
        // Nobody invests where nobody can get through: ordinary growth waits until the city moves again.
        let moving = self.city_ratio() < 1.9;
        let mut rises: Vec<(usize, bool)> = vec![];
        for z in 0..ZONES * ZONES {
            let a = self.traffic.access[z];
            let zone = &mut self.growth.zones[z];
            if a.trips < 3.0 {
                continue;
            }
            if zone.base == 0.0 {
                zone.base = a.ratio;
                continue;
            }
            // The city grows a little by itself; good roads speed it up, with diminishing returns.
            let gain = ((zone.base / a.ratio.max(1.0)) - 1.0).clamp(-0.6, 1.0);
            let pull = if gain > 0.0 { gain.sqrt() * 0.3 } else { gain * 0.3 };
            zone.pressure += (0.09 + pull - zone.pressure) * 0.12;
            // People get used to what they have.
            zone.base += (a.ratio - zone.base) * 0.02;
            zone.since = if zone.pressure > threshold { zone.since + 1 } else { 0 };
            let slow = moving && (zone.last_rise < 0 && month > 30 || month - zone.last_rise > 40) && (z as i64 + month) % 23 == 0;
            if month - zone.last_rise >= 12 && (zone.since >= lag || slow && zone.pressure > 0.03) {
                rises.push((z, zone.since >= lag));
            }
        }
        for (z, roads) in rises.into_iter().take(3) {
            self.raise_zone(z, roads, month);
        }
    }
    fn raise_zone(&mut self, z: usize, roads: bool, month: i64) {
        let mid = vec2((z % ZONES) as f32 * 600.0 - 2700.0, (z / ZONES) as f32 * 600.0 - 2700.0);
        let now = self.now();
        let cells = &self.world.areas.cells;
        let mut fit: Vec<(f32, usize, AreaType, u8)> = vec![];
        for i in 0..cells.len() {
            let p = AreaMap::centre(i);
            if (p - mid).abs().max_element() > 300.0 {
                continue;
            }
            let c = cells[i];
            let happy = if self.growth.content[i] > 0.0 { self.growth.content[i] } else { 0.6 };
            if c.urban() && c.level < c.kind.max_level() && happy > self.tuning.satisfaction_floor {
                fit.push((2.0 + happy, i, c.kind, c.level + 1));
            } else if c.kind == AreaType::Countryside
                && let Some(n) = AreaMap::neighbours(i).find(|n| cells[*n].urban())
            {
                fit.push((1.0 + happy, i, if cells[n].kind == AreaType::Escarpment { AreaType::Residential } else { cells[n].kind }, 1));
            }
        }
        fit.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
        let take = if roads { 5 } else { 2 };
        let list: Vec<_> = fit.into_iter().take(take).collect();
        if list.is_empty() {
            return;
        }
        let at = AreaMap::centre(list[0].1);
        let mut streets = false;
        let cause = if roads { self.new_road_near(mid) } else { None };
        for (_, i, kind, level) in &list {
            streets |= !self.world.areas.cells[*i].urban();
            self.world.change_cell(*i, *kind, *level, now);
            self.growth.changed.push((now, *i as u32, if roads { "growth pulled by better roads".into() } else { "ordinary growth".into() }));
        }
        self.growth.sites_due.push(now + 2.3);
        self.growth.zones[z].last_rise = month;
        self.growth.zones[z].since = 0;
        self.dirty_dir = true;
        let where_ = self.world.district(at).to_string();
        let text = match (&cause, roads) {
            (Some(r), _) => format!("New building has started in {where_} because journeys there became quicker after you built {r}. More homes and jobs will bring more traffic."),
            (None, true) => format!("New building has started in {where_} because journeys there have become quicker."),
            _ => format!("A few plots in {where_} are being rebuilt at higher density."),
        };
        // Everyday building work is there to be seen; only growth with a cause is news.
        if roads || cause.is_some() {
            self.tell(Topic::Growth, format!("Growth in {where_}"), text, Some(at), roads);
        }
        if streets {
            self.rebuild();
        } else {
            self.scenery += 1;
        }
    }
    /// The player's most important recent road near a place, by name.
    fn new_road_near(&self, p: Vec2) -> Option<String> {
        let now = self.now() as f32;
        self.world.net.segs().iter().filter(|(_, s)| s.owner == Owner::Player && s.built > 0.0 && now - s.built < 48.0 && s.curve.at(0.5).distance(p) < 700.0).max_by_key(|(id, _)| self.world.net.road(*id).class).map(|(id, _)| self.world.road_name(id))
    }

    /// Homes that stay unhappy empty out; residents may protest.
    fn lose_residents(&mut self, month: i64) {
        let floor = self.tuning.satisfaction_floor;
        let mut worst: Option<(f32, usize)> = None;
        for i in 0..self.growth.content.len() {
            let c = self.growth.content[i];
            if c == 0.0 {
                continue;
            }
            let low = &mut self.growth.low[i];
            *low = if c < floor { low.saturating_add(1) } else { 0 };
            if *low >= 9 && worst.is_none_or(|w| c < w.0) {
                worst = Some((c, i));
            }
        }
        let Some((_, i)) = worst else { return };
        if month % 4 != 0 {
            return;
        }
        self.growth.low[i] = 0;
        let at = AreaMap::centre(i);
        let place = self.world.district(at).to_string();
        let why = if self.growth.noise[i] > 0.3 {
            let road = self.graph.grid.query(&Aabb::around(at, 150.0)).into_iter().filter(|s| self.graph.seg(*s).is_some()).max_by_key(|s| self.world.net.road(*s).class).map(|s| self.world.road_name(s)).unwrap_or_default();
            format!("They blame the noise and danger of {road}.")
        } else if self.growth.upset[i] > 0.15 {
            "They are still angry about recent demolition and closures.".into()
        } else {
            "They say it takes too long to get anywhere.".into()
        };
        let c = self.world.areas.cells[i];
        if c.level > 1 {
            let now = self.now();
            self.world.change_cell(i, c.kind, c.level - 1, now);
            self.growth.sites_due.push(now + 2.3);
            self.growth.changed.push((now, i as u32, "residents moving away".into()));
            self.dirty_dir = true;
            self.scenery += 1;
        }
        self.reputation.add(self.traffic.clock, -0.8, format!("Unhappy residents in {place}"));
        self.tell(Topic::Growth, format!("Residents of {place} protest"), format!("{why} Some are moving away. Quieter routes, lower limits, crossings and tunnels all help."), Some(at), true);
    }

    pub fn sites(&self) -> impl Iterator<Item = (BuildingId, SiteKind, &str, Vec2)> {
        self.world.buildings.iter().filter_map(|(i, b)| b.site.as_ref().map(|s| (i, s.0, s.1.as_str(), b.obb.c)))
    }
    pub fn has_signals(&self, n: NodeId) -> bool {
        matches!(self.world.net.node(n).control, Control::Signals(_))
    }
}
