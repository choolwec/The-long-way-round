//! City systems and game logic (C37-C50, C75 content).
pub mod bot;
pub mod content;
pub mod diagnose;
pub mod director;
pub mod edit;
pub mod game;
pub mod growth;
pub mod incident;
pub mod inspect;
pub mod measure;
pub mod money;
pub mod rules;
pub mod story;

pub use content::*;
pub use director::Weather2;
pub use game::*;
pub use measure::*;
pub use money::*;

#[cfg(test)]
mod tests;
