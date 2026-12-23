"""Billboard, 9 m wide, with an invented picture: a mango, a slice and leaves on bands of colour. The border takes the colour given by the game."""
from yard_billboard_frame import *


def build(q):
    m = frame(q)
    w, h = W * 2, Z1 - Z0
    flat(m, [(0, 0), (w, 0), (w, h), (0, h)], 0, "matte", 0x1f7f86)
    flat(m, [(0, 0), (4.6, 0), (6.4, h), (0, h)], 1, "matte", 0xf2ddb0)
    n = (6, 16, 34)[q]
    def mango(y, z, r, n):
        ps = []
        for i in range(n):
            a = i / n * math.tau
            k = 1 + 0.16 * math.cos(a - 0.7) + 0.05 * math.cos(2 * a)
            ps.append((y + r * 1.22 * k * math.cos(a), z + r * k * math.sin(a)))
        return ps
    flat(m, mango(2.5, 1.65, 1.05, n), 2, "matte", 0xe88a24)
    if q:
        flat(m, mango(2.2, 1.95, 0.6, n), 3, "matte", 0xd8542c)
        flat(m, mango(3.0, 1.35, 0.42, n), 4, "matte", 0xf4b23a)
        # Stalk and leaves.
        flat(m, [(3.05, 2.65), (3.18, 2.6), (3.3, 3.05), (3.2, 3.08)], 3, "matte", 0x5a3f28)
        for y, z, a, r in ((3.9, 2.85, -0.15, 0.85), (2.6, 3.0, 2.9, 0.62)):
            c, s = math.cos(a), math.sin(a)
            ps = [(-1, 0), (-0.4, -0.26), (0.3, -0.24), (1, 0), (0.3, 0.24), (-0.4, 0.26)]
            flat(m, [(y + r * (u * c - v * s), z + r * (u * s + v * c)) for u, v in ps], 4, "matte", 0x4f8a34)
            flat(m, [(y + r * (u * c - v * s), z + r * (u * s + v * c)) for u, v in ((-1, -0.02), (1, -0.01), (1, 0.01), (-1, 0.02))], 5, "matte", 0xa8c86a)
        # A slice with its pale rim, and drops of juice.
        flat(m, round_(6.7, 1.3, 1.1, n, 0.62, 0.0), 2, "matte", 0xe88a24)
        flat(m, round_(6.7, 1.36, 0.98, n, 0.58, 0.0), 3, "matte", 0xffd05a)
        flat(m, round_(6.7, 1.36, 0.42, n, 0.45, 0.0), 4, "matte", 0xf6e6b8)
        for y, z, r in ((5.4, 2.6, 0.16), (7.8, 2.5, 0.2), (8.2, 2.05, 0.11), (6.2, 2.75, 0.1)):
            flat(m, round_(y, z, r, 12 if q == 2 else 6), 3, "matte", 0xffd05a)
        # Plain bars where words might be.
        for i, (a, c) in enumerate(((1.6, 0xf2ddb0), (1.1, 0xe88a24))):
            flat(m, [(6.9 - 0.2 * i, 0.42 - 0.24 * i), (6.9 - 0.2 * i + a, 0.42 - 0.24 * i), (6.9 - 0.2 * i + a, 0.55 - 0.24 * i), (6.9 - 0.2 * i, 0.55 - 0.24 * i)], 3, "matte", c)
    else:
        flat(m, round_(6.7, 1.3, 1.1, 6, 0.62), 2, "matte", 0xffc850)
    return m


if __name__ == "__main__":
    finish("yard_billboard_fruit", build, near=230, far=64, shadow=0.35, foot=0.4, dust=0.3, patch=0.03)
