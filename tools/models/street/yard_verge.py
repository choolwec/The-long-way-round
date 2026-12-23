"""Six metres of rough margin along y: a bank of long grass and weeds with a few low shrubs. The grass takes the colour of the land."""
from yard_common import *

SHRUBS = [(0.15, -2.0, 0.6, 1.0), (0.1, 1.9, 0.78, 9.0)]
BUSH = 0x567038


def ridge(y, seed=0.0):
    """Height and sideways shift of the grass."""
    end = max(0.0, 1 - (abs(y) / 3.15) ** 6)
    return end * (0.34 + 0.2 * bump((y, seed, 0), 1.1)), 0.3 * bump((y, 4, seed), 1.7)


def build(q):
    m = Kit()
    n = (2, 3, 14)[q]
    rows = []
    for i in range(n + 1):
        y = -3.2 + 6.4 * i / n + (0.4 * bump((i, 0, 0), 0.7) if 0 < i < n else 0)
        h, s = ridge(y if 0 < i < n else y * 0.97)
        if q == 0:
            h = (0.12, 0.62, 0.3)[i]
        w = 0.62 + 0.2 * bump((y, 9, 0), 0.9)
        rows.append([Vector((s + w, y, -0.12)), Vector((s + 0.1, y, h)), Vector((s - w, y, -0.12))])
    for i in range(n):
        for j in range(2):
            m.face([rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]], "leaf", shade(0x727c5a, 0.9 + 0.16 * bump((i, j, 3), 0.7)))
    for x, y, r, s in SHRUBS:
        if q == 0:
            tip = Vector((x, y, r * 1.5))
            for i in range(3):
                a, b = (i + s) / 3 * math.tau, (i + s + 1) / 3 * math.tau
                m.face([Vector((x + r * 1.4 * math.cos(a), y + r * 1.4 * math.sin(a), 0)), Vector((x + r * 1.4 * math.cos(b), y + r * 1.4 * math.sin(b), 0)), tip], "leaf", shade(BUSH, 0.95 + 0.1 * i))
            continue
        # Broad sprays of leaves that lean outwards, the inner ones upright.
        k = (0, 13, 190)[q]
        for i in range(k):
            t = (i + 0.5) / k
            g = i * 2.399963 + s
            d, u = Vector((math.cos(g), math.sin(g), 0)), Vector((-math.sin(g), math.cos(g), 0))
            if q == 1:
                o = Vector((x, y, 0)) + d * r * 0.25 * (1 - t) + Vector((0, 0, r * 0.75 * t))
                tip = Vector((x, y, 0)) + d * r * (1.25 - 0.9 * t) + Vector((0, 0, r * (0.62 + 0.85 * t)))
                w = r * 0.42
            else:
                e = Vector((d.x * math.sqrt(1 - t * t), d.y * math.sqrt(1 - t * t), t)) * r * (1 + 0.22 * bump((i, s, 0), 0.7))
                o = Vector((x, y, 0.05)) + e * 0.72
                tip = Vector((x, y, 0.05)) + e * 1.3 + Vector((0, 0, 0.1))
                w = r * 0.13
            c = shade(BUSH, 0.7 + 0.5 * t + 0.25 * bump((i, s, 7), 0.7))
            m.face([o - u * w * 0.5, (o + tip) / 2 + u * w - d * 0.02, tip, (o + tip) / 2 - u * w], "leaf", c, both=q == 2)
    # Tufts, the straw-coloured ones taller.
    n = (0, 16, 420)[q]
    for i in range(n):
        y = 3.05 * (2 * ((i * 0.618034) % 1) - 1)
        h0, s0 = ridge(y)
        u = 2 * ((i * 0.7548777) % 1) - 1
        x = s0 + 0.75 * u
        a = i * 2.399963
        d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        dry = i % 3 == 0
        h = (0.62 if dry else 0.42) * (1 + 0.5 * bump((i, 2, 0), 0.7))
        w = 0.024 if q == 2 else 0.2
        o = Vector((x, y, max(-0.08, h0 * (1 - abs(u)) - 0.06)))
        m.face([o - s * w, o + s * w, o + d * 0.25 * h + Vector((0, 0, h))], "leaf", shade(0xa0987a if dry else 0x7a845e, 0.95 + 0.25 * bump((i, 1, 1), 0.7)), both=True)
    return m


save("street", "yard_verge", close=build(2).occlude(0.4, reach=0.5, rays=16), near=build(1), far=build(0), smooth=60)
