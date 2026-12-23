"""Village water tower, 11 m high: a tank on braced legs, with a ladder and a tap stand in front. The tank takes the colour given by the game."""
from yard_common import *

W, H, R = 1.5, 7.0, 2.3


def build(q):
    m = Kit()
    s = (3, 4, 8)[q]
    r = (0.11, 0.1, 0.09)[q]
    C = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    P = lambda i, z: ((W + 0.28 * (1 - z / H)) * C[i % 4][0], (W + 0.28 * (1 - z / H)) * C[i % 4][1], z)
    for i in range(4):
        if q == 0:
            strip(m, P(i, 0), P(i, H), 0.26, "metal", GALV, out=(1, 1 if i % 2 else -1, 0))
            continue
        m.tube(P(i, 0.1), P(i, H), r, "metal", GALV, sides=s, caps=False)
        if q:
            x, y, _ = P(i, 0)
            m.box((x, y, 0.12), (0.6, 0.6, 0.24), "concrete", CONCRETE)
        zs = (0.6, 3.6, H - 0.2) if q else (0.4, H)
        for a, b in zip(zs, zs[1:]):
            out = Vector(P(i, a)) + Vector(P(i + 1, a))
            out.z = 0
            for u, v in ((P(i, a), P(i + 1, b)), (P(i + 1, a), P(i, b))) if q else ((P(i, a), P(i + 1, b)),):
                if q == 2:
                    m.tube(u, v, 0.03, "metal", GALV, sides=5, caps=False)
                else:
                    strip(m, u, v, 0.09, "metal", GALV, out=out)
            if q:
                m.tube(P(i, b), P(i + 1, b), 0.05, "metal", GALV, sides=s, caps=False)
    n = (6, 12, 40)[q]
    # Deck and tank.
    if q:
        m.lathe([(0, H - 0.05), (R + 0.45, H - 0.05), (R + 0.45, H + 0.08), (R, H + 0.08)], "metal", 0x8d9294, sides=n)
    if q == 2:
        prof = [(R, H + 0.05)]
        for i in range(4):
            z = H + 0.1 + 0.66 * i
            prof += [(R, z), (R + 0.035, z + 0.03), (R, z + 0.06)]
        prof += [(R, H + 2.7), (R + 0.08, H + 2.72), (R + 0.08, H + 2.8)]
    else:
        prof = [(R, H + 0.05), (R, H + 2.8)]
    m.lathe(prof, "body", 0xffffff, sides=n)
    m.lathe([(R + 0.08, H + 2.8), (R * 0.45, H + 3.35), (0.3, H + 3.55), (0, H + 3.6)] if q else [(R + 0.05, H + 2.8), (0, H + 3.6)], "body", 0xe0e0e0, sides=n)
    if q:
        m.lathe([(0.25, H + 3.5), (0.25, H + 3.8), (0, H + 3.88)], "metal", GALV, sides=8)
        # Rail round the deck.
        k = 16 if q == 2 else 8
        rr = R + 0.4
        for i in range(k):
            a, b = i / k * math.tau, (i + 1) / k * math.tau
            u, v = Vector((rr * math.cos(a), rr * math.sin(a), H)), Vector((rr * math.cos(b), rr * math.sin(b), H))
            up = Vector((0, 0, 0.9))
            m.tube(u, u + up, 0.02 if q == 2 else 0.028, "metal", GALV, sides=3, caps=False)
            m.tube(u + up, v + up, 0.02 if q == 2 else 0.03, "metal", GALV, sides=4 if q == 2 else 3, caps=False)
        # Ladder at the back.
        x = -W - 0.5
        for y in (0.2, -0.2):
            m.tube((x - 0.15, y, 0), (x - 0.55, y, H + 1.0), 0.025, "metal", STEEL, sides=4 if q == 2 else 3, caps=False)
        for i in range(24 if q == 2 else 5):
            t = (i + 0.5) / (24 if q == 2 else 5)
            m.tube((x - 0.15 - 0.35 * t, -0.2, H * t), (x - 0.15 - 0.35 * t, 0.2, H * t), 0.014 if q == 2 else 0.025, "metal", STEEL, sides=3, caps=False)
        # Pipes down the middle and out to the taps.
        m.tube((0, 0, 0), (0, 0, H), 0.09, "metal", 0x9aa0a2, sides=8 if q == 2 else 5, caps=False)
        m.tube((0, 0, 0.12), (2.55, 0, 0.12), 0.05, "metal", 0x9aa0a2, sides=6 if q == 2 else 3)
        slab(m, (2.8, 0, 0.09), (1.3, 2.6, 0.18), "concrete", 0xa49c8c, q, 0.03)
        slab(m, (2.62, 0, 0.62), (0.26, 1.9, 0.9), "concrete", 0xb9b0a0, q, 0.03)
        for y in (-0.62, 0, 0.62):
            m.tube((2.7, y, 0.92), (2.95, y, 0.92), 0.025, "metal", 0xb08a3a, sides=6 if q == 2 else 3)
            m.tube((2.94, y, 0.94), (2.94, y, 0.8), 0.025, "metal", 0xb08a3a, sides=6 if q == 2 else 3)
            if q == 2:
                m.box((2.85, y, 0.98), (0.03, 0.12, 0.02), "matte", 0xb8322b)
        # Containers waiting to be filled.
        for i, (y, c) in enumerate(((-0.62, 0xe2b12e), (0.02, 0x2c6fb0), (0.62, 0xe9e6dc), (-1.0, 0x3f9a6a))):
            x = 2.98 if i < 3 else 3.3
            slab(m, (x, y, 0.36), (0.18, 0.3, 0.36), "matte", c, q, 0.05)
            if q == 2:
                m.box((x, y, 0.58), (0.05, 0.18, 0.05), "matte", c, bevel=0.015)
                m.tube((x, y - 0.1, 0.53), (x, y - 0.1, 0.61), 0.03, "matte", c, sides=8)
        disc(m, (3.4, 0, 0.012), 0.7, 1.6, "dirt", 0x6f5538, 14, 0.4)
    if not q:
        m.face([(2.1, -1.3, 0.2), (3.5, -1.3, 0.2), (3.5, 1.3, 0.2), (2.1, 1.3, 0.2)], "concrete", 0xada493)
    return m


finish("yard_water_tower", build, near=400, far=44, shadow=0.4, dust=0.35, rust=0.3, foot=0.5)
