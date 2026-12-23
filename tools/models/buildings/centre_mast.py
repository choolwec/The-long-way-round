"""A lattice mast for the roof of a tower, 12 m high, with aerials and red warning lamps. It may be stretched upwards."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


H, R0, R1 = 12.0, 0.75, 0.22


def leg(i, z):
    a = i / 3 * math.tau
    r = R0 + (R1 - R0) * min(1, z / 10.4)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def build(fine):
    m = Kit()
    red, white = 0xb5392c, 0xdcdcd6
    n = 9 if fine else 6
    zs = [10.4 * (1 - (1 - i / n) ** 1.25) for i in range(n + 1)]
    for i in range(3):
        m.box((leg(i, 0).x, leg(i, 0).y, 0.12), (0.36, 0.36, 0.24), "concrete", 0x9c968c)
        for k, (a, b) in enumerate(zip(zs, zs[1:])):
            c = red if k * 5 // n % 2 == 0 else white
            m.tube(leg(i, a), leg(i, b), 0.055, "metal", c, sides=6 if fine else 3, caps=False)
            j = (i + 1) % 3
            p, q = (leg(i, a), leg(j, b)) if k % 2 else (leg(j, a), leg(i, b))
            m.tube(p, q, 0.026, "metal", c, sides=4 if fine else 3, caps=False)
            m.tube(leg(i, b), leg(j, b), 0.026, "metal", c, sides=4 if fine else 3, caps=False)
    # Pole, ring of flat aerials, two round ones, lamps.
    m.tube((0, 0, 10.0), (0, 0, H), 0.06, "metal", white, sides=8 if fine else 4, r2=0.035)
    for i in range(3):
        a = i / 3 * math.tau + 0.5
        c, s = math.cos(a), math.sin(a)
        for z in (8.6, 6.4):
            m.tube((c * 0.25, s * 0.25, z), (c * 0.85, s * 0.85, z), 0.025, "metal", STEEL, sides=4 if fine else 3, caps=False)
            m.box((c * 0.92, s * 0.92, z), (0.12, 0.26, 1.7), "matte", 0xe6e6e0, turn=(0, 0.06, a), bevel=0.02 if fine else 0)
            if fine:
                m.tube((c * 0.82, s * 0.82, z - 1.0), (c * 0.82, s * 0.82, z + 1.0), 0.03, "metal", STEEL, sides=5)
    for z, a, r in ((4.6, 0.3, 0.45), (3.4, 2.9, 0.34)):
        c, s = math.cos(a), math.sin(a)
        d = Kit().lathe([(0, 0), (r, 0.02), (r, 0.2), (r * 0.6, 0.27), (0, 0.29)], "matte", 0xe0e0da, sides=16 if fine else 7)
        m.join(d, at=(c * 0.62, s * 0.62, z), turn=(0, math.pi / 2, a))
        m.tube((c * 0.3, s * 0.3, z), (c * 0.64, s * 0.64, z), 0.04, "metal", STEEL, sides=5)
    if fine:
        m.sweep([(0.1, 0.1, 0.3), (0.12, 0.1, 5), (0.05, 0.05, 9.8)], 0.04, "matte", 0x2a2d2f, sides=5)
        ladder(m, (0.36, 0.0, 0.3), 9.6, (1, 0), w=0.3, step=0.4)
    m.box((-0.2, -1.1, 0.55), (0.7, 0.5, 1.1), "matte", 0xb9beb8, bevel=0.02 if fine else 0)
    m.occlude(reach=0.6, strength=0.4)
    k = 8 if fine else 5
    m.lathe([(0.10, H), (0.14, H + 0.03), (0.14, H + 0.2), (0.08, H + 0.3), (0, H + 0.32)], "lamp", 0xff2a18, sides=k)
    for i in range(3 if fine else 2):
        p = leg(i, 5.4)
        m.lathe([(0.07, 0), (0.09, 0.14), (0, 0.2)], "lamp", 0xff2a18, at=(p.x * 1.25, p.y * 1.25, 5.4), sides=k)
    return m


def middle():
    m = Kit()
    red, white = 0xb5392c, 0xdcdcd6
    n = 5
    zs = [10.4 * (1 - (1 - i / n) ** 1.2) for i in range(n + 1)]
    for i in range(3):
        for k, (a, b) in enumerate(zip(zs, zs[1:])):
            c = (red, white)[k % 2]
            m.tube(leg(i, a), leg(i, b), 0.06, "metal", c, sides=3, caps=False)
            j = (i + 1) % 3
            p, q = (leg(i, a), leg(j, b)) if k % 2 else (leg(j, a), leg(i, b))
            m.tube(p, q, 0.03, "metal", c, sides=3, caps=False)
            m.tube(leg(i, b), leg(j, b), 0.03, "metal", c, sides=3, caps=False)
    m.tube((0, 0, 10.0), (0, 0, H), 0.06, "metal", white, sides=3, r2=0.035, caps=False)
    for i in range(3):
        a = i / 3 * math.tau + 0.5
        for z in (8.6, 6.4):
            m.box((0.92 * math.cos(a), 0.92 * math.sin(a), z), (0.12, 0.26, 1.7), "matte", 0xe6e6e0, turn=(0, 0.06, a))
            m.tube((0.2 * math.cos(a), 0.2 * math.sin(a), z), (0.88 * math.cos(a), 0.88 * math.sin(a), z), 0.03, "metal", STEEL, sides=3, caps=False)
    for z, a, r in ((4.6, 0.3, 0.45), (3.4, 2.9, 0.34)):
        d = Kit().lathe([(0, 0), (r, 0.02), (r, 0.2), (0, 0.29)], "matte", 0xe0e0da, sides=7)
        m.join(d, at=(math.cos(a) * 0.62, math.sin(a) * 0.62, z), turn=(0, math.pi / 2, a))
    slab(m, (-0.55, 0.15), (-1.35, -0.85), (0, 1.1), "matte", 0xb9beb8, "b")
    m.occlude(reach=0.6, strength=0.4)
    m.lathe([(0.10, H), (0.15, H + 0.03), (0.14, H + 0.2), (0, H + 0.32)], "lamp", 0xff2a18, sides=4)
    for i in range(2):
        p = leg(i, 5.4)
        m.lathe([(0.09, 0), (0.09, 0.14), (0, 0.2)], "lamp", 0xff2a18, at=(p.x * 1.25, p.y * 1.25, 5.4), sides=3)
    return m


far = Kit()
for i in range(3):
    j = (i + 1) % 3
    for k in range(5):
        a, b = k * 2.08, (k + 1) * 2.08
        c = (0xa5493d, 0xc8c8c2)[k % 2]
        # Thin legs, wide enough to be seen, and one slanting bar a panel.
        p, q = leg(i, a), leg(i, b)
        w = Vector((-p.y, p.x, 0)).normalized() * 0.055
        far.face([p - w, p + w, q + w, q - w], "metal", c, both=False)
        p, q = leg(i, a), leg(j, b)
        far.face([p, q, q + Vector((0, 0, 0.16))], "metal", c, both=True)
far.tube((0, 0, 10.2), (0, 0, H), 0.07, "metal", 0xd0d0ca, sides=3, caps=False)
for i in range(3):
    a = i / 3 * math.tau + 0.5
    far.box((0.9 * math.cos(a), 0.9 * math.sin(a), 8.6), (0.14, 0.3, 1.7), "matte", 0xe0e0da, turn=(0, 0, a))
far.lathe([(0.26, H - 0.05), (0.26, H + 0.22), (0, H + 0.32)], "lamp", 0xff2a18, sides=4)
save("buildings", "centre_mast", close=build(True), near=middle(), far=far)
