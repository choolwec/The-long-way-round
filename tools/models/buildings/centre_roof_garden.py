"""A garden on a roof, 9 m along y and 6 m deep: boards, planters, a pergola, benches and a table under an umbrella."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


WOOD, WALL, GREENS = 0x8f6a48, 0xb9b0a2, (0x4d5a35, 0x59653a, 0x415133, 0x666a40)


def planter(m, x, y, w, l, h, fine, seed, tall=0.5):
    m.box((x, y, h / 2), (w, l, h), "concrete", WALL, bevel=0.03 if fine else 0)
    m.box((x, y, h + 0.005), (w - 0.16, l - 0.16, 0.03), "dirt", 0x5c4632)
    along = l > w
    n = max(1, int(max(w, l) / (1.0 if fine else 1.45)))
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        r = 0.5 * min(w, l) * (0.85 + 0.3 * ((seed + i * 0.618) % 1))
        z = tall * (0.7 + 0.6 * ((seed + i * 0.38) % 1))
        bush(m, (x + (0 if along else t * w), y + (t * l if along else 0), h + z * 0.55), (r, max(r, 0.55 * max(w, l) / n), z), seed * 7 + i, 4 if fine else 3, 7 if fine else 5, col=GREENS[(seed + i) % 4])
    if fine:
        for i in range(n + 3):
            u, v = (seed * 0.3 + i * 0.618) % 1 - 0.5, (i * 0.382) % 1 - 0.5
            bush(m, (x + u * (w - 0.2), y + v * (l - 0.2), h + tall * (0.55 + 0.7 * ((i * 0.77) % 1))), (0.09, 0.09, 0.09), i, 3, 4, col=(0xb0405a, 0xd9a03a, 0xe0d8d0)[(seed + i // 3) % 3])


def build(fine):
    m = Kit()
    b = 0.02 if fine else 0
    # Lawn at one end, boards at the other.
    m.box((0, 2.35, 0.09), (5.6, 4.1, 0.18), "concrete", WALL, bevel=b)
    m.box((0, 2.35, 0.19), (5.36, 3.86, 0.03), "roof", 0x58653a)
    n = 18 if fine else 6
    for i in range(n):
        x = -2.8 + (i + 0.5) * 5.6 / n
        m.box((x, -2.05, 0.09), (5.6 / n - 0.025, 4.6, 0.12), "matte", shade(WOOD, 0.88 + 0.24 * ((i * 0.618) % 1)))
    for x, y in ((-1.5, 1.2), (-0.7, 1.75), (0.1, 2.2), (0.9, 2.7)):
        m.box((x, y, 0.215), (0.62, 0.55, 0.03), "concrete", 0xc3bcae, turn=(0, 0, 0.5), bevel=0.01 if fine else 0)
    planter(m, 2.75, -1.2, 0.7, 6.2, 0.55, fine, 1)
    planter(m, -2.75, 2.6, 0.7, 3.4, 0.55, fine, 2)
    planter(m, 0.3, 4.2, 4.6, 0.7, 0.55, fine, 3, 0.6)
    # A small tree in the grass.
    m.sweep([(1.35, 2.9, 0.2), (1.38, 2.88, 1.0), (1.28, 2.95, 1.8)], [0.09, 0.07, 0.05], "bark", 0x6d5a48, sides=6 if fine else 4)
    for i, (x, y, z, r) in enumerate(((1.3, 2.9, 2.45, 0.95), (1.85, 3.2, 2.15, 0.62), (0.85, 2.5, 2.2, 0.66))):
        bush(m, (x, y, z), (r, r, r * 0.72), 11 + i, 6 if fine else 3, 9 if fine else 6, col=0x4c5a32)
    # Pergola over the boards.
    for x in (-2.3, 0.1):
        for y in (-4.0, -0.4):
            m.box((x, y, 1.35), (0.13, 0.13, 2.5), "matte", 0x7a5a3e)
        m.box((x, -2.2, 2.62), (0.09, 4.4, 0.2), "matte", 0x7a5a3e)
    k = 13 if fine else 6
    for i in range(k):
        m.box((-1.1, -4.25 + i * 4.1 / (k - 1), 2.78), (3.1, 0.06, 0.13), "matte", 0x8a684a)
    if fine:
        for i in range(12):
            bush(m, (-2.2 + 2.3 * ((i * 0.618) % 1), -4.0 + 1.6 * ((i * 0.382) % 1), 2.86), (0.4, 0.34, 0.14), i, 3, 6, col=0x4a5830)
    else:
        bush(m, (-1.1, -3.3, 2.86), (1.0, 0.8, 0.16), 3, 3, 6, col=0x4a5830)
    # Two benches and a low table in the shade.
    for x, back in ((-2.0, -1), (-0.2, 1)):
        m.box((x, -2.2, 0.5), (0.55, 2.2, 0.09), "matte", 0xa07a52, bevel=b)
        m.box((x + back * 0.3, -2.2, 0.8), (0.07, 2.2, 0.45), "matte", 0xa07a52, bevel=b, turn=(0, back * 0.15, 0))
        for y in (-3.1, -1.3):
            m.box((x, y, 0.3), (0.5, 0.07, 0.34), "metal", DARK)
        if fine:
            for i in range(3):
                m.box((x, -2.9 + i * 0.7, 0.58), (0.5, 0.62, 0.1), "matte", (0xc9b68e, 0x4f7a80, 0xc9b68e)[i], bevel=0.03)
    m.box((-1.1, -2.2, 0.46), (0.6, 1.2, 0.05), "matte", 0x7d5c40, bevel=b)
    m.box((-1.1, -2.2, 0.3), (0.1, 0.8, 0.3), "metal", DARK)
    # Table with an umbrella at the sunny end.
    k = 12 if fine else 7
    m.tube((1.5, -3.2, 0.15), (1.5, -3.2, 2.55), 0.03, "metal", 0xc8c4b8, sides=6 if fine else 3, caps=False)
    m.lathe([(1.35, 2.15), (0.7, 2.42), (0, 2.6)], "matte", 0xd8cdb4, at=(1.5, -3.2, 0), sides=8)
    m.lathe([(0, 2.52), (0.7, 2.36), (1.34, 2.12), (1.35, 2.15)][::1], "matte", 0xa79d86, at=(1.5, -3.2, 0), sides=8)
    m.lathe([(0.42, 0.82), (0.42, 0.86), (0, 0.86)], "matte", 0xd8d4ca, at=(1.5, -3.2, 0), sides=k)
    for i in range(3):
        a = i / 3 * math.tau + 0.4
        m.box((1.5 + 0.72 * math.cos(a), -3.2 + 0.72 * math.sin(a), 0.55), (0.4, 0.4, 0.06), "matte", 0x4f7a80, turn=(0, 0, a), bevel=b)
        m.box((1.5 + 0.9 * math.cos(a), -3.2 + 0.9 * math.sin(a), 0.8), (0.05, 0.4, 0.45), "matte", 0x4f7a80, turn=(0, 0, a), bevel=b)
    # Lamps strung along the pergola.
    m.occlude(reach=1.4, strength=0.55)
    for i in range(7 if fine else 4):
        y = -4.0 + i * 3.6 / (6 if fine else 3)
        for x in (-2.38, 0.18):
            m.lathe([(0, 2.42 - 0.07), (0.05, 2.42), (0, 2.49)], "lamp", 0xffd890, at=(x, y, 0), sides=5 if fine else 3)
    return m


def middle():
    m = Kit()
    slab(m, (-2.8, 2.8), (0.3, 4.4), (0, 0.2), "roof", 0x58653a, "b")
    for i in range(5):
        x = -2.8 + i * 1.12
        slab(m, (x, x + 1.1), (-4.35, 0.25), (0, 0.15), "matte", shade(WOOD, 0.88 + 0.24 * ((i * 0.618) % 1)), "bfkl")
    for x, y in ((-1.5, 1.2), (-0.7, 1.75), (0.1, 2.2), (0.9, 2.7)):
        m.face([(x - 0.35, y - 0.25, 0.22), (x + 0.3, y - 0.35, 0.22), (x + 0.35, y + 0.25, 0.22), (x - 0.3, y + 0.35, 0.22)], "concrete", 0xc3bcae)
    for x0, x1, y0, y1, n, seed in ((2.4, 3.1, -4.3, 1.9, 5, 1), (-3.1, -2.4, 0.9, 4.3, 3, 2), (-2.0, 2.6, 3.85, 4.55, 4, 3)):
        slab(m, (x0, x1), (y0, y1), (0, 0.55), "concrete", WALL, "b", {"t": 0x5c4632})
        for i in range(n):
            t = (i + 0.5) / n
            tall = y1 - y0 > 1
            c = ((x0 + x1) / 2 if tall else x0 + (x1 - x0) * t, y0 + (y1 - y0) * t if tall else (y0 + y1) / 2, 0.8)
            r = 0.5 * max(x1 - x0, y1 - y0) / n
            bush(m, c, (0.36 if tall else r, r if tall else 0.36, 0.34 + 0.2 * ((seed + i * 0.38) % 1)), seed * 7 + i, 3, 5, col=GREENS[(seed + i) % 4])
    m.tube((1.35, 2.9, 0.2), (1.28, 2.95, 1.9), 0.08, "bark", 0x6d5a48, sides=4, caps=False)
    for i, (x, y, z, r) in enumerate(((1.3, 2.9, 2.45, 0.95), (1.85, 3.2, 2.15, 0.62), (0.85, 2.5, 2.2, 0.66))):
        bush(m, (x, y, z), (r, r, r * 0.72), 11 + i, 3, 6, col=0x4c5a32)
    for x in (-2.3, 0.1):
        for y in (-4.0, -0.4):
            m.tube((x, y, 0.1), (x, y, 2.6), 0.09, "matte", 0x7a5a3e, sides=4, caps=False)
        slab(m, (x - 0.05, x + 0.05), (-4.4, 0.0), (2.52, 2.72), "matte", 0x7a5a3e, "bt")
    for i in range(6):
        y = -4.25 + i * 0.82
        slab(m, (-2.65, 0.45), (y - 0.04, y + 0.04), (2.71, 2.84), "matte", 0x8a684a, "bfk")
    bush(m, (-1.1, -3.3, 2.86), (1.0, 0.8, 0.16), 3, 3, 6, col=0x4a5830)
    for x, back in ((-2.0, -1), (-0.2, 1)):
        slab(m, (x - 0.28, x + 0.28), (-3.3, -1.1), (0.45, 0.56), "matte", 0xa07a52, "b")
        slab(m, (x + back * 0.3 - 0.04, x + back * 0.3 + 0.04), (-3.3, -1.1), (0.55, 1.0), "matte", 0xa07a52, "b")
    slab(m, (-1.4, -0.8), (-2.8, -1.6), (0.42, 0.49), "matte", 0x7d5c40, "b")
    m.tube((1.5, -3.2, 0.15), (1.5, -3.2, 2.5), 0.035, "metal", 0xc8c4b8, sides=3, caps=False)
    m.lathe([(1.35, 2.15), (0, 2.6)], "matte", 0xd8cdb4, at=(1.5, -3.2, 0), sides=8)
    m.lathe([(0, 2.52), (1.35, 2.14)], "matte", 0xa79d86, at=(1.5, -3.2, 0), sides=8)
    disc(m, (1.5, -3.2, 0.86), 0.44, "matte", 0xd8d4ca, 7)
    for i in range(3):
        a = i / 3 * math.tau + 0.4
        m.box((1.5 + 0.75 * math.cos(a), -3.2 + 0.75 * math.sin(a), 0.6), (0.42, 0.42, 0.1), "matte", 0x4f7a80, turn=(0, 0, a))
    m.occlude(reach=1.4, strength=0.55)
    for i in range(3):
        for x in (-2.38, 0.18):
            m.lathe([(0, 2.33), (0.07, 2.42), (0, 2.5)], "lamp", 0xffd890, at=(x, -4.0 + i * 1.8, 0), sides=3)
    return m


far = Kit()
slab(far, (-2.8, 2.8), (0.3, 4.4), (0, 0.2), "roof", 0x586538, "b")
slab(far, (-2.8, 2.8), (-4.35, 0.25), (0, 0.15), "matte", 0x8a6646, "bl")
slab(far, (2.4, 3.1), (-4.3, 1.9), (0, 0.95), "roof", 0x8a8a6a, "b", {"t": 0x4c5a32})
slab(far, (-3.1, -2.4), (0.9, 4.3), (0, 0.95), "roof", 0x8a8a6a, "b", {"t": 0x4c5a32})
slab(far, (-2.0, 2.6), (3.85, 4.55), (0, 1.0), "roof", 0x8a8a6a, "b", {"t": 0x556238})
for i in range(3):
    slab(far, (-2.65, 0.45), (-4.3 + i * 1.5, -3.6 + i * 1.5), (2.62, 2.8), "matte", 0x7a5a3e, "bfk")
for x in (-2.3, 0.1):
    slab(far, (x - 0.07, x + 0.07), (-4.4, 0), (2.5, 2.7), "matte", 0x6d5038, "btlr")
for x, y in ((-2.3, -4), (0.1, -4), (0.1, -0.4)):
    far.tube((x, y, 0.1), (x, y, 2.6), 0.1, "matte", 0x7a5a3e, sides=3, caps=False)
bush(far, (1.35, 2.9, 2.3), (1.1, 1.1, 0.8), 11, 3, 5, col=0x4c5a32)
far.lathe([(1.35, 2.15), (0, 2.6)], "matte", 0xd8cdb4, at=(1.5, -3.2, 0), sides=5)
save("buildings", "centre_roof_garden", close=build(True), near=middle(), far=far)
