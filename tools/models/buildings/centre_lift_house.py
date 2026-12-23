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
    slab(m, (-D / 2, D / 2), (-W / 2, W / 2), (0, H), "body", 0xf2f0ea, "tb")
    slab(m, (-D / 2 - 0.25, D / 2 + 0.25), (-W / 2 - 0.25, W / 2 + 0.25), (H - 0.02, H + 0.18), "body", 0xdedbd4, "", {"t": 0xa29e96, "b": 0x8a8780})
    x = D / 2
    q = lambda e, y0, y1, z0, z1: [(x + e, y0, z0), (x + e, y1, z0), (x + e, y1, z1), (x + e, y0, z1)]
    m.face(q(0.02, -1.46, -0.34, 0.05, 2.3), "metal", 0x6b7276)
    m.face(q(0.04, -1.36, -0.44, 0.15, 2.2), "matte", 0x8a5a48)
    m.face(q(0.04, -1.05, -0.75, 2.42, 2.56), "lamp", 0xb0a080)
    m.face(q(0.02, 0.38, 1.92, 1.3, 2.4), "metal", 0x4a5053)
    for i in range(3):
        m.face(q(0.04, 0.45, 1.85, 1.4 + i * 0.32, 1.52 + i * 0.32), "metal", 0xb4b9bb)
    for s in (-1, 1):
        y = s * (W / 2 + 0.02)
        m.face([(0.6 * s, y, 1.3), (-1.2 * s, y, 1.3), (-1.2 * s, y, 2.3), (0.6 * s, y, 2.3)], "metal", 0x5a6063)
        flat(m, (-x - 0.12, 1.2 + s * 0.21, 0.1), (-x - 0.12, 1.2 + s * 0.21, H + 0.9), 0.06, (-1, 0, 0), "metal", STEEL)
    m.lathe([(0.63, H + 0.18), (0.63, H + 1.25), (0, H + 1.47)], "matte", 0x34424a, at=(-0.75, -1.2, 0), sides=6)
    m.tube((0.9, 1.7, H + 0.18), (0.9, 1.7, H + 0.9), 0.11, "metal", 0xa8adb0, sides=3)
    strip(m, (-1.4, 1.9, H + 0.2), (-1.4, 1.9, H + 2.6), 0.05, "metal", STEEL)
    strip(m, (-1.4, 1.5, H + 2.2), (-1.4, 2.3, H + 2.2), 0.05, "metal", STEEL)
    m.occlude(reach=1.0, strength=0.4)
    return grime(m, foot=0.22, high=0.9)


# Walls and a roof, the door, the tank and the aerial.
far = Kit()
slab(far, (-D / 2 - 0.1, D / 2 + 0.1), (-W / 2 - 0.1, W / 2 + 0.1), (0, H + 0.18), "body", 0xe4e2dc, "b", {"t": 0xa8a49d})
far.face([(D / 2 + 0.15, -1.4, 0.1), (D / 2 + 0.15, -0.4, 0.1), (D / 2 + 0.15, -0.4, 2.3), (D / 2 + 0.15, -1.4, 2.3)], "matte", 0x8a5a48)
slab(far, (-1.3, -0.2), (-1.75, -0.65), (H + 0.18, H + 1.4), "matte", 0x34424a, "b", {"t": 0x465660})
strip(far, (-1.4, 1.9, H + 0.2), (-1.4, 1.9, H + 2.6), 0.08, "metal", STEEL)
save("buildings", "centre_lift_house", close=build(True), near=middle(), far=far)
