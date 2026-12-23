"""Ridge tiles along the top of a gable roof: 12 m along y, to be stretched. The origin is the line of the ridge."""
from home_parts import *

L, R = 12.0, 0.15


def ridge(n, sides):
    m = Kit()
    r = random.Random(2)
    for i in range(n):
        a, b = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n + (0.02 if sides > 3 else 0)
        # Each tile is a little wider at one end, and sits over the next.
        ra, rb = (R * 0.98, R * 1.07) if sides > 3 else (R, R)
        ring = lambda y, q: [(math.cos(math.pi * k / sides) * q * 1.15, y, math.sin(math.pi * k / sides) * q * 0.75 - 0.02) for k in range(sides + 1)]
        p, q = ring(a, ra), ring(b, rb)
        c = shade(0xc6c6c6, r.uniform(0.84, 1.1))
        for k in range(sides):
            m.face([p[k], p[k + 1], q[k + 1], q[k]], "body", c)
        if sides > 3:
            m.face(q[::-1], "body", shade(c, 0.8))
    m.face([(R, L / 2, -0.05), (-R, L / 2, -0.05), (0, L / 2, 0.1)], "body", 0x909090)
    m.face([(-R, -L / 2, -0.05), (R, -L / 2, -0.05), (0, -L / 2, 0.1)], "body", 0x909090)
    return m


save("buildings", "home_ridge", close=ridge(28, 6), near=ridge(5, 2), far=ridge(1, 2))
