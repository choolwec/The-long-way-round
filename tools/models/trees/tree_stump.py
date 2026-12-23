"""What is left of a felled tree: a stump 0.5 m high with roots running out, a pale cut face with rings, and one green shoot."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

BARK, CUT, RING, GREEN, LIGHT = 0x76614e, 0xd2b283, 0xa98452, 0x5f8a48, 0x9cc060


def stump(sides, rings, shoot):
    rnd = random.Random(2)
    m = Tree()
    wave = lambda a, k: 1 + k * (0.55 * math.cos(5 * a + 0.4) + 0.3 * math.cos(3 * a + 1.9)) + 0.03 * math.cos(11 * a)
    # Radius and how much the roots push it out, from the ground up; the cut slopes a little.
    prof = [(0.5, 0.42, -0.05), (0.42, 0.33, 0.04), (0.345, 0.2, 0.14), (0.305, 0.1, 0.3), (0.29, 0.06, 0.47)] if sides > 8 else [(0.5, 0.4, -0.05), (0.34, 0.2, 0.13), (0.29, 0.06, 0.47)]
    slope = lambda a, r, z: z + (0.05 * math.cos(a - 0.8) * r / 0.29 if z > 0.4 else 0)

    def at(i, r, k, z):
        a = i / sides * math.tau
        q = r * wave(a, k)
        return Vector((q * math.cos(a), q * math.sin(a), slope(a, q, z)))
    grooves = [rnd.uniform(0.72, 1.18) for _ in range(sides)]
    for (r0, k0, z0), (r1, k1, z1) in zip(prof, prof[1:]):
        for i in range(sides):
            j = i + 1
            f = [at(i, r0, k0, z0), at(j, r0, k0, z0), at(j, r1, k1, z1), at(i, r1, k1, z1)]
            c = [shade(BARK, grooves[i % sides] * (0.7 + 0.35 * clamp(p.z / 0.3))) for p in f]
            m.poly(f, c, None, mat="bark")
    r, k, z = prof[-1]
    edge = [(1.0, BARK), (0.93, shade(BARK, 0.7)), (0.92, CUT)] + [((0.92 - 0.8 * (i + 1) / rings), RING if i % 2 else CUT) for i in range(rings)]
    for (a0, c0), (a1, c1) in zip(edge, edge[1:]):
        for i in range(sides):
            up = lambda i, s: at(i, r * s, k, z) + UP * 0.004
            t = 0.9 + 0.14 * ((i * 5) % 7) / 6
            m.poly([up(i, a0), up(i + 1, a0), up(i + 1, a1), up(i, a1)], [shade(c0, t), shade(c0, t), shade(c1, t), shade(c1, t)], UP, mat="bark")
    s = edge[-1][0]
    m.poly([at(i, r * s, k, z) + UP * 0.004 for i in range(sides)], [shade(RING, 0.8)] * sides, UP, mat="bark")
    if sides > 8:
        # A crack from the heart.
        d = Vector((math.cos(2.3), math.sin(2.3), 0))
        e = Vector((-d.y, d.x, 0))
        h = UP * (z + 0.012 + 0.05 * math.cos(1.5) * 0.5)
        m.poly([h, h + d * 0.2 - e * 0.012, h + d * 0.25, h + d * 0.2 + e * 0.012], [0x4a3524] * 4, UP, mat="bark")
    base = Vector((0.24, -0.24, 0.12))
    for i in range(shoot):
        a = -0.8 + rnd.uniform(-1.1, 1.1)
        d = Vector((math.cos(a), math.sin(a), 0))
        axis = (d * rnd.uniform(0.3, 0.9) + UP * rnd.uniform(0.3, 1.2)).normalized()
        m.leaflet(base + axis * rnd.uniform(0.02, 0.18), axis, axis.cross(UP).normalized(), 0.17, 0.07, (UP + d * 0.6).normalized(), shade(GREEN, 0.75), shade(LIGHT, rnd.uniform(0.85, 1.05)), both=0.7)
    return m


close = stump(28, 9, 26).occlude(0.55, reach=0.35, rays=24)
near = stump(9, 1, 5).occlude(0.5, reach=0.35, rays=24)
far = Tree()
far.limb([(0, 0, -0.03), (0, 0, 0.12), (0, 0, 0.47)], [0.55, 0.35, 0.29], lambda p, t: shade(BARK, 0.86 + 0.36 * t), sides=6, tip=False)
far.poly([Vector((0.29 * math.cos(i / 6 * math.tau), 0.29 * math.sin(i / 6 * math.tau), 0.475)) for i in range(6)], [mix(CUT, RING, 0.35)] * 6, UP, mat="bark")
save("trees", "tree_stump", close=close, near=near, far=far)
