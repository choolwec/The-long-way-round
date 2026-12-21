//! Typed identifiers.
use crate::slab::Key;
use serde::{Deserialize, Serialize};

macro_rules! id {
    ($($name:ident),*) => {$(
        #[derive(Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
        pub struct $name { slot: u32, generation: u32 }
        impl Key for $name {
            fn new(slot: u32, generation: u32) -> Self { Self { slot, generation } }
            fn slot(self) -> usize { self.slot as usize }
            fn generation(self) -> u32 { self.generation }
        }
        impl $name { pub const NONE: Self = Self { slot: u32::MAX, generation: 0 }; pub fn is_none(self) -> bool { self == Self::NONE } }
        impl Default for $name { fn default() -> Self { Self::NONE } }
        impl std::fmt::Debug for $name {
            fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result { write!(f, "{}({}v{})", stringify!($name), self.slot, self.generation) }
        }
    )*};
}
id!(NodeId, SegId, BuildingId, StopId, LineId, VehId, TollId, IncidentId, GroupId, AgentId);

/// Dense indices into the lane graph; valid only for the graph that produced them.
pub type LaneIx = u32;
pub type ConnIx = u32;
pub const NO_IX: u32 = u32::MAX;
