"""Fuel tanker on the lorry's chassis: a bright tank with a walkway, manholes, a ladder and pipes. Replaces the built-in tanker."""
from lorry import *

X0, X1, ZT, RY, RZ = -5.45, 3.35, 2.18, 1.16, 1.02
ORANGE, RED = 0xe8741c, 0xc23a28


def ring(x, k=1.0, n=28):
    # A flattened oval, wider than it is high, starting at the bottom.
    out = []
    for i in range(n):
        a = i / n * math.tau - math.pi / 2
        c, s = math.cos(a), math.sin(a)
        e = 0.86
        out.append((x, math.copysign(abs(c) ** e, c) * RY * k, ZT + math.copysign(abs(s) ** e, s) * RZ * k))
    return out


def tank(k, small, q):
    hi = q == 2
    n = 28 if hi else 14
    ends = [(X0 - 0.17, 0.35), (X0 - 0.13, 0.70), (X0 - 0.06, 0.92), (X0, 1.0)] if hi else [(X0 - 0.14, 0.55), (X0, 1.0)]
    front = [(X1 + (X0 - x), s) for x, s in reversed(ends)]
    cuts = [X0 + (X1 - X0) * i / 6 for i in range(1, 6)] if hi else [X0 + (X1 - X0) / 2]
    k.loft([ring(x, s, n) for x, s in ends + [(x, 1.0) for x in cuts] + front], "metal", 0xe2e5e7)
    # A painted belt in the colour of the cab, wrapped round the sides.
    m = 4 if hi else 2
    for s in (1, -1):
        arc = [math.asin(-0.42) + (math.asin(0.10) - math.asin(-0.42)) * i / m for i in range(m + 1)]
        line = [((math.cos(a) ** 0.86) * (RY + 0.014) * s, ZT + math.copysign(abs(math.sin(a)) ** 0.86, math.sin(a)) * (RZ + 0.014)) for a in arc]
        xs = [X0 + 0.05 + (X1 - X0 - 0.1) * i / 4 for i in range(5)]
        for a, b in zip(line, line[1:]):
            for u, v in zip(xs, xs[1:]):
                p = [(u, *a), (v, *a), (v, *b), (u, *b)]
                k.face(p if s < 0 else p[::-1], "body", 0xffffff)
    # Bands, cradle.
    for x in [X0 + 0.02] + cuts * hi + [X1 - 0.02]:
        k.loft([ring(x - 0.035, 1.012, n), ring(x + 0.035, 1.012, n)], "metal", 0x9ea3a7)
    for x in (-4.9, -3.75, -2.2, -0.4, 1.4, 2.9) if hi else ():
        k.box((x, 0, 1.13), (0.10, 1.5, 0.36), "matte", FRAME)
    # Walkway with rails and manholes along the top.
    top = ZT + RZ
    small.box(((X0 + X1) / 2, 0, top + 0.035), (X1 - X0 - 0.5, 0.62, 0.04), "matte", 0x55595c)
    if hi:
        for s in (1, -1):
            small.sweep([(X0 + 0.35, 0.36 * s, top), (X0 + 0.35, 0.36 * s, top + 0.26), (X1 - 0.35, 0.36 * s, top + 0.26), (X1 - 0.35, 0.36 * s, top)], 0.018, "metal", 0xb0b4b7, sides=5)
            for x in cuts:
                small.tube((x, 0.36 * s, top), (x, 0.36 * s, top + 0.26), 0.014, "metal", 0xb0b4b7, sides=5)
    for x in (-4.4, -2.0, 0.2, 2.3):
        small.lathe([(0.27, 0.0), (0.27, 0.10), (0.24, 0.15), (0, 0.17)] if hi else [(0.27, 0.0), (0.25, 0.14), (0, 0.17)], "metal", 0xc4c8cb, at=(x, 0, top + 0.04), sides=16 if hi else 7)
        if hi:
            small.box((x, 0, top + 0.20), (0.40, 0.05, 0.04), "matte", 0x6a6e71)
    # Ladder at the back.
    for y in (-0.62, -0.28):
        pts = [(X0 - 0.20, y, 0.98), (X0 - 0.20, y, 2.75), (X0 - 0.02, y, top + 0.02), (X0 + 0.35, y, top + 0.10)]
        if hi:
            small.sweep(pts, 0.018, "metal", 0xb0b4b7, sides=5)
        else:
            small.box((X0 - 0.17, y, 1.9), (0.04, 0.04, 1.8), "metal", 0xb0b4b7)
    if hi:
        for i in range(8):
            small.tube((X0 - 0.20, -0.62, 1.15 + 0.22 * i), (X0 - 0.20, -0.28, 1.15 + 0.22 * i), 0.013, "metal", 0xb0b4b7, sides=4)
    # Warning boards without words: orange, and red and white strips.
    small.box((X0 - 0.175, 0.32, 1.75), (0.03, 0.46, 0.32), "matte", BLACK)
    small.box((X0 - 0.19, 0.32, 1.75), (0.03, 0.42, 0.28), "matte", ORANGE)
    if hi:
        for i in range(8):
            small.box((-5.675, -0.98 + 0.28 * i, 0.62), (0.02, 0.28, 0.12), "matte", RED if i % 2 else 0xe9e7df)
        for s in (1, -1):
            # Pipe trough with a hose along each side.
            small.tube((-2.3, 1.02 * s, 1.24), (2.8, 1.02 * s, 1.24), 0.085, "matte", 0x33373a, sides=10)
            for x in (-1.9, 0.2, 2.4):
                small.box((x, 1.02 * s, 1.24), (0.05, 0.20, 0.20), "metal", 0x9a9ea1)
            # Fire extinguishers behind the cab.
            small.lathe([(0.09, 0), (0.09, 0.42), (0.04, 0.50), (0, 0.52)], "matte", RED, at=(3.62, 0.85 * s, 1.05), sides=10)
        for i in range(3):  # Valves.
            small.tube((-2.55 - 0.3 * i, 1.02, 1.10), (-2.55 - 0.3 * i, 1.18, 1.10), 0.07, "metal", RED, sides=10)


class TankerCab(LorryCab):
    shirt = 0x3f6f8a


def far_tank():
    """At most 110 triangles."""
    h = Shell(lambda x, z: RY)
    # An oval of eight sides, open below, with flat ends.
    ov = [(RY * 0.62, ZT - RZ * 0.94), (RY, ZT - RZ * 0.42), (RY, ZT + RZ * 0.42), (RY * 0.55, ZT + RZ * 0.98)]
    ov += [(-y, z) for y, z in reversed(ov)]
    a, b = X0 - 0.10, X1 + 0.10
    for (y0, z0), (y1, z1) in zip(ov, ov[1:]):
        h.k.face([(a, y0, z0), (a, y1, z1), (b, y1, z1), (b, y0, z0)], "metal", 0xe2e5e7)
    h.end(a, ov, "metal", 0xd2d5d8).end(b, ov, "metal", 0xd2d5d8)
    h.side([(b - 0.1, ZT - 0.42), (b - 0.1, ZT + 0.10), (a + 0.1, ZT + 0.10), (a + 0.1, ZT - 0.42)], "body", 0xffffff, 0.015)
    h.k.face([(a + 0.3, -0.31, ZT + RZ + 0.05), (b - 0.3, -0.31, ZT + RZ + 0.05), (b - 0.3, 0.31, ZT + RZ + 0.05), (a + 0.3, 0.31, ZT + RZ + 0.05)], "matte", 0x55595c)
    h.end(a - 0.02, [(0.07, 1.57), (0.57, 1.57), (0.57, 1.93), (0.07, 1.93)], "matte", ORANGE)
    far_under(h, AXLES, 1.32)
    return finish(far_cab(LorryCab(), h.k, L)).occlude(0.4, reach=1.0)


if __name__ == "__main__":
    save("vehicles", "tanker", close=build(2, TankerCab, tank), near=build(1, TankerCab, tank), far=far_tank(), smooth=40)
