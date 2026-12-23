"""Farm tractor, 3.8 m long. Bonnet and mudguards take the colour given by the game."""
from yard_common import *

DARK = 0x2a2b2d


def tyre(m, x, y, r, wide, q, lugs):
    n = (7, 11, 26)[q]
    prof = [(r * 0.56, -wide / 2 + 0.03), (r * 0.88, -wide / 2), (r, -wide / 2 + 0.05), (r, wide / 2 - 0.05), (r * 0.88, wide / 2), (r * 0.56, wide / 2 - 0.03)] if q == 2 else [(r * 0.6, -wide / 2), (r, -wide / 2 * 0.85), (r, wide / 2 * 0.85), (r * 0.6, wide / 2)] if q else [(r, -wide / 2), (r, wide / 2)]
    m.lathe(prof, "matte", DARK, at=(x, y, r), turn=(math.pi / 2, 0, 0), sides=n)
    s = 1 if y > 0 else -1
    for t in (1, -1):
        m.tube((x, y + t * wide * 0.28, r), (x, y + t * wide * 0.33, r), r * 0.6, "matte", 0xd9c04a, sides=n if q == 2 else 8)
    if q == 2:
        for i in range(lugs):
            for t in (1, -1):
                a = (i + (0.5 if t > 0 else 0)) / lugs * math.tau
                m.box((x + (r + 0.012) * math.cos(a), y + t * wide * 0.23, r + (r + 0.012) * math.sin(a)), (0.05, wide * 0.5, 0.05), "matte", 0x232426, turn=(0, -a, 0))
        m.tube((x, y + s * wide * 0.3, r), (x, y + s * wide * 0.42, r), r * 0.18, "metal", STEEL, sides=10)


def simple():
    m = Kit()
    for s in (1, -1):
        for x, y, r, h in ((-0.95, 0.78, 0.78, 0.42),):
            y0, y1 = s * y + h / 2, s * y - h / 2
            m.loft([[(x + r * math.cos(a), yy, r + r * math.sin(a)) for a in [i / 6 * math.tau for i in range(6)]] for yy in (y0, y1)], "matte", DARK)
        m.box((-0.95, s * 0.75, 1.5), (1.1, 0.5, 0.12), "body", 0xf0f0f0)
    m.box((1.15, 0, 0.45), (0.8, 1.5, 0.8), "matte", DARK, top=(0.6, 1))
    m.box((0.82, 0, 1.16), (1.35, 0.6, 0.6), "body", 0xffffff, top=(0.94, 0.8))
    m.box((-0.8, 0, 1.3), (0.4, 0.5, 0.4), "matte", DARK)
    m.box((-0.55, 0, 2.48), (1.5, 1.15, 0.07), "body", 0xf0f0f0)
    for s in (1, -1):
        strip(m, (-1.15, s * 0.46, 1.2), (-1.12, s * 0.46, 2.45), 0.07, "matte", DARK, out=(0, 1, 0))
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    for s in (1, -1):
        tyre(m, -0.95, s * 0.78, 0.78, 0.42, q, 16)
        tyre(m, 1.15, s * 0.66, 0.45, 0.24, q, 12)
    m.box((0.2, 0, 0.72), (2.4, 0.36, 0.36), "matte", 0x3c3f42)
    if q:
        m.box((1.15, 0, 0.47), (0.16, 1.2, 0.14), "matte", 0x3c3f42)
        m.box((-0.95, 0, 0.78), (0.3, 1.2, 0.3), "matte", 0x3c3f42)
    # Bonnet: rounded, a little lower in front.
    n = {2: 5, 1: 2, 0: 1}[q]
    def section(x, w, z0, z1):
        arc = [(w * math.cos(a), z1 - 0.14 + 0.14 * math.sin(a)) for a in [math.pi * i / (2 * n) for i in range(2 * n + 1)]] if q else [(w, z1), (-w, z1)]
        return [(x, -w, z0)] + [(x, y, z) for y, z in arc[::-1]] + [(x, w, z0)]
    m.loft([section(0.15, 0.31, 0.86, 1.5)[::-1], section(1.35, 0.28, 0.86, 1.42)[::-1], section(1.5, 0.25, 0.9, 1.34)[::-1]], "body", 0xffffff)
    if q:
        m.box((1.51, 0, 1.12), (0.03, 0.4, 0.38), "matte", DARK)
        for s in (1, -1):
            m.box((0.85, s * 0.292, 1.12), (0.75, 0.03, 0.3), "matte", 0x33363a)
            m.tube((1.48, s * 0.17, 1.12), (1.54, s * 0.17, 1.12), 0.07, "headlamp", 0xf2ead2, sides=10 if q == 2 else 5)
    m.tube((0.75, 0.2, 1.4), (0.75, 0.2, 2.15), 0.04, "metal", 0x55504a, sides=(3, 5, 10)[q])
    # Mudguards.
    for s in (1, -1):
        k = (2, 4, 10)[q]
        pts = [(-0.95 + 0.86 * math.cos(a), 0.78 + 0.86 * math.sin(a)) for a in [0.35 + 2.1 * i / k for i in range(k + 1)]]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            y0, y1 = s * 0.5, s * 0.99
            ps = [(x0, y0, z0), (x0, y1, z0), (x1, y1, z1), (x1, y0, z1)]
            m.face(ps if s < 0 else ps[::-1], "body", 0xf4f4f4, both=q > 0) if q else m.face(ps[::-1] if s > 0 else ps, "body", 0xf4f4f4, both=True)
        if q:
            m.face([(-0.95, s * 0.5, 0.8)] + [(x, s * 0.5, z) for x, z in pts], "body", 0xe0e0e0, both=True)
    # Seat, wheel, roll bar and a canopy.
    slab(m, (-0.75, 0, 1.2), (0.45, 0.5, 0.12), "matte", DARK, q, 0.04)
    if q:
        slab(m, (-0.98, 0, 1.42), (0.1, 0.48, 0.4), "matte", DARK, q, 0.04, turn=(0, -0.15, 0))
        m.box((-0.2, 0, 0.92), (0.8, 0.9, 0.05), "matte", 0x3c3f42)
        m.tube((0.1, 0, 1.3), (-0.2, 0, 1.62), 0.025, "matte", DARK, sides=6 if q == 2 else 3)
        m.lathe([(0.17, -0.018), (0.2, 0), (0.17, 0.018)], "matte", DARK, at=(-0.2, 0, 1.62), turn=(0, -0.75, 0), sides=18 if q == 2 else 7)
    for s in (1, -1):
        for x in (-1.15, 0.05) if q else (-1.15,):
            rod(m, (x, s * 0.46, 1.0), (x * 0.97, s * 0.46, 2.45), 0.035, "matte", 0x3c3f42, q, sides=(3, 4, 8))
    slab(m, (-0.55, 0, 2.48), (1.5, 1.15, 0.07), "body", 0xf0f0f0, q, 0.03)
    if q == 2:
        # Hitch at the back.
        for s in (1, -1):
            m.tube((-1.2, s * 0.2, 0.75), (-1.95, s * 0.35, 0.5), 0.035, "metal", STEEL, sides=6)
        m.tube((-1.2, 0, 1.0), (-1.95, 0, 0.95), 0.03, "metal", STEEL, sides=6)
        m.box((-1.45, 0, 0.5), (0.5, 0.08, 0.05), "metal", STEEL)
    elif q:
        m.tube((-1.2, 0.2, 0.75), (-1.9, 0.3, 0.55), 0.04, "metal", STEEL, sides=3)
        m.tube((-1.2, -0.2, 0.75), (-1.9, -0.3, 0.55), 0.04, "metal", STEEL, sides=3)
    return m


finish("yard_tractor", build, foot=0.6, dust=0.5)
