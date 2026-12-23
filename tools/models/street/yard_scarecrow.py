"""Scarecrow in an old coat and a straw hat, 2 m high. The coat takes the colour given by the game."""
from yard_common import *

STRAW = 0xcfae62


def build(q):
    m = Kit()
    n = (4, 5, 12)[q]
    m.tube((0, 0, 0), (0, 0, 1.75), 0.03 if q else 0.05, "matte", 0x7d6446, sides=n if q == 2 else 3)
    m.tube((0, -0.85, 1.38), (0, 0.85, 1.42), 0.025, "matte", 0x7d6446, sides=n if q else 3)
    prof = [(0.33, 0.68), (0.27, 0.95), (0.2, 1.15), (0.24, 1.38), (0.1, 1.5)] if q else [(0.33, 0.68), (0.2, 1.45)]
    part = Kit().lathe(prof, "body", 0xffffff, sides=n * 2 if q == 2 else n)
    for v in part.bm.verts:
        v.co.x *= 0.65
        if v.co.z < 0.7:
            v.co.z += 0.07 * bump(v.co, 0.15)
    part.paint(lambda p, nn, c, k: shade(c, 0.88 + 0.25 * bump(p, 0.12)))
    m.join(part)
    for s in (1, -1):
        m.tube((0, s * 0.16, 1.4), (0, s * 0.68, 1.38), 0.085, "body", 0xe8e8e8, sides=n, r2=0.1, caps=q > 0)
        for i in range((0, 2, 9)[q]):
            a = i * 2.4
            e = Vector((0.09 * math.cos(a), s * 0.92, 1.37 + 0.09 * math.sin(a)))
            m.face([(0, s * 0.66, 1.4), (0, s * 0.66, 1.35), e], "matte", shade(STRAW, 0.85 + 0.03 * i), both=True)
    m.lathe([(0.05, 1.5), (0.13, 1.58), (0.14, 1.68), (0.09, 1.78), (0, 1.8)] if q == 2 else [(0.08, 1.5), (0.14, 1.66), (0, 1.8)], "matte", 0xd9cba4, sides=n)
    m.lathe([(0.3, 1.71), (0.29, 1.735), (0.14, 1.77), (0.12, 1.9), (0, 1.94)] if q == 2 else [(0.3, 1.71), (0.13, 1.78), (0.1, 1.92), (0, 1.94)] if q else [(0.3, 1.72), (0, 1.94)], "matte", STRAW, sides=n)
    if q == 2:
        for y in (0.05, -0.05):
            m.box((0.125, y, 1.68), (0.02, 0.025, 0.025), "matte", 0x2a2422)
        m.box((0.13, 0, 1.6), (0.015, 0.08, 0.012), "matte", 0x7a3a2c)
        m.box((0.15, 0.1, 1.05), (0.02, 0.12, 0.13), "matte", 0x8a6a3a, turn=(0.1, 0, 0))
        m.lathe([(0.145, 1.755), (0.15, 1.79), (0.14, 1.8)], "matte", 0x7a3a2c, sides=n)
    return m


finish("yard_scarecrow", build, near=130, far=26, foot=0.2, dust=0.3)
