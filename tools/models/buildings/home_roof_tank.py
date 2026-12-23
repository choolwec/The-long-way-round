"""Two black water tanks on a steel table, for the top of a stair tower. 2.9 m along y, 1.35 m deep."""
from home_parts import *

R, HT, Z = 0.62, 1.35, 0.55


def tanks(lod):
    m = Kit()
    b = 0.012 if lod == 0 else 0
    for x in (-0.55, 0.55):
        for y in (-1.3, 0, 1.3) if lod == 0 else (-1.3, 1.3):
            if lod == 0:
                m.box((x, y, Z / 2), (0.07, 0.07, Z), "metal", 0x7f8486)
                m.box((x, y, 0.01), (0.18, 0.18, 0.02), "metal", 0x7f8486)
            else:
                slab(m, (x - 0.045, y - 0.045, 0), (x + 0.045, y + 0.045, Z), "metal", 0x7f8486, "ut")
        slab(m, (x - 0.03, -1.4, Z - 0.04), (x + 0.03, 1.4, Z + 0.04), "metal", 0x74797b, "" if lod == 0 else "lrut")
    for i in range(9 if lod == 0 else 1):
        k = 9 if lod == 0 else 1
        m.box((0, -1.35 + 2.7 * (i + 0.5) / k, Z + 0.06), (1.3, 2.7 / k - 0.05, 0.04), "matte", shade(0x8b7355, 0.9 + 0.06 * (i % 3)))
    for s, col, seed in ((1, 0x3a3c3f, 1), (-1, 0x44474a, 2)):
        z = Z + 0.08
        if lod == 0:
            prof = [(R - 0.03, 0), (R, 0.03)]
            for i in range(4):
                q = 0.12 + i * 0.23
                prof += [(R, q), (R + 0.028, q + 0.04), (R + 0.028, q + 0.09), (R, q + 0.13)]
            prof += [(R, 1.04), (R - 0.05, 1.1), (0.28, HT - 0.09), (0.24, HT - 0.09), (0.24, HT - 0.02), (0, HT)]
            m.lathe(prof, "matte", col, at=(0, s * 0.7, z), sides=20)
        else:
            m.lathe([(R + 0.01, 0), (R + 0.02, 1.06), (0.26, HT - 0.07), (0, HT)], "matte", col, at=(0, s * 0.7, z), sides=8)
    if lod == 0:
        m.sweep([(0.62, 0.7, Z + 0.2), (0.76, 0.7, Z + 0.2), (0.78, 0.6, Z + 0.2), (0.78, -0.6, Z + 0.2), (0.76, -0.7, Z + 0.2), (0.62, -0.7, Z + 0.2)], 0.025, "matte", 0xdcdcd6, sides=6)
        m.tube((0.78, 0, Z + 0.2), (0.78, 0, 0), 0.025, "matte", 0xdcdcd6, sides=6)
        for s in (1, -1):
            m.sweep([(0, s * 1.3, Z + 1.05), (0, s * 1.42, Z + 1.05), (0, s * 1.44, Z + 0.95), (0, s * 1.44, 0.05)], 0.018, "matte", 0xdcdcd6, sides=5)
    m.occlude(0.5, 0.8)
    return m.paint(lambda p, n, c, k: mix(c, 0xb09a80, 0.3 * n3(p, 1.5) * max(0, n.z)) if k == "matte" else c)


far = Kit()
for s in (1, -1):
    far.lathe([(R + 0.02, Z), (R + 0.02, Z + 1.12), (0, Z + HT + 0.05)], "matte", 0x3f4144, at=(0, s * 0.7, 0), sides=6)
slab(far, (-0.65, -1.4, Z - 0.05), (0.65, 1.4, Z + 0.06), "matte", 0x6e5e48, "")
for y in (-1.25, 1.25):
    far.face([(0.55, y - 0.05, 0), (0.55, y + 0.05, 0), (0.55, y + 0.05, Z), (0.55, y - 0.05, Z)], "metal", 0x7f8486, both=True)
save("buildings", "home_roof_tank", close=tanks(0), near=tanks(1), far=far)
