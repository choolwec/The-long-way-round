"""One bay of a sawtooth roof over a works: 8 m along y and 20 m along x, to be stretched. The glass looks to -y."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


X, Y, Z0, Z1 = 10.0, 4.0, 0.45, 3.1


def build(fine):
    m = Kit()
    slope = lambda y: Z1 + (Z0 - Z1) * (y + Y - 0.25) / (2 * Y - 0.75)
    ya, yb = -Y + 0.25, Y - 0.5
    # Glass wall: sill, panes, bars, and here and there a lit pane.
    slab(m, (-X, X), (ya - 0.1, ya + 0.1), (0, 0.75), "body", 0xd8d8d4, "tb")
    n = 14 if fine else 7
    for i in range(n):
        a, b = -X + i * 2 * X / n, -X + (i + 1) * 2 * X / n
        lit = i % (4 if fine else 3) == 1
        m.face([(a, ya, 0.75), (b, ya, 0.75), (b, ya + 0.12, Z1 - 0.12), (a, ya + 0.12, Z1 - 0.12)], "lamp" if lit else "glass", 0x465058 if lit else shade(0x2b3d45, 0.8 + 0.5 * ((i * 0.618) % 1)))
        m.box((a, ya + 0.03, (0.75 + Z1) / 2), (0.09, 0.12, Z1 - 0.8), "metal", 0xaab0b2)
    m.box((0, ya - 0.02, 0.78), (2 * X, 0.2, 0.08), "metal", 0xc6cacb)
    if fine:
        m.box((0, ya + 0.02, 1.9), (2 * X, 0.07, 0.05), "metal", 0xaab0b2)
    # Roof sheet with raised seams, ridge cap, and the gutter in the valley.
    k = 22 if fine else 8
    for i in range(k):
        a, b = -X + i * 2 * X / k, -X + (i + 1) * 2 * X / k
        c = shade(0xeeeeea, 0.92 + 0.12 * ((i * 0.618) % 1))
        m.face([(a, ya + 0.05, slope(ya)), (b, ya + 0.05, slope(ya)), (b, yb, slope(yb)), (a, yb, slope(yb))], "body", c)
        if fine:
            m.face([(a - 0.05, ya, slope(ya) + 0.005), (a, ya, slope(ya) + 0.09), (a, yb, slope(yb) + 0.09), (a - 0.05, yb, slope(yb) + 0.005)], "body", 0xffffff)
            m.face([(a, ya, slope(ya) + 0.09), (a + 0.05, ya, slope(ya) + 0.005), (a + 0.05, yb, slope(yb) + 0.005), (a, yb, slope(yb) + 0.09)], "body", 0xc4c4c0)
        else:
            m.face([(a, ya, slope(ya) + 0.08), (a + 0.14, ya, slope(ya)), (a + 0.14, yb, slope(yb)), (a, yb, slope(yb) + 0.08)], "body", 0xcacac6)
    m.box((0, ya + 0.02, Z1 + 0.03), (2 * X + 0.1, 0.42, 0.12), "metal", 0xc6cacb)
    slab(m, (-X, X), (yb, Y - 0.15), (0, 0.18), "metal", 0x6d7477, "bfk")
    slab(m, (-X, X), (Y - 0.2, Y), (0, 0.55), "metal", 0xa4aaad, "bfk")
    slab(m, (-X, X), (-Y, ya - 0.1), (0, 0.18), "metal", 0x6d7477, "bfk")
    # Ends.
    for s in (-1, 1):
        ring = [(s * X, ya - 0.1, 0), (s * X, Y, 0), (s * X, Y, 0.55), (s * X, yb, slope(yb)), (s * X, ya, Z1), (s * X, ya - 0.1, 0.75)]
        m.face(ring if s > 0 else ring[::-1], "body", 0xd4d4d0)
        m.tube((s * (X + 0.02), ya, Z1 + 0.05), (s * (X + 0.02), yb, slope(yb) + 0.05), 0.09, "metal", 0xc6cacb, sides=5 if fine else 3)
    # Two turning vents on the slope.
    for x in (-5, 4.2):
        z = slope(-1.5)
        m.tube((x, -1.5, z - 0.2), (x, -1.5, z + 0.45), 0.24, "metal", 0xb4babc, sides=10 if fine else 5, caps=False)
        m.lathe([(0.22, z + 0.42), (0.4, z + 0.6), (0.42, z + 0.75), (0.3, z + 0.92), (0, z + 0.98)], "metal", 0xc9cdce, at=(x, -1.5, 0), sides=12 if fine else 6)
    m.occlude(reach=1.6, strength=0.45)
    return grime(m, foot=0, blot=0.2, size=2.5)


def middle():
    m = Kit()
    ya, yb = -Y + 0.25, Y - 0.5
    slope = lambda y: Z1 + (Z0 - Z1) * (y + Y - 0.25) / (2 * Y - 0.75)
    m.face([(-X, ya - 0.05, 0), (X, ya - 0.05, 0), (X, ya, 0.8), (-X, ya, 0.8)], "body", 0xd8d8d4)
    n = 7
    for i in range(n):
        a, b = -X + i * 2 * X / n, -X + (i + 1) * 2 * X / n
        lit = i % 3 == 1
        m.face([(a, ya, 0.8), (b, ya, 0.8), (b, ya + 0.1, Z1 - 0.06), (a, ya + 0.1, Z1 - 0.06)], "lamp" if lit else "glass", 0x465058 if lit else shade(0x2b3d45, 0.8 + 0.5 * ((i * 0.618) % 1)))
        if i:
            flat(m, (a, ya - 0.04, 0.8), (a, ya + 0.02, Z1 - 0.06), 0.14, (0, -1, 0), "metal", 0xaab0b2)
    # Sheet in four tones, with a few seams; ridge cap; gutter with its upstand.
    k = 4
    for i in range(2 * k):
        a, b = -X + i * X / k, -X + (i + 1) * X / k
        if i % 2 == 0:
            m.face([(a, ya + 0.05, slope(ya)), (a + 2 * X / k, ya + 0.05, slope(ya)), (a + 2 * X / k, yb, slope(yb)), (a, yb, slope(yb))], "body", shade(0xeeeeea, 0.92 + 0.12 * ((i * 0.309) % 1)))
        m.face([(a, ya, slope(ya) + 0.09), (a + 0.2, ya, slope(ya)), (a + 0.2, yb, slope(yb)), (a, yb, slope(yb) + 0.09)], "body", 0xc4c4c0)
    slab(m, (-X, X), (ya - 0.14, ya + 0.24), (Z1 - 0.08, Z1 + 0.1), "metal", 0xc6cacb, "bfkl")
    m.face([(-X, yb, 0.18), (X, yb, 0.18), (X, Y - 0.2, 0.18), (-X, Y - 0.2, 0.18)], "metal", 0x6d7477)
    slab(m, (-X, X), (Y - 0.2, Y), (0, 0.55), "metal", 0xa4aaad, "bfk")
    for s in (-1, 1):
        ring = [(s * X, ya, 0), (s * X, Y, 0), (s * X, Y, 0.5), (s * X, ya, Z1)]
        m.face(ring if s > 0 else ring[::-1], "body", 0xd4d4d0)
    for x in (-5, 4.2):
        z = slope(-1.5)
        m.lathe([(0.27, z - 0.2), (0.42, z + 0.7), (0, z + 0.98)], "metal", 0xc4c8c9, at=(x, -1.5, 0), sides=6)
    m.occlude(reach=1.2, strength=0.35)
    return grime(m, foot=0, blot=0.2, size=2.5)


far = Kit()
ya, yb = -Y + 0.25, Y - 0.1
far.face([(-X, ya, Z1), (X, ya, Z1), (X, yb, Z0), (-X, yb, Z0)], "body", 0xdededa)
far.face([(-X, ya - 0.05, 0), (X, ya - 0.05, 0), (X, ya, 0.75), (-X, ya, 0.75)], "body", 0xc4c4c0)
for i in range(5):
    a = -X + i * 2 * X / 5
    far.face([(a, ya, 0.75), (a + 4, ya, 0.75), (a + 4, ya, Z1 - 0.1), (a, ya, Z1 - 0.1)], "lamp" if i in (1, 3) else "glass", 0x465058 if i in (1, 3) else 0x33464e)
slab(far, (-X, X), (ya - 0.12, ya + 0.2), (Z1 - 0.15, Z1 + 0.08), "metal", 0xc6cacb, "bfkl")
slab(far, (-X, X), (yb - 0.1, Y), (0, Z0 + 0.1), "metal", 0x8d9396, "bfkr")
for s in (-1, 1):
    ring = [(s * X, ya, 0), (s * X, Y, 0), (s * X, Y, Z0), (s * X, ya, Z1)]
    far.face(ring if s > 0 else ring[::-1], "body", 0xd0d0cc)
save("buildings", "centre_sawtooth_roof", close=build(True), near=middle(), far=far)
