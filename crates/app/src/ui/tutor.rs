//! The tutorial: a short list of things to try, each ticked off by doing it, then one bad junction put right step by step.
use super::{BAD, DIM, GOLD, GOOD, Win, bar, card, dim};
use crate::app::App;
use crate::settings::Act;
use crate::overlay::Overlay;
use crate::tools::{Op, Tool};
use crate::app::Pick;
use std::sync::{Arc, atomic::{AtomicBool, Ordering}, mpsc::{Receiver, TryRecvError, channel}};
use egui::{Align2, Context, Id, RichText, Ui, vec2};
use lwr_city::{Game, lesson::Trial};
use lwr_core::{NodeId, SegId};
use lwr_world::{Control, template};

#[derive(Clone, Debug, PartialEq)]
pub enum Did {
    Moved,
    Turned,
    Zoomed,
    Tool(Tool),
    Overlay,
    Vehicle,
    Junction,
    Built,
    Placed,
    Speed,
    Bus,
    Followed,
    Signals,
    Lanes,
    Notices,
    Briefs,
}

struct Lesson {
    title: &'static str,
    text: &'static str,
    tasks: &'static [(Did, &'static str)],
}
/// Words in braces become the player's own keys.
const LESSONS: &[Lesson] = &[
    Lesson {
        title: "Getting about",
        text: "This is your region. You look after its roads, junctions and buses. The city itself will grow and change without asking you.",
        tasks: &[(Did::Moved, "Move with {Forward} {Left} {Back} {Right}, or drag with the right mouse button"), (Did::Zoomed, "Zoom with the mouse wheel, or two fingers up and down on a touchpad"), (Did::Turned, "Turn with {TurnLeft} and {TurnRight}, drag with the middle button, or slide two fingers sideways")],
    },
    Lesson {
        title: "Who is on the road?",
        text: "Every vehicle is somebody's journey. Click one to see who is driving, where they came from, where they are going and why they chose this way.",
        tasks: &[(Did::Vehicle, "Click a moving vehicle"), (Did::Followed, "Choose Follow in its panel, or press {Follow}, to ride behind it")],
    },
    Lesson {
        title: "Time",
        text: "One day of traffic stands for one month on the calendar. Pause whenever you like: you can build while paused.",
        tasks: &[(Did::Speed, "Change the speed at the top of the screen, or press {Pause}")],
    },
    Lesson {
        title: "Notices and briefs",
        text: "Notices are the news: crashes, new rules, events and letters from residents. Red ones are urgent, and Go there takes you to the spot. Briefs are requests from the council and others. Each has a goal, a deadline and a reward, and Show a hint helps when you are stuck. Meeting briefs raises your reputation, which brings more funding. The first brief comes after a short while.",
        tasks: &[(Did::Notices, "Open Notices at the top of the screen, or press {Notices}"), (Did::Briefs, "Open Briefs beside it, or press {Briefs}")],
    },
    Lesson {
        title: "Finding the trouble",
        text: "Overlays colour the roads. Try Time lost, find a red stretch, and follow it to the junction where the queue begins.",
        tasks: &[(Did::Overlay, "Turn on an overlay, bottom right, or press {OverlayDelay}"), (Did::Junction, "Click a junction to see what is wrong there")],
    },
    Lesson {
        title: "Small fixes first",
        text: "Many junctions need no building work. A junction's panel has pages. On Control, Suggest timings works out better signals from the traffic it sees. On Lanes, you choose which way each lane leads.",
        tasks: &[(Did::Signals, "Choose a junction with signals and open its Control page"), (Did::Lanes, "Open its Lanes page")],
    },
    Lesson {
        title: "Building",
        text: "Choose a road and hold it over the map: its full width shows before you click. Click where it starts, then where it ends. Older roads and buildings under it turn red and make way when you build, and the price includes them. Dashed lines help you keep straight, and {Undo} takes work back for up to a month.",
        tasks: &[(Did::Tool(Tool::Road), "Take the road tool with {Road}"), (Did::Built, "Build a road, or change a road's type")],
    },
    Lesson {
        title: "Junction library",
        text: "Whole layouts, from mini-roundabouts to motorway interchanges, can be placed at once. The whole size shows under the pointer, and what turns red will go. Click an existing junction to rebuild it and its roads are joined up for you.",
        tasks: &[(Did::Tool(Tool::Junction), "Take the junction tool with {Junction}"), (Did::Placed, "Place a junction")],
    },
    Lesson {
        title: "Buses",
        text: "A full bus takes dozens of cars off the road. Click beside roads to place stops, then start the line.",
        tasks: &[(Did::Tool(Tool::Buses), "Take the bus tool with {Transit}"), (Did::Bus, "Start a bus line")],
    },
];

#[derive(Default)]
pub struct Tutor {
    /// Lesson number, while the tutorial runs.
    at: Option<usize>,
    done: Vec<Did>,
    case: Option<Case>,
}
/// The junction being put right in the second half of the tutorial.
struct Case {
    node: NodeId,
    at: glam::Vec2,
    name: String,
    /// Seconds each driver lost at the start.
    first: f32,
    /// What the trouble is, in the words of the junction's own panel.
    why: String,
    /// Whether right turners hold others up.
    right: bool,
    /// The signals as they were found, and as last seen.
    found: Control,
    control: Control,
    guess: Option<usize>,
    timings: Option<Trial>,
    second: Option<Trial>,
    /// Whether the junction has been replaced, and the roads to it that are still narrow.
    gone: bool,
    narrow: Vec<SegId>,
    twin: Option<Twin>,
    /// The city as it was before the second cure.
    copy: Option<Arc<Vec<u8>>>,
}
/// A copy of the city without the last change, played through the same day out of sight.
struct Twin {
    stop: Arc<AtomicBool>,
    says: Receiver<Option<f32>>,
}
impl Twin {
    fn start(copy: Arc<Vec<u8>>, node: NodeId, old: Option<Control>, from: f64) -> Option<Self> {
        let stop = Arc::new(AtomicBool::new(false));
        let (tell, says) = channel();
        let mine = stop.clone();
        std::thread::Builder::new().name("lesson".into()).spawn(move || tell.send(lwr_city::lesson::without(&copy, node, old, from, &mine))).ok()?;
        Some(Self { stop, says })
    }
}
impl Drop for Twin {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Relaxed);
    }
}
impl Case {
    fn find(g: &Game) -> Option<Self> {
        let node = g.lesson_junction()?;
        let x = g.world.net.node(node);
        let found = g.diagnose(node);
        let right = found.iter().any(|f| f.what.contains("turning right"));
        let why = found.into_iter().find(|f| f.what.contains("green") || f.what.contains("red")).map_or(String::new(), |f| f.what);
        Some(Self { node, at: x.pos, name: g.world.node_name(node), first: g.usual_delay(node), why, right, found: x.control.clone(), control: x.control.clone(), guess: None, timings: None, second: None, gone: false, narrow: vec![], twin: None, copy: None })
    }
    /// Notices what the player has changed and keeps measuring. Undoing a change forgets its trial.
    fn watch(&mut self, g: &Game) {
        let now = g.world.net.nodes().get(self.node).filter(|x| x.group.is_none() && matches!(x.control, Control::Signals(_)));
        self.gone = now.is_none();
        let narrow = if self.gone { g.narrow_roads(self.at) } else { vec![] };
        // The work is done with the last of the narrow roads, so the day begins again there.
        if narrow != self.narrow {
            self.narrow = narrow;
            self.second = None;
        }
        match now {
            Some(x) => {
                self.second = None;
                if x.control != self.control {
                    // However often the plan is changed, the comparison stays with the lights as they were found.
                    self.control = x.control.clone();
                    self.timings = Some(Trial::new(g, self.node, self.at, self.first));
                    self.twin = g.save().ok().and_then(|c| Twin::start(Arc::new(c), self.node, Some(self.found.clone()), g.now()));
                }
            }
            None if self.second.is_none() => {
                self.second = Some(Trial::new(g, self.node, self.at, self.timed().unwrap_or(self.first)));
                self.twin = self.copy.clone().and_then(|c| Twin::start(c, self.node, None, g.now()));
            }
            None => {}
        }
        match self.twin.as_ref().map(|t| t.says.try_recv()) {
            Some(Ok(was)) => {
                if let (Some(t), Some(w)) = (self.second.as_mut().or(self.timings.as_mut()), was) {
                    t.before = w;
                }
                self.twin = None;
            }
            Some(Err(TryRecvError::Disconnected)) => self.twin = None,
            _ => {}
        }
        if let Some(t) = self.second.as_mut().or(self.timings.as_mut()) {
            t.watch(g);
        }
    }
    /// What better timings brought, once most of a day has been seen.
    fn timed(&self) -> Option<f32> {
        self.timings.as_ref().filter(|t| t.share() > 0.5).and_then(|t| t.after())
    }
}
/// Steps of the challenge junction, after the lessons.
const STEPS: usize = 7;
const CAUSES: [(&str, &str); 3] = [
    ("There are too few roads in this part of the city", "Not this. Another road often only takes the queue to the next junction. Look first at what stops the drivers here."),
    ("Drivers wait at red while other roads have more green than they need", "Yes."),
    ("The speed limit is too low", "Not this. The time is lost standing still, and a higher limit does not help a car that cannot move."),
];
fn verdict(before: f32, after: f32) -> (&'static str, egui::Color32) {
    match after / before.max(1.0) {
        r if r < 0.6 => ("Far better", GOOD),
        r if r < 0.9 => ("Better", GOOD),
        r if r < 1.15 => ("About the same", GOLD),
        _ => ("Worse", BAD),
    }
}
impl Tutor {
    pub fn begin(&mut self) {
        *self = Self { at: Some(0), ..Default::default() };
    }
    /// The roads that the challenge asks the player to widen.
    pub fn narrow(&self) -> &[SegId] {
        self.case.as_ref().filter(|_| self.marked().is_some()).map_or(&[], |c| &c.narrow)
    }
    /// The junction the challenge is about, while it runs.
    pub fn marked(&self) -> Option<glam::Vec2> {
        self.case.as_ref().filter(|_| self.at.is_some_and(|i| i >= LESSONS.len() && i + 1 < LESSONS.len() + STEPS)).map(|c| c.at)
    }
    pub fn did(&mut self, d: Did) {
        if self.at.is_some() && !self.done.contains(&d) {
            self.done.push(d);
        }
    }
    pub fn running(&self) -> bool {
        self.at.is_some()
    }
}

impl App {
    fn with_keys(&self, t: &str) -> String {
        Act::ALL.iter().fold(t.to_string(), |s, a| {
            let k = format!("{{{a:?}}}");
            if s.contains(&k) { s.replace(&k, &self.set.key(*a).text()) } else { s }
        })
    }
    pub(super) fn tutorial(&mut self, ctx: &Context, g: &mut Game) {
        let Some(i) = self.tutor.at else { return };
        for (w, d) in [(Win::Notices, Did::Notices), (Win::Briefs, Did::Briefs)] {
            if self.open.has(w) {
                self.tutor.did(d);
            }
        }
        if let Some(c) = &mut self.tutor.case {
            c.watch(g);
        }
        // On a low screen the panel of a tool in hand needs the room, so only what there is to do stays.
        let brief = ctx.content_rect().height() < 900.0 && self.bench.as_ref().is_some_and(|b| b.tool != Tool::Look);
        let last = i + 1 == LESSONS.len() + STEPS;
        let (mut on, mut stop, mut back) = (false, false, false);
        egui::Area::new(Id::unique("tutor")).anchor(Align2::LEFT_TOP, vec2(if ctx.content_rect().height() < 700.0 { 160.0 } else { 104.0 }, 72.0)).show(ctx, |ui| {
            card().stroke(egui::Stroke::new(1.5, GOLD)).inner_margin(14).show(ui, |ui| {
                ui.set_width(330.0);
                let all = match LESSONS.get(i) {
                    Some(l) => {
                        ui.label(dim(format!("Tutorial, {} of {}", i + 1, LESSONS.len())).small());
                        ui.label(RichText::new(l.title).size(18.0).strong().color(GOLD));
                        if !brief {
                            ui.label(self.with_keys(l.text));
                        }
                        ui.add_space(4.0);
                        l.tasks.iter().map(|(d, t)| self.task(ui, self.tutor.done.contains(d), t)).fold(true, |a, b| a && b)
                    }
                    None => {
                        ui.label(dim(format!("Challenge junction, {} of {STEPS}", i + 1 - LESSONS.len())).small());
                        self.challenge(ui, g, i - LESSONS.len(), brief)
                    }
                };
                ui.add_space(6.0);
                ui.horizontal(|ui| {
                    let t = if last { "Finish" } else if all { "Next" } else { "Skip this one" };
                    let mut b = egui::Button::new(RichText::new(t).color(if all { egui::Color32::BLACK } else { super::INK }));
                    if all {
                        b = b.fill(GOLD);
                    }
                    on = ui.add(b).clicked();
                    back = i > 0 && ui.button("Back").clicked();
                    stop = !last && ui.button("End tutorial").clicked();
                });
            });
        });
        if back {
            // Without a junction there is only the summary to come back from.
            self.tutor.at = Some(if self.tutor.case.is_none() { (i - 1).min(LESSONS.len() - 1) } else { i - 1 });
        }
        if on && !last {
            self.tutor.at = Some(i + 1);
            self.audio.effect(lwr_audio::Effect::Good);
            if i + 1 == LESSONS.len() {
                if self.tutor.case.is_none() {
                    self.tutor.case = Case::find(g);
                }
                match self.tutor.marked() {
                    Some(p) => {
                        self.take_tool(Tool::Look);
                        self.set_pick(Pick::None);
                        self.show_case(p);
                    }
                    None => self.tutor.at = Some(LESSONS.len() + STEPS - 1),
                }
            }
        } else if on || stop {
            self.tutor = Default::default();
            self.set.tutorial_done = true;
            self.save_settings();
            self.note_here("The tutorial can be started again from How to play.".into());
        }
    }
    /// Brings the junction into the upper half of the picture, clear of the panels of the tools.
    fn show_case(&mut self, at: glam::Vec2) {
        let yaw = self.cam.goal.yaw;
        self.cam.go(at + glam::vec2(yaw.sin(), -yaw.cos()) * 75.0, Some(330.0));
        self.follow = false;
    }
    /// One thing to do, with a mark once it is done.
    fn task(&self, ui: &mut Ui, ok: bool, t: &str) -> bool {
        ui.horizontal(|ui| {
            let (r, _) = ui.allocate_exact_size(vec2(14.0, 14.0), egui::Sense::hover());
            let p = ui.painter();
            p.circle_stroke(r.center(), 6.0, egui::Stroke::new(1.5, if ok { GOOD } else { DIM }));
            if ok {
                p.circle_filled(r.center(), 3.5, GOOD);
            }
            ui.add(egui::Label::new(RichText::new(self.with_keys(t)).color(if ok { DIM } else { super::INK })).wrap());
        });
        ok
    }
    /// One step of the challenge junction. True once the player has done what it asks.
    fn challenge(&mut self, ui: &mut Ui, g: &mut Game, step: usize, brief: bool) -> bool {
        let Some(mut c) = self.tutor.case.take() else {
            title(ui, "Five questions for any junction");
            ui.label("No junction in your city is bad enough to practise on just now. When one is, think of it like this.");
            thinking(ui);
            return true;
        };
        let done = self.challenge_step(ui, g, step, brief, &mut c);
        self.tutor.case = Some(c);
        done
    }
    fn challenge_step(&mut self, ui: &mut Ui, g: &mut Game, step: usize, brief: bool, c: &mut Case) -> bool {
        let (node, at) = (c.node, c.at);
        let secs = |s: f32| format!("{s:.0} seconds");
        match step {
            0 => {
                title(ui, "One junction, thought through");
                ui.label(format!("This is {}. Each driver loses about {} here. You will put it right one step at a time, and the same steps work at any junction.", c.name, secs(c.first)));
                ui.label("First question: where does the queue begin? With Time lost on, the red roads lead into this junction and the roads beyond it run freely. So the fault is here, not further on.");
                ui.add_space(4.0);
                let seen = self.overlay == Overlay::Delay;
                let open = self.pick == Pick::Junction(node);
                let a = self.task(ui, seen, "Turn on Time lost with {OverlayDelay}");
                let b = self.task(ui, open, "Click the marked junction");
                if ui.small_button("Show me the junction").clicked() {
                    self.show_case(at);
                }
                a && b
            }
            1 => {
                title(ui, "What are they waiting for?");
                ui.label("Second question. The panel on the right lists what holds traffic up, worst first. There can be several causes. Read it, watch the cars for a moment, then choose the answer it supports.");
                ui.add_space(4.0);
                for (k, (t, _)) in CAUSES.iter().enumerate() {
                    if ui.add(egui::Button::selectable(c.guess == Some(k), *t).wrap()).clicked() {
                        c.guess = Some(k);
                    }
                }
                let right = c.guess == Some(1);
                if let Some(k) = c.guess {
                    ui.add(egui::Label::new(RichText::new(format!("{} {}", CAUSES[k].1, if right { format!("{} Better greens cost nothing, so begin there.", c.why) } else { String::new() })).color(if right { GOOD } else { GOLD })).wrap());
                }
                if self.pick != Pick::Junction(node) && g.world.net.nodes().contains(node) && ui.small_button("Open the junction's panel").clicked() {
                    self.set_pick(Pick::Junction(node));
                }
                right
            }
            2 => {
                title(ui, "The cheapest cure first");
                ui.label("Third question: what is the least that could help? Try cures in this order: signal timings, lanes and turn bans, a new layout, a new road. The first two cost little or nothing and take a moment to undo.");
                ui.label("On the Control page, press Suggest timings, tick Follows the traffic, then press Use this plan.");
                ui.add_space(4.0);
                let done = c.timings.is_some() || c.second.is_some();
                self.task(ui, done, "Give the junction a better signal plan");
                if !done && ui.button("Do it for me").clicked() {
                    match g.better_signals(node) {
                        Some(p) if g.world.net.nodes().contains(node) => {
                            self.set_pick(Pick::Junction(node));
                            self.sheet.tab = 1;
                            self.adjust(g, "Signal plan", |x| {
                                x.edit_node(node).control = Control::Signals(p);
                                Ok(())
                            });
                        }
                        _ => self.toast("The junction has no signals now.", true),
                    }
                }
                done
            }
            3 | 5 => {
                let t = if step == 3 { c.timings.clone() } else { c.second.clone() };
                title(ui, if step == 3 { "Change one thing, then measure" } else { "Measure again" });
                ui.label(self.with_keys(if step == 3 {
                    "Fourth question: did it work? Traffic changes with the hour and grows with the city, so compare a whole day with the same day under the old lights. A day is one month on the calendar. At the fastest speed, {Speed3}, it takes about a minute. Change nothing else here meanwhile, or you will not know what helped."
                } else {
                    "The old queues have to clear first, then a whole day is measured as before, against the same day without the roundabout."
                }));
                ui.add_space(4.0);
                let Some(t) = t else {
                    ui.label(RichText::new(if step == 3 { "The signals have not been changed yet." } else { "The junction has not been rebuilt yet." }).color(GOLD));
                    return false;
                };
                ui.horizontal(|ui| {
                    bar(ui, t.share(), GOLD, 150.0);
                    ui.label(dim(if t.over() { "A whole day measured".into() } else { format!("{:.0} of 24 hours", t.share() * 24.0) }).small());
                });
                // The day without the change is worked out beside this one and is usually ready first.
                let waiting = c.twin.is_some();
                let new = if step == 3 { "the new greens" } else { "the roundabout" };
                let line = |a: f32| format!("Time lost by each driver this day: {} with {new}, {} without.", secs(a), secs(t.before));
                match t.after() {
                    Some(_) if t.over() && waiting => {
                        ui.label(dim("Working out how the same day would have gone without the change."));
                    }
                    Some(a) if t.over() => {
                        let (word, colour) = verdict(t.before, a);
                        ui.label(RichText::new(format!("{word}.")).strong().color(colour));
                        ui.label(line(a));
                        ui.label(self.with_keys(match (step, a < t.before * 0.9, a < t.before * 1.15) {
                            (3, true, _) => "It cost nothing. At many junctions you could stop here.",
                            (3, _, true) => "The greens now fit the traffic, but more arrives than they can let through. That is worth knowing, and finding out cost nothing.",
                            (3, ..) => "Not every sensible idea works, and now you know. {Undo} takes the plan back, or go on to the next cure.",
                            (_, true, _) => "The cure fits this junction, where several roads bring much the same traffic. Where one road is far busier than the rest, a roundabout leaves the others no gaps. That is why you ask first and measure after.",
                            _ => "This time it did not pay. That happens, and it is why you measure. {Undo} takes the work back for up to a month.",
                        }));
                    }
                    a => {
                        if let Some(a) = a {
                            ui.label(dim(format!("So far each driver loses {}.", secs(a))));
                        }
                        if self.speed != 4 && ui.button("Run at the fastest speed").clicked() {
                            self.speed = 4;
                            self.last_speed = 4;
                        }
                    }
                }
                t.over() && !waiting
            }
            4 => {
                title(ui, "Is it enough?");
                let layout = template::find(lwr_city::lesson::RING).expect("in the library");
                let wide = g.world.net.lib.find(lwr_city::lesson::WIDE).expect("in the library");
                if c.copy.is_none() && c.second.is_none() {
                    c.copy = g.save().ok().map(Arc::new);
                }
                let now = c.timed().unwrap_or(c.first);
                if !brief {
                    ui.label(format!("Fifth question. Each driver still loses about {}. {}", secs(now), if now < 20.0 { "That is fair for a busy junction, and you could stop. Go on to see the next cure." } else { "That is a lot, so go on to the next cause and the next cure." }));
                    ui.label(if c.right { "The next cause in the panel: vehicles turning right hold up those behind them. At lights every road also waits its turn. On a roundabout they all move whenever there is a gap." } else { "At lights every road waits its turn. On a roundabout they all move whenever there is a gap." });
                    ui.label("While you hold a layout over the junction you see its size, its price, and in red what has to go. Two lanes in the ring need two lanes arriving, so widen the roads marked in blue as well.");
                    ui.add_space(4.0);
                }
                let ring = c.gone;
                let a = self.task(ui, ring, &format!("Junction tool, {{Junction}}: under Roundabouts choose {}, then click the junction", layout.name));
                let b = self.task(ui, ring && c.narrow.is_empty(), &format!("Change type, {{Change}}: choose {}, then click the roads marked in blue", g.world.net.lib.get(wide).name));
                if !(a && b) && ui.button("Do it for me").clicked() {
                    let place = Op::Place { template: layout, params: Default::default(), at, replace: Some(node) };
                    if ring || self.do_op(g, &place) {
                        self.set_pick(Pick::None);
                        let segs = g.narrow_roads(at);
                        if !segs.is_empty() {
                            self.do_op(g, &Op::Change { segs, road: wide, turn: vec![] });
                        }
                    }
                }
                a && b
            }
            _ => {
                title(ui, "Five questions for any junction");
                let after = c.second.as_ref().or(c.timings.as_ref()).and_then(|t| t.after());
                if let Some(a) = after {
                    let was = c.timings.as_ref().map_or(c.first, |t| t.before);
                    ui.label(format!("{} went from {} lost by each driver to {}.", c.name, secs(was), secs(a)));
                }
                thinking(ui);
                ui.label(self.with_keys("Briefs marked problem junction ask for exactly this. {Briefs} shows them."));
                true
            }
        }
    }
}
fn title(ui: &mut Ui, t: &str) {
    ui.label(RichText::new(t).size(18.0).strong().color(GOLD));
}
/// What the challenge junction was for.
fn thinking(ui: &mut Ui) {
    for (k, t) in [
        "Where does the queue begin? Follow it to its first junction.",
        "What are the drivers there waiting for? The panel names the cause.",
        "What is the cheapest thing that could help? Timings, then lanes, then a new layout, then a new road.",
        "Did it work? Change one thing, then give it a whole day.",
        "Is it enough? If so, stop. If it is worse, undo it. If not, take the next cure.",
    ]
    .iter()
    .enumerate()
    {
        ui.add(egui::Label::new(format!("{}. {t}", k + 1)).wrap());
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn every_key_named_in_a_lesson_exists() {
        for l in LESSONS {
            for t in l.tasks.iter().map(|t| t.1).chain([l.text]) {
                for k in t.split('{').skip(1).map(|s| s.split('}').next().unwrap()) {
                    assert!(Act::ALL.iter().any(|a| format!("{a:?}") == k), "{k}");
                }
            }
        }
    }
}
