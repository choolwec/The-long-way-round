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


def planter():
    m = Kit()
    b = 0.02
    m.box((0, 0, 0.27), (1.5, 0.5, 0.46), "concrete", GREY, bevel=b, top=(1.03, 1.1))
    for x in (-0.55, 0.55):
        m.box((x, 0, 0.03), (0.18, 0.4, 0.06), "concrete", shade(GREY, 0.7))
    m.box((0, 0, 0.495), (1.42, 0.47, 0.04), "dirt", 0x5a3f2b)
    r = random.Random(4)
    for k in range(9):
        x = -0.6 + 1.2 * k / (8)
        y = r.uniform(-0.08, 0.08)
        green = [0x567a34, 0x6d8c3e, 0x47692f][k % 3]
        for i in range(15):
            a = i * 2.4 + k
            up = r.uniform(0.25, 1.5)
            leaf(m, (x, y, 0.48), (math.cos(a), math.sin(a), up), r.uniform(0.24, 0.4), 0.05, shade(green, r.uniform(0.85, 1.15)))
        # Flowers on some.
        if k % 2 == 0:
            col = [0xd8456a, 0xe8b52f, 0xe86a2f][k // 2 % 3]
            for i in range(7):
                p = Vector((x + r.uniform(-0.14, 0.14), y + r.uniform(-0.15, 0.15), 0.78 + r.uniform(-0.09, 0.09)))
                m.lathe([(0.0, -0.015), (0.045, 0.02), (0.0, 0.03)], "matte", col, at=p, turn=(r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 0), sides=6)
    return finish(m, earth=0.55, high=0.4, reach=0.4)


def light(rich):
    m = Kit()
    hull(m, (0, 0, 0.25), (1.5, 0.5, 0.5), "concrete", GREY, "xXyYZ", top=(1.03, 1.1))
    r = random.Random(4)
    for k, x in enumerate((-0.42, 0.02, 0.45) if rich else (-0.36, 0.36)):
        green = [0x567a34, 0x6d8c3e, 0x47692f][k]
        flower = [0xd8456a, 0xe8b52f, 0xe86a2f][k]
        if not rich:
            m.lathe([(0.33, 0.5), (0, 0.84)], "matte", shade(mix(green, flower, 0.12), 0.7), at=(x, 0, 0), sides=5)
            continue
        m.lathe([(0.24, 0.5), (0.27, 0.62), (0, 0.76)], "matte", shade(green, 0.55), at=(x, 0, 0), sides=5)
        for i in range(4):
            # Leaves that stick out of the heap, and flowers on top of it.
            a = i * 1.57 + k
            c, s = math.cos(a), math.sin(a)
            m.face([(x + c * 0.12 - s * 0.07, s * 0.12 + c * 0.07, 0.6), (x + c * 0.12 + s * 0.07, s * 0.12 - c * 0.07, 0.6), (x + c * 0.36, s * 0.32, 0.78)], "matte", shade(green, 0.7), both=True)
        for i in range(5):
            p = (x + r.uniform(-0.21, 0.21), r.uniform(-0.2, 0.2), r.uniform(0.74, 0.86))
            m.lathe([(0.075, 0), (0, 0.04)], "matte", flower if i % 2 else [0xe8b52f, 0xd8456a, 0xe8b52f][k], at=p, sides=3, turn=(0, 0, i))
    return m


save("street", "street_planter", close=planter(), near=lite(light(True)), far=light(False))
