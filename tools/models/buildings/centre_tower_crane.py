"""The head of a tower crane: turntable, cab, jib of 32 m along +x, counterweights, tie bars, trolley and hook. It stands on centre_crane_mast."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


Y, GRY = 0xbb9136, 0xc9ccc8
J, B, TOP, Z = 32.0, 11.5, 8.6, 2.2


def truss(m, x0, x1, n, fine, w=0.65, h=1.35):
    """A three-cornered lattice beam: two rails below, one above."""
    k = 5 if fine else 3
    for s in (-1, 1):
        m.tube((x0, s * w, Z), (x1, s * w, Z), 0.085, "matte", Y, sides=k + 1)
    m.tube((x0, 0, Z + h), (x1 - 0.6, 0, Z + h), 0.085, "matte", Y, sides=k + 1)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        c = (a + b) / 2
        for s in (-1, 1):
            m.tube((a, s * w, Z), (c, 0, Z + h), 0.042, "matte", shade(Y, 0.95), sides=k, caps=False)
            m.tube((c, 0, Z + h), (b, s * w, Z), 0.042, "matte", shade(Y, 0.95), sides=k, caps=False)
        if fine or i % 2 == 0:
            m.tube((a, -w, Z), (a, w, Z), 0.035, "matte", shade(Y, 0.95), sides=k, caps=False)
            if fine:
                m.tube((a, -w, Z), (b, w, Z), 0.03, "matte", shade(Y, 0.95), sides=3, caps=False)


def build(fine):
    m = Kit()
    b = 0.03 if fine else 0
    # Turntable and the tower top.
    m.box((0, 0, 0.35), (2.0, 2.0, 0.7), "matte", Y, bevel=b)
    m.lathe([(1.1, 0.7), (1.25, 0.8), (1.25, 1.1), (1.1, 1.2), (0, 1.2)], "metal", 0x5a6266, sides=20 if fine else 10)
    m.box((0, 0, 1.55), (1.9, 1.7, 0.8), "matte", Y, bevel=b)
    for s in (-1, 1):
        for x in (-0.7, 0.7):
            m.tube((x, s * 0.7, 1.9), (0, s * 0.12, TOP), 0.09, "matte", Y, sides=5 if fine else 4)
        for i in range(4 if fine else 2):
            t0, t1 = i / (4 if fine else 2), (i + 1) / (4 if fine else 2)
            p = lambda t, x: (x * 0.7 * (1 - t), s * (0.7 - 0.58 * t), 1.9 + (TOP - 1.9) * t)
            m.tube(p(t0, -1 if i % 2 else 1), p(t1, 1 if i % 2 else -1), 0.045, "matte", Y, sides=4 if fine else 3, caps=False)
    m.box((0, 0, TOP + 0.05), (0.5, 0.5, 0.3), "metal", DARK)
    truss(m, 0.9, J, 15 if fine else 9, fine)
    # Counter jib with a floor, rails, winch and blocks.
    m.box((-B / 2 - 0.4, 0, Z), (B - 0.6, 1.5, 0.16), "metal", 0x868c90)
    for s in (-1, 1):
        m.box((-B / 2 - 0.4, s * 0.8, Z), (B - 0.6, 0.14, 0.34), "matte", Y)
        rail(m, [(-0.9, s * 0.82, Z + 0.1), (-4.0, s * 0.82, Z + 0.1), (-7.4, s * 0.82, Z + 0.1)], 1.0, r=0.03, col=Y, sides=5 if fine else 3, mid=fine)
    m.box((-6.0, 0, Z + 0.65), (1.8, 1.1, 1.1), "matte", 0x4f7f8a, bevel=b)
    m.tube((-4.3, -0.55, Z + 0.55), (-4.3, 0.55, Z + 0.55), 0.42, "metal", 0x5a6266, sides=12 if fine else 7)
    for i in range(3):
        m.box((-8.7 - i * 0.95, 0, Z - 0.15), (0.86, 1.25, 2.5), "concrete", (0xb0a99d, 0xa59e92, 0xb6afa3)[i], bevel=b)
    # Tie bars.
    for x, zz in ((J * 0.36, Z + 1.35), (J * 0.74, Z + 1.35), (-B + 1.2, Z + 0.1)):
        for s in ((-0.1, 0.1) if fine else (0,)):
            m.tube((0, s, TOP), (x, s * (6 if x < 0 else 1), zz), 0.04 if fine else 0.06, "metal", 0x7d8488, sides=4 if fine else 3, caps=False)
    # Cab beside the jib, all glass in front.
    m.box((1.55, -1.45, 1.55), (1.7, 1.2, 1.9), "matte", GRY, bevel=0.05 if fine else 0)
    m.box((2.38, -1.45, 1.65), (0.08, 1.02, 1.4), "glass", GLASS)
    m.box((1.75, -2.06, 1.8), (1.1, 0.04, 0.9), "glass", GLASS)
    m.box((1.75, -0.84, 1.8), (1.1, 0.04, 0.9), "glass", GLASS)
    # Trolley, ropes and hook block.
    x = 21.0
    m.box((x, 0, Z - 0.2), (1.5, 1.35, 0.2), "metal", 0x5a6266, bevel=b)
    for dx in (-0.35, 0.35):
        for s in (-0.12, 0.12):
            m.tube((x + dx, s, Z - 0.3), (x + dx * 0.5, s, -1.7), 0.022 if fine else 0.035, "metal", 0x3a3f42, sides=3, caps=False)
    m.box((x, 0, -1.95), (0.55, 0.34, 0.6), "matte", RED, bevel=b)
    m.sweep([(x, 0, -2.2), (x, 0, -2.45), (x + 0.16, 0, -2.62), (x + 0.02, 0, -2.8), (x - 0.14, 0, -2.68)], 0.05, "metal", 0x33383b, sides=6 if fine else 3)
    m.occlude(reach=1.0, strength=0.4, ground=False)
    k = 6 if fine else 4
    for p in ((0, 0, TOP + 0.2), (J - 0.3, 0, Z + 0.3), (-B + 0.3, 0, Z + 1.15)):
        m.lathe([(0.12, 0), (0.16, 0.05), (0.16, 0.24), (0, 0.34)], "lamp", 0xff2a18, at=p, sides=k)
    return m


def lattice(m, n, w, both):
    """The jib in flat bars: two rails below, one above and slanting bars between."""
    for s in (-1, 1):
        m.tube((0.9, s * 0.65, Z), (J, s * 0.65, Z), w * 0.95, "matte", Y, sides=3, caps=False)
    m.tube((0.9, 0, Z + 1.35), (J - 0.6, 0, Z + 1.35), w * 0.95, "matte", Y, sides=3, caps=False)
    for i in range(n):
        a, b = 0.9 + (J - 0.9) * i / n, 0.9 + (J - 0.9) * (i + 1) / n
        c = (a + b) / 2
        for s in (-1, 1):
            for x in (a, b):
                q = [(x - w * 0.7, s * 0.65, Z), (x + w * 0.7, s * 0.65, Z), (c + w * 0.7, 0, Z + 1.35), (c - w * 0.7, 0, Z + 1.35)]
                m.face(q[::-s], "matte", shade(Y, 0.95), both=both)


def middle():
    m = Kit()
    slab(m, (-1, 1), (-1, 1), (0, 0.7), "matte", Y, "b")
    m.lathe([(1.2, 0.7), (1.2, 1.2)], "metal", 0x5a6266, sides=8)
    slab(m, (-0.95, 0.95), (-0.85, 0.85), (1.15, 1.95), "matte", Y, "")
    for s in (-1, 1):
        for x in (-0.7, 0.7):
            m.tube((x, s * 0.7, 1.9), (0, s * 0.12, TOP), 0.12, "matte", Y, sides=3, caps=False)
        strip(m, (-0.7, s * 0.7, 1.9), (0.35, s * 0.4, 5.2), 0.1, "matte", Y)
        strip(m, (0.35, s * 0.4, 5.2), (-0.12, s * 0.2, 7.4), 0.1, "matte", Y)
    lattice(m, 8, 0.1, True)
    slab(m, (-B + 0.0, -0.6), (-0.85, 0.85), (Z - 0.17, Z + 0.17), "matte", Y, "f", {"t": 0x868c90})
    for s in (-1, 1):
        strip(m, (-0.9, s * 0.82, Z + 1.1), (-7.4, s * 0.82, Z + 1.1), 0.07, "metal", Y)
        for x in (-0.9, -4.0, -7.4):
            strip(m, (x, s * 0.82, Z + 0.1), (x, s * 0.82, Z + 1.1), 0.07, "metal", Y)
    slab(m, (-6.9, -5.1), (-0.55, 0.55), (Z + 0.15, Z + 1.2), "matte", 0x4f7f8a, "b")
    for i in range(3):
        slab(m, (-9.13 - i * 0.95, -8.27 - i * 0.95), (-0.62, 0.62), (Z - 1.4, Z + 1.1), "concrete", (0xb0a99d, 0xa59e92, 0xb6afa3)[i], "")
    for x, zz in ((J * 0.36, Z + 1.35), (J * 0.74, Z + 1.35), (-B + 1.2, Z + 0.1)):
        strip(m, (0, 0, TOP), (x, 0, zz), 0.11, "metal", 0x7d8488)
    slab(m, (0.7, 2.4), (-2.05, -0.85), (0.6, 2.5), "matte", GRY, "", {"b": 0x8a8d8a})
    m.face([(2.42, -1.95, 0.95), (2.42, -0.95, 0.95), (2.42, -0.95, 2.35), (2.42, -1.95, 2.35)], "glass", GLASS)
    m.face([(1.2, -2.07, 1.35), (2.3, -2.07, 1.35), (2.3, -2.07, 2.25), (1.2, -2.07, 2.25)], "glass", GLASS)
    x = 21.0
    slab(m, (x - 0.75, x + 0.75), (-0.67, 0.67), (Z - 0.3, Z - 0.1), "metal", 0x5a6266, "")
    for dx in (-0.3, 0.3):
        strip(m, (x + dx, 0, Z - 0.3), (x + dx * 0.5, 0, -1.7), 0.08, "metal", 0x3a3f42)
    slab(m, (x - 0.28, x + 0.28), (-0.17, 0.17), (-2.25, -1.65), "matte", RED, "")
    strip(m, (x, 0, -2.25), (x, 0, -2.8), 0.2, "metal", 0x33383b)
    m.occlude(reach=0.8, strength=0.3, ground=False)
    for p in ((0, 0, TOP), (J - 0.3, 0, Z + 0.2), (-B + 0.3, 0, Z + 1.1)):
        m.lathe([(0, 0), (0.18, 0.2), (0, 0.4)], "lamp", 0xff2a18, at=p, sides=3)
    return m


far = Kit()
lattice(far, 5, 0.2, False)
slab(far, (-B, -0.8), (-0.85, 0.85), (Z - 0.16, Z + 0.2), "matte", Y, "f")
slab(far, (-11.1, -8.2), (-0.62, 0.62), (Z - 1.4, Z + 1.1), "concrete", 0xa8a195, "")
far.tube((0, 0, 0), (0, 0, TOP), 0.95, "matte", Y, sides=4, r2=0.2, caps=False)
slab(far, (0.7, 2.42), (-2.05, -0.85), (0.6, 2.5), "matte", GRY, "bkl", {"f": 0x2c3a42})
for x, zz in ((J * 0.74, Z + 1.35), (-B + 1.2, Z + 0.1)):
    strip(far, (0, 0, TOP), (x, 0, zz), 0.16, "metal", 0x7d8488)
strip(far, (21.0, 0, Z), (21.0, 0, -2.8), 0.3, "metal", 0x3a3f42)
far.lathe([(0.24, TOP), (0, TOP + 0.5)], "lamp", 0xff2a18, sides=3)
save("buildings", "centre_tower_crane", close=build(True), near=middle(), far=far)
