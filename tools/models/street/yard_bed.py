"""Tilled soil for four rows of plants, 12 m along x and 5.7 m wide. It follows the slope of the land and runs out into it on all
sides; from afar its green stands for the plants, in the colour of the field."""
from yard_common import *

GAP, LONG, WIDE = 1.428, 12.0, 5.8


def build(q):
    m = Kit()
    n = (1, 2, 16)[q]
    # Across: a ridge under each row, a furrow between, and a skirt on each side.
    if q == 2:
        ys = [-WIDE / 2 - 1.0] + [(i - 8) * GAP / 4 for i in range(17)] + [WIDE / 2 + 1.0]
        zs = [-0.3] + [0.08 + 0.06 * math.cos((i % 4 - 2) / 2 * math.pi) for i in range(17)] + [-0.3]
    else:
        ys, zs = [-WIDE / 2 - 1.0, -WIDE / 2, WIDE / 2, WIDE / 2 + 1.0], [-0.3, 0.09, 0.09, -0.3]
    rows = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        row = []
        for j, (y, z) in enumerate(zip(ys, zs)):
            skirt = j in (0, len(ys) - 1)
            e = (0.7 if skirt else 0.25) * bump((t * 9, y, 0), 1.6) if skirt or j in (1, len(ys) - 2) else 0
            row.append(Vector((t * LONG / 2, y + e, z + (0 if skirt else 0.03 * bump((t * 6, y, 4), 0.7)))))
        rows.append(row)
    # The ends run down into the grass.
    first, last = [[Vector((p.x + d * (1.1 + 0.6 * bump((p.y, d, 2), 0.9)), p.y * 0.97, -0.3)) for p in row] for row, d in ((rows[0], -1), (rows[-1], 1))]
    rows = [first] + rows + [last]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(len(ys) - 1):
            cap, side = i in (0, len(rows) - 2), j in (0, len(ys) - 2)
            # Corners and ends are left out where no one will miss them.
            if q < 2 and cap and (side or q == 0):
                continue
            m.face([a[j], b[j], b[j + 1], a[j + 1]], "dirt" if q or side else "leaf", 0x6a4a34)
    def tone(p, nn, c, k):
        if k == "leaf":
            return 0x82836a
        c = mix(0x634632, 0x8a6446, 0.45 + 0.5 * bump(p, 1.3) + (p.z - 0.1) * 2.2)
        return mix(c, 0x9a7a50, 0.75 * max(0.0, min(1.0, (0.02 - p.z) * 4)))
    return m.paint(tone)


save("street", "yard_bed", close=build(2), near=build(1), far=build(0), smooth=70)
