"""Split firewood stacked between two stakes against a wall, a chopping block, and a charcoal stove with its pot. The wall is at x = 0; 2.4 m along y."""
from home_parts import *

WOOD, END = (0x7a5f46, 0x6b523c, 0x86694c), (0xc09a6c, 0xb08a5c, 0xcaa678)


def pile():
    m = Kit()
    r = random.Random(6)
    x0, x1 = 0.08, 0.52
    for j in range(8):
        n = 13 - (j % 2)
        for i in range(n):
            y, z = -1.15 + (i + 0.5 * (j % 2)) * 0.125 + r.uniform(-0.012, 0.012), 0.06 + j * 0.1
            rad, out = r.uniform(0.048, 0.062), r.uniform(-0.04, 0.06)
            a = r.uniform(0, 6)
            k = Kit()
            # Round logs and split ones.
            if r.random() < 0.45:
                k.lathe([(rad, 0), (rad, x1 - x0 + out)], "bark", WOOD[r.randrange(3)], turn=(0, 0, a), sides=6)
                k.lathe([(rad, x1 - x0 + out), (0, x1 - x0 + out)], "matte", END[r.randrange(3)], turn=(0, 0, a), sides=6)
            else:
                k.lathe([(rad * 1.12, 0), (rad * 1.12, x1 - x0 + out)], "bark", shade(END[r.randrange(3)], 0.85), turn=(0, 0, a), sides=3)
                k.lathe([(rad * 1.12, x1 - x0 + out), (0, x1 - x0 + out)], "matte", END[r.randrange(3)], turn=(0, 0, a), sides=3)
            m.join(k, at=(x0, y, z), turn=(0, math.pi / 2, r.uniform(-0.04, 0.04)))
    s = 8
    for y in (-1.25, 0.5):
        m.tube((0.3, y, -0.2), (0.3, y, 1.05), 0.035, "matte", 0x6b523c, sides=s, caps=True)
    # The block, with a few chips round it.
    m.lathe([(0.19, 0), (0.18, 0.34), (0, 0.345)], "bark", 0x8a6c4c, at=(0.95, -0.7, 0), sides=14)
    m.lathe([(0.165, 0.347), (0, 0.349)], "matte", 0xc8a274, at=(0.95, -0.7, 0), sides=14)
    for i in range(12):
        a = r.uniform(0, 6.3)
        m.box((0.95 + 0.42 * math.cos(a), -0.7 + 0.42 * math.sin(a), 0.012), (0.09, 0.035, 0.016), "matte", END[i % 3], turn=(0, 0, a * 3))
    m.tube((0.93, -0.62, 0.36), (1.12, -0.25, 0.52), 0.016, "matte", 0xb08a5c, sides=6)
    m.box((0.92, -0.64, 0.39), (0.035, 0.09, 0.17), "metal", 0x6a6d6e, turn=(0.4, 0, 0), bevel=0.01, steps=1)
    # The stove: a drum of sheet iron on three feet, with glowing charcoal, and a pot.
    at = (0.6, 1.0, 0)
    n = 16
    m.lathe([(0.1, 0.0), (0.12, 0.13), (0.2, 0.28), (0.2, 0.3), (0, 0.27)], "metal", 0x6d625a, at=at, sides=n)
    m.lathe([(0.12, 0.31), (0.165, 0.34), (0.17, 0.5), (0.185, 0.505), (0.185, 0.52), (0, 0.55)], "metal", 0xa9adae, at=at, sides=n)
    m.lathe([(0.2, 0.29), (0.13, 0.305)], "lamp", 0xb8401c, at=at, sides=n)
    m.lathe([(0.02, 0.55), (0.025, 0.58), (0, 0.585)], "matte", 0x2a2a2a, at=at, sides=8)
    for q in (1, -1):
        m.sweep([(at[0], at[1] + q * 0.17, 0.46), (at[0], at[1] + q * 0.23, 0.48), (at[0], at[1] + q * 0.17, 0.5)], 0.01, "metal", 0x8a8d8e, sides=5)
    m.occlude(0.55, 0.5)
    return weather(m, 0.4, 0.3, 0.06)


def near():
    m = Kit()
    r = random.Random(6)
    slab(m, (0.08, -1.2, 0), (0.5, 0.45, 0.85), "matte", 0x5a4634, "ub")
    for j in range(3):
        for i in range(6):
            y, z, q = -1.05 + (i + 0.5 * (j % 2)) * 0.25, 0.16 + j * 0.26, 0.13
            m.face([(0.52, y, z - q), (0.52, y + q, z), (0.52, y, z + q), (0.52, y - q, z)], "matte", shade(END[r.randrange(3)], r.uniform(0.75, 1.05)))
    for y in (-1.25, 0.5):
        plate(m, 0.3, y - 0.04, y + 0.04, -0.2, 1.05, "matte", 0x6b523c, both=True)
    barrel(m, [(0.19, 0), (0.18, 0.34)], "matte", 0x8a6c4c, (0.95, -0.7, 0), 5, 0xc8a274)
    m.lathe([(0.1, 0.0), (0.2, 0.3)], "metal", 0x6d625a, at=(0.6, 1.0, 0), sides=5)
    m.lathe([(0.17, 0.3), (0.18, 0.51), (0, 0.55)], "metal", 0xa9adae, at=(0.6, 1.0, 0), sides=5)
    return weather(m.occlude(0.55, 0.5), 0.4, 0.3, 0.06)


def far():
    m = slab(Kit(), (0.08, -1.2, 0), (0.52, 0.45, 0.85), "matte", 0x8f7050, "ub")
    barrel(m, [(0.2, 0), (0.18, 0.34)], "matte", 0xa88a62, (0.95, -0.7, 0), 3)
    return m.lathe([(0.17, 0), (0.2, 0.5), (0, 0.54)], "metal", 0x8a8784, at=(0.6, 1.0, 0), sides=4)


save("buildings", "home_woodpile", close=pile(), near=near(), far=far())
