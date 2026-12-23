//! Drawing the city. See docs/specs/08-presentation.md.
pub mod assets;
pub mod camera;
pub mod gpu;
pub mod ground;
pub mod houses;
pub mod mesh;
pub mod models;
pub mod renderer;
pub mod roads;
pub mod scene;
pub mod timer;
pub mod yards;

pub use camera::Camera;
pub use models::{Inst, Model};
pub use renderer::{Quality, Renderer, View};
pub use scene::{LineVert, Scene};
