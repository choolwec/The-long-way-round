"""Satellite dish on a wall bracket. The wall is at x = 0, and the dish looks up and along +x."""
from home_parts import *


def dish():
    m = Kit()
    n, rings = (20, 4)
    d = Kit()
    prof = [(0.42 * i / rings, 0.12 * (i / rings) ** 2) for i in range(rings + 1)]
    d.lathe(prof, "matte", 0xd9dcda, sides=n)
    d.lathe([(r, z - 0.012) for r, z in prof][::-1], "matte", 0xa9adac, sides=n)
    d.lathe([(0.42, 0.105), (0.43, 0.112), (0.42, 0.122)], "matte", 0xeceeec, sides=n)
    # The arm with its receiver.
    d.sweep([(0, -0.4, 0.08), (0, -0.46, 0.1), (0, -0.2, 0.42)], 0.013, "metal", STEEL, sides=6)
    d.tube((0, -0.23, 0.44), (0, -0.14, 0.37), 0.035, "matte", 0xc9ccca, sides=10)
    d.box((0, -0.25, 0.46), (0.06, 0.09, 0.05), "matte", 0x8c9294, bevel=0.01, steps=1)
    # The dish axis (its z) tilts to look 40 degrees up; local -y hangs down.
    m.join(d, at=(0.42, 0, 0.28), turn=(math.radians(50), 0, math.pi / 2))
    m.sweep([(0.0, 0, 0.0), (0.3, 0, 0.0), (0.36, 0, 0.06), (0.36, 0, 0.3)], 0.022, "metal", 0x8c9294, sides=8)
    m.box((0.012, 0, 0), (0.02, 0.16, 0.2), "metal", 0x8c9294, bevel=0.005, steps=1)
    m.tube((0.015, 0, -0.3), (0.28, 0, 0), 0.012, "metal", 0x8c9294, sides=6)
    m.sweep([(0.36, 0.02, 0.1), (0.2, 0.03, -0.12), (0.03, 0.04, -0.12), (0.02, 0.04, -0.3)], 0.007, "matte", 0x222222, sides=4)
    return m.occlude(0.4, 0.4, ground=False)


def near():
    m, d = Kit(), Kit()
    d.lathe([(0, 0), (0.43, 0.12)], "matte", 0xd9dcda, sides=8)
    d.lathe([(0.43, 0.11), (0, -0.01)], "matte", 0xa9adac, sides=8)
    strip(d, (0, -0.42, 0.09), (0, -0.18, 0.42), (0.05, 0, 0), "metal", STEEL)
    m.join(d, at=(0.42, 0, 0.28), turn=(math.radians(50), 0, math.pi / 2))
    strip(m, (0, 0, -0.03), (0.38, 0, 0.0), (0, 0, 0.2), "metal", 0x8c9294)
    return m.occlude(0.4, 0.4, ground=False)


def far():
    m = Kit()
    pts = [(0.52 - 0.27 * math.sin(a), 0.42 * math.cos(a), 0.3 + 0.32 * math.sin(a)) for a in [i / 6 * math.tau for i in range(6)]]
    m.face(pts, "matte", 0xd4d7d5, both=True)
    return strip(m, (0, 0, -0.05), (0.42, 0, -0.05), (0, 0, 0.1), "metal", 0x8c9294)


save("buildings", "home_dish", close=dish(), near=near(), far=far())
