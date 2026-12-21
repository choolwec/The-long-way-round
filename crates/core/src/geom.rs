//! Curves and arc-length paths (C1).
use glam::{Vec2, Vec3};
use serde::{Deserialize, Serialize};

pub fn left_of(d: Vec2) -> Vec2 {
    Vec2::new(-d.y, d.x)
}
pub fn cross(a: Vec2, b: Vec2) -> f32 {
    a.x * b.y - a.y * b.x
}
/// Signed angle from a to b, positive anticlockwise (a left turn).
pub fn turn_angle(a: Vec2, b: Vec2) -> f32 {
    cross(a, b).atan2(a.dot(b))
}
pub fn rotate(v: Vec2, a: f32) -> Vec2 {
    Vec2::from_angle(a).rotate(v)
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Bezier(pub [Vec2; 4]);

impl Bezier {
    pub fn line(a: Vec2, b: Vec2) -> Self {
        Self([a, a.lerp(b, 1.0 / 3.0), a.lerp(b, 2.0 / 3.0), b])
    }
    /// Smooth curve leaving `a` along `da` and arriving at `b` along `db` (unit directions).
    pub fn smooth(a: Vec2, da: Vec2, b: Vec2, db: Vec2) -> Self {
        let d = a.distance(b);
        let ang = turn_angle(da, db).abs();
        // Handle length that approximates a circular arc for symmetric turns.
        let k = if ang < 0.05 { d / 3.0 } else { (4.0 / 3.0 * (ang / 4.0).tan() * d / (2.0 * (ang / 2.0).sin())).min(d * 0.9) };
        Self([a, a + da * k, b - db * k, b])
    }
    pub fn at(&self, t: f32) -> Vec2 {
        let u = 1.0 - t;
        let p = &self.0;
        p[0] * (u * u * u) + p[1] * (3.0 * u * u * t) + p[2] * (3.0 * u * t * t) + p[3] * (t * t * t)
    }
    pub fn deriv(&self, t: f32) -> Vec2 {
        let u = 1.0 - t;
        let p = &self.0;
        (p[1] - p[0]) * (3.0 * u * u) + (p[2] - p[1]) * (6.0 * u * t) + (p[3] - p[2]) * (3.0 * t * t)
    }
    pub fn dir(&self, t: f32) -> Vec2 {
        let d = self.deriv(t);
        if d.length_squared() > 1e-8 { d.normalize() } else { (self.0[3] - self.0[0]).normalize_or(Vec2::X) }
    }
    pub fn split(&self, t: f32) -> (Self, Self) {
        let p = &self.0;
        let l = |a: Vec2, b: Vec2| a.lerp(b, t);
        let (a, b, c) = (l(p[0], p[1]), l(p[1], p[2]), l(p[2], p[3]));
        let (d, e) = (l(a, b), l(b, c));
        let f = l(d, e);
        (Self([p[0], a, d, f]), Self([f, e, c, p[3]]))
    }
    pub fn reversed(&self) -> Self {
        let p = self.0;
        Self([p[3], p[2], p[1], p[0]])
    }
    pub fn is_straight(&self) -> bool {
        let d = (self.0[3] - self.0[0]).normalize_or(Vec2::X);
        cross(d, self.0[1] - self.0[0]).abs() < 0.05 && cross(d, self.0[2] - self.0[0]).abs() < 0.05
    }
    pub fn length(&self) -> f32 {
        let mut l = 0.0;
        let mut p = self.0[0];
        for i in 1..=16 {
            let q = self.at(i as f32 / 16.0);
            l += p.distance(q);
            p = q;
        }
        l
    }
    /// Smallest radius of curvature, in metres.
    pub fn min_radius(&self) -> f32 {
        let mut best = f32::MAX;
        for i in 0..=20 {
            let t = i as f32 / 20.0;
            let d = self.deriv(t);
            let p = &self.0;
            let dd = (p[2] - 2.0 * p[1] + p[0]) * (6.0 * (1.0 - t)) + (p[3] - 2.0 * p[2] + p[1]) * (6.0 * t);
            let k = cross(d, dd).abs();
            if k > 1e-6 {
                best = best.min(d.length().powi(3) / k);
            }
        }
        best
    }
    /// Points about `step` metres apart; two points when straight.
    pub fn flatten(&self, step: f32) -> Vec<Vec2> {
        if self.is_straight() {
            return vec![self.0[0], self.0[3]];
        }
        let n = ((self.length() / step).ceil() as usize).clamp(4, 64);
        (0..=n).map(|i| self.at(i as f32 / n as f32)).collect()
    }
}

/// Polyline measured by arc length, with height.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Path {
    pts: Vec<Vec3>,
    dist: Vec<f32>,
}

impl Path {
    /// Drops repeated points. Always holds at least two points.
    pub fn new(points: impl IntoIterator<Item = Vec3>) -> Self {
        let mut pts: Vec<Vec3> = Vec::new();
        for p in points {
            if pts.last().is_none_or(|q| q.truncate().distance_squared(p.truncate()) > 1e-6) {
                pts.push(p);
            }
        }
        if pts.is_empty() {
            pts.push(Vec3::ZERO);
        }
        if pts.len() == 1 {
            pts.push(pts[0] + Vec3::X * 0.01);
        }
        let mut dist = Vec::with_capacity(pts.len());
        let mut d = 0.0;
        dist.push(0.0);
        for w in pts.windows(2) {
            d += w[0].truncate().distance(w[1].truncate());
            dist.push(d);
        }
        Self { pts, dist }
    }
    pub fn flat(points: impl IntoIterator<Item = Vec2>) -> Self {
        Self::new(points.into_iter().map(|p| p.extend(0.0)))
    }
    pub fn points(&self) -> &[Vec3] {
        &self.pts
    }
    pub fn distances(&self) -> &[f32] {
        &self.dist
    }
    /// Horizontal length.
    pub fn len(&self) -> f32 {
        *self.dist.last().unwrap()
    }
    pub fn is_empty(&self) -> bool {
        self.len() <= 0.0
    }
    fn locate(&self, s: f32) -> (usize, f32) {
        let i = self.dist.partition_point(|d| *d <= s).clamp(1, self.pts.len() - 1) - 1;
        let l = self.dist[i + 1] - self.dist[i];
        (i, ((s - self.dist[i]) / l).clamp(0.0, 1.0))
    }
    pub fn at(&self, s: f32) -> Vec3 {
        let (i, t) = self.locate(s);
        self.pts[i].lerp(self.pts[i + 1], t)
    }
    pub fn pos(&self, s: f32) -> Vec2 {
        self.at(s).truncate()
    }
    /// Unit horizontal direction, blended across corners so vehicles turn smoothly.
    pub fn dir(&self, s: f32) -> Vec2 {
        let (i, t) = self.locate(s);
        let seg = |j: usize| (self.pts[j + 1] - self.pts[j]).truncate().normalize_or(Vec2::X);
        let d = seg(i);
        let o = if t < 0.5 && i > 0 {
            seg(i - 1).lerp(d, 0.5 + t)
        } else if t >= 0.5 && i + 2 < self.pts.len() {
            d.lerp(seg(i + 1), t - 0.5)
        } else {
            d
        };
        o.normalize_or(d)
    }
    pub fn start_dir(&self) -> Vec2 {
        (self.pts[1] - self.pts[0]).truncate().normalize_or(Vec2::X)
    }
    pub fn end_dir(&self) -> Vec2 {
        let n = self.pts.len();
        (self.pts[n - 1] - self.pts[n - 2]).truncate().normalize_or(Vec2::X)
    }
    pub fn start(&self) -> Vec3 {
        self.pts[0]
    }
    pub fn end(&self) -> Vec3 {
        *self.pts.last().unwrap()
    }
    /// Shifts sideways; positive is to the left of travel.
    pub fn offset(&self, d: f32) -> Self {
        let n = self.pts.len();
        let seg = |j: usize| (self.pts[j + 1] - self.pts[j]).truncate().normalize_or(Vec2::X);
        Self::new((0..n).map(|i| {
            let (a, b) = (seg(i.max(1) - 1), seg(i.min(n - 2)));
            let m = left_of((a + b).normalize_or(b));
            let k = 1.0 / m.dot(left_of(b)).max(0.5);
            self.pts[i] + (m * d * k).extend(0.0)
        }))
    }
    pub fn sub(&self, a: f32, b: f32) -> Self {
        let (a, b) = (a.clamp(0.0, self.len()), b.clamp(0.0, self.len()));
        if b <= a {
            let p = self.at(a);
            return Self::new([p, p + self.dir(a).extend(0.0) * 0.05]);
        }
        let mut v = vec![self.at(a)];
        v.extend((0..self.pts.len()).filter(|i| self.dist[*i] > a + 0.01 && self.dist[*i] < b - 0.01).map(|i| self.pts[i]));
        v.push(self.at(b));
        Self::new(v)
    }
    pub fn reversed(&self) -> Self {
        Self::new(self.pts.iter().rev().copied())
    }
    /// (distance along, distance to) of the closest point.
    pub fn nearest(&self, p: Vec2) -> (f32, f32) {
        let mut best = (0.0, f32::MAX);
        for i in 0..self.pts.len() - 1 {
            let (a, b) = (self.pts[i].truncate(), self.pts[i + 1].truncate());
            let ab = b - a;
            let t = ((p - a).dot(ab) / ab.length_squared().max(1e-9)).clamp(0.0, 1.0);
            let d = (a + ab * t).distance(p);
            if d < best.1 {
                best = (self.dist[i] + t * ab.length(), d);
            }
        }
        best
    }
    /// First crossing with another path: distances along each.
    pub fn crossing(&self, o: &Self) -> Option<(f32, f32)> {
        for i in 0..self.pts.len() - 1 {
            let (a, b) = (self.pts[i].truncate(), self.pts[i + 1].truncate());
            for j in 0..o.pts.len() - 1 {
                let (c, d) = (o.pts[j].truncate(), o.pts[j + 1].truncate());
                if let Some((t, u)) = seg_cross(a, b, c, d) {
                    return Some((self.dist[i] + t * a.distance(b), o.dist[j] + u * c.distance(d)));
                }
            }
        }
        None
    }
    /// Closest approach sampled every metre: (own distance, other distance, gap).
    pub fn closest(&self, o: &Self) -> (f32, f32, f32) {
        let n = (self.len().ceil() as usize).clamp(2, 200);
        let mut best = (0.0, 0.0, f32::MAX);
        for i in 0..=n {
            let s = self.len() * i as f32 / n as f32;
            let (u, d) = o.nearest(self.pos(s));
            if d < best.2 {
                best = (s, u, d);
            }
        }
        best
    }
    pub fn map_z(&self, mut f: impl FnMut(f32, Vec3) -> f32) -> Self {
        Self { pts: self.pts.iter().zip(&self.dist).map(|(p, d)| Vec3::new(p.x, p.y, f(*d, *p))).collect(), dist: self.dist.clone() }
    }
}

pub fn seg_cross(a: Vec2, b: Vec2, c: Vec2, d: Vec2) -> Option<(f32, f32)> {
    let (r, s) = (b - a, d - c);
    let den = cross(r, s);
    if den.abs() < 1e-9 {
        return None;
    }
    let (t, u) = (cross(c - a, s) / den, cross(c - a, r) / den);
    ((0.0..=1.0).contains(&t) && (0.0..=1.0).contains(&u)).then_some((t, u))
}

/// Oriented rectangle, used for buildings and vehicles.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Obb {
    pub c: Vec2,
    /// Unit vector along the front-to-back axis.
    pub dir: Vec2,
    /// Half length along `dir`, half width across it.
    pub half: Vec2,
}
impl Obb {
    pub fn corners(&self) -> [Vec2; 4] {
        let (f, l) = (self.dir * self.half.x, left_of(self.dir) * self.half.y);
        [self.c - f - l, self.c + f - l, self.c + f + l, self.c - f + l]
    }
    pub fn overlaps(&self, o: &Self) -> bool {
        let (a, b) = (self.corners(), o.corners());
        [self.dir, left_of(self.dir), o.dir, left_of(o.dir)].iter().all(|ax| {
            let ext = |c: &[Vec2; 4]| c.iter().map(|p| p.dot(*ax)).fold((f32::MAX, f32::MIN), |(l, h), v| (l.min(v), h.max(v)));
            let ((l1, h1), (l2, h2)) = (ext(&a), ext(&b));
            l1 < h2 && l2 < h1
        })
    }
    pub fn contains(&self, p: Vec2) -> bool {
        let d = p - self.c;
        d.dot(self.dir).abs() <= self.half.x && d.dot(left_of(self.dir)).abs() <= self.half.y
    }
    /// Distance from the rectangle to a point; 0 inside.
    pub fn distance(&self, p: Vec2) -> f32 {
        let d = p - self.c;
        let q = Vec2::new(d.dot(self.dir).abs(), d.dot(left_of(self.dir)).abs()) - self.half;
        q.max(Vec2::ZERO).length()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use glam::vec2;
    use std::f32::consts::{FRAC_PI_2, PI};
    #[test]
    fn quarter_circle() {
        let b = Bezier::smooth(vec2(100.0, 0.0), vec2(0.0, 1.0), vec2(0.0, 100.0), vec2(-1.0, 0.0));
        assert!((b.length() / (100.0 * FRAC_PI_2) - 1.0).abs() < 0.005);
        assert!((b.min_radius() - 100.0).abs() < 3.0);
        let p = Path::flat(b.flatten(2.0));
        assert!((p.len() / (50.0 * PI) - 1.0).abs() < 0.005);
        assert!((p.offset(10.0).len() / (45.0 * PI) - 1.0).abs() < 0.01, "left of an anticlockwise arc is inside");
    }
    #[test]
    fn path_queries() {
        let p = Path::flat([vec2(0.0, 0.0), vec2(10.0, 0.0), vec2(10.0, 10.0)]);
        assert_eq!(p.len(), 20.0);
        assert_eq!(p.pos(15.0), vec2(10.0, 5.0));
        assert_eq!(p.nearest(vec2(12.0, 5.0)), (15.0, 2.0));
        assert!((p.sub(5.0, 15.0).len() - 10.0).abs() < 1e-4);
        assert_eq!(p.reversed().pos(5.0), vec2(10.0, 5.0));
        let q = Path::flat([vec2(5.0, -5.0), vec2(5.0, 5.0)]);
        assert_eq!(p.crossing(&q), Some((5.0, 5.0)));
        assert!((p.offset(1.0).pos(3.0) - vec2(3.0, 1.0)).length() < 1e-4);
        assert!(p.at(-5.0) == p.start() && p.at(99.0) == p.end());
    }
    #[test]
    fn split_keeps_shape() {
        let b = Bezier([vec2(0.0, 0.0), vec2(10.0, 20.0), vec2(30.0, 20.0), vec2(40.0, 0.0)]);
        let (l, r) = b.split(0.3);
        assert!(l.at(0.5).distance(b.at(0.15)) < 1e-4 && r.at(0.5).distance(b.at(0.65)) < 1e-4);
    }
    #[test]
    fn boxes_overlap() {
        let a = Obb { c: vec2(0.0, 0.0), dir: vec2(1.0, 0.0), half: vec2(5.0, 2.0) };
        let b = Obb { c: vec2(6.0, 0.0), dir: vec2(1.0, 0.0), half: vec2(2.0, 2.0) };
        assert!(a.overlaps(&b));
        assert!(!a.overlaps(&Obb { c: vec2(8.0, 0.0), ..b }));
        assert!((a.distance(vec2(8.0, 6.0)) - 5.0).abs() < 1e-5);
    }
}
