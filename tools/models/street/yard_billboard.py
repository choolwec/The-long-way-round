"""Billboard, 9 m wide, with an invented picture: the sun over hills, a river and a flat-topped tree. The border takes the colour given by the game."""
from yard_billboard_frame import *


def build(q):
    m = frame(q)
    w, h = W * 2, Z1 - Z0
    sky = [0xf6c25a, 0xf3a455, 0xe98656, 0xd06a5c, 0x9a5468]
    k = 5 if q else 1
    for i in range(k):
        z0, z1 = 1.0 + (h - 1.0) * i / k, 1.0 + (h - 1.0) * (i + 1) / k
        flat(m, [(0, z0), (w, z0), (w, z1), (0, z1)], 0, "matte", sky[i] if q else 0xe98e58)
    flat(m, [(0, 0), (w, 0), (w, 1.05), (0, 1.05)], 0, "matte", 0x5a6a34)
    n = (10, 14, 30)[q]
    flat(m, round_(5.9, 1.75, 0.82, n), 1, "matte", 0xfdeaa8)
    far = [(0, 1.0), (w, 1.0), (w, 1.5), (7.6, 1.85), (6.6, 1.5), (5.4, 1.35), (4.2, 1.95), (3.2, 1.6), (1.8, 2.1), (0.6, 1.7), (0, 1.8)]
    if q:
        # Hills as strips, since one outline that bends in is hard to fill.
        for (y1, z1), (y0, z0) in zip(far[2:], far[3:]):
            flat(m, [(y0, 0.95), (y1, 0.95), (y1, z1), (y0, z0)], 2, "matte", 0x7a5a6e)
        near = [(0, 1.35), (1.4, 1.1), (2.8, 1.3), (4.4, 1.0), (6.0, 1.18), (7.4, 1.4), (w, 1.2)]
        for (y0, z0), (y1, z1) in zip(near, near[1:]):
            flat(m, [(y0, 0.0), (y1, 0.0), (y1, z1), (y0, z0)], 3, "matte", 0x4f6632)
        river = [(3.4, 0.0, 1.5), (4.2, 0.3, 1.0), (4.9, 0.55, 0.62), (5.1, 0.8, 0.36), (5.5, 1.02, 0.14)]
        for (y0, z0, a), (y1, z1, b) in zip(river, river[1:]):
            flat(m, [(y0, z0), (y0 + a, z0), (y1 + b, z1), (y1, z1)], 4, "matte", 0xf2c07a)
        dark = 0x33281f
        flat(m, [(1.75, 0.4), (1.98, 0.4), (1.94, 1.9), (1.8, 1.9)], 5, "matte", dark)
        flat(m, [(1.82, 1.3), (1.92, 1.3), (2.75, 2.2), (2.6, 2.2)], 5, "matte", dark)
        flat(m, [(1.82, 1.5), (1.92, 1.5), (1.1, 2.2), (0.95, 2.2)], 5, "matte", dark)
        for y, z, r in ((1.0, 2.25, 0.85), (2.0, 2.45, 1.0), (2.85, 2.25, 0.8)):
            flat(m, round_(y, z, r, 14 if q == 2 else 8, 0.32), 6, "matte", 0x3f4a24)
        # Birds: two strokes each.
        for y, z, r in ((4.2, 2.7, 0.3), (4.9, 2.95, 0.24), (3.7, 2.4, 0.2)):
            flat(m, [(y, z), (y + r, z + r * 0.5), (y + r * 0.2, z + r * 0.18)], 5, "matte", dark)
            flat(m, [(y, z), (y - r, z + r * 0.5), (y - r * 0.2, z + r * 0.18)], 5, "matte", dark)
    return m


if __name__ == "__main__":
    finish("yard_billboard", build, near=215, far=64, shadow=0.35, foot=0.4, dust=0.3, patch=0.03)
