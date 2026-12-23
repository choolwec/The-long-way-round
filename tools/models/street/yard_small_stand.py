"""Three rows of benches for spectators, 6 m long along y. It looks forward."""
from yard_common import *


def simple():
    m = Kit()
    for i in range(3):
        x, z = 0.55 - i * 0.55, 0.45 + i * 0.4
        m.face([(x - 0.2, -3, z), (x + 0.2, -3, z), (x + 0.2, 3, z), (x - 0.2, 3, z)], "body", 0xffffff)
    for y in (-2.7, 2.7):
        m.face([(0.6, y, 0), (0.6, y, 0.4), (-0.72, y, 2.1), (-0.72, y, 0)], "metal", 0x8a8e90, both=True)
    strip(m, (-0.72, -2.95, 2.1), (-0.72, 2.95, 2.1), 0.08, "metal", GALV, out=(1, 0, 0))
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    n = 3
    for i in range(n):
        x, z = 0.55 - i * 0.55, 0.42 + i * 0.4
        for k in range(2 if q == 2 else 1):
            w = 0.14 if q == 2 else 0.3
            slab(m, (x + (0.08 - k * 0.16 if q == 2 else 0), 0, z), (w, 6.0, 0.05), "body", 0xffffff if k == 0 else 0xeeeeee, q, 0.01)
        if i and q:
            slab(m, (x + 0.3, 0, z - 0.38), (0.24, 6.0, 0.04), "matte", 0x9a9c98, q, 0.008)
    if q:
        for y in (-2.7, -0.9, 0.9, 2.7) if q == 2 else (-2.7, 0, 2.7):
            for i in range(n):
                x, z = 0.55 - i * 0.55, 0.42 + i * 0.4
                rod(m, (x, y, 0), (x, y, z), 0.03, "metal", GALV, q, sides=(3, 4, 8))
            rod(m, (0.75, y, 0.05), (-0.75, y, 0.05), 0.03, "metal", GALV, q, sides=(3, 4, 8))
            rod(m, (0.55, y, 0.3), (-0.55, y, 1.12), 0.025, "metal", GALV, q, sides=(3, 4, 8))
            rod(m, (-0.72, y, 0.0), (-0.72, y, 2.15), 0.028, "metal", GALV, q, sides=(3, 4, 8))
        for z in (1.7, 2.12):
            rod(m, (-0.72, -2.95, z), (-0.72, 2.95, z), 0.025, "metal", GALV, q, sides=(3, 4, 8), caps=True)
        if q == 2:
            for s in (1, -1):
                m.sweep([(0.6, s * 2.95, 0.1), (0.6, s * 2.95, 1.2), (-0.72, s * 2.95, 2.12)], 0.024, "metal", GALV, sides=8)
                rod(m, (-0.72, s * 0.9, 0.1), (-0.72, s * 2.7, 1.7), 0.018, "metal", GALV, q)
    else:
        for y in (-2.7, 2.7):
            m.face([(0.6, y, 0), (0.6, y, 0.4), (-0.65, y, 1.2), (-0.65, y, 0)], "metal", 0x8a8e90, both=True)
        strip(m, (-0.72, -2.95, 2.1), (-0.72, 2.95, 2.1), 0.06, "metal", GALV, out=(1, 0, 0))
    return m


finish("yard_small_stand", build, near=115, shadow=0.5, dust=0.3)
