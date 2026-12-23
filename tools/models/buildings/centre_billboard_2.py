"""A second picture on the frame of centre_billboard: a glass of mango juice before bright rays."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_billboard import *

BACK, RAY, JUICE, MANGO, BLUSH, GREEN = 0x2b7f80, 0x4a9c98, 0xe89a2c, 0xe8a63a, 0xd0603a, 0x4c7a3a


def fruit(put, y, z, s, n):
    put(oval(y, z, 1.25 * s, 0.95 * s, n), MANGO)
    put([(y + a * s, z + b * s) for a, b in ((0.15, 0.94), (-0.5, 0.86), (-1.0, 0.55), (-1.24, 0.0), (-0.85, 0.1), (-0.4, 0.45))], BLUSH)
    put([(y + a * s, z + b * s) for a, b in ((0.1, 0.9), (0.55, 0.95), (1.05, 1.35), (1.3, 1.75), (0.75, 1.65), (0.25, 1.3))], GREEN)


def picture(m, fine):
    d = [0.0]

    def put(pts, col, mat="matte"):
        d[0] += 0.004
        m.face([(X + d[0], y, z) for y, z in pts], mat, col)

    put([(-W, Z0), (W, Z0), (W, Z1), (-W, Z1)], BACK)
    # Rays from behind the glass, cut off by the frame.
    c = (1.9, 3.6)
    for i in range(12):
        a, b = i / 12 * math.tau, (i + 0.5) / 12 * math.tau

        def edge(t):
            u, v = math.cos(t), math.sin(t)
            k = min(((W if u > 0 else -W) - c[0]) / u if abs(u) > 1e-6 else 99, ((Z1 if v > 0 else Z0) - c[1]) / v if abs(v) > 1e-6 else 99)
            return (c[0] + u * k, c[1] + v * k)
        put([c, edge(a), edge(b)], RAY)
    n = 22 if fine else 11
    put(oval(*c, 1.75, 1.75, n), 0xf2d98c)
    fruit(put, -2.6, 3.7, 1.35, n)
    if fine:
        fruit(put, -0.4, 2.75, 0.72, 14)
    # Glass, juice, slice and straw.
    put([(2.35, 3.8), (2.5, 3.8), (3.15, 6.2), (2.98, 6.25)], 0xc8452f)
    put([(1.2, 2.0), (2.6, 2.0), (2.95, 5.1), (0.85, 5.1)], 0xe6efe8)
    put([(1.3, 2.12), (2.5, 2.12), (2.78, 4.6), (1.02, 4.6)], JUICE)
    put(oval(0.95, 5.05, 0.62, 0.62, n), 0xd9822a)
    put(oval(0.95, 5.05, 0.48, 0.48, n), 0xf4cf6a)
    put([(1.4, 2.6), (1.6, 2.6), (1.45, 4.3), (1.2, 4.3)], 0xf4c060)
    put([(-W, Z0), (W, Z0), (W, 2.0), (-W, 2.0)], 0xf0e6cf)


if __name__ == "__main__":
    far = far_frame()

    def put(e, pts, col):
        far.face([(X + e, y, z) for y, z in pts], "matte", col)
    put(0, [(-W, Z0), (W, Z0), (W, Z1), (-W, Z1)], 0x378888)
    put(0.02, oval(1.9, 3.6, 1.75, 1.75, 8), 0xf2d98c)
    put(0.02, oval(-2.6, 3.7, 1.7, 1.28, 8), 0xe0903a)
    put(0.03, [(-2.4, 4.9), (-1.8, 4.9), (-0.9, 6.0), (-1.8, 5.8)], GREEN)
    put(0.04, [(1.2, 2.0), (2.6, 2.0), (2.95, 5.1), (0.85, 5.1)], 0xe89a2c)
    put(0.05, [(-W, Z0), (W, Z0), (W, 2.0), (-W, 2.0)], 0xf0e6cf)
    save("buildings", "centre_billboard_2", close=build(True, picture), near=build(False, picture), far=far)
