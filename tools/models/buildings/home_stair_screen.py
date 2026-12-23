"""One floor of the front of a stair tower: a panel of pierced blocks in a frame, 2.2 m along y and 3 m high, to be repeated upwards.
The wall is at x = 0. A second file has the way in: glass doors under a small canopy."""
from home_parts import *

W, H = 2.2, 3.0


def screen():
    m = Kit()
    w = W / 2
    b = 0.012
    m.face([(0.02, -w, 0.3), (0.02, w, 0.3), (0.02, w, H - 0.2), (0.02, -w, H - 0.2)], "matte", 0x5e564a)
    for s in (1, -1):
        bar(m, (0, min(s * w, s * (w + 0.12)), 0.2), (0.16, max(s * w, s * (w + 0.12)), H - 0.1), "body", 0xf2f2f2, b, "b")
    bar(m, (0, -w - 0.12, H - 0.22), (0.18, w + 0.12, H - 0.06), "body", 0xf2f2f2, b, "b")
    bar(m, (0, -w - 0.12, 0.16), (0.18, w + 0.12, 0.32), "body", 0xf2f2f2, b, "b")
    ny, nz = (8, 9)
    z0, z1 = 0.32, H - 0.22
    sy, sz = W / ny, (z1 - z0) / nz
    c = 0xd8cdb6
    t = 0.022
    for i in range(1, ny):
        y = -w + sy * i
        slab(m, (0.02, y - t, z0), (0.11, y + t, z1), "matte", c, "but")
    for j in range(1, nz):
        z = z0 + sz * j
        slab(m, (0.02, -w, z - t), (0.11, w, z + t), "matte", c, "blr")
    # A petal cast into each block.
    for i in range(ny):
        for j in range(nz):
            m.box((0.07, -w + sy * (i + 0.5), z0 + sz * (j + 0.5)), (0.05, 0.03, 0.34), "matte", shade(c, 0.94), turn=((0.79 if (i + j) % 2 else -0.79), 0, 0))
    m.occlude(0.45, 0.35, ground=False)
    return m


def way_in():
    m = Kit()
    w = 0.95
    b = 0.012
    m.face([(0.015, -w, 0), (0.015, w, 0), (0.015, w, 2.35), (0.015, -w, 2.35)], "glass", 0x2e3a3e)
    for y in (-w, -0.04, w - 0.08):
        bar(m, (0, y, 0), (0.09, y + 0.08, 2.35), "metal", 0x5f6a70, b, "bu")
    for z in (0.0, 1.0, 2.1, 2.3):
        bar(m, (0, -w, z), (0.075, w, z + 0.08), "metal", 0x5f6a70, b * 0.6, "b")
    for s in (1, -1):
        m.tube((0.12, s * 0.12, 0.85), (0.12, s * 0.12, 1.35), 0.014, "metal", STEEL, sides=8)
    # Letter boxes and bells.
    for i in range(6):
        m.box((0.04, 1.2, 0.85 + 0.17 * i), (0.09, 0.3, 0.15), "metal", (0x8d8f8c, 0x9a9c98)[i % 2], bevel=0.01, steps=1)
        m.box((0.088, 1.2, 0.89 + 0.17 * i), (0.004, 0.2, 0.02), "matte", 0x2c2c2c)
    # Canopy with a lamp below, and two steps.
    bar(m, (0, -1.45, 2.5), (1.25, 1.45, 2.64), "body", 0xf2f2f2, b, "")
    slab(m, (0.5, -0.16, 2.44), (0.72, 0.16, 2.5), "lamp", 0xffe6b8, "t")
    bar(m, (0, -1.4, -0.5), (1.2, 1.4, 0.03), "concrete", 0xa89f90, b, "bu")
    pot(m, (0.95, -1.12, 0.03), 0.2, 0.36, blades=30, seed=4, tall=0.6)
    pot(m, (0.95, 1.12, 0.03), 0.2, 0.36, blades=30, seed=5, tall=0.6)
    m.occlude(0.5, 0.8)
    return weather(m, 0.4, 0.4, 0.05)


def near_screen():
    m = Kit()
    w = W / 2
    plate(m, 0.03, -w, w, 0.3, H - 0.2, "matte", 0x5e564a)
    for s in (1, -1):
        slab(m, (0, min(s * w, s * (w + 0.12)), 0.2), (0.16, max(s * w, s * (w + 0.12)), H - 0.1), "body", 0xf2f2f2, "but")
    plate(m, 0.18, -w - 0.12, w + 0.12, H - 0.22, H - 0.06, "body", 0xf2f2f2)
    plate(m, 0.18, -w - 0.12, w + 0.12, 0.16, 0.32, "body", 0xf2f2f2)
    for y in (-0.55, 0, 0.55):
        plate(m, 0.09, y - 0.07, y + 0.07, 0.32, H - 0.22, "matte", 0xd8cdb6)
    for z in (1.13, 1.95):
        plate(m, 0.1, -w, w, z - 0.07, z + 0.07, "matte", 0xd8cdb6)
    return m.occlude(0.35, 0.35, ground=False)


def far_screen():
    m = plate(Kit(), 0.05, -1.1, 1.1, 0.3, 2.8, "matte", 0x8a8070)
    for y in (-0.55, 0, 0.55):
        plate(m, 0.1, y - 0.05, y + 0.05, 0.3, 2.8, "matte", 0xcdc2ab)
    return slab(m, (0, -1.22, 2.78), (0.18, 1.22, 2.94), "body", 0xe8e8e8, "bulr")


def near_way_in():
    m = Kit()
    w = 0.95
    plate(m, 0.02, -w, w, 0, 2.35, "glass", 0x2e3a3e)
    for y in (-w, -0.04, w - 0.08):
        plate(m, 0.09, y, y + 0.08, 0, 2.35, "metal", 0x5f6a70)
    for z in (1.0, 2.1):
        plate(m, 0.08, -w, w, z, z + 0.08, "metal", 0x5f6a70)
    plate(m, 0.09, 1.05, 1.35, 0.78, 1.8, "metal", 0x8d8f8c)
    slab(m, (0, -1.45, 2.5), (1.25, 1.45, 2.64), "body", 0xf2f2f2, "b")
    m.face([(0.5, 0.2, 2.48), (0.75, 0.2, 2.48), (0.75, -0.2, 2.48), (0.5, -0.2, 2.48)], "lamp", 0xffe6b8)
    slab(m, (0, -1.4, -0.5), (1.2, 1.4, 0.03), "concrete", 0xa89f90, "bu")
    for y in (-1.12, 1.12):
        m.lathe([(0.15, 0), (0.2, 0.36)], "matte", TERRACOTTA, at=(0.95, y, 0.03), sides=3)
        m.lathe([(0.3, 0.42), (0, 1.05)], "matte", LEAFY, at=(0.95, y, 0.03), sides=5)
    return weather(m.occlude(0.5, 0.8), 0.4, 0.4, 0.05)


def far_way_in():
    m = plate(Kit(), 0.05, -0.95, 0.95, 0, 2.35, "glass", 0x333f44)
    slab(m, (0, -1.45, 2.5), (1.25, 1.45, 2.64), "body", 0xe8e8e8, "b")
    slab(m, (0, -1.4, -0.5), (1.2, 1.4, 0.03), "concrete", 0xa0968a, "bulr")
    for y in (-1.12, 1.12):
        m.lathe([(0.25, 0), (0, 1.0)], "matte", 0x5a6a3c, at=(0.95, y, 0.03), sides=4)
    return m


save("buildings", "home_stair_screen", close=screen(), near=near_screen(), far=far_screen())
save("buildings", "home_entrance", close=way_in(), near=near_way_in(), far=far_way_in())
