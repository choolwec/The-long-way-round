"""An aloe: a rosette of thick, toothed, grey-green leaves, 1.3 m across, and a branched stalk of orange-red flowers up to 1.5 m."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

GREEN, DEEP, TIP, RED, YOLK = 0x7f9c78, 0x4c6850, 0xb48a68, 0xe2562a, 0xf0a33c


def leaf(m, a, rise, long, wide, steps, teeth, c, both):
    """A trough of leaf: two faces wide above, and a keel below."""
    d = Vector((math.cos(a), math.sin(a), 0))
    s = Vector((-d.y, d.x, 0))
    p, line = d * 0.025 + UP * 0.02, []
    for i in range(steps + 1):
        t = i / steps
        ang = math.radians(rise) + 0.55 * t * t - 0.25 * math.sin(math.pi * t)
        u = d * math.cos(ang) + UP * math.sin(ang)
        w = wide * (1 - t) ** 0.75 * (1 + 0.25 * math.sin(math.pi * t))
        nn = s.cross(u) * -1
        line.append((p.copy(), w, nn.normalized(), u))
        p = p + u * long / steps
    for i in range(steps):
        (p, w, n, u), (q, v, o, _) = line[i], line[i + 1]
        t0, t1 = i / steps, (i + 1) / steps
        c0, c1 = [shade(mix(mix(DEEP, GREEN, min(1, 0.25 + 1.6 * t)), TIP, clamp(t * 2.2 - 1.25)), c) for t in (t0, t1)]
        last = i == steps - 1
        for e in (1, -1):
            f = [p, q, q + s * e * v + o * v * 0.45, p + s * e * w + n * w * 0.45]
            f, k = (f[:2] + f[3:], [c0, c1, shade(c0, 1.18)]) if last else (f, [c0, c1, shade(c1, 1.18), shade(c0, 1.18)])
            ns = [(n * 0.8 - s * e * 0.35 + UP * 0.2).normalized()] * len(f)
            m.poly(f[::-e], k[::-e], ns, both=0)
            keel = [p - n * w * 0.35, q - o * v * 0.35, q + s * e * v + o * v * 0.45, p + s * e * w + n * w * 0.45]
            keel = keel[:2] + keel[3:] if last else keel
            if both:
                m.poly(keel[::e], [shade(x, 0.72) for x in k][::e], [(s * e * 0.6 - n * 0.6 + UP * 0.25).normalized()] * len(keel))
            if teeth and not last:
                for g in (0.2, 0.6):
                    b = p.lerp(q, g) + (s * e * (w + (v - w) * g)) + n * w * 0.45
                    m.poly([b - u * 0.014, b + u * 0.014, b + s * e * 0.026 + u * 0.012][::e], [TIP] * 3, n, both=0.8)


def spike(m, top, high, r, sides, rows):
    """Flowers hang round a candle, red above and opening yellow below."""
    if rows == 0:
        prof = [(0.0, 0.0, YOLK), (r, 0.12, YOLK), (r * 0.85, 0.5, RED), (0.0, 1.0, RED)]
        for (r0, z0, c0), (r1, z1, c1) in zip(prof, prof[1:]):
            for i in range(sides):
                a, b = i / sides * math.tau, (i + 1) / sides * math.tau
                at = lambda q, k, z: (top + Vector((math.cos(q) * k, math.sin(q) * k, z * high)))
                f = [(at(a, r0, z0), c0, a), (at(b, r0, z0), c0, b), (at(b, r1, z1), c1, b), (at(a, r1, z1), c1, a)]
                f = [f[0], f[2], f[3]] if r0 == 0 else [f[0], f[1], f[2]] if r1 == 0 else f
                m.poly([x[0] for x in f], [x[1] for x in f], [Vector((math.cos(x[2]), math.sin(x[2]), 0.3)).normalized() for x in f], mat="matte")
        return
    m.limb([top - UP * 0.02, top + UP * high * 0.92], [0.012, 0.006], mix(RED, DEEP, 0.4), sides=4, mat="matte")
    for j in range(rows):
        t = j / (rows - 1)
        for i in range(sides):
            a = (i + 0.5 * (j % 2)) / sides * math.tau
            d = Vector((math.cos(a), math.sin(a), 0))
            axis = (d * (0.75 - 0.3 * t) + UP * (-0.8 + 1.6 * t)).normalized()
            c = mix(YOLK, RED, clamp(t * 2.4))
            long = r * (1.5 - 0.75 * t)
            m.leaflet(top + UP * high * (0.06 + 0.86 * t), axis, axis.cross(d).normalized() if abs(axis.dot(d)) < 0.99 else UP.cross(d), long, 0.03, d, shade(c, 0.95), c, fold=-0.4, both=0.8)


def aloe(count, steps, teeth, both, rows, sides):
    rnd = random.Random(7)
    m = Tree()
    for i in range(count):
        t = i / (count - 1)
        leaf(m, i * 2.399963, 74 - 66 * t ** 0.85, (0.42 + 0.26 * math.sin(math.pi * min(1, t * 0.75 + 0.2))) * rnd.uniform(0.92, 1.08), 0.062 + 0.02 * t, steps, teeth, rnd.uniform(0.88, 1.1), both)
    stalk = [Vector((0, 0, 0.15)), Vector((0.02, 0.01, 0.65)), Vector((0.04, 0.0, 1.02))]
    brown = 0x8a6a4c
    m.limb(stalk, [0.022, 0.018, 0.014], brown, sides=max(3, sides - 2), mat="leaf", tip=False)
    spike(m, stalk[2], 0.46, 0.05, sides, rows)
    for a, z in ((0.6, 0.55), (2.8, 0.66), (4.7, 0.6)):
        d = Vector((math.cos(a), math.sin(a), 0))
        p = stalk[0].lerp(stalk[2], z)
        q = p + d * 0.2 + UP * 0.22
        m.limb([p, p + d * 0.13 + UP * 0.07, q], [0.013, 0.011, 0.009], brown, sides=3, mat="leaf", tip=False)
        spike(m, q, 0.32, 0.045, sides, max(0, rows - 3))
    return m


close = aloe(26, 6, True, True, 13, 9).occlude(0.45, reach=0.35, rays=20)
near = aloe(16, 2, False, True, 0, 4).occlude(0.35, reach=0.35, rays=20)
# Far: one face for each leaf, seen from both sides, and four plain candles.
far = Tree()
for i in range(13):
    t, a = i / 12, i * 2.399963
    d = Vector((math.cos(a), math.sin(a), 0.0))
    s, rise = Vector((-d.y, d.x, 0)) * 0.11, math.radians(74 - 60 * t)
    n = (UP + d * 0.4).normalized()
    far.poly([UP * 0.02 - s, UP * 0.02 + s, d * math.cos(rise) * 0.68 + UP * (0.06 + 0.62 * math.sin(rise))], [shade(mix(DEEP, GREEN, 0.3), 0.55)] * 2 + [shade(GREEN, 0.62)], n, both=0.72)
for x, y, z, high in ((0.04, 0.0, 1.0, 0.5), (0.19, 0.11, 0.8, 0.36), (-0.17, 0.08, 0.9, 0.36), (0.02, -0.2, 0.85, 0.36)):
    far.limb([(x, y, z), (x, y, z + high)], [0.07, 0.012], lambda p, t: mix(YOLK, RED, 0.35 + 0.65 * t), sides=3, mat="matte", tip=False)
far.limb([(0, 0, 0.1), (0.04, 0, 1.05)], [0.03, 0.02], 0x8a6a4c, sides=3, mat="leaf", tip=False)
print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
save("trees", "tree_aloe", close=close, near=near, far=far)
