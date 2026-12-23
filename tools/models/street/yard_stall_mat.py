"""Goods laid out on a woven mat, for under an umbrella: tomatoes in heaps, sweet potatoes, greens, a basket and a stool."""
from yard_common import *


def build(q):
    m = Kit()
    # The mat, with bands along its edges.
    ln, w = 1.45, 0.95
    n = (1, 3, 11)[q]
    for i in range(n):
        x0, x1 = (i / n * 2 - 1) * w, ((i + 1) / n * 2 - 1) * w
        m.box(((x0 + x1) / 2, 0, 0.015), (x1 - x0, ln * 2, 0.03), "matte", ((0xc9ab72, 0xa8543a) if i % 5 == 1 or i % 5 == 4 else (0xd2b67e if q else 0xc09a68, 0xbf9f66))[i % 2 if i % 5 not in (1, 4) else 1])
    # Heaps, each on its own plate or sack.
    piles = [(0.5, -1.0, 0xd23a26), (0.5, -0.45, 0xd8452a), (0.5, 0.1, 0xe89a2c), (0.5, 0.65, 0xb5653a), (-0.1, -0.9, 0x7da63a), (-0.1, -0.3, 0xc98a4a), (-0.1, 0.35, 0xd23a26)]
    for k, (x, y, c) in enumerate(piles):
        if q == 2:
            m.lathe([(0.2, 0.03), (0.24, 0.06), (0, 0.05)], "matte", 0xe9e2d0 if k % 2 else 0x2c6fb0, at=(x, y, 0), sides=6 if q == 1 else 14)
        heap(m, (x, y, 0.05), 0.2, 0.2, 0.22, q, "matte", c, k * 1.3, 0.052, (0, 0, 15)) if q else m.lathe([(0.29, 0.03), (0, 0.27)], "matte", c, at=(x, y, 0), sides=3)
    # Bunches of greens.
    for i in range((0, 5, 24)[q]):
        a = i * 2.4
        o = Vector((-0.1 + 0.16 * math.cos(a) * math.sqrt(i / 24), 0.95 + 0.25 * math.sin(a), 0.04))
        d = Vector((math.cos(a * 1.7) * 0.7, math.sin(a * 1.7) * 0.7, 0.45 + 0.3 * (i % 3))) * 0.27
        s = Vector((-math.sin(a), math.cos(a), 0)) * (0.05 if q == 2 else 0.1)
        m.face([o - s * 0.4, o + s * 0.4, o + d + s, o + d - s], "matte", shade(0x4f8a34, 0.85 + 0.03 * i), both=True)
    # Basket and stool behind.
    s = (4, 6, 18)[q]
    m.lathe([(0.2, 0), (0.29, 0.22), (0.3, 0.25), (0.27, 0.25), (0.24, 0.15), (0, 0.15)] if q == 2 else [(0.2, 0), (0.3, 0.25), (0.24, 0.2)] if q else [(0.2, 0), (0.3, 0.25), (0, 0.2)], "matte", 0xa87a44, at=(-0.68, 0.75, 0.03), sides=s)
    if q == 2:
        for z, r in ((0.08, 0.24), (0.16, 0.268)):
            m.lathe([(r - 0.01, z - 0.012), (r + 0.012, z), (r - 0.01, z + 0.012)], "matte", 0x6a4526, at=(-0.68, 0.75, 0.03), sides=s)
    if q:
        heap(m, (-0.68, 0.75, 0.19), 0.24, 0.24, 0.15, q, "matte", 0xe8d04a, 9, 0.05, (0, 0, 14))
    slab(m, (-1.0, -0.45, 0.28), (0.3, 0.36, 0.05), "matte", 0x7d5a38, q, 0.012)
    if q:
        for x in (-0.12, 0.12):
            m.box((-1.0 + x, -0.45, 0.13), (0.04, 0.3, 0.27), "matte", 0x6a4c30)
    return m


finish("yard_stall_mat", build, near=270, far=28, shadow=0.5, foot=0.0, patch=0.08, size=0.2)
