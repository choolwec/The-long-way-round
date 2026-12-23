"""Veranda along the front of a house: a polished red floor, columns, a parapet of pierced blocks and a roof of ribbed sheet.
Ten metres long, to be stretched a little. The back is open to the wall at x = 0."""
from home_parts import *

L, D, HIGH, LOW = 10.0, 2.1, 3.05, 2.5
POSTS = (-4.85, -2.45, -0.95, 0.95, 2.45, 4.85)


def chair(m, at, turn, col):
    k = Kit()
    b = 0.012
    for s in (1, -1):
        k.box((0.0, s * 0.27, 0.42), (0.56, 0.055, 0.05), "matte", TIMBER, bevel=b, steps=1)
        for x in (-0.24, 0.24):
            k.box((x, s * 0.27, 0.2), (0.05, 0.05, 0.42), "matte", TIMBER)
    k.box((0.02, 0, 0.32), (0.52, 0.48, 0.12), "matte", col, bevel=b * 2.5, steps=1)
    k.box((-0.27, 0, 0.6), (0.12, 0.48, 0.52), "matte", col, turn=(0, -0.22, 0), bevel=b * 2.5, steps=1)
    return m.join(k, at=at, turn=(0, 0, turn))


def veranda():
    m = Kit()
    b = 0.02
    h = L / 2
    bar(m, (-0.02, -h, -0.6), (D, h, 0.16), "matte", REDFLOOR, b, "bu")
    slab(m, (0, -h - 0.03, -0.6), (D + 0.03, h + 0.03, 0.08), "concrete", 0xa39786, "bu")
    bar(m, (D, -0.8, -0.6), (D + 0.34, 0.8, 0.07), "matte", shade(REDFLOOR, 1.12), b, "bu")
    x = D - 0.18
    for y in POSTS:
        m.lathe([(0.15, 0), (0.15, 0.09), (0.115, 0.13), (0.1, HIGH * 0.72), (0.13, HIGH * 0.72 + 0.05), (0.13, HIGH * 0.72 + 0.11)], "matte", WHITE, at=(x, y, 0.1), sides=12)
    bar(m, (x - 0.08, -h, LOW - 0.12), (x + 0.08, h, LOW + 0.06), "matte", WHITE, 0, "")
    # Parapet of pierced blocks between the outer columns.
    for a, c in ((POSTS[0], POSTS[1]), (POSTS[4], POSTS[5]), (POSTS[1], POSTS[2]), (POSTS[3], POSTS[4])):
        a, c = a + 0.1, c - 0.1
        bar(m, (x - 0.07, a, 0.1), (x + 0.07, c, 0.22), "matte", 0xd9cbb0, 0, "u")
        bar(m, (x - 0.1, a, 0.76), (x + 0.1, c, 0.84), "concrete", CONCRETE, b * 0.6, "")
        n = max(1, round((c - a) / 0.27))
        s = (c - a) / n
        for i in range(n + 1):
            m.box((x, a + s * i, 0.49), (0.1, 0.035, 0.54), "matte", 0xd9cbb0)
        slab(m, (x - 0.05, a, 0.475), (x + 0.05, c, 0.505), "matte", 0xd9cbb0, "lr")
        for i in range(n):
            for z in (0.35, 0.63):
                m.box((x, a + s * (i + 0.5), z), (0.07, 0.028, 0.32), "matte", 0xcbbb9c, turn=((0.72 if (i + (z > 0.5)) % 2 else -0.72), 0, 0))
    # Roof of ribbed sheet with a fascia.
    ribbed(m, 0, D + 0.3, -h - 0.25, h + 0.25, HIGH, LOW + 0.08, 48, "body", 0xf2f2f2, 0.018, vary=0.05)
    bar(m, (D + 0.24, -h - 0.25, LOW - 0.02), (D + 0.28, h + 0.25, LOW + 0.07), "matte", WHITE, 0, "")
    for i in range(9):
        y = -h + 0.1 + (L - 0.2) * i / 8
        m.box((D / 2 + 0.1, y, (HIGH + LOW) / 2 - 0.03), (D + 0.32, 0.05, 0.09), "matte", 0xcdbf9f, turn=(0, 0.23, 0))
    # Lived in: two chairs and a low table, plants, and a light under the roof.
    chair(m, (0.75, -3.9, 0.16), 0.35, 0x3f6d78)
    chair(m, (0.75, -2.7, 0.16), -0.3, 0x3f6d78)
    m.box((0.85, -3.3, 0.4), (0.4, 0.45, 0.04), "matte", 0x9a6c42, bevel=b * 0.5, steps=1)
    m.box((0.85, -3.3, 0.24), (0.08, 0.08, 0.3), "matte", 0x9a6c42)
    pots = [(1.5, 1.25, 5, None), (1.45, -1.25, 6, 0xd8456a), (0.4, 4.5, 7, 0xe8a52f), (0.45, 3.9, 8, None)]
    for px, py, seed, fl in pots:
        pot(m, (px, py, 0.16), 0.19, 0.33, sides=12, blades=26, seed=seed, flower=fl, tall=0.45)
    m.lathe([(0, 0.0), (0.09, 0.02), (0.1, 0.1), (0, 0.11)], "lamp", 0xffe0b0, at=(1.0, 0, HIGH - 0.42), sides=10)
    m.occlude(0.6, 1.4)
    return weather(m, 0.4, 0.45, 0.08)


def near():
    m = Kit()
    h, x = L / 2, D - 0.18
    slab(m, (0, -h, -0.6), (D, h, 0.16), "matte", REDFLOOR, "bu")
    slab(m, (D, -0.8, -0.3), (D + 0.34, 0.8, 0.07), "matte", shade(REDFLOOR, 1.12), "bulr")
    for y in POSTS:
        slab(m, (x - 0.1, y - 0.1, 0.16), (x + 0.1, y + 0.1, LOW), "matte", WHITE, "but")
    plate(m, x + 0.08, -h, h, LOW - 0.12, LOW + 0.06, "matte", WHITE)
    for a, c in ((POSTS[0], POSTS[2]), (POSTS[3], POSTS[5])):
        slab(m, (x - 0.09, a, 0.16), (x + 0.09, c, 0.84), "matte", 0xc6b799, "lru")
        for i in range(3):
            y0, y1 = a + (c - a) * (i + 0.12) / 3, a + (c - a) * (i + 0.88) / 3
            plate(m, x + 0.095, y0, y1, 0.32, 0.68, "matte", 0x978a70)
    e = h + 0.25
    n = 5
    for i in range(n):
        y0, y1 = -e + 2 * e * i / n, -e + 2 * e * (i + 1) / n
        m.face([(0, y0, HIGH), (D + 0.3, y0, LOW + 0.08), (D + 0.3, y1, LOW + 0.08), (0, y1, HIGH)], "body", 0xe8e8e8 if i % 2 else 0xf4f4f4)
    m.face([(0, -h, HIGH - 0.05), (D + 0.28, -h, LOW + 0.02), (D + 0.28, h, LOW + 0.02), (0, h, HIGH - 0.05)][::-1], "matte", 0x8f8470)
    plate(m, D + 0.3, -e, e, LOW - 0.02, LOW + 0.1, "matte", WHITE)
    for y in (-3.9, -2.7):
        slab(m, (0.45, y - 0.28, 0.16), (1.0, y + 0.28, 0.58), "matte", 0x3f6d78, "ub")
        plate(m, 0.5, y - 0.28, y + 0.28, 0.5, 1.0, "matte", 0x35606a)
    m.face([(0.85, -0.15, HIGH - 0.38), (0.85, 0.15, HIGH - 0.38), (1.15, 0.15, HIGH - 0.42), (1.15, -0.15, HIGH - 0.42)], "lamp", 0xffe0b0)
    return weather(m.occlude(0.5, 1.4), 0.4, 0.45, 0.08)


def far():
    m = Kit()
    h = L / 2
    slab(m, (0, -h, -0.6), (D, h, 0.16), "matte", REDFLOOR, "bulr")
    slab(m, (D - 0.25, -h, 0.1), (D - 0.12, -1, 0.84), "matte", 0xb3a58b, "bulr")
    slab(m, (D - 0.25, 1, 0.1), (D - 0.12, h, 0.84), "matte", 0xb3a58b, "bulr")
    for y in POSTS:
        plate(m, D - 0.1, y - 0.12, y + 0.12, 0.84, LOW, "matte", 0xd0cabc)
    q = [(0, -h - 0.25, HIGH), (D + 0.3, -h - 0.25, LOW + 0.08), (D + 0.3, h + 0.25, LOW + 0.08), (0, h + 0.25, HIGH)]
    m.face(q, "body", 0xe6e6e6)
    m.face(q[::-1], "matte", 0x5c5346)
    return plate(m, D + 0.3, -h - 0.25, h + 0.25, LOW - 0.02, LOW + 0.08, "matte", WHITE)


save("buildings", "home_veranda", close=veranda(), near=near(), far=far())
