"""Bougainvillea spilling over a garden wall 1.4 m high. The wall runs along y through the origin.
The flowers take the colour the game gives them."""
from home_parts import *

PINK = (0xd8d8d8, 0xf6f6f6, 0xb8b8b8, 0xffffff)
LUMPS = [((-0.02, 0.05, 1.62), (0.55, 1.2, 0.4)), ((0.3, -0.78, 1.25), (0.4, 0.62, 0.55)), ((0.32, 0.62, 1.12), (0.42, 0.72, 0.66)), ((-0.36, 0.15, 1.3), (0.36, 0.9, 0.5)), ((0.36, -0.05, 0.8), (0.3, 0.42, 0.5))]


def colour(green):
    def fn(p, r):
        # Flowers grow in drifts, thicker on top and at the outside.
        if n3(p, 1.9, 4.0) + r.uniform(-0.16, 0.16) > green - 0.1 * p.z:
            return "body", shade(PINK[r.randrange(4)], r.uniform(0.82, 1.12))
        return "matte", shade(0x4f7332, r.uniform(0.75, 1.15))
    return fn


def spray():
    m = Kit()
    r = random.Random(12)
    for i in range(4):
        y = -0.14 + 0.09 * i
        m.sweep([(0.34, y, 0), (0.3, y + 0.05, 0.4), (0.34, y - 0.05, 0.8), (0.2, y, 1.3)], [0.032, 0.028, 0.024, 0.015], "bark", 0x6e5a48, sides=6)
    count = 190
    size = 0.105
    pick = colour(0.52)
    for i, (c, e) in enumerate(LUMPS):
        blob(m, c, [x * 0.93 for x in e], 3 if i < 2 else 2, 0.45, 3 + i, pick)
        for _ in range(count):
            z, a = r.uniform(-0.8, 1), r.uniform(0, math.tau)
            q = math.sqrt(1 - z * z)
            d = Vector((q * math.cos(a), q * math.sin(a), z))
            p = Vector(c) + Vector((d.x * e[0], d.y * e[1], d.z * e[2])) * r.uniform(0.86, 1.06)
            if p.z < 0.1:
                continue
            t = d.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized()
            f = d.cross(t).normalized()
            s = size * r.uniform(0.7, 1.3)
            tip = d * s * r.uniform(0.1, 0.6)
            mat, col = pick(p, r)
            m.face([p - t * s * 0.5, p + f * s * 0.5 + tip, p + t * s * 0.5, p - f * s * 0.5 + tip], mat, shade(col, 1.12), both=True)
    return m.occlude(0.4, 0.5)


def near():
    # Lumps with flat sides, flowers above and leaves below.
    m = Kit()
    for i, (c, e) in enumerate(LUMPS):
        k = Kit().lathe([(0.8, -0.8), (1.0, 0.2), (0, 1.0)], "matte", 0x4f7332, sides=(6, 5, 5, 4, 4)[i])
        r = random.Random(i)
        for f in k.bm.faces:
            mat, col = colour(0.52)(Vector(c) + Vector([a * b for a, b in zip(f.calc_center_median(), e)]), r)
            f.material_index = MATS.index(mat)
            for l in f.loops:
                l[k.col] = (*rgb(col), 1.0)
        m.join(k, at=c, size=e)
    return m.occlude(0.4, 0.5)


def far():
    m = Kit()
    for k, (c, e) in enumerate(LUMPS[:3]):
        q = Kit().lathe([(0.7, (-0.9, -0.9, -1.3)[k]), (0.98, 0.3), (0, 1.0)], "body", shade(PINK[k], 0.8), sides=(5, 4, 4)[k])
        m.join(q, at=c, size=e)
    return m


save("buildings", "home_bougainvillea", close=spray(), near=near(), far=far(), smooth=180)
