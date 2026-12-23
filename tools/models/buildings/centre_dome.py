"""A shallow ribbed dome with a lantern for a round tower: 20 m across, 9 m high, to be stretched. The shell takes the colour it is given."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


R, Z0, H = 10.0, 1.2, 5.4


def build(n, steps, ribs, fine):
    m = Kit()
    m.lathe([(R, 0), (R, Z0 - 0.3), (R + 0.35, Z0 - 0.2), (R + 0.35, Z0)] if fine else [(R + 0.1, 0), (R + 0.3, Z0)], "body", 0xf6f6f2, sides=n)
    prof = [((R + 0.35 * (i == 0)) * math.cos(math.pi / 2 * i / steps * 0.9), Z0 + H * math.sin(math.pi / 2 * i / steps * 0.9)) for i in range(steps + 1)]
    m.lathe(prof, "body", 0xc4c4c0, sides=n)
    for i in range(ribs):
        a = (i + 0.5) / ribs * math.tau
        p = [Vector((r * math.cos(a), r * math.sin(a), z + 0.05)) for r, z in prof]
        if fine:
            m.sweep(p, 0.13, "body", 0xffffff, sides=4)
        else:
            for u, v in zip(p, p[1:]):
                flat(m, u, v, 0.3, (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.8), "body", 0xffffff)
    # Lantern, spike and lamp.
    r, z = prof[-1][0], prof[-1][1]
    k = max(5, n // 3)
    m.lathe([(r * 1.05, z - 0.1), (r * 1.05, z + 1.1)], "lamp", 0x6e6654, sides=k)
    m.lathe([(r * 1.3, z + 1.1), (0, z + 2.1)], "body", 0xe4e4e0, sides=k)
    if fine:
        m.tube((0, 0, z + 1.9), (0, 0, z + 5.2), 0.09, "metal", STEEL, sides=6)
        m.lathe([(0, z + 5.1), (0.16, z + 5.3), (0, z + 5.5)], "lamp", 0xff2a18, sides=6)
    else:
        strip(m, (0, 0, z + 1.9), (0, 0, z + 5.2), 0.18, "metal", STEEL)
    return m


save("buildings", "centre_dome", close=build(32, 8, 16, True), near=build(14, 4, 7, False), far=build(7, 1, 0, False))
