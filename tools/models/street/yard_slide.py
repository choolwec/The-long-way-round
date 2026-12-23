"""Playground tower with a roof, a ladder and a slide. The roof and side panels take the colour given by the game."""
from yard_common import *

POST, YELLOW, STEP = 0x2f5f94, 0xe2b12e, 0xb9bcba
H = 1.5


def simple():
    m = Kit()
    ox, r = -0.95, 0.78
    base = [(ox - r, -r, 2.5), (ox + r, -r, 2.5), (ox + r, r, 2.5), (ox - r, r, 2.5)]
    for i in range(4):
        m.face([base[i], base[(i + 1) % 4], (ox, 0, 3.22)], "body", 0xffffff)
    for x in (-0.5, 0.5):
        for y in (-0.5, 0.5):
            strip(m, (ox + x, y, 0), (ox + x, y, 2.5), 0.13, "matte", POST, out=(x, y, 0))
    for s in (1, -1):
        strip(m, (ox - 0.45, s * 0.5, H + 0.3), (ox + 0.45, s * 0.5, H + 0.3), 0.62, "body", 0xffffff, out=(0, 1, 0))
    for a, b in (((ox + 0.5, H + 0.1), (ox + 1.95, 0.5)), ((ox + 1.95, 0.5), (ox + 2.85, 0.3))):
        m.face([(a[0], -0.27, a[1]), (b[0], -0.27, b[1]), (b[0], 0.27, b[1]), (a[0], 0.27, a[1])], "matte", 0xdcb650)
    m.face([(ox - 1.05, 0.3, 0), (ox - 1.05, -0.3, 0), (ox - 0.55, -0.3, H), (ox - 0.55, 0.3, H)], "matte", 0x8a8a7c)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    ox = -0.95
    for x in (-0.5, 0.5):
        for y in (-0.5, 0.5):
            if q:
                slab(m, (ox + x, y, 1.27), (0.1, 0.1, 2.54), "matte", POST, q, 0.02)
            else:
                m.tube((ox + x, y, 0), (ox + x, y, 2.5), 0.07, "matte", POST, sides=3, caps=False)
            if q == 2:
                m.box((ox + x, y, 0.02), (0.26, 0.26, 0.05), "concrete", CONCRETE, bevel=0.01)
    slab(m, (ox, 0, H - 0.05), (1.06, 1.06, 0.1), "matte", WOOD, q, 0.015)
    # Side panels: solid with a round window close by.
    for s in (1, -1):
        if q:
            slab(m, (ox, s * 0.5, H + 0.34), (0.9, 0.045, 0.62), "body", 0xffffff, q, 0.02)
        else:
            m.face([(ox - 0.45, s * 0.5, H), (ox + 0.45, s * 0.5, H), (ox + 0.45, s * 0.5, H + 0.65), (ox - 0.45, s * 0.5, H + 0.65)], "body", 0xffffff, both=True)
        if q == 2:
            for t in (1, -1):
                m.lathe([(0.16, 0.0), (0.0, 0.0)], "glass", 0xa8c8d8, at=(ox, s * 0.5 + t * 0.0255, H + 0.36), turn=(-t * math.pi / 2, 0, 0), sides=18)
                m.lathe([(0.15, 0.0), (0.15, 0.012), (0.19, 0.012), (0.19, 0.0)][::-1], "matte", YELLOW, at=(ox, s * 0.5 + t * 0.0225, H + 0.36), turn=(-t * math.pi / 2, 0, 0), sides=18)
    # Four slopes, with an overhang and a knob.
    r, z = 0.78, 2.5
    base = [(ox - r, -r, z), (ox + r, -r, z), (ox + r, r, z), (ox - r, r, z)]
    mid = [(ox - r * 0.45, -r * 0.45, z + 0.42), (ox + r * 0.45, -r * 0.45, z + 0.42), (ox + r * 0.45, r * 0.45, z + 0.42), (ox - r * 0.45, r * 0.45, z + 0.42)]
    top = (ox, 0, z + 0.72)
    for i in range(4):
        j = (i + 1) % 4
        if q:
            m.face([base[i], base[j], mid[j], mid[i]], "body", 0xffffff)
            m.face([mid[i], mid[j], top], "body", 0xf2f2f2)
        else:
            m.face([base[i], base[j], top], "body", 0xffffff)
    m.face([(x, y, z - (0.05 if q == 2 else 0)) for x, y, _ in base[::-1]], "matte", 0x6a5a48)
    if q == 2:
        for i in range(4):
            a, b = base[i], base[(i + 1) % 4]
            m.face([(a[0], a[1], z - 0.05), (b[0], b[1], z - 0.05), b, a], "matte", YELLOW)
        m.lathe([(0.0, -0.05), (0.07, 0.0), (0.09, 0.07), (0.06, 0.14), (0, 0.16)], "matte", YELLOW, at=top, sides=14)
    # Ladder at the back.
    lx = ox - 1.05
    for y in (-0.3, 0.3):
        rail = [(lx, y, 0.0), (ox - 0.55, y, H), (ox - 0.5, y, H + 0.62)]
        if q == 2:
            m.sweep(rail, 0.028, "matte", YELLOW, sides=8)
        else:
            for a, b in zip(rail, rail[1:] if q else rail[1:2]):
                rod(m, a, b, 0.035, "matte", YELLOW, q, sides=(3, 4, 8))
    for k in range(1, 6 if q else 1):
        t = k / 6
        x = lx + (ox - 0.55 - lx) * t
        slab(m, (x, 0, H * t), (0.13 if q == 2 else 0.1, 0.6, 0.035), "matte", STEP, q, 0.01)
    if q == 0:
        m.face([(lx, 0.3, 0), (lx, -0.3, 0), (ox - 0.55, -0.3, H), (ox - 0.55, 0.3, H)], "matte", 0x8a8a7c)
    # The chute: a trough along a curve.
    path = [(ox + 0.5, H), (ox + 0.75, H - 0.04), (ox + 1.05, H - 0.26), (ox + 1.5, H - 0.68), (ox + 1.95, 0.44), (ox + 2.25, 0.27), (ox + 2.65, 0.23), (ox + 2.85, 0.2)]
    if q == 1:
        path = [path[i] for i in (0, 1, 2, 4, 5, 7)]
    if q == 0:
        path = [path[i] for i in (0, 4, 7)]
    w, t, h = 0.27, 0.03, 0.2
    prof = [(-w - t, h), (-w - t, -t), (w + t, -t), (w + t, h), (w, h), (w * 0.86, 0.03), (0, 0), (-w * 0.86, 0.03), (-w, h)] if q else [(-w, h), (-w, 0), (w, 0), (w, h), (w * 0.9, h), (w * 0.9, 0.02), (-w * 0.9, 0.02), (-w * 0.9, h)]
    rings = [[(x, y, z + dz) for y, dz in prof] for x, z in path]
    part = Kit().loft(rings, "matte", 0xe2b12e)
    part.paint(lambda p, n, c, k: 0xc9cbc8 if abs(p.y) < w * 0.9 and n.z > 0.3 else c)
    m.join(part)
    if q:
        rod(m, (ox + 2.4, 0, 0), (ox + 2.4, 0, 0.2), 0.04, "matte", POST, q)
        rod(m, (ox + 1.5, 0.2, 0), (ox + 1.5, 0.2, H - 0.72), 0.03, "matte", POST, q)
        rod(m, (ox + 1.5, -0.2, 0), (ox + 1.5, -0.2, H - 0.72), 0.03, "matte", POST, q)
        disc(m, (ox + 3.0, 0, 0.012), 0.5, 0.42, "dirt", 0x9c8058, 14, 0.5)
    return m


finish("yard_slide", build, near=215, dust=0.35)
