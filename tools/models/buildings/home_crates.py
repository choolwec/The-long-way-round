"""Wooden crates of fruit and vegetables on a stand, with a sack and a basket. The wall is behind, at x = 0; 1.9 m along y."""
from home_parts import *

WOOD = (0xa8835a, 0x98744c, 0xb48f64)


def crate(m, at, size, tilt, lod, seed):
    x, y, z = at
    a, b, h = size
    k = Kit()
    r = random.Random(seed)
    if lod == 0:
        for i in range(3):
            zz = 0.05 + i * (h - 0.06) / 2.4
            for s in (1, -1):
                k.box((s * a / 2, 0, zz), (0.014, b, 0.07), "matte", WOOD[r.randrange(3)])
                k.box((0, s * b / 2, zz), (a, 0.014, 0.07), "matte", WOOD[r.randrange(3)])
        for sx in (1, -1):
            for sy in (1, -1):
                k.box((sx * (a / 2 - 0.02), sy * (b / 2 - 0.02), h / 2), (0.035, 0.035, h), "matte", WOOD[1])
        k.box((0, 0, h * 0.62), (a - 0.02, b - 0.02, 0.02), "matte", 0x5a4530)
    else:
        slab(k, (-a / 2, -b / 2, 0), (a / 2, b / 2, h), "matte", WOOD[seed % 3], "tu")
        k.face([(-a / 2, -b / 2, h * 0.8), (a / 2, -b / 2, h * 0.8), (a / 2, b / 2, h * 0.8), (-a / 2, b / 2, h * 0.8)], "matte", 0x6a5238)
    return k


def fruit(k, size, h, cols, rad, lod, seed, tall=1.0):
    r = random.Random(seed)
    a, b = size
    if lod == 0:
        nx, ny = max(1, int((a - 0.04) / (rad * 1.95))), max(1, int((b - 0.04) / (rad * 1.95)))
        for i in range(nx):
            for j in range(ny):
                p = ((i - (nx - 1) / 2) * rad * 1.95 + r.uniform(-0.01, 0.01), (j - (ny - 1) / 2) * rad * 1.95 + r.uniform(-0.01, 0.01), h * 0.72 + rad * 0.7 + r.uniform(0, 0.05))
                c = shade(cols[r.randrange(len(cols))], r.uniform(0.85, 1.12))
                k.lathe([(rad * 0.7, -rad * 0.6 * tall), (rad, 0), (rad * 0.68, rad * 0.68 * tall), (0, rad * 0.95 * tall)], "matte", c, at=p, turn=(r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), r.uniform(0, 3)), sides=6)
    else:
        # A heap with a point, in patches of its colours.
        n, w = 2, 3
        z = h * 0.86
        pt = lambda i, j: (-a / 2 + a * i / n + (0.0), -b / 2 + b * j / w, z + (0.09 + 0.03 * ((i * 2 + j) % 3) if 0 < i < n and 0 < j < w else 0.0))
        for i in range(n):
            for j in range(w):
                k.face([pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)], "matte", shade(cols[(i + j) % len(cols)], r.uniform(0.85, 1.1)))
    return k


GOODS = [((0xc8402c, 0xd8553a, 0xb83426), 0.042, 1.0), ((0xe0a040, 0xd88a34, 0xc9b04a), 0.058, 1.25), ((0x6f9a48, 0x5c8a3c, 0x86ab58), 0.085, 0.8), ((0xb5905e, 0xa88252, 0xc09c6c), 0.05, 1.2), ((0x6a3a68, 0x5a305a), 0.05, 1.5), ((0xe2c648, 0xd2b83c), 0.055, 1.6)]


def stand(lod):
    m = Kit()
    # Two rows, the back one higher.
    for row, (x, z) in enumerate(((0.72, 0.28), (0.3, 0.62))):
        for i in range(3):
            y = (i - 1) * 0.62
            c, rad, tall = GOODS[row * 3 + i]
            k = crate(m, (0, 0, 0), (0.42, 0.56, 0.2), 0, lod, row * 3 + i)
            fruit(k, (0.4, 0.54), 0.2, c, rad, lod, row * 5 + i, tall)
            m.join(k, at=(x, y, z), turn=(0, 0.2, 0.03 * (i - 1)))
        if lod == 0:
            for y in (-0.88, 0.88, 0):
                m.box((x, y, z / 2 - 0.02), (0.34, 0.05, z), "matte", 0x77583a)
            m.box((x, 0, z - 0.02), (0.44, 1.86, 0.03), "matte", 0x8a6a48, turn=(0, 0.2, 0))
        else:
            slab(m, (x - 0.18, -0.9, 0), (x + 0.18, 0.9, z), "matte", 0x5f482f, "ub")
    # A sack of maize meal, its neck rolled down, and a basket.
    n = 12 if lod == 0 else 5
    m.lathe([(0.17, 0), (0.22, 0.12), (0.2, 0.42), (0.17, 0.5), (0.2, 0.55), (0.18, 0.56), (0.12, 0.5), (0, 0.48)] if lod == 0 else [(0.18, 0), (0.21, 0.4), (0.17, 0.54), (0, 0.5)], "matte", 0xd9cba8, at=(0.42, 1.2, 0), sides=n)
    m.lathe([(0.15, 0), (0.22, 0.2), (0.235, 0.21), (0.2, 0.2), (0.12, 0.15), (0, 0.16)] if lod == 0 else [(0.15, 0), (0.23, 0.21), (0, 0.19)], "matte", 0xb08a54, at=(0.95, 1.16, 0), sides=n)
    if lod == 0:
        leaves(m, (0.95, 1.16, 0.16), (0.2, 0.2, 0.1), 26, 5, cols=(0x4d7a35, 0x5f8f3f), long=0.2, wide=0.09)
    m.occlude(0.6, 0.6)
    return weather(m, 0.4, 0.3, 0.05)


far = Kit()
for (x, z, cols) in ((0.72, 0.42, (0xb04a34, 0xb88a44, 0x6f8f4c)), (0.3, 0.78, (0x9a7c54, 0x5a3c58, 0xbfa848))):
    slab(far, (x - 0.21, -0.93, 0), (x + 0.21, 0.93, z), "matte", 0x7a5c3c, "ubt")
    for i in range(3):
        y = (i - 1) * 0.62
        far.face([(x - 0.21, y - 0.31, z + 0.05), (x + 0.21, y - 0.31, z), (x + 0.21, y + 0.31, z), (x - 0.21, y + 0.31, z + 0.05)], "matte", cols[i])
slab(far, (0.25, 1.02, 0), (0.6, 1.38, 0.52), "matte", 0xc4b592, "ub")
save("buildings", "home_crates", close=stand(0), near=stand(1), far=far)
