"""Four metres of trodden footpath along x, laid on the slope of the land. Pieces overlap a little and take the colour of the earth."""
from yard_common import *


def build(q):
    m = Kit()
    if q < 2:
        # Rounded ends, which the next piece covers.
        a = [(-1.9, -0.64), (1.9, -0.64), (2.5, -0.3), (2.5, 0.3), (1.9, 0.64), (-1.9, 0.64), (-2.5, 0.3), (-2.5, -0.3)]
        if q == 0:
            a = [(-1.8, -0.62), (1.8, -0.62), (2.6, 0), (1.8, 0.62), (-1.8, 0.62), (-2.6, 0)]
        m.face([(x, y, 0.05) for x, y in a], "leaf", 0x808080)
    else:
        rows = []
        for i in range(17):
            t = i / 8 - 1
            x = t * 2.7
            k = min(1.0, (1.02 - abs(t)) / 0.34) ** 0.6
            mid = 0.12 * math.sin(t * 2.3) * (1 - t * t)
            w = (0.46 + 0.12 * bump((x, 0, 1), 0.9)) * k
            e = (0.2 + 0.2 * bump((x, 5, 0), 0.45)) * k
            rows.append([Vector((x, mid + y, z - 0.03 * (abs(t) > 0.8))) for y, z in zip((-w - e, -w * 0.5, w * 0.5, w + e), (-0.04, 0.05, 0.05, -0.04))])
        for a, b in zip(rows, rows[1:]):
            for j in range(3):
                m.face([a[j], b[j], b[j + 1], a[j + 1]], "leaf", 0x808080)
    m.paint(lambda p, nn, c, k: shade(0x868686, 1.0 - 0.3 * max(0.0, abs(p.y) - 0.3) + 0.12 * bump(p, 0.8)))
    if q == 2:
        # Pebbles and tufts along the sides.
        for i in range(34):
            s = 1 if i % 2 else -1
            x = 2.2 * (2 * ((i * 0.618034) % 1) - 1)
            y = s * (0.52 + 0.25 * bump((i, 3, 0), 0.7))
            if i % 3 == 0:
                m.box((x, y, 0.03), (0.09, 0.07, 0.06), "matte", 0x9a8c78, turn=(0.3, 0.2, i))
            else:
                for e in range(4):
                    a = i + e * 1.7
                    d, u = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
                    o = Vector((x, y + s * 0.12, -0.02))
                    m.face([o - u * 0.02, o + u * 0.02, o + d * 0.09 + Vector((0, 0, 0.2 + 0.08 * bump((i, e, 0), 0.7)))], "matte", (0x7f8a3e, 0xa79a58)[i % 2], both=True)
    return m


save("street", "yard_path", close=build(2), near=build(1), far=build(0), smooth=80)
