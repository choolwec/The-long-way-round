"""The top of a tower: steps, a lit lantern, a pointed copper roof and a needle. 20 m square and 21 m high, to be stretched."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


COPPER, TRIM = 0x5f8f80, 0xf6f4ef


def tier(m, s, z, h, fine, col=0xe8e6e0):
    slab(m, (-s, s), (-s, s), (z, z + h), "body", col, "b", {"t": 0x9a9790})
    o = 0.28
    if fine:
        slab(m, (-s - 0.12, s + 0.12), (-s - 0.12, s + 0.12), (z, z + 0.35), "body", 0xc8c5be, "b")
    slab(m, (-s - o, s + o), (-s - o, s + o), (z + h - 0.5, z + h - 0.08), "body", TRIM, "", {"b": 0x8d8a84})


def build(fine):
    m = Kit()
    tier(m, 10, 0, 2.6, fine)
    tier(m, 7.8, 2.6, 2.6, fine)
    # Blocks at the corners of each step.
    for s, z in ((9.2, 2.6), (7.0, 5.2)):
        for x in (-1, 1):
            for y in (-1, 1):
                m.box((x * s, y * s, z + 0.75), (1.3, 1.3, 1.5), "body", TRIM, bevel=0.04 if fine else 0)
                m.lathe([(0.85, z + 1.5), (0, z + 2.5)], "metal", COPPER, at=(x * s, y * s, 0), turn=(0, 0, math.pi / 4), sides=4)
    # Lantern: lit glass between piers.
    L, z0, z1 = 5.4, 5.2, 9.2
    slab(m, (-L + 0.4, L - 0.4), (-L + 0.4, L - 0.4), (z0, z1), "lamp", 0x6e6654, "bt")
    n = 6 if fine else 4
    for i in range(4):
        s = Kit()
        for k in range(n + 1):
            y = -L + k * 2 * L / n
            s.box((L - 0.1, y if 0 < k < n else y * 0.985, (z0 + z1) / 2), (0.7, 0.62 if k in (0, n) else 0.42, z1 - z0), "body", TRIM, bevel=0.03 if fine else 0)
        if fine:
            for z in (z0 + 2.1,):
                s.box((L - 0.34, 0, z), (0.1, 2 * L - 0.6, 0.1), "metal", DARK)
            for k in range(n):
                y = -L + (k + 0.5) * 2 * L / n
                s.box((L - 0.34, y, (z0 + z1) / 2), (0.1, 0.08, z1 - z0), "metal", DARK)
        s.box((L, 0, z0 + 0.25), (0.9, 2 * L + 0.7, 0.5), "body", 0xd6d3cc)
        m.join(s, turn=(0, 0, i * math.pi / 2))
    slab(m, (-L - 0.7, L + 0.7), (-L - 0.7, L + 0.7), (z1 - 0.1, z1 + 0.45), "body", TRIM, "", {"b": 0x8d8a84})
    # Roof with a slight sweep, seams, and a small drum under the needle.
    r2 = math.sqrt(2)
    prof = [((L + 0.45) * r2, z1 + 0.45), (4.3 * r2, z1 + 2.1), (2.55 * r2, z1 + 4.3), (0.85 * r2, z1 + 6.4)]
    m.lathe(prof, "metal", COPPER, turn=(0, 0, math.pi / 4), sides=4)
    if fine:
        for i in range(4):
            s = Kit()
            for k in range(-2, 3):
                for (a, za), (b, zb) in zip(prof, prof[1:]):
                    a, b = a / r2, b / r2
                    s.tube((a + 0.02, k / 2.5 * a, za + 0.02), (b + 0.02, k / 2.5 * b, zb + 0.02), 0.045, "metal", 0x4f7a6d, sides=3, caps=False)
            m.join(s, turn=(0, 0, i * math.pi / 2))
    m.lathe([(1.15, z1 + 6.3), (1.15, z1 + 6.7), (0.8, z1 + 6.8), (0.8, z1 + 7.6), (1.0, z1 + 7.7), (0.3, z1 + 8.5), (0.12, z1 + 9.0), (0.05, z1 + 11.6)], "metal", 0xc7b27a, sides=12 if fine else 6)
    m.occlude(reach=2.5, strength=0.5)
    grime(m, foot=0, blot=0.16, size=3.0)
    m.lathe([(0.12, z1 + 11.5), (0.17, z1 + 11.7), (0, z1 + 11.95)], "lamp", 0xff2a18, sides=6 if fine else 4)
    return m


def middle():
    m = Kit()
    for s, z in ((10, 0), (7.8, 2.6)):
        slab(m, (-s, s), (-s, s), (z, z + 2.6), "body", 0xe8e6e0, "b", {"t": 0x9a9790})
        o = s + 0.28
        slab(m, (-o, o), (-o, o), (z + 2.1, z + 2.52), "body", TRIM, "", {"b": 0x8d8a84})
    for s, z in ((9.2, 2.6), (7.0, 5.2)):
        for x in (-1, 1):
            for y in (-1, 1):
                slab(m, (x * s - 0.65, x * s + 0.65), (y * s - 0.65, y * s + 0.65), (z, z + 1.5), "body", TRIM, "tb")
                m.lathe([(0.95, z + 1.5), (0, z + 2.5)], "metal", COPPER, at=(x * s, y * s, 0), turn=(0, 0, math.pi / 4), sides=4)
    E, z0, z1 = 5.4, 5.2, 9.2
    slab(m, (-E + 0.4, E - 0.4), (-E + 0.4, E - 0.4), (z0, z1), "lamp", 0x6e6654, "bt")
    for i in range(4):
        s = Kit()
        for k in range(4):
            y = -E + 0.05 + k * E / 2
            r = 0.21 if k else 0.33
            slab(s, (E - 0.45, E + 0.25), (y - r, y + r), (z0, z1), "body", TRIM, "tbk")
        slab(s, (E - 0.45, E + 0.45), (-E - 0.35, E + 0.35), (z0, z0 + 0.5), "body", 0xd6d3cc, "bklr")
        m.join(s, turn=(0, 0, i * math.pi / 2))
    o = E + 0.7
    slab(m, (-o, o), (-o, o), (z1 - 0.1, z1 + 0.45), "body", TRIM, "", {"b": 0x8d8a84})
    r2 = math.sqrt(2)
    m.lathe([((E + 0.45) * r2, z1 + 0.45), (4.3 * r2, z1 + 2.1), (2.55 * r2, z1 + 4.3), (0.85 * r2, z1 + 6.4)], "metal", COPPER, turn=(0, 0, math.pi / 4), sides=4)
    m.lathe([(1.15, z1 + 6.3), (0.85, z1 + 7.6), (0.25, z1 + 8.6), (0.06, z1 + 11.6)], "metal", 0xc7b27a, sides=5)
    m.occlude(reach=1.8, strength=0.4)
    grime(m, foot=0, blot=0.16, size=3.0)
    m.lathe([(0, z1 + 11.45), (0.18, z1 + 11.7), (0, z1 + 11.95)], "lamp", 0xff2a18, sides=4)
    return m


far = Kit()
for s, z in ((10.2, 0), (8.0, 2.6)):
    slab(far, (-s, s), (-s, s), (z, z + 2.6), "body", 0xe4e2dc, "b", {"t": 0xa09d96})
slab(far, (-5, 5), (-5, 5), (5.2, 9.2), "lamp", 0x6e6654, "bt")
for i in range(4):
    s = Kit()
    for y in (-4.7, 0):
        flat(s, (5.25, y, 5.2), (5.25, y, 9.2), 0.9, (1, 0, 0), "body", TRIM)
    far.join(s, turn=(0, 0, i * math.pi / 2))
slab(far, (-6.1, 6.1), (-6.1, 6.1), (9.1, 9.65), "body", TRIM, "tb")
far.lathe([(8.3, 9.65), (5.0, 12.2), (0.6, 17.0), (0, 20.8)], "metal", COPPER, turn=(0, 0, math.pi / 4), sides=4)
far.lathe([(0.3, 20.6), (0, 21.15)], "lamp", 0xff2a18, sides=3)
save("buildings", "centre_crown_2", close=build(True), near=middle(), far=far)
