"""A trader's table under an umbrella, with fruit and vegetables in small heaps. The seller's side is -x; buyers stand at +x.
The umbrella takes the colour of the prop. Everything keeps within a metre of the middle."""
import random
from street_common import *
from street_people import seated

WOOD = 0x9a6f45


def heap(m, x, y, z, r, col, n, close):
    """A pyramid of round things."""
    if not close:
        m.lathe([(r * 2.4, z), (r * 1.4, z + r * 2.2), (0, z + r * 3.2)], "matte", col, at=(x, y, 0), sides=5)
        return
    rnd = random.Random(int(x * 100 + y * 1000))
    layers = [(6, r * 2.0, 0), (3, r * 1.1, 1), (1, 0, 2)] if n > 8 else [(3, r * 1.15, 0), (1, 0, 1)]
    for count, away, k in layers:
        for i in range(count):
            a = i / count * math.tau + k
            c = shade(col, rnd.uniform(0.85, 1.12))
            m.lathe([(0, -r), (r * 0.8, -r * 0.6), (r, 0), (r * 0.75, r * 0.65), (0, r * 0.85)], "matte", c, at=(x + math.cos(a) * away, y + math.sin(a) * away, z + r + k * r * 1.45), sides=7)


def vendor(close):
    m = Kit()
    rnd = random.Random(2)
    b = 0.008 if close else 0
    # Table of planks on trestles.
    T = 0.66
    for i in range(4 if close else 1):
        m.box((-0.2 + i * 0.165, 0, T) if close else (0.05, 0, T), (0.155 if close else 0.66, 1.5, 0.03), "matte", shade(WOOD, rnd.uniform(0.88, 1.08)), bevel=b, steps=1)
    for y in (-0.62, 0.62):
        for x in (-0.22, 0.32):
            m.box((x, y, T / 2), (0.05, 0.05, T), "matte", shade(WOOD, 0.8))
        if close:
            m.box((0.05, y, 0.25), (0.55, 0.03, 0.06), "matte", shade(WOOD, 0.8))
    # A cloth hangs over the front.
    m.face([(0.385, -0.75, T + 0.017), (0.385, 0.75, T + 0.017), (-0.2, 0.75, T + 0.017), (-0.2, -0.75, T + 0.017)], "matte", 0x2f6f9a)
    k = 10 if close else 3
    for i in range(k):
        y0, y1 = -0.75 + 1.5 * i / k, -0.75 + 1.5 * (i + 1) / k
        x0, x1 = 0.39 + 0.02 * (i % 2), 0.39 + 0.02 * ((i + 1) % 2)
        m.face([(x0, y0, T - 0.32), (x1, y1, T - 0.32), (0.39, y1, T + 0.017), (0.39, y0, T + 0.017)], "matte", 0x2f6f9a, both=True)
        m.face([(x0 + 0.003, y0, T - 0.27), (x1 + 0.003, y1, T - 0.27), (x1 + 0.002, y1, T - 0.2), (x0 + 0.002, y0, T - 0.2)], "matte", 0xe8c04a)
    z = T + 0.02
    TOMATO, ORANGE, LIME, ONION = 0xcf3a22, 0xe88a22, 0x7fa53a, 0xb5617a
    spots = [(0.22, -0.55, TOMATO), (0.22, -0.3, ORANGE), (0.22, -0.05, TOMATO), (0.22, 0.2, ONION), (-0.03, -0.5, LIME), (-0.03, -0.22, ONION), (-0.03, 0.05, ORANGE)]
    for x, y, c in spots if close else spots[::2]:
        heap(m, x, y, z, 0.042, c, 10 if (x + y) % 0.5 < 0.25 else 4, close)
    # Bananas and cabbages at the end.
    if close:
        for j in range(3):
            for i in range(6):
                a = i * 0.16 - 0.4
                y, x = 0.42 + j * 0.02 + i * 0.028, 0.06 + j * 0.13
                m.sweep([(x - 0.09, y, z + 0.01), (x - 0.03, y + 0.01, z + 0.055), (x + 0.04, y + 0.01, z + 0.055), (x + 0.09, y, z + 0.015)], [0.008, 0.018, 0.018, 0.007], "matte", 0xe6c23a, sides=5)
    else:
        m.box((0.18, 0.5, z + 0.03), (0.4, 0.2, 0.06), "matte", 0xe6c23a)
    for i, (x, y) in enumerate(((-0.1, 0.62), (-0.1, 0.42), (-0.12, 0.27))):
        m.lathe([(0, 0), (0.075, 0.03), (0.09, 0.08), (0.06, 0.14), (0, 0.155)], "matte", [0x86a857, 0x769a4a, 0x91b065][i], at=(x, y, z), sides=9 if close else 5)
    # Crates and a stool behind.
    for x, y, t in ((-0.55, 0.5, 0.2), (-0.5, -0.62, -0.1)):
        m.box((x, y, 0.15), (0.36, 0.5, 0.28), "matte", shade(WOOD, 1.1), turn=(0, 0, t), bevel=b)
        if close:
            for h in (0.07, 0.16, 0.25):
                m.box((x, y, h), (0.372, 0.512, 0.02), "matte", shade(WOOD, 0.62), turn=(0, 0, t))
    m.lathe([(0.15, 0.0), (0.12, 0.38), (0.16, 0.4), (0.16, 0.43), (0, 0.44)], "matte", 0xe8e2d2, at=(-0.62, -0.05, 0), sides=14 if close else 6)
    # Umbrella: eight panels in the colour of the prop and white, a little askew.
    n = 8
    R, H = 0.97, 2.12
    ux, uy = -0.28, 0.0
    m.lathe([(0.17, 0), (0.17, 0.09), (0.05, 0.11)], "concrete", 0xaaa396, at=(ux, uy, 0), sides=12 if close else 6)
    m.tube((ux, uy, 0.08), (ux, uy, H + 0.42), 0.019, "metal", 0xc9c4b8, sides=8 if close else 3)
    lean = lambda x, y, z: (ux + 0.18 + x, uy + y, z + 0.05 * x)
    P = lambda i, r, z: lean(r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z)
    top = lean(-0.18, 0, H + 0.42)
    for i in range(n):
        mat, c = ("body", 0xffffff) if i % 2 == 0 else ("matte", 0xf1ecdf)
        j = i + 1
        rings = [(0.5, H + 0.27), (R, H)] if close else [(R, H)]
        prev = None
        for r, zz in rings:
            a, bb = P(i, r, zz), P(j, r, zz)
            if prev is None:
                m.face([a, bb, top], mat, c)
                m.face([top, bb, a], mat, shade(c, 0.6))
            else:
                m.face([a, bb, prev[1], prev[0]], mat, c)
                m.face([prev[0], prev[1], bb, a], mat, shade(c, 0.6))
            prev = (a, bb)
        a, bb = P(i, R, H), P(j, R, H)
        lo = lambda q: (q[0], q[1], q[2] - 0.13)
        m.face([lo(a), lo(bb), bb, a], mat, shade(c, 0.92), both=True)
        if close:
            m.tube(P(i, R, H - 0.01), lean(-0.18, 0, H + 0.36), 0.006, "metal", 0x9a958a, sides=3, caps=False)
    m.join(seated(close), at=(-0.66, -0.08, 0), turn=(0, 0, 0.15))
    return finish(m, earth=0.45, high=0.35, reach=0.6, strength=0.5)


far = Kit()
far.box((0.05, 0, 0.5), (0.66, 1.5, 0.36), "matte", 0x39617c)
far.box((-0.55, 0.0, 0.18), (0.34, 1.4, 0.34), "matte", shade(WOOD, 0.8))
for i in range(8):
    a, b = i / 8 * math.tau, (i + 1) / 8 * math.tau
    far.face([(-0.1 + 0.97 * math.cos(a), 0.97 * math.sin(a), 2.05), (-0.1 + 0.97 * math.cos(b), 0.97 * math.sin(b), 2.05), (-0.28, 0, 2.54)], "body" if i % 2 == 0 else "matte", 0xffffff if i % 2 == 0 else 0xf1ecdf, both=True)
far.box((-0.62, -0.08, 0.68), (0.24, 0.36, 0.6), "matte", 0xbd8f72).box((-0.65, -0.08, 1.2), (0.18, 0.18, 0.24), "matte", 0x9a6a30)
far.tube((-0.28, 0, 0), (-0.28, 0, 2.5), 0.02, "metal", 0xc9c4b8, sides=3, caps=False)
save("street", "street_vendor", close=vendor(True), near=vendor(False), far=far)
