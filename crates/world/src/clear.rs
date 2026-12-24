//! Making room. New work takes the place of the roads that lie where it goes; what is cut is joined up again where it can be.
use crate::edit::{Built, MIN_LEN, nearest_on};
use crate::net::*;
use crate::roads::RoadClass;
use crate::shape::{CLEAR, clash, loose};
use crate::template::cost_of;
use crate::terrain::Terrain;
use lwr_core::geom::{left_of, seg_cross, turn_angle};
use lwr_core::grid::Aabb;
use lwr_core::*;

/// A stretch of road that new work has taken away, kept so that it can be shown.
#[derive(Clone, Copy, Debug)]
pub struct Taken {
    pub curve: Bezier,
    pub half: f32,
    pub elev: (f32, f32),
}
/// Shorter pieces than this are not worth keeping.
const STUB: f32 = 14.0;
/// How far a cut road is taken back, so that there is room to turn it into the new one.
const PULL: f32 = 18.0;
/// Roads that meet at less than this lie on each other.
const SHARP: f32 = 0.16;

fn elev_at(net: &Network, s: &Segment, t: f32) -> f32 {
    net.node(s.a).elev * (1.0 - t) + net.node(s.b).elev * t
}
fn sunk(s: Structure) -> bool {
    s == Structure::Tunnel
}
/// Stretches of a curve where `f` holds, by curve parameter, with ends found to within half a metre.
fn runs(c: &Bezier, join: f32, f: impl Fn(f32) -> bool) -> Vec<(f32, f32)> {
    let len = c.length().max(1.0);
    let k = (len / 4.0).ceil().max(6.0) as usize;
    let at = |i: usize| i as f32 / k as f32;
    let edge = |mut on: f32, mut off: f32| {
        while (on - off).abs() * len > 0.5 {
            let m = (on + off) * 0.5;
            if f(m) { on = m } else { off = m }
        }
        on
    };
    let hit: Vec<bool> = (0..=k).map(|i| f(at(i))).collect();
    let mut v: Vec<(f32, f32)> = vec![];
    let mut i = 0;
    while i <= k {
        if !hit[i] {
            i += 1;
            continue;
        }
        let from = i;
        while i < k && hit[i + 1] {
            i += 1;
        }
        let lo = if from == 0 { 0.0 } else { edge(at(from), at(from - 1)) };
        let hi = if i == k { 1.0 } else { edge(at(i), at(i + 1)) };
        match v.last_mut() {
            Some(l) if (lo - l.1) * len < join => l.1 = hi,
            _ => v.push((lo, hi)),
        }
        i += 1;
    }
    v
}
/// Takes stretches out of a road. Returns the ends that are left.
fn cut_out(net: &mut Network, s: SegId, runs: &[(f32, f32)], b: &mut Built) -> Vec<NodeId> {
    let mut ends = vec![];
    let mut whole = 1.0;
    // From the far end, because the first part of a split road keeps its number.
    for (lo, hi) in runs.iter().rev() {
        let (lo, hi) = (lo / whole, (hi / whole).min(1.0));
        let g = net.seg(s).clone();
        let len = g.curve.length();
        let lo = if lo * len < STUB { 0.0 } else { lo };
        let hi = if (1.0 - hi) * len < STUB { 1.0 } else { hi };
        if hi - lo < 1e-3 {
            continue;
        }
        let mut gone = s;
        if hi < 1.0 {
            ends.push(net.split(s, hi).0);
        } else {
            ends.push(g.b);
        }
        if lo > 0.0 {
            let (n, mid) = net.split(s, lo / hi);
            ends.push(n);
            gone = mid;
        } else {
            ends.push(g.a);
        }
        let x = net.seg(gone);
        b.taken.push(Taken { curve: x.curve, half: net.road(gone).half(), elev: (net.node(x.a).elev, net.node(x.b).elev) });
        net.remove_seg(gone);
        if lo == 0.0 {
            break;
        }
        whole *= lo;
    }
    ends.retain(|n| net.nodes().contains(*n));
    ends
}
/// Takes a whole road out.
pub(crate) fn take(net: &mut Network, s: SegId, b: &mut Built) -> Vec<NodeId> {
    cut_out(net, s, &[(0.0, 1.0)], b)
}

/// Clears the line of a new road between two junctions. Roads underneath it go; the loose ends are returned.
/// Roads it only crosses stay, unless they cannot be joined to it. Ends that vanish with their last road are put back.
pub(crate) fn along(net: &mut Network, c: &Bezier, class: RoadClass, half: f32, structure: Structure, ends: &mut [NodeId; 2], b: &mut Built) -> Vec<NodeId> {
    let keep = ends.map(|n| (net.node(n).pos, net.node(n).elev));
    let (ea, eb) = (keep[0].1, keep[1].1);
    let bb = Aabb::of(c.0).grow(half + 25.0);
    let ids: Vec<SegId> = net.segs().iter().filter(|(_, x)| Aabb::of(x.curve.0).overlaps(&bb)).map(|x| x.0).collect();
    let flat = c.flatten(6.0);
    let fast = |k: RoadClass| matches!(k, RoadClass::Motorway | RoadClass::Ramp);
    let mut left = vec![];
    for id in ids {
        let x = net.seg(id).clone();
        let r = net.road(id).clone();
        let mixed = sunk(structure) != sunk(x.structure);
        if mixed {
            continue;
        }
        // Where they share a junction they are bound to be close, unless one lies on the other.
        let mut hubs: Vec<(Vec2, bool)> = vec![];
        for (n, out) in [(ends[0], c.dir(0.0)), (ends[1], -c.dir(1.0))] {
            if x.a == n || x.b == n {
                let turn = turn_angle(x.dir_from(n), out).abs();
                hubs.push((net.node(n).pos, turn < if fast(r.class) || fast(class) { 0.05 } else { SHARP }));
            }
        }
        let near = (half + r.half()) * 0.75;
        let level = |t: f32, u: f32| (ea + (eb - ea) * t - elev_at(net, &x, u)).abs();
        let over = |u: f32| {
            let p = x.curve.at(u);
            if hubs.iter().any(|h| !h.1 && h.0.distance(p) < 60.0) {
                return false;
            }
            let (t, q) = nearest_on(c, p);
            q.distance(p) < near && (0.001..0.999).contains(&t) && c.dir(t).dot(x.curve.dir(u)).abs() > 0.85 && level(t, u) < CLEAR
        };
        let len = x.curve.length().max(1.0);
        let on_it = hubs.iter().any(|h| h.1);
        let mut v = runs(&x.curve, 20.0, over);
        v.retain(|r| (r.1 - r.0) * len > if on_it { 3.0 } else { 12.0 });
        for r in &mut v {
            // Room for a proper turn where the rest is joined on again.
            *r = ((r.0 - PULL / len).max(0.0), (r.1 + PULL / len).min(1.0));
        }
        // Crossings that cannot become a junction.
        let o = x.curve.flatten(6.0);
        for (i, w) in flat.windows(2).enumerate() {
            for (k, z) in o.windows(2).enumerate() {
                let Some((t, u)) = seg_cross(w[0], w[1], z[0], z[1]) else { continue };
                let at = w[0].lerp(w[1], t);
                let (t, u) = ((i as f32 + t) / (flat.len() - 1) as f32, (k as f32 + u) / (o.len() - 1) as f32);
                let gap = level(t, u);
                if gap > CLEAR || hubs.iter().any(|h| h.0.distance(at) < 12.0) || v.iter().any(|r| (r.0..=r.1).contains(&u)) {
                    continue;
                }
                if gap > 1.5 || sunk(structure) || class == RoadClass::Motorway || r.class == RoadClass::Motorway {
                    let wide = half + r.half() + 3.0;
                    let v2 = runs(&x.curve, 0.0, |s| nearest_on(c, x.curve.at(s)).1.distance(x.curve.at(s)) < wide && (s - u).abs() * len < wide * 4.0);
                    v.push(v2.into_iter().find(|r| (r.0 - 0.01..=r.1 + 0.01).contains(&u)).unwrap_or(((u - wide / len).max(0.0), (u + wide / len).min(1.0))));
                }
            }
        }
        if v.is_empty() {
            continue;
        }
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        let mut all: Vec<(f32, f32)> = vec![];
        for r in v {
            match all.last_mut() {
                Some(l) if r.0 <= l.1 + 1e-3 => l.1 = l.1.max(r.1),
                _ => all.push(r),
            }
        }
        left.extend(cut_out(net, id, &all, b));
        for (n, k) in ends.iter_mut().zip(&keep) {
            if !net.nodes().contains(*n) {
                *n = net.add_node(k.0, k.1);
            }
        }
    }
    left.sort();
    left.dedup();
    left.retain(|n| net.nodes().contains(*n) && !ends.contains(n));
    left
}

/// Where the new road meets every road it crosses at its own level, from its start: share of its length and junction.
pub(crate) fn crossings(net: &mut Network, c: &Bezier, structure: Structure, ends: [NodeId; 2], own: &[SegId], b: &mut Built) -> Vec<(f32, NodeId)> {
    let (ea, eb) = (net.node(ends[0]).elev, net.node(ends[1]).elev);
    let flat = c.flatten(6.0);
    let bb = Aabb::of(flat.iter().copied());
    let ids: Vec<SegId> = net.segs().iter().filter(|(k, x)| !own.contains(k) && Aabb::of(x.curve.0).overlaps(&bb) && sunk(x.structure) == sunk(structure)).map(|x| x.0).collect();
    let mut cuts: Vec<(f32, NodeId)> = vec![];
    for s in ids {
        let x = net.seg(s).clone();
        let hubs: Vec<Vec2> = ends.iter().filter(|n| x.a == **n || x.b == **n).map(|n| net.node(*n).pos).collect();
        let o = x.curve.flatten(6.0);
        let mut hits: Vec<(f32, f32)> = vec![];
        for (i, w) in flat.windows(2).enumerate() {
            for (k, v) in o.windows(2).enumerate() {
                if let Some((t, u)) = seg_cross(w[0], w[1], v[0], v[1]) {
                    let at = w[0].lerp(w[1], t);
                    let (t, u) = ((i as f32 + t) / (flat.len() - 1) as f32, (k as f32 + u) / (o.len() - 1) as f32);
                    if (ea + (eb - ea) * t - elev_at(net, &x, u)).abs() < CLEAR && !hubs.iter().any(|h| h.distance(at) < 12.0) {
                        hits.push((t, u));
                    }
                }
            }
        }
        // From the far end, because the first part of a split road keeps its number.
        hits.sort_by(|a, b| b.1.total_cmp(&a.1));
        let mut whole = 1.0;
        for (t, u) in hits {
            let (u, len) = (u / whole, net.seg(s).curve.length());
            let n = if u * len < MIN_LEN {
                net.seg(s).a
            } else if (1.0 - u) * len < MIN_LEN {
                net.seg(s).b
            } else {
                whole *= u;
                net.split(s, u).0
            };
            if !ends.contains(&n) && !cuts.iter().any(|x| x.1 == n) {
                cuts.push((t, n));
                if x.owner == Owner::Authority && !b.notes.iter().any(|n| n.starts_with("Joined a local")) {
                    b.notes.push("Joined a local street.".into());
                }
            }
        }
    }
    cuts.sort_by(|a, b| a.0.total_cmp(&b.0));
    cuts
}

/// The first other road that one of `segs` lies on top of for some way.
pub(crate) fn doubled(net: &Network, segs: &[SegId]) -> Option<SegId> {
    for id in segs {
        let Some(s) = net.segs().get(*id) else { continue };
        let half = net.road(*id).half();
        let len = s.curve.length();
        let k = (len / 5.0).ceil().max(3.0) as usize;
        let bb = Aabb::of(s.curve.0).grow(half + 20.0);
        for (o, x) in net.segs().iter().filter(|(o, x)| !segs.contains(o) && Aabb::of(x.curve.0).overlaps(&bb)) {
            if sunk(s.structure) != sunk(x.structure) {
                continue;
            }
            let hubs: Vec<Vec2> = [s.a, s.b].into_iter().filter(|n| *n == x.a || *n == x.b).map(|n| net.node(n).pos).collect();
            let near = (half + net.road(o).half()) * 0.75;
            let mut run = 0.0f32;
            for i in 0..=k {
                let t = i as f32 / k as f32;
                let p = s.curve.at(t);
                let (u, q) = nearest_on(&x.curve, p);
                let on = s.curve.dir(t).dot(x.curve.dir(u)).abs() > 0.85 && (elev_at(net, s, t) - elev_at(net, x, u)).abs() < CLEAR;
                let own = hubs.iter().any(|h| h.distance(p) < 60.0);
                run = if on && !own && q.distance(p) < near && (0.001..0.999).contains(&u) { run + len / k as f32 } else { 0.0 };
                if run > 12.0 {
                    return Some(o);
                }
            }
        }
    }
    None
}
/// The first other road that really touches one of `segs`, hills, ramps and tunnel mouths and all, and where along it.
fn touching(net: &Network, terrain: &Terrain, segs: &[SegId]) -> Option<(SegId, f32)> {
    for id in segs {
        let Some(s) = net.segs().get(*id) else { continue };
        let bb = Aabb::of(s.curve.0);
        let mut own = None;
        for (o, x) in net.segs().iter().filter(|(o, x)| !segs.contains(o) && Aabb::of(x.curve.0).overlaps(&bb) && ![x.a, x.b].iter().any(|n| *n == s.a || *n == s.b)) {
            let p = own.get_or_insert_with(|| net.centre(terrain, *id));
            let q = net.centre(terrain, o);
            if let Some((i, j)) = p.crossing(&q)
                && (p.at(i).z - q.at(j).z).abs() < 3.0
            {
                return Some((o, nearest_on(&x.curve, q.pos(j)).0));
            }
        }
    }
    None
}
/// The last word: whatever still lies on or across the new roads goes.
pub(crate) fn sweep(net: &mut Network, terrain: &Terrain, b: &mut Built) -> Vec<NodeId> {
    let mut left = vec![];
    for _ in 0..40 {
        let segs = b.segs.clone();
        if let Some((o, u)) = touching(net, terrain, &segs) {
            let wide = (net.road(o).half() + 16.0) / net.seg(o).curve.length().max(1.0);
            left.extend(cut_out(net, o, &[((u - wide).max(0.0), (u + wide).min(1.0))], b));
            continue;
        }
        let Some(o) = doubled(net, &segs).or_else(|| clash(net, &segs).filter(|o| !segs.contains(o))) else { break };
        left.extend(take(net, o, b));
    }
    left
}

/// Two roads that meet junction `n` side by side leave no room for a ring between them. The lesser one is cut back and
/// joined to the other `reach` metres out. Returns whether that was possible; if not, `net` may be half changed.
pub(crate) fn part(net: &mut Network, terrain: &Terrain, n: NodeId, reach: f32, b: &mut Built) -> bool {
    let mut arms: Vec<(f32, SegId)> = net.node(n).segs().iter().map(|s| (net.seg(*s).dir_from(n), *s)).map(|(d, s)| (d.y.atan2(d.x), s)).collect();
    if arms.len() < 4 {
        return false;
    }
    arms.sort_by(|x, y| x.0.total_cmp(&y.0));
    let k = arms.len();
    let need = |i: usize| (6.0 + net.road(arms[i].1).half() + net.road(arms[(i + 1) % k].1).half()) / (arms[(i + 1) % k].0 - arms[i].0).rem_euclid(std::f32::consts::TAU).max(0.01);
    let Some(i) = (0..k).max_by(|x, y| need(*x).total_cmp(&need(*y))) else { return false };
    let rank = |s: SegId| (net.road(s).class, (net.road(s).half() * 10.0) as i32);
    let (x, y) = (arms[i].1, arms[(i + 1) % k].1);
    let (less, main) = if rank(x) <= rank(y) { (x, y) } else { (y, x) };
    let g = net.seg(less).clone();
    if net.road(less).class >= RoadClass::Motorway || net.seg(main).curve.length() < reach + 20.0 {
        return false;
    }
    let len = g.curve.length();
    let mut cut = less;
    let mut end = g.other(n);
    if len > reach + 25.0 {
        let (mid, second) = net.split(less, if g.a == n { reach / len } else { 1.0 - reach / len });
        if g.b == n {
            cut = second;
        }
        end = mid;
    }
    let mut own = Built { segs: vec![main], ..Default::default() };
    take(net, cut, &mut own);
    let Some(node) = net.nodes().get(end).cloned() else { return false };
    let ok = tie_one(net, terrain, end, &node, &mut vec![main], &mut own) || node.segs().len() > 1;
    own.segs.retain(|s| *s != main);
    b.add(own);
    ok
}

/// Least angle between a direction and the roads at a junction.
fn room(net: &Network, n: NodeId, dir: Vec2, but: &[SegId]) -> f32 {
    net.node(n).segs().iter().filter(|s| !but.contains(s)).map(|s| turn_angle(net.seg(*s).dir_from(n), dir).abs()).fold(9.0, f32::min)
}
/// Whether a short road between two places can be built as it is: gentle enough, on dry land, and free of others.
fn sound(net: &mut Network, terrain: &Terrain, s: SegId, own: &[SegId]) -> bool {
    let g = net.seg(s);
    // The roads at its own ends may not be crossed further on either.
    let flat = g.curve.flatten(4.0);
    for n in [g.a, g.b] {
        let hub = net.node(n).pos;
        for o in net.node(n).segs().iter().filter(|o| **o != s) {
            let other = net.seg(*o).curve.flatten(4.0);
            if flat.windows(2).any(|w| other.windows(2).any(|v| seg_cross(w[0], w[1], v[0], v[1]).is_some_and(|(t, _)| w[0].lerp(w[1], t).distance(hub) > 5.0))) {
                return false;
            }
        }
    }
    let half = net.road(s).half();
    let c = g.curve;
    c.min_radius() >= half + 3.0 && (0..=8).all(|i| Terrain::in_bounds(c.at(i as f32 / 8.0)) && !terrain.is_water(c.at(i as f32 / 8.0))) && clash(net, &[s]).is_none() && touching(net, terrain, &[s]).is_none() && doubled(net, &[s]).is_none_or(|o| own.contains(&o))
}

/// Joins what was cut to the new road, so that nobody loses their way. Returns the number of ends that could not be.
pub(crate) fn tie(net: &mut Network, terrain: &Terrain, left: Vec<NodeId>, b: &mut Built) -> usize {
    let mut open = 0;
    let mut onto = b.segs.clone();
    for n in left {
        let Some(node) = net.nodes().get(n).cloned() else { continue };
        if node.segs().is_empty() || node.segs().iter().any(|s| b.segs.contains(s)) {
            continue;
        }
        if !tie_one(net, terrain, n, &node, &mut onto, b) {
            // A short piece that leads nowhere at both ends is only in the way.
            let s = node.segs()[0];
            let g = net.seg(s);
            let far = g.other(n);
            if node.segs().len() == 1 && net.node(far).segs().len() == 1 && g.curve.length() < 90.0 && net.node(far).pos.abs().max_element() < crate::terrain::HALF - 1.0 {
                take(net, s, b);
            } else if node.segs().len() == 1 {
                open += 1;
            }
        }
    }
    open
}
/// `onto` are the pieces of the new road itself, without the links made to it.
fn tie_one(net: &mut Network, terrain: &Terrain, n: NodeId, node: &Node, onto: &mut Vec<SegId>, b: &mut Built) -> bool {
    let p = node.pos;
    let near = onto.iter().filter(|s| net.segs().contains(**s)).map(|s| (*s, nearest_on(&net.seg(*s).curve, p))).min_by(|x, y| x.1.1.distance(p).total_cmp(&y.1.1.distance(p)));
    let Some((_, (_, spot))) = near else { return false };
    if spot.distance(p) > 60.0 {
        return false;
    }
    let back = net.seg(node.segs()[0]).dir_from(n);
    // The nearest place first, then a little to either side, where the angle may be better.
    let mut places: Vec<(f32, SegId, f32)> = vec![];
    for s in onto.iter().filter(|s| net.segs().contains(**s)) {
        let c = net.seg(*s).curve;
        let len = c.length().max(1.0);
        let (t, q) = nearest_on(&c, p);
        for d in [0.0, -14.0, 14.0, -28.0, 28.0] {
            let t = (t + d / len).clamp(0.0, 1.0);
            let q2 = c.at(t);
            if q2.distance(spot) < 45.0 && q.distance(p) < 60.0 {
                places.push((q2.distance(spot), *s, t));
            }
        }
    }
    places.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
    places.truncate(10);
    let road = net.seg(node.segs()[0]).road;
    let kind = net.lib.get(road).clone();
    for (_, s, t) in places {
        let Some(g) = net.segs().get(s).cloned() else { continue };
        let len = g.curve.length();
        let end = if t * len < MIN_LEN { Some(g.a) } else if (1.0 - t) * len < MIN_LEN { Some(g.b) } else { None };
        let q = end.map_or(g.curve.at(t), |e| net.node(e).pos);
        let class = net.road(s).class;
        if (elev_at(net, &g, t) - node.elev).abs() > 1.5 || end.is_some_and(|e| net.node(e).segs().len() >= 8) || end.is_none() && (class == RoadClass::Motorway || kind.class == RoadClass::Motorway || g.structure != Structure::Ground) {
            continue;
        }
        // Angles at the new road, checked before anything is changed.
        let clear = |net: &Network, dir: Vec2| match end {
            Some(e) => {
                let on = -dir;
                room(net, e, dir, &[]) > 0.3 && (class != RoadClass::Motorway && kind.class != RoadClass::Motorway || net.node(e).segs().len() == 1 && turn_angle(net.seg(net.node(e).segs()[0]).dir_from(e), on).abs() < 0.5)
            }
            None => {
                let u = g.curve.dir(t);
                turn_angle(u, dir).abs().min(turn_angle(-u, dir).abs()) > 0.3
            }
        };
        let gap = q.distance(p);
        if gap < 14.0 {
            // Close enough to move the end itself across.
            let ways: Vec<Vec2> = node.segs().iter().map(|s| { let x = net.seg(*s); let far = if x.a == n { x.curve } else { x.curve.reversed() }; (far.0[1] - far.0[0] + (far.0[3] - q) * 0.2).normalize_or(back) }).collect();
            if node.segs().len() + end.map_or(2, |e| net.node(e).segs().len()) <= 8 && ways.iter().all(|w| clear(net, *w)) {
                let m = end.unwrap_or_else(|| {
                    let (m, new) = net.split(s, t);
                    b.segs.push(new);
                    onto.push(new);
                    m
                });
                net.weld(m, n);
                return true;
            }
        }
        if gap < 6.0 {
            continue;
        }
        let dir = (p - q) / gap;
        let side = left_of(g.curve.dir(t));
        let into = if end.is_none() { if side.dot(dir) >= 0.0 { side } else { -side } } else { dir };
        // Smoothly if there is room, otherwise straight.
        let tries = [(node.segs().len() == 1).then(|| (Bezier::smooth(p, -back, q, -into), into)), Some((Bezier::line(p, q), dir))];
        for (c, arrive) in tries.into_iter().flatten() {
            if !clear(net, arrive) || room(net, n, c.dir(0.0), &[]) < 0.3 {
                continue;
            }
            let m = end.unwrap_or_else(|| {
                let (m, new) = net.split(s, t);
                b.segs.push(new);
                onto.push(new);
                m
            });
            let owner = net.seg(node.segs()[0]).owner;
            let name = net.seg(node.segs()[0]).name;
            let mut c = c;
            c.0[3] = net.node(m).pos;
            // The way the road ran, which matters for one-way streets.
            let runs_in = net.seg(node.segs()[0]).b == n;
            let link = if runs_in { net.add_seg(n, m, c, road, owner) } else { net.add_seg(m, n, c.reversed(), road, owner) };
            net.edit_seg(link).name = name;
            if sound(net, terrain, link, &b.segs) {
                b.cost += cost_of(net, link);
                b.segs.push(link);
                return true;
            }
            net.remove_seg(link);
            if !net.nodes().contains(m) || !net.segs().contains(s) {
                return false;
            }
            if end.is_none() {
                // The split stays; it only means one more plain joint in the new road.
                net.heal(m);
                b.segs.retain(|x| net.segs().contains(*x));
                if !net.segs().contains(s) || net.nodes().contains(m) {
                    break;
                }
            }
        }
    }
    false
}

/// The ground inside each ring: middle, radius and height.
fn islands(net: &Network, segs: &[SegId]) -> Vec<(Vec2, f32, f32)> {
    let mut rest: Vec<SegId> = segs.iter().copied().filter(|s| net.road(*s).class == RoadClass::Ring).collect();
    let mut v = vec![];
    while let Some(first) = rest.pop() {
        let mut ring = vec![first];
        let mut i = 0;
        while i < ring.len() {
            let g = net.seg(ring[i]);
            let next: Vec<SegId> = rest.iter().copied().filter(|s| [net.seg(*s).a, net.seg(*s).b].iter().any(|n| *n == g.a || *n == g.b)).collect();
            rest.retain(|s| !next.contains(s));
            ring.extend(next);
            i += 1;
        }
        let pts: Vec<Vec2> = ring.iter().flat_map(|s| [net.seg(*s).curve.at(0.0), net.seg(*s).curve.at(0.5)]).collect();
        let c = pts.iter().copied().sum::<Vec2>() / pts.len() as f32;
        v.push((c, pts.iter().map(|p| p.distance(c)).fold(f32::MAX, f32::min), net.node(net.seg(first).a).elev));
    }
    v
}
/// Ordinary roads on the ground.
pub(crate) fn plain(net: &Network, segs: &[SegId]) -> Vec<SegId> {
    segs.iter().copied().filter(|s| net.segs().contains(*s)).filter(|s| !matches!(net.road(*s).class, RoadClass::Motorway | RoadClass::Ramp | RoadClass::Ring | RoadClass::Path) && net.seg(*s).structure == Structure::Ground).collect()
}
/// Approaches of something just placed that other roads may join: ordinary roads on the ground with a free end.
pub(crate) fn approaches(net: &Network, segs: &[SegId]) -> Vec<SegId> {
    let open = |n: NodeId| net.node(n).segs().len() == 1;
    plain(net, segs).into_iter().filter(|s| open(net.seg(*s).a) || open(net.seg(*s).b)).collect()
}
/// Makes junctions where roads cross the approaches. Returns ends of roads that lie under one without a junction.
pub(crate) fn cross_approaches(net: &mut Network, arms: &mut Vec<SegId>, b: &mut Built) -> Vec<NodeId> {
    for s in arms.clone() {
        if !net.segs().contains(s) {
            continue;
        }
        let x = net.seg(s).clone();
        let own = b.segs.clone();
        let len = x.curve.length();
        let mut cuts = crossings(net, &x.curve, x.structure, [x.a, x.b], &own, b);
        cuts.reverse();
        let mut whole = 1.0;
        for (t, n) in cuts {
            if !net.nodes().contains(n) || !net.segs().contains(s) {
                continue;
            }
            let g = net.seg(s).clone();
            if t * len < MIN_LEN {
                net.weld(g.a, n);
            } else if (whole - t) * len < MIN_LEN {
                net.weld(g.b, n);
            } else {
                let (m, new) = net.split(s, t / whole);
                whole = t;
                net.weld(m, n);
                arms.push(new);
                b.segs.push(new);
            }
        }
    }
    arms.retain(|s| net.segs().contains(*s));
    let lies = |p: Vec2| arms.iter().any(|s| nearest_on(&net.seg(*s).curve, p).1.distance(p) < net.road(*s).half());
    net.nodes().iter().filter(|(_, n)| n.elev.abs() < 1.5 && !n.segs().iter().any(|s| b.segs.contains(s)) && lies(n.pos)).map(|x| x.0).collect()
}

/// Clears the ground under something just placed, whose own ends are still loose. Returns the ends of the roads that were cut.
pub(crate) fn under(net: &mut Network, b: &mut Built) -> Vec<NodeId> {
    let own: Vec<SegId> = b.segs.iter().copied().filter(|s| net.segs().contains(*s)).collect();
    let ports: Vec<(NodeId, Vec2, Vec2)> = loose(net, &own).into_iter().map(|(n, out)| (n, net.node(n).pos, out)).collect();
    let new: Vec<(Segment, f32, Aabb)> = own.iter().map(|s| (net.seg(*s).clone(), net.road(*s).half(), Aabb::of(net.seg(*s).curve.0))).collect();
    let arms = approaches(net, &own);
    let islands = islands(net, &own);
    let ids: Vec<SegId> = net.segs().iter().filter(|(k, x)| !own.contains(k) && new.iter().any(|n| n.2.grow(n.1 + 25.0).overlaps(&Aabb::of(x.curve.0)))).map(|x| x.0).collect();
    let mut left = vec![];
    for id in ids {
        let x = net.seg(id).clone();
        let half = net.road(id).half();
        let slow = net.road(id).class != RoadClass::Motorway;
        let hit = |u: f32| {
            let p = x.curve.at(u);
            let dir = x.curve.dir(u);
            // A road that an end of the piece runs up to is joined, not cut.
            if ports.iter().any(|(_, q, out)| q.distance(p) < 9.0f32.max(half + 2.0) && dir.dot(*out).abs() < 0.7) {
                return false;
            }
            islands.iter().any(|(c, r, z)| c.distance(p) < *r && (z - elev_at(net, &x, u)).abs() < CLEAR && !sunk(x.structure)) || new.iter().zip(&own).any(|((s, h, bb), k)| {
                if sunk(s.structure) != sunk(x.structure) || !bb.grow(h + half).overlaps(&Aabb::around(p, 0.1)) {
                    return false;
                }
                let (t, q) = nearest_on(&s.curve, p);
                if q.distance(p) >= (h + half) * 0.85 || (elev_at(net, s, t) - elev_at(net, &x, u)).abs() >= CLEAR {
                    return false;
                }
                // What crosses an approach becomes a junction there, unless that would be too near the middle.
                if slow && x.structure == Structure::Ground && arms.contains(k) && s.curve.dir(t).dot(dir).abs() < 0.8 && (elev_at(net, s, t) - elev_at(net, &x, u)).abs() < 1.5 {
                    let free = |n: NodeId| ports.iter().any(|p| p.0 == n);
                    let len = s.curve.length();
                    if (free(s.a) || t * len > 24.0) && (free(s.b) || (1.0 - t) * len > 24.0) {
                        return false;
                    }
                }
                // Beyond an end of the piece the ground is not taken.
                let end = if t < 0.01 { Some(s.a) } else if t > 0.99 { Some(s.b) } else { None };
                !end.is_some_and(|e| ports.iter().any(|(n, q, out)| *n == e && out.dot(p - *q) > -1.0))
            })
        };
        let v = runs(&x.curve, 15.0, hit);
        if !v.is_empty() {
            left.extend(cut_out(net, id, &v, b));
        }
    }
    left.sort();
    left.dedup();
    left.retain(|n| net.nodes().contains(*n));
    left
}
/// Joins roads that were cut to the ends of the piece that are still free. Returns those that stay open.
pub(crate) fn hook_up(net: &mut Network, terrain: &Terrain, left: Vec<NodeId>, b: &mut Built) -> Vec<NodeId> {
    let mut open = vec![];
    for n in left {
        let Some(node) = net.nodes().get(n).cloned() else { continue };
        if node.segs().iter().any(|s| b.segs.contains(s)) {
            continue;
        }
        let first = node.segs()[0];
        let back = net.seg(first).dir_from(n);
        let mut ends = loose(net, &b.segs.iter().copied().filter(|s| net.segs().contains(*s)).collect::<Vec<_>>());
        ends.retain(|(m, out)| {
            let d = net.node(*m).pos - node.pos;
            d.length() < 90.0 && d.length() > 4.0 && (net.node(*m).elev - node.elev).abs() < 1.5 && out.dot(-d) > 0.0 && net.node(*m).pos.is_finite()
        });
        ends.sort_by(|x, y| net.node(x.0).pos.distance(node.pos).total_cmp(&net.node(y.0).pos.distance(node.pos)));
        let mut done = false;
        for (m, out) in ends.into_iter().take(3) {
            let (p, q) = (node.pos, net.node(m).pos);
            let g = net.seg(first).clone();
            for c in [Bezier::smooth(p, -back, q, -out), Bezier::line(p, q)] {
                if room(net, n, c.dir(0.0), &[]) < 0.3 || room(net, m, -c.dir(1.0), &[]) < 0.3 {
                    continue;
                }
                let link = if g.b == n { net.add_seg(n, m, c, g.road, g.owner) } else { net.add_seg(m, n, c.reversed(), g.road, g.owner) };
                net.edit_seg(link).name = g.name;
                if sound(net, terrain, link, &[]) {
                    b.cost += cost_of(net, link);
                    b.segs.push(link);
                    done = true;
                    break;
                }
                net.remove_seg(link);
            }
            if done {
                break;
            }
        }
        if !done {
            open.push(n);
        }
    }
    open
}
/// Says what a cut road means for those who use it.
pub(crate) fn tell(b: &mut Built, open: usize) {
    if open > 0 {
        b.notes.push(format!("{} here without a way on.", text::plural(open, "road ends", "roads end")));
    }
}
