"""The room on a roof over the lift and stairs. The door looks to +x."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


D, W, H = 3.6, 4.6, 2.9


def build(fine):
    m = Kit()
    b = 0.03 if fine else 0
    m.box((0, 0, 0.1), (D + 0.16, W + 0.16, 0.2), "concrete", 0x8a847b, bevel=b)
    m.box((0, 0, H / 2 + 0.1), (D, W, H - 0.2), "body", 0xf2f0ea, bevel=b)
    m.box((0, 0, H + 0.08), (D + 0.5, W + 0.5, 0.2), "body", 0xdedbd4, bevel=b)
    m.face([(-D / 2, -W / 2, H + 0.19), (D / 2, -W / 2, H + 0.19), (D / 2, W / 2, H + 0.19), (-D / 2, W / 2, H + 0.19)], "concrete", 0x9a968e)
    # Door in its frame, a step, a lamp above.
    x = D / 2
    m.box((x + 0.02, -0.9, 1.22), (0.1, 1.12, 2.24), "metal", 0x6b7276)
    m.box((x + 0.05, -0.9, 1.2), (0.08, 0.94, 2.08), "matte", 0x8a5a48, bevel=0.01 if fine else 0)
    m.box((x + 0.35, -0.9, 0.1), (0.7, 1.4, 0.2), "concrete", 0xa9a298, bevel=b)
    m.box((x + 0.1, -0.9, 2.52), (0.2, 0.3, 0.12), "metal", DARK)
    m.box((x + 0.12, -0.9, 2.45), (0.14, 0.22, 0.03), "lamp", 0xffe4b0)
    # Louvred opening on the front and on each side.
    for at, side, wide in (((x, 1.15, 1.85), "x", 1.5), ((-0.3, W / 2, 1.75), "y", 1.9), ((-0.3, -W / 2, 1.75), "-y", 1.9)):
        size = (0.06, wide, 1.0) if side == "x" else (wide, 0.06, 1.0)
        m.box(at, size, "matte", BLACK)
        if side == "x":
            for s in (-1, 1):
                m.box((x + 0.03, at[1] + s * wide / 2, at[2]), (0.09, 0.07, 1.1), "metal", STEEL)
        slats(m, at, (wide, 1.0), 8 if fine else 4, "metal", 0xb4b9bb, side)
    # Ladder up the back, vent pipes, aerial and a tank on top.
    if fine:
        ladder(m, (-D / 2 - 0.12, 1.2, 0.1), H + 0.9, (-1, 0))
    else:
        for s in (-1, 1):
            m.tube((-D / 2 - 0.12, 1.2 + s * 0.21, 0.1), (-D / 2 - 0.12, 1.2 + s * 0.21, H + 0.9), 0.025, "metal", STEEL, sides=3)
    k = 10 if fine else 6
    m.lathe([(0.62, H + 0.32), (0.64, H + 1.25), (0.60, H + 1.34), (0.2, H + 1.46), (0, H + 1.47)], "matte", 0x34424a, at=(-0.75, -1.2, 0), sides=k * 2)
    m.box((-0.75, -1.2, H + 0.27), (1.35, 1.35, 0.1), "metal", STEEL)
    m.tube((-0.15, -1.2, H + 0.45), (0.2, -1.2, H + 0.45), 0.035, "metal", 0x8d9296, sides=k)
    for y, h in ((1.5, 0.7), (1.9, 0.5)):
        m.tube((0.9, y, H + 0.2), (0.9, y, H + 0.2 + h), 0.07, "metal", 0xa8adb0, sides=k)
        m.lathe([(0.12, H + 0.2 + h), (0.02, H + 0.32 + h)], "metal", 0xa8adb0, at=(0.9, y, 0), sides=k)
    m.tube((-1.4, 1.9, H + 0.2), (-1.4, 1.9, H + 2.6), 0.02, "metal", STEEL, sides=4)
    for z, l in ((2.4, 0.5), (2.15, 0.66), (1.9, 0.8)):
        m.tube((-1.4, 1.9 - l / 2, H + z), (-1.4, 1.9 + l / 2, H + z), 0.012, "metal", STEEL, sides=3)
    m.occlude(reach=1.4)
    return grime(m, foot=0.22, high=0.9)


def middle():
    m = Kit()
    slab(m, (-D / 2 - 0.08, D / 2 + 0.08), (-W / 2 - 0.08, W / 2 + 0.08), (0, 0.2), "concrete", 0x8a847b, "b")
    slab(m, (-D / 2, D / 2), (-W / 2, W / 2), (0.2, H), "body", 0xf2f0ea, "tb")
    slab(m, (-D / 2 - 0.25, D / 2 + 0.25), (-W / 2 - 0.25, W / 2 + 0.25), (H - 0.02, H + 0.18), "body", 0xdedbd4, "", {"t": 0xa29e96})
    x = D / 2
    slab(m, (x, x + 0.07), (-1.46, -0.34), (0.2, 2.34), "metal", 0x6b7276, "bk")
    slab(m, (x + 0.07, x + 0.1), (-1.37, -0.43), (0.2, 2.24), "matte", 0x8a5a48, "bk")
    slab(m, (x, x + 0.7), (-1.6, -0.2), (0, 0.2), "concrete", 0xa9a298, "bk")
    slab(m, (x, x + 0.2), (-1.05, -0.75), (2.46, 2.58), "lamp", 0xb0a080, "k")
    slab(m, (x, x + 0.05), (0.38, 1.92), (1.3, 2.4), "metal", STEEL, "k", {"f": BLACK})
    for i in range(4):
        z = 1.42 + i * 0.25
        m.face([(x + 0.06, 0.45, z), (x + 0.06, 1.85, z), (x + 0.03, 1.85, z + 0.14), (x + 0.03, 0.45, z + 0.14)], "metal", 0xb4b9bb)
        for s in (-1, 1):
            y = s * (W / 2 + 0.03)
            m.face([(0.6 * s, y, z - 0.1), (-1.2 * s, y, z - 0.1), (-1.2 * s, y, z + 0.06), (0.6 * s, y, z + 0.06)], "metal", 0x5a6063)
    for s in (-1, 1):
        m.tube((-x - 0.12, 1.2 + s * 0.21, 0.1), (-x - 0.12, 1.2 + s * 0.21, H + 0.9), 0.03, "metal", STEEL, sides=3, caps=False)
    m.lathe([(0.62, H + 0.18), (0.64, H + 1.25), (0.2, H + 1.46), (0, H + 1.47)], "matte", 0x34424a, at=(-0.75, -1.2, 0), sides=10)
    for y, h in ((1.5, 0.7), (1.9, 0.5)):
        m.tube((0.9, y, H + 0.2), (0.9, y, H + 0.3 + h), 0.09, "metal", 0xa8adb0, sides=5)
    m.tube((-1.4, 1.9, H + 0.2), (-1.4, 1.9, H + 2.6), 0.025, "metal", STEEL, sides=3, caps=False)
    for z, l in ((2.4, 0.5), (1.95, 0.8)):
        m.tube((-1.4, 1.9 - l / 2, H + z), (-1.4, 1.9 + l / 2, H + z), 0.018, "metal", STEEL, sides=3, caps=False)
    m.occlude(reach=1.4)
    return grime(m, foot=0.22, high=0.9)


far = Kit()
slab(far, (-D / 2, D / 2), (-W / 2, W / 2), (0, H), "body", 0xe8e6e0, "tb")
slab(far, (-D / 2 - 0.25, D / 2 + 0.25), (-W / 2 - 0.25, W / 2 + 0.25), (H - 0.02, H + 0.22), "body", 0xdedbd4, "", {"t": 0x9d9992, "b": 0x77746e})
slab(far, (D / 2, D / 2 + 0.05), (-1.4, -0.4), (0.2, 2.3), "matte", 0x8a5a48, "btk")
slab(far, (D / 2, D / 2 + 0.05), (0.4, 1.9), (1.35, 2.35), "matte", 0x5c6265, "btk")
for s in (-1, 1):
    slab(far, (-1.25, 0.65), (s * W / 2 - 0.05, s * W / 2 + 0.05), (1.25, 2.25), "matte", 0x5c6265, "bt")
for i in range(6):
    a, b = i / 6 * math.tau, (i + 1) / 6 * math.tau
    p = lambda t, z: (-0.75 + 0.63 * math.cos(t), -1.2 + 0.63 * math.sin(t), z)
    far.face([p(a, H + 0.2), p(b, H + 0.2), p(b, H + 1.4), p(a, H + 1.4)], "matte", 0x34424a)
disc(far, (-0.75, -1.2, H + 1.4), 0.63, "matte", 0x465660, 6)
far.tube((-1.4, 1.9, H + 0.2), (-1.4, 1.9, H + 2.6), 0.04, "metal", STEEL, sides=3, caps=False)
save("buildings", "centre_lift_house", close=build(True), near=middle(), far=far)
