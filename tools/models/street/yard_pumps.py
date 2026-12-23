"""Island of a fuel station: two pumps on a kerb, 5 m long along y. The pumps take the colour given by the game."""
from yard_common import *


def pump(q):
    m = Kit()
    slab(m, (0, 0, 0.08), (0.62, 0.98, 0.16), "matte", 0x3a3d40, q, 0.01)
    slab(m, (0, 0, 0.66), (0.54, 0.9, 1.0), "matte", 0xecebe4, q, 0.03)
    slab(m, (0, 0, 1.4), (0.42, 0.9, 0.5), "matte", 0x2c3034, q, 0.03)
    slab(m, (0, 0, 1.77), (0.62, 1.0, 0.24), "body", 0xffffff, q, 0.04)
    if q:
        for s in (1, -1):
            slab(m, (s * 0.262, 0, 0.42), (0.03, 0.8, 0.42), "body", 0xf4f4f4, q, 0.012)
            m.box((s * 0.212, 0.0, 1.46), (0.012, 0.44, 0.24), "lamp", 0x9fb8a0)
            if q == 2:
                for i in range(3):
                    m.box((s * 0.219, -0.12 + 0.12 * i, 1.46 + 0.05), (0.01, 0.09, 0.05), "matte", 0x1f2a24)
                    m.box((s * 0.219, -0.12 + 0.12 * i, 1.46 - 0.05), (0.01, 0.09, 0.05), "matte", 0x1f2a24)
            # Nozzles in their holsters, and hoses that loop down.
            for k, y in enumerate((0.33, -0.33)):
                c = (0x2f8a4a, 0x26282a)[k]
                slab(m, (s * 0.24, y, 1.3), (0.1, 0.13, 0.24), "matte", 0x17191b, q, 0.015)
                slab(m, (s * 0.31, y, 1.28), (0.07, 0.07, 0.22), "matte", c, q, 0.015, turn=(0, s * 0.35, 0))
                y1 = y + (0.12 if y > 0 else -0.12)
                pts = [(s * 0.32, y, 1.18), (s * 0.4, y1, 0.8), (s * 0.4, y1, 0.42), (s * 0.34, y1, 0.36), (s * 0.27, y1, 0.6), (s * 0.23, y1, 1.62)]
                if q == 2:
                    m.sweep(pts, 0.018, "matte", 0x1c1d1f, sides=6)
                else:
                    for a, b in zip(pts[::2], pts[2::2]):
                        m.tube(a, b, 0.024, "matte", 0x1c1d1f, sides=3, caps=False)
    return m


def simple():
    m = Kit()
    m.box((0, 0, 0.08), (1.16, 4.96, 0.16), "concrete", 0xc9c4b8)
    for y in (-1.3, 1.3):
        m.box((0, y, 0.85), (0.54, 0.9, 1.45), "matte", 0xc4c4be)
        m.box((0, y, 1.85), (0.62, 1.0, 0.3), "body", 0xffffff)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    n = (1, 4, 8)[q]
    out = []
    for i in range(n + 1):
        a = math.pi * i / n
        out.append((0.58 * math.cos(a), 1.95 + 0.55 * math.sin(a)))
    if q == 0:
        out = [(0.58, 2.48), (-0.58, 2.48)]
    ring = out + [(-x, -y) for x, y in out]
    m.loft([[(x, y, 0) for x, y in ring], [(x, y, 0.13) for x, y in ring], [(x * 0.97, y * 0.99, 0.15) for x, y in ring]] if q else [[(x, y, 0) for x, y in ring], [(x, y, 0.15) for x, y in ring]], "concrete", 0xc9c4b8)
    p = pump(q)
    for y in (-1.3, 1.3):
        m.join(p, at=(0, y, 0.14))
    if q:
        for s in (1, -1):
            # Guards of bent pipe at both ends.
            pts = [(-0.36, s * 2.3, 0.1), (-0.36, s * 2.3, 0.75), (-0.24, s * 2.3, 0.9), (0.24, s * 2.3, 0.9), (0.36, s * 2.3, 0.75), (0.36, s * 2.3, 0.1)]
            if q == 2:
                m.sweep(pts, 0.045, "matte", 0xe2b12e, sides=10)
            else:
                for a, b in zip(pts, pts[1:]):
                    m.tube(a, b, 0.05, "matte", 0xe2b12e, sides=5, caps=False)
        m.lathe([(0.16, 0.14), (0.17, 0.62), (0.15, 0.66), (0, 0.68)], "matte", 0x3a4a44, at=(0.05, 0.5, 0), sides=16 if q == 2 else 7)
        m.lathe([(0.075, 0.3), (0.075, 0.72), (0.03, 0.8), (0, 0.8)], "matte", 0xc8322b, at=(0.24, -0.5, 0), sides=12 if q == 2 else 5)
    return m


finish("yard_pumps", build, near=350, dust=0.35)
