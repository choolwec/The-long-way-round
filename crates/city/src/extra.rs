//! Everything added since the first format of the saved game. It is kept as named fields behind the
//! rest of the save, so that older cities open with sensible beginnings and later additions stay easy.
use crate::life::Friend;
use crate::medals::Won;
use crate::ways::Way;
use crate::works::Work;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Extra {
    pub way: Way,
    /// Residents the player keeps in touch with.
    pub friends: Vec<Friend>,
    /// How many residents have introduced themselves.
    pub met: u32,
    pub works: Vec<Work>,
    pub works_done: u32,
    /// Vehicle hours a month saved by all finished works together.
    pub hours_saved: f32,
    /// The most saved by one piece of work.
    pub best_work: f32,
    pub thanks: u32,
    pub programmes: Vec<Running>,
    pub medals: Vec<Won>,
    /// Running mean flow into each junction slot, beside the running mean delay.
    pub node_flow: Vec<f32>,
    /// Requests already made by the public.
    pub asked: Vec<String>,
    pub next_request: f64,
    /// Final score of a short game, once it is over.
    pub result: Option<crate::ways::Outcome>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Running {
    pub id: String,
    pub since: f64,
}
