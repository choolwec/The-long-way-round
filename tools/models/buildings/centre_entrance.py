"""The way into an office: stone surround, glass doors, steps, a hung canopy and two planters. x = 0 is the wall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *

FRAME, TRIM = 0x33383c, 0xa8aeb0
LOBBY = 0x403a30  # behind the doors: dark by day, a lit hall at night


def build(fine):
    m = Kit()
    b = 0.03 if fine else 0
    # Surround: two piers with a plinth, and a lintel with a drip.
    for s in (-1, 1):
        m.box((0.3, s * 2.95, 2.0), (0.6, 0.6, 4.0), "body", 0xf4f2ee, bevel=b)
        m.box((0.34, s * 2.95, 0.22), (0.68, 0.7, 0.44), "body", 0xc4c1bb, bevel=b)
        if fine:
            m.box((0.605, s * 2.95, 2.3), (0.03, 0.24, 1.3), "metal", FRAME, bevel=0.01)
            m.box((0.63, s * 2.95, 2.3), (0.05, 0.14, 1.14), "lamp", 0xe8c890)
    m.box((0.32, 0, 4.12), (0.64, 6.5, 0.5), "body", 0xf4f2ee, bevel=b)
    m.box((0.38, 0, 4.42), (0.8, 6.7, 0.12), "body", 0xd8d5ce, bevel=0.02 if fine else 0)
    # Steps, wide enough to come round the piers.
    m.box((0.85, 0, 0.075), (1.7, 5.9, 0.15), "concrete", 0xb9b2a6, bevel=0.02 if fine else 0)
    m.box((0.65, 0, 0.225), (1.3, 5.3, 0.15), "concrete", 0xc6bfb2, bevel=0.02 if fine else 0)
    m.box((0.85, 0, 0.303), (0.8, 2.6, 0.012), "matte", 0x2e2b2a)
    # Glass: side lights, four door leaves and the lit band above them.
    zs, top = 0.3, 2.62
    m.face([(0.14, -2.65, zs), (0.14, 2.65, zs), (0.14, 2.65, top), (0.14, -2.65, top)], "glass", GLASS)
    m.face([(0.15, -1.6, zs), (0.15, 1.6, zs), (0.15, 1.6, top), (0.15, -1.6, top)], "lamp", LOBBY)
    m.face([(0.14, -2.65, top), (0.14, 2.65, top), (0.14, 2.65, 3.88), (0.14, -2.65, 3.88)], "lamp", 0x4f4636)
    for y in (-2.6, -1.62, 1.62, 2.6):
        m.box((0.2, y, 2.08), (0.14, 0.09, 3.58), "metal", FRAME)
    m.box((0.2, 0, top), (0.16, 5.2, 0.12), "metal", FRAME)
    for i in range(1, 6):
        m.box((0.17, -2.65 + i * 5.3 / 6, 3.27), (0.07, 0.045, 1.2), "metal", FRAME)
    for s in (-1, 1):
        for k in (0, 1):
            y = s * (0.41 + k * 0.8)
            x = 0.2 + 0.05 * k
            m.box((x, y - s * 0.37, 1.45), (0.06, 0.06, 2.3), "metal", TRIM)
            m.box((x, y + s * 0.37, 1.45), (0.06, 0.06, 2.3), "metal", TRIM)
            m.box((x, y, 0.4), (0.06, 0.72, 0.16), "metal", TRIM)
            m.box((x, y, 2.52), (0.06, 0.72, 0.08), "metal", TRIM)
        m.tube((0.31, s * 0.13, 1.0), (0.31, s * 0.13, 1.9), 0.022, "metal", 0xd8dadb, sides=8 if fine else 4)
        if fine:
            for z in (1.1, 1.8):
                m.tube((0.2, s * 0.13, z), (0.31, s * 0.13, z), 0.014, "metal", 0xd8dadb, sides=6)
            m.box((0.15, s * 2.12, 1.2), (0.02, 0.9, 0.08), "metal", 0xc8ccce)
    # Canopy: a steel edge round panes of glass, hung on four rods.
    z = 3.42
    for x, d in ((2.24, 0.12), (0.7, 0.1)):
        m.box((x, 0, z), (d, 5.3, 0.24), "metal", FRAME, bevel=0.015 if fine else 0)
    n = 4
    for i in range(n + 1):
        m.box((1.45, -2.6 + i * 5.2 / n, z), (1.5, 0.1, 0.18), "metal", FRAME)
    m.box((1.45, 0, z + 0.1), (1.5, 5.16, 0.03), "glass", 0x3f5a62)
    m.box((2.31, 0, z), (0.02, 5.32, 0.07), "metal", 0xc8ccce)
    for i in range(n):
        y = -2.6 + (i + 0.5) * 5.2 / n
        m.box((1.5, y, z - 0.05), (0.26, 0.26, 0.05), "metal", TRIM)
        m.box((1.5, y, z - 0.085), (0.18, 0.18, 0.03), "lamp", 0xffe2ae)
    for y in (-2.6, -0.87, 0.87, 2.6):
        m.tube((0.62, y, 4.25), (2.18, y, z + 0.12), 0.022, "metal", TRIM, sides=6 if fine else 3)
    # Handrails, and a planter on either side.
    for s in (-1, 1):
        rail(m, [(0.62, s * 2.45, 0.3), (1.62, s * 2.45, 0.15)], 0.9, sides=6 if fine else 3, mid=fine)
        m.box((0.75, s * 3.85, 0.3), (0.72, 1.0, 0.6), "concrete", 0x8d8880, bevel=0.04 if fine else 0, top=(1.08, 1.06))
        m.box((0.75, s * 3.85, 0.6), (0.62, 0.9, 0.04), "dirt", 0x5a4432)
        k = (6, 9) if fine else (4, 6)
        bush(m, (0.75, s * 3.62, 0.86), (0.36, 0.38, 0.42), 1 + s, *k)
        bush(m, (0.74, s * 4.06, 0.78), (0.32, 0.32, 0.34), 4 + s, *k, col=0x54702c)
        if fine:
            for j in range(6):
                bush(m, (0.55 + 0.42 * ((j * 0.618) % 1), s * (3.45 + 0.8 * ((j * 0.382) % 1)), 0.72), (0.09, 0.09, 0.09), j, 3, 5, col=0x9a4a5a)
    m.occlude(reach=1.6)
    return grime(m, foot=0.15, high=0.5)


def middle():
    m = Kit()
    for s in (-1, 1):
        slab(m, (0, 0.6), (s * 2.95 - 0.3, s * 2.95 + 0.3), (0.44, 3.87), "body", 0xf4f2ee, "btk")
        slab(m, (0, 0.68), (s * 2.95 - 0.35, s * 2.95 + 0.35), (0, 0.44), "body", 0xc4c1bb, "bk")
    slab(m, (0, 0.64), (-3.25, 3.25), (3.87, 4.36), "body", 0xf4f2ee, "tk")
    slab(m, (0, 0.78), (-3.35, 3.35), (4.36, 4.48), "body", 0xd8d5ce, "k")
    slab(m, (0, 1.7), (-2.95, 2.95), (0, 0.15), "concrete", 0xb9b2a6, "bk")
    slab(m, (0, 1.3), (-2.65, 2.65), (0.15, 0.3), "concrete", 0xc6bfb2, "bk")
    m.face([(0.45, -1.3, 0.306), (1.25, -1.3, 0.306), (1.25, 1.3, 0.306), (0.45, 1.3, 0.306)], "matte", 0x3a3634)
    q = lambda x, y0, y1, z0, z1: [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    m.face(q(0.14, -2.65, 2.65, 0.3, 2.62), "glass", GLASS)
    m.face(q(0.15, -1.6, 1.6, 0.3, 2.62), "lamp", LOBBY)
    m.face(q(0.14, -2.65, 2.65, 2.62, 3.88), "lamp", 0x4f4636)
    for y in (-2.6, -1.62, 1.62, 2.6):
        slab(m, (0.14, 0.27), (y - 0.05, y + 0.05), (0.3, 3.87), "metal", FRAME, "btk")
    slab(m, (0.14, 0.28), (-2.6, 2.6), (2.56, 2.68), "metal", FRAME, "klr")
    for i in range(1, 6):
        m.face(q(0.2, -2.68 + i * 5.3 / 6, -2.62 + i * 5.3 / 6, 2.66, 3.87), "metal", FRAME)
    for y in (-0.8, 0.0, 0.8):
        m.face(q(0.2, y - 0.07, y + 0.07, 0.3, 2.56), "metal", TRIM)
    for z in (0.3, 2.44):
        m.face(q(0.21, -1.58, 1.58, z, z + 0.13), "metal", TRIM)
    # Canopy: frame, glass, lamps, rods.
    z = 3.42
    slab(m, (0.65, 2.3), (-2.65, 2.65), (z - 0.12, z + 0.1), "metal", FRAME, "kt", {"b": 0x565c60})
    m.face([(0.65, -2.65, z + 0.1), (2.3, -2.65, z + 0.1), (2.3, 2.65, z + 0.1), (0.65, 2.65, z + 0.1)], "glass", 0x3f5a62)
    for i in range(5):
        y = -2.62 + i * 5.24 / 4
        m.face([(0.65, y - 0.05, z + 0.11), (2.3, y - 0.05, z + 0.11), (2.3, y + 0.05, z + 0.11), (0.65, y + 0.05, z + 0.11)], "metal", FRAME)
        if i < 4:
            m.face([(1.35, y + 0.75, z - 0.13), (1.65, y + 0.75, z - 0.13), (1.65, y + 0.5, z - 0.13), (1.35, y + 0.5, z - 0.13)], "lamp", 0xffe2ae)
            m.tube((0.62, (-2.6, -0.87, 0.87, 2.6)[i], 4.25), (2.18, (-2.6, -0.87, 0.87, 2.6)[i], z + 0.1), 0.028, "metal", TRIM, sides=3, caps=False)
    m.face(q(2.32, -2.66, 2.66, z - 0.03, z + 0.04), "metal", 0xc8ccce)
    for s in (-1, 1):
        y = s * 2.45
        m.tube((0.62, y, 1.2), (1.62, y, 1.05), 0.028, "metal", STEEL, sides=3, caps=False)
        for x, z0 in ((0.62, 0.3), (1.62, 0.15)):
            m.tube((x, y, z0), (x, y, z0 + 0.9), 0.028, "metal", STEEL, sides=3, caps=False)
        slab(m, (0.38, 1.12), (s * 3.85 - 0.5, s * 3.85 + 0.5), (0, 0.6), "concrete", 0x8d8880, "b", {"t": 0x5a4432})
        bush(m, (0.75, s * 3.62, 0.86), (0.36, 0.38, 0.42), 1 + s, 3, 5)
        bush(m, (0.74, s * 4.06, 0.78), (0.32, 0.32, 0.34), 4 + s, 3, 5, col=0x54702c)
    m.occlude(reach=1.6)
    return grime(m, foot=0.15, high=0.5)


def far():
    m = Kit()
    for s in (-1, 1):
        slab(m, (0, 0.6), (s * 2.95 - 0.3, s * 2.95 + 0.3), (0, 4), "body", 0xd8d5ce, "btk")
        slab(m, (0.4, 1.1), (s * 3.85 - 0.45, s * 3.85 + 0.45), (0, 1.1), "roof", 0x46602a, "bk")
    slab(m, (0, 0.7), (-3.3, 3.3), (3.9, 4.48), "body", 0xe0ddd6, "bk")
    m.face([(0.14, -2.65, 0.3), (0.14, 2.65, 0.3), (0.14, 2.65, 2.7), (0.14, -2.65, 2.7)], "glass", 0x2c3a42)
    m.face([(0.15, -1.6, 0.3), (0.15, 1.6, 0.3), (0.15, 1.6, 2.7), (0.15, -1.6, 2.7)], "lamp", LOBBY)
    m.face([(0.14, -2.65, 2.7), (0.14, 2.65, 2.7), (0.14, 2.65, 3.9), (0.14, -2.65, 3.9)], "lamp", 0x4f4636)
    slab(m, (0.65, 2.3), (-2.65, 2.65), (3.32, 3.54), "metal", 0x4a5a60, "k")
    slab(m, (0, 1.7), (-2.95, 2.95), (0, 0.26), "concrete", 0xb0a99c, "bk")
    for s in (-1, 0, 1):
        slab(m, (0.15, 0.24), (s * 1.62 - 0.06, s * 1.62 + 0.06), (0.3, 3.9), "metal", 0x70777b, "btk")
    return m


save("buildings", "centre_entrance", close=build(True), near=middle(), far=far())
