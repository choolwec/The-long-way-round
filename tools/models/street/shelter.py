"""Bus shelter. Replaces the built-in one. Open towards +y, the road; x runs along the kerb. Its colour is that of the bus lines."""
from street_common import *

GREY, WOOD = 0x6d6f6e, 0x9a6f45
W2 = 2.05


def roof_z(y):
    """The curve of the roof: highest a little behind the middle."""
    t = (y + 0.1) / 0.95
    return 2.52 + 0.16 * (1 - t * t)


def shelter(close):
    m = Kit()
    bev = 0.012 if close else 0
    m.box((0, 0.0, 0.02), (4.5, 1.6, 0.04), "concrete", 0xb9b2a5, bevel=bev, steps=1)
    s = 10 if close else 4
    for x in (-1.9, 0.0, 1.9):
        m.tube((x, -0.62, 0.04), (x, -0.62, 2.5), 0.045, "metal", GREY, sides=s, caps=False)
        # Ribs bend over from the back posts and carry the roof.
        pts = [(x, -0.62, 2.3), (x, -0.55, 2.5), (x, -0.1, 2.61), (x, 0.4, 2.56), (x, 0.8, 2.45)]
        m.sweep(pts if close else pts[1::3], 0.032, "metal", GREY, sides=8 if close else 3)
        if x and close:
            m.lathe([(0.09, 0.04), (0.09, 0.06), (0.047, 0.08)], "metal", shade(GREY, 0.8), at=(x, -0.62, 0), sides=10)
    # Roof: a curved sheet with a white edge.
    n = 10 if close else 4
    ys = [-0.85 + 1.75 * i / n for i in range(n + 1)]
    for (a, b) in zip(ys, ys[1:]):
        za, zb = roof_z(a), roof_z(b)
        m.face([(-2.15, a, za + 0.05), (2.15, a, za + 0.05), (2.15, b, zb + 0.05), (-2.15, b, zb + 0.05)], "body", 0xf4f4f4)
        m.face([(-2.15, b, zb), (2.15, b, zb), (2.15, a, za), (-2.15, a, za)], "matte", 0xd9d6cc)
        for s2 in (1, -1):
            q = [(2.15 * s2, a, za), (2.15 * s2, b, zb), (2.15 * s2, b, zb + 0.05), (2.15 * s2, a, za + 0.05)]
            m.face(q if s2 > 0 else q[::-1], "body", 0xffffff)
    if close:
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
        if close:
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
        if close:
            flat([(0.46, -0.84), (-0.46, -0.84), (-0.46, -0.1), (0.46, 0.08)], 0x3e7a52, 0.002)
            flat([(0.2, -0.84), (-0.28, -0.84), (0.05, -0.02), (0.12, -0.005)], 0x4a4a4e, 0.004)
            flat([(0.2 * math.cos(t) - 0.12, 0.42 + 0.2 * math.sin(t)) for t in [-i / 14 * math.tau for i in range(14)]], 0xd8502c, 0.002)
        else:
            flat([(0.46, -0.84), (-0.46, -0.84), (-0.46, -0.1), (0.46, 0.08)], 0x3e7a52, 0.004)
    # Bench: slats on brackets.
    for i in range(4 if close else 1):
        y = -0.46 + i * 0.105 if close else -0.3
        m.box((0.15, y, 0.47), (2.9, 0.085 if close else 0.4, 0.04), "matte", WOOD, bevel=0.008 if close else 0, steps=1)
    if close:
        for z in (0.72, 0.85):
            m.box((0.15, -0.53, z), (2.9, 0.03, 0.09), "matte", shade(WOOD, 0.95), bevel=0.008, steps=1)
    for x in (-1.1, 0.15, 1.4) if close else (-1.1, 1.4):
        m.box((x, -0.3, 0.24), (0.06, 0.34, 0.42), "metal", shade(GREY, 0.7))
    # Timetable on the right-hand post.
    m.box((1.9, -0.45, 1.5), (0.05, 0.3, 0.5), "matte", WHITE, bevel=bev, steps=1)
    # The flag at the kerb: a plate in the colour of the lines, with a small bus on it.
    m.tube((2.6, 0.6, 0), (2.6, 0.6, 2.86), 0.035, "metal", GREY, sides=s)
    m.box((2.6, 0.6, 2.5), (0.5, 0.05, 0.6), "body", 0xffffff, bevel=0.02 if close else 0)
    for sy in (1, -1):
        def on(cx, cz, w, h, col, k=0.0):
            m.box((2.6 + cx, 0.6 + (0.027 + k) * sy, 2.5 + cz), (w, 0.004, h), "matte", col)
        on(0, 0.02, 0.32, 0.3, WHITE)
        if close:
            on(0, 0.07, 0.26, 0.11, 0x2b4650, 0.003)
            on(-0.1, -0.075, 0.05, 0.04, 0xe0a92e, 0.003)
            on(0.1, -0.075, 0.05, 0.04, 0xe0a92e, 0.003)
            on(-0.1, -0.15, 0.06, 0.05, 0x26282a)
            on(0.1, -0.15, 0.06, 0.05, 0x26282a)
    if close:
        m.lathe([(0.1, 0), (0.09, 0.03), (0.036, 0.05)], "metal", shade(GREY, 0.7), at=(2.6, 0.6, 0), sides=10)
    return finish(m, reach=1.0, high=0.35, earth=0.4)


far = Kit()
far.box((0, 0.02, 2.6), (4.3, 1.78, 0.14), "body", 0xf4f4f4)
far.face([(-1.85, -0.62, 0.4), (1.85, -0.62, 0.4), (1.85, -0.62, 2.3), (-1.85, -0.62, 2.3)], "glass", 0x4f6d78, both=True)
far.box((-1.94, -0.02, 1.3), (0.09, 1.0, 1.8), "matte", 0xb09a50)
far.box((0.1, -0.3, 0.3), (2.8, 0.34, 0.4), "matte", shade(WOOD, 0.7))
far.tube((1.9, -0.6, 0), (1.9, -0.6, 2.5), 0.05, "metal", GREY, sides=3, caps=False)
far.tube((2.6, 0.6, 0), (2.6, 0.6, 2.86), 0.04, "metal", GREY, sides=3, caps=False)
far.box((2.6, 0.6, 2.5), (0.5, 0.05, 0.6), "body", 0xffffff)
save("street", "shelter", close=shelter(True), near=shelter(False), far=far)
