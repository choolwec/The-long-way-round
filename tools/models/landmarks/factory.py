"""The factory: landmark_factory (the long hall with its sawtooth roof and the furnace house), landmark_factory_yard (three chimneys, tanks and pipes on the left)
and landmark_factory_front (offices, gate and lorries). Made for a plot 56 m deep and 74 m wide.
The chimneys stand where the game lets smoke rise: 21, 15 and 9 m behind the middle, 31.45 m to the left, 43.7, 39.7 and 35.7 m high."""
from lib import *

SHEET, TRIM, BRICK, RUST, YEL = 0x8f9a9c, 0x3f5866, 0x935640, 0x8a4c30, 0xe0b23a


def cladding(m, o, u, long, z0, z1, col, ops=(), step=1.15):
    """Upright sheets of slightly different age, with openings of the usual kinds laid over them."""
    ux, uy = u
    nx, ny = uy, -ux
    def P(a, z, d=0.0):
        return (o[0] + ux * a + nx * d, o[1] + uy * a + ny * d, z)
    n = max(1, round(long / (step if m.lod else step * 5)))
    rows = [z0, z1] if m.lod == FAR or z1 - z0 < 3 else [z0, z0 + 0.9, z1] if m.lod == NEAR else [z0, z0 + 0.7, z1 - 0.7, z1]
    for i in range(n):
        a, b = long * i / n, long * (i + 1) / n
        c = m.jit(col if m.r.random() > 0.08 else mix(col, RUST, 0.45), 0.07)
        if m.lod == CLOSE:
            mid = (a + b) / 2
            for p, q, d0, d1, k in ((a, mid - 0.12, 0, 0, 1.0), (mid - 0.12, mid, 0, 0.09, 0.9), (mid, mid + 0.12, 0.09, 0, 1.08)):
                m.sheet([[P(p, z, d0), P(q, z, d1)] for z in rows], "roof", shade(c, k))
            m.sheet([[P(mid + 0.12, z), P(b, z)] for z in rows], "roof", c)
        else:
            m.sheet([[P(a, z), P(b, z)] for z in rows], "roof", c)
    for op in ops:
        a0, a1, b0, b1, kind = op[:5]
        if m.lod == FAR:
            if kind in ("band", "gate"):
                m._flat(P, (a0, a1, b0, b1, *(("win", None, 0.4) if kind == "band" else ("door", op[7] if len(op) > 7 else TRIM))))
            else:
                m.poly([P(a0, b0, 0.05), P(a1, b0, 0.05), P(a1, b1, 0.05), P(a0, b1, 0.05)], "lamp", 0x5a2814)
            continue
        # A frame proud of the sheets, and what it holds.
        t, d = 0.18, 0.14
        fc = op[5] if len(op) > 5 and op[5] is not None else TRIM
        for p0, p1, q0, q1 in ((a0 - t, a0, b0, b1 + t), (a1, a1 + t, b0, b1 + t), (a0, a1, b1, b1 + t)):
            m.poly([P(p0, q0, d), P(p1, q0, d), P(p1, q1, d), P(p0, q1, d)], "matte", fc)
        m.poly([P(a0 - t, b1 + t, d), P(a1 + t, b1 + t, d), P(a1 + t, b1 + t), P(a0 - t, b1 + t)], "matte", fc)
        m.poly([P(a0 - t, b1 + t, d), P(a0 - t, b1 + t), P(a0 - t, b0), P(a0 - t, b0, d)], "matte", fc)
        m.poly([P(a1 + t, b0, d), P(a1 + t, b0), P(a1 + t, b1 + t), P(a1 + t, b1 + t, d)], "matte", fc)
        if kind == "band":
            k = max(1, round((a1 - a0) / 1.5))
            for i in range(k):
                p, q = lerp(a0, a1, i / k), lerp(a0, a1, (i + 1) / k)
                mm, c = m._pane(op[6] if len(op) > 6 else 0.4)
                m.poly([P(p + 0.04, b0, 0.11), P(q - 0.04, b0, 0.11), P(q - 0.04, b1, 0.11), P(p + 0.04, b1, 0.11)], mm, c)
            m.poly([P(a0, b0, 0.105), P(a1, b0, 0.105), P(a1, b1, 0.105), P(a0, b1, 0.105)], "matte", fc)
            m.poly([P(a0 - t, b0 - 0.15, 0.16), P(a1 + t, b0 - 0.15, 0.16), P(a1 + t, b0, 0.16), P(a0 - t, b0, 0.16)], "matte", fc)
        elif kind == "gate":
            c = op[7] if len(op) > 7 else TRIM
            k = 8 if m.lod == NEAR else 18
            for i in range(k):
                q0, q1 = lerp(b0, b1, i / k), lerp(b0, b1, (i + 1) / k)
                m.poly([P(a0, q0, 0.11), P(a1, q0, 0.11), P(a1, q1, 0.07), P(a0, q1, 0.07)], "metal", shade(c, 1.05 if i % 2 else 0.92))
        elif kind == "fire":
            # A look at the furnaces: bright low down, dark under the roof, with a frame before it.
            mid = lerp(b0, b1, 0.45)
            m.poly([P(a0, b0, 0.1), P(a1, b0, 0.1), P(a1, mid, 0.1), P(a0, mid, 0.1)], "lamp", [0x8a4a1c, 0x8a4a1c, 0x6a2c12, 0x6a2c12])
            m.poly([P(a0, mid, 0.1), P(a1, mid, 0.1), P(a1, b1, 0.1), P(a0, b1, 0.1)], "lamp", [0x6a2c12, 0x6a2c12, 0x1e1210, 0x1e1210])
            for i in range(1, 4):
                a = lerp(a0, a1, i / 4)
                m.poly([P(a - 0.1, b0, 0.13), P(a + 0.1, b0, 0.13), P(a + 0.1, b1, 0.13), P(a - 0.1, b1, 0.13)], "metal", 0x2c3236)
            m.poly([P(a0, mid - 0.1, 0.13), P(a1, mid - 0.1, 0.13), P(a1, mid + 0.1, 0.13), P(a0, mid + 0.1, 0.13)], "metal", 0x2c3236)


def hall(lod):
    """Seven teeth side by side over the hall, and the furnace house at its back."""
    m = M(lod, 91)
    x0, x1, y0, y1, h = -26.6, 9.4, -36.0, 12.6, 8.2
    teeth = 8
    w = (y1 - y0) / teeth
    rise = 3.7
    # A brick foot, then sheets.
    m.walls(x0, y0, x1, y1, 0, 2.4, None, "concrete", BRICK, 0.2, only="fbr")
    band = lambda n: [(i * w + 0.9, (i + 1) * w - 0.9, 5.0, 6.7, "band", TRIM, 0.45) for i in range(teeth)]
    f = [(2.0, 7.4, 0.0, 5.0, "gate", YEL, 0, 0x2f6a78), (20.4, 25.8, 0.0, 5.0, "gate", YEL, 0, 0x2f6a78), (27.0, 32.4, 0.0, 5.0, "fire", YEL)]
    f += [(8.8 + i * 3.7, 11.8 + i * 3.7, 3.2, 5.0, "band", TRIM, 0.5) for i in range(3)] + [(34 + i * 3.7, 37 + i * 3.7, 3.2, 5.0, "band", TRIM, 0.5) for i in range(3)]
    e = 0.03
    m.blk(x1, y0, 2.35, x1 + 0.12, y1, 2.5, "concrete", 0xc0b6a2, "tdflr")
    cladding(m, (x1 + e, y0), (0, 1), y1 - y0, 2.4, h, SHEET, f)
    cladding(m, (x0 - e, y1), (0, -1), y1 - y0, 2.4, h, SHEET, band(0))
    cladding(m, (x0, y0 - e), (1, 0), x1 - x0, 2.4, h, SHEET, [(1.5 + i * 5.8, 6.0 + i * 5.8, 4.2, 6.2, "band", TRIM, 0.45) for i in range(6)])
    cladding(m, (x1, y1 + e), (-1, 0), x1 - x0, 0, h, SHEET, [(2.0 + i * 5.8, 6.5 + i * 5.8, 5.0, 6.6, "band", TRIM, 0.45) for i in range(4)])
    # The teeth: glass to the south, sheets up to it from the north.
    n = 34 if lod == CLOSE else 24 if lod else 6
    for t in range(teeth):
        a, b = y0 + t * w, y0 + (t + 1) * w
        ridge = a + 0.55
        for i in range(n):
            p, q = lerp(x0 - 0.3, x1 + 0.3, i / n), lerp(x0 - 0.3, x1 + 0.3, (i + 1) / n)
            rows = 3 if lod else 1
            base = m.jit(0x84847e if m.r.random() > 0.1 else mix(0x84847e, RUST, 0.45), 0.08)
            for j in range(rows):
                v0, v1 = j / rows, (j + 1) / rows
                lift = 0.05 * (rows - 1 - j)
                yy0, yy1 = lerp(b + 0.1, ridge, v0), lerp(b + 0.1, ridge, v1)
                zz0, zz1 = lerp(h + 0.1, h + rise, v0) + lift, lerp(h + 0.1, h + rise, v1) + lift
                m.poly([(q, yy0, zz0), (p, yy0, zz0), (p, yy1, zz1), (q, yy1, zz1)], "roof", m.jit(base, 0.05))
                if lod == CLOSE:
                    m.poly([(p - 0.04, yy0, zz0), (p - 0.04, yy1, zz1), (p, yy1, zz1 + 0.06), (p, yy0, zz0 + 0.06)], "roof", shade(base, 1.1))
                    m.poly([(p, yy0, zz0 + 0.06), (p, yy1, zz1 + 0.06), (p + 0.04, yy1, zz1), (p + 0.04, yy0, zz0)], "roof", shade(base, 0.8))
        k = 12 if lod else 3
        for i in range(k):
            p, q = lerp(x0 + 0.2, x1 - 0.2, i / k), lerp(x0 + 0.2, x1 - 0.2, (i + 1) / k)
            mm, c = m._pane(0.55)
            m.poly([(p + 0.06, a + 0.12, h + 0.55), (q - 0.06, a + 0.12, h + 0.55), (q - 0.06, ridge - 0.02, h + rise - 0.25), (p + 0.06, ridge - 0.02, h + rise - 0.25)], mm, c)
            if lod:
                for s in (1, 2):
                    x = lerp(p, q, s / 3)
                    if lod == NEAR:
                        m.poly([(x - 0.03, a + 0.09, h + 0.55), (x + 0.03, a + 0.09, h + 0.55), (x + 0.03, ridge - 0.06, h + rise - 0.25), (x - 0.03, ridge - 0.06, h + rise - 0.25)], "matte", 0xd8d8d0)
                        continue
                    m.bar((x, a + 0.1, h + 0.55), (x, ridge - 0.04, h + rise - 0.25), 0.05, 0.05, "matte", 0xd8d8d0)
        m.poly([(x0, a, h), (x1, a, h), (x1, ridge, h + rise), (x0, ridge, h + rise)], "matte", 0xc9c9c0)
        # The ends of the tooth.
        for x, s in ((x1 + e, 1), (x0 - e, -1)):
            pts = [(x, a, h), (x, b, h), (x, ridge, h + rise)]
            if lod:
                mid = (x, a + w * 0.38, h + rise * 0.36)
                for i in range(3):
                    q = [pts[i], pts[(i + 1) % 3], mid]
                    m.poly(q[::s], "roof", mix(SHEET, 0xffffff, 0.08))
                for p, q in ((pts[1], pts[2]), (pts[0], pts[2])):
                    m.bar((x + s * 0.06, *p[1:]), (x + s * 0.06, *q[1:]), 0.12, 0.26, "matte", TRIM)
            else:
                m.poly(pts[::s], "roof", SHEET)
        # The gutter.
        if lod:
            m.bar((x0 - 0.3, b, h + 0.12), (x1 + 0.3, b, h + 0.12), 0.35, 0.12, "metal", 0x6a7276)
            if t % 2:
                m.lathe([(0.4, 0), (0.4, 0.8), (0.65, 0.85), (0, 1.25)], "metal", 0x9aa0a2, at=(-4.0 - t, (a + b) / 2 + 0.6, h + 1.3), sides=8)
                m.lathe([(0.4, 0), (0.4, 0.8), (0.65, 0.85), (0, 1.25)], "metal", 0x9aa0a2, at=(-18.0 + t, (a + b) / 2 + 0.6, h + 1.3), sides=8)
    m.poly([(x0, y1, h), (x1, y1, h), (x1, y1 - 0.01, h + 0.4), (x0, y1 - 0.01, h + 0.4)][::-1], "matte", TRIM)
    # Name along the front.
    m.blk(x1 + 0.1, -19.6, 6.0, x1 + 0.35, -3.6, 7.9, "matte", TRIM, "tdfblr")
    m.text("WORKS", (x1 + 0.4, -11.6, 6.95), 1.7, GLOW, "lamp", wide=9.4, deep=0.12)
    # --- the furnace house: tall, sheeted, with a glow in it ---
    fx0, fx1, fy0, fy1, fh = -25.4, -12.6, -2.6, 9.6, 21.0
    for o, u, n in (((fx1, fy0), (0, 1), fy1 - fy0), ((fx0, fy1), (0, -1), fy1 - fy0), ((fx1, fy1), (-1, 0), fx1 - fx0), ((fx0, fy0), (1, 0), fx1 - fx0)):
        cladding(m, o, u, n, h - 0.6, fh, 0x7d6a5c, [(1.2, n - 1.2, 12.4, 13.6, "band", TRIM, 0.8), (1.2, n / 2 - 0.5, 16.4, 18.4, "fire", TRIM), (n / 2 + 0.5, n - 1.2, 16.4, 18.4, "band", TRIM, 0.6)])
    m.gable(fx0, fy0, fx1, fy1, fh, 1.9, 0x6e5a4c, 0.5, "x", 1.1, 2, 0.15, wall=0x7d6a5c, wmat="roof")
    m.blk(fx0 + 1.5, (fy0 + fy1) / 2 - 1.1, fh + 1.2, fx1 - 1.5, (fy0 + fy1) / 2 + 1.1, fh + 3.1, "roof", 0x6a6a66, "fblr")
    m.gable(fx0 + 1.5, (fy0 + fy1) / 2 - 1.1, fx1 - 1.5, (fy0 + fy1) / 2 + 1.1, fh + 3.1, 0.6, 0x6e5a4c, 0.4, "x", 1.4, 1, 0.1)
    if lod:
        for z in (10.8, 14.8):
            m.blk(fx1, fy0 - 0.2, z, fx1 + 1.1, fy1 + 0.2, z + 0.1, "metal", 0x6a7276, "tdfblr")
            m.rail([(fx1 + 1.05, fy0 - 0.2, z + 0.1), (fx1 + 1.05, fy1 + 0.2, z + 0.1)], 1.0, YEL, 1.7)
        # Stairs up the front in flights.
        for i in range(3):
            y = (fy0, fy1)[i % 2]
            a, b = (fx1 + 0.6, lerp(fy0, fy1, 0.1 if i % 2 == 0 else 0.9), 9.2 + i * 3.2), (fx1 + 0.6, lerp(fy0, fy1, 0.9 if i % 2 == 0 else 0.1), 12.4 + i * 3.2)
            m.bar(a, b, 0.8, 0.14, "metal", 0x7a8286)
            m.rail([(a[0] + 0.4, a[1], a[2]), (b[0] + 0.4, b[1], b[2])], 0.95, YEL, 1.6)
        for x in (fx0, fx1):
            for y in (fy0, fy1):
                m.bar((x, y, h), (x, y, fh), 0.35, 0.35, "metal", TRIM)
    m.weather(1.3, streak=0.22, tone=0.14)
    m.shift(8.6, 11.7)
    return m.finish(0.58, 3.0)


def yard(lod):
    """Origin 26 m to the left of the middle of the plot."""
    m = M(lod, 92)
    Y = 26.0
    n = (7, 12, 32)[lod]
    m.ground(-28.4, -12.6, 28.6, 12.2, 0.03 if lod else 0.07, "concrete", 0x7f7a70, 2.8, 0.05)
    # --- chimneys: brick below, pale rings and red bands at the top, a little narrower as they rise ---
    for i, (x, h) in enumerate(((-21.0, 43.7), (-15.0, 39.7), (-9.0, 35.7))):
        y = 31.45 - Y
        r0, r1 = 1.75, 1.05
        def R(z):
            return lerp(r0, r1, z / h)
        m.blk(x - 2.3, y - 2.3, 0, x + 2.3, y + 2.3, 2.6, "concrete", BRICK, "fblr", 0xb0a690)
        m.blk(x - 2.45, y - 2.45, 2.6, x + 2.45, y + 2.45, 2.95, "concrete", 0xc0b6a2, "tdfblr")
        k = 14 if lod == CLOSE else 7 if lod else 3
        for j in range(k):
            z0, z1 = lerp(2.9, h - 9, j / k), lerp(2.9, h - 9, (j + 1) / k)
            m.lathe([(R(z0), z0), (R(z1), z1)], "concrete", m.jit(0xa86a50, 0.07), at=(x, y, 0), sides=n)
            if lod == CLOSE and j or lod and j % 2:
                m.lathe([(R(z0) + 0.05, z0 - 0.09), (R(z0) + 0.05, z0 + 0.09)], "metal", 0x4a4440, at=(x, y, 0), sides=n)
        for j in range(6):
            z0, z1 = h - 9 + j * 1.5, h - 9 + (j + 1) * 1.5
            m.lathe([(R(z0), z0), (R(z1), z1)], "matte", 0xc03a28 if j % 2 else 0xe6e0d2, at=(x, y, 0), sides=n)
        m.lathe([(r1, h - 0.9), (r1 + 0.28, h - 0.6), (r1 + 0.28, h), (r1 - 0.3, h), (r1 - 0.35, h - 1.6)], "concrete", 0x57504a, at=(x, y, 0), sides=n)
        m.poly([(x + (r1 - 0.33) * math.cos(q / 8 * math.tau), y + (r1 - 0.33) * math.sin(q / 8 * math.tau), h - 1.4) for q in range(8)], "matte", 0x141312)
        if lod:
            for q in range(3):
                a = q * 2.09 + 0.5
                m.box((x + (r1 + 0.4) * math.cos(a), y + (r1 + 0.4) * math.sin(a), h - 0.3), (0.28, 0.28, 0.34), "lamp", 0xc02a1c)
            # A ladder with hoops, on the side of the yard.
            for s in (-0.22, 0.22):
                m.bar((x + s, y - R(3) - 0.2, 3.0), (x + s, y - R(h) - 0.2, h - 0.6), 0.05, 0.05, "metal", 0x4a4e50)
            k = 12 if lod == NEAR else 60
            for q in range(k):
                z = lerp(3.4, h - 1, q / k)
                m.bar((x - 0.22, y - R(z) - 0.2, z), (x + 0.22, y - R(z) - 0.2, z), 0.04, 0.04, "metal", 0x4a4e50)
            m.lathe([(R(h * 0.62) + 0.05, h * 0.62 - 0.1), (R(h * 0.62) + 0.95, h * 0.62), (R(h * 0.62) + 0.95, h * 0.62 + 0.1), (R(h * 0.62), h * 0.62 + 0.1)], "metal", 0x6a7276, at=(x, y, 0), sides=n)
            ring = [(x + (R(h * 0.62) + 0.9) * math.cos(q / 10 * math.tau), y + (R(h * 0.62) + 0.9) * math.sin(q / 10 * math.tau), h * 0.62 + 0.1) for q in range(11)]
            m.rail(ring if lod == CLOSE else ring[::2], 1.0, YEL, 1.2)
    # --- the flue: a great duct on trestles from the furnace house to the chimneys ---
    y0 = -13.4
    side = (5, 10, 20)[lod]
    duct = [(-19.0, y0, 11.0), (-19.0, -5.2, 11.0), (-18.0, -2.6, 9.6), (-15.0, 0.6, 7.4)]
    m.sweep(duct, 1.25, "metal", 0x8d8478, sides=side)
    m.sweep([(-22.0, 0.6, 7.4), (-8.0, 0.6, 7.4)], 1.05, "metal", 0x8d8478, sides=side)
    for x in (-21.0, -15.0, -9.0):
        m.sweep([(x, 0.6, 7.4), (x, 2.4, 7.4), (x, 4.6, 7.4)], 0.85, "metal", 0x877e72, sides=side)
    if lod:
        for p, q in zip(duct, duct[1:]):
            p, q = Vector(p), Vector(q)
            d = (q - p).normalized() * 0.09
            for t in (0.3, 0.75):
                c = p.lerp(q, t)
                m.tube(c - d, c + d, 1.38, "metal", 0x5a5650, sides=side)
        for x in (-22, -18, -12, -8):
            for s in (-0.9, 0.9):
                m.bar((x, 0.6 + s * 1.3, 0), (x, 0.6 + s, 6.6), 0.16, 0.16, "metal", TRIM)
            m.bar((x, -0.6, 6.5), (x, 1.8, 6.5), 0.2, 0.2, "metal", TRIM)
            m.bar((x, -0.5, 0.4), (x, 1.5, 6.2), 0.08, 0.08, "metal", TRIM)
    for y in (-9.4,):
        for s in (-1.4, 1.4):
            m.bar((-19 + s * 1.2, y, 0), (-19 + s, y, 10.2), 0.2, 0.2, "metal", TRIM)
        m.bar((-20.6, y, 9.8), (-17.4, y, 9.8), 0.25, 0.25, "metal", TRIM)
    # --- tanks ---
    for i, (x, y, r, h, c) in enumerate(((3.2, 5.4, 4.6, 8.6, 0xd6d2c6), (13.8, 6.0, 4.2, 7.4, 0xc4bfb0), (22.6, 7.0, 3.2, 10.0, 0x7f9aa0))):
        k = 5 if lod == CLOSE else 4 if lod else 2
        for j in range(k):
            z0, z1 = h * j / k, h * (j + 1) / k
            m.lathe([(r, z0), (r, z1)], "metal", m.jit(mix(c, RUST, 0.25 if j == 0 else 0), 0.04), at=(x, y, 0), sides=n)
            if lod and j:
                m.lathe([(r + 0.04, z0 - 0.06), (r + 0.04, z0 + 0.06)], "metal", shade(c, 0.8), at=(x, y, 0), sides=n)
        m.lathe([(r + 0.12, h - 0.15), (r + 0.12, h + 0.05), (r * 0.5, h + 0.55), (0, h + 0.75)], "metal", shade(c, 0.95), at=(x, y, 0), sides=n)
        if lod:
            top = [(x + (r - 0.1) * math.cos(q / 14 * math.tau), y + (r - 0.1) * math.sin(q / 14 * math.tau), h + 0.1) for q in range(15)]
            m.rail(top if lod == CLOSE else top[::2], 0.95, YEL, 2.2)
            # A stair winding up the side.
            k = 22 if lod == NEAR else 44
            outer = []
            for q in range(k):
                a = -2.4 + q / k * 2.7
                z = h * (q + 1) / k
                c0, s0 = math.cos(a), math.sin(a)
                c1, s1 = math.cos(a + 2.7 / k), math.sin(a + 2.7 / k)
                m.poly([(x + r * c0, y + r * s0, z), (x + (r + 0.8) * c0, y + (r + 0.8) * s0, z), (x + (r + 0.8) * c1, y + (r + 0.8) * s1, z), (x + r * c1, y + r * s1, z)], "metal", 0x6a7276)
                m.poly([(x + r * c0, y + r * s0, z - h / k), (x + (r + 0.8) * c0, y + (r + 0.8) * s0, z - h / k), (x + (r + 0.8) * c0, y + (r + 0.8) * s0, z), (x + r * c0, y + r * s0, z)][::-1], "metal", 0x565e62)
                if q % 4 == 0 or q == k - 1:
                    outer.append((x + (r + 0.78) * c0, y + (r + 0.78) * s0, z))
            m.rail(outer, 0.95, YEL, 9)
        m.lathe([(r + 0.35, 0), (r + 0.35, 0.25), (r, 0.25)], "concrete", 0xa8a294, at=(x, y, 0), sides=n)
    # A low wall round the tanks, as the law asks.
    for a, b in (((-3.0, 11.4), (27.6, 11.4)), ((27.6, 11.4), (27.6, -0.6)), ((27.6, -0.6), (-3.0, -0.6)), ((-3.0, -0.6), (-3.0, 11.4))):
        m.bar((*a, 0.35), (*b, 0.35), 0.25, 0.7, "concrete", 0xb4ad9e, True)
    # --- the pipe rack between hall and tanks ---
    xs = [-14 + i * 6.2 for i in range(7)]
    pipes = [(-0.9, 0.24, 0xb0b4b4), (-0.35, 0.18, 0xb8452f), (0.1, 0.16, 0x3f7f58), (0.5, 0.2, 0xe0b23a), (0.95, 0.14, 0x3f6f9a)]
    py = -5.0
    for x in xs if lod else xs[::2]:
        for s in (-1.2, 1.2):
            m.bar((x, py + s, 0), (x, py + s, 5.6), 0.2, 0.2, "metal", TRIM)
        for z in (4.3, 5.5):
            m.bar((x, py - 1.35, z), (x, py + 1.35, z), 0.18, 0.2, "metal", TRIM)
    for z in (4.55, 5.75):
        for y, r, c in pipes if lod else pipes[::2]:
            rr = r if lod else r * 1.5
            m.tube((xs[0] - 1, py + y, z + r), (xs[-1] + 1, py + y, z + r), rr, "metal", c if z > 5 else shade(c, 0.85), sides=(4, 6, 12)[lod])
    if lod:
        for (x, y, r, h), c in zip(((3.2, 5.4, 4.6, 8.6), (13.8, 6.0, 4.2, 7.4), (22.6, 7.0, 3.2, 10.0)), (0xb0b4b4, 0xb8452f, 0xe0b23a)):
            m.sweep([(x - 1, py + 0.6, 5.9), (x - 1, py + 0.6, 6.7), (x - 1, y - r - 0.9, 6.7), (x - 1, y - r - 0.9, 1.0), (x - 1, y - r + 0.4, 1.0)], 0.16, "metal", c, sides=5 if lod == NEAR else 10)
    # Heaps of ore and slag, and copper plates stacked for the road.
    for x, y, r, h, c in ((-24.6, -7.8, 3.3, 2.5, 0x4a4540), (-9.8, -9.6, 2.6, 1.9, 0x5f7a5e), (-3.8, -9.2, 2.8, 2.2, 0x6e4a38)):
        k = (6, 12, 24)[lod]
        rings = [[(x + r * q * (1 + 0.14 * noise.noise(Vector((i * 1.3, q * 3, x)))) * math.cos(i % k / k * math.tau), y + r * q * (1 + 0.14 * noise.noise(Vector((i % k * 1.3, q * 3, x)))) * math.sin(i % k / k * math.tau), h * (1 - q) ** 0.85) for i in range(k + 1)] for q in (1.0, 0.7, 0.38, 0.03)]
        m.sheet(rings, "dirt", lambda i, j, c=c: m.jit(c, 0.14))
    for i in range(4):
        for j in range(2):
            for q in range(3 if lod else 1):
                x, y = 6 + i * 2.6, -10.6 + j * 2.0
                hh = 0.32 if lod else 1.0
                m.box((x + m.r.uniform(-0.05, 0.05), y, 0.12 + (q + 0.5) * hh), (2.0, 1.4, hh - 0.04), "metal", m.jit(0xb8683a, 0.1))
    return m.weather(1.6, streak=0.22, tone=0.13).finish(0.56, 2.8)


def front(lod):
    """Origin 20.5 m in front of the middle and 12 m to its right."""
    m = M(lod, 93)
    ox, oy = 20.5, -12.0
    z = 0.03 if lod else 0.07
    x0, x1 = 9.8 - ox, 30.0 - ox
    m.ground(x0, -38.0 - oy, x1, 13.0 - oy, z, "asphalt", 0x69686a, 2.8, 0.04)
    # --- offices at the right end: two floors, bricks and long windows ---
    ax0, ax1, ay0, ay1, S = 13.4 - ox, 26.4 - ox, -37.4 - oy, -24.6 - oy, 3.5
    def ops(s, n):
        out = [(0.7, n - 0.7, S + 1.0, S + 2.6, "win", 0x3a4246, 0.6, round((n - 1.4) / 1.4), 1)]
        if s == "l":
            return out + [(1.0, 5.2, 1.0, 2.6, "win", 0x3a4246, 0.6, 3, 1), (n / 2, n / 2 + 2.2, 0.1, 2.7, "door", TRIM), (n - 4.6, n - 0.8, 1.0, 2.6, "win", 0x3a4246, 0.6, 3, 1)]
        return out + [(0.7, n - 0.7, 1.0, 2.6, "win", 0x3a4246, 0.5, round((n - 1.4) / 1.4), 1)]
    m.walls(ax0, ay0, ax1, ay1, 0, 2 * S + 0.7, ops, "concrete", 0xa0604a, 0.2)
    m.flat_roof(ax0, ay0, ax1, ay1, 2 * S - 0.1, 0xb0a690, 0.8)
    for zz in (S - 0.15, 2 * S - 0.25):
        m.blk(ax0 - 0.12, ay0 - 0.12, zz, ax1 + 0.12, ay1 + 0.12, zz + 0.32, "concrete", 0xd8cfb8, "tdfblr" if zz < S else "dfblr")
    if lod:
        m.blk(ax0 + 5.6, ay1, 2.85, ax0 + 9.8, ay1 + 1.8, 3.0, "concrete", 0xd8cfb8, "tdfblr")
        for x in (ax0 + 5.9, ax0 + 9.5):
            m.rod((x, ay1 + 1.6, 0), (x, ay1 + 1.6, 2.9), 0.07, "metal", 0xd8d8d0)
        for i in range(4):
            m.ac((ax0 + 2.5 + i * 2.6, ay0 + 3.0, 2 * S - 0.1))
        m.panels(ax0 + 1.4, ay0 + 5.2, ax1 - 1.4, ay1 - 1.6, 2 * S - 0.1)
    # --- the water tower ---
    tx, ty, th = 24.2 - ox, 9.4 - oy, 13.0
    legs = [(tx + sx * 1.9, ty + sy * 1.9) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    tops = [(tx + sx * 1.4, ty + sy * 1.4) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        m.bar((*legs[i], 0), (*tops[i], th), 0.24, 0.24, "metal", TRIM)
        for q in range(3 if lod else 1):
            a, b = q / (3 if lod else 1), (q + 1) / (3 if lod else 1)
            f = lambda k, t: (lerp(legs[k][0], tops[k][0], t), lerp(legs[k][1], tops[k][1], t), th * t)
            m.bar(f(i, a), f(j, b), 0.1, 0.1, "metal", TRIM)
            if lod:
                m.bar(f(j, a), f(i, b), 0.1, 0.1, "metal", TRIM)
                m.bar(f(i, b), f(j, b), 0.12, 0.12, "metal", TRIM)
    n = (8, 16, 32)[lod]
    m.lathe([(0.3, -1.2), (2.3, 0.0), (2.5, 0.5), (2.5, 3.6), (2.65, 3.65), (1.4, 4.6), (0, 5.0)], "metal", 0xd8d4c6, at=(tx, ty, th), sides=n)
    m.lathe([(2.53, 1.4), (2.53, 2.7)], "matte", RUST, at=(tx, ty, th), sides=n)
    if lod:
        m.rod((tx, ty, 0), (tx, ty, th - 1.0), 0.2, "metal", 0x9aa0a2)
        m.lathe([(2.4, 0.0), (3.2, 0.0), (3.2, 0.1), (2.4, 0.1)], "metal", 0x6a7276, at=(tx, ty, th + 0.3), sides=n)
        m.rail([(tx + 3.15 * math.cos(q / 12 * math.tau), ty + 3.15 * math.sin(q / 12 * math.tau), th + 0.4) for q in range(13)], 0.95, YEL, 2)
    # --- gate house, barriers, fence ---
    gx = 29.0 - ox
    gy = -4.0 - oy
    m.walls(gx - 2.4, gy - 1.4, gx - 0.2, gy + 1.4, 0, 2.8, lambda s, n: [(0.35, n - 0.35, 1.0, 2.3, "win", WHITE, 1.0, 2, 1)], "concrete", 0xd8cfb8, 0.12)
    m.blk(gx - 2.8, gy - 1.8, 2.8, gx + 0.2, gy + 1.8, 3.0, "roof", TRIM, "tdfblr")
    for s in (1, -1):
        y0 = gy + s * 1.9
        m.blk(gx - 1.5, y0 - 0.2, 0, gx - 1.1, y0 + 0.2, 1.1, "matte", YEL, "tfblr")
        k = 8 if lod else 2
        for i in range(k):
            a, b = y0 + s * 6.4 * i / k, y0 + s * 6.4 * (i + 1) / k
            m.bar((gx - 1.3, a, 1.0), (gx - 1.3, b, 1.0), 0.1, 0.14, "matte", 0xc8352a if i % 2 else 0xf0ece0, True)
    def fence(a, b):
        k = max(1, round(abs(b - a) / 2.6))
        for i in range(k + 1):
            y = lerp(a, b, i / k)
            m.bar((gx, y, 0), (gx, y, 2.2), 0.09, 0.09, "metal", 0x9aa0a2)
        for zz in (0.25, 1.15, 2.1):
            m.bar((gx, a, zz), (gx, b, zz), 0.05, 0.05, "metal", 0x9aa0a2)
        if lod == CLOSE:
            for i in range(int(abs(b - a) / 0.4)):
                y = lerp(a, b, i / int(abs(b - a) / 0.4))
                m.bar((gx, y, 0.2), (gx, y, 2.1), 0.02, 0.02, "metal", 0x9aa0a2)
    if lod:
        fence(-37.6 - oy, gy - 9.0)
        fence(gy + 9.0, 12.6 - oy)
    m.hedge((gx - 0.9, -23.6 - oy), (gx - 0.9, gy - 9.5), 0.8, 0.9)
    # Lorries, marks on the ground, lamp masts.
    m.vehicle((17.6 - ox, -14.6 - oy, z), math.pi, "lorry", 0xc9c4b6, 0x2f6a78, 3)
    m.vehicle((21.4 - ox, 1.0 - oy, z), 0.05, "lorry", 0x8a4a30, 0xd8a030, 4)
    m.vehicle((14.4 - ox, 8.8 - oy, z), -math.pi / 2, "lorry", 0x4a6a58, 0xd8d4c6, 5)
    if lod:
        for i in range(5):
            y = -22.4 - oy + i * 2.9
            m.poly([(26.4 - ox, y - 0.06, z + 0.02), (28.0 - ox, y - 0.06, z + 0.02), (28.0 - ox, y + 0.06, z + 0.02), (26.4 - ox, y + 0.06, z + 0.02)], "paint", 0xe8e4d4)
        for y in (-20.0, 6.0):
            m.rod((12.6 - ox, y - oy, 0), (12.6 - ox, y - oy, 9.5), 0.11, "metal", 0x8a9296)
            m.blk(12.2 - ox, y - oy - 1.0, 9.4, 13.0 - ox, y - oy + 1.0, 9.7, "lamp", 0xb8b29a, "tdfblr")
        for i in range(3):
            for j in range(2):
                m.box((11.4 - ox, 2.2 - oy + i * 1.5, 0.45 + j * 0.8), (1.2, 1.2, 0.72), "matte", m.jit(0xa8825a, 0.1))
        for i in range(6):
            m.lathe([(0.3, 0), (0.3, 0.88), (0, 0.88)], "matte", [0x2b5f9e, 0xb8452f, 0x3f7f58][i % 3], at=(11.0 - ox + (i % 2) * 0.7, -33.0 - oy + (i // 2) * 0.7, z), sides=8 if lod == NEAR else 16)
    return m.weather(1.0, streak=0.18, tone=0.12).finish(0.58, 2.6)


if __name__ == "__main__":
    make("landmark_factory", hall)
    make("landmark_factory_yard", yard)
    make("landmark_factory_front", front)
