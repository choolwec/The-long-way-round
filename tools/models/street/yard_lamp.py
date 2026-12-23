"""Park lamp, 3.6 m high: a fluted iron post and a round lantern that glows at night."""
from yard_common import *

IRON = 0x2f3f3a


def build(q):
    m = Kit()
    n = (3, 4, 14)[q]
    if q == 2:
        m.lathe([(0.19, 0), (0.19, 0.08), (0.15, 0.12), (0.13, 0.5), (0.15, 0.55), (0.1, 0.62), (0.06, 0.75), (0.05, 1.6), (0.075, 1.63), (0.075, 1.67), (0.048, 1.7), (0.042, 2.85), (0.08, 2.9), (0.05, 2.96), (0.12, 3.06)], "metal", IRON, sides=n)
    elif q:
        m.lathe([(0.17, 0), (0.13, 0.52), (0.05, 0.72), (0.05, 3.06)], "metal", IRON, sides=n)
    else:
        m.tube((0, 0, 0), (0, 0, 3.06), 0.07, "metal", IRON, sides=3, caps=False)
    m.lathe([(0.11, 3.06), (0.19, 3.16), (0.215, 3.28), (0.19, 3.4), (0.12, 3.47)] if q == 2 else [(0.1, 3.06), (0.215, 3.27), (0.15, 3.47)] if q else [(0.17, 3.06), (0.2, 3.46)], "lamp", 0xf6e6bc, sides=n)
    m.lathe([(0.12, 3.44), (0.25, 3.46), (0.2, 3.52), (0.06, 3.6), (0.03, 3.68), (0, 3.7)] if q == 2 else [(0.25, 3.45), (0, 3.7)], "metal", IRON, sides=n)
    if q == 2:
        for i in range(4):
            a = i / 4 * math.tau
            m.sweep([(0.12 * math.cos(a), 0.12 * math.sin(a), 3.05), (0.225 * math.cos(a), 0.225 * math.sin(a), 3.2), (0.225 * math.cos(a), 0.225 * math.sin(a), 3.36), (0.13 * math.cos(a), 0.13 * math.sin(a), 3.46)], 0.009, "metal", IRON, sides=4)
        m.tube((0, -0.32, 2.72), (0, 0.32, 2.72), 0.016, "metal", IRON, sides=6)
        for s in (1, -1):
            m.lathe([(0, -0.03), (0.03, 0), (0, 0.03)], "metal", IRON, at=(0, s * 0.33, 2.72), sides=8)
    return m


finish("yard_lamp", build, near=46, far=16, dust=0.3)
