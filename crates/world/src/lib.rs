//! Terrain, areas, roads, lanes, junctions and edits (C8-C12).
pub mod area;
pub mod graph;
pub mod net;
pub mod roads;
pub mod signals;
pub mod terrain;

pub use area::{AreaMap, Cell};
pub use graph::{Conn, Lane, LaneGraph, Link, LinkIx};
pub use net::*;
pub use roads::{RoadClass, RoadIx, RoadLib, RoadType};
pub use terrain::Terrain;

#[cfg(test)]
mod tests;
