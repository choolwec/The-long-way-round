"""Outdoor unit of an air conditioner on wall brackets. The wall is at x = 0."""
from home_parts import *

X, W, H = 0.42, 0.86, 0.6


def unit(lod):
    m = Kit()
    m.box((X - 0.13, 0, 0.36), (0.32, W, H), "matte", 0xd8d6cc, bevel=0.025 if lod == 0 else 0, steps=2)
    x = X + 0.032
    if lod == 0:
        # Fan behind rings of wire.
        m.lathe([(0.24, 0), (0.24, 0.012), (0.225, 0.012), (0.0, 0.002)], "matte", 0x24282a, at=(x - 0.004, -0.12, 0.36), turn=(0, math.pi / 2, 0), sides=24)
        for i in range(5):
            a = i / 5 * math.tau
            m.box((x + 0.006, -0.12 + 0.11 * math.cos(a), 0.36 + 0.11 * math.sin(a)), (0.004, 0.2, 0.08), "matte", 0x50575a, turn=(a, 0, 0))
        for r in (0.05, 0.1, 0.15, 0.2, 0.24):
            m.lathe([(r - 0.005, 0.018), (r, 0.024), (r + 0.005, 0.018)], "metal", 0xb9bcb8, at=(x, -0.12, 0.36), turn=(0, math.pi / 2, 0), sides=20)
        for i in range(4):
            m.box((x + 0.02, -0.12, 0.36), (0.006, 0.48, 0.01), "metal", 0xb9bcb8, turn=(i * math.pi / 4, 0, 0))
        for i in range(8):
            m.box((x, 0.29, 0.18 + i * 0.05), (0.012, 0.2, 0.02), "matte", 0x8f918a)
    else:
        m.face([(x, -0.12 + 0.23 * math.cos(i / 8 * math.tau), 0.36 + 0.23 * math.sin(i / 8 * math.tau)) for i in range(8)], "matte", 0x35393b)
        m.face([(x, 0.2, 0.16), (x, 0.38, 0.16), (x, 0.38, 0.56), (x, 0.2, 0.56)], "matte", 0xa4a69e)
    for y in (-0.3, 0.3):
        slab(m, (0, y - 0.02, 0.0), (X + 0.04, y + 0.02, 0.05), "metal", 0x6b6f70)
        if lod == 0:
            slab(m, (0, y - 0.02, -0.28), (0.03, y + 0.02, 0.0), "metal", 0x6b6f70)
            m.tube((0.02, y, -0.24), (X - 0.05, y, 0.0), 0.012, "metal", 0x6b6f70, sides=5)
    if lod == 0:
        for q in (0, 0.05):
            m.sweep([(X - 0.2, 0.42, 0.2 + q), (X - 0.2, 0.46, 0.2 + q), (0.05, 0.44 + q, 0.12), (0.03, 0.44 + q, -0.04)], 0.014, "matte", 0xe0ddd2, sides=5)
    m.occlude(0.5, 0.4, ground=False)
    return m.paint(lambda p, n, c, k: mix(c, 0x7a6a58, 0.35 * max(0, n3(p, 6.0) - 0.4) + 0.25 * max(0, 0.25 - p.z)))


far = Kit()
slab(far, (0, -W / 2, 0.06), (X + 0.03, W / 2, 0.66), "matte", 0xc4c2b8)
far.face([(X + 0.04, -0.34, 0.14), (X + 0.04, 0.1, 0.14), (X + 0.04, 0.1, 0.58), (X + 0.04, -0.34, 0.58)], "matte", 0x4c5052)
save("buildings", "home_aircon", close=unit(0), near=unit(1), far=far)
