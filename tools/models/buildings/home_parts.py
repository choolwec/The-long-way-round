"""Shared by the scripts for homes and shops: small solids without hidden backs, dust, rust, plants in pots and cloth."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *
from mathutils import noise
import random

EARTH, CREAM, WHITE, CONCRETE = 0x98745a, 0xe9e0cc, 0xf1eee6, 0xb9b2a4
IRON, STEEL, TIMBER, REDFLOOR = 0x2b2c2e, 0x9aa0a4, 0x78593f, 0x76403a
LEAFY, LEAFY2, TERRACOTTA, RUST = 0x4d7a35, 0x6c9440, 0xa06a50, 0x80563e


def mix(a, b, t):
    a, b, t = rgb(a), rgb(b), max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def n3(p, f, seed=0.0):
    """Soft noise from 0 to 1."""
    return 0.5 + 0.5 * max(-1.0, min(1.0, noise.noise(Vector((p[0] * f + seed, p[1] * f + seed * 0.7, p[2] * f - seed)))))


def slab(m, lo, hi, mat, col, skip="b"):
    """A box between two corners without the faces named in `skip`: b back, f front, l left, r right, u under, t top."""
    (a, c, e), (b, d, g) = lo, hi
    sides = {"f": [(b, c, e), (b, d, e), (b, d, g), (b, c, g)], "b": [(a, d, e), (a, c, e), (a, c, g), (a, d, g)],
             "l": [(b, d, e), (a, d, e), (a, d, g), (b, d, g)], "r": [(a, c, e), (b, c, e), (b, c, g), (a, c, g)],
             "t": [(a, c, g), (b, c, g), (b, d, g), (a, d, g)], "u": [(a, d, e), (b, d, e), (b, c, e), (a, c, e)]}
    for k, q in sides.items():
        if k not in skip:
            m.face(q, mat, col)
    return m


def plate(m, x, y0, y1, z0, z1, mat, col, both=False):
    """A flat rectangle that looks along +x."""
    return m.face([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], mat, col, both=both)


def strip(m, a, b, up, mat, col):
    """A flat band from `a` to `b`, as wide as `up`, seen from both sides: rails, poles and sheets from further away."""
    a, b, up = Vector(a), Vector(b), Vector(up)
    return m.face([a, b, b + up, a + up], mat, col, both=True)


def barrel(m, profile, mat, col, at, sides, top=None):
    """A plain round body with a flat lid, for near and far."""
    m.lathe(profile, mat, col, at=at, sides=sides)
    r, z = profile[-1]
    return m.face([(at[0] + r * math.cos(i / sides * math.tau), at[1] + r * math.sin(i / sides * math.tau), at[2] + z) for i in range(sides)], mat, top or col)


def bar(m, lo, hi, mat, col, bevel=0.0, skip="b"):
    """The same with rounded edges, or plain and without its back when `bevel` is 0."""
    if not bevel:
        return slab(m, lo, hi, mat, col, skip)
    return m.box([(a + b) / 2 for a, b in zip(lo, hi)], [b - a for a, b in zip(lo, hi)], mat, col, bevel=bevel, steps=1)


def weather(m, dust=0.5, high=0.45, spots=0.12, seed=1.0, keep=("lamp", "glass", "leaf")):
    """Red earth splashed up from the ground, and slightly uneven colour."""
    def fn(p, n, c, k):
        if k in keep:
            return c
        c = shade(c, 1 - spots + 2 * spots * n3(p, 1.7, seed) * (0.6 + 0.8 * n3(p, 9.0, seed)))
        t = dust * max(0.0, 1 - max(p.z, 0) / high) ** 1.6 * (0.5 + n3(p, 5.0, seed))
        return mix(c, EARTH, t if k != "body" else t * 0.6)
    return m.paint(fn)


def leaves(m, at, size, count, seed, cols=(LEAFY, LEAFY2), long=0.3, wide=0.12, mat="matte", droop=0.3):
    """Loose blades around a point: plants in pots, creepers."""
    r = random.Random(seed)
    for _ in range(count):
        a, up = r.uniform(0, math.tau), r.uniform(-0.1, 1.0)
        d = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
        s = Vector((-math.sin(a), math.cos(a), 0)) * wide * r.uniform(0.7, 1.2) * 0.5
        p = Vector(at) + Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * r.uniform(0.1, 0.55)
        L = long * r.uniform(0.7, 1.25)
        q, e = p + d * L * 0.55, p + d * L + Vector((0, 0, -droop * L))
        c = shade(cols[r.randrange(len(cols))], r.uniform(0.75, 1.15))
        m.face([p, q + s, e, q - s], mat, c, both=True)
    return m


def pot(m, at, r=0.17, h=0.3, col=TERRACOTTA, sides=12, blades=22, seed=1, flower=None, tall=0.32):
    """A plant in a pot."""
    x, y, z = at
    m.lathe([(0, 0), (r * 0.72, 0), (r * 0.95, h * 0.85), (r * 1.1, h * 0.85), (r * 1.1, h), (r * 0.9, h), (r * 0.85, h * 0.9), (0, h * 0.9)], "matte", col, at=at, sides=sides)
    leaves(m, (x, y, z + h), (r * 1.2, r * 1.2, tall * 0.9), blades, seed, long=tall, wide=tall * 0.36)
    if flower:
        leaves(m, (x, y, z + h + tall * 0.35), (r * 1.5, r * 1.5, tall), max(3, blades // 3), seed + 7, cols=(flower, shade(flower, 1.2)), long=0.09, wide=0.09, droop=0)
    return m


def bush(m, lo, hi, step, amp, seed, mat, col, rough=1.1, under=False):
    """A clipped, uneven mass of leaves between two corners."""
    size = [b - a for a, b in zip(lo, hi)]
    n = [max(1, round(s / step)) for s in size]
    r = random.Random(seed)
    mid = Vector([(a + b) / 2 for a, b in zip(lo, hi)])

    def at(t):
        p = Vector([a + s * u for a, s, u in zip(lo, size, t)])
        # Rounded shoulders, and lumps that agree along shared edges.
        q = Vector([(v - c) / (s / 2) for v, c, s in zip(p, mid, size)])
        edge = sorted(abs(x) for x in q)
        pull = 1 - 0.13 * max(0, edge[1] - 0.6) / 0.4 * (edge[1] ** 2)
        d = Vector([noise.noise(Vector((p.x * rough + seed * 3.1 + k * 9, p.y * rough, p.z * rough))) for k in range(3)])
        low = 0 if p.z < lo[2] + 0.01 else 1
        return Vector((mid.x + (p.x - mid.x) * pull + d.x * amp, mid.y + (p.y - mid.y) * (pull * 0.4 + 0.6) + d.y * amp, mid.z + (p.z - mid.z) * pull * (1 if low else 1) + d.z * amp * low))
    for axis in range(3):
        u, v = [(1, 2), (2, 0), (0, 1)][axis]
        for end in (0, 1):
            if axis == 2 and end == 0 and not under:
                continue
            for i in range(n[u]):
                for j in range(n[v]):
                    q = []
                    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        t = [0, 0, 0]
                        t[axis], t[u], t[v] = end, (i + a) / n[u], (j + b) / n[v]
                        q.append(at(t))
                    c = shade(col, r.uniform(0.8, 1.18))
                    m.face(q if end else q[::-1], mat, c)
    return m


def blob(m, at, size, sub, amp, seed, paint):
    """A rounded, uneven clump. paint(place, random) gives the material and colour of each face."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    r = random.Random(seed)
    for v in bm.verts:
        v.co *= 1 + amp * noise.noise(v.co * 1.9 + Vector((seed * 1.7, 0, 0)))
        v.co = Vector(at) + Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    for f in bm.faces:
        mat, c = paint(f.calc_center_median(), r)
        m.face([tuple(v.co) for v in f.verts], mat, c)
    bm.free()
    return m


def ribbed(m, x0, x1, y0, y1, z0, z1, ribs, mat, col, amp=0.02, both=True, vary=0.0, seed=1, thick=0.0):
    """A corrugated sheet that falls along x from height z0 to z1, with its ribs along the fall."""
    r = random.Random(seed)
    n = ribs * 2
    last = None
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        dz = amp if i % 2 else -amp
        p = [(x0, y, z0 + dz), (x1, y, z1 + dz)]
        if last:
            c = shade(col, 1 + vary * r.uniform(-1, 1))
            m.face([last[0], last[1], p[1], p[0]], mat, c)
            if both:
                m.face([p[0], p[1], last[1], last[0]], mat, shade(c, 0.6))
        last = p
    return m
