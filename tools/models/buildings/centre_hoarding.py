"""Three metres of the fence round a building site, along y, with its feet behind at -x. The boards take the colour they are given."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(fine):
    m = Kit()
    n = 6 if fine else 3
    for i in range(n):
        y = -1.5 + (i + 0.5) * 3 / n
        m.box((0.02 * (i % 2), y, 1.15), (0.05, 3 / n - 0.012, 2.1), "body", shade(0xf4f4f0, 0.93 + 0.1 * ((i * 0.618) % 1)))
    m.box((0.02, 0, 2.23), (0.12, 3.0, 0.07), "body", 0xb8b8b4)
    for i in range(6 if fine else 3):
        w = 3 / (6 if fine else 3)
        m.box((0.03, -1.5 + (i + 0.5) * w, 0.22), (0.06, w, 0.24), "matte", 0xc99a30 if i % 2 == 0 else 0x35383a)
    for y in (-1.2, 1.2):
        m.box((-0.08, y, 1.1), (0.09, 0.09, 2.2), "matte", 0x8a6a48)
        m.tube((-0.1, y, 1.7), (-0.95, y, 0.12), 0.035, "matte", 0x8a6a48, sides=4 if fine else 3)
        m.box((-0.85, y, 0.12), (0.5, 0.45, 0.24), "concrete", 0x9c958a, bevel=0.03 if fine else 0)
    m.occlude(reach=0.9, strength=0.4)
    m.box((0.02, 0, 2.33), (0.12, 0.12, 0.12), "lamp", 0xff9a28)
    return grime(m, foot=0.2, high=0.5)


def middle():
    m = Kit()
    q = lambda x, y0, y1, z0, z1: [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    for i in range(3):
        m.face(q(0.04, i - 1.5, i - 0.5, 0.1, 2.2), "body", shade(0xf4f4f0, 0.93 + 0.1 * ((i * 0.618) % 1)))
        m.face(q(0.06, i - 1.5, i - 0.5, 0.1, 0.34), "matte", 0xc99a30 if i % 2 == 0 else 0x35383a)
    m.face(q(-0.03, -1.5, 1.5, 0.1, 2.2)[::-1], "body", 0xa8a8a4)
    slab(m, (-0.05, 0.08), (-1.5, 1.5), (2.18, 2.27), "body", 0xb8b8b4, "blr")
    for y in (-1.2, 1.2):
        strip(m, (-0.05, y, 1.7), (-0.95, y, 0.12), 0.09, "matte", 0x8a6a48)
        slab(m, (-1.1, -0.6), (y - 0.22, y + 0.22), (0, 0.24), "concrete", 0x9c958a, "bf")
    m.occlude(reach=0.7, strength=0.35)
    m.lathe([(0.09, 2.27), (0, 2.42)], "lamp", 0xff9a28, sides=3)
    return grime(m, foot=0.2, high=0.5)


far = Kit()
slab(far, (-0.05, 0.06), (-1.5, 1.5), (0, 2.28), "body", 0xdededa, "blr")
far.face([(0.07, -1.5, 0.1), (0.07, 1.5, 0.1), (0.07, 1.5, 0.35), (0.07, -1.5, 0.35)], "matte", 0x8a7038)
far.face([(-1.05, -1.4, 0.05), (-0.1, -1.4, 1.2), (-0.1, 1.4, 1.2), (-1.05, 1.4, 0.05)][::-1], "matte", 0x7a6a56)
save("buildings", "centre_hoarding", close=build(True), near=middle(), far=far)
