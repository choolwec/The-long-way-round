"""A ventilator for the ridge of a shed: a raised hood with louvres, 3 m along y, and a turning cowl beside it. It hangs 0.7 m down over the slopes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(fine):
    m = Kit()
    b = 0.02 if fine else 0
    c = 0xb9bfc0
    slab(m, (-0.7, 0.7), (-1.5, 1.5), (-0.7, 0.45), "metal", 0xa2a9ab, "tb")
    m.box((0, 0, 0.78), (1.1, 2.9, 0.7), "matte", 0x3f4548)
    for s in (-1, 1):
        for i in range(4 if fine else 3):
            z = 0.52 + i * (0.17 if fine else 0.23)
            m.box((s * 0.62, 0, z), (0.24, 2.96, 0.03), "metal", c, turn=(0, s * 0.6, 0))
        for y in (-1.46, -0.5, 0.5, 1.46):
            m.box((s * 0.6, y, 0.78), (0.2, 0.06, 0.72), "metal", 0x8d9396)
    # Curved hood.
    n = 8 if fine else 5
    ring = lambda y: [(1.0 * math.cos(math.pi * (0.06 + 0.88 * i / n)), y, 0.92 + 0.62 * math.sin(math.pi * (0.06 + 0.88 * i / n))) for i in range(n + 1)]
    m.loft([ring(1.68), ring(-1.68)], "metal", 0xd2d6d6, bevel=0)
    if fine:
        for y in (-1.1, 0, 1.1):
            r = [(x * 1.02, y, 0.92 + (z - 0.92) * 1.03) for x, _, z in ring(0)]
            m.sweep(r, 0.03, "metal", 0xaab0b1, sides=4)
    # Turning cowl.
    y = -2.6
    k = 16 if fine else 8
    m.tube((0, y, -0.4), (0, y, 0.5), 0.34, "metal", 0xa2a9ab, sides=k, caps=False)
    m.lathe([(0.34, 0.45), (0.58, 0.68), (0.62, 0.86), (0.5, 1.08), (0.2, 1.2), (0, 1.22)], "metal", 0xc9cdcd, at=(0, y, 0), sides=k)
    if fine:
        for i in range(k):
            a = i / k * math.tau
            c0, s0, c1, s1 = math.cos(a), math.sin(a), math.cos(a + 0.12), math.sin(a + 0.12)
            m.face([(0.42 * c0, y + 0.42 * s0, 0.5), (0.68 * c1, y + 0.68 * s1, 0.76), (0.52 * c1, y + 0.52 * s1, 1.1), (0.45 * c0, y + 0.45 * s0, 1.02)], "metal", 0x9aa1a3, both=True)
    m.occlude(reach=0.9, strength=0.5, ground=False)
    return m


def light(arc, sides, slats):
    m = Kit()
    slab(m, (-0.7, 0.7), (-1.5, 1.5), (-0.7, 0.45), "metal", 0xa2a9ab, "tb")
    slab(m, (-0.58, 0.58), (-1.46, 1.46), (0.45, 1.1), "matte", 0x4a5053, "tb")
    for s in (-1, 1) if slats else ():
        for z in (0.56, 0.86):
            q = [(s * 0.78, -1.5, z - 0.08), (s * 0.78, 1.5, z - 0.08), (s * 0.58, 1.5, z + 0.1), (s * 0.58, -1.5, z + 0.1)]
            m.face(q if s > 0 else q[::-1], "metal", 0xb9bfc0)
    t = [math.pi * (0.06 + 0.88 * i / arc) for i in range(arc + 1)]
    ring = lambda y: [(1.0 * math.cos(a), y, 0.92 + 0.62 * math.sin(a)) for a in t]
    m.loft([ring(1.68), ring(-1.68)], "metal", 0xd2d6d6)
    m.lathe([(0.36, -0.4), (0.38, 0.45), (0.62, 0.85), (0, 1.22)] if slats else [(0.36, -0.4), (0.6, 0.85), (0, 1.22)], "metal", 0xc4c8c8, at=(0, -2.6, 0), sides=sides)
    return m


save("buildings", "centre_vent", close=build(True), near=light(5, 7, True).occlude(reach=0.7, strength=0.4, ground=False), far=light(3, 3, False))
