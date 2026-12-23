"""Stall of household things: enamel basins, buckets, pots, brooms and mats. The awning takes the colour given by the game."""
from yard_common import *
from yard_stall import awning

TINTS = [0xc8452f, 0x2c6fb0, 0xe2b12e, 0x3f9a6a, 0xe9e6dc, 0xd0608a, 0x8a4fb0]


def basin(m, q, x, y, z, r, h, c, turn=(0, 0, 0), pile=1):
    n = (4, 6, 14)[q]
    for i in range(pile):
        col = TINTS[(c + i * 3) % 7]
        zz = z + i * h * 0.38
        prof = [(r * 0.62, 0), (r * 0.95, h * 0.92), (r, h), (r * 0.93, h), (r * 0.58, h * 0.1), (0, h * 0.08)] if q == 2 else [(r * 0.62, 0), (r, h), (r * 0.6, h * 0.15), (0, h * 0.15)]
        part = Kit().lathe(prof, "matte", col, at=(x, y, zz), turn=turn, sides=n)
        m.join(part)


def bucket(m, q, x, y, z, c):
    n = (4, 5, 12)[q]
    m.lathe([(0.11, 0), (0.15, 0.28), (0.158, 0.29), (0.15, 0.3), (0.14, 0.29), (0.1, 0.02), (0, 0.02)] if q == 2 else [(0.11, 0), (0.155, 0.3), (0.1, 0.04), (0, 0.04)], "matte", TINTS[c % 7], at=(x, y, z), sides=n)
    if q == 2:
        m.sweep([(x, y + 0.15, z + 0.27), (x + 0.1, y + 0.12, z + 0.24), (x + 0.16, y, z + 0.22), (x + 0.1, y - 0.12, z + 0.24), (x, y - 0.15, z + 0.27)], 0.005, "metal", STEEL, sides=4)


def pot(m, q, x, y, z, r):
    n = (4, 6, 14)[q]
    m.lathe([(r * 0.8, 0), (r, r * 0.2), (r, r * 1.05), (r * 1.06, r * 1.1), (r * 0.95, r * 1.13), (r * 0.5, r * 1.3), (0.02, r * 1.36), (0.03, r * 1.5), (0, r * 1.52)] if q == 2 else [(r * 0.8, 0), (r, r * 1.1), (0, r * 1.4)], "metal", 0xc2c5c6, at=(x, y, z), sides=n)
    if q == 2:
        for s in (1, -1):
            m.sweep([(x, y + s * r * 0.98, z + r * 0.8), (x, y + s * r * 1.25, z + r * 0.85), (x, y + s * r * 1.25, z + r * 0.95), (x, y + s * r * 0.98, z + r * 1.0)], 0.008, "metal", STEEL, sides=5)


def build(q):
    m = Kit()
    awning(m, q)
    if q == 0:
        m.box((0.7, 0, 0.3), (1.1, 2.7, 0.6), "matte", 0x8a6c48)
        m.face([(1.2, -1.4, 0.03), (2.05, -1.4, 0.03), (2.05, 1.4, 0.03), (1.2, 1.4, 0.03)], "matte", 0x9a7f6a)
        for i in range(5):
            y = (i - 2) * 0.56
            for x in (0.95, 0.45):
                m.face([(x - 0.24, y, 0.7), (x, y - 0.24, 0.7), (x + 0.24, y, 0.7), (x, y + 0.24, 0.7)], "matte", TINTS[(i * 2 + int(x * 3)) % 7])
        return m
    # A low shelf and a high one.
    for x, z, d in ((0.95, 0.4, 0.6), (0.3, 0.85, 0.55)):
        m.box((x, 0, z), (d, 2.8, 0.04), "matte", 0x8a6c48)
        for y in (-1.3, 0, 1.3) if q == 2 else (-1.3, 1.3):
            m.box((x, y, z / 2), (d * 0.9, 0.05, z), "matte", 0x7d6142)
    for i in range(5):
        basin(m, q, 0.96, (i - 2) * 0.56, 0.42, 0.25, 0.13, i, pile=1 + i % 3 if q == 2 else 1 + i % 2)
    for i in range(6):
        y = (i - 2.5) * 0.46
        if i % 2:
            pot(m, q, 0.3, y, 0.87, 0.15 + 0.03 * (i % 3))
        else:
            bucket(m, q, 0.3, y, 0.87, i + 2)
    # On the ground in front: more basins, a row of buckets and rolled mats.
    if q:
        disc(m, (1.6, 0, 0.012), 0.5, 1.5, "matte", 0x9a8a5a, 4)
    for i, (x, y) in enumerate(((1.55, 1.2), (1.6, 0.62), (1.55, 0.1))):
        basin(m, q, x, y, 0.015, 0.27 + 0.02 * i, 0.14, i + 4, pile=1 + (i == 1))
    for i in range(3):
        bucket(m, q, 1.55 + 0.1 * (i % 2), -0.45 - i * 0.36, 0.015, i * 2 + 1)
    for i in range(4):
        x, y = -0.95 + 0.09 * (i % 2), 0.7 + 0.2 * i
        m.tube((x, y, 0), (x - 0.12, y, 1.25 - 0.1 * (i % 2)), 0.075, "matte", (0xcdb27a, 0xb8653a, 0xcdb27a, 0x5f8a5a)[i], sides=12 if q == 2 else 5)
    # Brooms: a stick and a fan of grass.
    for i in range(5 if q == 2 else 3):
        y = -1.45 + 0.17 * i
        m.tube((-1.0, y, 0.0), (-1.18, y + 0.02, 1.15), 0.012 if q == 2 else 0.02, "matte", 0x9a7a4a, sides=5 if q == 2 else 3, caps=False)
        m.tube((-1.18, y + 0.02, 1.1), (-1.26, y + 0.03, 1.62), 0.02, "matte", 0xc9a860, sides=8 if q == 2 else 3, r2=0.085)
    # Things that hang from the front of the frame.
    for i in range(4 if q == 2 else 2):
        y = (i - 1.5) * 0.85 if q == 2 else (i - 0.5) * 2
        basin(m, q, 0.93, y, 1.62, 0.19, 0.1, i + 1, turn=(0, 1.45, 0))
        if q == 2:
            m.tube((0.95, y, 1.8), (0.95, y, 2.08), 0.004, "matte", 0xd8d2c4, sides=3, caps=False)
    return m


finish("yard_stall_pots", build, shadow=0.5, foot=0.2, dust=0.3, patch=0.05)
