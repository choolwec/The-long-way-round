"""Car park lamp, 7 m high, with two arms along x and heads that glow at night."""
from yard_common import *


def build(q):
    m = Kit()
    n = (3, 6, 12)[q]
    H = 6.8
    m.tube((0, 0, 0.1 if q else 0), (0, 0, H), 0.085, "metal", 0x6d767c, sides=n, r2=0.055, caps=False)
    if q:
        m.lathe([(0.27, 0), (0.27, 0.55), (0.22, 0.62), (0, 0.62)], "matte", 0xe2b12e, sides=16 if q == 2 else 8)
        m.lathe([(0.275, 0.2), (0.275, 0.4)], "matte", 0x2b2b2d, sides=16 if q == 2 else 8)
    for s in (1, -1):
        if q == 2:
            m.sweep([(0, 0, H - 0.35), (s * 0.35, 0, H + 0.05), (s * 0.9, 0, H + 0.16)], 0.04, "metal", 0x6d767c, sides=8)
        else:
            m.tube((0, 0, H - 0.2), (s * 0.9, 0, H + 0.14), 0.045, "metal", 0x6d767c, sides=3, caps=False)
        slab(m, (s * 1.25, 0, H + 0.17), (0.85, 0.34, 0.12), "metal", 0x8d9599, q, 0.04)
        m.face([(s * 1.25 - 0.32, -0.12, H + 0.1), (s * 1.25 - 0.32, 0.12, H + 0.1), (s * 1.25 + 0.32, 0.12, H + 0.1), (s * 1.25 + 0.32, -0.12, H + 0.1)], "lamp", 0xfff2d0)
    return m


finish("yard_twin_lamp", build, shadow=0.4, dust=0.3)
