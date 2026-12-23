"""Pay machine of a car park under a small roof, with a bin beside it. The roof takes the colour given by the game. It faces backwards, to the cars."""
from yard_common import *


def simple():
    m = Kit()
    m.box((0, 0, 2.56), (1.95, 2.45, 0.15), "body", 0xffffff)
    strip(m, (0.63, -0.95, 1.3), (0.63, 0.95, 1.3), 2.4, "matte", 0x5a6c74, out=(1, 0, 0))
    m.box((0.25, 0, 0.9), (0.45, 0.66, 1.8), "matte", 0x3a4a58)
    m.face([(-0.85, -1.1, 0.14), (0.85, -1.1, 0.14), (0.85, 1.1, 0.14), (-0.85, 1.1, 0.14)], "concrete", CONCRETE)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    slab(m, (0, 0, 0.07), (1.7, 2.2, 0.14), "concrete", CONCRETE, q, 0.02)
    # Machine.
    slab(m, (0.25, 0, 0.95), (0.45, 0.66, 1.62), "matte", 0x3a4a58, q, 0.04)
    if q:
        x = 0.02
        slab(m, (x, 0, 1.35), (0.03, 0.56, 0.62), "matte", 0xd9dcd8, q, 0.01)
        m.box((x - 0.02, 0.08, 1.5), (0.02, 0.28, 0.2), "lamp", 0x9fc8b0)
        m.box((x - 0.02, -0.17, 1.5), (0.02, 0.1, 0.1), "matte", 0x2f8a4a)
        m.box((x - 0.02, -0.17, 1.3), (0.02, 0.1, 0.14), "matte", 0xe2b12e)
        m.box((x - 0.02, 0.08, 1.24), (0.02, 0.2, 0.04), "matte", 0x17191b)
        m.box((x - 0.01, 0, 0.72), (0.03, 0.34, 0.16), "matte", 0x17191b)
        if q == 2:
            for i in range(3):
                for j in range(4):
                    m.box((x - 0.02, 0.14 - 0.06 * i, 1.16 - 0.045 * j), (0.015, 0.04, 0.03), "metal", 0xb9bcbe)
    # Roof on two posts, with a round lamp and a band.
    for y in (-0.95, 0.95):
        rod(m, (0.62, y, 0.1), (0.62, y, 2.5), 0.05, "metal", 0x7a8088, q, sides=(3, 6, 12))
        if q:
            rod(m, (0.62, y, 2.1), (-0.2, y, 2.46), 0.03, "metal", 0x7a8088, q, sides=(3, 4, 8))
    slab(m, (0, 0, 2.56), (1.95, 2.45, 0.15), "body", 0xffffff, q, 0.05)
    if q:
        m.box((0, 0, 2.475), (1.6, 2.1, 0.03), "matte", 0xe8e6dd)
        m.face([(0.1 - 0.25, -0.6, 2.455), (0.1 - 0.25, 0.6, 2.455), (0.1 + 0.05, 0.6, 2.455), (0.1 + 0.05, -0.6, 2.455)], "lamp", 0xfff2d0)
        # Glass at the back.
        m.box((0.66, 0, 1.35), (0.03, 1.8, 1.7), "glass", 0x5a7078)
        m.lathe([(0.17, 0.14), (0.19, 0.8), (0.16, 0.86), (0, 0.88)], "matte", 0x3f5f48, at=(0.3, 0.75, 0), sides=16 if q == 2 else 7)
    return m


finish("yard_pay_machine", build, near=105, dust=0.3)
