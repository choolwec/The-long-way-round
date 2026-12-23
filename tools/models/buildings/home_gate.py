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


def gate():
    m = Kit()
    b = 0.015
    for s in (1, -1):
        y = s * (O / 2 + 0.24)
        bar(m, (-0.24, y - 0.24, -0.7), (0.24, y + 0.24, H + 0.12), "matte", 0xd2c4aa, b, "u")
        bar(m, (-0.27, y - 0.27, -0.7), (0.27, y + 0.27, 0.22), "matte", 0x8a7a68, b, "u")
        m.box((0, y, H + 0.17), (0.62, 0.62, 0.1), "concrete", CONCRETE, bevel=b, steps=1)
        m.lathe([(0.05, 0), (0.05, 0.05), (0.07, 0.06)], "matte", IRON, at=(0, y, H + 0.22), sides=12)
        m.lathe([(0.06, 0.05), (0.12, 0.1), (0.135, 0.18), (0.11, 0.27), (0, 0.31)], "lamp", 0xfff0d0, at=(0, y, H + 0.22), sides=12)
    # Leaf: a frame, a sheet below and spears above.
    x, w = -0.1, O / 2
    fr = 0.06
    for z in (0.12, 0.8, H - 0.24):
        m.box((x, 0, z), (0.05, O, fr), "body", 0xe8e8e8, bevel=b * 0.4, steps=1)
    for y in (-w + 0.04, 0, w - 0.04):
        m.box((x, y, H / 2 - 0.05), (0.05, fr, H - 0.38), "body", 0xe8e8e8)
    slab(m, (x - 0.008, -w, 0.14), (x + 0.008, w, 0.78), "body", 0xbdbdbd, "utlr")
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
    # The drive between the pillars.
    drive(m)
    return weather(m.occlude(0.5, 0.7), 0.55, 0.6, 0.07)


def plain(m):
    """The drive and the pillars' shafts, from further away."""
    w = O / 2
    for (x0, z0), (x1, z1) in (((-0.6, 0.03), (0.35, 0.03)), ((0.35, 0.03), (1.35, -0.3))):
        m.face([(x0, -w, z0), (x1, -w, z1), (x1, w, z1), (x0, w, z0)], "concrete", 0x9d9180)
    for s in (1, -1):
        y = s * (w + 0.24)
        slab(m, (-0.24, y - 0.24, -0.7), (0.24, y + 0.24, H + 0.12), "matte", 0xd2c4aa, "u")
    return m


def near():
    m = plain(Kit())
    x, w = -0.1, O / 2
    for s in (1, -1):
        y = s * (w + 0.24)
        slab(m, (-0.31, y - 0.31, H + 0.12), (0.31, y + 0.31, H + 0.22), "concrete", CONCRETE, "ulr")
        m.lathe([(0.15, 0), (0, 0.3)], "lamp", 0xfff0d0, at=(0, y, H + 0.22), sides=4)
    plate(m, x, -w, w, 0.1, 0.8, "body", 0xb8b8b8, both=True)
    plate(m, x, -w, w, H - 0.24, H - 0.14, "body", 0xe8e8e8, both=True)
    for i in range(5):
        y = -w + 0.05 + (O - 0.1) * i / 4
        plate(m, x, y - 0.035, y + 0.035, 0.8, H, "body", 0xe0e0e0, both=i % 4 == 0)
    return weather(m.occlude(0.45, 0.7), 0.55, 0.6, 0.07)


def far():
    m = plain(Kit())
    for s in (1, -1):
        m.lathe([(0.15, 0), (0, 0.32)], "lamp", 0xfff0d0, at=(0, s * (O / 2 + 0.24), H + 0.14), sides=3)
    return plate(m, -0.1, -O / 2, O / 2, 0.08, H - 0.1, "body", 0x9c9c9c, both=True)


save("buildings", "home_gate", close=gate(), near=near(), far=far())
