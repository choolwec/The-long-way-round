"""Six metres of pipes on a steel trestle, along x, for the side of a works."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


RUNS = [(-0.62, 3.05, 0.24, 0xc6cac9), (0.0, 2.98, 0.16, 0x4f7f62), (0.36, 2.93, 0.11, 0xc99a30), (0.68, 2.95, 0.13, 0xa8443a)]


def build(fine):
    m = Kit()
    k = 14 if fine else 7
    for x in (-2.0, 2.0):
        for y in (-0.95, 0.95):
            m.box((x, y, 0.1), (0.4, 0.4, 0.2), "concrete", 0x9c958a)
            m.box((x, y, 1.75), (0.14, 0.14, 3.3), "metal", 0x6f767a)
        m.box((x, 0, 2.75), (0.16, 2.1, 0.14), "metal", 0x6f767a)
        m.box((x, 0, 1.5), (0.1, 1.9, 0.1), "metal", 0x6f767a)
        m.tube((x, -0.9, 1.5), (x, 0.9, 2.7), 0.035, "metal", 0x6f767a, sides=4 if fine else 3)
    for y in (-0.95, 0.95):
        m.box((0, y, 3.35), (6.0, 0.08, 0.12), "metal", 0x6f767a)
    for y, z, r, c in RUNS:
        m.tube((-3.0, y, z), (3.0, y, z), r, "metal" if r > 0.2 else "matte", c, sides=k, caps=False)
        for x in ((-2.9, -1.0, 1.0, 2.9) if fine else (-1.0, 2.9)):
            m.tube((x - 0.04, y, z), (x + 0.04, y, z), r * 1.35, "metal", 0x8d9396, sides=k)
    # The green pipe drops to a pump, with a red wheel on the valve.
    m.sweep([(0.6, 0, 2.9), (0.6, 0.02, 2.55), (0.6, 0.05, 0.9), (0.6, 0.05, 0.5)], 0.14, "matte", 0x4f7f62, sides=k)
    m.tube((0.45, 0.05, 1.35), (0.75, 0.05, 1.35), 0.2, "metal", 0x5a6266, sides=k)
    m.tube((0.6, 0.05, 1.35), (0.6, 0.5, 1.35), 0.03, "metal", 0x8d9396, sides=5)
    m.lathe([(0.2, -0.02), (0.22, 0), (0.2, 0.02), (0.16, 0.02), (0.16, -0.02), (0.2, -0.02)], "matte", RED, at=(0.6, 0.5, 1.35), turn=(math.pi / 2, 0, 0), sides=k)
    m.box((0.5, 0.05, 0.12), (1.5, 0.8, 0.24), "concrete", 0x9c958a, bevel=0.02 if fine else 0)
    m.tube((0.35, 0.05, 0.5), (1.1, 0.05, 0.5), 0.23, "matte", 0x3f6f8a, sides=k)
    m.tube((-0.05, 0.05, 0.5), (0.35, 0.05, 0.5), 0.17, "matte", 0x5a6266, sides=k)
    if fine:
        for i in range(5):
            m.tube((0.45 + i * 0.12, 0.05, 0.5), (0.48 + i * 0.12, 0.05, 0.5), 0.25, "matte", 0x35607a, sides=k)
        m.box((-2.2, -0.62, 3.36), (0.5, 0.3, 0.1), "metal", 0x8d9396)
    m.occlude(reach=1.2, strength=0.5)
    return grime(m, foot=0.2, high=0.8)


def middle():
    m = Kit()
    for x in (-2.0, 2.0):
        for y in (-0.95, 0.95):
            slab(m, (x - 0.07, x + 0.07), (y - 0.07, y + 0.07), (0, 3.4), "metal", 0x6f767a, "bt")
        slab(m, (x - 0.08, x + 0.08), (-1.05, 1.05), (2.66, 2.82), "metal", 0x6f767a, "lr")
        m.tube((x, -0.9, 1.5), (x, 0.9, 2.7), 0.04, "metal", 0x6f767a, sides=3, caps=False)
    for y in (-0.95, 0.95):
        slab(m, (-3, 3), (y - 0.04, y + 0.04), (3.29, 3.41), "metal", 0x6f767a, "fk")
    for y, z, r, c in RUNS:
        m.tube((-3.0, y, z), (3.0, y, z), r, "metal" if r > 0.2 else "matte", c, sides=6, caps=False)
        m.lathe([(r, -0.05), (r * 1.35, -0.04), (r * 1.35, 0.04), (r, 0.05)], "metal", 0x8d9396, at=(-1.0, y, z), turn=(0, math.pi / 2, 0), sides=6)
    m.tube((0.6, 0.05, 0.4), (0.6, 0, 2.9), 0.14, "matte", 0x4f7f62, sides=5, caps=False)
    m.box((0.6, 0.05, 1.35), (0.36, 0.36, 0.36), "metal", 0x5a6266)
    disc(m, (0, 0, 0), 0.01, "metal", 0x5a6266, 3)
    m.lathe([(0.22, 0), (0, 0.03)], "matte", RED, at=(0.6, 0.45, 1.35), turn=(-math.pi / 2, 0, 0), sides=7)
    slab(m, (-0.25, 1.25), (-0.35, 0.45), (0, 0.24), "concrete", 0x9c958a, "b")
    m.tube((0.3, 0.05, 0.5), (1.1, 0.05, 0.5), 0.24, "matte", 0x3f6f8a, sides=6)
    m.occlude(reach=1.2, strength=0.5)
    return grime(m, foot=0.2, high=0.8)


far = Kit()
for x in (-2.0, 2.0):
    for y in (-0.95, 0.95):
        far.face([(x + 0.1, y - 0.08, 0), (x + 0.1, y + 0.08, 0), (x + 0.1, y + 0.08, 3.4), (x + 0.1, y - 0.08, 3.4)], "metal", 0x6f767a, both=True)
        far.face([(x + 0.08, y, 0), (x - 0.08, y, 0), (x - 0.08, y, 3.4), (x + 0.08, y, 3.4)], "metal", 0x6f767a, both=True)
for y, z, r, c in RUNS:
    far.tube((-3, y, z), (3, y, z), r, "matte", c, sides=5, caps=False)
save("buildings", "centre_pipes", close=build(True), near=middle(), far=far)
