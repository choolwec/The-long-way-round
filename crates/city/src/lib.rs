//! City systems and game logic (C37-C50, C75 content).
pub mod bot;
pub mod content;
pub mod diagnose;
pub mod director;
pub mod edit;
pub mod extra;
pub mod game;
pub mod growth;
pub mod incident;
pub mod inspect;
pub mod lesson;
pub mod life;
pub mod measure;
pub mod medals;
pub mod money;
pub mod programmes;
pub mod rules;
pub mod story;
pub mod ways;
pub mod works;

pub use content::*;
pub use director::Weather2;
pub use game::*;
pub use measure::*;
pub use money::*;
pub use ways::{Short, Way};

#[cfg(test)]
mod tests;
