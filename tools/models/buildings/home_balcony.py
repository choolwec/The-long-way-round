"""Balconies for flats, 3.4 m along y and 1.2 m deep, with the floor at z = 0 and the wall at x = 0. Three files: with a steel railing,
with a low wall in the colour the game gives it, and a line of washing to hang over either."""
from home_parts import *

L, D, RAIL = 3.4, 1.2, 1.02
CLOTHES = (0xc8584a, 0xe8e2d2, 0x3f7a9a, 0xe0b04a, 0x5a8a5a, 0xa85a8a, 0xd8d8e0, 0x4a5a88)
GARMENTS = ((0.42, 0.62), (0.34, 0.8), (0.55, 0.95), (0.3, 0.4))


def balcony(solid):
    m = Kit()
    h = L / 2
    b = 0.015
    bar(m, (0, -h, -0.16), (D, h, 0), "concrete", 0xc4bcad, b, "")
    if solid:
        for lo, hi in (((D - 0.1, -h, 0), (D, h, 0.82)), ((0, -h, 0), (D - 0.1, -h + 0.1, 0.82)), ((0, h - 0.1, 0), (D - 0.1, h, 0.82))):
            bar(m, lo, hi, "body", 0xf2f2f2, 0, "u")
        # Slots for the rain and a handrail.
        for y in (-1.1, 0, 1.1):
            m.face([(D + 0.003, y - 0.3, 0.34), (D + 0.003, y + 0.3, 0.34), (D + 0.003, y + 0.3, 0.52), (D + 0.003, y - 0.3, 0.52)], "body", 0x9a9a9a)
        rail = [(0, -h + 0.05, RAIL), (D - 0.05, -h + 0.05, RAIL), (D - 0.05, h - 0.05, RAIL), (0, h - 0.05, RAIL)]
        for a, c in zip(rail, rail[1:]):
            m.tube(a, c, 0.025, "metal", 0xd8dad8, sides=8, caps=False)
        for y in (-h + 0.05, -0.8, 0.8, h - 0.05):
            m.tube((D - 0.05, y, 0.8), (D - 0.05, y, RAIL), 0.016, "metal", 0xd8dad8, sides=6, caps=False)
    else:
        x = D - 0.05
        for z in (0.09, RAIL):
            r = 0.026 if z > 0.5 else 0.016
            for a, c in (((0, -h + 0.05, z), (x, -h + 0.05, z)), ((x, -h + 0.05, z), (x, h - 0.05, z)), ((x, h - 0.05, z), (0, h - 0.05, z))):
                m.tube(a, c, r, "body", 0xe8e8e8, sides=8, caps=False)
        for i in range(29):
            y = -h + 0.05 + (L - 0.1) * i / 28
            m.box((x, y, 0.55), (0.014, 0.014, 0.93), "body", 0xdadada)
        for s in (1, -1):
            for i in range(1, 9):
                m.box((x * i / 9, s * (h - 0.05), 0.55), (0.014, 0.014, 0.93), "body", 0xdadada)
    # Lived in: a chair, a plant and a bucket.
    if solid:
        pot(m, (0.62, -1.2, 0), 0.17, 0.3, blades=26, seed=5, tall=0.5)
        pot(m, (0.6, -0.72, 0), 0.13, 0.24, blades=20, seed=9, flower=0xd8584a, tall=0.45)
        m.box((D - 0.24, 0.9, 0.72), (0.16, 1.1, 0.16), "matte", 0x9a6a50, bevel=0.015, steps=1)
        for i in range(5):
            leaves(m, (D - 0.24, 0.5 + 0.2 * i, 0.8), (0.1, 0.12, 0.08), 9, i, long=0.2, wide=0.08)
            leaves(m, (D - 0.2, 0.5 + 0.2 * i, 0.9), (0.1, 0.12, 0.1), 5, i + 20, cols=(0xd84a5a, 0xe8a03a), long=0.08, wide=0.08, droop=0)
    else:
        pot(m, (0.85, 1.35, 0), 0.17, 0.3, blades=26, seed=7, tall=0.55)
        m.lathe([(0.11, 0), (0.15, 0.27), (0.16, 0.27), (0.12, 0.02), (0, 0.02)], "matte", 0x3f7ab0, at=(0.35, 1.3, 0), sides=12)
    k = Kit()
    for s in (1, -1):
        for q in (1, -1):
            k.tube((s * 0.2, q * 0.2, 0), (s * 0.17, q * 0.17, 0.43), 0.017, "matte", 0xe6e2d8, sides=6)
    k.box((0, 0, 0.44), (0.42, 0.42, 0.035), "matte", 0xe6e2d8, bevel=0.012, steps=1)
    k.box((-0.22, 0, 0.68), (0.035, 0.42, 0.42), "matte", 0xe6e2d8, turn=(0, -0.15, 0), bevel=0.012, steps=1)
    m.join(k, at=(0.5, 0.35, 0), turn=(0, 0, -0.7))
    m.occlude(0.5, 0.7, ground=False)
    # Rust and rain below the slab's edge.
    return m.paint(lambda p, n, c, k: mix(c, 0x7d7264, 0.5 * max(0, n3((p.x, p.y * 2, 0), 1.7) - 0.4)) if k == "concrete" else c)


def cloth(m, x, y, z, w, long, col, seed, over=0.0):
    """A garment or sheet hanging from height z, creased and moved a little by the air."""
    n = 6
    k = 3
    f = lambda a, t: (x + (0.035 * math.sin(a * 9 + seed) + 0.03 * math.sin(a * 4 + seed * 2)) * t + over * t, y + (a - 0.5) * w * (1 - 0.04 * t), z - long * t)
    for i in range(n):
        for j in range(k):
            a, b, t, u = i / n, (i + 1) / n, j / k, (j + 1) / k
            m.face([f(a, u), f(b, u), f(b, t), f(a, t)], "matte", shade(col, 1 - 0.14 * (i % 2)), both=True)


def washing():
    m = Kit()
    h = L / 2
    r = random.Random(11)
    x = D + 0.22
    for y in (-h + 0.35, h - 0.35):
        m.tube((D - 0.06, y, RAIL), (x + 0.03, y, RAIL + 0.03), 0.01, "metal", STEEL, sides=5)
    m.tube((x, -h + 0.2, RAIL + 0.02), (x, h - 0.2, RAIL + 0.02), 0.006, "matte", 0xd8d8d0, sides=4)
    y, i = -h + 0.45, 0
    while y < h - 0.35:
        w, long = GARMENTS[i % 4]
        cloth(m, x, y + w / 2 - 0.1, RAIL + 0.02, w, long, CLOTHES[(i * 3 + 1) % 8], i)
        if i % 4 == 0:
            # Sleeves.
            for s in (1, -1):
                m.face([(x, y + w / 2 - 0.1 + s * w / 2, RAIL), (x, y + w / 2 - 0.1 + s * (w / 2 + 0.16), RAIL - 0.16), (x, y + w / 2 - 0.1 + s * (w / 2 + 0.06), RAIL - 0.24), (x, y + w / 2 - 0.1 + s * w / 2, RAIL - 0.17)], "matte", shade(CLOTHES[(i * 3 + 1) % 8], 0.9), both=True)
        y += w + 0.07
        i += 1
    # A blanket over the rail itself.
    for s in (0.0, 0.06):
        cloth(m, D - 0.08 + s * 2, h - 0.55, RAIL + 0.035, 0.6, 0.55 if s else 0.45, 0x9a3f3a, 5)
    return m.occlude(0.3, 0.4, ground=False)


def near(solid):
    m = Kit()
    h, x = L / 2, D - 0.04
    slab(m, (0, -h, -0.16), (D, h, 0), "concrete", 0xc4bcad, "b")
    if solid:
        slab(m, (0, -h, 0), (D, h, 0.82), "body", 0xf2f2f2, "but")
        for q in ([(D - 0.1, h - 0.1, 0), (D - 0.1, -h + 0.1, 0), (D - 0.1, -h + 0.1, 0.82), (D - 0.1, h - 0.1, 0.82)], [(D, -h, 0.82), (D, h, 0.82), (D - 0.1, h - 0.1, 0.82), (D - 0.1, -h + 0.1, 0.82)]):
            m.face(q, "body", 0xc8c8c8)
        plate(m, D + 0.01, -0.35, 0.35, 0.34, 0.52, "body", 0x9a9a9a)
        plate(m, x, -h, h, RAIL - 0.04, RAIL + 0.03, "metal", 0xd8dad8, both=True)
    else:
        plate(m, x, -h, h, RAIL - 0.05, RAIL + 0.03, "body", 0xe8e8e8, both=True)
        for i in range(7):
            y = -h + 0.02 + (L - 0.1) * i / 6
            plate(m, x, y, y + 0.06, 0, RAIL, "body", 0xdadada, both=i % 3 == 0)
        for y in (-h, h):
            strip(m, (0, y, RAIL - 0.05), (x, y, RAIL - 0.05), (0, 0, 0.08), "body", 0xe8e8e8)
    return m.occlude(0.4, 0.7, ground=False)


def far(solid):
    m = Kit()
    h = L / 2
    slab(m, (0, -h, -0.16), (D, h, 0), "concrete", 0xb4ac9d, "blrt" if solid else "blr")
    if solid:
        return slab(m, (0, -h, 0), (D, h, 0.86), "body", 0xe2e2e2, "but")
    plate(m, D - 0.05, -h, h, 0.94, 1.03, "body", 0xc8c8c8, both=True)
    for i in range(4):
        y = -h + 0.02 + (L - 0.1) * i / 3
        plate(m, D - 0.05, y, y + 0.07, 0, 0.95, "body", 0xc8c8c8)
    return m


def plain_washing(picks, wide):
    """A few of the same garments, each a flat sheet."""
    m = Kit()
    for i in picks:
        w, long = GARMENTS[i % 4]
        y = -L / 2 + 0.45 + sum(GARMENTS[k % 4][0] + 0.07 for k in range(i)) + w / 2 - 0.1
        plate(m, D + 0.22, y - w * wide / 2, y + w * wide / 2, RAIL + 0.02 - long, RAIL + 0.02, "matte", CLOTHES[(i * 3 + 1) % 8], both=True)
    return m


save("buildings", "home_balcony", close=balcony(False), near=near(False), far=far(False))
save("buildings", "home_balcony_wall", close=balcony(True), near=near(True), far=far(True))
save("buildings", "home_washing", close=washing(), near=plain_washing((0, 2, 4, 5), 1.25), far=plain_washing((0, 2, 4), 1.5))
