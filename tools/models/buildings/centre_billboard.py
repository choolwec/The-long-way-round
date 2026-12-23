"""A large picture on a steel frame for a roof: evening on the river, in plain shapes. 10 m wide, and it looks to +x."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


W, Z0, Z1, X = 5.0, 1.7, 6.7, 0.30


def oval(y, z, a, b, n, t0=0.0, t1=math.tau):
    k = n if abs(t1 - t0 - math.tau) < 1e-6 else n + 1
    return [(y + a * math.cos(t0 + (t1 - t0) * i / n), z + b * math.sin(t0 + (t1 - t0) * i / n)) for i in range(k)]


def picture(m, fine):
    d = [0.0]

    def put(pts, col, mat="matte"):
        d[0] += 0.004
        m.face([(X + d[0], y, z) for y, z in pts], mat, col)

    # Sky in bands, sun with a halo, far hills.
    sky = (0xe8873a, 0xeb9c48, 0xefb45e, 0xf3cb7c) if fine else (0xe8903f, 0xf0bb68)
    h = (Z1 - 3.1) / len(sky)
    for i, c in enumerate(sky):
        a = Z1 - (i + 1) * h
        put([(-W, a), (W, a), (W, a + h), (-W, a + h)], c)
    k = 24 if fine else 12
    put(oval(1.5, 3.5, 1.35, 1.35, k), 0xf6d890)
    put(oval(1.5, 3.5, 1.02, 1.02, k), 0xc83a20, "lamp")
    put([(-W, 3.1), (-1.2, 3.1), (-2.2, 3.75), (-3.3, 3.95), (-4.2, 3.7), (-W, 3.85)], 0x8a4a5a)
    put([(0.2, 3.1), (W, 3.1), (W, 3.8), (4.0, 3.6), (2.7, 3.45)], 0x743c52)
    # River with the sun on it, and the near bank.
    put([(-W, Z0), (W, Z0), (W, 3.12), (-W, 3.12)], 0x3f5f86)
    for i in range(6 if fine else 3):
        z = 2.98 - i * (0.2 if fine else 0.36)
        a = 0.95 - i * 0.1
        put([(1.5 - a, z - 0.045), (1.5 + a, z - 0.045), (1.5 + a, z + 0.045), (1.5 - a, z + 0.045)], 0xf0a050)
    put([(-W, Z0), (W, Z0), (W, 1.95), (2.4, 2.05), (-0.6, 2.2), (-2.4, 2.55), (-W, 2.75)], 0x2c2430)
    # Acacia and a canoe with somebody in it.
    put([(-3.35, 2.5), (-3.05, 2.45), (-2.95, 3.6), (-2.35, 4.35), (-2.5, 4.42), (-3.1, 3.85), (-3.55, 4.4), (-3.7, 4.32), (-3.22, 3.55)], 0x2c2430)
    for y, z, a, b in ((-3.6, 4.6, 0.95, 0.28), (-2.5, 4.75, 1.05, 0.3), (-3.1, 5.05, 1.1, 0.26)):
        put(oval(y, z, a, b, 14 if fine else 7), 0x2c2430)
    put([(2.2, 2.62), (2.6, 2.42), (4.1, 2.42), (4.5, 2.64), (4.0, 2.56), (2.7, 2.56)], 0x2c2430)
    put([(3.2, 2.5), (3.5, 2.5), (3.46, 3.0), (3.26, 3.0)], 0x2c2430)
    put(oval(3.36, 3.12, 0.12, 0.13, 8 if fine else 5), 0x2c2430)
    put([(3.0, 2.2), (3.06, 2.2), (3.66, 3.2), (3.6, 3.22)], 0x2c2430)


def build(fine, picture=picture):
    m = Kit()
    b = 0.02 if fine else 0
    # Panel and frame.
    m.box((0.18, 0, (Z0 + Z1) / 2), (0.2, 2 * W + 0.1, Z1 - Z0 + 0.1), "metal", 0x8d9396)
    for z in (Z0 - 0.08, Z1 + 0.08):
        m.box((0.24, 0, z), (0.36, 2 * W + 0.4, 0.17), "metal", 0xd8dad8, bevel=b)
    for y in (-W - 0.1, W + 0.1):
        m.box((0.24, y, (Z0 + Z1) / 2), (0.36, 0.17, Z1 - Z0), "metal", 0xd8dad8, bevel=b)
    # Posts, struts and a walkway below.
    for y in (-3.8, 0, 3.8):
        m.box((-0.05, y, Z1 / 2), (0.18, 0.18, Z1), "metal", 0x6f767a)
        m.tube((-0.1, y, Z1 - 0.8), (-2.3, y, 0.1), 0.06, "metal", 0x6f767a, sides=6 if fine else 3)
        m.tube((-0.1, y, 2.2), (-1.7, y, 1.0), 0.04, "metal", 0x6f767a, sides=5 if fine else 3)
        m.box((-1.1, y, 0.08), (2.9, 0.3, 0.16), "concrete", 0x9c968c, bevel=b)
    for y0, y1 in ((-3.8, 0), (0, 3.8)):
        k = 5 if fine else 3
        m.tube((-0.1, y0, 1.8), (-0.1, y1, 6.0), 0.035, "metal", 0x6f767a, sides=k, caps=fine)
        m.tube((-0.1, y1, 1.8), (-0.1, y0, 6.0), 0.035, "metal", 0x6f767a, sides=k, caps=fine)
    if fine:
        for i in range(5):
            m.box((0.02, 0, 2.2 + i * 0.95), (0.08, 2 * W, 0.08), "metal", 0x6f767a)
    m.box((0.75, 0, 1.35), (0.75, 2 * W, 0.06), "metal", 0x868c90)
    m.occlude(reach=1.2, strength=0.5)
    picture(m, fine)
    # Lamps on arms, shining up at the picture.
    for y in (-3.75, -1.25, 1.25, 3.75):
        m.tube((0.3, y, 1.55), (1.25, y, 1.5), 0.03, "metal", DARK, sides=5 if fine else 3)
        m.box((1.25, y, 1.58), (0.28, 0.7, 0.14), "metal", DARK, turn=(0, -0.5, 0), bevel=b)
        m.box((1.2, y, 1.67), (0.2, 0.62, 0.03), "lamp", 0xffe8bc, turn=(0, -0.5, 0))
    return m


def middle(picture=picture):
    """The same frame in flat pieces; the picture lies on its front."""
    m = Kit()
    slab(m, (0.05, X - 0.005), (-W - 0.18, W + 0.18), (Z0 - 0.16, Z1 + 0.16), "metal", 0xd8dad8, "", {"k": 0x8d9396, "b": 0x8d9396})
    for y in (-3.8, 0, 3.8):
        slab(m, (-0.14, 0.04), (y - 0.1, y + 0.1), (0, Z1), "metal", 0x6f767a, "tb")
        m.tube((-0.1, y, Z1 - 0.8), (-2.3, y, 0.1), 0.08, "metal", 0x6f767a, sides=3, caps=False)
        slab(m, (-2.55, 0.35), (y - 0.15, y + 0.15), (0, 0.16), "concrete", 0x9c968c, "bfk")
    for y0, y1 in ((-3.8, 0), (0, 3.8)):
        flat(m, (0.03, y0, 1.8), (0.03, y1, 6.0), 0.08, (-1, 0, 0), "metal", 0x6f767a)
        flat(m, (0.02, y1, 1.8), (0.02, y0, 6.0), 0.08, (-1, 0, 0), "metal", 0x6f767a)
    slab(m, (0.38, 1.12), (-W, W), (1.32, 1.38), "metal", 0x868c90, "klr")
    m.occlude(reach=0.9, strength=0.35)
    picture(m, False)
    for y in (-3.75, -1.25, 1.25, 3.75):
        slab(m, (1.12, 1.38), (y - 0.35, y + 0.35), (1.38, 1.62), "metal", DARK, "bt")
        m.face([(1.12, y - 0.31, 1.6), (1.38, y - 0.31, 1.66), (1.38, y + 0.31, 1.66), (1.12, y + 0.31, 1.6)], "lamp", 0xffe8bc)
    return m


def far_frame():
    m = Kit()
    slab(m, (0.05, 0.28), (-W - 0.15, W + 0.15), (Z0 - 0.15, Z1 + 0.15), "metal", 0xb0b4b4, "b")
    for y in (-3.8, 0, 3.8):
        strip(m, (-0.05, y, 0), (-0.05, y, Z0), 0.2, "metal", 0x6f767a)
        flat(m, (0.0, y, Z1 - 0.8), (-2.3, y, 0.1), 0.18, (-1, 0, 0.4), "metal", 0x6f767a)
    slab(m, (0.4, 1.3), (-W, W), (1.4, 1.62), "metal", 0x868c90, "bklr")
    return m


if __name__ == "__main__":
    far = far_frame()
    for z0, z1, c in ((4.9, Z1, 0xe8903f), (3.1, 4.9, 0xf0bb68), (Z0, 3.12, 0x3f5f86)):
        far.face([(X, -W, z0), (X, W, z0), (X, W, z1), (X, -W, z1)], "matte", c)
    far.face([(X + 0.03, y, z) for y, z in oval(1.5, 3.5, 1.1, 1.1, 8)], "lamp", 0xc83a20)
    for p in ([(-W, Z0), (W, Z0), (W, 1.95), (-2.4, 2.5), (-W, 2.75)], [(-3.4, 2.4), (-3.0, 2.4), (-3.0, 4.6), (-3.4, 4.6)], oval(-3.1, 4.75, 1.6, 0.42, 7)):
        far.face([(X + 0.05, y, z) for y, z in p], "matte", 0x2c2430)
    save("buildings", "centre_billboard", close=build(True), near=middle(), far=far)
