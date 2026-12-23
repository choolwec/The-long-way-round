"""A roof unit for one floor of air conditioning: casing, coil, fan on top, pipes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(fine):
    m = Kit()
    b = 0.025 if fine else 0
    for s in (-1, 1):
        m.box((0, s * 0.5, 0.08), (1.2, 0.12, 0.16), "concrete", 0x9c968c)
    m.box((0, 0, 0.70), (1.05, 1.35, 1.06), "matte", 0xd0d2cd, bevel=b)
    # Coil: a dark opening with fins on three sides.
    for sx, sy, wide in ((1, 0, 1.1), (0, 1, 0.8), (0, -1, 0.8)):
        x, y = sx * 0.525, sy * 0.675
        m.box((x, y, 0.72), (0.03 if sx else wide, 0.03 if sy else wide, 0.78), "matte", 0x2d3133)
        n = 9 if fine else 4
        for i in range(n):
            z = 0.38 + i * 0.68 / (n - 1)
            m.box((x + sx * 0.02, y + sy * 0.02, z), (0.03 if sx else wide, 0.03 if sy else wide, 0.022 if fine else 0.04), "metal", 0xaeb3b5)
    m.box((-0.54, 0.35, 0.75), (0.03, 0.45, 0.7), "matte", 0xbcbfba, bevel=0.01 if fine else 0)
    fan(m, (0, 0, 1.23), 0.44, 22 if fine else 10, 5 if fine else 3, ring=0xb8bcbd, h=0.13)
    if fine:
        for i in range(4):
            a = i / 4 * math.pi
            c, s = 0.47 * math.cos(a), 0.47 * math.sin(a)
            m.tube((-c, -s, 1.385), (c, s, 1.385), 0.008, "metal", 0x8a8f92, sides=3, caps=False)
        for r in (0.18, 0.32):
            m.lathe([(r + 0.008, 1.385), (r, 1.393), (r - 0.008, 1.385), (r, 1.377), (r + 0.008, 1.385)], "metal", 0x8a8f92, sides=16)
    k = 6 if fine else 3
    for i, y in enumerate((-0.35, -0.22)):
        m.sweep([(-0.52, y, 0.42), (-0.75, y, 0.42), (-0.82, y, 0.35), (-0.84, y, 0.02)], 0.035, "matte", (0x3a3d3f, 0x8d5f42)[i], sides=k)
    m.occlude(reach=0.9)
    return grime(m, foot=0.2, high=0.5)


def middle():
    m = Kit()
    slab(m, (-0.42, 0.42), (-0.58, 0.58), (0, 0.17), "matte", 0x5a5751, "tb")
    slab(m, (-0.525, 0.525), (-0.675, 0.675), (0.17, 1.23), "matte", 0xd0d2cd, "b")
    q = lambda y0, y1, z0, z1, e: [(0.525 + e, y0, z0), (0.525 + e, y1, z0), (0.525 + e, y1, z1), (0.525 + e, y0, z1)]
    m.face(q(-0.55, 0.55, 0.33, 1.11, 0.01), "matte", BLACK)
    for i in range(2):
        z = 0.5 + i * 0.32
        m.face(q(-0.55, 0.55, z, z + 0.07, 0.02), "metal", 0xaeb3b5)
        for s in (-1, 1):
            p = [(-0.4 * s, s * 0.69, z + 0.07), (0.4 * s, s * 0.69, z + 0.07), (0.4 * s, s * 0.69, z), (-0.4 * s, s * 0.69, z)]
            m.face(p, "matte", 0x4a5054)
    light_fan(m, (0, 0, 1.23), 0.44, 7, 0xb8bcbd, 0.13)
    m.occlude(reach=0.9)
    return grime(m, foot=0.2, high=0.5)


far = Kit()
slab(far, (-0.52, 0.52), (-0.67, 0.67), (0.1, 1.24), "matte", 0x8d9190, "b", {"t": 0xc8cac6, "k": 0xa8aba8})
disc(far, (0, 0, 1.27), 0.46, "matte", 0x33373a, 8)
save("buildings", "centre_fan", close=build(True), near=middle(), far=far)
