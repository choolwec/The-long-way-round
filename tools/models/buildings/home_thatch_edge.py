"""Shaggy eaves of a thatched roof: 14 m along y, to be stretched. The origin is the edge of the roof, which looks to +x, and the roof
rises towards -x with a slope of about 0.65. The upper corners are cut away, so that two edges can meet at a corner of the roof."""
from home_parts import *

L = 14.0
STRAW = 0x8f7a4c


def edge():
    m = Kit()
    r = random.Random(3)
    h = L / 2
    up = 0.65
    zt = lambda x, lift=0.05: -x * up + lift
    n = 84
    for j, (a, b, thick) in enumerate(((-0.5, 0.16, 0.26), (-0.95, -0.4, 0.09))):
        for i in range(n):
            y0, y1 = -h - 0.1 + (L + 0.2) * i / n, -h - 0.1 + (L + 0.2) * (i + 1) / n
            room = h - max(abs(y0), abs(y1))
            if j and room < 0.5:
                continue
            aa = -min(-a, max(0.02, room + 0.1))
            xb = b + r.uniform(-0.035, 0.045)
            low = r.uniform(-0.05, 0.03)
            c = shade(STRAW, r.uniform(0.9, 1.1) + 0.04 * j)
            lift = 0.05 + 0.035 * j
            m.face([(aa, y0, zt(aa, lift)), (xb, y0, zt(xb, lift)), (xb, y1, zt(xb, lift)), (aa, y1, zt(aa, lift))], "matte", c)
            m.face([(xb - 0.04, y0, zt(xb) - thick + low), (xb - 0.04, y1, zt(xb) - thick + low), (xb, y1, zt(xb, lift)), (xb, y0, zt(xb, lift))], "matte", shade(c, 0.72))
            # Loose straws at the cut, and combed lines on top.
            for _ in range(3 if j == 0 else 1):
                y = r.uniform(y0, y1)
                z = zt(xb) - r.uniform(0.0, thick)
                m.face([(xb - 0.02, y - 0.012, z), (xb - 0.02, y + 0.012, z), (xb + r.uniform(0.05, 0.14), y + r.uniform(-0.05, 0.05), z - r.uniform(0.04, 0.16))], "matte", shade(STRAW, 1.15), both=True)
            y = (y0 + y1) / 2 + r.uniform(-0.04, 0.04)
            m.face([(aa * 0.96, y - 0.006, zt(aa * 0.96, lift + 0.008)), (xb, y - 0.012, zt(xb, lift + 0.008)), (xb, y + 0.012, zt(xb, lift + 0.008)), (aa * 0.96, y + 0.006, zt(aa * 0.96, lift + 0.008))], "matte", shade(STRAW, r.choice((0.72, 1.18))))
    # Poles of the frame showing below.
    for i in range(17):
        y = -h + 0.6 + (L - 1.2) * i / 16
        m.tube((-0.9, y, 0.9 * up - 0.16), (0.04, y, -0.19), 0.04, "bark", 0x6d543c, sides=6)
    m.face([(-0.9, h - 0.9, 0.9 * up - 0.12), (0.1, h, -0.18), (0.1, -h, -0.18), (-0.9, -h + 0.9, 0.9 * up - 0.12)], "matte", 0x5d4d34)
    return m.occlude(0.3, 0.4, ground=False)


def plain(n):
    m = Kit()
    r = random.Random(3)
    h = L / 2
    for i in range(n):
        y0, y1 = -h - 0.1 + (L + 0.2) * i / n, -h - 0.1 + (L + 0.2) * (i + 1) / n
        xb, low = 0.14 + r.uniform(-0.03, 0.05) * (n > 1), -0.26 + r.uniform(-0.05, 0.04) * (n > 1)
        t0, t1 = max(-h + 0.9, min(h - 0.9, y0)), max(-h + 0.9, min(h - 0.9, y1))
        c = shade(STRAW, r.uniform(0.9, 1.1) if n > 1 else 1)
        m.face([(-0.8, t0, 0.57), (xb, y0, 0.0), (xb, y1, 0.0), (-0.8, t1, 0.57)], "matte", c)
        plate(m, xb, y0, y1, low, 0.0, "matte", shade(c, 0.74))
    if n > 1:
        m.face([(-0.9, h - 0.9, 0.46), (0.1, h, -0.18), (0.1, -h, -0.18), (-0.9, -h + 0.9, 0.46)], "matte", 0x5d4d34)
    return m


save("buildings", "home_thatch_edge", close=edge(), near=plain(14), far=plain(1))
