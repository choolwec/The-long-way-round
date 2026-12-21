//! Uniform-grid spatial index of boxes (C4).
use crate::Vec2;
use std::collections::HashMap;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Aabb {
    pub min: Vec2,
    pub max: Vec2,
}
impl Aabb {
    pub fn of(points: impl IntoIterator<Item = Vec2>) -> Self {
        let mut b = Self { min: Vec2::splat(f32::MAX), max: Vec2::splat(f32::MIN) };
        for p in points {
            b.min = b.min.min(p);
            b.max = b.max.max(p);
        }
        b
    }
    pub fn around(p: Vec2, r: f32) -> Self {
        Self { min: p - Vec2::splat(r), max: p + Vec2::splat(r) }
    }
    pub fn grow(self, r: f32) -> Self {
        Self { min: self.min - Vec2::splat(r), max: self.max + Vec2::splat(r) }
    }
    pub fn overlaps(&self, o: &Self) -> bool {
        self.min.x <= o.max.x && o.min.x <= self.max.x && self.min.y <= o.max.y && o.min.y <= self.max.y
    }
    pub fn contains(&self, p: Vec2) -> bool {
        p.x >= self.min.x && p.x <= self.max.x && p.y >= self.min.y && p.y <= self.max.y
    }
}

#[derive(Clone, Debug)]
pub struct Grid<T> {
    cell: f32,
    cells: HashMap<(i32, i32), Vec<(T, Aabb)>>,
}

impl<T: Copy + Ord> Grid<T> {
    pub fn new(cell: f32) -> Self {
        Self { cell, cells: HashMap::new() }
    }
    fn span(&self, b: &Aabb) -> impl Iterator<Item = (i32, i32)> + use<T> {
        let f = |v: f32| (v / self.cell).floor() as i32;
        let (x0, x1, y0, y1) = (f(b.min.x), f(b.max.x), f(b.min.y), f(b.max.y));
        (x0..=x1).flat_map(move |x| (y0..=y1).map(move |y| (x, y)))
    }
    pub fn insert(&mut self, t: T, b: Aabb) {
        for c in self.span(&b) {
            self.cells.entry(c).or_default().push((t, b));
        }
    }
    /// `b` must be the box given at insertion.
    pub fn remove(&mut self, t: T, b: Aabb) {
        for c in self.span(&b) {
            if let Some(v) = self.cells.get_mut(&c) {
                v.retain(|(x, _)| *x != t);
            }
        }
    }
    /// Items whose box overlaps, sorted and without repeats.
    pub fn query(&self, b: &Aabb) -> Vec<T> {
        let mut out: Vec<T> = Vec::new();
        for c in self.span(b) {
            if let Some(v) = self.cells.get(&c) {
                out.extend(v.iter().filter(|(_, bb)| bb.overlaps(b)).map(|(t, _)| *t));
            }
        }
        out.sort_unstable();
        out.dedup();
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Rng, vec2};
    #[test]
    fn query_matches_brute_force() {
        let mut r = Rng::new(3);
        let mut g = Grid::new(50.0);
        let boxes: Vec<Aabb> = (0..300).map(|_| Aabb::around(vec2(r.range(-500.0, 500.0), r.range(-500.0, 500.0)), r.range(1.0, 80.0))).collect();
        for (i, b) in boxes.iter().enumerate() {
            g.insert(i, *b);
        }
        for i in (0..300).step_by(3) {
            g.remove(i, boxes[i]);
        }
        for _ in 0..50 {
            let q = Aabb::around(vec2(r.range(-500.0, 500.0), r.range(-500.0, 500.0)), 60.0);
            let want: Vec<usize> = (0..300).filter(|i| i % 3 != 0 && boxes[*i].overlaps(&q)).collect();
            assert_eq!(g.query(&q), want);
        }
    }
}
