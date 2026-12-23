"""Ridge tiles down the four corners of a hipped roof, with a cap on the point.
For a roof of 10.6 by 13.6 m and 2.6 m high, to be stretched. The origin is the middle of the eaves."""
from home_parts import *

HX, HY, HZ = 5.3, 6.8, 2.6


def ridge(n, wide, sides):
    m = Kit()
    r = random.Random(4)
    for sx in (1, -1):
        for sy in (1, -1):
            low, top = Vector((sx * HX, sy * HY, 0.0)), Vector((0, 0, HZ))
            d = (top - low).normalized()
            s = d.cross(Vector((0, 0, 1))).normalized() * wide
            up = Vector((0, 0, 1)) * wide * 0.85
            for i in range(n):
                a, b = low.lerp(top, i / n), low.lerp(top, (i + 1) / n + (0.004 if sides > 2 else 0))
                ka, kb = (1.05, 0.96) if sides > 2 else (1, 1)
                c = shade(0xc6c6c6, r.uniform(0.84, 1.1))
                ring = lambda p, k: [p + (s * math.cos(math.pi * j / sides) + up * math.sin(math.pi * j / sides)) * k - Vector((0, 0, wide * 0.12)) for j in range(sides + 1)]
                p, q = ring(a, ka), ring(b, kb)
                for j in range(sides):
                    m.face([p[j], q[j], q[j + 1], p[j + 1]], "body", c)
                if sides > 2 or i == 0 and sides > 1:
                    m.face(p, "body", shade(c, 0.8))
    cap = [(wide * 1.7, -0.12), (wide * 1.5, wide * 0.5), (wide * 0.5, wide * 1.2), (0, wide * 1.3)]
    m.lathe(cap if sides > 2 else [cap[0], cap[-1]], "body", 0xb8b8b8, at=(0, 0, HZ), sides=10 if sides > 2 else 4)
    return m


save("buildings", "home_ridge_hip", close=ridge(20, 0.15, 5), near=ridge(1, 0.15, 2), far=ridge(1, 0.15, 1))
