//! The tutorial: a short list of things to try, each ticked off by doing it.
use super::{DIM, GOLD, GOOD, card, dim};
use crate::app::App;
use crate::settings::Act;
use crate::tools::Tool;
use egui::{Align2, Context, Id, RichText, vec2};
use lwr_city::Game;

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
        tasks: &[(Did::Moved, "Move with {Forward} {Left} {Back} {Right}, or drag with the right mouse button"), (Did::Zoomed, "Zoom with the mouse wheel"), (Did::Turned, "Turn with {TurnLeft} and {TurnRight}, or drag with the middle button")],
    },
    Lesson {
        title: "Who is on the road?",
        text: "Every vehicle is somebody's journey. Click one to see who is driving, where they came from, where they are going and why they chose this way.",
        tasks: &[(Did::Vehicle, "Click a moving vehicle"), (Did::Followed, "Choose Follow in its panel, or press {Follow}")],
    },
    Lesson {
        title: "Time",
        text: "One day of traffic stands for one month on the calendar. Pause whenever you like: you can build while paused.",
        tasks: &[(Did::Speed, "Change the speed at the top of the screen, or press {Pause}")],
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
        text: "Click where a road starts, then where it ends. The price shows before you commit. Dashed lines help you keep straight, and {Undo} takes work back for up to a month.",
        tasks: &[(Did::Tool(Tool::Road), "Take the road tool with {Road}"), (Did::Built, "Build a road, or change a road's type")],
    },
    Lesson {
        title: "Junction library",
        text: "Whole layouts, from mini-roundabouts to motorway interchanges, can be placed at once. Click an existing junction to rebuild it and its roads are joined up for you.",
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
}
impl Tutor {
    pub fn begin(&mut self) {
        self.at = Some(0);
        self.done.clear();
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
    pub(super) fn tutorial(&mut self, ctx: &Context, _g: &mut Game) {
        let Some(i) = self.tutor.at else { return };
        let l = &LESSONS[i];
        let all = l.tasks.iter().all(|t| self.tutor.done.contains(&t.0));
        let (mut on, mut stop, mut back) = (false, false, false);
        egui::Area::new(Id::unique("tutor")).anchor(Align2::LEFT_TOP, vec2(if ctx.content_rect().height() < 700.0 { 160.0 } else { 104.0 }, 72.0)).show(ctx, |ui| {
            card().stroke(egui::Stroke::new(1.5, GOLD)).inner_margin(14).show(ui, |ui| {
                ui.set_width(330.0);
                ui.label(dim(format!("Tutorial, {} of {}", i + 1, LESSONS.len())).small());
                ui.label(RichText::new(l.title).size(18.0).strong().color(GOLD));
                ui.label(self.with_keys(l.text));
                ui.add_space(4.0);
                for (d, t) in l.tasks {
                    let ok = self.tutor.done.contains(d);
                    ui.horizontal(|ui| {
                        let (r, _) = ui.allocate_exact_size(vec2(14.0, 14.0), egui::Sense::hover());
                        let p = ui.painter();
                        p.circle_stroke(r.center(), 6.0, egui::Stroke::new(1.5, if ok { GOOD } else { DIM }));
                        if ok {
                            p.circle_filled(r.center(), 3.5, GOOD);
                        }
                        ui.add(egui::Label::new(RichText::new(self.with_keys(t)).color(if ok { DIM } else { super::INK })).wrap());
                    });
                }
                ui.add_space(6.0);
                ui.horizontal(|ui| {
                    let last = i + 1 == LESSONS.len();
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
            self.tutor.at = Some(i - 1);
        }
        if on && i + 1 < LESSONS.len() {
            self.tutor.at = Some(i + 1);
            self.audio.effect(lwr_audio::Effect::Good);
        } else if on || stop {
            self.tutor.at = None;
            self.set.tutorial_done = true;
            self.save_settings();
            self.note_here("The tutorial can be started again from How to play.".into());
        }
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
