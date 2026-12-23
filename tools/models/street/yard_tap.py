"""A public tap: a standpipe on a concrete apron with a drain, and buckets, cans and a drum waiting their turn."""
from yard_common import *

CANS = [(0.95, 0.75, 0xe8c22e), (1.15, 0.3, 0x2f6fb0), (1.2, -0.25, 0xe8c22e), (0.8, -0.85, 0xe9e4d8), (-0.75, 0.95, 0xc8452f)]


def can(m, q, x, y, c, turn):
    """A 20-litre can."""
    if q < 2:
        m.box((x, y, 0.29), (0.2, 0.3, 0.42), "matte", c, turn=(0, 0, turn), top=(0.7, 0.8))
        return
    m.box((x, y, 0.27), (0.19, 0.29, 0.36), "matte", c, turn=(0, 0, turn), bevel=0.03)
    d = Vector((-math.sin(turn), math.cos(turn), 0))
    o = Vector((x, y, 0.47))
    m.tube(o + d * 0.08, o + d * 0.08 + Vector((0, 0, 0.06)), 0.03, "matte", 0x2c2f33, sides=8)
    m.sweep([o - d * 0.12 - Vector((0, 0, 0.03)), o - d * 0.1 + Vector((0, 0, 0.05)), o + d * 0.02 + Vector((0, 0, 0.05)), o + d * 0.04 - Vector((0, 0, 0.03))], 0.016, "matte", c, sides=5)


def build(q):
    m = Kit()
    if q:
        slab(m, (0.15, 0, 0.02), (2.5, 2.3, 0.14), "concrete", CONCRETE, q, 0.03)
        # A darker wet place under the spout.
        disc(m, (0.42, 0, 0.095), 0.5, 0.42, "matte", 0x6a665e, sides=12 if q == 2 else 6, wob=0.2)
        slab(m, (-0.25, 0, 0.55), (0.34, 0.42, 1.0), "concrete", 0xc4bcae, q, 0.02)
        m.box((-0.25, 0, 1.07), (0.42, 0.5, 0.06), "concrete", 0xb0a89a)
        rod(m, (-0.05, 0, 0.92), (0.24, 0, 0.92), 0.03, "metal", GALV, q)
        rod(m, (0.24, 0, 0.94), (0.24, 0, 0.78), 0.03, "metal", GALV, q)
    else:
        m.face([(-1.1, -1.15, 0.09), (1.4, -1.15, 0.09), (1.4, 1.15, 0.09), (-1.1, 1.15, 0.09)], "concrete", CONCRETE)
        m.box((-0.25, 0, 0.58), (0.34, 0.45, 1.0), "concrete", 0xc4bcae)
    if q == 2:
        m.box((0.18, 0, 1.0), (0.03, 0.14, 0.025), "metal", 0xb8402c)
        for s in (1, -1):
            m.box((0.15, s * 1.1, 0.12), (2.5, 0.1, 0.08), "concrete", 0xa8a093, bevel=0.02)
        m.tube((0.24, 0, 0.78), (0.24, 0, 0.42), 0.012, "glass", 0xbcd6de, sides=6)
        m.lathe([(0.13, 0), (0.17, 0.3), (0.155, 0.3), (0.12, 0.03), (0, 0.03)], "body", 0x3f8f62, at=(0.24, 0, 0.1), sides=18)
        disc(m, (0.24, 0, 0.36), 0.145, 0.145, "glass", 0x7fa6b0, sides=14)
    elif q == 1:
        m.tube((0.24, 0, 0.1), (0.24, 0, 0.4), 0.15, "matte", 0x3f8f62, sides=6)
    for i, (x, y, c) in enumerate(CANS):
        if q or i in (0, 2):
            can(m, q, x, y, c, i * 1.3)
    # The drum.
    m.tube((-0.85, -0.75, 0), (-0.85, -0.75, 0.9), 0.3, "matte", 0x2f5f8a, sides=(4, 7, 22)[q])
    if q == 2:
        for z in (0.02, 0.3, 0.6, 0.88):
            m.lathe([(0.3, z - 0.015), (0.315, z), (0.3, z + 0.015)], "matte", 0x2a557c, at=(-0.85, -0.75, 0), sides=22)
        disc(m, (-0.85, -0.75, 0.905), 0.27, 0.27, "matte", 0x24486a, sides=22)
    return m


finish("yard_tap", build, near=96, far=28, shadow=0.5, foot=0.2, dust=0.4)
