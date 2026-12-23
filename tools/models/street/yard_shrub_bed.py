"""A kerbed bed of shrubs and flowers for paved ground, 3.6 m along y and 1.5 m wide. The flowers take the colour given by the game."""
from yard_common import *

SHRUBS = [(0.05, -1.15, 0.5, 2.0, 0x4f6f30), (-0.05, 0.0, 0.62, 6.0, 0x5d7a34), (0.05, 1.15, 0.46, 11.0, 0x466530)]


def build(q):
    m = Kit()
    L, W, H = 3.6, 1.5, 0.3
    if q == 2:
        for s in (1, -1):
            slab(m, (s * (W / 2 - 0.08), 0, H / 2 - 0.03), (0.16, L, H + 0.06), "concrete", 0xb9b0a2, q, 0.025)
            slab(m, (0, s * (L / 2 - 0.08), H / 2 - 0.03), (W - 0.3, 0.16, H + 0.06), "concrete", 0xb9b0a2, q, 0.025)
        grid(m, lambda u, v: Vector(((u - 0.5) * (W - 0.3), (v - 0.5) * (L - 0.3), H - 0.07 + 0.05 * bump((u * 2, v * 4, 0), 0.5))), 6, 14, "dirt", lambda p: shade(0x5f4634, 1 + 0.3 * bump(p, 0.2)))
    else:
        m.box((0, 0, H / 2 - 0.05), (W, L, H + 0.1), "concrete", 0xb9b0a2)
        if q:
            m.face([(-W / 2 + 0.16, -L / 2 + 0.16, H + 0.01), (W / 2 - 0.16, -L / 2 + 0.16, H + 0.01), (W / 2 - 0.16, L / 2 - 0.16, H + 0.01), (-W / 2 + 0.16, L / 2 - 0.16, H + 0.01)], "dirt", 0x5f4634)
    for x, y, r, s, col in SHRUBS:
        if q == 2:
            bush(m, (x, y, H - 0.1), r, 1, col, seed=s, leaves=(0, 260, 0), leaf=0.1)
            continue
        if q == 0:
            ring = [Vector((x + r * 1.05 * math.cos(i / 3 * math.tau + s), y + r * 1.15 * math.sin(i / 3 * math.tau + s), H)) for i in range(3)]
            for i in range(3):
                m.face([ring[i], ring[(i + 1) % 3], (x, y, H + r * 1.35)], "matte", shade(col, 0.85 + 0.15 * i))
            continue
        k = 5
        ring = [Vector((x + r * 1.05 * math.cos(i / k * math.tau + s), y + r * 1.1 * math.sin(i / k * math.tau + s), H + r * 0.45 * (1 + 0.3 * bump((i, s, 0), 0.7)))) for i in range(k)]
        foot = [Vector((x + (p.x - x) * 0.7, y + (p.y - y) * 0.7, H - 0.02)) for p in ring]
        top = Vector((x + 0.04, y, H + r * 1.15))
        for i in range(k):
            j = (i + 1) % k
            m.face([ring[i], ring[j], top], "matte", shade(col, 0.95 + 0.25 * (i % 2)))
            if s == 6.0 and i % 2 == 0:
                m.face([foot[i], foot[j], ring[j], ring[i]], "matte", shade(col, 0.62))
    n = (0, 6, 60)[q]
    for i in range(n):
        y = 1.6 * (2 * ((i * 0.618034) % 1) - 1)
        x = (0.42 + 0.14 * bump((i, 0, 0), 0.7)) * (1 if i % 2 else -1)
        z = H + 0.16 + 0.05 * bump((i, 3, 0), 0.7)
        if q == 2:
            flower(m, (x, y, z), 0.055, 2, "leaf", 0x8c8c8c if i % 3 else 0xb0b0b0, turn=i)
            m.face([(x - 0.01, y, H - 0.08), (x + 0.01, y, H - 0.08), (x, y, z)], "matte", 0x4f6f30, both=True)
        else:
            r = 0.2
            m.face([(x - r, y - r, z - 0.05), (x + r, y - r * 0.6, z + 0.02), (x, y + r, z)], "leaf", 0x909090 if i % 3 else 0xb0b0b0)
    return m


finish("yard_shrub_bed", build, near=40, far=19, shadow=0.4, foot=0.12, dust=0.35, patch=0.05)
