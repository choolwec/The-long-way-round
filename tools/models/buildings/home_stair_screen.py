"""One floor of the front of a stair tower: a panel of pierced blocks in a frame, 2.2 m along y and 3 m high, to be repeated upwards.
The wall is at x = 0. A second file has the way in: glass doors under a small canopy."""
from home_parts import *

W, H = 2.2, 3.0


def screen(lod):
    m = Kit()
    w = W / 2
    b = 0.012 if lod == 0 else 0
    m.face([(0.02, -w, 0.3), (0.02, w, 0.3), (0.02, w, H - 0.2), (0.02, -w, H - 0.2)], "matte", 0x5e564a)
    for s in (1, -1):
        bar(m, (0, min(s * w, s * (w + 0.12)), 0.2), (0.16, max(s * w, s * (w + 0.12)), H - 0.1), "body", 0xf2f2f2, b, "b")
    bar(m, (0, -w - 0.12, H - 0.22), (0.18, w + 0.12, H - 0.06), "body", 0xf2f2f2, b, "b")
    bar(m, (0, -w - 0.12, 0.16), (0.18, w + 0.12, 0.32), "body", 0xf2f2f2, b, "b")
    ny, nz = (8, 9) if lod == 0 else (4, 4)
    z0, z1 = 0.32, H - 0.22
    sy, sz = W / ny, (z1 - z0) / nz
    if lod:
        ny, nz, sy, sz = 4, 4, W / 4, (z1 - z0) / 4
    c = 0xd8cdb6
    t = 0.022 if lod == 0 else 0.07
    for i in range(1, ny):
        y = -w + sy * i
        if lod:
            plate(m, 0.09, y - t, y + t, z0, z1, "matte", c)
            continue
        slab(m, (0.02, y - t, z0), (0.11, y + t, z1), "matte", c, "but" if lod == 0 else "but")
    for j in range(1, nz):
        z = z0 + sz * j
        if lod:
            plate(m, 0.1, -w, w, z - t, z + t, "matte", c)
            continue
        slab(m, (0.02, -w, z - t), (0.11, w, z + t), "matte", c, "blr")
    if lod == 0:
        # A petal cast into each block.
        for i in range(ny):
            for j in range(nz):
                m.box((0.07, -w + sy * (i + 0.5), z0 + sz * (j + 0.5)), (0.05, 0.03, 0.34), "matte", shade(c, 0.94), turn=((0.79 if (i + j) % 2 else -0.79), 0, 0))
    m.occlude(0.45, 0.35, ground=False)
    return m


def way_in(lod):
    m = Kit()
    w = 0.95
    b = 0.012 if lod == 0 else 0
    m.face([(0.015, -w, 0), (0.015, w, 0), (0.015, w, 2.35), (0.015, -w, 2.35)], "glass", 0x2e3a3e)
    for y in (-w, -0.04, w - 0.08):
        bar(m, (0, y, 0), (0.09, y + 0.08, 2.35), "metal", 0x5f6a70, b, "bulrt" if lod else "bu")
    for z in (0.0, 1.0, 2.1, 2.3):
        bar(m, (0, -w, z), (0.075, w, z + 0.08), "metal", 0x5f6a70, b * 0.6, "bulrt" if lod else "b")
    if lod == 0:
        for s in (1, -1):
            m.tube((0.12, s * 0.12, 0.85), (0.12, s * 0.12, 1.35), 0.014, "metal", STEEL, sides=8)
        # Letter boxes and bells.
        for i in range(6):
            m.box((0.04, 1.2, 0.85 + 0.17 * i), (0.09, 0.3, 0.15), "metal", (0x8d8f8c, 0x9a9c98)[i % 2], bevel=0.01, steps=1)
            m.box((0.088, 1.2, 0.89 + 0.17 * i), (0.004, 0.2, 0.02), "matte", 0x2c2c2c)
    else:
        slab(m, (0, 1.05, 0.78), (0.09, 1.35, 1.8), "metal", 0x8d8f8c, "b")
    # Canopy with a lamp below, and two steps.
    bar(m, (0, -1.45, 2.5), (1.25, 1.45, 2.64), "body", 0xf2f2f2, b, "b" if not b else "")
    slab(m, (0.5, -0.16, 2.44), (0.72, 0.16, 2.5), "lamp", 0xffe6b8, "t")
    bar(m, (0, -1.4, -0.5), (1.2, 1.4, 0.03), "concrete", 0xa89f90, b, "bu")
    if lod == 0:
        pot(m, (0.95, -1.12, 0.03), 0.2, 0.36, blades=30, seed=4, tall=0.6)
        pot(m, (0.95, 1.12, 0.03), 0.2, 0.36, blades=30, seed=5, tall=0.6)
    else:
        for y in (-1.12, 1.12):
            pot(m, (0.95, y, 0.03), 0.2, 0.36, sides=4, blades=4, seed=4, tall=0.8)
    m.occlude(0.5, 0.8)
    return weather(m, 0.4, 0.4, 0.05)


far = Kit()
far.face([(0.05, -1.1, 0.3), (0.05, 1.1, 0.3), (0.05, 1.1, 2.8), (0.05, -1.1, 2.8)], "matte", 0x8a8070)
for y in (-0.55, 0, 0.55):
    far.face([(0.1, y - 0.05, 0.3), (0.1, y + 0.05, 0.3), (0.1, y + 0.05, 2.8), (0.1, y - 0.05, 2.8)], "matte", 0xcdc2ab)
slab(far, (0, -1.22, 2.78), (0.18, 1.22, 2.94), "body", 0xe8e8e8, "b")
save("buildings", "home_stair_screen", close=screen(0), near=screen(1), far=far)
far = Kit()
far.face([(0.05, -0.95, 0), (0.05, 0.95, 0), (0.05, 0.95, 2.35), (0.05, -0.95, 2.35)], "glass", 0x333f44)
slab(far, (0, -1.45, 2.5), (1.25, 1.45, 2.64), "body", 0xe8e8e8, "b")
slab(far, (0, -1.4, -0.5), (1.2, 1.4, 0.03), "concrete", 0xa0968a, "bu")
for y in (-1.12, 1.12):
    far.lathe([(0.15, 0), (0.3, 0.6), (0, 1.0)], "matte", 0x5a6a3c, at=(0.95, y, 0.03), sides=4)
save("buildings", "home_entrance", close=way_in(0), near=way_in(1), far=far)
