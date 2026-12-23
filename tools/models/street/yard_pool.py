"""Swimming pool in the ground, 6 by 9.2 m: a coping, a ladder, steps and a springboard round water that lies flush."""
from yard_common import *

HX, HY = 3.0, 4.6


def simple():
    m = Kit()
    ring = lambda k, z: [(s * (HX + k - a), t * (HY + k - b), z) for s, t, a, b in ((1, 1, 0, 0.6), (1, 1, 0.6, 0), (-1, 1, 0.6, 0), (-1, 1, 0, 0.6), (-1, -1, 0, 0.6), (-1, -1, 0.6, 0), (1, -1, 0.6, 0), (1, -1, 0, 0.6))]
    m.loft([ring(0.42, 0.1), ring(0.0, 0.1)], "concrete", 0xe2d8c4, caps=False)
    m.face(ring(0.0, 0.08), "glass", 0x2f8aa6)
    m.face([(-0.25, -HY - 1.2, 0.65), (0.25, -HY - 1.2, 0.65), (0.25, -HY + 1.1, 0.65), (-0.25, -HY + 1.1, 0.65)], "body", 0xffffff)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    r = 0.9
    n = (2, 5, 12)[q]
    def ring(k, z):
        ps = []
        for cx, cy, a0 in ((HX - r, HY - r, 0), (-HX + r, HY - r, math.pi / 2), (-HX + r, -HY + r, math.pi), (HX - r, -HY + r, math.pi * 1.5)):
            for i in range(n + 1):
                a = a0 + math.pi / 2 * i / n
                ps.append((cx + (r + k) * math.cos(a), cy + (r + k) * math.sin(a), z))
        return ps
    m.loft([ring(0.42, 0.0), ring(0.4, 0.1), ring(0.02, 0.12), ring(0.0, 0.04)], "concrete", 0xe2d8c4, caps=False)
    # A band of tiles at the water's edge, then the water, darker where it is deep.
    m.loft([ring(0.0, 0.1), ring(-0.06, 0.055)], "matte", 0x2c5f94, caps=False)
    rows = (1, 3, 10)[q]
    if q:
        inner = lambda y: HX - 0.05 if q == 1 or abs(y) < HY - r else HX - r + math.sqrt(max(0, r * r - (abs(y) - HY + r) ** 2)) - 0.05
        ys = [-HY + 0.05 + (2 * HY - 0.1) * i / (rows * 2) for i in range(rows * 2 + 1)]
        for y0, y1 in zip(ys, ys[1:]):
            c = lambda y: mix(0x176c90, 0x4fb4c4, (y + HY) / (2 * HY))
            a, b = inner(y0), inner(y1)
            for x0, x1 in ((-1, 0), (0, 1)):
                part = Kit().face([(a * x0, y0, 0.06), (a * x1, y0, 0.06), (b * x1, y1, 0.06), (b * x0, y1, 0.06)], "glass", 0xffffff)
                part.paint(lambda p, nn, cc, k: shade(c(p.y), 1 + 0.12 * bump(p, 0.9)))
                m.join(part)
        # Steps under the water at the shallow end show as pale bands.
        for i in range(3):
            m.box((0, HY - 0.35 - 0.32 * i, 0.063), (2.2 + 0.4 * i, 0.05, 0.004), "glass", 0x9fd8de)
    else:
        m.face(ring(-0.05, 0.06), "glass", 0x2f8aa6)
    if q == 2:
        # Joints in the coping.
        for i in range(12):
            for s in (1, -1):
                y = -HY + r + (2 * HY - 2 * r) * i / 11
                m.box((s * (HX + 0.21), y, 0.115), (0.36, 0.015, 0.012), "concrete", 0x9a8f7a)
        for i in range(7):
            for s in (1, -1):
                x = -HX + r + (2 * HX - 2 * r) * i / 6
                m.box((x, s * (HY + 0.21), 0.115), (0.015, 0.36, 0.012), "concrete", 0x9a8f7a)
    # Ladder.
    for y in (-1.25, -1.75) if q else ():
        pts = [(HX + 0.35, y, 0.1), (HX + 0.33, y, 0.65), (HX + 0.15, y, 0.85), (HX - 0.08, y, 0.7), (HX - 0.12, y, 0.04)] if q == 2 else [(HX + 0.35, y, 0.1), (HX + 0.15, y, 0.82), (HX - 0.12, y, 0.04)]
        if q == 2:
            m.sweep(pts, 0.024, "metal", 0xdfe3e4, sides=8)
        else:
            for a, b in zip(pts, pts[1:]):
                m.tube(a, b, 0.035, "metal", 0xdfe3e4, sides=4, caps=False)
    # Springboard at the deep end.
    slab(m, (0, -HY - 0.05, 0.62), (0.45, 2.3, 0.06), "body", 0xffffff, q, 0.015)
    if q:
        slab(m, (0, -HY - 0.85, 0.3), (0.55, 0.6, 0.6), "concrete", 0xd8cdb8, q, 0.03)
        for s in (1, -1):
            rod(m, (s * 0.28, -HY - 1.1, 0.6), (s * 0.28, -HY - 1.1, 1.25), 0.02, "metal", 0xdfe3e4, q)
            rod(m, (s * 0.28, -HY - 1.1, 1.25), (s * 0.28, -HY - 0.4, 1.2), 0.02, "metal", 0xdfe3e4, q)
            rod(m, (s * 0.28, -HY - 0.4, 1.2), (s * 0.28, -HY - 0.4, 0.6), 0.02, "metal", 0xdfe3e4, q)
    return m


finish("yard_pool", build, near=250, shadow=0.35, foot=0.0, patch=0.04)
