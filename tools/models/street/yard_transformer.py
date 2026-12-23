"""Power transformer on a plinth: a tank with cooling fins, three bushings and an oil drum on top."""
from yard_common import *

GREY = 0x86928e


def bushing(m, x, y, z, h, q):
    n = (3, 5, 14)[q]
    c = 0x7a4632
    if q == 2:
        prof = [(0.17, 0), (0.17, 0.08)]
        k = 7
        for i in range(k):
            zz = 0.1 + (h - 0.2) * i / k
            r = 0.17 - 0.05 * i / k
            prof += [(r * 0.62, zz), (r, zz + 0.05), (r * 0.62, zz + 0.09)]
        prof += [(0.05, h - 0.05), (0, h - 0.05)]
    elif q:
        prof = [(0.17, 0), (0.09, h * 0.3), (0.16, h * 0.4), (0.08, h * 0.65), (0.13, h * 0.75), (0.0, h)]
    else:
        prof = [(0.16, 0), (0, h)]
    m.lathe(prof, "matte", c, at=(x, y, z), sides=n)
    if q:
        m.tube((x, y, z + h - 0.08), (x, y, z + h + 0.12), 0.035, "metal", 0xb9bcbe, sides=max(4, n // 2))


def simple():
    m = Kit()
    m.box((0, 0, 0.13), (3.0, 3.4, 0.26), "concrete", CONCRETE)
    m.box((0, 0, 1.38), (2.2, 2.3, 2.24), "matte", shade(GREY, 0.85))
    for y in (-0.8, 0, 0.8):
        m.lathe([(0.17, 2.49), (0, 3.85)], "matte", 0x7a4632, at=(0.32, y, 0), sides=3)
    m.box((-0.55, 0, 2.95), (0.45, 1.9, 0.6), "matte", shade(GREY, 1.05))
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    slab(m, (0, 0, 0.13), (3.0, 3.4, 0.26), "concrete", CONCRETE, q, 0.03)
    slab(m, (0, 0, 1.35), (1.5, 2.5, 2.1), "matte", GREY, q, 0.03)
    slab(m, (0, 0, 2.44), (1.62, 2.62, 0.1), "matte", shade(GREY, 1.08), q, 0.02)
    if q:
        for y in (-1.0, 0, 1.0):
            for s in (1, -1):
                m.box((s * 0.77, y, 1.35), (0.06, 0.07, 2.0), "matte", shade(GREY, 0.9))
    # Fins on both sides.
    k = (0, 5, 16)[q]
    for s in (1, -1):
        if not k:
            m.box((s * 1.0, 0, 1.3), (0.55, 2.1, 1.5), "matte", shade(GREY, 0.75))
        for i in range(k):
            y = -1.0 + 2.0 * (i + 0.5) / k
            m.box((s * 1.02, y, 1.28), (0.46, 0.035 if q == 2 else 0.12, 1.55), "matte", shade(GREY, 0.95))
        if q:
            for z in (0.62, 1.94):
                m.tube((s * 0.98, -1.05, z), (s * 0.98, 1.05, z), 0.06, "matte", GREY, sides=10 if q == 2 else 4)
                m.box((s * 0.85, 0, z), (0.24, 0.12, 0.12), "matte", GREY)
    for y in (-0.8, 0, 0.8):
        bushing(m, 0.32, y, 2.49, 1.25, q)
        if q:
            m.lathe([(0.12, 2.49), (0.1, 2.85), (0, 2.9)], "matte", 0x7a4632, at=(-0.2, y, 0), sides=10 if q == 2 else 5)
    # The oil drum on brackets.
    m.tube((-0.55, -0.95, 3.0), (-0.55, 0.95, 3.0), 0.26, "matte", shade(GREY, 1.05), sides=(4, 7, 18)[q])
    if q:
        for y in (-0.7, 0.7):
            m.box((-0.55, y, 2.65), (0.12, 0.08, 0.4), "metal", STEEL)
        m.box((0.95, 1.42, 1.15), (0.5, 0.26, 0.9), "matte", 0xb9beb8, bevel=0.02 if q == 2 else 0)
        # A warning plate: a yellow triangle with a dark flash.
        m.face([(1.205, 1.3, 1.25), (1.205, 1.54, 1.25), (1.205, 1.42, 1.46)], "matte", 0xe8c22a)
        if q == 2:
            m.face([(1.21, 1.41, 1.28), (1.21, 1.45, 1.34), (1.21, 1.41, 1.34), (1.21, 1.43, 1.42), (1.21, 1.39, 1.33), (1.21, 1.43, 1.33)], "matte", 0x1c1d1f)
            for s in (1, -1):
                m.tube((s * 0.6, -1.3, 0.35), (s * 0.6, 1.3, 0.35), 0.05, "metal", STEEL, sides=8)
            m.sweep([(-0.55, 0.6, 2.8), (-0.5, 0.5, 2.62), (-0.35, 0.45, 2.52)], 0.03, "metal", STEEL, sides=6)
    return m


finish("yard_transformer", build, near=410, far=41, dust=0.4, rust=0.35, foot=0.5)
