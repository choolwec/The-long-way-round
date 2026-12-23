"""A tussock of tall savanna grass, 1.5 m high, green at the foot and straw above, with nodding seed heads."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

FOOT, BLADE, STRAW, SEED = 0x4f6a30, 0x93a04e, 0xcdb873, 0xb08a55


def tussock(blades, steps, wide, heads, seed=4, spread=0.62, tall=1.0):
    rnd = random.Random(seed)
    m = Tree()
    for i in range(blades):
        a = i * 2.399963 + rnd.uniform(-0.3, 0.3)
        t = (i + 0.5) / blades
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        s = (s + d * rnd.uniform(-0.7, 0.7)).normalized()
        high, out = rnd.uniform(0.95, 1.4) * (1.1 - 0.42 * t) * tall, spread * (0.15 + 0.85 * t) * rnd.uniform(0.7, 1.15)
        p0 = d * 0.16 * math.sqrt(t) - UP * 0.03
        dry = clamp(rnd.gauss(0.55, 0.3))
        green = mix(BLADE, STRAW, dry)

        def at(k):
            return p0 + d * out * k ** 1.8 + UP * high * (k - 0.32 * t * k ** 3.2)
        n = (UP * 0.8 + d * 0.5).normalized()
        w = wide * rnd.uniform(0.8, 1.2)
        for j in range(steps):
            k0, k1 = j / steps, (j + 1) / steps
            w0, w1 = w * (1 - k0) ** 0.6, w * (1 - k1) ** 0.6
            c0, c1 = shade(mix(FOOT, green, min(1, 1.7 * k0)), 0.62 + 0.45 * k0), shade(mix(FOOT, green, min(1, 1.7 * k1)), 0.62 + 0.45 * k1)
            q = [(at(k0) + s * w0, c0), (at(k1) + s * w1, c1), (at(k1) - s * w1, c1), (at(k0) - s * w0, c0)]
            q = q[:2] + q[3:] if j == steps - 1 else q
            m.poly([x[0] for x in q], [x[1] for x in q], n, both=0.85)
    for i in range(heads):
        a, t = i * 2.399963 + 1, (i + 0.5) / heads
        d = Vector((math.cos(a), math.sin(a), 0))
        top = d * (0.08 + 0.36 * t) + UP * rnd.uniform(1.25, 1.5) * (1 - 0.12 * t)
        if steps == 2:
            m.poly([d * 0.05, top + d.cross(UP) * 0.013, top - d.cross(UP) * 0.013], [shade(STRAW, 0.8), STRAW, STRAW], (UP + d).normalized(), both=0.85)
        elif steps > 2:
            m.limb([d * 0.05, d * (0.05 + 0.12 * t) + UP * 0.7, top], [0.008, 0.006, 0.004], STRAW, sides=3, mat="leaf", tip=False)
        axis = (d * 0.8 + UP * rnd.uniform(-0.1, 0.8)).normalized()
        for r in range(3 if steps > 2 else 1):
            g = (axis + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0.2 - 0.25 * r)) * (r > 0)).normalized()
            m.leaflet(top - axis * 0.03 * r, g, g.cross(UP).normalized(), 0.22 if steps > 2 else 0.28, 0.026 if steps > 2 else 0.05, (UP + d * 0.4).normalized(), shade(SEED, 0.85), mix(SEED, STRAW, 0.7), both=0.8)
    return m


close = tussock(150, 4, 0.013, 30).occlude(0.35, reach=0.4, rays=16)
near = tussock(36, 2, 0.04, 9).occlude(0.25, reach=0.4, rays=16)
far = tussock(15, 1, 0.082, 0, spread=0.66, tall=1.18)
print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
save("trees", "tree_grass", close=close, near=near, far=far)
