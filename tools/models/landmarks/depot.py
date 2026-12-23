"""The freight depot: landmark_depot (a long shed with loading docks and lorries backed on to them) and landmark_depot_yard (stacks of containers under a travelling crane, on the left).
Made for a plot 46 m deep and 70 m wide."""
from lib import *
from factory import cladding

SHEET, TRIM, ORG, YEL = 0xa3adb0, 0x2f4a5c, 0xc0592c, 0xe0b23a
BOXES = [0xa8432e, 0x2f6590, 0x3f7f5a, 0xbf8a33, 0x7c7f80, 0x8f3f58, 0xc8c2b2, 0x2c4f6e, 0xb8622e]


def container(m, x, y, z, long, col, turn=0.0, doors=1):
    """A ribbed steel box, long along x, 2.44 m wide and 2.6 m high, doors to the end given."""
    k = M(m.lod, m.r.randrange(1 << 30))
    f, w, h = long / 2, 1.22, 2.55
    if m.lod == FAR:
        k.blk(-f, -w, 0, f, w, h, "matte", shade(col, 0.86), "tfblr", shade(col, 0.88))
        return m.join(k, (x, y, z), (0, 0, turn))
    n = round(long / (0.62 if m.lod == CLOSE else 1.25))
    for s in (1, -1):
        for i in range(n):
            a, b = lerp(-f + 0.12, f - 0.12, i / n), lerp(-f + 0.12, f - 0.12, (i + 1) / n)
            c = k.jit(col, 0.05)
            if m.lod == CLOSE:
                g = (b - a)
                pts = [(a, 0), (a + g * 0.35, 0), (a + g * 0.5, 0.06), (a + g * 0.85, 0.06), (b, 0)]
                for (p, d0), (q, d1), t in zip(pts, pts[1:], (1.0, 0.82, 0.96, 1.1)):
                    quad = [(p, s * (w - d0), 0.14), (q, s * (w - d1), 0.14), (q, s * (w - d1), h - 0.1), (p, s * (w - d0), h - 0.1)]
                    k.poly(quad if s < 0 else quad[::-1], "matte", shade(c, t))
            else:
                if i == 0:
                    e = [(-f, s * w, 0), (f, s * w, 0), (f, s * w, h), (-f, s * w, h)]
                    k.poly(e if s < 0 else e[::-1], "matte", col)
                quad = [((a + b) / 2, s * (w + 0.012), 0.14), (b, s * (w + 0.012), 0.14), (b, s * (w + 0.012), h - 0.1), ((a + b) / 2, s * (w + 0.012), h - 0.1)]
                k.poly(quad if s < 0 else quad[::-1], "matte", shade(c, 0.84))
        # Rails along the edges.
        for zz in (0.0, h - 0.1) if m.lod == CLOSE else ():
            a, b = sorted((s * (w - 0.1), s * (w + 0.015)))
            k.blk(-f, a, zz, f, b, zz + (0.14 if zz == 0 else 0.1), "matte", shade(col, 0.88), "t" + ("l" if s > 0 else "r"))
        for x0 in (-f, f - 0.12):
            a, b = sorted((s * (w - 0.12), s * (w + 0.02)))
            k.blk(x0, a, 0, x0 + 0.12, b, h, "matte", shade(col, 0.88), "fblr" if m.lod == CLOSE else ("f" if x0 > 0 else "b") + ("l" if s > 0 else "r"))
    g = 4 if m.lod == CLOSE else 2
    for i in range(g):
        k.poly([(lerp(-f, f, i / g), -w, h - 0.02), (lerp(-f, f, (i + 1) / g), -w, h - 0.02), (lerp(-f, f, (i + 1) / g), w, h - 0.02), (lerp(-f, f, i / g), w, h - 0.02)], "matte", k.jit(shade(col, 0.95), 0.05))
    for s in (1, -1):
        e = [(s * (f - 0.03), -w, 0.02), (s * (f - 0.03), w, 0.02), (s * (f - 0.03), w, h), (s * (f - 0.03), -w, h)]
        k.poly(e[::s], "matte", shade(col, 0.92))
        if s == doors:
            for y0 in (-0.82, -0.3, 0.3, 0.82):
                k.bar((s * (f + 0.01), y0, 0.15), (s * (f + 0.01), y0, h - 0.12), 0.05, 0.05, "metal", 0xc4c6c4)
            k.bar((s * (f - 0.02), 0, 0.1), (s * (f - 0.02), 0, h - 0.08), 0.05, 0.05, "matte", shade(col, 0.5))
    return m.join(k, (x, y, z), (0, 0, turn))


def forklift(m, x, y, t):
    k = M(m.lod, 7)
    k.box((0, 0, 0.62), (1.7, 1.1, 0.6), "matte", YEL, bevel=0.06 if m.lod == CLOSE else 0)
    k.box((-0.7, 0, 0.95), (0.5, 1.0, 0.5), "matte", 0x3a3d40)
    for a in (-0.55, 0.45):
        for s in (-0.45, 0.45):
            k.bar((a, s, 0.9), (a * 0.8, s, 2.1), 0.06, 0.06, "metal", 0x2c2e30)
    k.box((-0.1, 0, 2.12), (1.2, 1.05, 0.06), "matte", 0x2c2e30)
    for s in (-0.3, 0.3):
        k.bar((0.95, s, 0.1), (0.95, s, 2.7), 0.09, 0.12, "metal", 0x4a4e50)
        k.bar((0.95, s, 0.5), (2.0, s, 0.5), 0.12, 0.05, "metal", 0x4a4e50)
    for a in (-0.6, 0.6):
        for s in (-0.52, 0.52):
            k.tube((a, s - 0.1, 0.28), (a, s + 0.1, 0.28), 0.28, "matte", 0x1e1f20, sides=8 if m.lod < CLOSE else 14)
    k.box((1.55, 0, 0.6), (1.1, 1.1, 0.12), "matte", 0x9a7650)
    k.box((1.55, 0, 1.1), (1.0, 1.0, 0.9), "matte", 0xb8905c)
    m.join(k, (x, y, 0.03), (0, 0, t))


def fence(m, gx, a, b):
    """Posts and wires along y."""
    k = max(1, round((b - a) / 2.6))
    for i in range(k + 1):
        y = lerp(a, b, i / k)
        m.bar((gx, y, 0), (gx, y, 2.3), 0.09, 0.09, "metal", 0x9aa0a2)
    for zz in (0.25, 1.2, 2.2):
        m.bar((gx, a, zz), (gx, b, zz), 0.05, 0.05, "metal", 0x9aa0a2)


def shed(lod):
    """Origin 2 m in front of the middle and 11 m to its right."""
    m = M(lod, 101)
    ox, oy = 2.0, -11.0
    x0, x1, y0, y1, h = -22.4 - ox, -4.4 - ox, -34.4 - oy, 12.0 - oy, 7.6
    docks = 9
    w = (y1 - y0) / docks
    rows = [(i * w + 1.1, (i + 1) * w - 1.1, 1.15, 4.35, "gate", ORG if i % 3 != 1 else TRIM, 0, 0xc9cac4 if i not in (2, 6) else 0x2a2c2e) for i in range(docks)]
    # A concrete dock along the front, sheets above.
    m.blk(x0, y0, 0, x1, y1, 1.1, "concrete", 0xa59f92, "fblr")
    e = 0.02
    cladding(m, (x1 + e, y0), (0, 1), y1 - y0, 1.1, h, SHEET, rows + [(i * w + 0.9, (i + 1) * w - 0.9, 6.0, 6.7, "band", TRIM, 0.5) for i in range(docks) if not 2 <= i <= 6])
    cladding(m, (x0 - e, y1), (0, -1), y1 - y0, 1.1, h, SHEET, [(i * w + 0.7, (i + 1) * w - 0.7, 5.2, 6.3, "band", TRIM, 0.4) for i in range(docks)])
    for o, u in (((x1, y1 + e), (-1, 0)), ((x0, y0 - e), (1, 0))):
        cladding(m, o, u, x1 - x0, 1.1, h, SHEET, [(2.0, 7.0, 4.6, 6.0, "band", TRIM, 0.4), (10.6, 15.8, 4.6, 6.0, "band", TRIM, 0.4)])
    # Three roofs with their ridges from front to back.
    k = 3
    for i in range(k):
        a, b = lerp(y0, y1, i / k), lerp(y0, y1, (i + 1) / k)
        m.gable(x0, a, x1, b, h, 2.3, 0x8f8d86, 0.05, "x", 1.0, 3, 0.14, wall=SHEET, rib=lod == CLOSE, wmat="roof")
        mid = (a + b) / 2
        for s in (1, -1):
            for j in range(4):
                # Clear sheets let light in, and out again at night.
                x = lerp(x0 + 1.6, x1 - 3.4, j / 3)
                p, q = mid + s * 1.4, mid + s * 5.2
                f = lambda y: h + 2.3 * (1 - abs(y - mid) / ((b - a) / 2)) + 0.13
                quad = [(x, q, f(q)), (x + 1.0, q, f(q)), (x + 1.0, p, f(p)), (x, p, f(p))]
                m.poly(quad if s < 0 else quad[::-1], "lamp" if (i + j) % 3 == 0 else "glass", 0x66645a if (i + j) % 3 == 0 else 0x8a9c9c)
        for t in (1, -1):
            m.bar((x1 + 0.4, mid + t * (b - a) / 2, h - 0.05), (x1 + 0.4, mid, h + 2.35), 0.1, 0.42, "matte", ORG)
        if lod:
            for x in (-18.0 - ox, -11.0 - ox):
                m.lathe([(0.5, 0), (0.5, 0.6), (0.8, 0.65), (0, 1.1)], "metal", 0xb4b8b8, at=(x, mid, h + 2.2), sides=8)
            if i:
                m.bar((x0, a, h + 0.12), (x1 + 0.3, a, h + 0.12), 0.5, 0.1, "metal", 0x6a7276)
    # The canopy over the docks.
    m.slope((x1 + 3.6, y0 - 0.1, 4.75), (x1 + 3.6, y1 + 0.1, 4.75), (x1, y1 + 0.1, 5.4), (x1, y0 - 0.1, 5.4), "roof", TRIM, 1.0, 1, 0.1, 0.12)
    m.blk(x1 + 3.55, y0 - 0.12, 4.45, x1 + 3.7, y1 + 0.12, 4.85, "matte", ORG, "tdfblr")
    if lod:
        for i in range(docks + 1):
            y = y0 + i * w
            m.bar((x1 + 0.1, y, 7.0 if not -10.2 < y < 9.4 else 5.5), (x1 + 3.4, y, 4.85), 0.08, 0.08, "metal", 0x50585c)
        for i in range(docks):
            y = y0 + (i + 0.5) * w
            # Rubber cushions, a leveller plate, a number, a lamp.
            for s in (1, -1):
                m.blk(x1, y + s * 1.6 - 0.16, 0.6, x1 + 0.24, y + s * 1.6 + 0.16, 1.1, "matte", 0x1e1f20, "tfblr")
                m.blk(x1, y + s * 1.95 - 0.13, 0, x1 + 1.6, y + s * 1.95 + 0.13, 0.35, "matte", YEL, "tfblr")
            m.blk(x1, y - 1.2, 1.02, x1 + 0.4, y + 1.2, 1.1, "metal", 0x6a7276, "tdfblr")
            if lod == CLOSE:
                m.text(str(docks - i), (x1 + 0.2, y, 4.62), 0.55, 0xf0ece0, deep=0.04)
            m.blk(x1 + 1.6, y - 0.6, 4.72, x1 + 2.0, y + 0.6, 4.8, "lamp", 0xb8b29a, "dfblr")
    # The sign.
    m.blk(x1 + 0.12, -20.8 - oy, 5.55, x1 + 0.34, -2.0 - oy, 7.35, "matte", TRIM, "tdfblr")
    m.text("FREIGHT DEPOT", (x1 + 0.4, -11.4 - oy, 6.45), 1.35, GLOW, "lamp", wide=16.4, deep=0.1)
    # --- the apron ---
    z = 0.03 if lod else 0.07
    gx = 24.6 - ox
    m.ground(x1, y0, gx + 0.4, y1, z, "asphalt", 0x666669, 2.8, 0.04)
    for i in range(docks + 1):
        y = y0 + i * w
        m.poly([(x1 + 0.4, y - 0.08, z + 0.03), (x1 + 12.0, y - 0.08, z + 0.03), (x1 + 12.0, y + 0.08, z + 0.03), (x1 + 0.4, y + 0.08, z + 0.03)], "paint", 0xe6b93a)
    # Lorries at the docks, nose out, and one on its way.
    for i, c, cab in ((0, 0xd8d4c6, 0x2f6590), (2, 0x3f7f5a, 0xd8d8d4), (3, 0xd8d4c6, 0xb8402c), (5, 0xb8622e, 0xe8e4d8), (6, 0x2f6590, 0xe0b23a), (8, 0xd8d4c6, 0x3f7f5a)):
        m.vehicle((x1 + 4.95, y0 + (i + 0.5) * w, z), 0.0, "lorry", c, cab, i)
    m.vehicle((14.6 - ox, -16.0 - oy, z), math.pi / 2 + 0.12, "lorry", 0xb0452f, 0xe8e4d8, 11)
    if lod:
        forklift(m, 11.6 - ox, 3.6 - oy, 2.5)
        for i in range(4):
            for j in range(2):
                m.box((11.8 - ox + i * 1.5, -31.6 - oy + j * 1.5, 0.6), (1.2, 1.2, 1.1), "matte", m.jit(0xa8825a, 0.12))
    # The gate office, barrier and fence.
    hx0, hx1, hy0, hy1 = 18.4 - ox, 23.6 - ox, -34.0 - oy, -27.4 - oy
    m.walls(hx0, hy0, hx1, hy1, 0, 3.6, lambda s, n: [(0.6, n - 0.6, 1.0, 2.5, "win", TRIM, 0.8, round(n / 1.4), 1)] if s != "l" else [(0.6, 1.7, 0.1, 2.5, "door", ORG), (2.4, n - 0.5, 1.0, 2.5, "win", TRIM, 0.8, 2, 1)], "concrete", 0xd8d2c2, 0.16)
    m.flat_roof(hx0, hy0, hx1, hy1, 3.1, 0xd8d2c2, 0.5)
    m.blk(hx0 - 0.08, hy0 - 0.08, 2.8, hx1 + 0.08, hy1 + 0.08, 3.1, "matte", ORG, "dfblr")
    if lod:
        m.ac((hx0 + 1.6, hy0 + 1.8, 3.1))
        fence(m, gx, -26.6 - oy, -15.6 - oy)
        fence(m, gx, -6.4 - oy, y1)
    for s, y in ((1, -15.0 - oy), (-1, -7.0 - oy)):
        m.blk(gx - 0.3, y - 0.3, 0, gx + 0.3, y + 0.3, 1.3, "matte", YEL, "tfblr")
        k = 6 if lod else 2
        for i in range(k):
            a, b = y + s * 3.8 * i / k, y + s * 3.8 * (i + 1) / k
            m.bar((gx, a, 1.05), (gx, b, 1.05), 0.1, 0.14, "matte", 0xc8352a if i % 2 else 0xf0ece0, True)
    return m.weather(1.2, streak=0.2, tone=0.12).finish(0.58, 2.8)


def yard(lod):
    """Origin 1 m in front of the middle and 24.6 m to its left."""
    m = M(lod, 102)
    ox, oy = 1.0, 24.6
    z = 0.03 if lod else 0.07
    x0, x1, y0, y1 = -23.0 - ox, 25.0 - ox, 12.2 - oy, 36.4 - oy
    m.ground(x0, y0, x1, y1, z, "concrete", 0x8d897f, 2.8, 0.05)
    r = m.r
    # --- stacks: four rows of long boxes, up to three high ---
    for j, y in enumerate((17.6, 20.4, 23.2, 26.0)):
        for i, x in enumerate((-16.4, -3.9)):
            for q in range([3, 2, 3, 1][(i + j) % 4]):
                container(m, x - ox + r.uniform(-0.12, 0.12), y - oy, z + q * 2.57, 12.0, BOXES[(i * 4 + j * 5 + q * 2) % 9], 0, 1 if (i + j) % 2 else -1)
    for j, (x, y, n) in enumerate(((8.6, 17.6, 2), (8.6, 20.4, 3), (8.6, 26.0, 1), (15.2, 17.6, 1), (15.2, 23.2, 2))):
        for q in range(n):
            container(m, x - ox, y - oy, z + q * 2.57, 6.0, BOXES[(j * 2 + q * 4 + 1) % 9], 0, 1)
    for i in range(6):
        for q in range([2, 1, 2, 1, 1, 2][i]):
            container(m, -19.6 + i * 6.7 - ox, 34.6 - oy, z + q * 2.57, 6.0, BOXES[(i * 4 + q * 3 + 2) % 9], 0, 1)
    # --- the travelling crane over the rows ---
    cx, ya, yb, h = 2.6 - ox, 14.6 - oy, 30.6 - oy, 12.6
    for y in (ya, yb):
        m.bar((x0 + 0.4, y, z + 0.06), (x1 - 0.4, y, z + 0.06), 0.16, 0.12, "metal", 0x5a5450)
        m.bar((x0 + 0.4, y, z + 0.01), (x1 - 0.4, y, z + 0.01), 0.9, 0.05, "concrete", 0xb0aa9c)
        s = 1 if y == ya else -1
        for d in (-3.0, 3.0):
            m.bar((cx + d, y, 0.7), (cx + d * 0.62, y + s * 0.4, h), 0.5, 0.55, "matte", YEL)
        m.bar((cx - 3.6, y, 0.65), (cx + 3.6, y, 0.65), 0.5, 0.5, "matte", YEL, True)
        m.bar((cx - 2.3, y + s * 0.22, h * 0.52), (cx + 2.3, y + s * 0.22, h * 0.52), 0.3, 0.36, "matte", YEL)
        if lod:
            m.bar((cx - 2.9, y + s * 0.03, 1.0), (cx + 2.2, y + s * 0.22, h * 0.5), 0.2, 0.2, "matte", YEL)
            for d in (-3.2, -2.4, 2.4, 3.2):
                m.tube((cx + d, y - 0.12, 0.42), (cx + d, y + 0.12, 0.42), 0.32, "metal", 0x3a3d40, sides=8 if lod < CLOSE else 14)
            # Black and yellow bands on the feet.
            for i in range(6):
                m.blk(cx - 3.6 + i * 1.25, y - 0.27, 0.42, cx - 3.0 + i * 1.25, y + 0.27, 0.92, "matte", 0x1e1f20, "tfblr")
    for d in (-1.7, 1.7):
        m.bar((cx + d, ya - 2.4, h + 0.3), (cx + d, yb + 2.4, h + 0.3), 0.55, 1.1, "matte", YEL, True)
    if lod:
        for d in (-2.15, 2.15):
            m.rail([(cx + d, ya - 2.3, h + 0.75), (cx + d, yb + 2.3, h + 0.75)], 1.0, 0x50585c, 2.0)
        m.text("30 t", (cx - 2.0, (ya + yb) / 2, h + 0.3), 0.8, 0x1e1f20, turn=math.pi, deep=0.03)
        m.text("30 t", (cx + 2.0, (ya + yb) / 2, h + 0.3), 0.8, 0x1e1f20, deep=0.03)
    # Its trolley, cab, ropes, and a box in the air.
    ty = 22.6 - oy
    m.blk(cx - 2.1, ty - 1.5, h + 0.85, cx + 2.1, ty + 1.5, h + 1.9, "matte", 0xc8c4b8, "tdfblr")
    m.blk(cx + 2.1, ty + 2.2, h - 2.3, cx + 3.9, ty + 4.0, h - 0.3, "matte", 0xd8d4c8, "tdblr")
    m.poly([(cx + 3.92, ty + 2.35, h - 1.9), (cx + 3.92, ty + 3.85, h - 1.9), (cx + 3.92, ty + 3.85, h - 0.6), (cx + 3.92, ty + 2.35, h - 0.6)], "glass", GLASS[0])
    low = 8.9
    t = 0.07 if lod else 0.12
    for a in (-1.6, 1.6):
        for d in (-0.7, 0.7):
            m.bar((cx + a, ty + d, low + 2.9), (cx + a * 0.8, ty + d, h + 0.9), t, t, "metal", 0x2c2e30)
    m.blk(cx - 2.9, ty - 1.1, low + 2.58, cx + 2.9, ty + 1.1, low + 2.92, "matte", ORG, "tdfblr")
    container(m, cx, ty, low, 6.0, 0x2f6590, 0, 1)
    # Masts with lights at two corners, a fence, tyres, bay lines.
    for x, y in ((-21.6, 13.6), (23.4, 31.8)):
        m.rod((x - ox, y - oy, 0), (x - ox, y - oy, 14.6), 0.16, "metal", 0x9aa0a2, r2=0.1)
        for q in range(4):
            a = q * math.pi / 2 + 0.6
            m.box((x - ox + 0.7 * math.cos(a), y - oy + 0.7 * math.sin(a), 14.6), (0.5, 0.8, 0.3), "lamp", 0xb8b29a, turn=(0, 0, a))
    if lod:
        for px, py, k in ((22.4, 14.2, 5), (23.5, 14.7, 3)):
            for i in range(k):
                m.lathe([(0.5, 0), (0.5, 0.26), (0.28, 0.26), (0.28, 0)], "matte", 0x232425, at=(px - ox, py - oy, z + i * 0.26), sides=9 if lod == NEAR else 18)
        fence(m, 24.8 - ox, 12.6 - oy, 36.2 - oy)
        for x in (-22.8, -10.2, 2.4, 12.0, 18.6):
            m.poly([(x - 0.07 - ox, 16.2 - oy, z + 0.02), (x + 0.07 - ox, 16.2 - oy, z + 0.02), (x + 0.07 - ox, 27.4 - oy, z + 0.02), (x - 0.07 - ox, 27.4 - oy, z + 0.02)], "paint", 0xe6b93a)
    return m.weather(1.0, streak=0.22, tone=0.12).finish(0.56, 2.6)


if __name__ == "__main__":
    make("landmark_depot", shed)
    make("landmark_depot_yard", yard)
