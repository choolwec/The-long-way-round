"""Concrete trough with shrubs and flowers, 1.5 m along x."""
import random
from street_common import *

GREY = 0xc2b8a6


def leaf(m, p, d, long, wide, col):
    """A folded leaf from p along d."""
    d = Vector(d).normalized()
    s = d.cross(Vector((0, 0, 1))).normalized() * wide
    p = Vector(p)
    mid, tip = p + d * long * 0.5, p + d * long - Vector((0, 0, long * 0.18))
    up = Vector((0, 0, wide * 0.35))
    m.face([p, mid - s + up, tip], "matte", col, both=True)
    m.face([p, tip, mid + s + up], "matte", shade(col, 0.86), both=True)


def planter(level):
    c = level == "close"
    m = Kit()
    if level == "far":
        m.box((0, 0, 0.25), (1.5, 0.5, 0.5), "concrete", GREY, top=(1, 1.08))
        m.lathe([(0.3, 0.5), (0.36, 0.68), (0.0, 0.88)], "matte", 0x5a7a35, at=(-0.36, 0, 0), sides=5)
        m.lathe([(0.3, 0.5), (0.36, 0.68), (0.0, 0.82)], "matte", 0xa8483f, at=(0.36, 0, 0), sides=5)
        return m
    b = 0.02 if c else 0
    m.box((0, 0, 0.27), (1.5, 0.5, 0.46), "concrete", GREY, bevel=b, top=(1.03, 1.1))
    for x in (-0.55, 0.55):
        m.box((x, 0, 0.03), (0.18, 0.4, 0.06), "concrete", shade(GREY, 0.7))
    m.box((0, 0, 0.495), (1.42, 0.47, 0.04), "dirt", 0x5a3f2b)
    r = random.Random(4)
    for k in range(9 if c else 5):
        x = -0.6 + 1.2 * k / (8 if c else 4)
        y = r.uniform(-0.08, 0.08)
        green = [0x567a34, 0x6d8c3e, 0x47692f][k % 3]
        for i in range(15 if c else 6):
            a = i * 2.4 + k
            up = r.uniform(0.25, 1.5)
            leaf(m, (x, y, 0.48), (math.cos(a), math.sin(a), up), r.uniform(0.24, 0.4), 0.05 if c else 0.075, shade(green, r.uniform(0.85, 1.15)))
        # Flowers on some.
        if k % 2 == 0:
            col = [0xd8456a, 0xe8b52f, 0xe86a2f][k // 2 % 3]
            for i in range(7 if c else 2):
                p = Vector((x + r.uniform(-0.14, 0.14), y + r.uniform(-0.15, 0.15), 0.78 + r.uniform(-0.09, 0.09)))
                m.lathe([(0.0, -0.015), (0.045 if c else 0.07, 0.02), (0.0, 0.03)], "matte", col, at=p, turn=(r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 0), sides=6 if c else 4)
    return finish(m, earth=0.55, high=0.4, reach=0.4)


save("street", "street_planter", close=planter("close"), near=planter("near"), far=planter("far"))
