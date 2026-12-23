"""Stove pipe through a roof, with a collar, a stay and a hat. Stands 1.05 m above the roof and 0.3 m below it."""
from home_parts import *


def pipe(lod):
    m = Kit()
    s = 14 if lod == 0 else 5
    m.lathe([(0.09, -0.3), (0.09, 0.45), (0.1, 0.46), (0.1, 0.5), (0.09, 0.51), (0.09, 0.86)] if lod == 0 else [(0.095, -0.3), (0.095, 0.86)], "metal", 0x77736c, sides=s)
    m.lathe([(0.2, 0.0), (0.12, 0.1), (0.09, 0.12)], "metal", 0x8f8d84, sides=s)
    m.lathe([(0.19, 0.93), (0.02, 1.05), (0, 1.05)], "metal", 0x86837b, sides=s)
    if lod == 0:
        m.lathe([(0, 0.935), (0.19, 0.928)], "matte", 0x2a2826, sides=s)
        m.lathe([(0.075, 0.86), (0.07, 0.7)], "matte", 0x1d1c1b, sides=s)
        for i in range(3):
            a = i * math.tau / 3
            m.box((0.092 * math.cos(a), 0.092 * math.sin(a), 0.9), (0.006, 0.025, 0.12), "metal", 0x86837b, turn=(0, 0, a))
        m.tube((0.09, 0, 0.62), (0.36, 0.12, 0.0), 0.006, "metal", STEEL, sides=4)
        m.tube((-0.05, 0.08, 0.62), (-0.24, 0.3, 0.0), 0.006, "metal", STEEL, sides=4)

    def fn(p, n, c, k):
        c = mix(c, 0x2b2725, 0.75 * max(0, (p.z - 0.45) / 0.6))
        return mix(c, RUST, 0.5 * max(0, n3(p, 5.0) - 0.45) * 2)
    return m.occlude(0.4, 0.4, ground=False).paint(fn)


far = Kit().lathe([(0.1, -0.3), (0.1, 0.9)], "metal", 0x57534d, sides=3).lathe([(0.2, 0.92), (0, 1.05)], "metal", 0x5c5852, sides=3)
save("buildings", "home_stovepipe", close=pipe(0), near=pipe(1), far=far)
