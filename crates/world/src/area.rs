//! Coarse area map (C9a data half).
use crate::terrain::{HALF, Terrain};
use lwr_core::{AreaType, Vec2, vec2};
use serde::{Deserialize, Serialize};

pub const CELL: f32 = 100.0;
pub const CELLS: usize = (2.0 * HALF / CELL) as usize;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct Cell {
    pub kind: AreaType,
    pub level: u8,
    /// Raised when the cell's buildings must be regenerated; also seeds their look.
    pub version: u16,
}
impl Cell {
    pub fn urban(&self) -> bool {
        matches!(self.kind, AreaType::Industry | AreaType::Commercial | AreaType::Residential) || (self.kind == AreaType::Escarpment && self.level >= 2)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct AreaMap {
    pub cells: Vec<Cell>,
}

/// An authored blob of one area type.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct AreaSeed {
    pub name: String,
    pub kind: AreaType,
    pub centre: [f32; 2],
    pub radius: [f32; 2],
    /// Level at the centre; falls by one towards the edge.
    pub level: u8,
}

impl AreaMap {
    pub fn index(p: Vec2) -> usize {
        let q = ((p + Vec2::splat(HALF)) / CELL).clamp(Vec2::ZERO, Vec2::splat(CELLS as f32 - 0.5));
        q.y as usize * CELLS + q.x as usize
    }
    pub fn centre(i: usize) -> Vec2 {
        vec2((i % CELLS) as f32 + 0.5, (i / CELLS) as f32 + 0.5) * CELL - Vec2::splat(HALF)
    }
    pub fn at(&self, p: Vec2) -> Cell {
        self.cells[Self::index(p)]
    }
    pub fn neighbours(i: usize) -> impl Iterator<Item = usize> {
        let (x, y) = ((i % CELLS) as i32, (i / CELLS) as i32);
        [(1, 0), (-1, 0), (0, 1), (0, -1)].into_iter().map(move |(a, b)| (x + a, y + b)).filter(|(a, b)| (0..CELLS as i32).contains(a) && (0..CELLS as i32).contains(b)).map(|(a, b)| b as usize * CELLS + a as usize)
    }
    pub fn generate(seeds: &[AreaSeed], t: &Terrain) -> Self {
        let cells = (0..CELLS * CELLS)
            .map(|i| {
                let p = Self::centre(i);
                let wet = [vec2(0.0, 0.0), vec2(35.0, 35.0), vec2(-35.0, 35.0), vec2(35.0, -35.0), vec2(-35.0, -35.0)].iter().filter(|o| t.is_water(p + **o)).count();
                if wet >= 2 {
                    return Cell { kind: AreaType::Water, level: 0, version: 0 };
                }
                let mut best = (1.0, Cell { kind: AreaType::Countryside, level: 1, version: 0 });
                for s in seeds {
                    let wob = 0.18 * lwr_core::rng::fbm(t.seed + 77, p.x / 350.0, p.y / 350.0, 3);
                    let d = ((p - Vec2::from(s.centre)) / Vec2::from(s.radius)).length() + wob;
                    if d < best.0 {
                        let drop = if d < 0.45 { 0 } else if d < 0.8 { 1 } else { 2 };
                        best = (d, Cell { kind: s.kind, level: s.level.saturating_sub(drop).max(1), version: 0 });
                    }
                }
                if t.slope(p) > 0.16 && best.1.kind != AreaType::Escarpment {
                    best.1 = Cell { kind: AreaType::Escarpment, level: 1, version: 0 };
                }
                best.1
            })
            .collect();
        Self { cells }
    }
}
