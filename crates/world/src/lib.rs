//! Terrain, areas, roads, lanes, junctions and edits (C8-C12).
pub mod area;
pub mod clear;
pub mod edit;
pub mod graph;
pub mod net;
pub mod roads;
pub mod shape;
pub mod signals;
pub mod template;
pub mod terrain;
pub mod world;

pub use area::{AreaMap, Cell};
pub use graph::{Conn, Lane, LaneGraph, Link, LinkIx};
pub use net::*;
pub use roads::{RoadClass, RoadIx, RoadLib, RoadType};
pub use terrain::Terrain;
pub use world::{Building, SiteKind, World};

#[cfg(test)]
mod tests;
