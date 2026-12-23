"""Tall sign of a fuel station with a plain emblem and rows of lit figures, no words. Its top takes the colour given by the game."""
from yard_common import *

W, D = 2.0, 0.34
SEG = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 7: "abc", 8: "abcdefg", 9: "abcdfg"}


def digit(m, n, x, y, z, h, s):
    """A figure made of seven bars, on the side that s points to."""
    w = h * 0.5
    t = h * 0.13
    bars = {"a": (0, h, w, t), "g": (0, h / 2, w, t), "d": (0, 0, w, t), "f": (-w / 2, h * 0.75, t, h / 2), "b": (w / 2, h * 0.75, t, h / 2), "e": (-w / 2, h * 0.25, t, h / 2), "c": (w / 2, h * 0.25, t, h / 2)}
    for k in SEG[n]:
        dy, dz, a, b = bars[k]
        yy = y + s * dy
        ps = [(x, yy - s * a / 2, z + dz - b / 2), (x, yy + s * a / 2, z + dz - b / 2), (x, yy + s * a / 2, z + dz + b / 2), (x, yy - s * a / 2, z + dz + b / 2)]
        m.face(ps, "lamp", 0xffd98a)


def build(q):
    m = Kit()
    for y in (-0.8, 0.8):
        slab(m, (0, y, 1.1), (0.2, 0.2, 2.2), "metal", 0xb9bcbe, q, 0.02)
    slab(m, (0, 0, 3.35), (D, W, 2.3), "matte", 0x2b2f34, q, 0.04)
    slab(m, (0, 0, 5.4), (D + 0.06, W + 0.08, 1.8), "body", 0xffffff, q, 0.08)
    slab(m, (0, 0, 6.42), (D, W, 0.16), "matte", 0xeeece4, q, 0.03)
    if q:
        slab(m, (0, 0, 0.12), (0.7, 2.3, 0.24), "concrete", CONCRETE, q, 0.03)
    for s in (1, -1):
        x = s * (D / 2 + 0.006)
        # The emblem: a drop within a ring.
        n = (6, 14, 32)[q]
        cx = s * (D / 2 + 0.036)
        turn = (0, s * math.pi / 2, 0)
        m.lathe([(0.62, 0), (0.0, 0.0)], "lamp", 0xf6efe0, at=(cx, 0, 5.4), turn=turn, sides=n)
        if q:
            drop = [(0, 0.46)] + [(-s * 0.27 * math.cos(a), -0.12 + 0.27 * math.sin(a)) for a in [math.pi * (0.12 - 1.24 * i / 10) for i in range(11)]]
            ps = [(cx + s * 0.006, y, 5.4 + z) for y, z in drop]
            f = ps if s < 0 else ps
            part = Kit().face(f, "body", 0xffffff)
            part.bm.normal_update()
            if next(iter(part.bm.faces)).normal.x * s < 0:
                part = Kit().face(f[::-1], "body", 0xffffff)
            m.join(part)
            rows = [(0xd23a2c, (2, 7, 4)), (0x2f8a4a, (3, 1, 0)), (0xe2a92e, (2, 9, 5))]
            for i, (c, ds) in enumerate(rows):
                z = 4.02 - i * 0.68
                m.box((x, 0, z), (0.02, W - 0.24, 0.56), "matte", 0x15171a)
                m.box((x + s * 0.012, -s * 0.72, z), (0.02, 0.24, 0.4), "matte", c, bevel=0.01 if q == 2 else 0)
                if q == 2:
                    for k, d in enumerate(ds):
                        digit(m, d, x + s * 0.0125, s * (-0.3 + k * 0.38), z - 0.17, 0.34, s)
                else:
                    for k, d in enumerate(ds):
                        y = s * (-0.3 + k * 0.38)
                        p = [(x + s * 0.0125, y - s * 0.1, z - 0.18), (x + s * 0.0125, y + s * 0.1, z - 0.18), (x + s * 0.0125, y + s * 0.1, z + 0.18), (x + s * 0.0125, y - s * 0.1, z + 0.18)]
                        digit(m, d, x + s * 0.0125, y, z - 0.17, 0.34, s)
        else:
            p = [(x, -s * 0.4, 2.5), (x, s * 0.8, 2.5), (x, s * 0.8, 4.2), (x, -s * 0.4, 4.2)]
            m.face(p, "lamp", 0x7d6a48)
    return m


finish("yard_price_sign", build, near=215, far=52, shadow=0.4, dust=0.3)
