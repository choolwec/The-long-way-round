"""One bay of a concrete wall of cast slabs between posts, with a pierced slab on top. 4.2 m along y, to be repeated and stretched a little."""
from home_parts import *

L, T, H = 4.2, 0.2, 1.5


def near():
    m = Kit()
    h = L / 2
    for z0, z1, c in ((-0.6, 0.37, 0xa9a08f), (0.37, 0.745, 0xb8b0a0), (0.745, 1.12, 0xafa797)):
        slab(m, (-T / 2, -h, z0), (T / 2, h, z1), "concrete", c, "ulrt" if z1 < 1 else "ulr")
    slab(m, (-0.05, -h, 1.42), (0.05, h, 1.52), "concrete", 0xbdb5a5, "lru")
    for j in range(6):
        y = -h + L * (j + 0.5) / 6
        plate(m, 0, y - 0.07, y + 0.07, 1.12, 1.42, "concrete", 0x9f9787, both=True)
    for y in (-h, 0):
        slab(m, (-0.13, y - 0.09, -0.6), (0.13, y + 0.09, 1.62), "concrete", 0xa9a192, "u")
    return weather(m.occlude(0.3, 0.6), 0.7, 0.6, 0.08)


def wall(lod):
    m = Kit()
    h = L / 2
    r = random.Random(5)
    # Two spans of 2.1 m, each of four slabs.
    for k in range(2):
        a, b = -h + k * L / 2, -h + (k + 1) * L / 2
        for i in range(3):
            z0, z1 = [(-0.6, 0.36), (0.375, 0.74), (0.755, 1.12)][i]
            c = shade(0xb4ac9c, r.uniform(0.9, 1.06))
            if lod == 0:
                m.box((0, (a + b) / 2, (z0 + z1) / 2), (T, b - a - 0.1, z1 - z0), "concrete", c, bevel=0.012, steps=1)
                if i:
                    for s in (1, -1):
                        # A raised diamond pattern cast into the slab.
                        for j in range(5):
                            m.box((s * T / 2, a + (b - a) * (j + 0.5) / 5, (z0 + z1) / 2), (0.03, 0.2, 0.2), "concrete", shade(c, 1.05), turn=(math.pi / 4, 0, 0), bevel=0.012, steps=1)
            else:
                slab(m, (-T / 2, a, z0), (T / 2, b, z1), "concrete", c, "ulrt" if i < 2 else "ulr")
        # The top slab with openings: uprights under a rail.
        for j in range(5):
            slab(m, (-0.06, a + (b - a) * j / 5, 1.42), (0.06, a + (b - a) * (j + 1) / 5, 1.52), "concrete", 0xbdb5a5, "lr")
        n = 7 if lod == 0 else 3
        for j in range(n):
            y = a + (b - a) * (j + 0.5) / n
            if lod == 0:
                m.lathe([(0.05, 0), (0.028, 0.08), (0.05, 0.15), (0.028, 0.22), (0.05, 0.31)], "concrete", 0xb7af9f, at=(0, y, 1.115), sides=6)
            else:
                slab(m, (-0.035, y - 0.05, 1.12), (0.035, y + 0.05, 1.42), "concrete", 0xb7af9f, "utlr")
        # Post.
        bar(m, (-0.13, a - 0.09, -0.6), (0.13, a + 0.09, 1.62), "concrete", 0xa9a192, 0.015 if lod == 0 else 0, "u")
    m.occlude(0.6 if lod == 0 else 0.3, 0.6)

    def fn(q, nn, c, k):
        return mix(c, 0x4e5344, max(0, n3((q.x, q.y * 1.5, 1), 1.1) - 0.5) * max(0, q.z / H) * 0.6)
    return weather(m.paint(fn), 0.7, 0.6, 0.08)


far = Kit()
slab(far, (-T / 2, -L / 2, -0.6), (T / 2, L / 2, 1.2), "concrete", 0xa59c8a, "ulr")
slab(far, (-0.05, -L / 2, 1.36), (0.05, L / 2, 1.52), "concrete", 0xb0a898, "ulr")
slab(far, (-0.13, -L / 2 - 0.09, -0.6), (0.13, -L / 2 + 0.09, 1.62), "concrete", 0xa9a192, "u")
save("buildings", "home_wall_precast", close=wall(0), near=near(), far=far)
