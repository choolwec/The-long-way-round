"""Traffic cone. Replaces the built-in one, because its file is named after it."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *

ORANGE, WHITE, BLACK = 0xe8641c, 0xe9e7df, 0x2b2b2d


def cone(sides, base):
    m = Kit()
    if base:
        m.box((0, 0, 0.025), (0.42, 0.42, 0.05), "matte", BLACK, bevel=0.015)
    else:
        m.box((0, 0, 0.025), (0.42, 0.42, 0.05), "matte", BLACK)
    r = lambda z: 0.15 - (z - 0.05) * 0.165
    for a, b, c in [(0.05, 0.27, ORANGE), (0.27, 0.42, WHITE), (0.42, 0.55, ORANGE), (0.55, 0.64, WHITE), (0.64, 0.74, ORANGE)]:
        m.lathe([(r(a), a), (r(b), b)], "matte", c, sides=sides)
    m.lathe([(r(0.74), 0.74), (r(0.74) - 0.012, 0.75), (r(0.74) - 0.016, 0.70), (0, 0.69)], "matte", shade(ORANGE, 0.6), sides=sides)
    return m


def near():
    m = Kit()
    for a, b, c in [((0.21, 0), (0.21, 0.05), BLACK), ((0.21, 0.05), (0, 0.05), BLACK)]:
        m.lathe([(a[0] * 1.414, a[1]), (b[0] * 1.414, b[1])], "matte", c, turn=(0, 0, math.pi / 4), sides=4)
    r = lambda z: 0.15 - (z - 0.05) * 0.165
    for a, b, c in [(0.05, 0.27, ORANGE), (0.27, 0.42, WHITE), (0.42, 0.55, ORANGE), (0.55, 0.64, WHITE), (0.64, 0.75, ORANGE)]:
        m.lathe([(r(a), a), (r(b), b)], "matte", c, sides=6)
    return m


far = Kit()
far.box((0, 0, 0.02), (0.42, 0.42, 0.04), "matte", BLACK)
far.lathe([(0.15, 0.04), (0.10, 0.36)], "matte", ORANGE, sides=5).lathe([(0.10, 0.36), (0.0, 0.75)], "matte", WHITE, sides=5)
save("street", "cone", close=cone(28, True).occlude(), near=near().occlude(), far=far)
