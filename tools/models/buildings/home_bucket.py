"""Water for the day: a blue drum with a tap, a bucket with its lid, a yellow can and a basin on a stone. 1.7 m along y; the wall is at x = 0."""
from home_parts import *


def can(m, at, turn):
    k = Kit()
    k.box((0, 0, 0.17), (0.17, 0.28, 0.34), "matte", 0xd8a83a, bevel=0.03, steps=2)
    k.box((0, 0.02, 0.375), (0.05, 0.2, 0.035), "matte", 0xd8a83a, bevel=0.012, steps=1)
    for y in (-0.07, 0.11):
        k.box((0, y, 0.35), (0.05, 0.035, 0.05), "matte", 0xd8a83a)
    k.lathe([(0.03, 0), (0.03, 0.05), (0.035, 0.05), (0.035, 0.08), (0, 0.08)], "matte", 0xa03a2c, at=(0, -0.11, 0.34), sides=10)
    for s in (1, -1):
        k.box((s * 0.086, 0, 0.17), (0.01, 0.17, 0.2), "matte", 0xc89a32, bevel=0.004, steps=1)
    m.join(k, at=at, turn=(0, 0, turn))


def water():
    m = Kit()
    n = 20
    # Drum on two blocks.
    z = 0.2
    for y in (-0.62, -0.3):
        m.box((0.4, y, 0.1), (0.4, 0.16, 0.2), "concrete", 0xaaa294, bevel=0.012, steps=1)
    prof = [(0, 0), (0.27, 0), (0.29, 0.02), (0.285, 0.27), (0.3, 0.29), (0.285, 0.31), (0.285, 0.57), (0.3, 0.59), (0.285, 0.61), (0.29, 0.86), (0.28, 0.88), (0.27, 0.86), (0, 0.865)]
    m.lathe(prof, "matte", 0x2f62a0, at=(0.4, -0.46, z), sides=n)
    m.lathe([(0.17, 0.868), (0.17, 0.9), (0, 0.905)], "matte", 0xd8d8d0, at=(0.4, -0.46, z), sides=16)
    m.tube((0.68, -0.46, z + 0.1), (0.76, -0.46, z + 0.1), 0.014, "metal", 0xb09048, sides=8)
    m.tube((0.75, -0.46, z + 0.11), (0.75, -0.46, z + 0.04), 0.012, "metal", 0xb09048, sides=8)
    m.box((0.735, -0.46, z + 0.135), (0.012, 0.07, 0.014), "metal", 0xb03a2c)
    # Bucket with a lid and a cup on it.
    b = (0.38, 0.12, 0)
    m.lathe([(0, 0), (0.13, 0), (0.165, 0.3), (0.175, 0.3), (0.175, 0.325), (0, 0.335)], "matte", 0xc8463a, at=b, sides=n)
    m.sweep([(b[0], b[1] - 0.17, 0.3), (b[0] + 0.12, b[1] - 0.13, 0.2), (b[0] + 0.18, b[1], 0.16), (b[0] + 0.12, b[1] + 0.13, 0.2), (b[0], b[1] + 0.17, 0.3)], 0.006, "metal", STEEL, sides=5)
    m.lathe([(0.03, 0), (0.04, 0.08), (0.034, 0.08), (0.025, 0.01), (0, 0.01)], "metal", 0xd8d8d0, at=(b[0], b[1], 0.335), sides=10)
    can(m, (0.36, 0.52, 0), 0.25)
    can(m, (0.62, 0.78, 0), -0.5)
    # Basin on a flat stone, with washing-up drying on a rack of sticks.
    m.lathe([(0, 0), (0.17, 0), (0.27, 0.13), (0.285, 0.135), (0.26, 0.13), (0.16, 0.02), (0, 0.02)], "matte", 0x4a9a72, at=(0.85, 0.1, 0.09), sides=18)
    m.lathe([(0.24, 0.1), (0, 0.105)], "glass", 0x4a6a74, at=(0.85, 0.1, 0.09), sides=18)
    m.lathe([(0.24, 0), (0.22, 0.09), (0, 0.092)], "concrete", 0x8f8578, at=(0.85, 0.1, 0), sides=7)
    m.occlude(0.55, 0.5)
    return weather(m, 0.4, 0.25, 0.05)


def near():
    m = slab(Kit(), (0.2, -0.7, 0), (0.6, -0.22, 0.2), "concrete", 0xaaa294, "but")
    barrel(m, [(0.285, 0.2), (0.29, 1.07)], "matte", 0x2f62a0, (0.4, -0.46, 0), 7)
    barrel(m, [(0.13, 0), (0.17, 0.33)], "matte", 0xc8463a, (0.38, 0.12, 0), 5)
    for x, y in ((0.36, 0.52), (0.62, 0.78)):
        slab(m, (x - 0.085, y - 0.14, 0), (x + 0.085, y + 0.14, 0.38), "matte", 0xd8a83a, "bu")
    barrel(m, [(0.2, 0), (0.28, 0.22)], "matte", 0x4a9a72, (0.85, 0.1, 0), 5, 0x4a7a74)
    return weather(m.occlude(0.55, 0.5), 0.4, 0.25, 0.05)


def far():
    m = barrel(Kit(), [(0.29, 0.1), (0.29, 1.08)], "matte", 0x2f62a0, (0.4, -0.46, 0), 5)
    barrel(m, [(0.14, 0), (0.17, 0.33)], "matte", 0xb84a3e, (0.38, 0.12, 0), 3)
    slab(m, (0.28, 0.38, 0), (0.45, 0.9, 0.36), "matte", 0xc89c38, "ub")
    return m.face([(0.6, -0.15, 0.15), (1.1, -0.15, 0.15), (1.1, 0.35, 0.15), (0.6, 0.35, 0.15)], "matte", 0x4a9a72)


save("buildings", "home_bucket", close=water(), near=near(), far=far())
