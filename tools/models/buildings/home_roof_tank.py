"""Two black water tanks on a steel table, for the top of a stair tower. 2.9 m along y, 1.35 m deep."""
from home_parts import *

R, HT, Z = 0.62, 1.35, 0.55


def tanks():
    m = Kit()
    b = 0.012
    for x in (-0.55, 0.55):
        for y in (-1.3, 0, 1.3):
            m.box((x, y, Z / 2), (0.07, 0.07, Z), "metal", 0x7f8486)
            m.box((x, y, 0.01), (0.18, 0.18, 0.02), "metal", 0x7f8486)
        slab(m, (x - 0.03, -1.4, Z - 0.04), (x + 0.03, 1.4, Z + 0.04), "metal", 0x74797b, "")
    for i in range(9):
        k = 9
        m.box((0, -1.35 + 2.7 * (i + 0.5) / k, Z + 0.06), (1.3, 2.7 / k - 0.05, 0.04), "matte", shade(0x8b7355, 0.9 + 0.06 * (i % 3)))
    for s, col, seed in ((1, 0x3a3c3f, 1), (-1, 0x44474a, 2)):
        z = Z + 0.08
        prof = [(R - 0.03, 0), (R, 0.03)]
        for i in range(4):
            q = 0.12 + i * 0.23
            prof += [(R, q), (R + 0.028, q + 0.04), (R + 0.028, q + 0.09), (R, q + 0.13)]
        prof += [(R, 1.04), (R - 0.05, 1.1), (0.28, HT - 0.09), (0.24, HT - 0.09), (0.24, HT - 0.02), (0, HT)]
        m.lathe(prof, "matte", col, at=(0, s * 0.7, z), sides=20)
    m.sweep([(0.62, 0.7, Z + 0.2), (0.76, 0.7, Z + 0.2), (0.78, 0.6, Z + 0.2), (0.78, -0.6, Z + 0.2), (0.76, -0.7, Z + 0.2), (0.62, -0.7, Z + 0.2)], 0.025, "matte", 0xdcdcd6, sides=6)
    m.tube((0.78, 0, Z + 0.2), (0.78, 0, 0), 0.025, "matte", 0xdcdcd6, sides=6)
    for s in (1, -1):
        m.sweep([(0, s * 1.3, Z + 1.05), (0, s * 1.42, Z + 1.05), (0, s * 1.44, Z + 0.95), (0, s * 1.44, 0.05)], 0.018, "matte", 0xdcdcd6, sides=5)
    m.occlude(0.5, 0.8)
    return m.paint(lambda p, n, c, k: mix(c, 0xb09a80, 0.3 * n3(p, 1.5) * max(0, n.z)) if k == "matte" else c)


def plain(near):
    m = Kit()
    for s in (1, -1):
        if near:
            m.lathe([(R + 0.02, 0), (R + 0.03, 1.08), (0, HT + 0.04)], "matte", 0x3f4144, at=(0, s * 0.7, Z + 0.06), sides=7)
        else:
            barrel(m, [(R + 0.02, 0), (R - 0.04, 1.25)], "matte", 0x3f4144, (0, s * 0.7, Z + 0.06), 5, 0x55575a)
        for y in (-1.25, 1.25):
            plate(m, s * 0.55, y - 0.06, y + 0.06, 0, Z, "metal", 0x7f8486, both=near)
    slab(m, (-0.65, -1.4, Z - 0.05), (0.65, 1.4, Z + 0.06), "matte", 0x7a6950, "" if near else "utlr")
    return m.occlude(0.5, 0.8) if near else m


save("buildings", "home_roof_tank", close=tanks(), near=plain(True), far=plain(False))
