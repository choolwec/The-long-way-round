"""Three satellite dishes on a steel frame, 5 m by 3 m. They look towards +x and up."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def dish(m, at, r, tilt, sides, fine):
    d = Kit()
    n = 5 if fine else 3
    depth = r * 0.32
    inner = [(r * i / n, depth * (i / n) ** 2) for i in range(n, -1, -1)]
    # Bowl open to +z, then the back of it, and the arm with the receiver.
    d.lathe(inner, "matte", 0xe8e8e2, sides=sides)
    d.lathe([(0, -0.05), (r * 0.5, depth * 0.25 - 0.05), (r, depth - 0.02), (r * 1.02, depth + 0.01), (r, depth)], "matte", 0xb9bbb6, sides=sides)
    f = depth + r * 0.62
    for i in range(3):
        a = i / 3 * math.tau + 0.5
        d.tube((r * 0.94 * math.cos(a), r * 0.94 * math.sin(a), depth), (0.03 * math.cos(a), 0.03 * math.sin(a), f), 0.02 * max(1, r), "metal", 0x7d8386, sides=5 if fine else 3, caps=False)
    d.tube((0, 0, f - 0.12 * r), (0, 0, f + 0.1 * r), 0.09 * r, "matte", 0xd8d4c8, sides=8 if fine else 5)
    d.tube((0, 0, -0.35 * r), (0, 0, 0.0), 0.12 * r, "metal", DARK, sides=6)
    if fine:
        for i in range(6):
            a = i / 6 * math.tau
            c, s = math.cos(a), math.sin(a)
            d.face([(0.12 * r * c, 0.12 * r * s, -0.09), (0.7 * r * c, 0.7 * r * s, depth * 0.36), (0.7 * r * c, 0.7 * r * s, depth * 0.49 - 0.03), (0.12 * r * c, 0.12 * r * s, -0.03)], "matte", 0x9ea19d, both=True)
    m.join(d, at=at, turn=(0, math.pi / 2 - tilt, 0))


SET = [((0.1, -1.15, 2.05), 1.35, 0.95), ((0.2, 1.05, 1.55), 0.95, 0.8), ((0.35, 2.35, 1.2), 0.6, 0.7)]


def build(fine):
    m = Kit()
    k = 8 if fine else 4
    for s in (-1, 1):
        m.box((s * 1.0, 0.3, 0.10), (0.14, 5.4, 0.2), "metal", 0x7a8083)
    for y in (-2.2, -1.15, 1.05, 2.35, 2.9):
        m.box((0, y, 0.22), (2.2, 0.12, 0.08), "metal", 0x7a8083)
    for (x, y, z), r, t in SET:
        bx = x - 0.45 * r
        m.tube((bx, y, 0.2), (bx, y, z - 0.05 * r), 0.09 * max(0.8, r), "metal", 0x8d9396, sides=k)
        for s in (-1, 1):
            m.tube((bx + s * 0.75, y, 0.24), (bx, y, z * 0.62), 0.035, "metal", 0x8d9396, sides=k // 2 + 1)
        dish(m, (x, y, z), r, t, 22 if fine else 10, fine)
    m.box((-0.75, -2.0, 0.75), (0.5, 0.7, 1.05), "matte", 0xb9beb8, bevel=0.02 if fine else 0)
    if fine:
        for i in range(5):
            m.box((-0.49, -2.0, 0.55 + i * 0.08), (0.02, 0.45, 0.03), "matte", 0x6a706c)
        m.sweep([(-0.7, -1.6, 0.35), (-0.6, -0.4, 0.3), (-0.65, 0.9, 0.33), (-0.5, 2.2, 0.3)], 0.03, "matte", 0x2e3133, sides=5)
    m.occlude(reach=1.0, strength=0.5)
    return grime(m, foot=0.1)


def middle():
    m = Kit()
    for s in (-1, 1):
        slab(m, (s - 0.1, s + 0.1), (-2.4, 3.0), (0, 0.24), "metal", 0x7a8083, "blr")
    for n, ((x, y, z), r, t) in enumerate(SET):
        bx = x - 0.45 * r
        m.face([(-1.0, y - 0.09, 0.22), (1.0, y - 0.09, 0.22), (1.0, y + 0.09, 0.22), (-1.0, y + 0.09, 0.22)], "metal", 0x7a8083)
        m.tube((bx, y, 0.1), (bx, y, z - 0.05 * r), 0.13 * max(0.8, r), "metal", 0x8d9396, sides=3, caps=False)
        d = Kit()
        dep, k = r * 0.32, 8 if n < 2 else 6
        d.lathe([(r, dep), (r * 0.6, dep * 0.36), (0, 0)] if n < 2 else [(r, dep), (0, 0)], "matte", 0xe8e8e2, sides=k)
        d.lathe([(0, -0.1), (r, dep - 0.01)], "matte", 0xb0b2ad, sides=k)
        d.tube((0, 0, 0), (0, 0, dep + r * 0.7), 0.06 * r, "matte", 0xa8a89f, sides=3, caps=False)
        m.join(d, at=(x, y, z), turn=(0, math.pi / 2 - t, 0))
    slab(m, (-1.0, -0.5), (-2.35, -1.65), (0.2, 1.28), "matte", 0xb9beb8, "b")
    m.occlude(reach=0.8, strength=0.35)
    return grime(m, foot=0.1)


far = Kit()
for n, ((x, y, z), r, t) in enumerate(SET):
    d = Kit()
    k = 6 if n < 2 else 4
    p = [(r * math.cos(i / k * math.tau), r * math.sin(i / k * math.tau), r * 0.32) for i in range(k)]
    d.face(p, "matte", 0xdededa)
    for i in range(k):
        d.face([p[(i + 1) % k], p[i], (0, 0, -0.2 * r)], "matte", 0xa4a7a3)
    far.join(d, at=(x, y, z), turn=(0, math.pi / 2 - t, 0))
    if n < 2:
        strip(far, (x - 0.45 * r, y, 0), (x - 0.3 * r, y, z), 0.24, "metal", 0x8d9396)
far.face([(-1.0, -2.4, 0.2), (0.4, -2.4, 0.2), (0.4, 3.0, 0.2), (-1.0, 3.0, 0.2)], "metal", 0x5d6366)
save("buildings", "centre_dishes", close=build(True), near=middle(), far=far)
