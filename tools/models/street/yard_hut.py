"""Gate hut of a yard, 3.6 by 4.8 m, with windows all round, a step and an air conditioner. The band round it takes the colour given by the game."""
from yard_common import *

HX, HY, H = 1.7, 2.3, 2.75


def build(q):
    m = Kit()
    wall = 0xd8d0bc
    m.box((0, 0, 0.12), (HX * 2 + 0.3, HY * 2 + 0.3, 0.24), "concrete", CONCRETE)
    slab(m, (0, 0, 0.24 + (H - 0.24) / 2), (HX * 2, HY * 2, H - 0.24), "matte", wall, q, 0.03)
    m.box((0, 0, 0.62), (HX * 2 + 0.03, HY * 2 + 0.03, 0.28), "body", 0xffffff)
    slab(m, (0.15, 0, H + 0.08), (HX * 2 + 0.95, HY * 2 + 0.6, 0.16), "matte", 0x8a8f90, q, 0.03)
    if q:
        m.box((0.15, 0, H + 0.165), (HX * 2 + 0.75, HY * 2 + 0.4, 0.01), "roof", 0x9a9c96)
        # Windows: front and both sides, and a door at the front corner.
        for x, y, a, b, turn in ((HX + 0.02, -0.75, 0.05, 2.2, 0), (-0.1, HY + 0.02, 2.2, 0.05, 0), (-0.1, -HY - 0.02, 2.2, 0.05, 0)):
            m.box((x, y, 1.72), (a + (0.16 if a > 1 else 0), b + (0.16 if b > 1 else 0), 1.16), "matte", 0xf0ede2)
            m.box((x * 1.01 if a < 1 else x, y * 1.008 if b < 1 else y, 1.72), (a, b, 1.0), "glass", 0x2c3c44)
            if q == 2:
                m.box((x * 1.012 if a < 1 else x, y * 1.01 if b < 1 else y, 1.72), (a if a < 1 else 0.05, b if b < 1 else 0.05, 1.0), "matte", 0xf0ede2)
        m.box((HX + 0.02, 1.35, 1.3), (0.06, 0.95, 2.1), "matte", 0x4f6a72)
        m.box((HX + 0.045, 1.35, 1.75), (0.04, 0.5, 0.7), "glass", 0x2c3c44)
        m.box((HX + 0.4, 1.35, 0.1), (0.7, 1.2, 0.2), "concrete", CONCRETE)
        m.box((HX + 0.35, 1.35, 2.5), (0.35, 0.3, 0.1), "lamp", 0xfff2d0)
        slab(m, (-HX - 0.2, 0.9, 2.0), (0.4, 0.8, 0.6), "matte", 0xe0e2de, q, 0.03)
        m.tube((-HX - 0.39, 0.9, 2.0), (-HX - 0.42, 0.9, 2.0), 0.23, "matte", 0x3a3d40, sides=14 if q == 2 else 7)
        m.tube((-0.9, -1.2, H + 0.1), (-0.9, -1.2, H + 1.6), 0.02, "metal", STEEL, sides=4)
    else:
        strip(m, (-0.9, -1.2, H + 0.1), (-0.9, -1.2, H + 1.6), 0.05, "metal", STEEL, out=(1, 0, 0))
        m.box((0, 0, 1.72), (HX * 2 + 0.04, 2.4, 1.0), "glass", 0x2c3c44)
    return m


finish("yard_hut", build, near=140, far=40, shadow=0.5, dust=0.4, foot=0.5)
