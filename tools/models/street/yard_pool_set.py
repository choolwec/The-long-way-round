"""Two loungers with towels and a small table between them. The towels take the colour given by the game. They look forward."""
from yard_common import *


def lounger(q, tip):
    m = Kit()
    wood, cloth = 0xc9a878, 0xf4f1e8
    if q == 0:
        m.box((0.32, 0, 0.2), (1.25, 0.6, 0.4), "matte", shade(wood, 0.9))
        for x0, x1, mat, c in ((-0.3, 0.3, "matte", cloth), (0.3, 0.95, "body", 0xffffff)):
            m.face([(x0, -0.3, 0.42), (x1, -0.3, 0.42), (x1, 0.3, 0.42), (x0, 0.3, 0.42)], mat, c)
        a = Vector((-0.3, 0, 0.42))
        return strip(m, a, a + Vector((-0.75 * math.cos(tip), 0, 0.75 * math.sin(tip))), 0.6, "matte", cloth)
    if q:
        for s in (1, -1):
            m.box((0.0, s * 0.3, 0.27), (1.9, 0.05, 0.06), "matte", wood)
        for x in (0.8, -0.75):
            for s in (1, -1):
                m.box((x, s * 0.3, 0.13), (0.06, 0.05, 0.26), "matte", shade(wood, 0.85))
    else:
        m.box((0, 0, 0.15), (1.85, 0.6, 0.28), "matte", shade(wood, 0.8))
    slab(m, (0.32, 0, 0.35), (1.25, 0.56, 0.1), "matte", cloth, q, 0.04)
    part = Kit()
    slab(part, (-0.36, 0, 0.0), (0.74, 0.56, 0.1), "matte", cloth, q, 0.04)
    if q:
        slab(part, (-0.58, 0, 0.09), (0.24, 0.44, 0.08), "body", 0xe8e8e8, q, 0.035)
    m.join(part, at=(-0.3, 0, 0.35), turn=(0, tip, 0))
    # A towel over the foot.
    slab(m, (0.55, 0.02, 0.408), (0.55, 0.6, 0.02), "body", 0xffffff, q, 0.006)
    if q == 2:
        for i in range(3):
            m.box((0.38 + i * 0.16, 0.02, 0.42), (0.04, 0.6, 0.004), "matte", 0xf4f1e8)
    return m


def build(q):
    m = Kit()
    m.join(lounger(q, 0.6), at=(0, 0.62, 0))
    m.join(lounger(q, 0.42), at=(0, -0.62, 0))
    n = (5, 9, 20)[q]
    m.lathe([(0, 0.38), (0.2, 0.385), (0.21, 0.4), (0, 0.405)] if q else [(0.21, 0.38), (0, 0.4)], "matte", 0xe8e2d4, at=(-0.45, 0, 0), sides=n)
    if q:
        m.tube((-0.45, 0, 0), (-0.45, 0, 0.38), 0.03, "matte", 0xc9c0ae, sides=n)
        m.lathe([(0.03, 0.4), (0.04, 0.54), (0, 0.54)], "glass", 0xe08a3a, at=(-0.4, 0.06, 0), sides=8 if q == 2 else 4)
        m.lathe([(0.03, 0.4), (0.04, 0.54), (0, 0.54)], "glass", 0x7ac06a, at=(-0.5, -0.07, 0), sides=8 if q == 2 else 4)
    return m


finish("yard_pool_set", build, near=160, far=36, foot=0.1, dust=0.15)
