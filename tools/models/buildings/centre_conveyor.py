"""A covered conveyor on trestles, rising along -x from a hopper at x = 8 to 12.8 m above the ground at x = -8."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


A, B = Vector((7.0, 0, 1.6)), Vector((-8.0, 0, 13.0))
COVER = 0xb9c0bf


def build(fine):
    m = Kit()
    d = (B - A).normalized()
    u = Vector((d.z, 0, -d.x)) * (1 if d.x < 0 else -1)
    if u.z < 0:
        u = -u
    side = Vector((0, 1, 0))
    n = 10 if fine else 6
    L = (B - A).length
    # Truss on both sides and the arched cover over the belt.
    for s in (-1, 1):
        y = side * (s * 0.62)
        lean(m, A + y - u * 0.55, B + y - u * 0.55, 0.12, 0.14, "metal", 0x8a6a35)
        lean(m, A + y + u * 0.35, B + y + u * 0.35, 0.10, 0.12, "metal", 0x8a6a35)
        for i in range(n):
            p, q = A + d * (L * i / n), A + d * (L * (i + 1) / n)
            m.tube(p + y - u * 0.55, q + y + u * 0.35, 0.035, "metal", 0x8a6a35, sides=4 if fine else 3, caps=False)
            m.tube(q + y - u * 0.55, q + y + u * 0.35, 0.035, "metal", 0x8a6a35, sides=4 if fine else 3, caps=False)
    k = 6 if fine else 3
    ring = lambda p: [p + side * (0.75 * math.cos(math.pi * i / k)) + u * (0.35 + 0.55 * math.sin(math.pi * i / k)) for i in range(k + 1)]
    parts = n if fine else 3
    for i in range(parts):
        a, b = ring(A + d * (L * i / parts + 0.02)), ring(A + d * (L * (i + 1) / parts - 0.03))
        m.loft([a, b], "metal", shade(COVER, 0.93 + 0.1 * ((i * 0.618) % 1)))
    lean(m, A - u * 0.1, B - u * 0.1, 0.9, 0.06, "matte", 0x35383a)
    # Walkway on the outside with a rail.
    w = side * 1.05
    lean(m, A + w - u * 0.5, B + w - u * 0.5, 0.6, 0.05, "metal", 0x767d81)
    up = Vector((0, 0, 1.0))
    w = side * 1.33
    m.tube(A + w - u * 0.5 + up, B + w - u * 0.5 + up, 0.03, "metal", 0xc99a30, sides=5 if fine else 3)
    for i in range(n + 1):
        p = A + w + d * (L * i / n) - u * 0.5
        m.tube(p, p + up, 0.025, "metal", 0xc99a30, sides=4 if fine else 3, caps=False)
    # Trestles.
    for t in (0.36, 0.70):
        p = A + d * (L * t) - u * 0.6
        for s in (-1, 1):
            m.tube((p.x, s * 1.3, 0), (p.x, s * 0.6, p.z), 0.11, "metal", 0x6f767a, sides=6 if fine else 4)
            m.box((p.x, s * 1.3, 0.1), (0.5, 0.5, 0.2), "concrete", 0x9c958a)
        j = int(p.z // 2.2)
        for i in range(j):
            z0, z1 = p.z * i / j, p.z * (i + 1) / j
            y0, y1 = 1.3 - 0.7 * i / j, 1.3 - 0.7 * (i + 1) / j
            m.tube((p.x, -y0, z0), (p.x, y1, z1), 0.04, "metal", 0x6f767a, sides=4 if fine else 3, caps=False)
            m.tube((p.x, -y1, z1), (p.x, y1, z1), 0.05, "metal", 0x6f767a, sides=4 if fine else 3, caps=False)
    # Hopper at the foot with grain in it, drive house at the head.
    ring = lambda r, z: [(7.4 + r, -r, z), (7.4 + r, r, z), (7.4 - r, r, z), (7.4 - r, -r, z)]
    m.loft([ring(0.45, 0.7), ring(1.35, 2.3), ring(1.35, 2.7)], "metal", 0xb0842c, caps=False)
    m.loft([ring(1.28, 2.7), ring(1.28, 2.35), ring(0.5, 0.9)], "metal", 0x7d6530, caps=False)
    m.lathe([(1.7, 2.4), (0.9, 2.75), (0, 3.0)], "dirt", 0xc9a35c, at=(7.4, 0, 0), turn=(0, 0, math.pi / 4), sides=4)
    for x in (6.2, 8.6):
        for y in (-1.2, 1.2):
            m.box((x, y, 1.15), (0.14, 0.14, 2.3), "metal", 0x6f767a)
    e = B - d * 0.4
    m.box((e.x, 0, e.z + 0.35), (1.9, 1.9, 1.7), "matte", COVER, bevel=0.03 if fine else 0)
    m.box((e.x, 0, e.z + 1.25), (2.1, 2.1, 0.12), "metal", 0x8d9396)
    m.box((e.x + 0.2, 0.98, e.z + 0.5), (0.7, 0.04, 0.6), "glass", GLASS)
    m.tube((e.x - 0.5, 0, e.z - 0.4), (e.x - 0.7, 0, e.z - 1.5), 0.32, "metal", 0x8d9396, sides=8 if fine else 5)
    m.occlude(reach=1.5, strength=0.5)
    grime(m, foot=0.15, high=0.8)
    m.box((e.x + 0.96, 0, e.z + 0.9), (0.06, 0.5, 0.2), "lamp", 0xffe8bc)
    return m


far = Kit()
d = (B - A).normalized()
u = Vector((-d.z, 0, d.x)) if d.x > 0 else Vector((d.z, 0, -d.x))
ring = lambda p: [p + Vector((0, 0.72, 0)) - u * 0.55, p + Vector((0, 0.72, 0)) + u * 0.4, p + Vector((0, 0.3, 0)) + u * 0.88, p + Vector((0, -0.3, 0)) + u * 0.88, p + Vector((0, -0.72, 0)) + u * 0.4, p + Vector((0, -0.72, 0)) - u * 0.55]
far.loft([ring(A), ring(B)], "metal", 0xa9aea9)
far.box((B.x + 0.3, 0, B.z + 0.2), (1.9, 1.9, 1.9), "matte", COVER)
far.box((7.4, 0, 2.0), (2.6, 2.6, 1.4), "metal", 0xb0842c)
for t in (0.36, 0.70):
    p = A + d * ((B - A).length * t) - u * 0.6
    for s in (-1, 1):
        far.tube((p.x, s * 1.3, 0), (p.x, s * 0.6, p.z), 0.14, "metal", 0x6f767a, sides=3, caps=False)
far.box((7.4, 0, 0.7), (1.6, 1.6, 1.4), "metal", 0x5f666a)
save("buildings", "centre_conveyor", close=build(True), near=build(False), far=far)
