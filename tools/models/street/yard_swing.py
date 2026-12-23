"""Pair of swings on a steel frame, one seat and one tyre, over hollows worn by feet. The frame takes the colour given by the game."""
from yard_common import *

W, TOP = 1.75, 2.35
RUBBER, CHAIN = 0x2c2c2e, 0x8f9599


def build(q):
    m = Kit()
    r = (0.055, 0.05, 0.045)[q]
    for s in (1, -1):
        for x in (1, -1):
            rod(m, (x * 1.0, s * (W + 0.12), 0), (x * 0.05, s * W, TOP), r, "body", 0xffffff, q, sides=(3, 6, 12))
            if q == 2:
                m.lathe([(0.13, 0), (0.13, 0.03), (0.07, 0.06), (0.05, 0.12)], "matte", 0x5a5d60, at=(x * 0.995, s * (W + 0.12), 0), sides=12)
        if q:
            rod(m, (-0.62, s * (W + 0.075), 0.92), (0.62, s * (W + 0.075), 0.92), r * 0.75, "body", 0xf0f0f0, q)
    rod(m, (0, -W - 0.12, TOP), (0, W + 0.12, TOP), r * 1.15, "body", 0xffffff, q, sides=(4, 6, 12), caps=True)

    def chains(y, wide, lean):
        """Chains from the beam: gives the place of their lower ends."""
        x, z = math.sin(lean) * 1.8, TOP - math.cos(lean) * 1.8
        for d in (wide, -wide):
            rod(m, (0, y + d, TOP - 0.04), (x, y + d, z), (0.02, 0.014, 0.011)[q], "metal", CHAIN, q, sides=(3, 3, 6))
            if q == 2:
                m.box((0, y + d, TOP - 0.02), (0.13, 0.035, 0.13), "metal", 0x6d7276, bevel=0.01)
                for k in range(1, 18):
                    t = k / 18
                    m.box((x * t, y + d, TOP + (z - TOP) * t), (0.034, 0.012, 0.05) if k % 2 else (0.012, 0.034, 0.05), "metal", shade(CHAIN, 0.8), turn=(0, -lean, 0))
        return x, z

    x, z = chains(0.8, 0.24, 0.16)
    if q == 2:
        # A belt seat that sags.
        rings = []
        for i in range(9):
            t = i / 8 * 2 - 1
            zz = z - 0.10 * (1 - t * t)
            rings.append([(x - 0.09, 0.8 + t * 0.25, zz - 0.012), (x + 0.09, 0.8 + t * 0.25, zz + 0.018), (x + 0.09, 0.8 + t * 0.25, zz + 0.038), (x - 0.09, 0.8 + t * 0.25, zz + 0.008)])
        m.loft(rings, "matte", RUBBER)
    else:
        m.box((x, 0.8, z - 0.05), (0.2, 0.46, 0.05), "matte", RUBBER)
    x, z = chains(-0.8, 0.3, -0.1)
    n = (5, 9, 20)[q]
    ring = [(0.21, -0.02), (0.24, -0.085), (0.33, -0.10), (0.39, -0.06), (0.4, 0.0), (0.39, 0.06), (0.33, 0.10), (0.24, 0.085), (0.21, 0.02), (0.21, -0.02)] if q == 2 else [(0.22, -0.02), (0.31, -0.10), (0.4, 0.0), (0.31, 0.10), (0.22, 0.02)]
    m.lathe(ring, "matte", RUBBER, at=(x, -0.8, z - 0.02), turn=(0, 0.1, 0), sides=n)
    if q:
        for y in (0.8, -0.8):
            disc(m, (0.05, y, 0.012), 0.85, 0.42, "dirt", 0x93754e, 14, 0.5, y)
            disc(m, (0.0, y, 0.018), 0.5, 0.26, "dirt", 0x7d623f, 12, 0.5, y + 3)
    return m


finish("yard_swing", build, near=180, far=36, dust=0.3)
