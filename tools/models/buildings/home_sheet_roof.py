"""Roofs of corrugated iron for small houses, held down with stones: two that fall to the back, and two with a low ridge.
Of each, one is nearly new, with a pole or a solar panel on it, and one has been mended with other sheets.
For a roof of 8.4 by 8.7 m, to be stretched. The origin is the middle of the flat roof they lie on, and the front looks to +x.
Most sheets take the colour the game gives it; the others are zinc and old zinc."""
from home_parts import *

HX, HY = 4.2, 4.35
ZINC = (0x969a98, 0x8d918f, 0x9d9c94, 0x84847e)
OLD = (0x8f7562, 0x806454, 0x948270)


def tone(r, calm):
    """`calm` roofs are nearly all of one make."""
    k = r.random()
    if k < (0.86 if calm else 0.42):
        return "body", 0xf0f0f0
    return ("metal", ZINC[r.randrange(4)]) if k < (0.95 if calm else 0.8) else ("matte", OLD[r.randrange(3)])


def stone(m, at, size, seed, lod):
    r = random.Random(seed)
    c = shade((0x8f8578, 0x7d7468, 0x9c8f7c)[seed % 3], r.uniform(0.9, 1.1))
    if lod == 0:
        blob(m, (at[0], at[1], at[2] + size * 0.3), (size, size * 0.8, size * 0.55), 1, 0.5, seed, lambda p, q: ("concrete", shade(c, q.uniform(0.9, 1.08))))
    else:
        m.lathe([(size, 0), (0, size * 0.8)], "concrete", c, at=at, sides=4, turn=(0, 0, seed))


def sheets(m, x0, x1, z0, z1, rows, n, lod, seed, ribs, calm):
    """Sheets laid side by side, falling along x. Later rows tuck under earlier ones."""
    r = random.Random(seed)
    s = 1 if x1 > x0 else -1
    for j in range(rows):
        for i in range(n):
            a, b = j / rows, (j + 1) / rows + 0.02
            wob = r.uniform(-0.03, 0.05)
            xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b + s * wob
            za, zb = z0 + (z1 - z0) * a, z0 + (z1 - z0) * b
            y0, y1 = -HY + 2 * HY * i / n - 0.03, -HY + 2 * HY * (i + 1) / n + 0.03
            lift = 0.012 * ((i + j) % 2) + 0.012 * (rows - j)
            mat, c = tone(r, calm)
            c = shade(c, r.uniform(0.9, 1.08))
            if lod == 0:
                k = Kit()
                ribbed(k, xa, xb, y0, y1, za + lift, zb + lift, ribs, mat, c, 0.02, both=False)
                # Rust creeps up from the lower edge and along the overlap.
                sd = r.uniform(0, 50)
                k.paint(lambda p, nn, cc, kk, sd=sd, xa=xa, xb=xb: mix(cc, RUST, 0.75 * max(0, n3(p, 1.1, sd) - 0.42 + 0.22 * abs(p.x - xa) / abs(xb - xa))))
                m.join(k)
            else:
                q = [(xa, y0, za + lift), (xb, y0, zb + lift), (xb, y1, zb + lift), (xa, y1, za + lift)]
                m.face(q if s > 0 else q[::-1], mat, mix(c, RUST, 0.25 * r.random()))
                if lod == 1:
                    # Three ribs drawn as darker lines would shimmer; one broad shade is enough.
                    ym = y0 + (y1 - y0) * 0.55
                    q = [(xa, ym, za + lift + 0.02), (xb, ym, zb + lift + 0.02), (xb, ym + 0.16, zb + lift + 0.02), (xa, ym + 0.16, za + lift + 0.02)]
                    if (i + j) % 3 == 0:
                        m.face(q if s > 0 else q[::-1], mat, shade(c, 0.86))


def flip(k):
    """The same sheets falling the other way."""
    return Kit().join(k, turn=(0, 0, math.pi))


def mono(lod, calm):
    m = Kit()
    hi, lo = 0.46, 0.05
    k = Kit()
    sheets(k, -HX, HX, hi, lo, 2, 10 if lod < 2 else 3, lod, 14 if calm else 4, 5, calm)
    m.join(flip(k))
    # Planks and a beam close the gap at the front, and slope down the sides.
    x = HX - 0.32
    n = 14 if lod == 0 else 1
    r = random.Random(3)
    for i in range(n):
        y0, y1 = -HY + 0.35 + (2 * HY - 0.7) * i / n, -HY + 0.35 + (2 * HY - 0.7) * (i + 1) / n - (0.012 if lod == 0 else 0)
        plate(m, x, y0, y1, 0, hi - 0.03, "matte", shade(0x86694c, r.uniform(0.85, 1.12)))
    for s in (1, -1):
        y = s * (HY - 0.35)
        q = [(-HX + 0.3, y, 0), (x, y, 0), (x, y, hi - 0.05), (-HX + 0.3, y, lo)]
        m.face(q[::-1] if s > 0 else q, "matte", 0x7d6248)
    if lod < 2:
        bar(m, (HX - 0.12, -HY, hi - 0.14), (HX - 0.04, HY, hi - 0.03), "matte", 0x70573f, 0.01 if lod == 0 else 0, "b" if lod == 0 else "blru")
    z = lambda x: lo + (hi - lo) * (x + HX) / (2 * HX) + 0.045
    if lod == 0:
        for i in range(7):
            m.box((HX - 0.1, -HY + 0.3 + i * 1.36, hi - 0.17), (0.5, 0.07, 0.09), "matte", 0x70573f)
    # Stones along the edges, and a tyre or a pole.
    spots = ((-3.5, -3.2), (-3.6, 1.4), (3.5, -3.6), (3.6, -0.4), (3.5, 3.2)) if calm else ((-3.6, -3.7), (-3.5, 0.4), (-3.7, 3.4), (3.5, -2.4), (3.6, 1.6), (3.4, 3.8), (0.2, -3.9), (-0.3, 2.0))
    for i, (px, py) in enumerate(spots):
        if lod < 2 or i in (1, 4):
            stone(m, (px, py, z(px)), 0.2 + 0.05 * (i % 3), i + 1, lod)
    if lod < 2 and not calm:
        tyre(m, (1.6, -0.9, z(1.6)), lod)
    if lod < 2 and calm:
        m.tube((-2.2, -4.2, z(-2.2) + 0.06), (-1.9, 3.6, z(-1.9) + 0.06), 0.05, "matte", 0x7a6248, sides=8 if lod == 0 else 3)
    return m


def tyre(m, at, lod):
    if lod == 0:
        m.lathe([(0.2, 0.02), (0.3, 0.0), (0.33, 0.05), (0.33, 0.14), (0.3, 0.19), (0.2, 0.17), (0.2, 0.02)], "matte", 0x2c2b2a, at=at, sides=18)
    else:
        m.lathe([(0.32, 0.0), (0.32, 0.16), (0.2, 0.17), (0.19, 0.03)], "matte", 0x302f2d, at=at, sides=6)


def ridge(lod, calm):
    m = Kit()
    top, lo = 0.62, 0.05
    for turn, seed in ((0, 8), (math.pi, 9)):
        k = Kit()
        sheets(k, 0.0, HX, top, lo, 1 if lod else 2, 10 if lod < 2 else 3, lod, seed + 4 * calm, 5, calm)
        m.join(k, turn=(0, 0, turn))
    # A bent strip over the ridge.
    for s in (1, -1):
        q = [(0, -HY, top + 0.09), (0, HY, top + 0.09), (s * 0.24, HY, top + 0.05), (s * 0.24, -HY, top + 0.05)]
        m.face(q if s < 0 else q[::-1], "metal", 0x9da19f)
        # Ends closed with planks.
        y = s * (HY - 0.35)
        q = [(-HX + 0.3, y, 0), (HX - 0.3, y, 0), (HX - 0.3, y, lo), (0, y, top - 0.02), (-HX + 0.3, y, lo)]
        m.face(q[::-1] if s > 0 else q, "matte", 0x86694c)
        if lod == 0:
            r = random.Random(5)
            for i in range(1, 16):
                x = -HX + 0.3 + (2 * HX - 0.6) * i / 16
                t = lo + (top - lo) * (1 - abs(x) / HX) - 0.03
                m.box((x, y + s * 0.006, t / 2), (0.018, 0.012, t), "matte", 0x5c4733)
    z = lambda x: top - (top - lo) * abs(x) / HX + 0.03
    for i, (px, py) in enumerate(((3.6, -3.8), (3.5, -0.6), (3.7, 2.7), (-3.6, -2.2), (-3.5, 1.2), (-3.7, 3.7), (0.9, 3.9))):
        if lod < 2 or i in (1, 4):
            stone(m, (px, py, z(px)), 0.19 + 0.05 * (i % 3), i + 11, lod)
    if lod < 2 and not calm:
        tyre(m, (-1.7, -1.4, z(-1.7)), lod)
    if lod < 2 and calm:
        # A small solar panel on two battens, with its lead.
        k = Kit()
        k.box((0, 0, 0.05), (0.66, 1.0, 0.035), "metal", 0xc4c8c8, bevel=0.006 if lod == 0 else 0, steps=1)
        k.face([(-0.29, -0.46, 0.071), (0.29, -0.46, 0.071), (0.29, 0.46, 0.071), (-0.29, 0.46, 0.071)], "glass", 0x1a2440)
        if lod == 0:
            for i in range(1, 6):
                k.box((0, -0.46 + 0.92 * i / 6, 0.072), (0.58, 0.008, 0.003), "metal", 0x8a94a4)
            k.sweep([(-0.3, 0, 0.04), (-0.6, 0.1, 0.03), (-1.2, 0.05, 0.04)], 0.01, "matte", 0x222222, sides=4)
        m.join(k, at=(1.7, 1.1, z(1.7)), turn=(0, 0.135, 0))
    return m


for name, fn, calm in (("home_sheet_roof", mono, True), ("home_sheet_roof_patched", mono, False), ("home_sheet_roof_ridge", ridge, True), ("home_sheet_roof_mended", ridge, False)):
    save("buildings", name, close=fn(0, calm).occlude(0.35, 0.5, ground=False), near=fn(1, calm), far=fn(2, calm))
