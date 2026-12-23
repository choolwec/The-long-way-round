"""Plaited cap on the point of a four-sided thatched roof, with rolls of grass down the corners.
For a roof of 12.8 by 16 m and 2.8 m high, to be stretched. The origin is the middle of the eaves."""
from home_parts import *

HX, HY, HZ = 6.4, 8.0, 2.8


def cap():
    m = Kit()
    r = random.Random(4)
    n = 4
    # A skirt over the point, following the four slopes.
    for i in range(4):
        sx = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
        p, q = sx[i], sx[(i + 1) % 4]
        for k in range(8):
            f = 8
            t0, t1 = k / f, (k + 1) / f
            a = Vector((p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0, 0))
            b = Vector((p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1, 0))
            for j in range(2):
                s0, s1 = (0.0, 0.17) if j == 0 else (0.16, 0.27)
                lift = 0.13 - 0.05 * j
                s1 += r.uniform(-0.012, 0.012)
                pt = lambda v, s: (v.x * HX * s, v.y * HY * s, HZ * (1 - s) + lift)
                c = shade(0x7c6840 if j == 0 else 0x8a754a, r.uniform(0.9, 1.1))
                f4 = [pt(a, s0), pt(a, s1), pt(b, s1), pt(b, s0)]
                m.face(f4[1:] if s0 == 0 else f4, "matte", c)
                lo = lambda v: (v.x * HX * s1, v.y * HY * s1, HZ * (1 - s1) + 0.02)
                m.face([lo(a), lo(b), pt(b, s1), pt(a, s1)], "matte", shade(c, 0.65))
    for sx in (1, -1):
        for sy in (1, -1):
            top, foot = Vector((sx * HX * 0.24, sy * HY * 0.24, HZ * 0.76 + 0.06)), Vector((sx * HX * 0.99, sy * HY * 0.99, 0.09))
            m.tube(foot, top, 0.11, "matte", 0x7f6b44, sides=8, caps=True)
            for i in range(12):
                p = foot.lerp(top, (i + 0.5) / 12)
                d = (top - foot).normalized() * 0.03
                m.tube(p - d, p + d, 0.125, "matte", 0x6d5a38, sides=8)
    m.lathe([(0.22, HZ + 0.02), (0.26, HZ + 0.18), (0.14, HZ + 0.32), (0.05, HZ + 0.6), (0, HZ + 0.62)], "matte", 0x80693f, sides=10)
    m.lathe([(0.16, HZ + 0.27), (0.18, HZ + 0.3), (0.15, HZ + 0.33)], "matte", 0x5a482c, sides=10)
    return m


def plain(lip):
    m = Kit()
    s = 0.27
    pts = [(sx * HX * s, sy * HY * s, HZ * (1 - s) + 0.11) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        m.face([a, b, (0, 0, HZ + 0.12)], "matte", 0x84704a)
        if lip:
            m.face([(a[0], a[1], a[2] - 0.12), (b[0], b[1], b[2] - 0.12), b, a], "matte", 0x5a4c30)
        # A roll of grass down each corner.
        foot, top = Vector((a[0] / s * 0.99, a[1] / s * 0.99, 0.02)), Vector((a[0], a[1], a[2] - 0.06))
        side = Vector((0, 0, 1)).cross(top - foot).normalized() * 0.13
        up = Vector((0, 0, 0.14))
        if lip:
            m.face([foot + side, foot + up, top + up, top + side], "matte", 0x7f6b44)
            m.face([foot + up, foot - side, top - side, top + up], "matte", 0x7f6b44)
        else:
            m.face([foot + side + up / 2, foot - side + up / 2, top - side + up / 2, top + side + up / 2], "matte", 0x7f6b44)
    return m.lathe([(0.26, HZ + 0.05), (0, HZ + 0.6)], "matte", 0x80693f, sides=4)


save("buildings", "home_thatch_ridge", close=cap().occlude(0.35, 0.5, ground=False), near=plain(True), far=plain(False))
