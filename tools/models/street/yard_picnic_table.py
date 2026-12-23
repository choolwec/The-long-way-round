"""Picnic table with benches on both sides, all of planks. It is long along y."""
from yard_common import *

W = 0x886b4c


def simple():
    m = Kit()
    flat = lambda x, a, z, c: m.face([(x - a, -0.95, z), (x + a, -0.95, z), (x + a, 0.95, z), (x - a, 0.95, z)], "matte", c)
    flat(0, 0.39, 0.77, W)
    for s in (1, -1):
        flat(s * 0.68, 0.14, 0.47, shade(W, 0.95))
        strip(m, (-0.75, s * 0.68, 0.4), (0.75, s * 0.68, 0.4), 0.1, "matte", shade(W, 0.75), out=(0, 1, 0))
        strip(m, (0, s * 0.68, 0), (0, s * 0.68, 0.75), 0.6, "matte", shade(W, 0.75), out=(0, 1, 0))
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    ln = 1.9
    tone = lambda i: shade(W, 0.88 + 0.16 * ((i * 5) % 4) / 3)
    n = 5 if q == 2 else 3 if q else 1
    for i in range(n):
        slab(m, (((i + 0.5) / n - 0.5) * 0.78, 0, 0.75), (0.78 / n * (0.9 if q else 1), ln, 0.045), "matte", tone(i), q, 0.008)
    for s in (1, -1):
        k = 2 if q else 1
        for i in range(k):
            slab(m, (s * (0.68 + (i - (k - 1) / 2) * 0.145), 0, 0.45), (0.28 / k * 0.92, ln, 0.042), "matte", tone(i + 6 + s), q, 0.008)
    for y in (0.68, -0.68):
        if q:
            for s in (1, -1):
                slab(m, (s * 0.42, y, 0.365), (0.04 + 0.05, 0.045, 0.86), "matte", shade(W, 0.8), q, 0.006, turn=(0, -s * 0.5, 0))
            slab(m, (0, y * 1.07, 0.39), (1.62, 0.045, 0.1), "matte", shade(W, 0.76), q, 0.006)
            slab(m, (0, y * 1.07, 0.7), (0.76, 0.045, 0.09), "matte", shade(W, 0.76), q, 0.006)
        else:
            m.box((0, y, 0.38), (1.5, 0.05, 0.1), "matte", shade(W, 0.7))
            m.box((0, y, 0.36), (0.7, 0.05, 0.72), "matte", shade(W, 0.7))
    if q == 2:
        for y in (0.68, -0.68):
            for s in (1, -1):
                m.tube((s * 0.33, y * 1.07 + 0.026 * (1 if y > 0 else -1), 0.39), (s * 0.33, y * 1.07 + 0.034 * (1 if y > 0 else -1), 0.39), 0.018, "metal", STEEL, sides=8)
        m.tube((0, 0.68, 0.4), (0, 0.2, 0.73), 0.022, "matte", shade(W, 0.75), sides=4)
        m.tube((0, -0.68, 0.4), (0, -0.2, 0.73), 0.022, "matte", shade(W, 0.75), sides=4)
        m.box((0.12, 0.35, 0.79), (0.3, 0.22, 0.03), "matte", 0xc8452f, bevel=0.01, turn=(0, 0, 0.3))
        m.lathe([(0.03, 0.77), (0.04, 0.87), (0.034, 0.87), (0.028, 0.79), (0, 0.79)], "matte", 0xe9e4d6, at=(-0.1, -0.3, 0), sides=12)
    return m


finish("yard_picnic_table", build, near=90, foot=0.2, dust=0.35, patch=0.14, size=0.3, fade=0.12)
