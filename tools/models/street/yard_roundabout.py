"""Children's roundabout: a round deck with rails to hold. Part of the deck takes the colour given by the game."""
from yard_common import *

R = 1.35


def build(q):
    m = Kit()
    n = (8, 16, 32)[q]
    z = 0.34
    m.lathe([(R * 0.94, z - 0.09), (R, z - 0.06), (R, z), (R * 0.97, z + 0.015)] if q else [(R, z - 0.09), (R, z)], "metal", 0xb8bcbc, sides=n)
    if q:
        m.lathe([(0.0, z - 0.10), (R * 0.94, z - 0.09)][::-1], "matte", 0x33363a, sides=n)
        m.lathe([(0.35, 0), (0.3, 0.12), (0.16, 0.2), (0.16, z)], "metal", STEEL, sides=max(8, n // 2))
    cols = [("body", 0xffffff), ("matte", 0xe8dfc8)]
    top = z + (0.015 if q else 0)
    for i in range(n):
        a, b = i / n * math.tau, (i + 1) / n * math.tau
        mat, c = cols[i * 8 // n % 2]
        m.face([(0, 0, top), (R * 0.97 * math.cos(a), R * 0.97 * math.sin(a), top), (R * 0.97 * math.cos(b), R * 0.97 * math.sin(b), top)], mat, c)
    # Rails: from the hub post, out and down to the rim.
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 8
        c, s = math.cos(a), math.sin(a)
        pts = [(0.05, 0.98), (0.7, 1.0), (1.0, 0.96), (1.14, 0.84), (1.18, 0.6), (1.18, z)] if q == 2 else [(0.0, 0.98), (1.05, 0.96), (1.18, 0.8), (1.18, z)] if q else [(0.0, 0.98), (1.18, 0.9), (1.18, z)]
        path = [(r * c, r * s, h) for r, h in pts]
        if q == 2:
            m.sweep(path, 0.024, "metal", 0xd2d4d2, sides=8)
        else:
            for u, v in zip(path, path[1:]):
                rod(m, u, v, 0.03, "metal", 0xd2d4d2, q, sides=(3, 4, 8))
    rod(m, (0, 0, z), (0, 0, 1.03), 0.06, "matte", 0xe2b12e, q, sides=(3, 6, 14), caps=True)
    if q:
        # Feet wear a ring round it.
        ring = 24 if q == 2 else 12
        for i in range(ring):
            a, b = i / ring * math.tau, (i + 1) / ring * math.tau
            o = lambda t: R + 0.42 + 0.1 * bump((math.cos(t), math.sin(t), 1), 0.5)
            m.face([(R * 0.8 * math.cos(a), R * 0.8 * math.sin(a), 0.012), (o(a) * math.cos(a), o(a) * math.sin(a), 0.012), (o(b) * math.cos(b), o(b) * math.sin(b), 0.012), (R * 0.8 * math.cos(b), R * 0.8 * math.sin(b), 0.012)], "dirt", 0x93754e)
    return m


finish("yard_roundabout", build, near=210, far=36, dust=0.3)
