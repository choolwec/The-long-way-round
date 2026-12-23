"""Solar water heater for a roof: a silver tank above dark tubes. Lies on a slope that falls 0.47 m for each metre along +x."""
from home_parts import *

S = math.atan(0.47)


def geyser():
    k = Kit()
    n = 16
    # Laid flat first, with x down the slope, and tilted afterwards.
    for i in range(n):
        y = -0.86 + 1.72 * i / (n - 1)
        k.tube((-0.5, y, 0.14), (1.0, y, 0.14), 0.032, "glass", 0x141a2c, sides=8)
    k.box((0.25, 0, 0.085), (1.5, 1.8, 0.012), "metal", 0xb9bec2)
    for y in (-0.95, 0.95):
        k.box((0.2, y, 0.08), (1.85, 0.045, 0.05), "metal", STEEL)
    k.box((1.03, 0, 0.13), (0.1, 1.96, 0.1), "metal", 0xc2c6c8, bevel=0.015, steps=1)
    k.box((0.25, 0, 0.1), (0.04, 1.9, 0.02), "metal", STEEL)
    m = Kit().join(k, turn=(0, S, 0))
    # The tank lies level across the top.
    x, z = -0.6 * math.cos(S), 0.6 * math.sin(S) + 0.3
    p = [(0, -1.02), (0.2, -1.02), (0.245, -0.97), (0.25, -0.9), (0.25, 0.9), (0.245, 0.97), (0.2, 1.02), (0, 1.02)]
    m.lathe(p, "metal", 0xccd1d4, at=(x, 0, z), turn=(-math.pi / 2, 0, 0), sides=18)
    for y in (-0.6, 0.6):
        m.lathe([(0.252, -0.02), (0.262, 0), (0.252, 0.02)], "metal", 0x8a9094, at=(x, y, z), turn=(-math.pi / 2, 0, 0), sides=18)
        for q in (-0.14, 0.14):
            m.tube((x + q, y, z - 0.18), (x + q * 1.6, y, z - 0.42 - q * 0.47), 0.016, "metal", STEEL, sides=6)
    m.sweep([(x, 1.0, z - 0.1), (x, 1.12, z - 0.1), (x + 0.05, 1.14, z - 0.2), (x + 0.3, 1.14, z - 0.42), (x + 0.6, 1.14, z - 0.56)], 0.018, "matte", 0xd8d2c8, sides=6)
    m.tube((x, -0.2, z + 0.24), (x, -0.2, z + 0.42), 0.014, "metal", STEEL, sides=6)
    return m.occlude(0.45, 0.5, ground=False)


def near():
    k = slab(Kit(), (-0.5, -0.98, 0.02), (1.09, 0.98, 0.15), "glass", 0x182034, "ub")
    for y in (-0.5, 0, 0.5):
        k.face([(-0.5, y - 0.05, 0.16), (1.09, y - 0.05, 0.16), (1.09, y + 0.05, 0.16), (-0.5, y + 0.05, 0.16)], "metal", 0x5a6474)
    m = Kit().join(k, turn=(0, S, 0))
    x, z = -0.6 * math.cos(S), 0.6 * math.sin(S) + 0.3
    m.lathe([(0, -1.02), (0.26, -0.98), (0.26, 0.98), (0, 1.02)], "metal", 0xccd1d4, at=(x, 0, z), turn=(-math.pi / 2, 0, 0), sides=5)
    return m.occlude(0.45, 0.5, ground=False)


def far():
    k = slab(Kit(), (-0.5, -0.98, 0.02), (1.09, 0.98, 0.16), "glass", 0x1c2436, "ub")
    return Kit().join(k, turn=(0, S, 0)).box((-0.53, 0, 0.6), (0.42, 2.04, 0.44), "metal", 0xc4cacd)


save("buildings", "home_solar_geyser", close=geyser(), near=near(), far=far())
