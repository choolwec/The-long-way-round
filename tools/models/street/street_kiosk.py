"""A small kiosk for airtime, sweets and papers. Its hatch looks along +x; it stands 1.9 m along y. Its walls take the colour of the prop."""
from street_common import *
from street_people import standing


def stripes(m, x0, x1, z0, z1, wide, n, close):
    """An awning in bands of colour and white, sloping down from x0 to x1."""
    w = wide / n
    for i in range(n):
        y0, y1 = -wide / 2 + i * w, -wide / 2 + (i + 1) * w
        mat, c = ("body", 0xffffff) if i % 2 == 0 else ("matte", WHITE)
        m.face([(x1, y0, z1), (x1, y1, z1), (x0, y1, z0), (x0, y0, z0)], mat, c)
        m.face([(x0, y0, z0 - 0.015), (x0, y1, z0 - 0.015), (x1, y1, z1 - 0.015), (x1, y0, z1 - 0.015)], mat, shade(c, 0.75))
        # A scalloped edge.
        if close:
            k = 5
            pts = [(x1, y0 + w * j / k, z1 - 0.13 * math.sin(math.pi * (0.15 + 0.7 * j / k))) for j in range(k + 1)]
            m.face([(x1, y0, z1)] + pts + [(x1, y1, z1)], mat, shade(c, 0.95), both=True)
        else:
            m.face([(x1, y0, z1 - 0.11), (x1, y1, z1 - 0.11), (x1, y1, z1), (x1, y0, z1)], mat, shade(c, 0.95), both=True)


def kiosk(close):
    m = Kit()
    b = 0.015 if close else 0
    m.box((0, 0, 0.06), (1.32, 1.96, 0.12), "concrete", 0xaaa396, bevel=b)
    # Walls: solid at the sides and back, a counter in front.
    m.box((-0.56, 0, 1.17), (0.08, 1.8, 2.1), "body", 0xf2f2f2, bevel=b, steps=1)
    for s in (1, -1):
        m.box((0, 0.88 * s, 1.17), (1.2, 0.07, 2.1), "body", 0xf2f2f2, bevel=b, steps=1)
    m.box((0.56, 0, 0.58), (0.08, 1.72, 0.92), "body", 0xf2f2f2, bevel=b, steps=1)
    m.box((0.565, 0, 0.62), (0.085, 1.45, 0.34), "matte", 0xf0e6cc)
    m.box((0.62, 0, 1.06), (0.34, 1.72, 0.05), "matte", 0xa5784c, bevel=b, steps=1)
    m.box((0.56, 0, 2.08), (0.08, 1.72, 0.3), "body", 0xf2f2f2)
    # Inside it is dark, with shelves of goods.
    m.box((-0.5, 0, 1.55), (0.02, 1.68, 0.95), "matte", 0x2a2521)
    goods = [0xc8452f, 0xe0b23a, 0x3c7d56, 0x2f62a0, 0xe7e0cc, 0xd97a30, 0x7a3f82]
    n = 12 if close else 5
    for r in range(2 if close else 1):
        z = 1.2 + r * 0.4
        m.box((-0.4, 0, z), (0.2, 1.66, 0.03), "matte", 0x8a6a48)
        for i in range(n):
            h = 0.16 + 0.1 * ((i * 7 + r * 3) % 4) / 3
            m.box((-0.38, -0.74 + 1.48 * i / (n - 1), z + 0.015 + h / 2), (0.12, 1.3 / n, h), "matte", goods[(i * 3 + r * 2) % 7])
    if close:
        # Jars on the counter, papers in a rack below, a stool.
        for i in range(4):
            y = -0.7 + i * 0.17
            m.lathe([(0.055, 1.085), (0.06, 1.2), (0.045, 1.24)], "matte", goods[(i * 2 + 1) % 7], at=(0.62, y, 0), sides=10)
            m.lathe([(0.05, 1.24), (0.05, 1.265), (0, 1.27)], "matte", 0xd9d4c6, at=(0.62, y, 0), sides=10)
        for i in range(5):
            m.box((0.622, -0.52 + i * 0.26, 0.62), (0.02, 0.2, 0.27), "matte", [0xe9e2cf, 0xd8c9a0, 0xcfd6d8, 0xe6d3bd, 0xe9e2cf][i], turn=(0, 0.12, 0))
            m.box((0.636, -0.52 + i * 0.26, 0.68), (0.012, 0.16, 0.05), "matte", goods[i], turn=(0, 0.12, 0))
    # The back is seen as often as the front: a door, a vent and a painted sun.
    m.box((-0.605, -0.42, 1.08), (0.02, 0.72, 1.86), "body", 0xc4c4c4, bevel=0.006 if close else 0, steps=1)
    n2 = 20 if close else 9
    m.face([(-0.6025, 0.42 - 0.27 * math.cos(i / n2 * math.tau), 1.45 + 0.27 * math.sin(i / n2 * math.tau)) for i in range(n2)][:: 1], "matte", 0xf0c65a)
    m.face([(-0.604, 0.86, 0.95), (-0.604, 0.0, 0.95), (-0.604, 0.0, 1.3), (-0.604, 0.42, 1.42), (-0.604, 0.86, 1.25)], "matte", 0xf0ead8)
    if close:
        m.box((-0.622, -0.14, 1.05), (0.03, 0.03, 0.14), "metal", 0x55534e)
        for i in range(5):
            m.box((-0.61, 0.42, 1.95 + i * 0.045), (0.02, 0.5, 0.018), "matte", 0x4a4743)
    # Roof: a sheet that leans back, with a board above the hatch.
    m.box((-0.03, 0, 2.3), (1.42, 2.02, 0.06), "roof", 0xb9b2a5, turn=(0, 0.07 * -1, 0), bevel=0.01 if close else 0, steps=1)
    m.box((0.66, 0, 2.46), (0.06, 1.9, 0.36), "body", 0xffffff, bevel=b, steps=1)
    # Plain shapes on the board: a telephone and three dots.
    m.box((0.694, -0.68, 2.46), (0.006, 0.12, 0.24), "matte", WHITE)
    if close:
        m.box((0.698, -0.68, 2.475), (0.006, 0.09, 0.15), "matte", 0x33475a)
        for i in range(4):
            m.box((0.694, -0.38 + i * 0.27, 2.46), (0.006, 0.19, 0.09), "matte", WHITE)
    else:
        m.box((0.694, 0.03, 2.46), (0.006, 0.95, 0.09), "matte", WHITE)
    stripes(m, 0.61, 1.22, 2.2, 1.98, 1.84, 8 if close else 6, close)
    for s in (1, -1):
        m.tube((0.6, 0.9 * s, 1.75), (1.2, 0.9 * s, 1.98), 0.012, "metal", 0x55534e, sides=6 if close else 3, caps=False)
    m.box((0.45, 0, 2.13), (0.08, 0.9, 0.04), "lamp", 0xfff0d0)
    m.join(standing(close), at=(0.12, 0.3, 0.12), turn=(0, 0, -0.2))
    return finish(m, earth=0.5, high=0.45, reach=0.9)


far = Kit().box((0, 0, 1.15), (1.2, 1.85, 2.3), "body", 0xe8e8e8).box((0.605, 0, 1.55), (0.02, 1.6, 0.85), "matte", 0x3a322b)
far.box((0, 0, 2.33), (1.42, 2.02, 0.06), "roof", 0xb9b2a5).box((0.66, 0, 2.46), (0.06, 1.9, 0.36), "body", 0xffffff)
far.face([(1.22, -0.92, 1.98), (1.22, 0.92, 1.98), (0.61, 0.92, 2.2), (0.61, -0.92, 2.2)], "body", 0xffffff, both=True)
save("street", "street_kiosk", close=kiosk(True), near=kiosk(False), far=far)
