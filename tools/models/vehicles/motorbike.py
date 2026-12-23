"""Small working motorbike with its rider and a crate on the carrier. Replaces the built-in motorbike."""
from shell import *

R = 0.31
BACK, FRONT = (-0.69, 0, R), (0.70, 0, R)
SKIN, JACKET, JEANS, SHOE, GLOVE = 0x5a3a28, 0x4a5a72, 0x39404d, 0x1d1c1b, 0x2a2624
STEEL_DARK = 0x54585b


def bike_wheel(k, x, half, q):
    turn = (-math.pi / 2, 0, 0)
    at = (x, 0, R)
    if q == 0:
        k.lathe([(0, -half), (R, -half * 0.7), (R, half * 0.7), (0, half)], "matte", RUBBER, at=at, turn=turn, sides=7)
        return
    n = 26 if q == 2 else 12
    if q == 2:
        k.lathe([(R * 0.80, -half * 0.7), (R * 0.90, -half), (R * 0.98, -half * 0.55), (R, 0), (R * 0.98, half * 0.55), (R * 0.90, half), (R * 0.80, half * 0.7)], "matte", RUBBER, at=at, turn=turn, sides=n)
        k.lathe([(R * 0.80, half * 0.7), (R * 0.74, half * 0.5), (R * 0.74, -half * 0.5), (R * 0.80, -half * 0.7)], "metal", CHROME, at=at, turn=turn, sides=n)
        for i in range(18):  # Spokes, crossing over.
            a, b = i / 18 * math.tau, (i / 18 + (0.07 if i % 2 else -0.07)) * math.tau
            s = 1 if i % 4 < 2 else -1
            k.tube((x + R * 0.75 * math.cos(a), 0, R + R * 0.75 * math.sin(a)), (x + 0.04 * math.cos(b), half * 0.7 * s, R + 0.04 * math.sin(b)), 0.0035, "metal", CHROME, sides=3, caps=False)
        k.tube((x, -half * 1.1, R), (x, half * 1.1, R), 0.055, "metal", STEEL, sides=12)
    else:
        k.lathe([(R * 0.80, -half * 0.8), (R, -half * 0.4), (R, half * 0.4), (R * 0.80, half * 0.8)], "matte", RUBBER, at=at, turn=turn, sides=n)
        k.lathe([(R * 0.80, half * 0.8), (R * 0.74, 0), (R * 0.80, -half * 0.8)], "metal", STEEL, at=at, turn=turn, sides=n)
        for i in range(3):
            a = i / 3 * math.pi
            c, s = math.cos(a), math.sin(a)
            k.box((x, 0, R), (R * 1.5, 0.012, 0.03), "metal", STEEL, turn=(0, a, 0))


def limb(k, pts, rs, col, sides, mat="matte"):
    k.sweep(pts, rs, mat, col, sides=sides)


def guard(k, x, r, half, a0, a1, q):
    n = 8 if q == 2 else 4
    rows = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        c, s = math.cos(a), math.sin(a)
        rows.append([(x + (r + h) * c, y, R + (r + h) * s) for y, h in ((-half, -0.02), (-half * 0.6, 0.008), (half * 0.6, 0.008), (half, -0.02), (half * 0.6, -0.004), (-half * 0.6, -0.004))])
    k.loft(rows, "body", 0xffffff)


def machine(k, q):
    hi = q == 2
    m = 8 if hi else 4
    bike_wheel(k, BACK[0], 0.055, q)
    bike_wheel(k, FRONT[0], 0.045, q)
    guard(k, BACK[0], R + 0.035, 0.07, 0.55, 2.7, q)
    guard(k, FRONT[0], R + 0.03, 0.055, 0.25, 2.5, q)
    # Fork, head, handlebar.
    for s in (1, -1):
        k.sweep([(0.70, 0.075 * s, R), (0.44, 0.075 * s, 0.88)], 0.02, "metal", CHROME, sides=m)
        k.sweep([(-0.69, 0.10 * s, R), (-0.16, 0.10 * s, 0.36)], 0.02, "matte", BLACK, sides=m)
        k.sweep([(-0.62, 0.12 * s, R + 0.03), (-0.44, 0.12 * s, 0.70)], [0.036, 0.026] if hi else 0.03, "metal", CHROME if hi else STEEL, sides=m)
        k.sweep([(0.40, 0.05 * s, 0.92), (0.38, 0.16 * s, 1.03), (0.28, 0.34 * s, 1.02)], 0.013, "metal", CHROME, sides=m)
        k.tube((0.31, 0.27 * s, 1.022), (0.255, 0.39 * s, 1.018), 0.019, "matte", BLACK, sides=m)
        # Mirrors.
        if hi:
            k.sweep([(0.33, 0.24 * s, 1.03), (0.34, 0.31 * s, 1.20)], 0.006, "metal", CHROME, sides=4)
            k.join(hull(((-0.02, 0.02), (-0.06, 0.06), (-0.04, 0.04)), (1, 1, 1), 0.018, 1, lambda x, y, z: (x, y, z), "matte", BLACK), at=(0.34, 0.32 * s, 1.23))
            k.box((0.317, 0.32 * s, 1.23), (0.006, 0.09, 0.055), "metal", 0x8fa0aa)
        else:
            k.box((0.34, 0.30 * s, 1.20), (0.03, 0.11, 0.09), "matte", BLACK)
        # Indicators on stalks, large enough to be seen.
        ind = "indicatorleft" if s > 0 else "indicatorright"
        for x, y, z in ((0.50, 0.19, 0.90), (-0.86, 0.17, 0.72)):
            if hi:
                k.tube((x, 0.04 * s, z), (x, y * s, z), 0.009, "matte", BLACK, sides=5)
                k.join(hull(((-0.03, 0.03), (-0.04, 0.04), (-0.035, 0.035)), (1, 1, 1), 0.015, 1, lambda x, y, z: (x, y, z), ind, AMBER), at=(x, y * s, z))
            else:
                k.box((x, y * s, z), (0.06, 0.08, 0.07), ind, AMBER)
    # Frame, engine, exhaust.
    if hi:
        k.sweep([(0.42, 0, 0.86), (0.30, 0, 0.52), (0.18, 0, 0.27), (-0.18, 0, 0.27)], 0.022, "matte", BLACK, sides=7)
        k.sweep([(0.40, 0, 0.88), (-0.10, 0, 0.74), (-0.62, 0, 0.72)], 0.022, "matte", BLACK, sides=7)
        k.join(hull(((-0.16, 0.16), (-0.12, 0.12), (-0.11, 0.11)), (1, 1, 1), 0.05, 2, lambda x, y, z: (x, y, z), "metal", 0x8a8e91), at=(-0.02, 0, 0.36))
        for i in range(6):  # Cooling fins on a leaning cylinder.
            t = i / 5
            k.box((0.12 + 0.05 * t, 0, 0.44 + 0.15 * t), (0.17, 0.17, 0.014), "metal", 0x9a9ea1, turn=(0, 0.3, 0))
        k.box((0.145, 0, 0.51), (0.12, 0.12, 0.18), "matte", STEEL_DARK, turn=(0, 0.3, 0))
        k.lathe([(0.075, 0.0), (0.07, 0.02), (0, 0.025)], "metal", CHROME, at=(-0.08, -0.12, 0.36), turn=(math.pi / 2, 0, 0), sides=14)
        k.lathe([(0.075, 0.0), (0.07, 0.02), (0, 0.025)], "metal", CHROME, at=(-0.05, 0.12, 0.36), turn=(-math.pi / 2, 0, 0), sides=14)
    else:
        k.box((0.02, 0, 0.42), (0.36, 0.22, 0.30), "metal", 0x74787b, top=(0.8, 0.8))
        k.box((0.30, 0, 0.58), (0.05, 0.05, 0.6), "matte", BLACK, turn=(0, 0.45, 0))
    ex = [(0.22, -0.06, 0.55), (0.30, -0.11, 0.38), (0.18, -0.14, 0.24), (-0.25, -0.15, 0.25), (-0.90, -0.16, 0.36)]
    k.sweep(ex if hi else [ex[0], ex[2], ex[4]], [0.022, 0.022, 0.024, 0.04, 0.045] if hi else [0.025, 0.03, 0.045], "metal", CHROME, sides=8 if hi else 5)
    # Tank, side panels, seat, tail: the painted parts.
    tank = hull(((-0.26, 0.26), (-0.135, 0.135), (-0.10, 0.12)), (3, 3, 2) if hi else (1, 1, 1), 0.08, 2 if hi else 1, lambda x, y, z: (x, y * (1 - 0.35 * smooth(0.05, -0.26, x)) * (1 - 0.25 * smooth(0.0, -0.10, z)), z + 0.10 * x), "body")
    k.join(tank, at=(0.17, 0, 0.83))
    if hi:
        k.lathe([(0.035, 0), (0.035, 0.012), (0, 0.016)], "metal", CHROME, at=(0.20, 0, 0.965), sides=12)
        for s in (1, -1):
            p = [(0.36, 0.137, 0.86), (0.06, 0.131, 0.80), (0.02, 0.127, 0.85), (0.34, 0.137, 0.93)]
            q4 = [(x, (y + 0.003) * s, z) for x, y, z in p]
            k.face(q4 if s < 0 else q4[::-1], "matte", 0xe6e2d6)
    for s in (1, -1):
        p = [(-0.10, 0.115 * s, 0.50), (-0.42, 0.115 * s, 0.52), (-0.50, 0.10 * s, 0.70), (-0.10, 0.10 * s, 0.73)]
        k.face(p if s < 0 else p[::-1], "body", 0xffffff)
    seat = hull(((-0.36, 0.36), (-0.125, 0.125), (-0.045, 0.045)), (4, 1, 1) if hi else (1, 1, 1), 0.04, 2 if hi else 1, lambda x, y, z: (x, y * (1 - 0.3 * smooth(0.05, 0.36, x)), z + 0.05 * smooth(-0.05, -0.36, x)), "matte", 0x1c1b1b)
    k.join(seat, at=(-0.40, 0, 0.775))
    k.box((-0.80, 0, 0.70), (0.16, 0.14, 0.09), "body", 0xf0f0f0, bevel=0.02 if hi else 0, steps=1)
    k.box((-0.885, 0, 0.705), (0.03, 0.17, 0.10), "taillamp", TAIL, bevel=0.012 if hi else 0, steps=1)
    k.box((-0.92, 0, 0.55), (0.012, 0.20, 0.15), "matte", PLATE_BACK, turn=(0, 0.25, 0))
    k.box((-0.88, 0, 0.62), (0.05, 0.10, 0.18), "matte", BLACK, turn=(0, 0.25, 0))
    # Headlamp in a painted shell, dials.
    c = (0.50, 0, 0.90)
    turn = (0, math.pi / 2, 0)
    if hi:
        k.lathe([(0, -0.10), (0.06, -0.085), (0.098, -0.02), (0.102, 0.02)], "body", 0xffffff, at=c, turn=turn, sides=16)
        k.lathe([(0.102, 0.02), (0.108, 0.035), (0.095, 0.042)], "metal", CHROME, at=c, turn=turn, sides=16)
        k.lathe([(0.095, 0.042), (0.06, 0.058), (0, 0.064)], "headlamp", HEAD, at=c, turn=turn, sides=16)
        for s in (1, -1):
            k.lathe([(0.035, 0), (0.035, 0.03), (0, 0.032)], "matte", BLACK, at=(0.42, 0.045 * s, 0.98), turn=(0, -0.5, 0), sides=10)
        k.box((-0.24, 0.20, 0.30), (0.05, 0.12, 0.02), "matte", BLACK)
        for s in (1, -1):
            k.tube((-0.05, 0.1 * s, 0.28), (-0.05, 0.26 * s, 0.28), 0.014, "matte", BLACK, sides=6)
    else:
        k.lathe([(0.03, -0.09), (0.105, 0.02)], "body", 0xffffff, at=c, turn=turn, sides=8)
        k.lathe([(0.105, 0.02), (0, 0.05)], "headlamp", HEAD, at=c, turn=turn, sides=8)
    # Carrier with a crate tied on.
    if hi:
        for y in (-0.14, 0, 0.14):
            k.box((-0.80, y, 0.845), (0.34, 0.018, 0.016), "metal", CHROME)
        for x in (-0.95, -0.65):
            k.box((x, 0, 0.845), (0.018, 0.32, 0.016), "metal", CHROME)
        for i in range(3):
            z = 0.90 + 0.085 * i
            for s in (1, -1):
                k.box((-0.82, 0.185 * s, z), (0.36, 0.018, 0.062), "matte", 0xb98a4e)
                k.box((-0.82 + 0.18 * s, 0, z), (0.018, 0.36, 0.062), "matte", 0xad7f46)
        k.box((-0.82, 0, 0.94), (0.33, 0.33, 0.14), "matte", 0x6a4a2c)
        for i in range(9):  # Tomatoes in it, from the market.
            k.lathe([(0, -0.045), (0.05, 0), (0, 0.042)], "matte", (0xc23a22, 0xd2582a, 0xb5301e)[i % 3], at=(-0.93 + 0.11 * (i % 3), -0.11 + 0.11 * (i // 3), 1.05 + 0.012 * ((i * 7) % 3)), sides=7)
    else:
        k.box((-0.82, 0, 0.98), (0.38, 0.38, 0.25), "matte", 0xb3854a)
        k.box((-0.82, 0, 1.07), (0.32, 0.32, 0.09), "matte", 0xbd3a24, top=(0.8, 0.8))


def rider(k, q):
    hi = q == 2
    n = 9 if hi else 5
    hip, chest, neck = (-0.27, 0, 0.90), (-0.13, 0, 1.24), (-0.05, 0, 1.45)
    # Body: rings that lean forward a little.
    rings = []
    spec = ((0.0, 0.125, 0.165, -0.30, 0.84), (0.0, 0.135, 0.17, -0.28, 0.95), (0, 0.125, 0.165, -0.215, 1.10), (0, 0.135, 0.195, -0.145, 1.27), (0, 0.115, 0.205, -0.10, 1.38), (0, 0.06, 0.09, -0.06, 1.46)) if hi else ((0, 0.13, 0.17, -0.29, 0.84), (0, 0.13, 0.19, -0.16, 1.25), (0, 0.10, 0.19, -0.10, 1.39), (0, 0.05, 0.08, -0.06, 1.46))
    m = 12 if hi else 6
    for _, a, b, x, z in spec:
        rings.append([(x + a * math.cos(i / m * math.tau), b * math.sin(i / m * math.tau), z) for i in range(m)])
    k.loft(rings, "matte", JACKET if hi else 0xc98f22)
    if hi:  # A bright vest over the jacket.
        rows = []
        for x, a, b, z in ((-0.265, 0.148, 0.182, 0.98), (-0.21, 0.137, 0.177, 1.10), (-0.145, 0.147, 0.202, 1.27), (-0.115, 0.135, 0.19, 1.36)):
            rows.append([(x + a * math.cos(i / m * math.tau), b * math.sin(i / m * math.tau), z) for i in range(m)])
        k.loft(rows, "matte", 0xe8a21e, caps=False)
    for s in (1, -1):
        # Legs with bent knees, feet on the pegs.
        limb(k, [(-0.26, 0.10 * s, 0.86), (0.10, 0.20 * s, 0.78), (0.13, 0.205 * s, 0.70), (-0.04, 0.20 * s, 0.40)], [0.095, 0.075, 0.068, 0.05], JEANS, n)
        if hi:
            k.join(hull(((-0.12, 0.14), (-0.045, 0.045), (0, 0.10)), (1, 1, 1), 0.035, 1, lambda x, y, z: (x, y, z * (1 - 0.4 * smooth(0, 0.14, x))), "matte", SHOE), at=(-0.03, 0.205 * s, 0.285))
        else:
            k.box((-0.02, 0.205 * s, 0.33), (0.25, 0.09, 0.09), "matte", SHOE)
        # Arms to the grips.
        limb(k, [(-0.11, 0.18 * s, 1.36), (-0.03, 0.30 * s, 1.18), (0.03, 0.335 * s, 1.09), (0.25, 0.335 * s, 1.045)] if hi else [(-0.11, 0.18 * s, 1.36), (0.0, 0.32 * s, 1.12), (0.25, 0.335 * s, 1.045)], [0.06, 0.05, 0.045, 0.034] if hi else [0.06, 0.05, 0.035], JACKET, n)
        k.box((0.28, 0.335 * s, 1.03), (0.09, 0.08, 0.06), "matte", GLOVE, bevel=0.018 if hi else 0, steps=1)
    # Neck and helmet in the bike's colour, with a dark visor.
    k.tube((-0.055, 0, 1.42), (-0.03, 0, 1.52), 0.05, "matte", SKIN, sides=n, caps=False)
    c = Vector((-0.005, 0, 1.60))
    if hi:
        k.lathe([(0.085, -0.115), (0.115, -0.085), (0.132, -0.02), (0.130, 0.045), (0.105, 0.105), (0.055, 0.137), (0, 0.145)], "body", 0xffffff, at=c, sides=18)
        a = [(-1.05 + 2.1 * i / 6) for i in range(7)]
        lo = [c + Vector((0.137 * math.cos(t) + 0.004, 0.137 * math.sin(t), -0.045)) for t in a]
        up = [c + Vector((0.128 * math.cos(t) + 0.006, 0.128 * math.sin(t), 0.055)) for t in a]
        mid = [c + Vector((0.139 * math.cos(t) + 0.008, 0.139 * math.sin(t), 0.005)) for t in a]
        k.loft([lo, mid, up], "glass", 0x15191c, closed=False, caps=False)
        k.box(c + Vector((0.092, 0, -0.085)), (0.08, 0.15, 0.06), "body", 0xe8e8e8, bevel=0.02, steps=1)
        k.lathe([(0.134, -0.028), (0.136, -0.012)], "matte", 0xe6e2d6, at=c + Vector((-0.004, 0, 0)), sides=18)
    else:
        k.lathe([(0.10, -0.115), (0.135, -0.01), (0.10, 0.10), (0, 0.145)], "body", 0xffffff, at=c, sides=8)
        k.box(c + Vector((0.068, 0, 0.005)), (0.14, 0.15, 0.09), "glass", 0x15191c)


def spread(x, y, z):
    """Sets the wheels further apart, to the 2.2 m the game expects, and leaves them round."""
    return x + 0.075 * (smooth(0.06, 0.38, x) - smooth(-0.04, -0.37, x)), y, z


def build(q):
    k = Kit()
    machine(k, q)
    rider(k, q)
    bend(k, spread)
    k.occlude(0.55, reach=0.45)
    return grime(k, high=0.45, low=0.05, amount=0.9)


def far():
    """60 to 90 triangles: the rider from above, both wheels, the crate and the lamps."""
    h = Shell(lambda x, z: 0.0)
    for x in (BACK[0], FRONT[0]):  # Wheels as two plates each, a little apart at the hub.
        for s in (1, -1):
            p = [(x + (R + 0.04) * math.cos(i / 6 * math.tau), 0.035 * s, R + (R + 0.04) * math.sin(i / 6 * math.tau)) for i in range(6)]
            h.k.face(p if s < 0 else p[::-1], "matte", 0x222223)
    # Engine and tank in one, the seat and the crate behind.
    h.width = lambda x, z: 0.10
    h.side([(-0.52, 0.30), (0.14, 0.27), (0.68, 0.36), (0.47, 0.80), (-0.52, 0.72)], "metal", 0x54585b)
    h.side([(-0.95, 0.68), (-0.10, 0.68), (-0.10, 0.82), (-0.95, 0.82)], "matte", 0x1c1b1b)
    h.lid(-0.10, 0.46, 0.27, 0.74, 0.95, "body", 0xffffff, top=(0.8, 0.7))
    h.lid(-1.02, -0.63, 0.38, 0.74, 1.10, "matte", 0xb3854a, open=((1, 0),))
    # Rider: legs, body, arms and helmet.
    for s in (1, -1):
        h.width = lambda x, z: 0.19
        h.side([(-0.30, 0.90), (0.17, 0.80), (0.10, 0.60), (-0.16, 0.30), (-0.34, 0.74)], "matte", JEANS, sides=(s,))
        h.k.face([(p[0], p[1] * s, p[2]) for p in ((-0.12, 0.17, 1.38), (0.02, 0.36, 1.14), (0.28, 0.36, 1.05), (0.28, 0.27, 1.03))[:: -s]], "matte", JACKET)
    k = Kit().loft([[(x + 0.12 * a, 0.19 * b * w, z) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for x, z, w in ((-0.29, 0.78, 0.9), (-0.13, 1.30, 1.05), (-0.07, 1.46, 0.6))], "matte", 0xd09a2a)
    k.bm.normal_update()
    bmesh.ops.delete(k.bm, geom=[f for f in k.bm.faces if abs(f.normal.z) > 0.9], context="FACES")
    h.k.join(k)
    h.lid(-0.14, 0.13, 0.26, 1.47, 1.74, "body", 0xffffff, top=(0.75, 0.75))
    h.end(0.145, [(-0.10, 1.56), (0.10, 1.56), (0.09, 1.68), (-0.09, 1.68)], "glass", 0x15191c)
    h.end(0.56, [(-0.12, 0.80), (0.12, 0.80), (0.12, 1.02), (-0.12, 1.02)], "headlamp", HEAD)
    h.end(-1.035, [(-0.12, 0.68), (0.12, 0.68), (0.12, 0.82), (-0.12, 0.82)], "taillamp", TAIL)
    for s, ind in ((1, "indicatorleft"), (-1, "indicatorright")):
        h.k.face([(0.55, 0.12 * s, 0.82), (0.55, 0.26 * s, 0.90), (0.55, 0.12 * s, 0.98)][:: s], ind, AMBER)
        h.k.face([(-1.03, 0.12 * s, 0.68), (-1.03, 0.26 * s, 0.75), (-1.03, 0.12 * s, 0.82)][:: -s], ind, AMBER)
    bend(h.k, spread)
    return h.done(0.4)


if __name__ == "__main__":
    save("vehicles", "motorbike", close=build(2), near=build(1), far=far(), smooth=50)
