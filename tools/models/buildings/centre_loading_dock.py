"""A large roller door with its frame, housing, canopy, ramp and bollards, for a works. 5 m wide; x = 0 is the wall. The door takes the colour it is given."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


W, H = 2.15, 4.05


def build(fine):
    m = Kit()
    b = 0.02 if fine else 0
    # Curtain: slats from the housing down, with a lighter rail at the foot.
    n = 22 if fine else 8
    z0, z1 = 0.16, H
    for i in range(n):
        a, c = z0 + i * (z1 - z0) / n, z0 + (i + 1) * (z1 - z0) / n
        tone = shade(0xeeeeec, 0.93 + 0.09 * ((i * 0.618) % 1))
        m.face([(0.10, -W, a), (0.10, W, a), (0.145, W, a + (c - a) * 0.35), (0.145, -W, a + (c - a) * 0.35)], "body", shade(tone, 0.72))
        m.face([(0.145, -W, a + (c - a) * 0.35), (0.145, W, a + (c - a) * 0.35), (0.10, W, c), (0.10, -W, c)], "body", tone)
    m.box((0.14, 0, 0.13), (0.1, 2 * W, 0.18), "metal", 0x8d9396)
    m.box((0.18, 0.0, 0.62), (0.04, 0.5, 0.05), "metal", DARK)
    # Frame, housing for the roll, motor.
    for s in (-1, 1):
        m.box((0.16, s * (W + 0.14), H / 2 + 0.05), (0.32, 0.28, H + 0.1), "metal", 0xaeb4b6, bevel=b)
        # Painted warning stripes up to the height of a bumper.
        for i in range(5 if fine else 3):
            h = 1.5 / (5 if fine else 3)
            m.box((0.165, s * (W + 0.14), 0.1 + (i + 0.5) * h), (0.33, 0.30, h), "matte", 0xc99a30 if i % 2 == 0 else 0x35383a)
        m.box((0.42, s * (W + 0.14), 0.75), (0.2, 0.26, 0.5), "matte", 0x2e3133, bevel=b)
    m.box((0.26, 0, H + 0.28), (0.52, 2 * W + 0.7, 0.52), "metal", 0xc0c5c6, bevel=0.05 if fine else 0)
    m.box((0.3, W + 0.5, H + 0.25), (0.34, 0.34, 0.4), "matte", 0x5a6266, bevel=b)
    # Canopy: sheet on three brackets, with a gutter.
    z = 5.0
    m.box((1.15, 0, z + 0.14), (2.4, 5.0, 0.07), "body", 0xf2f2ee, turn=(0, 0.1, 0))
    m.box((2.35, 0, z - 0.02), (0.14, 5.05, 0.16), "metal", 0xb4babc, bevel=b)
    if fine:
        for i in range(16):
            m.box((1.15, -2.4 + i * 0.32, z + 0.185), (2.38, 0.05, 0.04), "body", 0xffffff, turn=(0, 0.1, 0))
    for y in (-2.2, 0, 2.2):
        m.box((1.1, y, z + 0.03), (2.2, 0.09, 0.12), "metal", 0x767d81, turn=(0, 0.1, 0))
        m.tube((0.03, y, z + 1.1), (1.9, y, z + 0.06), 0.03, "metal", 0x767d81, sides=5 if fine else 3)
    # Lamps under the canopy, bell and box by the door.
    for y in (-1.3, 1.3):
        m.box((1.2, y, z - 0.05), (0.3, 0.8, 0.09), "metal", DARK)
        m.box((1.2, y, z - 0.105), (0.24, 0.72, 0.03), "lamp", 0xfff0cc)
    m.box((0.06, -W - 0.62, 1.45), (0.12, 0.34, 0.5), "matte", 0xc4c8c2, bevel=b)
    if fine:
        m.box((0.13, -W - 0.62, 1.55), (0.03, 0.08, 0.08), "matte", 0x3f8a4a)
        m.box((0.13, -W - 0.62, 1.38), (0.03, 0.08, 0.08), "matte", RED)
        m.tube((0.06, -W - 0.62, 1.7), (0.06, -W - 0.62, 4.9), 0.025, "metal", 0x8d9396, sides=5)
    # Ramp, yellow edge lines, bollards.
    m.loft([[(0, y, 0), (4.2, y, 0), (4.2, y, 0.03), (0.4, y, 0.12), (0, y, 0.12)][::-1] for y in (-2.6, 2.6)], "concrete", 0xaaa397)
    for s in (-1, 1):
        m.face([(0.45, s * 2.3 - 0.07, 0.13), (4.1, s * 2.3 - 0.07, 0.043), (4.1, s * 2.3 + 0.07, 0.043), (0.45, s * 2.3 + 0.07, 0.13)], "matte", 0xc99a30)
        k = 10 if fine else 6
        m.tube((0.95, s * 2.55, 0), (0.95, s * 2.55, 1.0), 0.1, "matte", 0xc99a30, sides=k)
        m.lathe([(0.105, 0.62), (0.105, 0.8)], "matte", 0x2e3133, at=(0.95, s * 2.55, 0), sides=k)
        m.lathe([(0.1, 1.0), (0.06, 1.07), (0, 1.09)], "matte", 0xc99a30, at=(0.95, s * 2.55, 0), sides=k)
    # Tyre marks on the ramp.
    for y in (-1.0, 1.0):
        m.face([(0.5, y - 0.18, 0.125), (4.1, y - 0.22, 0.038), (4.1, y + 0.2, 0.038), (0.5, y + 0.16, 0.125)], "asphalt", 0x6f6b65)
    m.occlude(reach=1.6, strength=0.5)
    return grime(m, foot=0.2, high=0.8)


def middle():
    m = Kit()
    q = lambda x, y0, y1, z0, z1: [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    n = 7
    for i in range(n):
        a, c = 0.16 + i * (H - 0.16) / n, 0.16 + (i + 1) * (H - 0.16) / n
        m.face([(0.10, -W, a), (0.10, W, a), (0.145, W, a + 0.12), (0.145, -W, a + 0.12)], "body", 0xb0b0ac)
        m.face([(0.145, -W, a + 0.12), (0.145, W, a + 0.12), (0.10, W, c), (0.10, -W, c)], "body", 0xeeeeec)
    m.face(q(0.16, -W, W, 0.04, 0.2), "metal", 0x8d9396)
    for s in (-1, 1):
        y = s * (W + 0.14)
        slab(m, (0, 0.32), (y - 0.14, y + 0.14), (1.5, H + 0.05), "metal", 0xaeb4b6, "btk")
        for i in range(3):
            slab(m, (0, 0.33), (y - 0.15, y + 0.15), (0.1 + i * 0.47, 0.57 + i * 0.47), "matte", 0xc99a30 if i % 2 == 0 else 0x35383a, "btk")
        slab(m, (0.33, 0.52), (y - 0.13, y + 0.13), (0.5, 1.0), "matte", 0x2e3133, "bk")
        m.face([(0.45, s * 2.3 - 0.07, 0.13), (4.1, s * 2.3 - 0.07, 0.043), (4.1, s * 2.3 + 0.07, 0.043), (0.45, s * 2.3 + 0.07, 0.13)], "matte", 0xc99a30)
        m.lathe([(0.1, 0), (0.1, 1.0), (0, 1.09)], "matte", 0xc99a30, at=(0.95, s * 2.55, 0), sides=5)
        m.lathe([(0.108, 0.62), (0.108, 0.8)], "matte", 0x2e3133, at=(0.95, s * 2.55, 0), sides=5)
    slab(m, (0, 0.52), (-W - 0.35, W + 0.35), (H + 0.02, H + 0.54), "metal", 0xc0c5c6, "k")
    slab(m, (0.13, 0.47), (W + 0.35, W + 0.67), (H + 0.05, H + 0.45), "matte", 0x5a6266, "kr")
    z = 5.0
    m.box((1.15, 0, z + 0.14), (2.4, 5.0, 0.08), "body", 0xf2f2ee, turn=(0, 0.1, 0))
    slab(m, (2.28, 2.42), (-2.52, 2.52), (z - 0.1, z + 0.06), "metal", 0xb4babc, "kt")
    for y in (-2.2, 0, 2.2):
        m.tube((0.03, y, z + 1.1), (1.9, y, z + 0.06), 0.035, "metal", 0x767d81, sides=3, caps=False)
    for y in (-1.3, 1.3):
        m.face([(1.05, y - 0.35, z + 0.05), (1.05, y + 0.35, z + 0.05), (1.35, y + 0.35, z + 0.02), (1.35, y - 0.35, z + 0.02)], "lamp", 0xfff0cc)
    slab(m, (0, 0.12), (-W - 0.79, -W - 0.45), (1.2, 1.7), "matte", 0xc4c8c2, "bk")
    m.loft([[(0, y, 0), (4.2, y, 0), (4.2, y, 0.03), (0.4, y, 0.12), (0, y, 0.12)][::-1] for y in (-2.6, 2.6)], "concrete", 0xaaa397)
    for y in (-1.0, 1.0):
        m.face([(0.5, y - 0.18, 0.125), (4.1, y - 0.22, 0.038), (4.1, y + 0.2, 0.038), (0.5, y + 0.16, 0.125)], "asphalt", 0x6f6b65)
    m.occlude(reach=1.6, strength=0.5)
    return grime(m, foot=0.2, high=0.8)


far = Kit()
far.face([(0.12, -W, 0.05), (0.12, W, 0.05), (0.12, W, H), (0.12, -W, H)], "body", 0xd4d4d0)
for z in (1.0, 2.0, 3.0):
    far.face([(0.13, -W, z), (0.13, W, z), (0.13, W, z + 0.12), (0.13, -W, z + 0.12)], "body", 0x9a9a96)
for s in (-1, 1):
    slab(far, (0, 0.32), (s * 2.3 - 0.16, s * 2.3 + 0.16), (0, H + 0.1), "metal", 0xaeb4b6, "btk", {"f": 0xb0a27a})
    slab(far, (0.85, 1.05), (s * 2.55 - 0.1, s * 2.55 + 0.1), (0, 1.08), "matte", 0xc99a30, "bk")
slab(far, (0, 0.5), (-2.5, 2.5), (H, H + 0.55), "metal", 0xc0c5c6, "bk")
far.box((1.15, 0, 5.14), (2.4, 5.0, 0.12), "body", 0xf2f2ee, turn=(0, 0.1, 0))
far.face([(0, -2.6, 0.12), (4.2, -2.6, 0.03), (4.2, 2.6, 0.03), (0, 2.6, 0.12)], "concrete", 0xa8a195)
for y in (-2.2, 2.2):
    far.face([(0.03, y - 0.04, 6.1), (0.03, y + 0.04, 6.1), (1.9, y + 0.04, 5.06), (1.9, y - 0.04, 5.06)][::-1], "metal", 0x767d81, both=True)
save("buildings", "centre_loading_dock", close=build(True), near=middle(), far=far)
