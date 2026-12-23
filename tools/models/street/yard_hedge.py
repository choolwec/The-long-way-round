"""Three metres of garden hedge along y, 1.1 m high, cut by hand and never quite straight. It takes the colour given by the game."""
from yard_common import *


def build(q):
    m = Kit()
    n = (1, 2, 12)[q]
    wide = lambda y, z: (0.42 + 0.1 * bump((y, z, 0), 0.8)) * (1.0 if z < 0.8 else 0.72)
    high = lambda y: 1.08 + 0.14 * bump((y, 8, 0), 0.9)
    zs = (-0.05, 0.55, 0.95) if q == 2 else (-0.05,)
    rows = []
    for i in range(n + 1):
        y = -1.52 + 3.04 * i / n
        k = 1.0
        ps = [Vector((wide(y, z) * k, y, z)) for z in zs] + [Vector((s * 0.3, y, high(y) + 0.05 * bump((y, s, 0), 0.4))) for s in (1, -1)] + [Vector((-wide(y + 9, z) * k, y, z)) for z in zs[::-1]]
        rows.append(ps)
    tone = lambda p: shade(0x808080, 0.62 + 0.4 * min(1.1, p.z) + 0.22 * bump(p, 0.35))
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a) - 1):
            m.face([a[j], b[j], b[j + 1], a[j + 1]], "leaf", 0x808080)
    for row, s in ((rows[0], -1), (rows[-1], 1)):
        m.face(row if s < 0 else row[::-1], "leaf", 0x808080)
    m.paint(lambda p, nn, c, k: tone(p))
    k = (0, 5, 900)[q]
    for i in range(k):
        y = 1.5 * (2 * ((i * 0.618034) % 1) - 1)
        t = (i * 0.7548777) % 1
        a = t * math.pi
        w = wide(y, 0.5)
        o = Vector((w * math.cos(a) * 1.0, y, 0.22 + (high(y) - 0.26) * min(1.0, math.sin(a) * 1.25)))
        d = Vector((math.cos(a), 0.5 * bump((i, 0, 0), 0.7), math.sin(a) * 0.9 + 0.25)).normalized()
        u = d.cross(Vector((0, 1, 0.3 * bump((i, 5, 0), 0.7)))).normalized() if q == 2 else Vector((0, 1, 0))
        ln, wd = (0.11, 0.032) if q == 2 else (0.2, 0.2)
        o -= d * ln * 0.3
        m.face([o - u * wd, o + u * wd, o + d * ln], "leaf", shade(tone(o), 1.12 + 0.3 * bump((i, 2, 0), 0.7)), both=True)
    return m


save("street", "yard_hedge", close=build(2).occlude(0.35, reach=0.4, rays=16), near=build(1), far=build(0), smooth=60)
