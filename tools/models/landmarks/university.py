"""The university: landmark_university (the main range with its clock tower, along the back), landmark_university_wing (one on each side, the second turned about)
and landmark_university_court (lawns, fountain, jacarandas and the gate). Made for a plot 44 m deep and 60 m wide."""
from lib import *

BRICK, STONE, TILE, COPPER = 0x9a5236, 0xe0d5bd, 0x6b4a40, 0x5f9584
BACK = -14.6


def lintels(m, side_wall, ops):
    """Pale heads over the windows of a wall given as (origin, direction)."""
    if m.lod == FAR:
        return
    (ox, oy), (ux, uy) = side_wall
    nx, ny = uy, -ux
    for a0, a1, b0, b1, kind, *_ in ops:
        if kind != "win":
            continue
        def P(a, z, d):
            return (ox + ux * a + nx * d, oy + uy * a + ny * d, z)
        a, b, d = a0 - 0.18, a1 + 0.18, 0.06
        m.poly([P(a, b1, d), P(b, b1, d), P(b + 0.06, b1 + 0.34, d), P(a - 0.06, b1 + 0.34, d)], "concrete", STONE)
        m.poly([P(a - 0.06, b1 + 0.34, d), P(b + 0.06, b1 + 0.34, d), P(b + 0.06, b1 + 0.34, 0), P(a - 0.06, b1 + 0.34, 0)], "concrete", STONE)
        m.poly([P(a, b1, 0), P(b, b1, 0), P(b, b1, d), P(a, b1, d)], "concrete", shade(STONE, 0.7))


def quoins(m, x, y, sx, sy, z1, z0=0.3):
    """Pale corner stones, long and short in turn."""
    if m.lod == FAR:
        a, b = sorted((x + sx * 0.06, x - sx * 0.6)), sorted((y + sy * 0.06, y - sy * 0.6))
        m.blk(a[0], b[0], z0, a[1], b[1], z1, "concrete", mix(STONE, BRICK, 0.25), ("f" if sx > 0 else "b") + ("l" if sy > 0 else "r"))
        return
    n = int((z1 - z0) / 0.55)
    if m.lod == NEAR:
        # One strip, and every other stone standing out from it.
        X, Y = sorted((x + sx * 0.04, x - sx * 0.45)), sorted((y + sy * 0.04, y - sy * 0.45))
        m.blk(X[0], Y[0], z0, X[1], Y[1], z1, "concrete", shade(STONE, 0.92), ("f" if sx > 0 else "b") + ("l" if sy > 0 else "r"))
    for i in range(n):
        a, b = (0.75, 0.45) if i % 2 else (0.45, 0.75)
        if m.lod == NEAR:
            if i % 2:
                continue
            a = b = 0.75
        z = z0 + i * (z1 - z0) / n
        X, Y = sorted((x + sx * 0.05, x - sx * a)), sorted((y + sy * 0.05, y - sy * b))
        m.blk(X[0], Y[0], z + 0.03, X[1], Y[1], z + (z1 - z0) / n - 0.03, "concrete", m.jit(STONE, 0.05), ("f" if sx > 0 else "b") + ("l" if sy > 0 else "r"))


def loggia(m, o, u, length, n, w, h, deep, wall_ops, z1):
    """An open arcade: arches in front, a floor, a ceiling and the wall behind it with its doors."""
    gap = length / n
    ops = [((i + 0.5) * gap - w / 2, (i + 0.5) * gap + w / 2, 0.2, h, "archhole") for i in range(n)]
    m.wall(o, u, length, 0, z1, ops, "concrete", BRICK, 0.45)
    ux, uy = u
    nx, ny = uy, -ux
    def P(a, z, d):
        return (o[0] + ux * a + nx * d, o[1] + uy * a + ny * d, z)
    if m.lod == FAR:
        return
    m.wall(P(0, 0, -deep)[:2], u, length, 0, z1, wall_ops, "concrete", 0xd9c6a2, 0.15)
    k = n * (2 if m.lod == CLOSE else 1)
    m.sheet([[P(length * i / k, 0.18, -deep * (1 - j / 2)) for i in range(k + 1)] for j in range(2, -1, -1)][::-1], "paving", 0xb9a98c)
    m.sheet([[P(length * i / k, z1 - 0.02, -deep * (1 - j / 2)) for i in range(k + 1)] for j in range(2, -1, -1)], "concrete", 0xe6dcc6)
    for i in range(n):
        a = (i + 0.5) * gap
        # Keystones, imposts and a lamp in every other vault.
        m.poly([P(a - 0.16, h - 0.05, 0.08), P(a + 0.16, h - 0.05, 0.08), P(a + 0.24, h + 0.42, 0.08), P(a - 0.24, h + 0.42, 0.08)], "concrete", STONE)
        s = h - w / 2
        for b in (a - w / 2, a + w / 2):
            m.poly([P(b - 0.24, s - 0.2, 0.05), P(b + 0.24, s - 0.2, 0.05), P(b + 0.24, s, 0.05), P(b - 0.24, s, 0.05)], "concrete", STONE)
        arc = 10 if m.lod == CLOSE else 6
        for j in range(arc):
            t0, t1 = j / arc * math.pi, (j + 1) / arc * math.pi
            r0, r1 = w / 2 + 0.02, w / 2 + 0.22
            m.poly([P(a + r0 * math.cos(t0), s + r0 * math.sin(t0), 0.05), P(a + r1 * math.cos(t0), s + r1 * math.sin(t0), 0.05), P(a + r1 * math.cos(t1), s + r1 * math.sin(t1), 0.05), P(a + r0 * math.cos(t1), s + r0 * math.sin(t1), 0.05)], "concrete", STONE if j % 2 == 0 or m.lod == NEAR else mix(BRICK, STONE, 0.35))
        if i % 2 == 0:
            q = [P(a - 0.25, z1 - 0.4, -deep / 2 - 0.25), P(a + 0.25, z1 - 0.4, -deep / 2 - 0.25), P(a + 0.25, z1 - 0.4, -deep / 2 + 0.25), P(a - 0.25, z1 - 0.4, -deep / 2 + 0.25)]
            m.poly(q, "lamp", 0xb8a478)
            m.poly(q[::-1], "matte", 0x4a4238)


def band(m, x0, y0, x1, y1, z, h=0.24, d=0.1, sides="fblr", col=STONE):
    m.blk(x0 - d, y0 - d, z, x1 + d, y1 + d, z + h, "concrete", col, "td" + sides if m.lod else sides)


def main(lod):
    m = M(lod, 51)
    # In place about the middle of the plot; moved to its own middle at the end.
    x0, x1, y0, y1, eave = -21.4, -8.0, -29.4, 29.4, 11.4
    S = 3.6
    # --- the arcade and the floors above it ---
    for a, b in ((-24.0, -4.2), (4.2, 24.0)):
        n = 5
        gap = (b - a) / n
        back = [((i + 0.5) * gap - 0.75, (i + 0.5) * gap + 0.75, 0.2, 2.8, "door", 0x3f5a4a) if i % 2 else ((i + 0.5) * gap - 0.9, (i + 0.5) * gap + 0.9, 1.0, 2.9, "win", None, 0.6, 2, 2) for i in range(n)]
        loggia(m, (x1, a), (0, 1), b - a, n, 2.9, 3.35, 2.8, back, 4.1)
        ops = []
        for f in (0, 1):
            for i in range(n):
                for s in (-0.85, 0.85):
                    c = (i + 0.5) * gap + s
                    ops.append((c - 0.6, c + 0.6, 5.1 + f * S, 7.2 + f * S - 0.3 * f, "win", STONE, 0.38, 2, 3))
        m.wall((x1, a), (0, 1), b - a, 4.1, eave, ops, "concrete", BRICK, 0.2)
        lintels(m, ((x1, a), (0, 1)), ops)
        band(m, x1 - 0.2, a, x1, b, 4.15, sides="f")
        band(m, x1 - 0.2, a, x1, b, 7.95, 0.16, 0.07, "f")
        for i in range(1, n) if lod else ():
            m.blk(x1, a + i * gap - 0.3, 0, x1 + 0.28, a + i * gap + 0.3, eave - 0.2, "concrete", shade(BRICK, 1.06), "tflr")
            m.blk(x1, a + i * gap - 0.36, 4.1, x1 + 0.36, a + i * gap + 0.36, 4.45, "concrete", STONE, "tdflr")
    # Pavilions at both ends, a little forward and higher.
    for s in (1, -1):
        a, b = sorted((s * 24.0, s * 29.4))
        px = x1 + 1.0
        def ops(side, n, s=s):
            if side == "f":
                c = n / 2
                return [(c - 1.1, c + 1.1, 0.9, 3.4, "arch", STONE, 0.5, 2, 2)] + [(c - 1.1, c + 1.1, 5.0 + f * S, 7.3 + f * S, "win", STONE, 0.4, 3, 3) for f in (0, 1)]
            return [(c - 0.65, c + 0.65, z, z + 2.0, "win", STONE, 0.35, 2, 3) for z in (1.0, 5.1, 8.7) for c in ([n / 2] if n < 8 else [1.9 + i * 2.45 for i in range(6)])]
        only = "fl" if s > 0 else "fr"
        m.walls(x0, a, px, b, 0, eave + 0.8, ops, "concrete", BRICK, 0.2, only=only)
        inner = b if s < 0 else a
        m.blk(x1 - 0.1, inner - 0.01, 0, px, inner + 0.01, eave + 0.8, "concrete", BRICK, "l" if s < 0 else "r")
        for z, h in ((4.15, 0.24), (7.95, 0.16)):
            band(m, x0, a, px, b, z, h)
        band(m, x0, a, px, b, 0, 0.45, 0.1, col=0xb8a98c)
        band(m, x0, a, px, b, eave + 0.55, 0.3, 0.3)
        quoins(m, px, b, 1, 1, eave + 0.5) ; quoins(m, px, a, 1, -1, eave + 0.5)
        quoins(m, x0, b if s > 0 else a, -1, s, eave + 0.5)
        # Its own pyramid roof.
        c = ((x0 + px) / 2, (a + b) / 2)
        z, o = eave + 0.85, 0.45
        mid0, mid1 = (x0 + 4.0, c[1], z + 3.9), (px - 4.0, c[1], z + 3.9)
        A, B, C, D = (x0 - o, a - o, z), (px + o, a - o, z), (px + o, b + o, z), (x0 - o, b + o, z)
        m.slope(A, B, mid1, mid0, "roof", TILE, 0.9, 6, 0.09)
        m.slope(C, D, mid0, mid1, "roof", TILE, 0.9, 6, 0.09)
        m.slope(B, C, mid1, mid1, "roof", TILE, 0.9, 6, 0.09)
        m.slope(D, A, mid0, mid0, "roof", TILE, 0.9, 6, 0.09)
        if lod:
            for e in (mid0, mid1):
                m.lathe([(0.16, -0.1), (0.2, 0.2), (0.05, 0.5), (0.03, 1.1), (0, 1.1)], "metal", COPPER, at=e, sides=6)
            for p, q in ((A, mid0), (D, mid0), (B, mid1), (C, mid1), (mid0, mid1)):
                m.bar(p, q, 0.24, 0.16, "roof", shade(TILE, 0.8))
    # The back wall.
    ops = [(c - 0.65, c + 0.65, z, z + 2.0, "win", STONE, 0.35, 2, 2) for z in (1.0, 5.1, 8.7) for c in [2.0 + i * 2.61 for i in range(22)]]
    m.wall((x0, y1), (0, -1), y1 - y0, 0, eave, ops, "concrete", BRICK, 0.2)
    m.blk(x0 - 0.1, y0, 4.15, x0, y1, 4.39, "concrete", STONE, "tdb")
    # The long roof with dormers.
    m.gable(x0, -24.0, x1, 24.0, eave, 4.0, TILE, 0.6, "y", 1.0, 6, 0.1)
    for y in (-19.8, -13.6, -7.6, 7.6, 13.6, 19.8):
        dx = x1 - 1.5
        m.wall((dx, y - 0.85), (0, 1), 1.7, eave + 0.4, eave + 2.5, [(0.3, 1.4, eave + 1.05, eave + 2.3, "win", STONE, 0.4, 2, 2)], "concrete", STONE, 0.1)
        for s in (1, -1):
            m.poly([(dx, y + s * 0.85, eave + 0.4), (dx, y + s * 0.85, eave + 2.5), (dx - 3.4, y + s * 0.85, eave + 2.5)][::s], "concrete", shade(STONE, 0.9))
            p = [(dx + 0.25, y + s * 1.1, eave + 2.38), (dx - 4.2, y + s * 1.1, eave + 2.38), (dx - 4.2, y, eave + 3.1), (dx + 0.25, y, eave + 3.1)]
            m.poly(p if s > 0 else p[::-1], "roof", m.jit(TILE, 0.08))
        m.poly([(dx + 0.02, y - 0.85, eave + 2.5), (dx + 0.02, y + 0.85, eave + 2.5), (dx + 0.02, y, eave + 3.05)], "concrete", STONE)
    for y in (-16.8, 16.8):
        m.blk(-16.2, y - 0.5, eave + 2.0, -15.0, y + 0.5, eave + 5.6, "concrete", shade(BRICK, 0.9), "tfblr", 0x3a3632)
        m.blk(-16.3, y - 0.6, eave + 5.1, -14.9, y + 0.6, eave + 5.35, "concrete", STONE, "tdfblr")
    # --- the clock tower ---
    q = 4.2
    tx1 = x1 + 2.6
    tx0 = tx1 - 2 * q
    cx = (tx0 + tx1) / 2
    t1, t2 = 18.6, 23.4
    def tower(side, n):
        if side == "f":
            return [(n / 2 - 1.9, n / 2 + 1.9, 0.0, 5.6, "archhole"), (n / 2 - 1.3, n / 2 + 1.3, 7.4, 13.2, "arch", STONE, 1.0, 3, 5)]
        if side == "b":
            return [(n / 2 - 1.1, n / 2 + 1.1, 7.4, 12.6, "arch", STONE, 0.5, 2, 4)]
        return [(n / 2 - 0.7, n / 2 + 0.7, 12.4, 14.0, "win", STONE, 0.6, 2, 2)]
    m.walls(tx0, -q, tx1, q, 0, t1, tower, "concrete", shade(BRICK, 1.05 if lod else 1.4), 0.5, rows=(6.9, 13.7, 14.9, 17.7) if lod else ())
    # The gateway passage, with a lit wall at its end.
    if lod:
        m.poly([(tx1 - 4.5, -2.4, 0.05), (tx1 - 4.5, 2.4, 0.05), (tx1 - 4.5, 2.4, 6), (tx1 - 4.5, -2.4, 6)], "matte", 0x6a5236)
        m.poly([(tx1 - 4.44, -1.2, 0.2), (tx1 - 4.44, 1.2, 0.2), (tx1 - 4.44, 1.2, 3.4), (tx1 - 4.44, -1.2, 3.4)], "lamp", 0x6e5c40)
        for s in (1, -1):
            m.poly([(tx1 - 0.4, s * 2.4, 0), (tx1 - 4.5, s * 2.4, 0), (tx1 - 4.5, s * 2.4, 6), (tx1 - 0.4, s * 2.4, 6)][::s], "concrete", 0xc9b592)
        m.poly([(tx1 - 0.4, -2.4, 6), (tx1 - 4.5, -2.4, 6), (tx1 - 4.5, 2.4, 6), (tx1 - 0.4, 2.4, 6)], "concrete", 0xc9b592)
    for r0, r1, z, c in ((1.95, 2.4, 3.7, STONE),):
        k = 8 if lod == NEAR else 14
        for i in range(k if lod else 0):
            a, b = i / k * math.pi, (i + 1) / k * math.pi
            m.poly([(tx1 + 0.08, r0 * math.cos(a), z + r0 * math.sin(a)), (tx1 + 0.08, r1 * math.cos(a), z + r1 * math.sin(a)), (tx1 + 0.08, r1 * math.cos(b), z + r1 * math.sin(b)), (tx1 + 0.08, r0 * math.cos(b), z + r0 * math.sin(b))], "concrete", c)
        for s in (1, -1):
            a, b = sorted((s * r0, s * r1))
            m.blk(tx1, a, 0, tx1 + 0.08, b, z, "concrete", c, "flr")
    band(m, tx0, -q, tx1, q, 6.3, 0.3)
    band(m, tx0, -q, tx1, q, 14.2, 0.3)
    band(m, tx0, -q, tx1, q, t1 - 0.35, 0.5, 0.35)
    for sx, x in ((1, tx1), (-1, tx0)):
        for s in (1, -1):
            quoins(m, x, s * q, sx, s, t1 - 0.4)
    # Clock faces.
    n = 24 if lod == CLOSE else 14 if lod else 10
    for t in range(4):
        a = t * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        def F(u, v, d):
            return (cx + (q + d) * c - u * s, (q + d) * s + u * c, 16.45 + v)
        def disc(rad, d):
            return [F(rad * math.cos(i / n * math.tau), rad * math.sin(i / n * math.tau), d) for i in range(n)]
        m.poly(disc(1.75, 0.08), "concrete", STONE)
        m.poly(disc(1.5, 0.11), "matte", 0x2a3a38)
        m.poly(disc(1.32, 0.14), "lamp", 0xbab49c)
        for ang, long, w in ((math.radians(60), 0.72, 0.16), (math.radians(-30), 1.1, 0.11)):
            u, v = math.cos(ang), math.sin(ang)
            m.poly([F(v * w / 2 - u * 0.15, -u * w / 2 - v * 0.15, 0.18), F(u * long + v * w / 3, v * long - u * w / 3, 0.18), F(u * long - v * w / 3, v * long + u * w / 3, 0.18), F(-v * w / 2 - u * 0.15, u * w / 2 - v * 0.15, 0.18)], "matte", 0x1a1c1e)
        for i in range(12) if lod else ():
            b = i / 12 * math.tau
            u, v = math.cos(b), math.sin(b)
            g = 0.05 if i % 3 else 0.085
            m.poly([F(u * 1.04 + v * g, v * 1.04 - u * g, 0.17), F(u * 1.26 + v * g, v * 1.26 - u * g, 0.17), F(u * 1.26 - v * g, v * 1.26 + u * g, 0.17), F(u * 1.04 - v * g, v * 1.04 + u * g, 0.17)], "matte", 0x1a1c1e)
    # The belfry: open arches on every side, then a copper spire.
    w = q - 0.35
    m.walls(cx - w, -w, cx + w, w, t1, t2, lambda side, k: [(k / 2 + d - 0.85, k / 2 + d + 0.85, t1 + 0.9, t2 - 0.7, "archhole") for d in (-1.35, 1.35)], "concrete", STONE, 0.5)
    if lod:
        m.poly([(cx - w, -w, t1 + 0.9), (cx + w, -w, t1 + 0.9), (cx + w, w, t1 + 0.9), (cx - w, w, t1 + 0.9)], "matte", 0x8a7a62)
        m.lathe([(1.15, 0), (1.05, 0.25), (0.72, 0.9), (0.6, 1.5), (0.25, 1.75), (0, 1.75)], "metal", 0xa8803c, at=(cx, 0, t1 + 1.7), sides=10 if lod == NEAR else 20)
        m.bar((cx - w, 0, t1 + 3.6), (cx + w, 0, t1 + 3.6), 0.3, 0.3, "matte", 0x4a3a2c)
        m.box((cx, 0, t1 + 1.02), (1.6, 1.6, 0.1), "lamp", 0x9a7a48)
        for a in (-w, w):
            m.rail([(cx - w, a, t1 + 0.9), (cx + w, a, t1 + 0.9)], 0.9, STONE, 0.5, 1, "concrete", 0.05)
    band(m, cx - w, -w, cx + w, w, t2 - 0.1, 0.35, 0.4)
    o = w + 0.45
    zz = t2 + 0.25
    rows = [(o, zz), (o * 0.62, zz + 1.7), (o * 0.34, zz + 4.2), (0.0, zz + 8.0)]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        for i in range(4):
            c0, c1 = [(1, -1), (1, 1), (-1, 1), (-1, -1)][i], [(1, 1), (-1, 1), (-1, -1), (1, -1)][i]
            m.slope((cx + c0[0] * r0, c0[1] * r0, z0), (cx + c1[0] * r0, c1[1] * r0, z0), (cx + c1[0] * r1, c1[1] * r1, z1), (cx + c0[0] * r1, c0[1] * r1, z1), "roof", COPPER, 0.8, 1, 0.1)
            if lod:
                m.bar((cx + c0[0] * r0, c0[1] * r0, z0), (cx + c0[0] * r1, c0[1] * r1, z1), 0.16, 0.16, "roof", shade(COPPER, 0.8))
    m.lathe([(0.12, 0), (0.3, 0.35), (0.12, 0.7), (0.04, 0.8), (0.03, 1.9), (0, 1.9)], "metal", 0xc8a24a, at=(cx, 0, zz + 7.8), sides=6 if lod < CLOSE else 12)
    m.text("UNIVERSITY", (tx1 + 0.08, 0, 6.98), 0.62, STONE, wide=5.6, deep=0.1) if lod else None
    m.weather(1.0, streak=0.2, tone=0.13)
    m.shift(-BACK, 0)
    return m.finish(0.6, 3.0)


def wing(lod):
    """Two floors with an arcade on the side of the court (-y), the same from both ends. Origin at its middle."""
    m = M(lod, 52)
    a, w, eave = 13.8, 5.4, 8.0
    n = 8
    gap = 2 * a / n
    back = [((i + 0.5) * gap - 0.7, (i + 0.5) * gap + 0.7, 0.2, 2.7, "door", 0x3f5a4a) if i % 3 == 1 else ((i + 0.5) * gap - 0.95, (i + 0.5) * gap + 0.95, 1.0, 2.8, "win", None, 0.55, 2, 2) for i in range(n)]
    loggia(m, (-a, -w), (1, 0), 2 * a, n, 2.5, 3.2, 2.5, back, 4.0)
    def pairs(z, h, lit):
        return [((i + 0.5) * gap + s - 0.55, (i + 0.5) * gap + s + 0.55, z, z + h, "win", STONE, lit, 2, 3) for i in range(n) for s in (-0.78, 0.78)]
    ops = pairs(4.95, 2.1, 0.4)
    m.wall((-a, -w), (1, 0), 2 * a, 4.0, eave, ops, "concrete", BRICK, 0.2)
    lintels(m, ((-a, -w), (1, 0)), ops)
    ops = pairs(4.95, 2.1, 0.4) + pairs(1.0, 2.0, 0.3)
    m.wall((a, w), (-1, 0), 2 * a, 0, eave, ops, "concrete", BRICK, 0.2)
    lintels(m, ((a, w), (-1, 0)), ops)
    m.blk(-a, -w - 0.1, 4.05, a, -w, 4.29, "concrete", STONE, "tdr")
    m.blk(-a, w, 4.05, a, w + 0.1, 4.29, "concrete", STONE, "tdl")
    for i in range(1, n) if lod else ():
        x = -a + i * gap
        m.blk(x - 0.28, -w - 0.26, 0, x + 0.28, -w, eave - 0.1, "concrete", shade(BRICK, 1.06), "tfbr")
        m.blk(x - 0.28, w, 0, x + 0.28, w + 0.26, eave - 0.1, "concrete", shade(BRICK, 1.06), "tfbl")
        for s in (1, -1):
            m.blk(x - 0.34, min(s * w, s * (w + 0.33)), 4.0, x + 0.34, max(s * w, s * (w + 0.33)), 4.34, "concrete", STONE, "tdfb" + ("l" if s > 0 else "r"))
    # Gable ends with one great arched window.
    for x, u in ((a, 1), (-a, -1)):
        o = (x, -u * w)
        ops = [(2 * w / 2 - 1.7, 2 * w / 2 + 1.7, 1.2, 7.0, "arch", STONE, 1.0, 4, 5), (1.0, 2.0, 1.2, 3.2, "win", STONE, 0.4, 1, 3), (2 * w - 2.0, 2 * w - 1.0, 1.2, 3.2, "win", STONE, 0.4, 1, 3), (1.0, 2.0, 4.9, 6.8, "win", STONE, 0.4, 1, 3), (2 * w - 2.0, 2 * w - 1.0, 4.9, 6.8, "win", STONE, 0.4, 1, 3)]
        m.wall(o, (0, u), 2 * w, 0, eave, ops, "concrete", BRICK, 0.3)
        # A gable that rises over the roof, edged with stone.
        rise = 4.3
        m.gable_end((x, -u * w), (x, u * w), eave, rise, "concrete", BRICK)
        i = x - u * 0.45
        m.poly([(i, -u * w, eave), (i, 0, eave + rise), (i, u * w, eave)], "concrete", shade(BRICK, 0.9))
        for s in (1, -1):
            A, B = (0, s * (w + 0.15), eave - 0.1), (0, 0, eave + rise + 0.05)
            m.bar((x - u * 0.2, A[1], A[2]), (x - u * 0.2, B[1], B[2]), 0.62, 0.26, "concrete", STONE)
            if lod:
                m.blk(x - 0.5, min(s * w, s * (w + 0.35)) - 0.1, eave - 0.6, x + 0.5, max(s * w, s * (w + 0.35)) + 0.1, eave + 0.25, "concrete", STONE)
            quoins(m, x, s * w, u, s, eave - 0.6)
        if lod:
            m.lathe([(0.2, 0), (0.32, 0.3), (0.1, 0.62), (0, 0.8)], "concrete", STONE, at=(x - u * 0.2, 0, eave + rise + 0.1), sides=6)
            k = 12
            ring = [(x + u * 0.06, u * 0.62 * math.cos(j / k * math.tau), eave + 1.7 + 0.62 * math.sin(j / k * math.tau)) for j in range(k)]
            m.poly(ring, "concrete", STONE)
            m.poly([(x + u * 0.09, u * 0.45 * math.cos(j / k * math.tau), eave + 1.7 + 0.45 * math.sin(j / k * math.tau)) for j in range(k)], "lamp", 0x62523c)
            band(m, x - 0.2 if u > 0 else x, -w, x if u > 0 else x + 0.2, w, eave - 0.1, 0.22, 0.08, "fb")
    m.gable(-a + 0.4, -w, a - 0.4, w, eave, 4.05, TILE, 0.55, "x", 0.95, 6, 0.1)
    band(m, -a, -w, a, w, 0, 0.42, 0.1, col=0xb8a98c)
    for x in (-7, 0, 7):
        for s in (1, -1):
            # Roof lights.
            y, z = s * 2.9, eave + 4.05 * (1 - 2.9 / w)
            k = 4.05 / w
            p = [(x - 0.55, y + s * 0.65, z - 0.65 * k + 0.16), (x + 0.55, y + s * 0.65, z - 0.65 * k + 0.16), (x + 0.55, y - s * 0.65, z + 0.65 * k + 0.16), (x - 0.55, y - s * 0.65, z + 0.65 * k + 0.16)]
            m.poly(p[::-s], "glass", 0x2a3a42)
            if lod:
                for i in range(4):
                    m.bar(p[i], p[(i + 1) % 4], 0.12, 0.2, "matte", STONE)
    return m.weather(1.0, streak=0.2, tone=0.13).finish(0.6, 2.8)


def court(lod):
    """Lawns, paths and fountain between the wings, and the gate to the street. Origin 7.6 m in front of the middle of the plot."""
    m = M(lod, 53)
    r = m.r
    x0, x1, w = -12.6, 14.6, 16.4
    z = 0.04 if lod else 0.09
    m.ground(x0, -w, x1, w, z, "paving", 0xcbb691, 2.4, 0.03)
    # Four lawns round a circle.
    for sx in (1, -1):
        for sy in (1, -1):
            inner, ring = 1.5, 6.2
            X, Y = (x1 - 2.4 if sx > 0 else -x0 - 0.6), w - 1.6
            pts = [(inner, math.sqrt(ring ** 2 - inner ** 2))]
            k = 5
            a0, a1 = math.acos(inner / ring), math.asin(inner / ring)
            arc = [(ring * math.cos(lerp(a0, a1, i / k)), ring * math.sin(lerp(a0, a1, i / k))) for i in range(k + 1)]
            shape = [(X, inner), (X, Y), (inner, Y)] + arc
            q = [(sx * a, sy * b, z + 0.05) for a, b in shape]
            c = 0x55743a
            if lod:
                mid = (sx * (inner + X) / 2 * 1.1, sy * (inner + Y) / 2 * 1.2, z + 0.05)
                for i in range(len(q)):
                    e = [q[i], q[(i + 1) % len(q)], mid]
                    m.poly(e if sx * sy > 0 else e[::-1], "grass", m.jit(c, 0.08))
                    m.bar(q[i], q[(i + 1) % len(q)], 0.16, 0.2, "concrete", 0xcfc4ac)
            else:
                m.poly(q if sx * sy > 0 else q[::-1], "grass", c)
            # A jacaranda in flower on each, and benches by the path.
            tx, ty = sx * (X * 0.62), sy * (Y * 0.66)
            col = 0x7a5fae if sx * sy > 0 else 0x4c6630
            m.tree((tx, ty, z), 7.2 if sx * sy > 0 else 6.0, col)
            if lod and sx * sy > 0:
                for i in range(26):
                    # Fallen flowers.
                    a, d = i * 2.4, 2.3 * math.sqrt((i + 0.5) / 26)
                    px, py = tx + d * math.cos(a), ty + d * math.sin(a)
                    g = r.uniform(0.1, 0.24)
                    m.poly([(px - g, py, z + 0.07), (px, py - g, z + 0.07), (px + g, py, z + 0.07), (px, py + g, z + 0.07)], "matte", m.jit(0x8a72bc, 0.12))
            m.bench((sx * 4.2, sy * 1.95 + sy * 0.2, z), math.pi / 2, 1.8, 0x7a5638) if lod else None
    # The fountain: a round basin, and a stack of three bronze books.
    n = (10, 16, 32)[lod]
    m.lathe([(3.1, 0), (3.1, 0.55), (2.7, 0.6), (2.7, 0.35)], "concrete", 0xd8ccb2, at=(0, 0, z), sides=n)
    m.poly([(2.72 * math.cos(i / n * math.tau), 2.72 * math.sin(i / n * math.tau), z + 0.42) for i in range(n)], "glass", 0x3f7f8a)
    m.lathe([(0.95, 0.3), (0.8, 1.2), (0.95, 1.35), (0, 1.35)], "concrete", 0xcfc2a6, at=(0, 0, z), sides=8 if lod else 5)
    for i, (t, s, c) in enumerate(((0.2, 1.0, 0x4f7a6c), (0.75, 0.88, 0x9a6a3a), (-0.15, 0.78, 0x4f7a6c))):
        zz = z + 1.35 + i * 0.46
        m.box((0, 0, zz + 0.21), (1.7 * s, 1.25 * s, 0.42), "metal", c, turn=(0, 0, t))
        if lod:
            m.box((0.06 * math.cos(t), 0.06 * math.sin(t), zz + 0.21), (1.66 * s, 1.27 * s, 0.28), "matte", 0xe0d5bd, turn=(0, 0, t))
    if lod:
        for i in range(8):
            a = i / 8 * math.tau
            pts = [(math.cos(a) * d, math.sin(a) * d, z + h) for d, h in ((2.5, 0.45), (2.05, 1.35), (1.55, 1.5), (1.2, 1.2))]
            m.sweep(pts, 0.035, "glass", 0xbfd8dc, sides=3 if lod == NEAR else 5)
    # Lamp posts.
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        x, y = sx * 6.6 + 0.5, sy * 1.7
        m.rod((x, y, z), (x, y, 3.3), 0.06, "metal", 0x2c3c38)
        m.lathe([(0.1, 0), (0.24, 0.35), (0.16, 0.55), (0, 0.62)], "lamp", 0xb8ad8c, at=(x, y, 3.3), sides=(4, 6, 10)[lod])
    # --- the gate and the low wall to the street ---
    gx = x1 - 0.6
    for s in (1, -1):
        for y in (3.2, 16.0):
            m.blk(gx - 0.55, s * y - 0.55, 0, gx + 0.55, s * y + 0.55, 3.4 if y < 4 else 2.0, "concrete", BRICK, "fblr")
            t = 3.4 if y < 4 else 2.0
            m.blk(gx - 0.7, s * y - 0.7, t, gx + 0.7, s * y + 0.7, t + 0.22, "concrete", STONE, "tdfblr")
            if lod:
                m.blk(gx - 0.62, s * y - 0.62, 0, gx + 0.62, s * y + 0.62, 0.4, "concrete", STONE)
            if y < 4:
                m.lathe([(0.2, 0), (0.42, 0.42), (0.2, 0.85), (0, 0.9)], "lamp", 0xb8ad8c, at=(gx, s * y, t + 0.22), sides=(5, 8, 16)[lod])
        a, b = sorted((s * 3.75, s * 15.45))
        m.blk(gx - 0.22, a, 0, gx + 0.22, b, 0.95, "concrete", BRICK, "tfb")
        m.blk(gx - 0.3, a, 0.95, gx + 0.3, b, 1.1, "concrete", STONE, "tdfb")
        if lod:
            k = 26 if lod == NEAR else 60
            for i in range(k):
                y = lerp(a, b, (i + 0.5) / k)
                m.bar((gx, y, 1.1), (gx, y, 2.0), 0.035, 0.035, "metal", 0x2c3c38)
            for zz in (1.3, 1.85):
                m.bar((gx, a, zz), (gx, b, zz), 0.05, 0.05, "metal", 0x2c3c38)
        m.hedge((gx - 1.0, a), (gx - 1.0, b), 0.9, 1.0)
        # Open iron gates.
        if lod:
            for i in range(9):
                x = gx - 0.1 - i * 0.3
                h = 1.9 + 0.5 * (i / 8)
                m.bar((x, s * 2.6, 0.15), (x, s * 2.6, h), 0.045, 0.045, "metal", 0x2c3c38)
            m.bar((gx, s * 2.6, 1.3), (gx - 2.5, s * 2.6, 1.3), 0.06, 0.06, "metal", 0x2c3c38)
            m.bar((gx, s * 2.6, 0.25), (gx - 2.5, s * 2.6, 0.25), 0.06, 0.06, "metal", 0x2c3c38)
    # The name on a stone.
    m.blk(gx + 0.15, 5.6, 0, gx + 0.75, 13.6, 1.75, "concrete", STONE, "tfblr")
    m.text("UNIVERSITY", (gx + 0.82, 9.6, 0.98), 1.15, 0x6a3524, wide=7.0, deep=0.1)
    return m.weather(0.5, tone=0.08).finish(0.6, 2.4)


if __name__ == "__main__":
    make("landmark_university", main)
    make("landmark_university_wing", wing)
    make("landmark_university_court", court)
