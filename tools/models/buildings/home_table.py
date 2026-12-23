"""A round table with four moulded plastic chairs, and drinks on it. 1.9 m across."""
from home_parts import *

SEAT = 0xe6e2d8


def chair(lod, col):
    k = Kit()
    if lod == 0:
        for sx in (1, -1):
            for sy in (1, -1):
                k.tube((sx * 0.23, sy * 0.22, 0), (sx * 0.19, sy * 0.19, 0.43), 0.019, "matte", col, sides=6, r2=0.024)
        k.box((0, 0, 0.44), (0.44, 0.43, 0.035), "matte", col, bevel=0.015, steps=1)
        # A curved back with slats, and arms.
        for i in range(5):
            a = (i - 2) * 0.3
            k.box((-0.2 - 0.05 * math.cos(a), 0.2 * math.sin(a) * 1.3, 0.64), (0.016, 0.055, 0.36), "matte", col, turn=(0, -0.16, a * 0.5))
        k.sweep([(0.16, 0.24, 0.62), (-0.1, 0.25, 0.66), (-0.25, 0.17, 0.8), (-0.3, 0, 0.84), (-0.25, -0.17, 0.8), (-0.1, -0.25, 0.66), (0.16, -0.24, 0.62)], 0.022, "matte", col, sides=6)
        for s in (1, -1):
            k.tube((0.16, s * 0.24, 0.43), (0.16, s * 0.24, 0.62), 0.018, "matte", col, sides=6)
    else:
        slab(k, (-0.21, -0.21, 0.4), (0.21, 0.21, 0.46), "matte", col, "ub")
        k.face([(-0.21, -0.2, 0.46), (-0.21, 0.2, 0.46), (-0.29, 0.2, 0.84), (-0.29, -0.2, 0.84)], "matte", col, both=True)
        for s in (1, -1):
            for q in (1, -1):
                p, t = Vector((0.19 * s, 0.19 * q, 0)), Vector((-0.025 * s, 0.025 * q, 0))
                if s > 0 or q > 0:
                    k.face([p - t, p + t, p + t + Vector((0, 0, 0.41)), p - t + Vector((0, 0, 0.41))], "matte", shade(col, 0.8), both=True)
    return k


def table(lod):
    m = Kit()
    n = 24 if lod == 0 else 7
    if lod == 0:
        m.lathe([(0, 0.7), (0.44, 0.7), (0.46, 0.715), (0.46, 0.735), (0.44, 0.745), (0, 0.745)], "matte", 0xd8d2c4, sides=n)
        m.lathe([(0.24, 0), (0.24, 0.02), (0.05, 0.06), (0.035, 0.1), (0.035, 0.7)], "metal", 0x4a4d4e, sides=16)
    else:
        m.lathe([(0.46, 0.7), (0.46, 0.74), (0, 0.745)], "matte", 0xd8d2c4, sides=n)
        m.tube((0, 0, 0), (0, 0, 0.7), 0.05, "metal", 0x4a4d4e, sides=4, caps=False)
    for i in range(4):
        a = i * math.pi / 2 + 0.12 * (i % 2) + math.pi / 4
        r = 0.72 + 0.06 * (i % 3)
        m.join(chair(lod, SEAT if i != 2 else 0xb0503e), at=(r * math.cos(a), r * math.sin(a), 0), turn=(0, 0, a + math.pi + 0.15 * (i - 1)))
    r = random.Random(3)
    for i, c in enumerate((0x5a7a3a, 0xd87a2f, 0x7a4a2a, 0xd8d4c8)):
        a = i * 1.7
        p = (0.2 * math.cos(a), 0.2 * math.sin(a), 0.745)
        if lod == 0:
            m.lathe([(0.03, 0), (0.032, 0.13), (0.012, 0.19), (0.013, 0.23), (0, 0.23)] if i < 3 else [(0.11, 0.0), (0.12, 0.012), (0, 0.006)], "glass" if i < 2 else "matte", c, at=p, sides=10)
        elif i < 2:
            m.lathe([(0.04, 0), (0, 0.24)], "matte", c, at=p, sides=3)
    return weather(m.occlude(0.5, 0.7), 0.3, 0.2, 0.05)


far = Kit()
far.lathe([(0.1, 0), (0.46, 0.74), (0, 0.75)], "matte", 0xd0cabc, sides=5)
for i in range(4):
    a = i * math.pi / 2 + math.pi / 4
    k = Kit()
    slab(k, (-0.21, -0.21, 0), (0.21, 0.21, 0.45), "matte", shade(SEAT if i != 2 else 0xb0503e, 0.8), "uf")
    k.face([(-0.24, -0.21, 0.45), (-0.24, 0.21, 0.45), (-0.29, 0.21, 0.83), (-0.29, -0.21, 0.83)], "matte", SEAT if i != 2 else 0xb0503e, both=True)
    far.join(k, at=(0.74 * math.cos(a), 0.74 * math.sin(a), 0), turn=(0, 0, a + math.pi))
save("buildings", "home_table", close=table(0), near=table(1), far=far)
