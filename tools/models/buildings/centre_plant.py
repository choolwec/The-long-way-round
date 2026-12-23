"""The machines on the roof of a large building: a chiller with four fans, a bent duct, pipes and a walkway. 8 m by 5 m."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def chiller(m, fine):
    """Along y at x = 1.0: a frame with sloping coils and fans on top."""
    b = 0.03 if fine else 0
    L = 6.4
    for s in (-1, 1):
        m.box((1.0 + s * 0.8, 0, 0.14), (0.22, L, 0.28), "metal", 0x6b7175)
    m.box((1.0, 0, 0.62), (1.9, L, 0.68), "matte", 0xc9ccc6, bevel=b)
    # Coils lean outwards on both sides, seen as a dark V.
    ring = lambda y: [(1.0 - 0.45, y, 0.96), (1.0 + 0.45, y, 0.96), (1.0 + 1.05, y, 2.1), (1.0 - 1.05, y, 2.1)]
    m.loft([ring(L / 2 - 0.05), ring(-L / 2 + 0.05)], "matte", 0x34393b)
    n = 26 if fine else 8
    for i in range(n):
        y = -L / 2 + 0.2 + i * (L - 0.4) / (n - 1)
        big = i % (5 if fine else 2) == 0
        for s in (-1, 1):
            m.tube((1.0 + s * 0.47, y, 0.95), (1.0 + s * 1.07, y, 2.1), 0.045 if big else 0.016, "metal", 0xc4c8c8 if big else 0x868b8e, sides=4 if big else 3, caps=False)
    m.box((1.0, 0, 2.2), (2.25, L + 0.1, 0.22), "matte", 0xd6d8d2, bevel=b)
    for i in range(4):
        fan(m, (1.0, -L / 2 + (i + 0.5) * L / 4, 2.31), 0.62, 20 if fine else 8, 6 if fine else 3, ring=0xb4b9ba, h=0.2)
    # Control box, and a red valve.
    m.box((1.0, L / 2 + 0.16, 0.9), (1.2, 0.34, 1.3), "matte", 0xb7bbb4, bevel=b)
    if fine:
        m.box((0.75, L / 2 + 0.34, 1.1), (0.4, 0.02, 0.5), "matte", 0x8f948f)
        m.box((1.3, L / 2 + 0.34, 1.2), (0.3, 0.02, 0.2), "glass", 0x1a2a30)


def duct(m, fine):
    b = 0.02 if fine else 0
    c = 0xb7bcbe
    m.box((-1.9, 0.3, 1.25), (1.0, 5.0, 0.75), "metal", c, bevel=b)
    m.box((-1.9, 3.0, 0.85), (1.0, 0.9, 1.7), "metal", c, bevel=b, top=(1, 1))
    m.box((-1.9, -2.55, 1.25), (1.0, 0.75, 1.0), "metal", 0xaab0b2, bevel=b)
    m.box((-0.75, -1.3, 1.25), (1.5, 0.8, 0.6), "metal", c, bevel=b)
    for y in ((-1.9, -0.9, 0.1, 1.1, 2.1) if fine else (-1.9, 0.1, 2.1)):
        m.box((-1.9, y, 1.25), (1.1, 0.07, 0.85), "metal", 0x8f9598)
    for y in (-1.8, 0.2, 1.9):
        for s in (-1, 1):
            m.box((-1.9 + s * 0.45, y + 0.3, 0.45), (0.07, 0.07, 0.9), "metal", 0x6b7175)
    # Cowl at the end, with a hood against rain.
    m.box((-1.9, -3.05, 1.55), (1.2, 0.5, 0.12), "metal", 0xaab0b2, turn=(0.5, 0, 0))
    m.box((-1.9, -2.94, 1.25), (0.8, 0.03, 0.75), "matte", BLACK)


def build(fine):
    m = Kit()
    m.box((0.95, 0, 0.03), (3.0, 7.4, 0.06), "concrete", 0x948f87)
    chiller(m, fine)
    duct(m, fine)
    # Lagged pipes from the chiller to the riser, one cold and one warm.
    k = 8 if fine else 4
    for i, (x, col) in enumerate(((-0.35, 0xe0e2de), (-0.65, 0xc9cbc6))):
        z = 0.42
        m.sweep([(0.3, 2.7 - i * 0.4, 0.62), (x + 0.12, 2.7 - i * 0.4, 0.6), (x, 2.55 - i * 0.4, z), (x, -2.6, z), (x, -2.85, z - 0.12), (x, -2.9, 0.0)], 0.11, "matte", col, sides=k)
        if fine:
            for y in (-2.0, -0.6, 0.8):
                m.tube((x, y - 0.03, z), (x, y + 0.03, z), 0.13, "metal", 0x9aa0a4, sides=10)
    m.tube((-0.35, 1.2, 0.42), (-0.35, 1.2, 0.78), 0.03, "metal", DARK, sides=5)
    m.lathe([(0.17, 0.77), (0.17, 0.81), (0, 0.81)], "matte", RED, at=(-0.35, 1.2, 0), sides=10 if fine else 5)
    # Walkway with a rail along the outside.
    m.box((2.85, 0, 0.35), (0.7, 6.8, 0.05), "metal", 0x7b8184)
    rail(m, [(3.15, -3.35, 0.38), (3.15, -1.1, 0.38), (3.15, 1.1, 0.38), (3.15, 3.35, 0.38)], 1.0, sides=6 if fine else 3, col=0xc9992e, mid=True)
    for y in (-3, 0, 3):
        m.box((2.85, y, 0.17), (0.6, 0.08, 0.32), "metal", 0x6b7175)
    m.occlude(reach=1.6)
    return grime(m, foot=0.15, high=0.5)


def middle():
    m = Kit()
    L = 6.4
    m.face([(-0.5, -3.7, 0.05), (2.4, -3.7, 0.05), (2.4, 3.7, 0.05), (-0.5, 3.7, 0.05)], "concrete", 0x948f87)
    slab(m, (0.05, 1.95), (-L / 2, L / 2), (0.1, 0.96), "matte", 0xc9ccc6, "b")
    ring = lambda y: [(0.55, y, 0.96), (1.45, y, 0.96), (2.05, y, 2.1), (-0.05, y, 2.1)]
    m.loft([ring(L / 2 - 0.05), ring(-L / 2 + 0.05)], "matte", 0x34393b)
    for i in range(5):
        y = -L / 2 + 0.1 + i * (L - 0.2) / 4
        for s in (-1, 1):
            q = [(1 + s * 0.48, y - 0.06, 0.95), (1 + s * 0.48, y + 0.06, 0.95), (1 + s * 1.09, y + 0.06, 2.1), (1 + s * 1.09, y - 0.06, 2.1)]
            m.face(q if s > 0 else q[::-1], "metal", 0xc4c8c8)
    slab(m, (-0.12, 2.12), (-L / 2 - 0.05, L / 2 + 0.05), (2.09, 2.31), "matte", 0xd6d8d2, "")
    for i in range(4):
        light_fan(m, (1.0, -L / 2 + (i + 0.5) * L / 4, 2.31), 0.62, 8, 0xb4b9ba, 0.2)
    slab(m, (0.4, 1.6), (L / 2, L / 2 + 0.33), (0.25, 1.55), "matte", 0xb7bbb4, "b")
    # Duct with its flanges, cowl and legs.
    c = 0xb7bcbe
    slab(m, (-2.4, -1.4), (-2.9, 2.6), (0.87, 1.63), "metal", c, "")
    slab(m, (-2.4, -1.4), (2.55, 3.45), (0, 1.72), "metal", c, "b")
    slab(m, (-1.4, 0.0), (-1.7, -0.9), (0.95, 1.55), "metal", c, "fk")
    for y in (-1.9, 0.1, 2.1):
        slab(m, (-2.45, -1.35), (y - 0.04, y + 0.04), (0.82, 1.68), "metal", 0x8f9598, "b")
    m.face([(-2.3, -2.92, 0.95), (-1.5, -2.92, 0.95), (-1.5, -2.92, 1.55), (-2.3, -2.92, 1.55)], "matte", BLACK)
    m.face([(-2.5, -3.3, 1.45), (-1.3, -3.3, 1.45), (-1.3, -2.85, 1.72), (-2.5, -2.85, 1.72)], "metal", 0xaab0b2, both=True)
    for y in (-1.6, 1.9):
        for x in (-2.35, -1.45):
            m.tube((x, y, 0), (x, y, 0.88), 0.05, "metal", 0x6b7175, sides=3, caps=False)
    for i, (x, col) in enumerate(((-0.35, 0xe0e2de), (-0.65, 0xc9cbc6))):
        m.sweep([(0.1, 2.6 - i * 0.4, 0.6), (x, 2.5 - i * 0.4, 0.42), (x, -2.8, 0.42), (x, -2.9, 0.0)], 0.11, "matte", col, sides=4)
    slab(m, (2.5, 3.2), (-3.4, 3.4), (0.3, 0.38), "metal", 0x7b8184, "b")
    for z in (0.9, 1.38):
        m.tube((3.15, -3.35, z), (3.15, 3.35, z), 0.025, "metal", 0xc9992e, sides=3, caps=False)
    for y in (-3.35, -1.1, 1.1, 3.35):
        m.tube((3.15, y, 0.38), (3.15, y, 1.38), 0.025, "metal", 0xc9992e, sides=3, caps=False)
    m.occlude(reach=1.6)
    return grime(m, foot=0.15, high=0.5)


far = Kit()
slab(far, (0.05, 1.95), (-3.2, 3.2), (0.1, 0.98), "matte", 0xb4b7b1, "bt")
for s in (-1, 1):
    p = [(1 + s * 0.6, -3.15, 0.98), (1 + s * 0.6, 3.15, 0.98), (1 + s * 1.05, 3.15, 2.1), (1 + s * 1.05, -3.15, 2.1)]
    far.face(p if s > 0 else p[::-1], "matte", 0x4a5053)
slab(far, (-0.12, 2.12), (-3.25, 3.25), (2.08, 2.34), "matte", 0xd2d4ce, "b")
for i in range(4):
    disc(far, (1, -3.2 + (i + 0.5) * 1.6, 2.38), 0.64, "matte", 0x2c3032, 8)
slab(far, (-2.4, -1.4), (-2.9, 2.6), (0.85, 1.65), "metal", 0xa8adaf, "b")
slab(far, (-2.4, -1.4), (2.5, 3.45), (0, 1.72), "metal", 0x9da3a5, "b")
slab(far, (-1.4, 0.05), (-1.7, -0.9), (0.95, 1.55), "metal", 0xa8adaf, "bfk")
slab(far, (3.12, 3.2), (-3.35, 3.35), (1.32, 1.4), "metal", 0xc9992e, "blr")
save("buildings", "centre_plant", close=build(True), near=middle(), far=far)
