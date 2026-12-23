"""Water for the day: a blue drum with a tap, a bucket with its lid, a yellow can and a basin on a stone. 1.7 m along y; the wall is at x = 0."""
from home_parts import *


def can(m, at, turn, lod):
    k = Kit()
    if lod == 0:
        k.box((0, 0, 0.17), (0.17, 0.28, 0.34), "matte", 0xd8a83a, bevel=0.03, steps=2)
        k.box((0, 0.02, 0.375), (0.05, 0.2, 0.035), "matte", 0xd8a83a, bevel=0.012, steps=1)
        for y in (-0.07, 0.11):
            k.box((0, y, 0.35), (0.05, 0.035, 0.05), "matte", 0xd8a83a)
        k.lathe([(0.03, 0), (0.03, 0.05), (0.035, 0.05), (0.035, 0.08), (0, 0.08)], "matte", 0xa03a2c, at=(0, -0.11, 0.34), sides=10)
        for s in (1, -1):
            k.box((s * 0.086, 0, 0.17), (0.01, 0.17, 0.2), "matte", 0xc89a32, bevel=0.004, steps=1)
    else:
        slab(k, (-0.085, -0.14, 0), (0.085, 0.14, 0.34), "matte", 0xd8a83a, "u")
        slab(k, (-0.03, -0.12, 0.34), (0.03, 0.1, 0.4), "matte", 0xb88a2c, "u")
    m.join(k, at=at, turn=(0, 0, turn))


def water(lod):
    m = Kit()
    n = 20 if lod == 0 else 7
    # Drum on two blocks.
    z = 0.2
    for y in (-0.62, -0.3):
        m.box((0.4, y, 0.1), (0.4, 0.16, 0.2), "concrete", 0xaaa294, bevel=0.012 if lod == 0 else 0, steps=1)
    prof = [(0, 0), (0.27, 0), (0.29, 0.02), (0.285, 0.27), (0.3, 0.29), (0.285, 0.31), (0.285, 0.57), (0.3, 0.59), (0.285, 0.61), (0.29, 0.86), (0.28, 0.88), (0.27, 0.86), (0, 0.865)]
    m.lathe(prof if lod == 0 else [(0.285, 0), (0.29, 0.87), (0, 0.87)], "matte", 0x2f62a0, at=(0.4, -0.46, z), sides=n)
    if lod == 0:
        m.lathe([(0.17, 0.868), (0.17, 0.9), (0, 0.905)], "matte", 0xd8d8d0, at=(0.4, -0.46, z), sides=16)
        m.tube((0.68, -0.46, z + 0.1), (0.76, -0.46, z + 0.1), 0.014, "metal", 0xb09048, sides=8)
        m.tube((0.75, -0.46, z + 0.11), (0.75, -0.46, z + 0.04), 0.012, "metal", 0xb09048, sides=8)
        m.box((0.735, -0.46, z + 0.135), (0.012, 0.07, 0.014), "metal", 0xb03a2c)
    # Bucket with a lid and a cup on it.
    b = (0.38, 0.12, 0)
    m.lathe([(0, 0), (0.13, 0), (0.165, 0.3), (0.175, 0.3), (0.175, 0.325), (0, 0.335)] if lod == 0 else [(0.13, 0), (0.17, 0.32), (0, 0.33)], "matte", 0xc8463a, at=b, sides=n)
    if lod == 0:
        m.sweep([(b[0], b[1] - 0.17, 0.3), (b[0] + 0.12, b[1] - 0.13, 0.2), (b[0] + 0.18, b[1], 0.16), (b[0] + 0.12, b[1] + 0.13, 0.2), (b[0], b[1] + 0.17, 0.3)], 0.006, "metal", STEEL, sides=5)
        m.lathe([(0.03, 0), (0.04, 0.08), (0.034, 0.08), (0.025, 0.01), (0, 0.01)], "metal", 0xd8d8d0, at=(b[0], b[1], 0.335), sides=10)
    can(m, (0.36, 0.52, 0), 0.25, lod)
    can(m, (0.62, 0.78, 0), -0.5, lod)
    # Basin on a flat stone, with washing-up drying on a rack of sticks.
    if lod == 0:
        m.lathe([(0, 0), (0.17, 0), (0.27, 0.13), (0.285, 0.135), (0.26, 0.13), (0.16, 0.02), (0, 0.02)], "matte", 0x4a9a72, at=(0.85, 0.1, 0.09), sides=18)
        m.lathe([(0.24, 0.1), (0, 0.105)], "glass", 0x4a6a74, at=(0.85, 0.1, 0.09), sides=18)
    else:
        m.lathe([(0.17, 0), (0.28, 0.135), (0, 0.1)], "matte", 0x4a9a72, at=(0.85, 0.1, 0.09), sides=6)
    m.lathe([(0.24, 0), (0.22, 0.09), (0, 0.092)], "concrete", 0x8f8578, at=(0.85, 0.1, 0), sides=7 if lod == 0 else 4)
    m.occlude(0.55, 0.5)
    return weather(m, 0.4, 0.25, 0.05)


far = Kit()
far.lathe([(0.29, 0.1), (0.29, 1.07), (0, 1.08)], "matte", 0x2f62a0, at=(0.4, -0.46, 0), sides=5)
far.lathe([(0.14, 0), (0.17, 0.33), (0, 0.33)], "matte", 0xb84a3e, at=(0.38, 0.12, 0), sides=4)
slab(far, (0.28, 0.38, 0), (0.45, 0.9, 0.36), "matte", 0xc89c38, "ub")
far.lathe([(0.2, 0), (0.28, 0.2), (0, 0.18)], "matte", 0x4a9a72, at=(0.85, 0.1, 0), sides=4)
save("buildings", "home_bucket", close=water(0), near=water(1), far=far)
