"""Sandpit edged with timber, with corner seats, a castle and forgotten toys."""
from yard_common import *

W = 1.75
SAND = 0xdcc48e


def height(x, y):
    e = max(0.0, 1 - max(abs(x), abs(y)) / (W - 0.1)) ** 0.5
    return 0.09 + 0.16 * e * (0.7 + 0.8 * bump((x, y, 0), 1.0, 2.2)) + 0.02 * bump((x, y, 0), 0.25, 5.0)


def build(q):
    m = Kit()
    n = (1, 8, 18)[q]
    grid(m, lambda u, v: ((u * 2 - 1) * (W - 0.08), (v * 2 - 1) * (W - 0.08), height((u * 2 - 1) * (W - 0.08), (v * 2 - 1) * (W - 0.08))), n, n, "dirt",
         lambda p: shade(SAND, 0.86 + 0.9 * (p.z - 0.09) + 0.1 * bump(p, 0.3)))
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for h, dy in ((0.09, 0.0), (0.24, 0.1)) if q else ((0.16, 0.0),):
            t = 0.15 if q else 0.31
            slab(m, (c * W - s * dy, s * W + c * dy, h), (0.17, W * 2 + 0.17 - 0.02, t), "matte", shade(0x86643f, 0.9 + 0.1 * ((k * 7 + (h > 0.2) * 3) % 4)), q, 0.02, turn=(0, 0, a))
        # A board across the corner to sit on.
        x, y = (c - s) * W, (s + c) * W
        d = 0.75
        tri = [(x, y), (x - (c - s) * 0 - c * d, y - s * d), (x + s * d, y - c * d)]
        tri = tri if (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0]) > 0 else [tri[0], tri[2], tri[1]]
        top, low = 0.36, 0.32
        m.face([(*p, top) for p in tri], "matte", 0x94703f)
        if q:
            for i in range(3):
                a0, b0 = tri[i], tri[(i + 1) % 3]
                m.face([(*a0, low), (*b0, low), (*b0, top), (*a0, top)], "matte", 0x8a6a42)
    if q:
        g = 14 if q == 2 else 6
        for i, (dx, dy, h) in enumerate([(0.0, 0.0, 0.3), (0.28, 0.05, 0.2), (0.05, 0.3, 0.2), (0.32, 0.33, 0.2)] if q == 2 else [(0.0, 0.0, 0.3), (0.28, 0.2, 0.2)]):
            x, y = -0.75 + dx, 0.45 + dy
            z = height(x, y) - 0.04
            m.lathe([(0.14, 0), (0.11, h), (0.075, h + 0.005), (0, h + 0.005)], "dirt", shade(SAND, 0.84), at=(x, y, z), sides=g)
        x, y = 0.45, -0.35
        m.lathe([(0.09, 0), (0.13, 0.22), (0.11, 0.22), (0.075, 0.03), (0, 0.03)], "body", 0xffffff, at=(x, y, height(x, y)), turn=(0.1, 0.16, 0), sides=g)
        x, y = 0.05, -0.75
        m.box((x, y, height(x, y) + 0.05), (0.42, 0.03, 0.03), "matte", 0x2f7f5a, turn=(0, 0.05, 0.6))
        m.box((x + 0.21, y + 0.145, height(x + 0.21, y + 0.145) + 0.045), (0.2, 0.15, 0.015), "matte", 0x2f7f5a, turn=(0, 0.2, 0.6))
        if q == 2:
            m.lathe([(0, 0), (0.1, 0.0), (0.13, 0.05), (0.1, 0.12), (0, 0.13)], "matte", 0x2f6fae, at=(0.85, 0.75, height(0.85, 0.75)), sides=12)
    return m


finish("yard_sandpit", build, near=190, far=40, shadow=0.38, foot=0.05, dust=0.2)
