"""Firewood stacked between stakes, with a chopping block: 2.4 m along y."""
from yard_common import *


def build(q):
    m = Kit()
    if q < 2:
        k = (2, 5)[q]
        top = lambda i: 0.95 + 0.14 * bump((i, 0, 0), 0.7)
        for i in range(k):
            y0, y1 = -1.15 + 2.3 * i / k, -1.15 + 2.3 * (i + 1) / k
            z0, z1 = top(i), top(i + 1)
            for s in (1, -1):
                ps = [(s * 0.42, y0, 0), (s * 0.42, y1, 0), (s * 0.4, y1, z1), (s * 0.4, y0, z0)]
                m.face(ps if s > 0 else ps[::-1], "matte", shade(0xb08d62, 0.9 + 0.2 * (i % 2)))
            m.face([(0.4, y0, z0), (0.4, y1, z1), (-0.4, y1, z1), (-0.4, y0, z0)], "bark", shade(0x7a5c42, 0.92 + 0.2 * (i % 2)))
        for s in (1, -1):
            ps = [(0.41, s * 1.15, 0), (0.41, s * 1.15, 0.95), (-0.41, s * 1.15, 0.95), (-0.41, s * 1.15, 0)]
            m.face(ps if s > 0 else ps[::-1], "bark", 0x70533b)
        if q:
            for i in range(12):
                y, z = -1.0 + (i % 6) * 0.4 + 0.1 * (i // 6), 0.18 + 0.27 * (i // 6)
                r = 0.1
                m.face([(0.44, y - r, z - r), (0.44, y + r, z - r), (0.44, y, z + r * 1.2)], "matte", (0xd2b184, 0x6a4a34, 0xc09a6c)[i % 3])
    else:
        z, n = 0.0, 0
        for row in range(7):
            y = -1.1
            while y < 1.12:
                r = 0.075 + 0.035 * (0.5 + 0.5 * bump((n, 3, 0), 0.7))
                y += r
                if y + r > 1.18:
                    break
                e = 0.4 + 0.05 * bump((n, 9, 0), 0.7)
                zz = 0.09 + row * 0.145 + 0.02 * bump((n, 1, 0), 0.7)
                a, b = Vector((-e, y, zz)), Vector((e, y + 0.03 * bump((n, 4, 0), 0.7), zz))
                m.tube(a, b, r, "bark", shade((0x6f533c, 0x86694c, 0x5f4836)[n % 3], 1 + 0.15 * bump((n, 0, 0), 0.7)), sides=7, caps=False)
                for p, s in ((a, -1), (b, 1)):
                    ring = [p + Vector((0, r * math.cos(i / 7 * math.tau), r * math.sin(i / 7 * math.tau))) for i in range(7)]
                    m.face(ring if s > 0 else ring[::-1], "matte", shade((0xd8b98c, 0xc7a274, 0xb98f62)[n % 3], 0.95 + 0.15 * bump((n, 7, 0), 0.7)))
                y += r
                n += 1
        for s in (1, -1):
            for x in (0.3, -0.3):
                m.tube((x, s * 1.22, -0.1), (x, s * 1.26, 1.3), 0.035, "bark", 0x6a4f38, sides=6)
    # The block and an axe, with split pieces round it.
    m.tube((1.05, 0.5, -0.02), (1.05, 0.5, 0.42), 0.22, "bark", 0x6f533c, sides=(3, 5, 14)[q], r2=0.2, caps=q > 0)
    if q == 2:
        m.face([(1.05 + 0.2 * math.cos(i / 8 * math.tau), 0.5 + 0.2 * math.sin(i / 8 * math.tau), 0.425) for i in range(8)], "matte", 0xcaa678)
    if q == 2:
        m.tube((1.1, 0.5, 0.52), (1.35, 0.95, 0.95), 0.018, "matte", 0xb8935f, sides=6)
        m.box((1.08, 0.47, 0.5), (0.05, 0.1, 0.17), "metal", 0x7d8388, turn=(0.7, 0, -0.5))
        for i in range(9):
            a = i * 2.4
            m.box((1.05 + 0.55 * math.cos(a) * (0.7 + 0.3 * bump((i, 0, 0), 0.7)), 0.5 + 0.55 * math.sin(a), 0.05), (0.34, 0.09, 0.08), "matte", (0xcaa678, 0x9c7a52)[i % 2], turn=(0.3, 0.05, a * 1.7), top=(1, 0.4))
    return m


kits = [worn(build(q).occlude(0.5, rays=24), foot=0.15, dust=0.5) for q in (2, 1, 0)]
save("street", "yard_woodpile", close=kits[0], near=kits[1], far=kits[2])
