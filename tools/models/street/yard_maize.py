"""A patch of maize, 5.7 by 6 m: four rows along y, 1.43 m apart, as high as a tall person. It takes the colour of the field."""
from yard_common import *

GAP, LONG = 1.428, 6.0


def plant(m, x, y, h, seed, q):
    lean = Vector((0.08 * bump((seed, 0, 0), 0.7), 0.08 * bump((seed, 1, 0), 0.7), 0))
    base = Vector((x, y, 0))
    if q == 2:
        m.tube(base, base + lean + Vector((0, 0, h * 0.95)), 0.022, "leaf", 0x7c8468, sides=3, r2=0.01, caps=False)
    k = (0, 3, 8)[q]
    for i in range(k):
        t = 0.12 + 0.72 * (i + 0.5) / k
        a = seed * 1.9 + i * math.pi + 0.5 * bump((seed, i, 2), 0.7)
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-math.sin(a), math.cos(a), 0))
        o = base + lean * t + Vector((0, 0, h * t))
        ln = (0.62 - 0.22 * abs(t - 0.45)) * (1.3 if q == 1 else 1)
        mid = o + d * ln * 0.5 + Vector((0, 0, 0.2))
        tip = o + d * ln + Vector((0, 0, -0.04 - 0.12 * (1 - t)))
        c = shade(0x86907c, 0.78 + 0.4 * t + 0.12 * bump((seed, i, 5), 0.7))
        if q == 2:
            m.face([o - s * 0.02, mid - s * 0.045, mid + s * 0.045, o + s * 0.02], "leaf", c, both=True)
            m.face([mid - s * 0.045, tip, mid + s * 0.045], "leaf", shade(c, 1.08), both=True)
        else:
            m.face([o, mid - s * 0.13, mid + s * 0.13], "leaf", c)
            m.face([mid - s * 0.13, tip, mid + s * 0.13], "leaf", shade(c, 1.12))
    top = base + lean + Vector((0, 0, h))
    if q == 2:
        for i in range(3):
            a = seed + i * 2.1
            e = top + Vector((0.1 * math.cos(a), 0.1 * math.sin(a), 0.16))
            m.face([top - Vector((0, 0, 0.12)), e + Vector((0.015, 0, 0)), e - Vector((0.015, 0, 0.03))], "leaf", 0xc2b48c, both=True)
        a = seed * 2.3
        p = base + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), h * 0.5))
        m.tube(p, p + Vector((0.07 * math.cos(a), 0.07 * math.sin(a), 0.2)), 0.034, "leaf", 0x9a9a72, sides=4, r2=0.012)
    else:
        a = seed
        m.face([top - Vector((0, 0, h * 0.45)) + Vector((0.04 * math.cos(a), 0.04 * math.sin(a), 0)), top + Vector((0, 0, 0.12)), top - Vector((0, 0, h * 0.45)) - Vector((0.04 * math.cos(a), 0.04 * math.sin(a), 0))], "leaf", 0xb8ac88, both=True)


def build(q):
    m = Kit()
    for r in range(4):
        x = (r - 1.5) * GAP
        if q == 0:
            # A ridge of green with a ragged top.
            k = 1
            for i in range(k):
                y0, y1 = -LONG / 2 + LONG * i / k, -LONG / 2 + LONG * (i + 1) / k
                z = lambda y: 1.85 + 0.22 * bump((x, y, 0), 0.9)
                a0, a1, t0, t1 = (0.5, y0, 0.3), (0.5, y1, 0.3), (0.0, y0, z(y0)), (0.0, y1, z(y1))
                for s in (1, -1):
                    ps = [(x + s * p[0], p[1], p[2]) for p in (a0, a1, t1, t0)]
                    m.face(ps if s > 0 else ps[::-1], "leaf", 0x868a72)
            continue
        n = 14 if q == 2 else 11
        for i in range(n):
            seed = r * 31 + i * 7.3
            y = -LONG / 2 + LONG * (i + 0.5) / n + 0.1 * bump((seed, 3, 0), 0.7)
            plant(m, x + 0.1 * bump((seed, 4, 0), 0.7), y, 1.85 + 0.3 * bump((seed, 6, 0), 0.7), seed, q)
    return m


kits = [build(q).occlude(0.5, reach=0.9, rays=24) if q else build(0).paint(lambda p, n, c, k: shade(c, 0.57 + 0.3 * p.z)) for q in (2, 1, 0)]
save("street", "yard_maize", close=kits[0], near=kits[1], far=kits[2])
