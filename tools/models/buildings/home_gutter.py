"""Eaves board and half-round gutter: 12 m along y, to be stretched. The origin is the lower edge of the roof, which looks to +x."""
from home_parts import *

L = 12.0


def near():
    m = Kit()
    h = L / 2
    plate(m, 0.01, -h, h, -0.2, 0.01, "matte", WHITE)
    m.face([(0.02, -h, -0.15), (0.14, -h, -0.05), (0.14, h, -0.05), (0.02, h, -0.15)][::-1], "metal", 0xd0d0ca)
    m.face([(0.02, -h, -0.05), (0.14, -h, -0.05), (0.14, h, -0.05), (0.02, h, -0.05)], "matte", 0x5c564c)
    return m


def gutter(lod):
    m = Kit()
    h = L / 2
    m.face([(0.01, -h, -0.2), (0.01, h, -0.2), (0.01, h, 0.01), (0.01, -h, 0.01)], "matte", WHITE)
    if lod == 2:
        m.face([(0.01, -h, -0.16), (0.13, -h, -0.03), (0.13, h, -0.03), (0.01, h, -0.16)][::-1], "metal", 0xc9c9c4)
        return m
    k = 7 if lod == 0 else 3
    r = 0.068
    pts = [(0.08 - math.cos(math.pi * i / k) * r, -0.045 - math.sin(math.pi * i / k) * r) for i in range(k + 1)]
    for (a, b), (c, d) in zip(pts, pts[1:]):
        m.face([(a, -h, b), (c, -h, d), (c, h, d), (a, h, b)], "metal", 0xd6d6d0)
        if lod == 0:
            m.face([(a, h, b), (c, h, d), (c, -h, d), (a, -h, b)], "metal", 0x77736a)
    if lod == 1:
        m.face([(0.02, -h, -0.06), (0.14, -h, -0.06), (0.14, h, -0.06), (0.02, h, -0.06)], "matte", 0x4c4740)
    for y in (-h, h):
        m.face([(a, y, b) for a, b in pts][:: 1 if y < 0 else -1], "metal", 0xc4c4be)
    if lod == 0:
        m.sweep([(0.15, y, -0.045) for y in (-h, 0, h)], 0.009, "metal", 0xd6d6d0, sides=6)
        for i in range(13):
            y = -h + 0.2 + (L - 0.4) * i / 12
            for a, b in zip(range(0, k), range(1, k + 1)):
                p, q = pts[a], pts[b]
                m.face([(p[0], y - 0.015, p[1] - 0.006), (q[0] + 0.004, y - 0.015, q[1] - 0.006), (q[0] + 0.004, y + 0.015, q[1] - 0.006), (p[0], y + 0.015, p[1] - 0.006)], "metal", 0xb0b0aa)
    # Dirt under the joints.
    return m.paint(lambda p, n, c, q: shade(c, 0.82 + 0.22 * n3(p, 0.9)))


save("buildings", "home_gutter", close=gutter(0), near=near(), far=gutter(2))
