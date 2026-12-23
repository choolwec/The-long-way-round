"""Stall of printed cloth: lengths hung from a rail and folded in piles, all in invented patterns. The awning takes the colour given by the game."""
from yard_common import *
from yard_stall import awning

PRINTS = [(0x1f4f8a, 0xe8b838), (0xb8342c, 0xf0d9a0), (0x2f7a4a, 0xf2ecd8), (0x6a2f78, 0xe89a3a), (0xd98a1f, 0x3a2a24), (0x187a86, 0xf0c84a)]


def print_col(k, u, v):
    """An invented pattern: bands, diamonds or checks."""
    a, b = PRINTS[k % 6]
    s = k % 3
    if s == 0:
        return b if (math.floor(u * 4) + math.floor(v * 6)) % 2 else a
    if s == 1:
        return b if abs(u % 0.5 - 0.25) + abs(v % 0.34 - 0.17) * 1.4 < 0.17 else a
    return b if v % 0.3 < 0.1 else a


def hang(m, q, x, y, z, wide, long, k):
    """A length of cloth over the rail, in soft folds."""
    nu, nv = ((1, 1), (2, 3), (8, 11))[q]
    for s in (1, -1):
        def at(i, j):
            u, v = i / nu, j / nv
            fold = (0.035 * math.sin(u * 9 + k) * v) if q else 0
            return (x + s * (0.03 + 0.05 * v) + fold, y + (u - 0.5) * wide * (1 - 0.06 * v), z - v * long * (1 if s > 0 else 0.8))
        for i in range(nu):
            for j in range(nv):
                ps = [at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)]
                c = print_col(k, (i + 0.5) / nu * wide, (j + 0.5) / nv * long)
                m.face(ps if s > 0 else ps[::-1], "matte", c if q else mix(*PRINTS[k % 6], 0.35))


def build(q):
    m = Kit()
    awning(m, q)
    if q == 0:
        m.box((0.95, 0, 0.42), (0.9, 2.7, 0.84), "matte", 0x7d6142)
        for i in range(4):
            y = (i - 1.5) * 0.66
            m.face([(1.4, y - 0.3, 0.86), (1.4, y + 0.3, 0.86), (0.5, y + 0.3, 1.0), (0.5, y - 0.3, 1.0)], "matte", mix(*PRINTS[i], 0.3))
        for i in range(3):
            hang(m, q, -1.0, (i - 1) * 1.05, 1.95, 0.95, 1.4, i + 3)
        return m
    # Table with a cloth over its front.
    m.box((0.95, 0, 0.8), (0.9, 2.7, 0.05), "matte", 0x8a6c48)
    for x in (0.55, 1.35):
        for y in (-1.28, 1.28):
            m.box((x, y, 0.39), (0.06, 0.06, 0.78), "matte", 0x7d6142)
    nu, nv = (6, 1) if q == 1 else (24, 8)
    for i in range(nu):
        for j in range(nv):
            y0, y1 = (i / nu - 0.5) * 2.74, ((i + 1) / nu - 0.5) * 2.74
            z0, z1 = 0.83 - j / nv * 0.55, 0.83 - (j + 1) / nv * 0.55
            f = lambda y, z: 1.42 + 0.03 * math.sin(y * 9) * (0.83 - z) / 0.55
            m.face([(f(y0, z1), y0, z1), (f(y1, z1), y1, z1), (f(y1, z0), y1, z0), (f(y0, z0), y0, z0)], "matte", print_col(1, (y0 + y1) / 2 + 3, (z0 + z1) / 2))
    # Folded piles.
    k = 0
    for i in range(5):
        for x in (1.17, 0.75):
            y = (i - 2) * 0.52
            n = 3 + (i * 3 + int(x * 7)) % 4
            for j in range(n if q == 2 else 1):
                h = 0.05 if q == 2 else 0.05 * n
                c = PRINTS[(k * 5 + j) % 6]
                m.box((x + 0.012 * (j % 2), y, 0.825 + h * (j + 0.5)), (0.34, 0.42, h * 0.92), "matte", c[0] if j % 2 else mix(c[0], c[1], 0.65), turn=(0, 0, 0.05 * bump((i, j, x), 0.6)), bevel=0.012 if q == 2 else 0, steps=1)
            k += 1
    # Rails with cloth, at the back and at one side.
    m.tube((-1.0, -1.7, 2.0), (-1.0, 1.7, 2.0), 0.02, "matte", 0x7d6142, sides=6 if q == 2 else 3)
    for i in range(4):
        hang(m, q, -1.0, (i - 1.5) * 0.8, 2.0, 0.72, 1.45 - 0.12 * (i % 2), i)
    hang(m, q, 0.93, 1.42, 2.05, 0.6, 0.95, 4)
    hang(m, q, 0.93, -1.42, 2.05, 0.6, 0.85, 5)
    return m


finish("yard_stall_cloth", build, near=290, far=40, shadow=0.45, foot=0.2, dust=0.3, patch=0.05)
