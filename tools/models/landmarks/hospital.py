"""landmark_hospital: a ward block with a helipad on top, a lift tower with a green H, a clinic wing and the emergency entrance with its ambulance porch.
Made for a plot 40 m deep and 56 m wide."""
from lib import *

WALL, TEAL, BAND, GREEN = 0xe6e1d3, 0x3d8a86, 0xf0ece0, 0x1f8a4c
S = 3.5


def build(lod):
    m = M(lod, 21)
    # --- the wards: five floors along the back ---
    x0, x1, y0, y1, top = -19.6, -7.0, -26.6, 26.6, 5 * S
    def ward(side, n):
        if side in "fb":
            return grid(n, 5, 1.55, 1.75, 0.95, 2.62, 0.0, S, lit=0.36, skip=(lambda i, f, k: side == "f" and (y0 + 1.6 + i * 2.62 < 7.4 and y0 + 1.6 + i * 2.62 > -1.4)))
        return grid(n, 5, 1.2, 1.6, 1.0, 3.0, 0.0, S, lit=0.3, edge=1.6)
    m.walls(x0, y0, x1, y1, 0, top + 0.95, ward, "concrete", WALL, 0.2)
    m.flat_roof(x0, y0, x1, y1, top, WALL)
    # Floor edges as sunshades, and teal panels between pairs of windows.
    for f in range(1, 6) if lod else (2, 4):
        z = f * S
        o = 0.55 if lod else 0.4
        m.blk(x1, y0 - 0.1, z - 0.12, x1 + o, y1 + 0.1, z + 0.1, "concrete", BAND, "tdflr")
        m.blk(x0 - o, y0 - 0.1, z - 0.12, x0, y1 + 0.1, z + 0.1, "concrete", BAND, "tdblr")
    k = max(1, int((y1 - y0 - 1.6 + 2.62 - 1.55) / 2.62))
    a = (y1 - y0 - (k - 1) * 2.62) / 2
    for i in range(k - 1):
        y = y0 + a + (i + 0.5) * 2.62
        if lod == FAR and i % 2:
            continue
        w = 0.42
        for f in range(5):
            if lod == FAR and f:
                continue
            z0, z1 = f * S + 0.35, (f * S + S - 0.35) if lod else 5 * S
            c = m.jit(TEAL if (i + f) % 2 or lod == FAR else 0x6fb0a8, 0.05)
            if not -1.6 < y < 7.6:
                m.poly([(x1 + 0.03, y - w, z0), (x1 + 0.03, y + w, z0), (x1 + 0.03, y + w, z1), (x1 + 0.03, y - w, z1)], "matte", c)
            m.poly([(x0 - 0.03, y + w, z0), (x0 - 0.03, y - w, z0), (x0 - 0.03, y - w, z1), (x0 - 0.03, y + w, z1)], "matte", c)
        if lod and i % 2 == 0:
            for x, o in ((x1, 0.5), (x0, -0.5)):
                if x == x0 or not -1.6 < y < 7.6:
                    m.blk(min(x, x + o), y - 0.09, 0.0, max(x, x + o), y + 0.09, top + 0.95, "concrete", BAND, "tfblr")
    # --- the lift tower with the H ---
    tx0, tx1, ty0, ty1, th = -8.4, -3.6, -1.0, 7.0, 23.5
    m.walls(tx0, ty0, tx1, ty1, 0, th, lambda s, n: [(0.7, 2.0, 4.0 + i * S, 6.2 + i * S, "glaze", 0x50585c, 0.7, 1, 2) for i in range(4)] if s == "l" else [], "concrete", 0xf0ece0, 0.2)
    m.blk(tx0, ty0, th - 0.0, tx1, ty1, th, "concrete", 0xb8b2a6, "t")
    m.blk(tx0 - 0.15, ty0 - 0.15, th, tx1 + 0.15, ty1 + 0.15, th + 0.35, "matte", TEAL, "tdfblr")
    for turn, at in ((0, (tx1, (ty0 + ty1) / 2)), (math.pi / 2, ((tx0 + tx1) / 2 + 0.2, ty1)), (-math.pi / 2, ((tx0 + tx1) / 2 + 0.2, ty0))):
        wide = 5.6 if turn == 0 else 4.0
        c, s = math.cos(turn), math.sin(turn)
        def T(d, a, z):
            return (at[0] + d * c - a * s, at[1] + d * s + a * c, z)
        h = wide * 0.98
        zc = th - 0.8 - h / 2
        def slab(a0, a1, z0, z1, d, mat, cc):
            m.poly([T(d, a0, z0), T(d, a1, z0), T(d, a1, z1), T(d, a0, z1)], mat, cc)
            if lod:
                for p, q in (((a0, z1), (a1, z1)), ((a1, z1), (a1, z0)), ((a1, z0), (a0, z0)), ((a0, z0), (a0, z1))):
                    m.poly([T(d, *p), T(d, *q), T(0, *q), T(0, *p)], mat if mat != "lamp" else "matte", shade(cc, 0.7))
        slab(-wide / 2, wide / 2, zc - h / 2, zc + h / 2, 0.14, "matte", 0xf4f2ea)
        g = wide * 0.15
        q = wide * 0.30
        for a in (-q, q):
            slab(a - g / 2, a + g / 2, zc - h * 0.36, zc + h * 0.36, 0.26, "lamp", 0x187a42)
        slab(-q + g / 2, q - g / 2, zc - g / 2, zc + g / 2, 0.26, "lamp", 0x187a42)
    if not lod:
        for y in (1.0, 3.0, 5.0):
            m.poly([(tx1 + 0.06, y - 0.6, 4.6), (tx1 + 0.06, y + 0.6, 4.6), (tx1 + 0.06, y + 0.6, 15.6), (tx1 + 0.06, y - 0.6, 15.6)], "glass", 0x24383c)
        for x, y in ((5, 17), (11, 17)):
            m.poly([(x - 1, y - 1.6, 11.6), (x + 1, y - 1.6, 11.6), (x + 1, y + 1.6, 11.6), (x - 1, y + 1.6, 11.6)], "glass", 0x3a5a64)
    if lod:
        for y in (1.0, 3.0, 5.0):
            m.poly([(tx1 + 0.03, y - 0.6, 4.6), (tx1 + 0.03, y + 0.6, 4.6), (tx1 + 0.03, y + 0.6, 15.6), (tx1 + 0.03, y - 0.6, 15.6)], "glass", 0x24383c)
            for i in range(9):
                m.bar((tx1 + 0.05, y - 0.6, 4.6 + i * 1.375), (tx1 + 0.05, y + 0.6, 4.6 + i * 1.375), 0.08, 0.08, "matte", 0xe8e4d8)
        m.text("CITY HOSPITAL", (tx1 + 0.1, 3.0, 4.1), 0.72, 0x1c5a5c, "matte", wide=7.0, deep=0.12)
        m.rod((tx0 + 1, ty0 + 1, th), (tx0 + 1, ty0 + 1, th + 4.5), 0.07, "metal", 0xc8ccd0)
        m.box((tx0 + 1, ty0 + 1, th + 4.5), (0.25, 0.25, 0.25), "lamp", 0xb03020)
    # --- the helipad over the right half ---
    px, py, pz, pr = -13.3, -15.6, top + 2.4, 7.6
    n = (12, 20, 36)[lod]
    pts = [(px + pr * math.cos(i / n * math.tau + 0.13), py + pr * math.sin(i / n * math.tau + 0.13)) for i in range(n)]
    m.poly([(*p, pz) for p in pts], "asphalt" if False else "concrete", 0x4b5a58)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        m.poly([(*p, pz - 0.45), (*q, pz - 0.45), (*q, pz), (*p, pz)], "concrete", 0xc4c0b4)
        if lod:
            k = 1.13
            a, b = [(px + (u[0] - px) * k, py + (u[1] - py) * k) for u in (p, q)]
            m.poly([(*p, pz - 0.15), (*a, pz + 0.05), (*b, pz + 0.05), (*q, pz - 0.15)][::-1], "metal", 0x7f8a88)
            m.poly([(*p, pz - 0.15), (*a, pz + 0.05), (*b, pz + 0.05), (*q, pz - 0.15)], "metal", 0x59625f)
            m.box((*a, pz + 0.1), (0.2, 0.2, 0.2), "lamp", 0x3a8a5a)
    e = pz + (0.04 if lod else 0.1)
    def ring(r0, r1, mat, c):
        for i in range(n):
            t0, t1 = i / n * math.tau, (i + 1) / n * math.tau
            m.poly([(px + r1 * math.cos(t0), py + r1 * math.sin(t0), e), (px + r1 * math.cos(t1), py + r1 * math.sin(t1), e), (px + r0 * math.cos(t1), py + r0 * math.sin(t1), e), (px + r0 * math.cos(t0), py + r0 * math.sin(t0), e)], mat, c)
    ring(6.3, 6.75, "matte", 0xe6b93a)
    ring(4.7, 5.0, "matte", 0xf2f0e6)
    for y in (-1.75, 1.75):
        m.poly([(px - 2.7, py + y - 0.42, e), (px + 2.7, py + y - 0.42, e), (px + 2.7, py + y + 0.42, e), (px - 2.7, py + y + 0.42, e)], "matte", 0xf2f0e6)
    m.poly([(px - 0.42, py - 1.33, e), (px + 0.42, py - 1.33, e), (px + 0.42, py + 1.33, e), (px - 0.42, py + 1.33, e)], "matte", 0xf2f0e6)
    if lod:
        for i in range(8):
            t = i / 8 * math.tau + 0.4
            x, y = px + 5.6 * math.cos(t), py + 5.6 * math.sin(t)
            m.bar((x, y, top), (x, y, pz - 0.4), 0.3, 0.3, "metal", 0x8a9296)
        # Its ramp to the roof.
        m.poly([(px - 1.1, py + pr - 0.3, pz - 0.02), (px + 1.1, py + pr - 0.3, pz - 0.02), (px + 1.1, py + pr + 6.0, top + 0.05), (px - 1.1, py + pr + 6.0, top + 0.05)], "concrete", 0x9a968c)
        for x in (px - 1.1, px + 1.1):
            m.rail([(x, py + pr + 0.3, pz), (x, py + pr + 6.0, top)], 1.0)
        m.rod((px + 5, py + pr + 1.6, top), (px + 5, py + pr + 1.6, top + 5.2), 0.05, "metal", 0xd0d0cc)
        m.lathe([(0.38, 0), (0.2, 1.5)], "matte", 0xd8642a, at=(px + 5, py + pr + 1.7, top + 5.0), turn=(-math.pi / 2, 0, 0.6), sides=8)
        m.lathe([(0.2, 1.5), (0.38, 0)], "matte", 0x9a4a22, at=(px + 5, py + pr + 1.7, top + 5.0), turn=(-math.pi / 2, 0, 0.6), sides=8)
    # Plant on the rest of the roof.
    m.panels(-18.6, 11.5, -10.2, 25.4, top if lod else top + 0.85)
    m.blk(-17.5, 2.6, top, -11.0, 8.4, top + 2.7, "concrete", 0xd8d2c4, "tfblr", 0xa8a498)
    if lod:
        for i in range(4):
            m.ac((-18.2 + i * 2.3, 0.9, top))
        for y in (3.8, 5.6, 7.4):
            m.blk(-17.6, y - 0.5, top + 0.4, -17.5, y + 0.5, top + 2.2, "matte", 0x6a7274, "tdfblr")
        m.tank((-12.6, 4.2, top + 2.7)); m.tank((-12.6, 6.6, top + 2.7)); m.tank((-15.2, 5.4, top + 2.7), 0.9, 1.7, 0xe0ddd0)
    # --- the clinic wing, front left: three floors with a gallery ---
    cx0, cx1, cy0, cy1, ct = -7.0, 14.0, 13.6, 26.6, 3 * S
    m.walls(cx0, cy0, cx1, cy1, 0, ct + 0.9, lambda s, n: grid(n, 3, 1.5, 1.6, 1.0, 2.9, 0.0, S, lit=0.3, edge=1.0) if s in "fl" else [(g + 0.1, g + 1.2, f * S + 0.05, f * S + 2.25, "door", TEAL) if j % 2 else (g - 0.2, g + 1.5, f * S + 1.0, f * S + 2.4, "win", None, 0.5) for f in range(3) for j, g in enumerate([1.2 + 2.45 * q for q in range(8)])], "concrete", 0xdcc9a6, 0.18, only="flr")
    m.flat_roof(cx0, cy0, cx1, cy1, ct, WALL, coping=0xcfc6b2)
    for f in range(1, 4):
        z = f * S
        # Galleries look on the court.
        if f < 3:
            m.blk(cx0 + 0.6, cy0 - 1.7, z - 0.22, cx1, cy0, z, "concrete", BAND, "tdfblr")
            if lod:
                m.blk(cx0 + 0.6, cy0 - 1.7, z, cx1, cy0 - 1.6, z + 0.25, "concrete", TEAL, "tlr")
                m.rail([(cx1, cy0 - 1.65, z), (cx0 + 0.6, cy0 - 1.65, z)], 1.1, 0xe8e4d8, 1.2, 4)
        else:
            m.blk(cx0 + 0.6, cy0 - 2.0, z - 0.15, cx1 + 0.3, cy0, z + 0.05, "concrete", BAND, "tdfblr")
        if lod:
            m.blk(cx1, cy0 - 0.1, z - 0.12, cx1 + 0.4, cy1 + 0.1, z + 0.08, "concrete", BAND, "tdflr")
    for i in range(6):
        x = lerp(cx0 + 1.4, cx1 - 0.2, i / 5)
        if lod or i % 2:
            m.blk(x - 0.15, cy0 - 1.75, 0, x + 0.15, cy0 - 1.45, ct, "concrete", BAND, "fblr")
    if lod:
        m.text("CLINICS", (cx1 + 0.1, (cy0 + cy1) / 2, ct + 0.32), 0.8, TEAL, deep=0.12)
        m.ac((9, 24, ct)); m.ac((9, 21.5, ct)); m.ac((2, 24, ct)); m.tank((-3, 17, ct), 0.8, 1.6); m.tank((-3, 19.4, ct), 0.8, 1.6)
        for x, y in ((5, 17), (11, 17)):
            m.blk(x - 1, y - 1.6, ct, x + 1, y + 1.6, ct + 0.45, "glass", 0x3a5a64, "t")
            m.blk(x - 1, y - 1.6, ct, x + 1, y + 1.6, ct + 0.45, "concrete", 0xc8c2b4, "fblr")
    # --- emergency: one tall floor, front right ---
    ex0, ex1, ey0, ey1, et = -7.0, 11.0, -26.6, -5.2, 4.8
    m.walls(ex0, ey0, ex1, ey1, 0, et + 0.8, lambda s, n: [(3.4, 5.2, 0.9, 3.2, "win", None, 0.7), (0.9, 2.7, 0.9, 3.2, "win", None, 0.7), (6.4, 9.6, 0.05, 3.0, "glaze", 0x50585c, 0.8, 3, 1), (10.4, 13.6, 0.05, 3.0, "glaze", 0x50585c, 0.8, 3, 1), (14.8, 16.6, 0.9, 3.2, "win", None, 0.7), (17.6, 19.4, 0.9, 3.2, "win", None, 0.7)] if s == "f" else grid(n, 1, 1.8, 1.7, 1.2, 3.1, 0, 4.8, lit=0.6, edge=1.0), "concrete", 0xe9e4d6, 0.2, only="flr")
    m.flat_roof(ex0, ey0, ex1, ey1, et, WALL)
    m.blk(ex1, ey0 - 0.05, 3.7, ex1 + 0.12, ey1 + 0.05, 4.35, "matte", 0xc43a2a, "tdflr")
    m.blk(ex0 + 6, ey1, 3.7, ex1 + 0.12, ey1 + 0.12, 4.35, "matte", 0xc43a2a, "tdflr")
    if lod:
        for x, y in ((-3, -23), (-0.4, -23), (2.4, -23), (-3, -9), (6, -9)):
            m.ac((x, y, et))
        for y in (-19, -15.5, -12):
            m.blk(-1, y - 0.9, et, 4, y + 0.9, et + 0.6, "concrete", 0xc8c2b4, "fblr")
            m.poly([(-1, y - 0.9, et + 0.6), (4, y - 0.9, et + 0.6), (4, y + 0.9, et + 0.75), (-1, y + 0.9, et + 0.75)], "glass", 0x36525c)
        m.sweep([(8, -24, et), (8, -24, et + 1.4), (8, -20, et + 1.4), (8, -14, et + 1.4), (8, -14, et)], 0.22, "metal", 0xb8bcbe, sides=5 if lod == NEAR else 10)
    # The ambulance porch.
    ax1, ay0, ay1 = 20.6, -23.0, -9.0
    m.blk(ex1 + 0.1, ay0, 4.1, ax1, ay1, 4.75, "concrete", 0xf0ece0, "tdfblr", 0xb4aea2)
    if lod:
        m.ground(ex1 + 0.1, ay0, ax1, ay1, 4.77, "concrete", 0xb4aea2, 2.0, 0.04)
    m.blk(ax1, ay0 - 0.05, 3.95, ax1 + 0.12, ay1 + 0.05, 4.9, "matte", 0xc43a2a, "tdfblr")
    for y in (ay0, ay1):
        m.blk(ex1 + 0.1, y - 0.06, 3.95, ax1, y + 0.06, 4.9, "matte", 0xc43a2a, "tdlr")
    if lod:
        m.text("EMERGENCY", (ax1 + 0.2, (ay0 + ay1) / 2, 4.42), 0.85, 0xc8c2b0, "lamp", deep=0.1)
        for x in (13.6, 16.8):
            for y in (-20.5, -16, -11.5):
                m.blk(x - 0.2, y - 1.0, 4.03, x + 0.2, y + 1.0, 4.1, "lamp", 0x9a9684, "dfblr")
    for x, y in ((ax1 - 0.5, ay0 + 0.5), (ax1 - 0.5, ay1 - 0.5), (ax1 - 0.5, (ay0 + ay1) / 2)):
        m.blk(x - 0.22, y - 0.22, 0, x + 0.22, y + 0.22, 4.1, "concrete", 0xd8d2c4, "fblr")
        if lod:
            m.blk(x - 0.25, y - 0.25, 0, x + 0.25, y + 0.25, 1.1, "matte", 0xe0b23a, "fblr")
    # The floor under it, a red box to keep clear, and two ambulances.
    m.poly([(ex1, ay0, 0.03 if lod else 0.08), (ax1 + 2.0, ay0, 0.03 if lod else 0.08), (ax1 + 2.0, ay1, 0.03 if lod else 0.08), (ex1, ay1, 0.03 if lod else 0.08)], "asphalt", 0x55555a)
    if lod:
        for i in range(5):
            y = lerp(ay0 + 0.4, ay1 - 0.4, i / 4)
            m.poly([(ex1 + 0.6, y - 0.07, 0.05), (ax1 + 1.6, y - 0.07, 0.05), (ax1 + 1.6, y + 0.07, 0.05), (ex1 + 0.6, y + 0.07, 0.05)], "paint", 0xe6b93a)
    m.vehicle((15.6, -20.9, 0.03), math.pi, "ambulance", 0xf0eee6, 0x1f8a4c)
    m.vehicle((17.0, -11.0, 0.03), 0.0, "ambulance", 0xf0eee6, 0x1f8a4c)
    # --- the main entrance and the court ---
    lx1 = 1.5
    m.walls(-7.0, -5.2, lx1, 11.8, 0, 4.6, lambda s, n: [(0.5 + i * 1.78, 0.5 + i * 1.78 + 1.6, 0.1, 3.7, "glaze", 0x50585c, 0.55, 2, 2) for i in range(9)] if s == "f" else [(0.6 + i * 1.95, 0.6 + i * 1.95 + 1.6, 0.4, 3.7, "glaze", 0x50585c, 0.55, 2, 2) for i in range(4)], "concrete", BAND, 0.2, only="fl")
    m.ground(-7.0, -5.2, lx1 + 1.4, 12.2, 4.6, "concrete", 0xb0a99b)
    m.blk(-6.0, -5.2, 4.2, lx1 + 1.4, 12.2, 4.6, "concrete", TEAL, "dfl")
    # A canopy to the road on slim posts.
    m.blk(lx1 + 1.4, 0.4, 3.7, 17.5, 5.6, 3.95, "concrete", 0xf0ece0, "tdfblr", 0xc4beb0)
    m.blk(17.5, 0.35, 3.55, 17.62, 5.65, 4.1, "matte", TEAL, "tdfblr")
    for x in (5.0, 9.0, 13.0, 17.0):
        for y in (0.8, 5.2):
            m.rod((x, y, 0), (x, y, 3.7), 0.11, "metal", 0xe0ddd2)
    if lod:
        m.ground(lx1, 0.2, 20.5, 5.8, 0.03, "paving", 0xc2b498, 2.0, 0.04)
        for x in (6, 10, 14):
            m.blk(x - 0.6, 2.7, 3.62, x + 0.6, 3.3, 3.7, "lamp", 0x9a9684, "dfblr")
        for x in (5.5, 9.5, 13.5):
            m.bench((x, 7.0, 0), math.pi / 2)
        # Lawns with kerbs.
        for a, b, c, d in ((3.2, 6.6, 19.5, 11.2), (3.2, -4.4, 19.5, -0.4)):
            m.ground(a, b, c, d, 0.06, "grass", 0x5c7a3a, 1.6, 0.06)
            for p, q in (((a, b), (c, b)), ((c, b), (c, d)), ((c, d), (a, d)), ((a, d), (a, b))):
                m.bar((*p, 0.06), (*q, 0.06), 0.16, 0.14, "concrete", 0xc8c2b4)
        for i in range(7):
            m.leaves((4.6 + i * 2.2, 10.4, 0.45), 0.62, m.r.choice([0x4a632f, 0x425a2b, 0x5c7434]))
            if i % 2:
                m.leaves((4.6 + i * 2.2, -3.6, 0.4), 0.55, 0x8a4a5a)
    else:
        m.poly([(3.2, 6.6, 0.1), (19.5, 6.6, 0.1), (19.5, 11.2, 0.1), (3.2, 11.2, 0.1)], "grass", 0x5c7a3a)
        m.poly([(3.2, -4.4, 0.1), (19.5, -4.4, 0.1), (19.5, -0.4, 0.1), (3.2, -0.4, 0.1)], "grass", 0x5c7a3a)
    m.hedge((16.0, 14.0), (16.0, 26.4))
    m.palm((17.6, 9.6, 0), 7.2)
    m.palm((8.0, 9.2, 0), 6.2)
    m.palm((17.8, -3.0, 0), 6.6)
    m.tree((19.0, 20.0, 0), 6.5)
    # Oxygen by the emergency end.
    m.lathe([(0.9, 0.5), (0.9, 4.2), (0.6, 4.7), (0, 4.85)], "matte", 0xf0eee6, at=(8.0, -28.4, 0), sides=(8, 14, 24)[lod])
    if lod:
        for t in range(3):
            q = t * 2.09 + 0.4
            m.bar((8.0 + 0.75 * math.cos(q), -28.4 + 0.75 * math.sin(q), 0), (8.0 + 0.75 * math.cos(q), -28.4 + 0.75 * math.sin(q), 0.7), 0.12, 0.12, "metal", 0x6a7074)
        m.sweep([(7.1, -28.2, 0.8), (6.2, -28.0, 0.8), (6.2, -27.3, 0.8), (6.2, -26.8, 2.4)], 0.06, "metal", 0x9aa0a4, sides=4)
        for a, b in (((6.4, -29.6), (9.6, -29.6)), ((9.6, -29.6), (9.6, -27.0)), ((6.4, -29.6), (6.4, -27.0))):
            m.rail([(*a, 0), (*b, 0)], 1.8, 0x7a8a80, 0.8, 5)
    return m.weather(1.0, streak=0.16).finish(0.6, 2.8)


if __name__ == "__main__":
    make("landmark_hospital", build)
