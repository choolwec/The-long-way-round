"""Goods outside a shop for the house: stacked basins and buckets, brooms in a drum, a rail of dresses. The wall is at x = 0; 2.6 m along y."""
from home_parts import *

BRIGHT = (0xc0453a, 0x3a7ab0, 0x4a9a62, 0xe0b03a, 0xb8528a, 0xe07a3a, 0x6a5aa8)


def dress(m, at, col, trim, lod, long):
    """A garment on a hanger, seen from the side: it hangs in the x-z plane."""
    x, y, z = at
    w = 0.21
    pts = [(-0.07, 0), (-w, -0.05), (-w - 0.09, -0.24), (-w + 0.02, -0.27), (-w * 0.72, -long * 0.42), (-w * 1.25, -long), (w * 1.25, -long), (w * 0.72, -long * 0.42), (w - 0.02, -0.27), (w + 0.09, -0.24), (w, -0.05), (0.07, 0), (0.0, -0.06)]
    p = [(x + a, y, z + b) for a, b in pts]
    m.face(p, "matte", col, both=True)
    if lod == 0:
        for s in (0.004, -0.004):
            for q in (0.55, 0.78):
                ww = w * (0.8 + 0.45 * (q - 0.42) / 0.58)
                m.face([(x - ww, y + s, z - long * q), (x + ww, y + s, z - long * q), (x + ww, y + s, z - long * q + 0.05), (x - ww, y + s, z - long * q + 0.05)][:: -1 if s > 0 else 1], "matte", trim)
        m.sweep([(x - 0.17, y, z - 0.03), (x, y, z + 0.03), (x, y, z + 0.09)], 0.006, "metal", STEEL, sides=4)


def near():
    m = Kit()
    for j, (y, r, hh) in enumerate(((-1.05, 0.27, 0.62), (-0.55, 0.21, 0.72))):
        for i in range(3):
            m.lathe([(r * 0.8, hh * i / 3), (r, hh * (i + 1) / 3)] + ([(r * 0.6, hh * 0.93)] if i == 2 else []), "matte", BRIGHT[(i * 2 + j * 3) % 7], at=(0.42, y, 0), sides=6)
        m.face([(0.42 + r * 0.6 * math.cos(a), y + r * 0.6 * math.sin(a), hh * 0.93) for a in [k * math.tau / 6 for k in range(6)]], "matte", 0x6a4a5a)
    m.lathe([(0.17, 0), (0.17, 0.5), (0, 0.45)], "matte", 0x4f7a88, at=(0.35, 0.0, 0), sides=5)
    for i in range(3):
        a = i * 2.1
        m.tube((0.35, 0, 0.3), (0.3 + 0.17 * math.cos(a), 0.2 * math.sin(a), 1.35), 0.02, "matte", 0xc09a68, sides=3, caps=False)
        m.lathe([(0.03, 0), (0.09, 0.3), (0, 0.31)], "matte", (0xb99a58, 0xc8a868, BRIGHT[1])[i], at=(0.3 + 0.17 * math.cos(a), 0.2 * math.sin(a), 1.35), sides=4)
    y0, y1, z = 0.42, 1.4, 1.62
    plate(m, 0.42, y0, y1, z - 0.02, z + 0.02, "metal", STEEL, both=True)
    for y in (y0, y1):
        plate(m, 0.42, y - 0.02, y + 0.02, 0, z, "metal", STEEL, both=True)
    for i, c in enumerate((0xc0453a, 0x2f7a8a, 0xe0a03a, 0x6a4a98)):
        y, w, long = y0 + 0.12 + 0.25 * i, 0.22, (1.0, 0.88, 1.1, 0.95)[i]
        m.face([(0.42 + a, y + b, z - 0.05 + e) for a, b, e in ((-w * 1.2, 0.05, -long), (w * 1.2, 0.05, -long), (w * 0.7, 0, -long * 0.42), (w * 1.3, 0, -0.18), (0.05, 0, 0), (-0.05, 0, 0), (-w * 1.3, 0, -0.18), (-w * 0.7, 0, -long * 0.42))], "matte", c, both=True)
    return weather(m.occlude(0.4, 0.5), 0.3, 0.3, 0.05)


def goods(lod):
    m = Kit()
    n = 16 if lod == 0 else 6
    # Basins in a leaning stack, and buckets inside each other.
    for j, (y, k, r) in enumerate(((-1.05, 6, 0.26), (-0.55, 5, 0.2))):
        for i in range(k if lod == 0 else 3):
            q = i if lod == 0 else i * (k - 1) / 2
            c = BRIGHT[(i * 2 + j * 3) % 7]
            z = q * (0.075 if j == 0 else 0.1)
            if lod == 0:
                prof = [(0, 0.0), (r * 0.68, 0), (r, 0.17 + j * 0.12), (r + 0.02, 0.17 + j * 0.12), (r + 0.02, 0.185 + j * 0.12), (r - 0.015, 0.18 + j * 0.12), (r * 0.66, 0.02), (0, 0.02)]
            else:
                prof = [(r * 0.7, 0), (r + 0.02, 0.18 + j * 0.12), (0, 0.06)]
            m.lathe(prof, "matte", c, at=(0.42 + 0.01 * q, y + 0.006 * q * (-1) ** i, z), sides=n)
    # Brooms and rakes in a drum.
    m.lathe([(0.17, 0), (0.17, 0.5), (0.15, 0.5), (0.14, 0.1), (0, 0.1)] if lod == 0 else [(0.17, 0), (0.17, 0.5), (0, 0.4)], "matte", 0x4f7a88, at=(0.35, 0.0, 0), sides=n)
    r = random.Random(2)
    for i in range(6 if lod == 0 else 3):
        a = i * 1.1
        foot, top = (0.35 + 0.08 * math.cos(a), 0.08 * math.sin(a), 0.1), (0.3 + 0.17 * math.cos(a), 0.2 * math.sin(a), 1.35)
        m.tube(foot, top, 0.012 if lod == 0 else 0.02, "matte", 0xc09a68, sides=6 if lod == 0 else 3)
        m.lathe([(0.02, 0), (0.05, 0.06), (0.085, 0.3), (0, 0.32)] if lod == 0 else [(0.03, 0), (0.09, 0.3), (0, 0.31)], "matte", (0xb99a58, 0xc8a868, BRIGHT[i % 7])[i % 3], at=top, turn=(0.1 * math.sin(a), 0, 0), sides=8 if lod == 0 else 4)
    # A rail of dresses in bright cloth.
    y0, y1, z = 0.42, 1.4, 1.62
    s = 6 if lod == 0 else 3
    m.tube((0.42, y0, z), (0.42, y1, z), 0.014, "metal", STEEL, sides=s)
    for y in (y0, y1):
        m.tube((0.42, y, 0.04), (0.42, y, z), 0.016, "metal", STEEL, sides=s)
        m.tube((0.17, y, 0.04), (0.67, y, 0.04), 0.016, "metal", STEEL, sides=s)
    cols = [(0xc0453a, 0xe8c04a), (0x2f7a8a, 0xf0e4c8), (0xe0a03a, 0x7a3a2a), (0x6a4a98, 0xe0b0c0), (0x3f8a5a, 0xe8d86a), (0xc8628a, 0x3a4a7a), (0xe8e0d0, 0xc0453a), (0x2f4f8a, 0xe87a3a)]
    k = 8 if lod == 0 else 4
    for i in range(k):
        dress(m, (0.42, y0 + 0.1 + (y1 - y0 - 0.2) * i / (k - 1), z - 0.07), *cols[i], lod, r.uniform(0.85, 1.15))
    m.occlude(0.5, 0.5)
    return weather(m, 0.3, 0.3, 0.05)


far = Kit()
for y, r, h, c in ((-1.05, 0.26, 0.6, 0x4a86a8), (-0.55, 0.2, 0.7, 0xb8604a), (0.0, 0.17, 0.5, 0x4f7a88)):
    far.lathe([(r * 0.8, 0), (r, h), (0, h)], "matte", c, at=(0.42, y, 0), sides=4)
far.lathe([(0.1, 0.5), (0.2, 1.6), (0, 1.65)], "matte", 0xb09468, at=(0.35, 0, 0), sides=3)
for i, c in enumerate((0xb0503e, 0x3a7a80, 0xc89a48, 0x6a5088)):
    y = 0.5 + 0.28 * i
    far.face([(0.18, y, 0.55), (0.66, y, 0.55), (0.6, y, 1.55), (0.24, y, 1.55)], "matte", c, both=True)
save("buildings", "home_goods", close=goods(0), near=near(), far=far)
