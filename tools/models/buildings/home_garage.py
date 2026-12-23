"""Garage door of ribbed panels in a frame, with a strip of windows and a lamp over it. Stands against the wall at x = 0."""
from home_parts import *

W, H = 2.75, 2.24


def door(lod):
    m = Kit()
    w = W / 2
    b = 0.012 if lod == 0 else 0
    for s in (1, -1):
        bar(m, (0, min(s * w, s * (w + 0.14)), -0.3), (0.13, max(s * w, s * (w + 0.14)), H + 0.14), "matte", CREAM, b, "bu")
    bar(m, (0, -w - 0.18, H), (0.16, w + 0.18, H + 0.17), "matte", CREAM, b, "b")
    n = 5
    for i in range(n):
        z0, z1 = 0.02 + (H - 0.02) * i / n, 0.02 + (H - 0.02) * (i + 1) / n - 0.02
        c = shade(0xededed, 0.96 + 0.02 * (i % 2))
        bar(m, (0.0, -w, z0), (0.07, w, z1), "body", shade(c, 1 if lod == 0 or i % 2 else 0.88), 0.012 if lod == 0 else 0, "bulrt")
        for j in range(4):
            y0, y1 = -w + 0.1 + j * (W - 0.1) / 4, -w + (j + 1) * (W - 0.1) / 4
            if i == 3:
                slab(m, (0.07, y0, z0 + 0.07), (0.078, y1, z1 - 0.07), "glass", 0x222c30, "bulrt")
                if lod == 0:
                    m.box((0.08, (y0 + y1) / 2, (z0 + z1) / 2), (0.02, 0.025, z1 - z0 - 0.12), "body", 0xf4f4f4)
            elif lod == 0:
                m.box((0.07, (y0 + y1) / 2, (z0 + z1) / 2), (0.03, y1 - y0, z1 - z0 - 0.14), "body", 0xffffff, bevel=0.012, steps=1)
    if lod == 0:
        m.box((0.1, 0, 0.58), (0.05, 0.2, 0.03), "metal", STEEL, bevel=0.008, steps=1)
        m.box((0.1, 0, H + 0.42), (0.2, 0.3, 0.05), "matte", IRON, bevel=0.01, steps=1)
        m.box((0.1, 0, H + 0.37), (0.13, 0.22, 0.06), "lamp", 0xffe2b0, bevel=0.01, steps=1)
    elif lod == 1:
        slab(m, (0, -0.13, H + 0.33), (0.19, 0.13, H + 0.43), "lamp", 0xffe2b0)
    slab(m, (0, -w - 0.2, -0.5), (1.35, w + 0.2, 0.03), "concrete", 0x9d9180, "bu")
    return weather(m.occlude(0.5, 0.7), 0.5, 0.5, 0.06)


far = Kit()
w = W / 2
slab(far, (0, -w - 0.16, 0), (0.12, w + 0.16, H + 0.15), "matte", shade(CREAM, 0.85), "bu")
far.face([(0.125, -w, 0), (0.125, w, 0), (0.125, w, H), (0.125, -w, H)], "body", 0xc4c4c4)
slab(far, (0, -w - 0.2, -0.5), (1.35, w + 0.2, 0.03), "concrete", 0x94826f, "bulr")
save("buildings", "home_garage", close=door(0), near=door(1), far=far)
