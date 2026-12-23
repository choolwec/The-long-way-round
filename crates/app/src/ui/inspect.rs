//! The panel about whatever was clicked, with everything that can be changed there.
use super::*;
use crate::app::App;
use crate::tools::Op;
use egui::{CollapsingHeader, ComboBox, DragValue, ScrollArea, Slider};
use lwr_city::inspect::Sheet;
use lwr_city::rules::TempKind;
use lwr_world::signals::{PlanStyle, plan_for};
use lwr_world::{Ban, Control, LaneLink, LaneRule, Merge, Owner, Sign, SignalPlan, Stage, TollGate};

#[derive(Default)]
pub struct SheetCache {
    at: Option<Instant>,
    pub(super) sheet: Option<Sheet>,
    price: Option<(u16, Result<Money, String>)>,
    want: u16,
    days: u32,
    /// Page of the panel.
    pub tab: usize,
    /// Values being dragged, applied when let go.
    limit: Option<f32>,
}
impl SheetCache {
    pub fn page(tab: usize) -> Self {
        Self { tab, ..Default::default() }
    }
}
const WHO: [(&str, ClassMask); 6] = [("Everyone", ClassMask::ALL), ("Buses, minibuses and taxis", ClassMask::TRANSIT), ("Buses only", ClassMask::BUS_ONLY), ("Lorries only", ClassMask::LORRY), ("No lorries", ClassMask::NO_LORRY), ("Closed", ClassMask(1 << 7))];

/// Three switches for left, ahead and right. True when one was clicked.
fn turns(ui: &mut Ui, m: &mut TurnMask) -> bool {
    let mut changed = false;
    for t in [Turn::Left, Turn::Ahead, Turn::Right] {
        let bits = if t == Turn::Right { t.bit() | Turn::UTurn.bit() } else { t.bit() };
        if ui.add(egui::Button::selectable(*m & t.bit() != 0, RichText::new(["Left", "Ahead", "Right"][t as usize]).small())).clicked() {
            *m = if *m & t.bit() != 0 { *m & !bits } else { *m | bits };
            changed = true;
        }
    }
    changed
}
/// A road at a junction with the side it lies on, because both arms often carry the same name.
fn arm_name(g: &Game, n: NodeId, s: SegId) -> String {
    let x = g.world.net.seg(s);
    let len = x.curve.length();
    let near = 40f32.min(len) / len.max(1.0);
    let p = x.curve.at(if x.a == n { near } else { 1.0 - near }) - g.world.net.node(n).pos;
    const SIDES: [&str; 8] = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"];
    let i = (p.y.atan2(p.x) / std::f32::consts::FRAC_PI_4).round().rem_euclid(8.0) as usize;
    format!("{}, {}", SIDES[i], g.world.road_name(s))
}
fn hours_picker(ui: &mut Ui, id: impl std::hash::Hash + std::fmt::Debug, h: &mut Option<(u8, u8)>) -> bool {
    let was = *h;
    let name = |h: Option<(u8, u8)>| h.map_or("All day".to_string(), |(a, b)| format!("{a:02}:00 to {b:02}:00"));
    ComboBox::from_id_salt(id).width(120.0).selected_text(name(*h)).show_ui(ui, |ui| {
        for x in [None, Some((6, 9)), Some((16, 19)), Some((7, 19)), Some((22, 6)), Some((9, 16))] {
            ui.selectable_value(h, x, name(x));
        }
    });
    was != *h
}

impl App {
    pub(super) fn inspector(&mut self, ctx: &Context, g: &mut Game) {
        if self.pick == Pick::None {
            return;
        }
        if self.sheet.at.is_none_or(|t| crate::clock::since(t).as_secs_f32() > 0.35) {
            self.sheet.at = Some(crate::clock::now());
            self.sheet.sheet = match self.pick {
                Pick::Vehicle(v) => g.vehicle_sheet(v),
                Pick::Road(s) => g.road_sheet(s),
                Pick::Junction(n) => g.junction_sheet(n),
                Pick::Building(b) => g.building_sheet(b),
                Pick::Stop(s) => g.stop_sheet(s),
                Pick::Area(p) => Some(g.area_sheet(p)),
                Pick::None => None,
            };
        }
        let Some(s) = self.sheet.sheet.clone() else { return };
        let mut close = false;
        let tall = ctx.content_rect().height();
        egui::Area::new(Id::unique("inspector")).anchor(Align2::RIGHT_TOP, vec2(-8.0, 72.0)).show(ctx, |ui| {
            card().show(ui, |ui| {
                ui.set_width(346.0);
                ui.horizontal(|ui| {
                    ui.vertical(|ui| {
                        ui.set_width(306.0);
                        ui.add(egui::Label::new(RichText::new(&s.title).size(18.0).strong()).wrap());
                        ui.add(egui::Label::new(dim(&s.subtitle)).wrap());
                    });
                    ui.with_layout(Layout::right_to_left(Align::TOP), |ui| close = ui.button("×").on_hover_text("Close").clicked());
                });
                ui.separator();
                let pages: &[&str] = match self.pick {
                    Pick::Road(x) if g.world.net.segs().get(x).is_some_and(|x| x.owner != Owner::Authority) => &["About", "Change", "Rules", "Lanes", "Toll"],
                    Pick::Junction(n) if g.world.net.nodes().get(n).is_some_and(|n| n.segs().iter().any(|s| g.world.net.seg(*s).owner != Owner::Authority)) => &["About", "Control", "Lanes", "Rules"],
                    _ => &[],
                };
                if pages.is_empty() {
                    self.sheet.tab = 0;
                } else {
                    ui.horizontal(|ui| {
                        ui.spacing_mut().item_spacing.x = 4.0;
                        for (i, t) in pages.iter().enumerate() {
                            if choice(ui, self.sheet.tab == i, *t).clicked() {
                                self.sheet.tab = i;
                            }
                        }
                    });
                }
                let room = (tall - 285.0 - if self.overlay != Overlay::Off { 130.0 } else { 0.0 }).max(220.0);
                ScrollArea::vertical().max_height(room).min_scrolled_height(room).show(ui, |ui| {
                    ui.set_width(336.0);
                    match self.pick {
                        Pick::Vehicle(v) => self.vehicle_actions(ui, g, v),
                        Pick::Road(x) => self.road_actions(ui, g, x),
                        Pick::Junction(n) => self.junction_actions(ui, g, n),
                        Pick::Stop(x) => {
                            if ui.button("Remove this stop").clicked() {
                                g.traffic.transit.remove_stop(x);
                                self.audio.effect(lwr_audio::Effect::Demolish);
                            }
                        }
                        _ => {}
                    }
                    if self.sheet.tab == 0 {
                        self.sheet_body(ui, &s);
                    }
                });
            });
        });
        if close {
            self.set_pick(Pick::None);
        }
        if let Pick::Junction(n) = self.pick && self.open.lanes && g.world.net.nodes().contains(n) {
            self.tutor.did(Did::Lanes);
            self.lane_handles(ctx, g, n);
        }
    }

    fn sheet_body(&mut self, ui: &mut Ui, s: &Sheet) {
        if !s.findings.is_empty() {
            header(ui, "Why traffic is held up here");
            for f in &s.findings {
                ui.horizontal(|ui| {
                    bar(ui, f.weight, BAD, 46.0);
                    ui.add(egui::Label::new(RichText::new(&f.what).strong()).wrap());
                });
                ui.add(egui::Label::new(dim(&f.advice)).wrap());
            }
        }
        for x in s.sections.iter().filter(|x| !x.rows.is_empty()) {
            header(ui, &x.name);
            for (a, b) in &x.rows {
                ui.horizontal_top(|ui| {
                    ui.allocate_ui_with_layout(vec2(112.0, 18.0), Layout::left_to_right(Align::TOP).with_main_wrap(true), |ui| ui.label(dim(a)));
                    ui.add_space((118.0 - ui.min_rect().width()).max(0.0));
                    let mut c = b.chars();
                    let b: String = c.next().into_iter().flat_map(char::to_uppercase).chain(c).collect();
                    ui.add(egui::Label::new(b).wrap());
                });
            }
        }
        if !s.bars.is_empty() {
            header(ui, &s.bars_title);
            for b in &s.bars {
                ui.horizontal(|ui| {
                    bar(ui, b.share, GOLD, 70.0);
                    ui.label(RichText::new(&b.value).small());
                    ui.add(egui::Label::new(RichText::new(&b.name).small()).wrap());
                });
            }
        }
        // The ways this driver could have gone.
        if matches!(self.pick, Pick::Vehicle(_)) && self.route_choices().len() > 1 {
            header(ui, "Routes considered");
            for o in self.route_choices() {
                ui.add(egui::Label::new(RichText::new(format!("{}{}", if o.chosen { "Taken: " } else { "Turned down: " }, o.via)).color(if o.chosen { GOLD } else { INK })).wrap());
                let toll = if o.toll > 0.0 { format!(", toll {}", text::money(Money::from_f64(o.toll as f64))) } else { String::new() };
                ui.add(egui::Label::new(dim(format!("{}{toll}, felt cost {}. {}", text::duration(o.time), text::money(Money::from_f64(o.cost as f64)), o.why)).small()).wrap());
            }
        }
    }

    fn vehicle_actions(&mut self, ui: &mut Ui, g: &mut Game, v: VehId) {
        if let Some(lwr_traffic::Driver::Resident(id)) = g.traffic.flow.veh.get(v).map(|x| x.trip.driver) {
            let known = g.is_friend(id);
            if choice(ui, known, if known { "In touch" } else { "Keep in touch" }).on_hover_text("They will travel every day and write to you when their journey changes").clicked() {
                if known {
                    self.open.friend = Some(id);
                    if !self.open.has(super::Win::People) {
                        self.open.flip(super::Win::People);
                    }
                } else {
                    match g.befriend(id) {
                        Ok(()) => self.note_here("You are now in touch. Look under People.".into()),
                        Err(e) => self.toast(e, true),
                    }
                }
            }
        }
        ui.horizontal_wrapped(|ui| {
            if choice(ui, self.follow, "Follow").on_hover_text(self.set.key(Act::Follow).text()).clicked() {
                self.follow = !self.follow;
                if self.follow {
                    self.cam.goal.distance = self.cam.goal.distance.min(120.0);
                    self.tutor.did(Did::Followed);
                }
            }
            if choice(ui, self.show_day, "Whole day").on_hover_text("Shows every journey this person has planned today").clicked() {
                self.show_day = !self.show_day;
            }
            if choice(ui, self.show_same, "Same destination").on_hover_text("Marks everyone going to the same place").clicked() {
                self.show_same = !self.show_same;
            }
        });
        // A bus goes round and round.
        if g.traffic.flow.veh.get(v).is_some_and(|x| matches!(x.task, lwr_traffic::Task::Bus { .. })) {
            return;
        }
        ui.horizontal(|ui| {
            if ui.small_button("Go to start").clicked() && let Some(x) = g.traffic.flow.veh.get(v) {
                self.follow = false;
                self.cam.go(lwr_people::place_pos(&g.world, x.trip.from), None);
            }
            if ui.small_button("Go to destination").clicked() && let Some(x) = g.traffic.flow.veh.get(v) {
                self.follow = false;
                self.cam.go(lwr_people::place_pos(&g.world, x.trip.to), None);
            }
            if self.show_same {
                ui.label(dim(format!("{} going there", g.same_goal(v).len())).small());
            }
        });
    }

    // ------------------------------------------------------------------ roads
    fn road_actions(&mut self, ui: &mut Ui, g: &mut Game, s: SegId) {
        let Some(seg) = g.world.net.segs().get(s).cloned() else { return };
        let r = g.world.net.road(s).clone();
        tooling::cross_section(ui, &r, vec2(318.0, 34.0));
        if self.sheet.tab == 0 {
            ui.horizontal(|ui| {
                if choice(ui, self.show_users, "Show its users").on_hover_text("Marks every vehicle whose route uses this road").clicked() {
                    self.show_users = !self.show_users;
                }
                if ui.button("Build another like it").on_hover_text("Takes the road tool with this road type").clicked() && let Some(b) = &mut self.bench {
                    b.take(crate::tools::Tool::Road);
                    b.pick_road(seg.road);
                }
            });
            self.temps(ui, g, Some(s), None);
            if seg.owner == Owner::Authority {
                ui.add(egui::Label::new(dim("The council looks after this street. You can close it for a time, but not rebuild it.")).wrap());
            }
            return;
        }
        if self.sheet.tab == 1 {
            if self.sheet.want == 0 {
                self.sheet.want = seg.road;
            }
            let lib = &g.world.net.lib;
            ComboBox::from_id_salt("to type").width(290.0).height(400.0).selected_text(lib.get(self.sheet.want).name.clone()).show_ui(ui, |ui| {
                for (i, t) in lib.types.iter().enumerate().filter(|(_, t)| !t.id.contains('+') && t.one_way() == r.one_way()) {
                    ui.selectable_value(&mut self.sheet.want, i as u16, &t.name);
                }
            });
            let want = self.sheet.want;
            if want != seg.road {
                if self.sheet.price.as_ref().is_none_or(|p| p.0 != want) {
                    let p = self.price_of_change(g, s, want);
                    self.sheet.price = Some((want, p));
                }
                let ok = match &self.sheet.price.as_ref().unwrap().1 {
                    Ok(m) => {
                        ui.label(format!("Costs {}", text::money(*m)));
                        true
                    }
                    Err(e) => {
                        ui.add(egui::Label::new(RichText::new(e).color(BAD)).wrap());
                        false
                    }
                };
                if ui.add_enabled(ok, egui::Button::new("Rebuild")).clicked() {
                    self.do_op(g, &Op::Change { segs: vec![s], road: want, turn: vec![] });
                    self.sheet = SheetCache { tab: self.sheet.tab, ..Default::default() };
                }
            }
            ui.horizontal(|ui| {
                if ui.button("Turn around").on_hover_text("Reverses a one-way road").clicked() {
                    self.adjust(g, "Direction of a road", |n| lwr_world::edit::reverse(n, s));
                }
                if ui.button("Demolish").clicked() {
                    self.do_op(g, &Op::Remove(vec![s]));
                }
            });
        }
        if self.sheet.tab == 2 {
            let mut v = self.sheet.limit.unwrap_or(g.world.net.limit(s));
            ui.horizontal(|ui| {
                ui.label("Speed limit");
                let e = ui.add(Slider::new(&mut v, 20.0..=120.0).step_by(10.0).suffix(" km/h"));
                if e.changed() {
                    self.sheet.limit = Some(v);
                }
                if self.sheet.limit.is_some() && !e.dragged() {
                    self.sheet.limit = None;
                    self.adjust(g, "Speed limit", |n| {
                        n.edit_seg(s).limit = Some(v);
                        Ok(())
                    });
                }
            });
            let mut x = seg.no_overtaking;
            if ui.checkbox(&mut x, "No overtaking").on_hover_text("A solid line along the whole road: nobody changes lane or passes").changed() {
                self.adjust(g, "Overtaking", |n| {
                    n.edit_seg(s).no_overtaking = x;
                    Ok(())
                });
            }
            if r.parking_sides() > 0 {
                let mut x = !seg.parking_removed;
                if ui.checkbox(&mut x, "Parking allowed").changed() {
                    self.adjust(g, "Parking", |n| {
                        n.edit_seg(s).parking_removed = !x;
                        Ok(())
                    });
                }
            }
            // Bans.
            let mine = seg.bans.iter().find(|b| b.source == 0).copied();
            let mut deny = mine.map_or(ClassMask::NONE, |b| b.deny);
            let mut hours = mine.and_then(|b| b.hours);
            ui.label("Keep out");
            let mut changed = false;
            ui.horizontal_wrapped(|ui| {
                for c in [VehClass::Car, VehClass::Van, VehClass::Lorry, VehClass::Motorbike, VehClass::Minibus, VehClass::Taxi] {
                    if ui.add(egui::Button::selectable(deny.has(c), RichText::new(c.name()).small())).clicked() {
                        deny.0 ^= c.mask().0;
                        changed = true;
                    }
                }
                changed |= !deny.is_empty() && hours_picker(ui, "ban hours", &mut hours);
            });
            if changed {
                self.adjust(g, "Vehicle ban", |n| {
                    let e = n.edit_seg(s);
                    e.bans.retain(|b| b.source != 0);
                    if !deny.is_empty() {
                        e.bans.push(Ban { deny, hours, source: 0 });
                    }
                    Ok(())
                });
            }
        }
        if self.sheet.tab == 4 {
            match seg.toll {
            None => {
                ui.add(egui::Label::new(dim("A toll earns money and turns some drivers away. Booths stop every vehicle; free-flow gates do not.")).wrap());
                ui.horizontal(|ui| {
                    for (b, t) in [(true, "Add booths"), (false, "Add a free-flow gate")] {
                        if ui.button(t).clicked() {
                            self.adjust(g, "Toll gate", |n| {
                                n.edit_seg(s).toll = Some(TollGate { price: [10.0, 15.0, 40.0, 5.0, 0.0, 10.0, 10.0, 0.0, 0.0], booths: b });
                                Ok(())
                            });
                        }
                    }
                });
            }
            Some(t) => {
                let id = Id::unique(("toll", s));
                let mut d: TollGate = ui.data(|x| x.get_temp(id)).unwrap_or(t);
                for (i, c) in VehClass::ALL.iter().enumerate().filter(|(i, _)| ![7, 8].contains(i)) {
                    ui.horizontal(|ui| {
                        ui.add_sized(vec2(90.0, 18.0), egui::Label::new(c.name()));
                        ui.add(Slider::new(&mut d.price[i], 0.0..=200.0).prefix("ZMW ").fixed_decimals(2));
                    });
                }
                ui.checkbox(&mut d.booths, "Booths");
                ui.data_mut(|x| x.insert_temp(id, d));
                ui.horizontal(|ui| {
                    if ui.add_enabled(d != t, egui::Button::new("Set these prices")).clicked() {
                        self.adjust(g, "Toll prices", |n| {
                            n.edit_seg(s).toll = Some(d);
                            Ok(())
                        });
                    }
                    if ui.button("Remove the gate").clicked() {
                        ui.data_mut(|x| x.remove::<TollGate>(id));
                        self.adjust(g, "Toll gate", |n| {
                            n.edit_seg(s).toll = None;
                            Ok(())
                        });
                    }
                });
            }
            }
        }
        if self.sheet.tab == 3 {
            self.lane_rules(ui, g, s);
        }
    }

    /// Arrows, bans, solid lines and signs lane by lane.
    fn lane_rules(&mut self, ui: &mut Ui, g: &mut Game, s: SegId) {
        let r = g.world.net.road(s).clone();
        let seg = g.world.net.seg(s).clone();
        let nf = r.count(true);
        let lanes = r.lanes();
        for fwd in [true, false] {
            if r.count(fwd) == 0 {
                continue;
            }
            let end = if fwd { 1 } else { 0 };
            let to = if fwd { seg.b } else { seg.a };
            ui.label(RichText::new(format!("Towards {}", g.world.node_name(to))).strong().small());
            for l in lanes.iter().filter(|l| l.forward == fwd) {
                let k = if fwd { l.idx as usize } else { nf + l.idx as usize };
                let mut rule: LaneRule = seg.rules.get(k).copied().unwrap_or_default();
                let live = g.graph.link_of(s, fwd).map(|x| g.graph.links[x as usize].lanes.start + l.idx as u32).map(|x| g.graph.lanes[x as usize].arrows);
                let mut m = rule.arrows.or(live).unwrap_or(TURNS_ALL);
                let mut changed = false;
                ui.push_id((fwd, l.idx), |ui| {
                    ui.horizontal(|ui| {
                        ui.label(dim(format!("Lane {}", l.idx + 1)).small());
                        if turns(ui, &mut m) {
                            rule.arrows = Some(m).filter(|x| x & 0b111 != 0);
                            changed = true;
                        }
                        if rule.arrows.is_some() && ui.small_button("Auto").on_hover_text("Lets the junction decide again").clicked() {
                            rule.arrows = None;
                            changed = true;
                        }
                    });
                    ui.horizontal(|ui| {
                        ui.add_space(14.0);
                        let now = rule.mask.unwrap_or(l.mask);
                        let mut pick = now;
                        ComboBox::from_id_salt("who").width(150.0).selected_text(WHO.iter().find(|w| w.1 == now).map_or("Mixed", |w| w.0)).show_ui(ui, |ui| {
                            for (t, m) in WHO {
                                ui.selectable_value(&mut pick, m, t);
                            }
                        });
                        if pick != now {
                            rule.mask = Some(pick);
                            changed = true;
                        }
                        if rule.mask.is_some() {
                            changed |= hours_picker(ui, "lane hours", &mut rule.hours);
                        }
                    });
                    if (l.idx as usize) + 1 < r.count(fwd) {
                        ui.horizontal(|ui| {
                            ui.add_space(14.0);
                            ui.label(dim("Solid line").small()).on_hover_text("Length of line before the junction that cannot be crossed to the lane on the right");
                            let id = ui.scope_id().with("solid");
                            let mut v: f32 = ui.data(|d| d.get_temp(id)).unwrap_or(rule.solid.unwrap_or(0.0));
                            let e = ui.add(Slider::new(&mut v, 0.0..=250.0).step_by(5.0).suffix(" m"));
                            if e.changed() {
                                ui.data_mut(|d| d.insert_temp(id, v));
                            }
                            if ui.data(|d| d.get_temp::<f32>(id)).is_some() && !e.dragged() {
                                ui.data_mut(|d| d.remove::<f32>(id));
                                rule.solid = (v > 0.0).then_some(v);
                                changed = true;
                            }
                        });
                    }
                });
                if changed {
                    self.adjust(g, "Lane rule", |n| {
                        let e = n.edit_seg(s);
                        if e.rules.len() <= k {
                            e.rules.resize(nf + r.count(false), Default::default());
                        }
                        e.rules[k] = rule;
                        Ok(())
                    });
                }
            }
            let mut e = seg.ends[end];
            let mut changed = false;
            ui.push_id(("end", fwd), |ui| {
                ui.horizontal(|ui| {
                    ui.label(dim("Choose lanes from").small()).on_hover_text("How far before the junction drivers start moving to the lane they need");
                    let id = ui.scope_id().with("choice");
                    let auto = g.graph.link_of(s, fwd).map_or(100.0, |x| g.graph.links[x as usize].choice);
                    // On a step of the slider already, or showing it would count as a change.
                    let auto = ((auto / 10.0).round() * 10.0).clamp(20.0, 800.0);
                    let mut v: f32 = ui.data(|d| d.get_temp(id)).unwrap_or(e.choice.unwrap_or(auto));
                    let w = ui.add(Slider::new(&mut v, 20.0..=800.0).step_by(10.0).suffix(" m"));
                    if w.changed() {
                        ui.data_mut(|d| d.insert_temp(id, v));
                    }
                    if ui.data(|d| d.get_temp::<f32>(id)).is_some() && !w.dragged() {
                        ui.data_mut(|d| d.remove::<f32>(id));
                        e.choice = Some(v);
                        changed = true;
                    }
                });
                ui.horizontal(|ui| {
                    changed |= ui.checkbox(&mut e.gantry, "Overhead signs").on_hover_text("More drivers move to the right lane early").changed();
                    let was = e.sign;
                    let name = |s: Sign| ["Priority: automatic", "Has priority", "Gives way", "Stops"][s as usize];
                    ComboBox::from_id_salt("sign").selected_text(name(e.sign)).show_ui(ui, |ui| {
                        for x in [Sign::Auto, Sign::Major, Sign::GiveWay, Sign::Stop] {
                            ui.selectable_value(&mut e.sign, x, name(x));
                        }
                    });
                    changed |= was != e.sign;
                });
            });
            if changed {
                self.adjust(g, "Junction approach", |n| {
                    n.edit_seg(s).ends[end] = e;
                    Ok(())
                });
            }
            ui.add_space(4.0);
        }
    }

    fn temps(&mut self, ui: &mut Ui, g: &mut Game, seg: Option<SegId>, node: Option<NodeId>) {
        CollapsingHeader::new("Temporary measures").id_salt("temps").show(ui, |ui| {
            let d = &mut self.sheet.days;
            *d = (*d).max(1);
            ui.horizontal(|ui| {
                ui.label("For");
                let one = *d == 1;
                ui.add(Slider::new(d, 1..=12).suffix(if one { " month" } else { " months" }));
            });
            let days = *d;
            let kinds: &[TempKind] = if node.is_some() { &[TempKind::EventSignals] } else { &[TempKind::Close, TempKind::BusLane] };
            for k in kinds {
                if ui.button(format!("{}, {}", k.name(), text::money(Money(k.cost().0 * days as i64)))).on_hover_text("Starts at once and ends by itself. The money cannot be taken back.").clicked() {
                    match g.add_temp(*k, seg, node, days) {
                        Ok(()) => self.note_here(format!("{} in place.", k.name())),
                        Err(e) => self.toast(e, true),
                    }
                }
            }
            let now = g.now();
            for t in g.director.temps.iter().filter(|t| (seg.is_some() && t.seg == seg) || (node.is_some() && t.node == node)) {
                ui.label(dim(format!("{}: {} left", t.kind.name(), text::plural((t.until - now).ceil() as usize, "month", "months"))));
            }
        });
    }

    // ------------------------------------------------------------------ junctions
    fn junction_actions(&mut self, ui: &mut Ui, g: &mut Game, n: NodeId) {
        let Some(node) = g.world.net.nodes().get(n).cloned() else { return };
        if self.sheet.tab == 0 {
            ui.horizontal(|ui| {
                if choice(ui, self.show_users, "Show its users").on_hover_text("Marks every vehicle whose route comes through here").clicked() {
                    self.show_users = !self.show_users;
                }
                if ui.button("Rebuild…").on_hover_text("Choose another layout for this junction").clicked() && let Some(b) = &mut self.bench {
                    b.take(crate::tools::Tool::Junction);
                }
            });
            if node.segs().iter().all(|s| g.world.net.seg(*s).owner == Owner::Authority) {
                ui.add(egui::Label::new(dim("Only council streets meet here, so the junction is not yours to change.")).wrap());
            }
        }
        if self.sheet.tab == 1 {
        let kind = match &node.control {
            Control::Auto => 0,
            Control::AllWayStop => 1,
            Control::Signals(_) => 2,
        };
        ui.horizontal(|ui| {
            for (i, t) in ["Priority", "All stop", "Signals"].iter().enumerate() {
                if choice(ui, kind == i, *t).clicked() && kind != i {
                    let c = match i {
                        0 => Control::Auto,
                        1 => Control::AllWayStop,
                        _ => Control::Signals(SignalPlan { actuated: true, ..plan_for(&g.graph, n, PlanStyle::Simple, node.crossing) }),
                    };
                    self.adjust(g, "Junction control", |x| {
                        x.edit_node(n).control = c;
                        Ok(())
                    });
                    self.open.signals = None;
                }
            }
        });
        if let Control::Signals(p) = &node.control {
            self.signal_editor(ui, g, n, p);
            self.temps(ui, g, None, Some(n));
        } else {
            ui.add(egui::Label::new(dim(if kind == 0 { "Smaller roads give way to larger ones. Set signs for each road on its Lanes page." } else { "Everybody stops, then goes in turn. Works for light, even traffic." })).wrap());
        }
        }
        if self.sheet.tab == 2 {
            ui.add(egui::Label::new("On the map, click an arriving lane (white), then the lanes it may lead to. Coloured lines show what is allowed now.").wrap());
            ui.horizontal(|ui| {
                if ui.add_enabled(!node.links.is_empty(), egui::Button::new("Back to automatic")).clicked() {
                    self.adjust(g, "Lane connections", |x| {
                        x.edit_node(n).links.clear();
                        Ok(())
                    });
                }
                if !node.links.is_empty() {
                    ui.label(RichText::new("Drawn by hand").color(GOLD).small());
                }
            });
                }
        let open = self.sheet.tab == 2;
        if open != self.open.lanes {
            self.open.lanes = open;
            self.open.lane_from = None;
        }
        if self.sheet.tab == 3 {
            let (mut k, mut u, mut c) = (node.keep_clear, node.allow_uturn, node.crossing);
            let a = ui.checkbox(&mut k, "Yellow box").on_hover_text("Drivers enter only when their exit is clear").changed();
            let b = ui.checkbox(&mut u, "U-turns allowed").changed();
            let d = ui.checkbox(&mut c, "People cross here").changed();
            if a || b || d {
                self.adjust(g, "Junction details", |x| {
                    let e = x.edit_node(n);
                    (e.keep_clear, e.allow_uturn, e.crossing) = (k, u, c);
                    Ok(())
                });
            }
            let mut m = node.merge;
            let which = |m: &Merge| match m {
                Merge::Yield => 0,
                Merge::Zipper => 1,
                Merge::Meter(_) => 2,
            };
            ui.horizontal(|ui| {
                ui.label("Merging");
                ComboBox::from_id_salt("merge").selected_text(["Joining traffic gives way", "Take turns", "Metered by a signal"][which(&m)]).show_ui(ui, |ui| {
                    ui.selectable_value(&mut m, Merge::Yield, "Joining traffic gives way");
                    ui.selectable_value(&mut m, Merge::Zipper, "Take turns");
                    if ui.selectable_label(which(&m) == 2, "Metered by a signal").clicked() {
                        m = Merge::Meter(4.0);
                    }
                });
            });
            if let Merge::Meter(t) = &mut m {
                ui.horizontal(|ui| {
                    ui.label("One vehicle every");
                    ui.add(DragValue::new(t).range(2.0..=15.0).speed(0.1).suffix(" s"));
                });
            }
            if m != node.merge {
                self.adjust(g, "Merging", |x| {
                    x.edit_node(n).merge = m;
                    Ok(())
                });
            }
            // Turn bans.
            let segs = node.segs().to_vec();
            if segs.len() >= 3 {
                ui.label("Turns not allowed");
                for a in &segs {
                    if g.graph.seg(*a).is_none_or(|q| q.links[(g.world.net.seg(*a).b != n) as usize] == NO_IX) {
                        continue;
                    }
                    ui.horizontal_wrapped(|ui| {
                        ui.label(dim(format!("From {}:", arm_name(g, n, *a))).small());
                        for b in segs.iter().filter(|b| *b != a) {
                            let d = lwr_core::geom::turn_angle(-g.world.net.seg(*a).dir_from(n), g.world.net.seg(*b).dir_from(n));
                            let t = if d.abs() < 0.8 { "ahead" } else if d > 0.0 { "left" } else { "right" };
                            // With many roads the same word would come twice, so the compass is used.
                            let side = arm_name(g, n, *b);
                            let t = if segs.len() > 4 { format!("to {}", side.split(',').next().unwrap_or(t)) } else { t.to_string() };
                            let on = node.bans.contains(&(*a, *b));
                            if ui.add(egui::Button::selectable(on, RichText::new(t).small())).on_hover_text(format!("{} into {}", if on { "Allow the turn" } else { "Ban the turn" }, arm_name(g, n, *b))).clicked() {
                                let (a, b) = (*a, *b);
                                self.adjust(g, "Turn ban", |x| {
                                    let e = x.edit_node(n);
                                    if on { e.bans.retain(|q| *q != (a, b)) } else { e.bans.push((a, b)) }
                                    Ok(())
                                });
                            }
                        }
                    });
                }
            }
        }
    }

    fn signal_editor(&mut self, ui: &mut Ui, g: &mut Game, n: NodeId, live: &SignalPlan) {
        if self.open.signals.as_ref().is_none_or(|s| s.0 != n) || self.open.signals_from.as_ref() != Some(live) {
            self.open.signals_from = Some(live.clone());
            self.open.signals = Some((n, live.clone(), String::new()));
        }
        self.tutor.did(Did::Signals);
        let now = g.traffic.flow.lights.get(&n).map(|l| l.stage as usize);
        let (_, mut p, mut why) = self.open.signals.take().unwrap();
        ui.horizontal_wrapped(|ui| {
            for (s, t, tip) in [(PlanStyle::Simple, "Two-way", "Opposite roads go together; right turns wait for gaps"), (PlanStyle::ProtectedRight, "Right-turn stage", "Right turns get their own green where they have their own lane"), (PlanStyle::Split, "One road at a time", "Each road goes alone")] {
                if ui.small_button(t).on_hover_text(tip).clicked() {
                    p = SignalPlan { actuated: p.actuated, bus_priority: p.bus_priority, offset: p.offset, ..plan_for(&g.graph, n, s, node_walk(&p)) };
                    why.clear();
                }
            }
            if ui.small_button("Suggest timings").on_hover_text("Works out greens from the traffic measured here").clicked() {
                (p, why) = g.suggest_for(n, &p);
            }
        });
        let streets = g.wave_streets(n);
        if !streets.is_empty() {
            let mut go = None;
            ui.menu_button("Green wave along…", |ui| {
                ui.set_max_width(260.0);
                for (s, k) in &streets {
                    if ui.button(format!("{} ({k} signals)", g.world.road_name(*s))).clicked() {
                        go = Some(*s);
                        ui.close();
                    }
                }
                ui.add(egui::Label::new(dim("Sets every signal on the street to one cycle, so that traffic let go at one meets green at the next. Best for a busy street with quiet side roads: side roads may wait longer. Undo takes it all back.").small()).wrap());
            });
            if let Some(s) = go {
                match g.green_wave(n, s) {
                    Ok(t) => {
                        self.audio.effect(lwr_audio::Effect::Stamp);
                        self.toast(t, false);
                        if let Control::Signals(q) = &g.world.net.node(n).control {
                            p = q.clone();
                        }
                        why.clear();
                        self.open.signals = Some((n, p, why));
                        return;
                    }
                    Err(e) => self.toast(e, true),
                }
            }
        }
        let arms = g.graph.junction(n).map(|j| j.arms.clone()).unwrap_or_default();
        let ins: Vec<SegId> = arms.iter().filter(|a| g.graph.seg(a.seg).is_some_and(|q| q.links[(a.end == 0) as usize] != NO_IX)).map(|a| a.seg).collect();
        // A turn that never gets a green would lock the road.
        let missing: Vec<String> = ins.iter().filter(|s| !p.stages.iter().any(|t| t.moves.iter().any(|m| m.0 == **s && m.1 != 0))).map(|s| arm_name(g, n, *s)).collect();
        if !missing.is_empty() {
            ui.add(egui::Label::new(RichText::new(format!("{} would never get a green light.", missing.join(" and "))).color(BAD)).wrap());
        }
        // One turn without a green is easier to miss.
        let mut dark: Vec<String> = vec![];
        if let Some(j) = g.graph.junction(n) {
            for c in j.conns.iter().map(|c| &g.graph.conns[*c as usize]).filter(|c| c.turn != Turn::UTurn) {
                let s = g.graph.lanes[c.from as usize].seg;
                let lit = |bit: TurnMask| p.stages.iter().any(|t| t.moves.iter().any(|m| m.0 == s && m.1 & bit != 0));
                if lit(TURNS_ALL) && !lit(c.turn.bit()) {
                    let t = format!("{} from {}", ["left", "ahead", "right"][c.turn as usize], arm_name(g, n, s));
                    if !dark.contains(&t) {
                        dark.push(t);
                    }
                }
            }
        }
        if !dark.is_empty() {
            ui.add(egui::Label::new(RichText::new(format!("No green for: {}. Vehicles would wait there for ever, so ban these turns under Rules as well.", dark.join("; "))).color(GOLD)).wrap());
        }
        // Kept at the top, where it is seen: a plan does nothing until it is used.
        if p != *live {
            ui.horizontal(|ui| {
                if ui.add_enabled(missing.is_empty(), egui::Button::new(RichText::new("Use this plan").strong().color(Color32::from_rgb(26, 20, 8))).fill(GOLD)).clicked() {
                    let q = p.clone();
                    self.adjust(g, "Signal plan", |x| {
                        x.edit_node(n).control = Control::Signals(q);
                        Ok(())
                    });
                    self.tutor.did(Did::Signals);
                }
                if ui.button("Put back").clicked() {
                    p = live.clone();
                    why.clear();
                }
            });
        }
        self.timeline(ui, g, n, &p);
        let mut gone = None;
        let many = p.stages.len();
        for (i, st) in p.stages.iter_mut().enumerate() {
            ui.push_id(("stage", i), |ui| {
                Frame::new().fill(if now == Some(i) { Color32::from_rgb(28, 58, 42) } else { Color32::from_rgb(26, 33, 44) }).corner_radius(6).inner_margin(6).show(ui, |ui| {
                    ui.horizontal(|ui| {
                        ui.label(RichText::new(format!("Stage {}", i + 1)).strong());
                        ui.spacing_mut().slider_width = 110.0;
                        ui.add(Slider::new(&mut st.green, 5.0..=90.0).step_by(0.5).fixed_decimals(0).suffix(if p.actuated && p.offset == 0.0 { " s usual" } else { " s green" }));
                        if many > 1 && ui.small_button("×").on_hover_text("Remove this stage").clicked() {
                            gone = Some(i);
                        }
                    });
                    st.max = st.max.max(st.green);
                    if st.walk {
                        ui.label("People cross; all vehicles wait.");
                        return;
                    }
                    let turned = stage_picture(ui, g, n, st);
                    if let Some((s, t)) = turned {
                        // A click on an arrow lets it go or stops it.
                        let bits = if t == Turn::Right { Turn::Right.bit() | Turn::UTurn.bit() } else { t.bit() };
                        match st.moves.iter_mut().find(|m| m.0 == s) {
                            Some(m) => m.1 ^= if m.1 & t.bit() != 0 { m.1 & bits } else { bits },
                            None => st.moves.push((s, bits)),
                        }
                        st.moves.retain(|m| m.1 != 0);
                    }
                    ui.collapsing(RichText::new("Road by road").small(), |ui| {
                    for s in &ins {
                        ui.push_id(s, |ui| {
                            ui.horizontal(|ui| {
                                ui.add_sized(vec2(132.0, 16.0), egui::Label::new(RichText::new(arm_name(g, n, *s)).small()).truncate());
                                let had = st.moves.iter().find(|m| m.0 == *s).map_or(0, |m| m.1);
                                let mut m = had;
                                turns(ui, &mut m);
                                if m != had {
                                    st.moves.retain(|x| x.0 != *s);
                                    if m != 0 {
                                        st.moves.push((*s, m));
                                    }
                                }
                            });
                        });
                    }
                    });
                    if p.actuated {
                        ui.horizontal(|ui| {
                            ui.label(dim("Between").small());
                            ui.add(DragValue::new(&mut st.min).range(4.0..=60.0).suffix(" s"));
                            ui.label(dim("and").small());
                            ui.add(DragValue::new(&mut st.max).range(st.green..=150.0).suffix(" s"));
                        });
                    }
                });
            });
        }
        if let Some(i) = gone {
            p.stages.remove(i);
        }
        ui.horizontal(|ui| {
            if p.stages.len() < 8 && ui.small_button("Add a stage").clicked() {
                p.stages.push(Stage { moves: vec![], green: 15.0, min: 6.0, max: 35.0, walk: false });
            }
            if !node_walk(&p) && ui.small_button("Add a crossing stage").clicked() {
                p.stages.push(Stage { moves: vec![], green: 10.0, min: 10.0, max: 10.0, walk: true });
            }
        });
        ui.checkbox(&mut p.actuated, "Follows the traffic").on_hover_text("Greens grow and shrink with the queue. Otherwise times are fixed.");
        ui.checkbox(&mut p.bus_priority, "Early green for buses");
        ui.horizontal(|ui| {
            ui.label("Offset");
            ui.add(DragValue::new(&mut p.offset).range(0.0..=120.0).suffix(" s")).on_hover_text("When the first stage starts on a clock shared by every junction. Junctions with the same cycle stay in step. With Follows the traffic on, 0 means the junction works alone.");
            ui.label(dim(format!("Cycle {:.0} s", p.cycle(&g.tuning))));
        });
        if !why.is_empty() {
            ui.collapsing("How the timings were worked out", |ui| ui.add(egui::Label::new(dim(&why).small()).wrap()));
        }
        self.open.signals = Some((n, p, why));
    }

    /// The whole cycle as a bar, with a mark where the junction is now.
    fn timeline(&self, ui: &mut Ui, g: &Game, n: NodeId, p: &SignalPlan) {
        let gap = g.tuning.amber + g.tuning.all_red;
        let total: f32 = p.stages.iter().map(|s| s.green + gap).sum::<f32>().max(1.0);
        if p.actuated && p.offset == 0.0 {
            ui.label(dim("Greens follow the traffic, between the limits of each stage. This is a usual round.").small());
        }
        let (r, e) = ui.allocate_exact_size(vec2(326.0, 20.0), egui::Sense::hover());
        let paint = ui.painter();
        paint.rect_filled(r, 4.0, Color32::from_rgb(86, 34, 34));
        let live = g.traffic.flow.lights.get(&n);
        let mut x = r.left();
        for (i, s) in p.stages.iter().enumerate() {
            let w = s.green / total * r.width();
            let b = egui::Rect::from_min_size(egui::pos2(x, r.top()), vec2(w, r.height()));
            let on = live.is_some_and(|l| l.stage as usize == i);
            paint.rect_filled(b, 3.0, if s.walk { Color32::from_rgb(70, 110, 170) } else if on { Color32::from_rgb(62, 160, 96) } else { Color32::from_rgb(44, 98, 64) });
            paint.text(b.center(), Align2::CENTER_CENTER, format!("{}: {:.0} s", i + 1, s.green), egui::FontId::proportional(11.0), INK);
            if on && let Some(l) = live {
                let at = x + (l.t / total * r.width()).min(w);
                paint.line_segment([egui::pos2(at, r.top() - 2.0), egui::pos2(at, r.bottom() + 2.0)], Stroke::new(2.0, Color32::WHITE));
            }
            x += (s.green + gap) / total * r.width();
        }
        e.on_hover_text("One cycle. Green is a stage, blue is people crossing, red is amber and all-red. The white line is now.");
    }

    /// Dots on the map for joining lanes by hand.
    fn lane_handles(&mut self, ctx: &Context, g: &mut Game, n: NodeId) {
        let gr = &g.graph;
        let Some(j) = gr.junction(n) else { return };
        let rect = ctx.content_rect();
        let aspect = rect.width() / rect.height();
        let cam = self.cam.now;
        let px = |p: glam::Vec3| cam.project(p + glam::Vec3::Z * 0.4, aspect).map(|q| egui::pos2(rect.min.x + q.x * rect.width(), rect.min.y + q.y * rect.height()));
        let paint = ctx.layer_painter(egui::LayerId::new(egui::Order::Background, Id::unique("lane lines")));
        let mut lanes: Vec<(u32, bool)> = vec![];
        for a in &j.arms {
            let Some(q) = gr.seg(a.seg) else { continue };
            for l in q.links.iter().filter(|l| **l != NO_IX) {
                let k = &gr.links[*l as usize];
                lanes.extend(k.lanes.clone().map(|x| (x, k.to == n)));
            }
        }
        let key = |l: u32| (gr.lanes[l as usize].seg, gr.lanes[l as usize].idx);
        let from = self.open.lane_from.and_then(|f| lanes.iter().find(|x| x.1 && key(x.0) == f)).map(|x| x.0);
        for c in &j.conns {
            let c = &gr.conns[*c as usize];
            let on = from.is_none_or(|f| f == c.from);
            let k = overlay::TURN_COLOURS[[0, 1, 2, 2][c.turn as usize]].0;
            let pts: Vec<_> = (0..=10).filter_map(|i| px(c.path.at(c.path.len() * i as f32 / 10.0))).collect();
            if pts.len() == 11 {
                paint.add(egui::Shape::line(pts, Stroke::new(if on { 3.0 } else { 1.0 }, colour32(k).gamma_multiply(if on { 1.0 } else { 0.35 }))));
            }
        }
        let mut hit = None;
        for (l, inward) in &lanes {
            let x = &gr.lanes[*l as usize];
            let Some(p) = px(if *inward { x.path.end() } else { x.path.start() }) else { continue };
            if !rect.shrink(20.0).contains(p) || (!inward && from.is_none()) {
                continue;
            }
            egui::Area::new(Id::unique(("lane dot", l))).order(egui::Order::Middle).fixed_pos(p - vec2(9.0, 9.0)).constrain(false).show(ctx, |ui| {
                let (r, e) = ui.allocate_exact_size(vec2(18.0, 18.0), egui::Sense::click());
                let joined = from.is_some_and(|f| gr.lanes[f as usize].conns.iter().any(|c| gr.conns[*c as usize].to == *l));
                let c = if Some(*l) == from || joined { GOLD } else if *inward { Color32::WHITE } else { Color32::from_rgb(120, 190, 240) };
                ui.painter().circle(r.center(), if e.hovered() { 8.0 } else { 6.0 }, c, Stroke::new(2.0, Color32::BLACK));
                if e.clicked() {
                    hit = Some((*l, *inward));
                }
            });
        }
        let Some((l, inward)) = hit else { return };
        if inward {
            self.open.lane_from = if from == Some(l) { None } else { Some(key(l)) };
            return;
        }
        let Some(f) = from else { return };
        // Everything the lane may do now, with the clicked lane added or taken away.
        let mut to: Vec<u32> = gr.lanes[f as usize].conns.iter().map(|c| gr.conns[*c as usize].to).collect();
        if to.contains(&l) {
            if to.len() == 1 {
                return self.toast("A lane must lead somewhere. Add another connection first.", true);
            }
            to.retain(|x| *x != l);
        } else {
            to.push(l);
        }
        let me = key(f);
        let new: Vec<LaneLink> = to.iter().map(|t| LaneLink { from: me, to: key(*t) }).collect();
        self.adjust(g, "Lane connections", |x| {
            let e = x.edit_node(n);
            e.links.retain(|k| k.from != me);
            e.links.extend(new);
            Ok(())
        });
        self.tutor.did(Did::Lanes);
    }
}
fn node_walk(p: &SignalPlan) -> bool {
    p.stages.iter().any(|s| s.walk)
}

/// A plan of the junction with the movements of one stage lit. Returns the movement whose arrow was clicked.
fn stage_picture(ui: &mut Ui, g: &Game, n: NodeId, st: &Stage) -> Option<(SegId, Turn)> {
    let j = g.graph.junction(n)?;
    let (rect, e) = ui.allocate_exact_size(vec2(318.0, 124.0), egui::Sense::click());
    let o = g.world.net.node(n).pos;
    let far = j.arms.iter().map(|a| a.trim).fold(8.0, f32::max) + 10.0;
    let k = 60.0 / far;
    let to = |p: lwr_core::Vec2| rect.center() + vec2((p.x - o.x) * k, (o.y - p.y) * k);
    let p = ui.painter().with_clip_rect(rect);
    for a in &j.arms {
        let w = g.world.net.road(a.seg).half() * 2.0 * k;
        p.line_segment([to(o), to(o + a.dir * far * 1.5)], Stroke::new(w, Color32::from_rgb(52, 60, 72)));
    }
    p.circle_filled(rect.center(), (far - 12.0) * k, Color32::from_rgb(52, 60, 72));
    let mouse = e.hover_pos();
    // One line for each movement, not for each lane.
    let mut seen: Vec<(SegId, SegId)> = vec![];
    let mut lines = vec![];
    for c in j.conns.iter().map(|c| &g.graph.conns[*c as usize]) {
        let (a, b) = (g.graph.lanes[c.from as usize].seg, g.graph.lanes[c.to as usize].seg);
        if seen.contains(&(a, b)) || c.turn == Turn::UTurn {
            continue;
        }
        seen.push((a, b));
        let pts: Vec<egui::Pos2> = (0..=12).map(|i| to(c.path.pos(c.path.len() * i as f32 / 12.0))).collect();
        let on = st.moves.iter().any(|m| m.0 == a && m.1 & c.turn.bit() != 0);
        let near = mouse.map_or(f32::MAX, |m| pts.iter().map(|q| q.distance(m)).fold(f32::MAX, f32::min));
        lines.push((near, on, a, c.turn, pts));
    }
    let hit = lines.iter().min_by(|a, b| a.0.total_cmp(&b.0)).filter(|l| l.0 < 9.0).map(|l| (l.2, l.3));
    lines.sort_by_key(|l| l.1);
    for (_, on, a, t, pts) in &lines {
        let lit = hit == Some((*a, *t));
        let c = if *on { GOOD } else if lit { GOLD } else { Color32::from_rgb(96, 106, 120) };
        let s = Stroke::new(if *on || lit { 2.5 } else { 1.2 }, c);
        p.add(egui::Shape::line(pts.clone(), s));
        let (a, b) = (pts[pts.len() - 2], pts[pts.len() - 1]);
        let d = (b - a).normalized() * 6.0;
        p.line_segment([b, b - d + d.rot90() * 0.6], s);
        p.line_segment([b, b - d - d.rot90() * 0.6], s);
    }
    let clicked = e.clicked();
    e.on_hover_text("Green lines may go in this stage. Click a line to allow or stop it. North is up.");
    hit.filter(|_| clicked)
}
