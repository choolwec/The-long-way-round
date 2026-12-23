"""Car park lamp, 7 m high, with two arms along x and heads that glow at night."""
from yard_common import *


def simple():
    m = Kit()
    m.tube((0, 0, 0), (0, 0, 6.9), 0.085, "metal", 0x6d767c, sides=3, caps=False)
    strip(m, (-0.85, 0, 6.9), (0.85, 0, 6.9), 0.1, "metal", 0x6d767c, out=(0, 1, 0.5))
    for s in (1, -1):
        strip(m, (s * 0.83, 0, 6.98), (s * 1.68, 0, 6.98), 0.34, "lamp", 0xb9b19c)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    n = (3, 4, 12)[q]
    H = 6.8
    m.tube((0, 0, 0.1 if q else 0), (0, 0, H), 0.085, "metal", 0x6d767c, sides=n, r2=0.055, caps=False)
    if q:
        m.lathe([(0.27, 0), (0.27, 0.55), (0.22, 0.62), (0, 0.62)], "matte", 0xe2b12e, sides=16 if q == 2 else 8)
        m.lathe([(0.275, 0.2), (0.275, 0.4)], "matte", 0x2b2b2d, sides=16 if q == 2 else 8)
    for s in (1, -1):
        if q == 2:
            m.sweep([(0, 0, H - 0.35), (s * 0.35, 0, H + 0.05), (s * 0.9, 0, H + 0.16)], 0.04, "metal", 0x6d767c, sides=8)
        else:
            strip(m, (0, 0, H - 0.2), (s * 0.9, 0, H + 0.14), 0.09, "metal", 0x6d767c, out=(0, 1, 0.5))
        slab(m, (s * 1.25, 0, H + 0.17), (0.85, 0.34, 0.12), "metal", 0x8d9599, q, 0.04)
        # The glass stands out all round, so that its glow is seen from above too.
        m.box((s * 1.25, 0, H + 0.12), (0.93, 0.42, 0.05), "lamp", 0xe6dcc0)
        m.face([(s * 1.25 - 0.32, -0.12, H + 0.1), (s * 1.25 - 0.32, 0.12, H + 0.1), (s * 1.25 + 0.32, 0.12, H + 0.1), (s * 1.25 + 0.32, -0.12, H + 0.1)], "lamp", 0xfff2d0)
    return m


finish("yard_twin_lamp", build, near=90, shadow=0.4, dust=0.3)
