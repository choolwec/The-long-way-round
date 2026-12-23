"""Square concrete planter with a clipped shrub and trailing flowers. The flowers take the colour given by the game."""
from yard_common import *


def build(q):
    m = Kit()
    c = 0xb9b2a6
    if q:
        slab(m, (0, 0, 0.05), (1.1, 1.1, 0.1), "concrete", shade(c, 0.8), q, 0.01)
        slab(m, (0, 0, 0.33), (1.16, 1.16, 0.48), "concrete", c, q, 0.02, top=(1.15, 1.15))
        slab(m, (0, 0, 0.6), (1.44, 1.44, 0.1), "concrete", c, q, 0.02)
    else:
        m.box((0, 0, 0.325), (1.2, 1.2, 0.65), "concrete", c, top=(1.2, 1.2))
    m.box((0, 0, 0.652), (1.22, 1.22, 0.01), "dirt" if q else "matte", 0x4c382a if q else 0x6d8a3c)
    if q:
        bush(m, (0, 0, 0.62), 0.48, q, 0x4e6d30, squash=1.15)
    else:
        m.lathe([(0.45, 0.62), (0.52, 1.0), (0, 1.38)], "matte", 0x55762f, sides=5)
    k = (0, 10, 44)[q]
    for i in range(k):
        a = i / k * math.tau
        e = 0.6 / max(abs(math.cos(a)), abs(math.sin(a)))
        r = min(e, 0.78) * (0.93 + 0.1 * bump((i, 0, 0), 0.7))
        x, y = r * math.cos(a), r * math.sin(a)
        flower(m, (x, y, 0.72 + 0.04 * bump((i, 2, 0), 0.7)), 0.17 if q == 1 else 0.075, q, "body" if i % 3 else "matte", 0xffffff if i % 3 else 0x6d8a3c, a)
        if q == 2:
            flower(m, (x * 0.86, y * 0.86, 0.71), 0.06, q, "matte", 0x5f7d36, a + 0.5)
    return m


finish("yard_planter", build, near=150, far=30, smooth=60, dust=0.3)
