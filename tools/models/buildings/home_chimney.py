"""Brick chimney with a corbelled head and two pots. The lowest 1.4 m stands inside the roof."""
from home_parts import *

BRICK = (0x9a5a44, 0x8a4e3c, 0xa8674e, 0x7d4838, 0x96604c)
A, B, H = 0.38, 0.52, 2.9


def side(m, x, y, z0, z1, rows, cols, r, soot):
    """Four walls, brick by brick, each a flat face of its own colour."""
    ring = [((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y)), ((-x, -y), (x, -y))]
    for i in range(rows):
        a, b = z0 + (z1 - z0) * i / rows, z0 + (z1 - z0) * (i + 1) / rows
        for p, q in ring:
            edges = [0.0] + [(k + (0.5 if i % 2 else 1.0)) / cols for k in range(cols) if 0 < (k + (0.5 if i % 2 else 1.0)) / cols < 1] + [1.0]
            for u, v in zip(edges, edges[1:]):
                f = lambda t, z: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z)
                c = mix(shade(BRICK[r.randrange(5)], r.uniform(0.88, 1.1)), 0x2a2522, soot * max(0, (b - 1.6) / (H - 1.6)))
                m.face([f(u, a), f(v, a), f(v, b), f(u, b)], "matte", c)


def chimney():
    m = Kit()
    r = random.Random(3)
    side(m, A, B, 0.6, H - 0.42, 22, 4, r, 0.35)
    side(m, A + 0.05, B + 0.05, H - 0.42, H - 0.33, 1, 4, r, 0.4)
    side(m, A + 0.1, B + 0.1, H - 0.33, H - 0.15, 2, 5, r, 0.45)
    slab(m, (-A - 0.05, -B - 0.05, H - 0.421), (A + 0.05, B + 0.05, H - 0.42), "matte", BRICK[1], "fblrt")
    slab(m, (-A - 0.1, -B - 0.1, H - 0.331), (A + 0.1, B + 0.1, H - 0.33), "matte", BRICK[1], "fblrt")
    # Lead where it meets the roof.
    m.box((0, 0, 1.18), (A * 2 + 0.09, B * 2 + 0.09, 0.14), "metal", 0x8b8f92, bevel=0.015, steps=1)
    m.box((0, 0, H - 0.11), (A * 2 + 0.26, B * 2 + 0.26, 0.09), "concrete", 0xa39a8c, bevel=0.02, steps=1, top=(0.92, 0.92))
    for y in (-0.24, 0.24):
        m.lathe([(0.15, 0), (0.12, 0.05), (0.115, 0.3), (0.145, 0.33), (0.145, 0.38), (0.105, 0.38), (0.09, 0.1), (0, 0.1)], "matte", 0x9c6450, at=(0, y, H - 0.07), sides=12)
    return m.occlude(0.55, 0.5, ground=False)


def near():
    m = Kit()
    slab(m, (-A, -B, 0.6), (A, B, H - 0.38), "matte", 0x885242, "ut")
    slab(m, (-A - 0.1, -B - 0.1, H - 0.38), (A + 0.1, B + 0.1, H - 0.15), "matte", 0x6e4538, "t")
    slab(m, (-A - 0.13, -B - 0.13, H - 0.15), (A + 0.13, B + 0.13, H - 0.07), "concrete", 0xa39a8c, "u")
    for y in (-0.24, 0.24):
        slab(m, (-0.11, y - 0.11, H - 0.07), (0.11, y + 0.11, H + 0.3), "matte", 0x9c6450, "u")
    return m.occlude(0.5, 0.5, ground=False)


def far():
    m = Kit()
    slab(m, (-A, -B, 0.6), (A, B, H - 0.3), "matte", 0x80503f, "ut")
    slab(m, (-A - 0.12, -B - 0.12, H - 0.3), (A + 0.12, B + 0.12, H - 0.05), "matte", 0x8a7a6c, "u")
    return slab(m, (-0.12, -0.36, H - 0.05), (0.12, 0.36, H + 0.3), "matte", 0x8a5a48, "u")


save("buildings", "home_chimney", close=chimney(), near=near(), far=far())
