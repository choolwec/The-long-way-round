"""Tool shed of odd sheets, 2.4 by 2.6 m, with a water drum and garden tools. The door takes the colour given by the game."""
from yard_common import *

HX, HY = 1.2, 1.3


def build(q):
    m = Kit()
    f, b = 2.15, 1.85  # height in front and behind
    top = lambda x: b + (f - b) * (x + HX) / (2 * HX)
    n = (1, 4, 16)[q]
    greys = [0x8f9498, 0x9aa0a0, 0x87796a, 0x7f878c, 0x94836e]
    for s in (1, -1):
        for i in range(n):
            y0, y1 = -HY + 2 * HY * i / n, -HY + 2 * HY * (i + 1) / n
            c = greys[(i * 4 // n * 3 + s + 1) % 5] if q else 0x8c8e8c
            d = 0.02 * (i % 2) if q == 2 else 0
            h = top(s * HX)
            ps = [(s * (HX - d), y0, 0), (s * (HX - d), y1, 0), (s * (HX - d), y1, h), (s * (HX - d), y0, h)]
            m.face(ps if s > 0 else ps[::-1], "matte", shade(c, 0.92 if i % 2 and q == 2 else 1))
        for i in range(n):
            x0, x1 = -HX + 2 * HX * i / n, -HX + 2 * HX * (i + 1) / n
            c = greys[(i * 4 // n * 2 + s + 3) % 5] if q else 0x8c8e8c
            d = 0.02 * (i % 2) if q == 2 else 0
            ps = [(x0, s * (HY - d), 0), (x1, s * (HY - d), 0), (x1, s * (HY - d), top(x1)), (x0, s * (HY - d), top(x0))]
            m.face(ps if s < 0 else ps[::-1], "matte", shade(c, 0.92 if i % 2 and q == 2 else 1))
    if q == 2:
        m.box((0, 0, 0.92), (2 * HX - 0.06, 2 * HY - 0.06, 1.8), "matte", 0x3a332c)
    # Roof with stones to hold it.
    for i in range(3 if q else 1):
        k = 3 if q else 1
        w = (2 * HY + 0.4) / k
        slab(m, (0.05, -HY - 0.2 + w * (i + 0.5), (f + b) / 2 + 0.05 + 0.012 * (i % 2)), (2 * HX + 0.55, w + 0.06, 0.035), "roof", (0x8f8a80, 0x9a7a5c, 0x86898a)[i], q, 0.008, turn=(0, -math.atan2(f - b, 2 * HX), 0))
    if q:
        for i, (x, y) in enumerate(((0.7, 0.9), (-0.8, 0.5), (0.5, -0.8), (-0.6, -1.0), (0.1, 0.1))):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.12 + 0.02 * (i % 3))
            m._take(bm, "concrete", 0x8d8578, (x, y, top(x) + 0.12), (i, i, 0))
        # The door, ajar no more than a crack, with braces.
        slab(m, (HX + 0.03, 0.35, 0.98), (0.05, 0.85, 1.86), "body", 0xffffff, q, 0.01)
        for z in (0.4, 1.6):
            m.box((HX + 0.065, 0.35, z), (0.03, 0.8, 0.1), "body", 0xc8c8c8)
        m.box((HX + 0.07, 0.02, 1.0), (0.03, 0.05, 0.12), "metal", STEEL)
        # Drum, hoe and rake.
        k = 18 if q == 2 else 8
        m.lathe([(0.29, 0), (0.29, 0.3), (0.31, 0.31), (0.29, 0.33), (0.29, 0.6), (0.31, 0.61), (0.29, 0.63), (0.29, 0.9), (0.26, 0.9), (0.26, 0.78)] if q == 2 else [(0.29, 0), (0.29, 0.9), (0.24, 0.8)], "matte", 0x2f6a8a, at=(HX + 0.4, -0.85, 0), sides=k)
        m.lathe([(0.27, 0.8), (0, 0.8)], "glass", 0x3a5a60, at=(HX + 0.4, -0.85, 0), sides=k)
        for i, y in enumerate((-0.25, -0.38)):
            m.tube((HX + 0.35, y, 0.03), (HX + 0.04, y + 0.05, 1.55), 0.018, "matte", 0x9a7a4a, sides=6 if q == 2 else 3)
            m.box((HX + 0.37, y, 0.05), (0.05, 0.16 + 0.12 * i, 0.09), "metal", 0x6a6d70)
        m.box((HX + 0.02, -0.95, 1.35), (0.04, 0.4, 0.4), "matte", 0x5a4a3a)
        m.box((HX + 0.035, -0.95, 1.35), (0.03, 0.32, 0.32), "glass", 0x2a343a)
    else:
        m.box((HX + 0.02, 0.35, 0.98), (0.05, 0.85, 1.86), "body", 0xf0f0f0)
    return m


finish("yard_shed", build, near=160, far=20, shadow=0.5, dust=0.45, rust=0.5, foot=0.5)
