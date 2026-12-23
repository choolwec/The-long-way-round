"""Farmhouse, 9 by 14 m under a hipped tile roof, with a veranda in front, shutters and a chimney. The walls take the colour given by the game."""
from yard_common import *

HX, HY, EAVE = 4.2, 7.0, 3.1
TILE, TRIM = 0x8e4a35, 0xefe9da


def hip(m, q, x0, x1, y0, y1, z0, z1, rows, col):
    """A hipped roof in courses. Its ridge runs along y."""
    run = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    R = lambda t: (x0 + run * t, x1 - run * t, y0 + run * t, y1 - run * t, z0 + (z1 - z0) * t)
    for j in range(rows):
        a0, b0, c0, d0, e0 = R(j / rows)
        a1, b1, c1, d1, e1 = R((j + 1) / rows)
        u = 0.05 if q == 2 else 0
        low = [(a0, c0, e0 + u), (b0, c0, e0 + u), (b0, d0, e0 + u), (a0, d0, e0 + u)]
        top = [(a1, c1, e1), (b1, c1, e1), (b1, d1, e1), (a1, d1, e1)]
        for i in range(4):
            k = (i + 1) % 4
            parts = (1 if q == 0 else 2 if q == 1 else 6)
            for p in range(parts):
                f = lambda A, B, t: tuple(Vector(A).lerp(Vector(B), t))
                ps = [f(low[i], low[k], p / parts), f(low[i], low[k], (p + 1) / parts), f(top[i], top[k], (p + 1) / parts), f(top[i], top[k], p / parts)]
                if (Vector(ps[2]) - Vector(ps[3])).length < 1e-4:
                    ps = ps[:3]
                c = shade(col, 0.96 + (0.2 if q == 2 else 0.1) * (((p * 5 + j * 3 + i) % 6) / 5 - 0.5)) if q else col
                m.face(ps, "roof", c)
            if u:
                m.face([tuple(Vector(low[i]) - Vector((0, 0, u + 0.02))), tuple(Vector(low[k]) - Vector((0, 0, u + 0.02))), low[k], low[i]], "roof", shade(col, 0.55))
    # Ridge and hips.
    if q:
        r = 0.09
        s = 5 if q == 2 else 3
        a, b = (cx, y0 + run, z1 + 0.02), (cx, y1 - run, z1 + 0.02)
        m.tube(a, b, r, "roof", shade(col, 0.8), sides=s, caps=False)
        for (x, y), e in (((x0, y0), a), ((x1, y0), a), ((x0, y1), b), ((x1, y1), b)):
            m.tube((x, y, z0 + 0.04), e, r, "roof", shade(col, 0.8), sides=s, caps=False)


def build(q):
    m = Kit()
    m.box((0, 0, 0.12), (HX * 2 + 0.3, HY * 2 + 0.3, 0.24), "concrete", 0xb0a690)
    n = 1 if q == 0 else 3 if q == 1 else 5
    # Walls in pieces, so that dirt and shade can vary along them.
    for s in (1, -1):
        for i in range(n):
            y0, y1 = -HY + 2 * HY * i / n, -HY + 2 * HY * (i + 1) / n
            for z0, z1 in ((0.24, 0.8), (0.8, EAVE)):
                ps = [(s * HX, y0, z0), (s * HX, y1, z0), (s * HX, y1, z1), (s * HX, y0, z1)]
                m.face(ps if s > 0 else ps[::-1], "body", 0xffffff if z0 > 0.5 else 0xb8a89c)
        for z0, z1 in ((0.24, 0.8), (0.8, EAVE)):
            ps = [(-HX, s * HY, z0), (HX, s * HY, z0), (HX, s * HY, z1), (-HX, s * HY, z1)]
            m.face(ps if s < 0 else ps[::-1], "body", 0xffffff if z0 > 0.5 else 0xb8a89c)
    hip(m, q, -HX - 0.6, HX + 0.6, -HY - 0.6, HY + 0.6, EAVE - 0.1, EAVE + 2.6, (1, 2, 9)[q], TILE)
    m.face([(-HX - 0.6, -HY - 0.6, EAVE - 0.12), (-HX - 0.6, HY + 0.6, EAVE - 0.12), (HX + 0.6, HY + 0.6, EAVE - 0.12), (HX + 0.6, -HY - 0.6, EAVE - 0.12)], "matte", 0x8a7a66)
    if q:
        # Gutters.
        for s in (1, -1):
            m.box((0, s * (HY + 0.63), EAVE - 0.1), (HX * 2 + 1.3, 0.1, 0.12), "matte", TRIM)
        m.box((-HX - 0.63, 0, EAVE - 0.1), (0.1, HY * 2 + 1.3, 0.12), "matte", TRIM)
    # Veranda: a lean-to roof on posts, with a rail.
    vx, vw = HX + 1.9, 4.6
    ps = [(vx + 0.2, -vw, EAVE - 0.75), (vx + 0.2, vw, EAVE - 0.75), (HX + 0.3, vw, EAVE + 0.02), (HX + 0.3, -vw, EAVE + 0.02)]
    m.face(ps, "roof", shade(TILE, 0.95))
    m.face([tuple(Vector(p) - Vector((0, 0, 0.06))) for p in ps[::-1]], "matte", 0xc9bda6)
    m.box((HX + 1.0, 0, 0.14), (2.1, vw * 2, 0.28), "concrete", 0xb8543c)
    posts = 5 if q else 2
    for i in range(posts):
        y = -vw + 0.15 + (2 * vw - 0.3) * i / (posts - 1)
        slab(m, (vx, y, (EAVE - 0.72 + 0.28) / 2), (0.14, 0.14, EAVE - 1.0), "matte", TRIM, q, 0.015)
        if q and i < posts - 1 and i != 2:
            L = (2 * vw - 0.3) / (posts - 1)
            for z in (0.45, 1.05):
                m.box((vx, y + L / 2, z), (0.06, L, 0.07), "matte", TRIM)
            for j in range(9 if q == 2 else 0):
                m.box((vx, y + L * (j + 0.5) / (9 if q == 2 else 3), 0.75), (0.035, 0.035, 0.6), "matte", TRIM)
    if q:
        m.box((vx + 0.1, 0, EAVE - 0.76), (0.12, vw * 2, 0.16), "matte", TRIM)
        m.box((vx + 0.4, 1.15, 0.09), (0.7, 1.9, 0.18), "concrete", 0xb0a690)
    # Door and windows, with shutters.
    def window(at, side, w, h):
        sx, sy = side
        X = lambda d, a, z: (at[0] + sx * d - sy * a, at[1] + sy * d + sx * a, at[2] + z)
        dim = lambda d, a: (abs(sx) * d + abs(sy) * a, abs(sy) * d + abs(sx) * a)
        m.box(X(0.02, 0, 0), (*dim(0.06, w + 0.2), h + 0.2), "matte", TRIM)
        m.box(X(0.04, 0, 0), (*dim(0.05, w), h), "glass", 0x2c3a42)
        if q == 2:
            m.box(X(0.055, 0, 0), (*dim(0.05, 0.05), h), "matte", TRIM)
            m.box(X(0.055, 0, 0.1), (*dim(0.05, w), 0.05), "matte", TRIM)
        if q == 1:
            m.box(X(0.01, 0, 0), (*dim(0.05, w + 1.05), h + 0.1), "matte", 0x4f7a6a)
            return
        m.box(X(0.08, 0, -h / 2 - 0.12), (*dim(0.2, w + 0.3), 0.08), "matte", TRIM)
        for t in (1, -1):
            m.box(X(0.04, t * (w / 2 + 0.32), 0), (*dim(0.05, 0.42), h + 0.1), "matte", 0x4f7a6a)
    if q:
        for y in (-5.6, -3.0, 3.0, 5.6):
            window((HX, y, 1.75), (1, 0), 1.1, 1.2)
        for y in (-4.6, 0, 4.6):
            window((-HX, y, 1.75), (-1, 0), 1.1, 1.2)
        for s in (1, -1):
            for x in (-1.9, 1.9):
                window((x, s * HY, 1.75), (0, s), 1.1, 1.2)
        m.box((HX + 0.03, 0, 1.33), (0.08, 1.2, 2.2), "matte", TRIM)
        m.box((HX + 0.05, 0, 1.28), (0.08, 0.95, 2.05), "matte", 0x7a4a30)
        if q == 2:
            m.box((HX + 0.1, 0.36, 1.25), (0.04, 0.05, 0.14), "metal", 0xc9a24e)
            # Two chairs and a table in the shade.
            for y in (-2.4, -3.8):
                m.box((HX + 1.0, y, 0.72), (0.5, 0.5, 0.06), "matte", 0x8a6a42, bevel=0.01)
                m.box((HX + 0.76, y, 1.0), (0.05, 0.5, 0.55), "matte", 0x8a6a42, turn=(0, -0.15, 0))
                for a in (0.2, -0.2):
                    for b in (0.2, -0.2):
                        m.box((HX + 1.0 + a, y + b, 0.48), (0.04, 0.04, 0.42), "matte", 0x6a5034)
            m.lathe([(0.3, 0.8), (0.32, 0.82), (0, 0.84)], "matte", 0xd8cdb4, at=(HX + 1.05, -3.1, 0), sides=14)
            m.tube((HX + 1.05, -3.1, 0.28), (HX + 1.05, -3.1, 0.8), 0.04, "matte", 0x6a5034, sides=8)
    else:
        m.box((HX + 0.02, 0, 1.75), (0.05, 11.5, 1.1), "matte", 0x6d6a62)
        m.box((-HX - 0.02, 0, 1.75), (0.05, 10, 1.0), "matte", 0x6d6a62)
    # Chimney and a tank behind.
    slab(m, (-1.2, 3.4, EAVE + 2.3), (0.7, 0.9, 1.9), "matte", 0xa8583e, q, 0.02)
    if q:
        m.box((-1.2, 3.4, EAVE + 3.3), (0.85, 1.05, 0.16), "concrete", 0xb0a690)
        m.lathe([(0.13, EAVE + 3.38), (0.11, EAVE + 3.7), (0.08, EAVE + 3.7)], "matte", 0x8a4a34, at=(-1.2, 3.4, 0), sides=10 if q == 2 else 5)
        m.lathe([(0.75, 0.24), (0.75, 1.85), (0.5, 2.05), (0.2, 2.1), (0, 2.1)] if q == 2 else [(0.75, 0.1), (0.75, 1.9), (0, 2.1)], "matte", 0x2f4a3c, at=(-HX - 1.0, -HY + 1.4, 0), sides=20 if q == 2 else 8)
    return m


finish("yard_farmhouse", build, near=420, far=40, shadow=0.45, foot=0.9, dust=0.4, patch=0.04, size=1.5)
