"""Porch over a front door: a polished red floor with steps, two posts and a small tiled gable. The back is open to the wall at x = 0."""
from home_parts import *

W, D, EAVE, TOP = 2.7, 1.75, 2.42, 3.12


def porch(lod):
    m = Kit()
    b = 0.02 if lod == 0 else 0
    w = W / 2
    # Floor and steps.
    bar(m, (-0.02, -w, -0.6), (D, w, 0.16), "matte", REDFLOOR, b, "bu")
    bar(m, (D - 0.02, -0.8, -0.6), (D + 0.34, 0.8, 0.07), "matte", shade(REDFLOOR, 1.12), b, "bu")
    slab(m, (0, -w - 0.03, -0.6), (D + 0.03, w + 0.03, 0.08), "concrete", 0xa39786, "bu")
    # Posts on plinths.
    for s in (1, -1):
        y, x = s * (w - 0.2), D - 0.2
        bar(m, (x - 0.16, y - 0.16, 0.1), (x + 0.16, y + 0.16, 0.85), "matte", 0xd9cbb0, b, "u")
        bar(m, (x - 0.19, y - 0.19, 0.85), (x + 0.19, y + 0.19, 0.92), "concrete", CONCRETE, b, "")
        bar(m, (x - 0.075, y - 0.075, 0.92), (x + 0.075, y + 0.075, EAVE), "matte", WHITE, b * 0.6, "ut")
        if lod == 0:
            bar(m, (x - 0.11, y - 0.11, EAVE - 0.12), (x + 0.11, y + 0.11, EAVE - 0.05), "matte", WHITE, 0.01)
            # Braces up to the beam.
            m.box((x, y - s * 0.2, EAVE - 0.2), (0.05, 0.06, 0.52), "matte", WHITE, turn=(s * 0.785, 0, 0), bevel=0.008, steps=1)
        # A low wall on one side.
    bar(m, (0, w - 0.27, 0.1), (D - 0.36, w - 0.12, 0.72), "matte", 0xd9cbb0, b, "bu")
    bar(m, (0, w - 0.31, 0.72), (D - 0.36, w - 0.08, 0.79), "concrete", CONCRETE, b, "b")
    # Beams.
    for y in (-w + 0.2, w - 0.2):
        bar(m, (0, y - 0.06, EAVE - 0.05), (D + 0.05, y + 0.06, EAVE + 0.1), "matte", WHITE, 0, "b")
    bar(m, (D - 0.26, -w + 0.14, EAVE - 0.05), (D - 0.14, w - 0.14, EAVE + 0.1), "matte", WHITE, 0, "")
    # Gable end with boards.
    g = D - 0.02
    m.face([(g, -w + 0.05, EAVE + 0.08), (g, w - 0.05, EAVE + 0.08), (g, 0, TOP - 0.06)], "matte", 0xe6dcc6)
    if lod == 0:
        for i in range(1, 12):
            y = -w + W * i / 12
            top = EAVE + 0.08 + (TOP - EAVE - 0.16) * (1 - abs(y) / w)
            if top > EAVE + 0.16:
                m.box((g + 0.005, y, (EAVE + 0.08 + top) / 2), (0.012, 0.014, top - EAVE - 0.08), "matte", 0xb9ab8e)
        m.lathe([(0, 0), (0.11, 0), (0.11, 0.03), (0.07, 0.03), (0.07, 0.015), (0, 0.015)], "matte", 0x6d5a44, at=(g, 0, EAVE + 0.33), turn=(0, math.pi / 2, 0), sides=14)
    # Two slopes of tiles laid in courses.
    e, over = w + 0.22, D + 0.22
    n = 6 if lod == 0 else 4
    rise = (TOP + 0.08 - (EAVE - 0.02)) / e
    r = random.Random(5)
    for s in (1, -1):
        for i in range(n):
            y0, y1 = e * (1 - i / n), e * (1 - (i + 1) / n)
            z0, z1 = EAVE - 0.02 + (e - y0) * rise, EAVE - 0.02 + (e - y1) * rise
            k = 12 if lod == 0 else 1
            for j in range(k):
                x0, x1 = -0.0 + over * j / k, over * (j + 1) / k
                c = shade(0xf0f0f0, r.uniform(0.82, 1.06))
                q = [(x1, s * y0, z0 + 0.045), (x1, s * y1, z1 + 0.02), (x0, s * y1, z1 + 0.02), (x0, s * y0, z0 + 0.045)]
                lip = [(x1, s * y0, z0), (x1, s * y0, z0 + 0.045), (x0, s * y0, z0 + 0.045), (x0, s * y0, z0)]
                m.face(q if s < 0 else q[::-1], "body", c)
                m.face(lip if s < 0 else lip[::-1], "body", shade(c, 0.7))
        # Barge boards.
        a, c = Vector((over, s * e, EAVE - 0.05)), Vector((over, 0, TOP + 0.05))
        q = [a, a + Vector((0, 0, 0.13)), c + Vector((0, 0, 0.13)), c]
        m.face(q, "matte", WHITE, both=True)
        m.face([(0, s * e, EAVE - 0.02), (over, s * e, EAVE - 0.02), (over, 0, TOP + 0.05), (0, 0, TOP + 0.05)][:: 1 if s > 0 else -1], "matte", 0xb8a88c)
    if lod == 0:
        m.sweep([(x, 0, TOP + 0.1) for x in (0, over * 0.5, over + 0.02)], 0.07, "body", 0xd8d8d8, sides=8)
        pot(m, (D - 0.2, -w + 0.55, 0.1), 0.19, 0.34, blades=26, seed=4, tall=0.42)
        pot(m, (D - 0.72, w - 0.2, 0.79), 0.11, 0.18, blades=16, seed=8, flower=0xd8456a, tall=0.2)
        m.lathe([(0, 0.0), (0.09, 0.02), (0.1, 0.1), (0, 0.11)], "lamp", 0xffe0b0, at=(D * 0.5, 0, EAVE + 0.02), sides=10)
    else:
        m.box((over / 2, 0, TOP + 0.09), (over + 0.02, 0.15, 0.09), "body", 0xd8d8d8)
        pot(m, (D - 0.2, -w + 0.55, 0.1), 0.19, 0.34, sides=5, blades=7, seed=4, tall=0.42)
    m.occlude(0.6, 1.2)
    return weather(m, 0.4, 0.5, 0.08)


def near():
    m = Kit()
    w, e, over = W / 2, W / 2 + 0.22, D + 0.22
    slab(m, (0, -w, -0.6), (D, w, 0.16), "matte", REDFLOOR, "bu")
    slab(m, (D, -0.8, -0.3), (D + 0.34, 0.8, 0.07), "matte", shade(REDFLOOR, 1.12), "bu")
    for s in (1, -1):
        y, x = s * (w - 0.2), D - 0.2
        slab(m, (x - 0.16, y - 0.16, 0.16), (x + 0.16, y + 0.16, 0.9), "matte", 0xd9cbb0, "u")
        slab(m, (x - 0.075, y - 0.075, 0.9), (x + 0.075, y + 0.075, EAVE), "matte", WHITE, "ut")
    slab(m, (0, w - 0.29, 0.16), (D - 0.36, w - 0.1, 0.78), "matte", 0xd3c6ad, "bu")
    g = D - 0.02
    m.face([(g, -w, EAVE + 0.06), (g, w, EAVE + 0.06), (g, 0, TOP - 0.03)], "matte", 0xe6dcc6)
    plate(m, D - 0.1, -w + 0.1, w - 0.1, EAVE - 0.08, EAVE + 0.08, "matte", WHITE)
    n = 3
    rise = (TOP + 0.08 - (EAVE - 0.02)) / e
    for s in (1, -1):
        for i in range(n):
            y0, y1 = e * (1 - i / n), e * (1 - (i + 1) / n)
            z0, z1 = EAVE - 0.02 + (e - y0) * rise, EAVE - 0.02 + (e - y1) * rise
            c = 0xe6e6e6 if i % 2 else 0xf2f2f2
            q = [(over, s * y0, z0 + 0.06), (over, s * y1, z1), (0, s * y1, z1), (0, s * y0, z0 + 0.06)]
            m.face(q if s < 0 else q[::-1], "body", c)
            lip = [(over, s * y0, z0 - 0.02), (over, s * y0, z0 + 0.06), (0, s * y0, z0 + 0.06), (0, s * y0, z0 - 0.02)]
            m.face(lip if s < 0 else lip[::-1], "body", 0x8a8a8a)
        a, c = Vector((over, s * e, EAVE - 0.06)), Vector((over, 0, TOP + 0.05))
        q = [a, a + Vector((0, 0, 0.14)), c + Vector((0, 0, 0.14)), c]
        m.face(q if s < 0 else q[::-1], "matte", WHITE)
        m.face([(0, s * e, EAVE - 0.05), (over, s * e, EAVE - 0.05), (over, 0, TOP + 0.03), (0, 0, TOP + 0.03)][:: 1 if s > 0 else -1], "matte", 0x8a7c66)
    slab(m, (0, -0.08, TOP + 0.05), (over, 0.08, TOP + 0.14), "body", 0xd8d8d8, "bulr")
    pot(m, (D - 0.2, -w + 0.55, 0.16), 0.19, 0.34, sides=4, blades=5, seed=4, tall=0.5)
    m.occlude(0.5, 1.2)
    return weather(m, 0.4, 0.5, 0.08)


def far():
    m = Kit()
    w, e = W / 2, W / 2 + 0.22
    slab(m, (0, -w, -0.6), (D, w, 0.16), "matte", REDFLOOR, "bu")
    for s in (1, -1):
        y = s * (w - 0.2)
        slab(m, (D - 0.32, y - 0.1, 0.1), (D - 0.1, y + 0.1, EAVE), "matte", 0xcabfa8, "utb")
        q = [(D + 0.22, s * e, EAVE), (D + 0.22, 0, TOP + 0.13), (0, 0, TOP + 0.13), (0, s * e, EAVE)]
        m.face(q if s < 0 else q[::-1], "body", 0xdcdcdc)
        m.face(q[::-1] if s < 0 else q, "matte", 0x5c5346)
    m.face([(D + 0.2, -e, EAVE), (D + 0.2, e, EAVE), (D + 0.2, 0, TOP + 0.1)], "matte", 0xd9cfba)
    return m


save("buildings", "home_porch", close=porch(0), near=near(), far=far())
