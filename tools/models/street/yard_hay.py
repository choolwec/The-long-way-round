"""Three round bales of hay, two side by side and one on its end."""
from yard_common import *


def bale(q, seed):
    m = Kit()
    r, w = 0.62, 1.2
    n = (6, 9, 30)[q]
    prof = [(0, -w / 2), (r * 0.9, -w / 2), (r, -w / 2 + 0.08), (r * 1.01, 0), (r, w / 2 - 0.08), (r * 0.9, w / 2), (0, w / 2)] if q == 2 else [(0, -w / 2), (r * 0.95, -w / 2), (r * 0.95, w / 2), (0, w / 2)]
    m.lathe(prof, "matte", 0xc9a85c, sides=n)
    if q == 2:
        # Rings of straw on the ends, and twine.
        for s in (1, -1):
            for k in range(1, 5):
                rr = r * 0.9 * k / 5
                ps = [(rr, s * (w / 2 + 0.004)), (rr + 0.03, s * (w / 2 + 0.004))]
                m.lathe(ps if s < 0 else ps[::-1], "matte", 0x94763a, sides=20)
        for z in (-0.35, 0, 0.35):
            m.lathe([(r * 1.004, z - 0.01), (r * 1.02, z), (r * 1.004, z + 0.01)], "matte", 0x8a6a34, sides=n)
    def straw(p, nn, c, k):
        return shade(c, 0.92 + 0.3 * bump((p.x * 3, p.y * 3, p.z * 0.5), 0.35, seed) + 0.12 * bump(p, 0.12, seed))
    return m.paint(straw)


def build(q):
    m = Kit()
    m.join(bale(q, 1), at=(0, -0.68, 0.6), turn=(0, math.pi / 2, 0.06))
    m.join(bale(q, 4), at=(0.12, 0.66, 0.6), turn=(0, math.pi / 2, -0.08))
    m.join(bale(q, 7), at=(-1.45, 0.35, 0.6), turn=(0, 0, 1))
    if q == 2:
        for i in range(60):
            a = i * 2.4
            r = 1.6 * math.sqrt((i + 1) / 60)
            x, y = -0.4 + r * math.cos(a) * 1.1, r * math.sin(a)
            d = Vector((math.cos(i * 1.7), math.sin(i * 1.7), 0)) * 0.12
            s = Vector((-d.y, d.x, 0)) * 0.07
            o = Vector((x, y, 0.012 + 0.0004 * i))
            m.face([o - d - s, o + d - s, o + d + s, o - d + s], "matte", shade(0xd2b264, 0.85 + 0.2 * (i % 3) / 2))
    else:
        disc(m, (-0.4, 0, 0.012), 1.7, 1.5, "matte", 0xb89a5c, 8, 0.25)
    return m


finish("yard_hay", build, near=130, far=60, shadow=0.55, foot=0.2, dust=0.3, patch=0.02)
