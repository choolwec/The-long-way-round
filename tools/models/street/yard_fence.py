"""3 m of farm fence: a rough post and three rails, long along y."""
from yard_common import *


def build(q):
    m = Kit()
    if q == 0:
        strip(m, (0, 1.5, 0), (0, 1.5, 1.2), 0.17, "matte", 0x7d6446, out=(1, 1, 0))
        for z, c in ((0.5, 0x7d6548), (1.05, 0x93785a)):
            rail(m, -1.56, 1.56, z, 0.17, "matte", c)
        return m
    n = (3, 3, 9)[q]
    m.tube((0, 1.5, 0), (0.01, 1.5, 1.22), 0.075, "matte", 0x7d6446, sides=n, r2=0.06, caps=q == 2)
    if q:
        m.tube((0, 0.02, 0), (-0.01, 0, 1.12), 0.055, "matte", 0x846a4a, sides=n, r2=0.05, caps=q == 2)
    for i, z in enumerate((0.38, 0.72, 1.05) if q else (0.45, 1.0)):
        k = 5 if q == 2 else 1
        pts = [(0.07 if q else 0, -1.56 + 3.12 * j / k, z + (0.03 * bump((j, i, 0), 0.8) if 0 < j < k else (0.02, -0.02)[(i + j) % 2] * 0)) for j in range(k + 1)]
        if q == 2:
            m.sweep(pts, [0.045 * (1 + 0.2 * bump((j, i, 4), 0.8)) for j in range(k + 1)], "matte", shade(0x8a7050, 0.92 + 0.08 * i), sides=7)
        else:
            strip(m, pts[0], pts[-1], 0.1, "matte", shade(0x8a7050, 0.98 + 0.08 * i), out=(1, 0, 0.5))
    if q == 2:
        for y in (0, 1.5):
            for z in (0.38, 0.72, 1.05):
                m.tube((0.0, y, z), (0.125, y, z), 0.012, "metal", 0x6a5a4a, sides=5)
    return m


finish("yard_fence", build, near=32, far=16, dust=0.4, foot=0.35, patch=0.2, size=0.3)
