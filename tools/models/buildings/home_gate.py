"""Sliding gate for cars between two pillars with lamps. The opening is 3.4 m along y; the gate stands just behind the wall line."""
from home_parts import *

O, H = 3.4, 1.62


def drive(m):
    """The drive slopes down to the street, because the land often does."""
    w = O / 2 - 0.02
    p = [(-0.6, 0.03), (0.35, 0.03), (1.35, -0.3), (1.35, -0.9)]
    for (x0, z0), (x1, z1) in zip(p, p[1:]):
        m.face([(x0, -w, z0), (x1, -w, z1), (x1, w, z1), (x0, w, z0)], "concrete", 0x9d9180)
    for s in (1, -1):
        q = [(x, s * w, z) for x, z in p] + [(-0.6, s * w, -0.9)]
        m.face(q if s > 0 else q[::-1], "concrete", 0x857969)


def near():
    m = Kit()
    for s in (1, -1):
        y = s * (O / 2 + 0.24)
        slab(m, (-0.24, y - 0.24, -0.7), (0.24, y + 0.24, H + 0.12), "matte", 0xd2c4aa, "ut")
        slab(m, (-0.31, y - 0.31, H + 0.12), (0.31, y + 0.31, H + 0.22), "concrete", CONCRETE, "u")
        m.lathe([(0.06, 0), (0.135, 0.15), (0, 0.3)], "lamp", 0xfff0d0, at=(0, y, H + 0.22), sides=4)
    x, w = -0.1, O / 2
    plate(m, x, -w, w, 0.1, 0.8, "body", 0xb4b4b4, both=True)
    for z in (0.78, H - 0.24):
        plate(m, x + 0.02, -w, w, z, z + 0.08, "body", 0xe8e8e8, both=True)
    for i in range(9):
        y = -w + 0.1 + (O - 0.2) * i / 8
        plate(m, x, y - 0.025, y + 0.025, 0.82, H, "body", 0xe0e0e0, both=True)
    drive(m)
    return weather(m.occlude(0.45, 0.7), 0.55, 0.6, 0.07)


def gate(lod):
    m = Kit()
    b = 0.015 if lod == 0 else 0
    for s in (1, -1):
        y = s * (O / 2 + 0.24)
        bar(m, (-0.24, y - 0.24, -0.7), (0.24, y + 0.24, H + 0.12), "matte", 0xd2c4aa, b, "u")
        bar(m, (-0.27, y - 0.27, -0.7), (0.27, y + 0.27, 0.22), "matte", 0x8a7a68, b, "u")
        m.box((0, y, H + 0.17), (0.62, 0.62, 0.1), "concrete", CONCRETE, bevel=b, steps=1)
        if lod == 0:
            m.lathe([(0.05, 0), (0.05, 0.05), (0.07, 0.06)], "matte", IRON, at=(0, y, H + 0.22), sides=12)
            m.lathe([(0.06, 0.05), (0.12, 0.1), (0.135, 0.18), (0.11, 0.27), (0, 0.31)], "lamp", 0xfff0d0, at=(0, y, H + 0.22), sides=12)
        else:
            m.lathe([(0.05, 0), (0.135, 0.17), (0, 0.31)], "lamp", 0xfff0d0, at=(0, y, H + 0.22), sides=5)
    # Leaf: a frame, a sheet below and spears above.
    x, w = -0.1, O / 2
    fr = 0.06
    for z in (0.12, 0.8, H - 0.24):
        m.box((x, 0, z), (0.05, O, fr), "body", 0xe8e8e8, bevel=b * 0.4, steps=1)
    for y in (-w + 0.04, 0, w - 0.04):
        m.box((x, y, H / 2 - 0.05), (0.05, fr, H - 0.38), "body", 0xe8e8e8)
    slab(m, (x - 0.008, -w, 0.14), (x + 0.008, w, 0.78), "body", 0xbdbdbd, "utlr")
    if lod == 0:
        for i in range(2):
            y0 = -w + 0.08 + i * w
            for t in (0.09, 0.0):
                m.box((x + 0.014 - t * 0.02, y0 + (w - 0.1) / 2, 0.46), (0.01, w * 0.62 - t * 3, 0.36 - t * 2), "body", 0xd6d6d6, bevel=0.004, steps=1)
        for i in range(24):
            y = -w + 0.1 + (O - 0.2) * i / 23
            top = H - 0.02 + 0.1 * math.sin(math.pi * i / 23)
            m.tube((x, y, 0.8), (x, y, top), 0.011, "body", 0xe0e0e0, sides=6)
            m.lathe([(0.011, 0), (0.024, 0.03), (0, 0.11)], "metal", 0xb99a4a, at=(x, y, top - 0.01), sides=6)
        # Rail, rollers and a handle.
        m.box((x, 0.2, 0.012), (0.05, O + 0.6, 0.03), "metal", 0x6b6257)
        for y in (-1.3, 1.3):
            m.tube((x - 0.02, y, 0.06), (x + 0.02, y, 0.06), 0.05, "metal", 0x55524c, sides=12)
        m.box((x + 0.05, w - 0.12, 0.95), (0.05, 0.05, 0.22), "metal", STEEL, bevel=0.01, steps=1)
    else:
        for i in range(9):
            y = -w + 0.1 + (O - 0.2) * i / 8
            m.face([(x, y - 0.022, 0.82), (x, y + 0.022, 0.82), (x, y + 0.022, H), (x, y - 0.022, H)], "body", 0xe0e0e0, both=True)
    # The drive between the pillars.
    drive(m)
    return weather(m.occlude(0.5, 0.7), 0.55, 0.6, 0.07)


far = Kit()
for s in (1, -1):
    y = s * (O / 2 + 0.24)
    slab(far, (-0.24, y - 0.24, -0.7), (0.24, y + 0.24, H + 0.2), "matte", 0xc4b69c, "u")
    slab(far, (-0.1, y - 0.1, H + 0.2), (0.1, y + 0.1, H + 0.46), "lamp", 0xfff0d0, "u")
far.face([(-0.1, -O / 2, 0.08), (-0.1, O / 2, 0.08), (-0.1, O / 2, H - 0.1), (-0.1, -O / 2, H - 0.1)], "body", 0x9c9c9c, both=True)
drive(far)
save("buildings", "home_gate", close=gate(0), near=near(), far=far)
