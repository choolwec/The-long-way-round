"""Floodlight mast, 13 m high, with six lamps that shine forward and down."""
from yard_common import *

H = 12.2


def build(q):
    m = Kit()
    n = (3, 6, 14)[q]
    m.tube((0, 0, 0.1), (0, 0, H), 0.17 if q else 0.15, "metal", GALV, sides=n, r2=0.09, caps=False)
    if q:
        slab(m, (0, 0, 0.12), (0.75, 0.75, 0.24), "concrete", CONCRETE, q, 0.03)
        m.box((0.2, 0, 1.0), (0.12, 0.2, 0.5), "matte", 0x6d7a76, bevel=0.01 if q == 2 else 0)
    if q == 2:
        m.lathe([(0.3, 0.24), (0.3, 0.28), (0.18, 0.29), (0.175, 0.5)], "metal", GALV, sides=14)
        for k in range(18):
            z = 2.6 + k * 0.5
            m.tube((0, -0.3, z), (0, 0.3, z), 0.012, "metal", STEEL, sides=5)
    # Head: two cross-arms with three lamps each.
    for z in (H - 0.15, H + 0.65) if q else (H + 0.2,):
        m.box((0.1, 0, z), (0.09, 2.7, 0.09), "metal", GALV)
    m.box((0, 0, H + 0.3), (0.14, 0.14, 1.1), "metal", GALV)
    lamps = [(y, z) for z in (H - 0.15, H + 0.65) for y in (-0.95, 0, 0.95)] if q else [(0, H + 0.25)]
    for y, z in lamps:
        part = Kit()
        w, h = (0.72, 0.56) if q else (2.6, 1.3)
        d = 0.3
        # A box that narrows to the back, glass in front.
        a = [(0.0, -w / 2, -h / 2), (0.0, w / 2, -h / 2), (0.0, w / 2, h / 2), (0.0, -w / 2, h / 2)]
        b = [(-d, -w * 0.3, -h * 0.3), (-d, w * 0.3, -h * 0.3), (-d, w * 0.3, h * 0.3), (-d, -w * 0.3, h * 0.3)]
        for i in range(4):
            j = (i + 1) % 4
            part.face([a[j], a[i], b[i], b[j]], "matte", 0x5a6064)
        part.face(b[::-1], "matte", 0x4a5054)
        k = 0.88
        part.face([(0.0, y1 * k, z1 * k) for _, y1, z1 in a], "lamp", 0xfdf3da)
        for i in range(4):
            j = (i + 1) % 4
            part.face([a[i], a[j], (0.0, a[j][1] * k, a[j][2] * k), (0.0, a[i][1] * k, a[i][2] * k)], "matte", 0x3a4044)
        if q == 2:
            part.box((0.09, 0, h / 2 + 0.01), (0.2, w, 0.015), "matte", 0x5a6064, turn=(0, 0.15, 0))
            for s in (1, -1):
                part.box((-0.12, s * w / 2, 0), (0.05, 0.03, 0.12), "metal", GALV)
        m.join(part, at=(0.42, y, z + 0.02), turn=(0, 0.6, 0))
        if q:
            m.box((0.18, y, z), (0.2, 0.06, 0.06), "metal", GALV)
    return m


finish("yard_floodlight", build, near=130, far=30, shadow=0.35, dust=0.25)
