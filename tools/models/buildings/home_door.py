"""Front door with a frame, six panels, a security grille, a step and a lamp. Stands against the wall at x = 0, which it covers."""
from home_parts import *

W, H = 1.46, 2.24


def door(lod):
    m = Kit()
    b = 0.012 if lod == 0 else 0
    w = W / 2
    slab(m, (0, -w + 0.05, 0.06), (0.035, w - 0.05, H - 0.05), "body", 0xe8e8e8, "bulrt")
    for s in (1, -1):
        bar(m, (0, s * w - (0.09 if s > 0 else 0), 0), (0.12, s * w + (0.09 if s < 0 else 0), H), "matte", CREAM, b, "but")
    bar(m, (0, -w - 0.03, H - 0.09), (0.15, w + 0.03, H + 0.03), "matte", CREAM, b)
    # A pane over the leaf, and a side light.
    bar(m, (0, -w + 0.09, 1.86), (0.09, w - 0.09, 1.92), "matte", CREAM, b, "blrut")
    slab(m, (0, -w + 0.09, 1.92), (0.045, w - 0.09, H - 0.09), "glass", 0x2a3438, "btulr")
    bar(m, (0, -0.33, 0.06), (0.09, -0.27, 1.86), "matte", CREAM, b, "butlr")
    slab(m, (0, -w + 0.09, 0.7), (0.045, -0.33, 1.86), "glass", 0x2a3438, "btulr")
    # Panels of the leaf.
    y0, y1 = -0.27, w - 0.09
    if lod < 2:
        for i in range(2):
            for lo, hi in ((0.18, 0.62), (0.74, 1.2), (1.32, 1.76)):
                a = y0 + 0.09 + i * (y1 - y0 - 0.08) / 2
                if lod:
                    plate(m, 0.05, a, a + (y1 - y0 - 0.26) / 2, lo, hi, "body", 0xffffff)
                else:
                    bar(m, (0.03, a, lo), (0.056, a + (y1 - y0 - 0.26) / 2, hi), "body", 0xffffff, 0.01)
    # Step and mat.
    bar(m, (-0.05, -w - 0.2, -0.5), (0.62, w + 0.2, 0.06), "concrete", 0x9b8f80, 0.02 if lod == 0 else 0, "bu")
    if lod == 0:
        m.box((0.36, 0.17, 0.07), (0.38, 0.72, 0.024), "matte", 0x5e5044, bevel=0.006, steps=1)
        m.tube((0.05, -0.19, 1.0), (0.11, -0.19, 1.0), 0.014, "metal", STEEL, sides=8)
        m.tube((0.105, -0.2, 1.0), (0.105, -0.08, 1.0), 0.011, "metal", STEEL, sides=8)
        m.box((0.06, -0.19, 1.0), (0.012, 0.05, 0.17), "metal", STEEL, bevel=0.004, steps=1)
    # Security grille: a frame, uprights and a row of diamonds.
    x, g0, g1 = 0.115, y0 + 0.02, y1 - 0.02
    if lod == 0:
        for z in (0.12, 0.82, 1.18, 1.82):
            m.box((x, (g0 + g1) / 2, z), (0.02, g1 - g0, 0.028), "metal", 0x36322e)
        for i in range(6):
            y = g0 + (g1 - g0) * i / 5
            m.box((x, y, 0.97), (0.016, 0.028 if i in (0, 5) else 0.013, 1.72), "metal", 0x36322e)
        for i in range(5):
            y = g0 + (g1 - g0) * (i + 0.5) / 5
            for s in (1, -1):
                m.box((x + 0.004, y, 1.0), (0.01, 0.012, 0.39), "metal", 0x36322e, turn=(s * 0.45, 0, 0))
    elif lod == 1:
        for z in (0.82, 1.18):
            m.face([(x, g0, z - 0.02), (x, g1, z - 0.02), (x, g1, z + 0.02), (x, g0, z + 0.02)], "matte", 0x36322e)
    # Lamp beside the door.
    y = w + 0.2
    if lod == 0:
        m.box((0.02, y, 1.86), (0.04, 0.13, 0.2), "matte", IRON, bevel=0.012, steps=1)
        m.box((0.07, y, 1.99), (0.15, 0.17, 0.02), "matte", IRON, bevel=0.006, steps=1)
        m.lathe([(0, 0), (0.04, 0.01), (0.055, 0.07), (0.05, 0.15), (0, 0.16)], "lamp", 0xffdca4, at=(0.09, y, 1.82), sides=10)
    elif lod == 1:
        slab(m, (0, y - 0.07, 1.8), (0.13, y + 0.07, 1.97), "lamp", 0xffdca4, "but")
        m.face([(0, y - 0.09, 1.98), (0.16, y - 0.09, 1.98), (0.16, y + 0.09, 1.98), (0, y + 0.09, 1.98)], "matte", IRON)
    if lod < 2:
        m.occlude(0.6, 0.7)
    return weather(m, 0.55, 0.5)


def far():
    m = Kit()
    w = W / 2
    slab(m, (0, -w - 0.03, 0), (0.13, w + 0.03, H + 0.03), "matte", shade(CREAM, 0.85), "bu")
    m.face([(0.135, -w + 0.09, 0.06), (0.135, w - 0.09, 0.06), (0.135, w - 0.09, H - 0.08), (0.135, -w + 0.09, H - 0.08)], "body", 0xb0b0b0)
    return slab(m, (0, -w - 0.2, -0.5), (0.62, w + 0.29, 0.06), "concrete", 0x9b7d66, "bu")


if __name__ == "__main__":
    save("buildings", "home_door", close=door(0), near=door(1), far=far())
