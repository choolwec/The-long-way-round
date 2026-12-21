//! Shared interfaces and foundations (C0-C7).
pub mod geom;
pub mod grid;
pub mod ids;
pub mod rng;
pub mod save;
pub mod slab;
pub mod text;
pub mod tuning;
pub mod types;

pub use geom::{Bezier, Path};
pub use glam::{Vec2, Vec3, vec2, vec3};
pub use ids::*;
pub use rng::{Rng, hash2, hash3};
pub use slab::Slab;
pub use tuning::Tuning;
pub use types::*;
