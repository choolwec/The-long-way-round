"""A patch of low plants, 5.7 by 6 m: four rows along y, 1.43 m apart. It takes the colour of the field."""
from yard_common import *

GAP, LONG = 1.428, 6.0


def build(q):
    m = Kit()
    for r in range(4):
        x = (r - 1.5) * GAP
        if q == 0:
            z = lambda y: 0.42 + 0.1 * bump((x, y, 0), 0.8)
            for i in range(1):
                y0, y1 = -LONG / 2, LONG / 2
                for s in (1, -1):
                    ps = [(x + s * 0.36, y0, 0.02), (x + s * 0.36, y1, 0.02), (x, y1, z(y1)), (x, y0, z(y0))]
                    m.face(ps if s > 0 else ps[::-1], "leaf", shade(0x84886e, 0.92 + 0.2 * bump((x, i, 0), 0.7)))
            continue
        n = 11 if q == 2 else 8
        if q == 1:
            thicket(m, x, LONG, 0.02, 0.34, 0.36, 3, 0x6c725a, 5.0)
        for i in range(n):
            seed = r * 17 + i * 3.1
            y = -LONG / 2 + LONG * (i + 0.5) / n + 0.06 * bump((seed, 0, 0), 0.7)
            o = Vector((x + 0.07 * bump((seed, 2, 0), 0.7), y, 0.03 if q == 2 else 0.16))
            size = (0.36 if q == 2 else 0.52) * (1 + 0.35 * bump((seed, 5, 0), 0.7))
            k = 2 if q == 1 else 13
            for j in range(k):
                # Broad leaves in a rosette, the inner ones upright.
                a = seed + j * (2.4 if q == 2 else 3.0)
                t = j / k
                d = Vector((math.cos(a), math.sin(a), 0))
                s = Vector((-math.sin(a), math.cos(a), 0))
                ln = size * (1.15 - 0.5 * t)
                rise = 0.25 + 0.75 * t
                mid = o + d * ln * 0.55 + Vector((0, 0, ln * rise + 0.06))
                tip = o + d * ln * (1.1 - 0.4 * t) + Vector((0, 0, ln * rise * 0.9 + 0.02))
                c = shade(0x868c74, 0.8 + 0.35 * t + 0.15 * bump((seed, j, 0), 0.7))
                wide = ln * (0.6 if q == 1 else 0.3)
                if q == 1:
                    m.face([o - s * wide * 0.5, o + d * ln * 0.75 - s * wide + Vector((0, 0, ln * rise * 0.8)), tip, o + d * ln * 0.75 + s * wide + Vector((0, 0, ln * rise * 0.8))][1:] + [o], "leaf", c) if j else m.face([o - s * wide * 0.6, tip, o + s * wide * 0.6], "leaf", c)
                    continue
                m.face([o, mid - s * wide, mid + s * wide], "leaf", shade(c, 0.85), both=q == 2)
                m.face([mid - s * wide, tip, mid + s * wide], "leaf", c, both=q == 2)
    return m


kits = [build(q).occlude(0.5, reach=0.5, rays=24) if q else build(0).paint(lambda p, n, c, k: shade(c, 0.66 + 0.8 * p.z)) for q in (2, 1, 0)]
save("street", "yard_crop", close=kits[0], near=kits[1], far=kits[2])
