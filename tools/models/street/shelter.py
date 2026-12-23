"""Bus shelter. Replaces the built-in one. Open towards +y, the road; x runs along the kerb. Its colour is that of the bus lines."""
from street_common import *

GREY, WOOD = 0x6d6f6e, 0x9a6f45
W2 = 2.05


def roof_z(y):
    """The curve of the roof: highest a little behind the middle."""
    t = (y + 0.1) / 0.95
    return 2.52 + 0.16 * (1 - t * t)


def shelter():
    m = Kit()
    bev = 0.012
    m.box((0, 0.0, 0.02), (4.5, 1.6, 0.04), "concrete", 0xb9b2a5, bevel=bev, steps=1)
    s = 10
    for x in (-1.9, 0.0, 1.9):
        m.tube((x, -0.62, 0.04), (x, -0.62, 2.5), 0.045, "metal", GREY, sides=s, caps=False)
        # Ribs bend over from the back posts and carry the roof.
        pts = [(x, -0.62, 2.3), (x, -0.55, 2.5), (x, -0.1, 2.61), (x, 0.4, 2.56), (x, 0.8, 2.45)]
        m.sweep(pts, 0.032, "metal", GREY, sides=8)
        if x:
            m.lathe([(0.09, 0.04), (0.09, 0.06), (0.047, 0.08)], "metal", shade(GREY, 0.8), at=(x, -0.62, 0), sides=10)
    # Roof: a curved sheet with a white edge.
    n = 10
    ys = [-0.85 + 1.75 * i / n for i in range(n + 1)]
    for (a, b) in zip(ys, ys[1:]):
        za, zb = roof_z(a), roof_z(b)
        m.face([(-2.15, a, za + 0.05), (2.15, a, za + 0.05), (2.15, b, zb + 0.05), (-2.15, b, zb + 0.05)], "body", 0xf4f4f4)
        m.face([(-2.15, b, zb), (2.15, b, zb), (2.15, a, za), (-2.15, a, za)], "matte", 0xd9d6cc)
        for s2 in (1, -1):
            q = [(2.15 * s2, a, za), (2.15 * s2, b, zb), (2.15 * s2, b, zb + 0.05), (2.15 * s2, a, za + 0.05)]
            m.face(q if s2 > 0 else q[::-1], "body", 0xffffff)
    for i in range(9):
        x = -1.72 + i * 0.43
        for a, b in zip(ys, ys[1:]):
            za, zb = roof_z(a) + 0.052, roof_z(b) + 0.052
            m.face([(x - 0.02, a, za + 0.018), (x + 0.02, a, za + 0.018), (x + 0.02, b, zb + 0.018), (x - 0.02, b, zb + 0.018)], "body", 0xffffff)
            m.face([(x + 0.02, a, za + 0.018), (x + 0.045, a, za), (x + 0.045, b, zb), (x + 0.02, b, zb + 0.018)], "body", 0xc8c8c8)
            m.face([(x - 0.045, a, za), (x - 0.02, a, za + 0.018), (x - 0.02, b, zb + 0.018), (x - 0.045, b, zb)], "body", 0xc8c8c8)
    # The front edge: a white board with a light strip below.
    zf = roof_z(0.9)
    m.box((0, 0.92, zf + 0.0), (4.34, 0.05, 0.2), "matte", WHITE, bevel=bev, steps=1)
    m.box((0, 0.88, zf - 0.105), (3.6, 0.07, 0.03), "lamp", 0xfff0cc)
    m.box((0, -0.87, roof_z(-0.85) + 0.02), (4.34, 0.05, 0.1), "metal", GREY)
    # Back wall of glass in two bays, over a kick plate.
    for x0, x1 in ((-1.85, -0.05), (0.05, 1.85)):
        mid, w = (x0 + x1) / 2, x1 - x0
        m.box((mid, -0.62, 1.32), (w, 0.02, 1.75), "glass", 0x4f6d78)
        m.box((mid, -0.62, 0.42), (w, 0.03, 0.06), "metal", GREY)
        m.box((mid, -0.62, 2.21), (w, 0.03, 0.06), "metal", GREY)
        m.box((mid, -0.607, 1.72), (w * 0.96, 0.004, 0.1), "matte", 0xd8dcda)
    # End panel with a poster made of plain shapes: a road under the sun.
    x = -1.94
    m.box((x, -0.02, 1.32), (0.09, 1.08, 1.86), "metal", GREY, bevel=bev, steps=1)
    for sx in (1, -1):
        f = x + 0.047 * sx
        def flat(pts, col, lift=0.0):
            q = [(f + (0.003 + lift) * sx, -0.02 - u * sx, 1.32 + v) for u, v in pts]
            m.face(q[::-1] if sx > 0 else q, "matte", col)
        flat([(0.46, -0.84), (-0.46, -0.84), (-0.46, 0.84), (0.46, 0.84)], 0xf0c65a)
        flat([(0.46, -0.84), (-0.46, -0.84), (-0.46, -0.1), (0.46, 0.08)], 0x3e7a52, 0.002)
        flat([(0.2, -0.84), (-0.28, -0.84), (0.05, -0.02), (0.12, -0.005)], 0x4a4a4e, 0.004)
        flat([(0.2 * math.cos(t) - 0.12, 0.42 + 0.2 * math.sin(t)) for t in [-i / 14 * math.tau for i in range(14)]], 0xd8502c, 0.002)
    # Bench: slats on brackets.
    for i in range(4):
        y = -0.46 + i * 0.105
        m.box((0.15, y, 0.47), (2.9, 0.085, 0.04), "matte", WOOD, bevel=0.008, steps=1)
    for z in (0.72, 0.85):
        m.box((0.15, -0.53, z), (2.9, 0.03, 0.09), "matte", shade(WOOD, 0.95), bevel=0.008, steps=1)
    for x in (-1.1, 0.15, 1.4):
        m.box((x, -0.3, 0.24), (0.06, 0.34, 0.42), "metal", shade(GREY, 0.7))
    # Timetable on the right-hand post.
    m.box((1.9, -0.45, 1.5), (0.05, 0.3, 0.5), "matte", WHITE, bevel=bev, steps=1)
    # The flag at the kerb: a plate in the colour of the lines, with a small bus on it.
    m.tube((2.6, 0.6, 0), (2.6, 0.6, 2.21), 0.035, "metal", GREY, sides=s)
    m.box((2.6, 0.6, 2.5), (0.5, 0.05, 0.6), "body", 0xffffff, bevel=0.02)
    for sy in (1, -1):
        def on(cx, cz, w, h, col, k=0.0):
            m.box((2.6 + cx, 0.6 + (0.027 + k) * sy, 2.5 + cz), (w, 0.004, h), "matte", col)
        on(0, 0.02, 0.32, 0.3, WHITE)
        on(0, 0.07, 0.26, 0.11, 0x2b4650, 0.003)
        on(-0.1, -0.075, 0.05, 0.04, 0xe0a92e, 0.003)
        on(0.1, -0.075, 0.05, 0.04, 0xe0a92e, 0.003)
        on(-0.1, -0.15, 0.06, 0.05, 0x26282a)
        on(0.1, -0.15, 0.06, 0.05, 0x26282a)
    m.lathe([(0.1, 0), (0.09, 0.03), (0.036, 0.05)], "metal", shade(GREY, 0.7), at=(2.6, 0.6, 0), sides=10)
    return finish(m, reach=1.0, high=0.35, earth=0.4)


def roof(m, ys):
    """The curved sheet, from above, from below and at both ends."""
    for a, b in zip(ys, ys[1:]):
        za, zb = roof_z(a), roof_z(b)
        m.face([(-2.17, a, za + 0.06), (2.17, a, za + 0.06), (2.17, b, zb + 0.06), (-2.17, b, zb + 0.06)], "body", 0xf4f4f4)
        m.face([(-2.17, b, zb), (2.17, b, zb), (2.17, a, za), (-2.17, a, za)], "matte", 0xd9d6cc)
    return m


def near():
    m = Kit()
    m.face([(-2.25, -0.8, 0.04), (2.25, -0.8, 0.04), (2.25, 0.8, 0.04), (-2.25, 0.8, 0.04)], "concrete", 0xb9b2a5)
    roof(m, [-0.88, -0.35, 0.2, 0.9])
    for x in (-1.9, 0.0, 1.9):
        rod(m, (x, -0.62, 0), (x, -0.62, 2.6), 0.055, "metal", GREY)
    zf = roof_z(0.9)
    hull(m, (0, 0.92, zf), (4.34, 0.05, 0.2), "matte", WHITE, "xXyY")
    m.face([(-1.8, 0.86, zf - 0.11), (1.8, 0.86, zf - 0.11), (1.8, 0.95, zf - 0.11), (-1.8, 0.95, zf - 0.11)][::-1], "lamp", 0xfff0cc)
    m.face([(-1.85, -0.62, 0.42), (1.85, -0.62, 0.42), (1.85, -0.62, 2.21), (-1.85, -0.62, 2.21)], "glass", 0x4f6d78, both=True)
    m.face([(-1.85, -0.6, 1.67), (1.85, -0.6, 1.67), (1.85, -0.6, 1.77), (-1.85, -0.6, 1.77)][::-1], "matte", 0xd8dcda)
    hull(m, (-1.94, -0.02, 1.32), (0.09, 1.08, 1.86), "metal", GREY)
    for s in (1, -1):
        for k, (pts, col) in enumerate((([(-0.46, -0.84), (0.46, -0.84), (0.46, 0.84), (-0.46, 0.84)], 0xf0c65a), ([(-0.46, -0.84), (0.46, -0.84), (0.46, 0.08), (-0.46, -0.1)], 0x3e7a52), ([(-0.12 + 0.2 * math.cos(i / 6 * math.tau), 0.42 + 0.2 * math.sin(i / 6 * math.tau)) for i in range(6)], 0xd8502c))):
            m.face([(-1.94 + s * (0.051 + 0.006 * k), -0.02 + u * s, 1.32 + v) for u, v in pts], "matte", col)
    hull(m, (0.15, -0.3, 0.47), (2.9, 0.4, 0.05), "matte", WOOD, "YZxX")
    hull(m, (0.15, -0.3, 0.24), (2.6, 0.3, 0.42), "metal", shade(GREY, 0.5), "xXY")
    m.face([(-1.3, -0.52, 0.68), (1.6, -0.52, 0.68), (1.6, -0.52, 0.89), (-1.3, -0.52, 0.89)][::-1], "matte", shade(WOOD, 0.95))
    rod(m, (2.6, 0.6, 0), (2.6, 0.6, 2.21), 0.045, "metal", GREY)
    hull(m, (2.6, 0.6, 2.5), (0.5, 0.05, 0.6), "body", 0xffffff)
    for s in (1, -1):
        for k, (w, h, z, c) in enumerate(((0.32, 0.36, 0.0, WHITE), (0.26, 0.11, 0.07, 0x2b4650))):
            m.face([(2.6 - s * u * w / 2, 0.6 + s * (0.031 + 0.006 * k), 2.5 + z + v * h / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "matte", c)
    return lite(m)


def far():
    m = Kit()
    roof(m, [-0.88, 0.05, 0.94])
    m.face([(-2.17, 0.945, 2.32), (2.17, 0.945, 2.32), (2.17, 0.945, 2.52), (-2.17, 0.945, 2.52)][::-1], "matte", WHITE)
    m.face([(-1.85, -0.62, 0.4), (1.85, -0.62, 0.4), (1.85, -0.62, 2.5), (-1.85, -0.62, 2.5)], "glass", 0x4f6d78, both=True)
    hull(m, (-1.94, -0.02, 1.25), (0.09, 1.04, 2.4), "matte", 0xb09a50, "xXY")
    hull(m, (0.15, -0.3, 0.25), (2.9, 0.4, 0.5), "matte", shade(WOOD, 0.8), "YZ")
    rod(m, (2.6, 0.6, 0), (2.6, 0.6, 2.21), 0.05, "metal", GREY)
    return lite(hull(m, (2.6, 0.6, 2.5), (0.5, 0.05, 0.6), "body", 0xffffff, "yYxX"))


save("street", "shelter", close=shelter(), near=near(), far=far())
