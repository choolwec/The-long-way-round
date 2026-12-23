"""City bus with two doors on the left, a lit route board and coolers on the roof. Replaces the built-in bus."""
from shell import *

CREAM, YELLOW = 0xefe9d6, 0xe2b23a
L, W, Z0, Z1 = 5.9, 1.25, 0.32, 3.02
FRONT = curve((0.32, 5.78), (0.55, 5.86), (1.0, 5.90), (1.3, 5.88), (2.5, 5.74), (2.85, 5.66), (3.02, 5.52))
BACK = curve((0.32, -5.80), (0.6, -5.88), (1.3, -5.90), (2.6, -5.84), (3.02, -5.70))
SIDE = curve((0.32, 1.19), (0.6, 1.235), (1.2, 1.25), (2.5, 1.215), (3.02, 1.15))
BOW = 0.20  # how far the corners of the nose turn back
WHEELS, R = (-3.4, 3.5), 0.48
DOORS = ((4.05, 5.17), (-1.02, 0.10))
LOW, HIGH = 1.33, 2.48


def shape(x, y, z):
    v, up = y / W, (z - Z0) / (Z1 - Z0)
    if x > 0:
        x *= FRONT(z) / L
        x -= BOW * v * v * v * v * smooth(4.6, 5.8, x) + 0.05 * v * v * smooth(4.6, 5.8, x)
    else:
        x *= -BACK(z) / L
        x += 0.08 * v * v * smooth(-5.0, -5.8, x)
    return x, v * SIDE(z) * (1 - 0.03 * smooth(4.8, 5.9, x)), z + 0.05 * (1 - v * v) * up**6


def panes(a, b, n, gap=0.07):
    w = (b - a) / n
    return [(a + w * i + gap / 2, a + w * (i + 1) - gap / 2) for i in range(n)]


LEFT = panes(-5.55, -1.10, 3) + panes(0.18, 3.97, 3)
RIGHT = panes(-5.55, 4.10, 7) + [(4.24, 5.12)]


def rect(a, b, z0=LOW, z1=HIGH):
    return [(a, z0), (b, z0), (b, z1), (a, z1)]


def build(q):
    hi = q == 2
    n = 3 if hi else 0
    parts = ([-5.2, -4.4, -3.4, -2.4, -1.2, 0.2, 1.6, 2.6, 3.5, 4.4, 5.2, 5.5], 8, [0.6, 0.9, 1.3, 1.7, 2.1, 2.5, 2.75]) if hi else ([-4.6, 0.0, 4.9], 3, [0.9, 1.3, 2.5])
    s = hull(((-L, L), (-W, W), (Z0, Z1)), parts, (0.17, 0.13, 0.13), 3 if hi else 1, shape)
    skin, k = Skin(s), Kit()
    wall = ("matte", BLACK) if hi else None
    s = cut(s, arches(WHEELS, (0.57, R + 0.01), 0.7, 22 if hi else 9))
    inset = (lambda x, y, z: (x, y * 0.99, z)) if hi else None
    # Side windows in a black band.
    for side, list_, bands in ((1, LEFT, ((-5.60, -1.08), (0.16, 3.99))), (-1, RIGHT, ((-5.60, 5.18),))):
        lo, up = sorted((0.7 * side, 2 * side))
        for a, b in list_:
            s, g = inlay(s, prism(rounded(rect(a, b), 0.05, n), "y", lo, up), "glass", GLASS, inset, wall)
            k.join(g)
        for a, b in bands:
            s, g = split(s, prism(rect(a, b, LOW - 0.045, HIGH + 0.045), "y", lo, up))
            k.join(tint(g, "matte", BLACK, only="body"))
    # Doors: two leaves of glass in a dark frame.
    for a, b in DOORS:
        mid = (a + b) / 2
        for x0, x1 in ((a + 0.05, mid - 0.025), (mid + 0.025, b - 0.05)):
            s, g = inlay(s, prism(rounded(rect(x0, x1, 0.52, 2.42), 0.05, n), "y", 0.7, 2), "glass", 0x25323a, (lambda x, y, z: (x, y * 0.975, z)) if hi else None, wall)
            k.join(g)
        s, g = inlay(s, prism(rect(a, b, 0.40, 2.52), "y", 0.7, 2), "matte", 0x2b2e30, (lambda x, y, z: (x, y * 0.985, z)) if hi else None, wall)
        recolour(g, "matte", 0x2b2e30, lambda p: True)
        k.join(g)
    # Front and back glass, route boards.
    s, g = inlay(s, prism(rounded([(-1.10, 1.20), (1.10, 1.20), (1.07, 2.50), (-1.07, 2.50)], 0.12, n), "x", 5.0, 7), "glass", GLASS, (lambda x, y, z: (x - 0.012, y, z)) if hi else None, wall)
    k.join(g)
    s, g = inlay(s, prism(rounded([(-0.86, 2.565), (0.86, 2.565), (0.84, 2.84), (-0.84, 2.84)], 0.04, n), "x", 5.0, 7), "matte", BLACK, None, None)
    # Rows of lit amber on the board.
    for y0, y1 in ((-0.74, -0.46), (-0.36, -0.07), (0.04, 0.32), (0.40, 0.74)) if hi else ((-0.72, 0.72),):
        for z0, z1 in ((2.61, 2.655), (2.68, 2.725), (2.75, 2.795)) if hi else ((2.63, 2.78),):
            g, lit = split(g, prism([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], "x", 4, 7))
            k.join(tint(lit, "lamp", 0xffb347 if hi else 0xd8963a))
    k.join(g)
    s, g = inlay(s, prism(rounded([(-0.95, 1.72), (0.95, 1.72), (0.92, 2.50), (-0.92, 2.50)], 0.10, n), "x", -7, -5.2), "glass", GLASS, (lambda x, y, z: (x + 0.012, y, z)) if hi else None, wall)
    k.join(g)
    # Lamps.
    for sd in (1, -1):
        ind = "indicatorleft" if sd > 0 else "indicatorright"
        m = lambda pts: [(y * sd, z) for y, z in pts]
        s, g = inlay(s, prism(rounded(m([(0.62, 0.70), (1.35, 0.70), (1.35, 0.94), (0.66, 0.94)]), 0.04, n - 1), "x", 5.35, 7), "headlamp", HEAD_DIM, (lambda x, y, z: (x - 0.01, y * 0.995, z)) if hi else None, wall)
        g, a = split(g, prism(m([(1.07, 0.5), (1.5, 0.5), (1.5, 1.1), (1.07, 1.1)]), "x", 5, 7))
        k.join(g).join(tint(a, ind, AMBER))
        for y, r in ((0.95, 0.10), (0.75, 0.085)) if hi else ():
            lens(k, skin.front(y * sd, 0.82, -0.016), (1, 0.12 * sd, 0), r, "headlamp", HEAD, 16, 0.25, ("metal", CHROME))
        s, g = inlay(s, prism(rounded(m([(0.98, 0.78), (1.40, 0.78), (1.40, 1.52), (0.98, 1.52)]), 0.03, n - 1), "x", -7, -5.72), "taillamp", TAIL, (lambda x, y, z: (x + 0.006, y * 0.997, z)) if hi else None, wall)
        g, a = split(g, prism(m([(0.9, 1.10), (1.5, 1.10), (1.5, 1.30), (0.9, 1.30)]), "x", -7, -5))
        k.join(tint(a, ind, AMBER))
        if hi:
            g, a = split(g, prism(m([(0.9, 0.7), (1.5, 0.7), (1.5, 0.90), (0.9, 0.90)]), "x", -7, -5))
            k.join(tint(a, "matte", 0xdcd9d4))
        k.join(g)
    # Dark bumpers, a cream belt that sweeps up at the back, and a yellow line.
    for a in ([(5.3, 0.2), (5.3, 0.62), (7, 0.62), (7, 0.2)], [(-5.45, 0.2), (-5.45, 0.60), (-7, 0.60), (-7, 0.2)]):
        s, g = inlay(s, prism(a, "y", -2, 2), "matte", TRIM, (lambda x, y, z: (x + (0.02 if x > 0 else -0.02), y * 1.006, z)) if hi else None, wall)
        if hi:
            recolour(g, "matte", TRIM)
        k.join(g)
    s, g = split(s, prism([(5.0, 0.86), (5.0, 1.20), (-3.6, 1.20), (-4.7, 2.60), (-7, 2.60), (-7, 1.55), (-5.0, 1.35), (-4.4, 0.86)], "y", -2, 2))
    k.join(tint(g, "matte", CREAM, only="body"))
    s, g = split(s, prism([(5.0, 0.77), (5.0, 0.82), (-4.6, 0.82), (-4.6, 0.77)], "y", -2, 2))
    k.join(tint(g, "matte", YELLOW, only="body"))
    if hi:
        # Flaps along the skirt and at the back.
        for sd, xs in ((1, (-2.6, -1.9, 0.9, 1.7, 2.6)), (-1, (-2.6, -1.8, -1.0, 0.0, 1.0, 1.9, 2.7))):
            s, g = grooves(s, sd, *[[(x, 0.34), (x, 0.76)] for x in xs], deep=0.9)
            k.join(g)
        s, g = grooves(s, "back", [(-0.90, 0.66), (0.90, 0.66), (0.90, 1.60), (-0.90, 1.60), (-0.90, 0.66)], deep=-5.4, wide=0.016)
        k.join(g)
    k.join(s)
    if not hi:
        k = lighten(finish(k, 0.45), 880)
    w = wheel(R, 0.15, q, "steel", 0.60, 0xb9bcbf, dish=-0.1)
    wheels(k, WHEELS, w, 1.06, R)
    finish(k, 0.45).occlude(0.6, reach=1.0)

    d = Kit()
    # On the roof: a cooler, hatches.
    if hi:
        d.join(hull(((-1.25, 1.25), (-0.80, 0.80), (0, 0.22)), (4, 4, 1), (0.16, 0.14, 0.10), 2, lambda x, y, z: (x, y, z), "matte", 0xd9dbd8), at=(-2.2, 0, 3.02))
        for x in (-2.75, -1.65):
            d.lathe([(0.30, 0.0), (0.30, 0.035), (0.26, 0.035), (0.25, 0.01), (0, 0.005)], "matte", 0x4a4e50, at=(x, 0, 3.235), sides=18)
        for i in range(6):
            d.box((-2.2, -0.35 + 0.14 * i, 3.245), (0.34, 0.05, 0.012), "matte", 0x55595b)
        for x in (1.0, 3.4):
            d.box((x, 0, 3.085), (0.85, 0.72, 0.07), "matte", 0xc9cccb, bevel=0.025)
            d.box((x, 0, 3.12), (0.70, 0.56, 0.02), "matte", 0xdfe1df, bevel=0.008, steps=1)
    else:
        d.box((-2.2, 0, 3.12), (2.5, 1.6, 0.22), "matte", 0xd9dbd8, top=(0.92, 0.88))
        for x in (1.0, 3.4):
            d.box((x, 0, 3.09), (0.85, 0.72, 0.07), "matte", 0xc9cccb)
    for sd in (1, -1):
        if hi:
            # Mirrors on arms that reach forward.
            d.sweep([skin.side(5.45, 2.62, sd, -0.02), (5.82, 1.27 * sd, 2.60), (6.02, 1.33 * sd, 2.50), (6.03, 1.33 * sd, 2.38)], 0.022, "matte", BLACK, sides=6)
            d.box((6.03, 1.33 * sd, 2.16), (0.09, 0.22, 0.46), "matte", BLACK, bevel=0.035, steps=2)
            d.box((5.982, 1.33 * sd, 2.16), (0.01, 0.18, 0.40), "metal", 0x8fa0aa)
            for x in (-4.6, 1.3, 2.6):
                d.box(skin.side(x, 0.70, sd, 0.004), (0.10, 0.02, 0.04), "taillamp" if x < 0 else "matte", TAIL if x < 0 else AMBER)
            d.box((-4.2, 1.02 * sd, 0.30), (0.02, 0.32, 0.34), "matte", BLACK)
        else:
            d.box((6.0, 1.32 * sd, 2.18), (0.09, 0.2, 0.46), "matte", BLACK)
    if hi:
        for list_, sd in ((LEFT, 1), (RIGHT[:-1], -1)):  # Sliding top lights.
            for a, b in list_:
                p, r = skin.side(a + 0.03, 2.16, sd, -0.005), skin.side(b - 0.03, 2.16, sd, -0.005)
                d.box((p + r) / 2, ((r - p).length, 0.02, 0.03), "metal", 0x6c7174)
        shirts = (0xc8553a, 0xe6dcc0, 0x3f78a8, 0xd9a13a, 0x7a9a52, 0xf0f0ea, 0x8a4a7a)
        seats = [(a + (b - a) * t, sd, LOW + 0.14 + 0.04 * ((i * 3 + j) % 3), shirts[(i * 2 + j) % 7]) for sd, l in ((1, LEFT), (-1, RIGHT[:-1])) for i, (a, b) in enumerate(l) for j, t in enumerate((0.3, 0.74)) if (i * 5 + j * 3 + sd) % 7 not in (0, 3)]
        riders(d, skin, seats)
        riders(d, skin, [(4.62, -1, 1.42, 0xb9c4d0)])
        for a, b in DOORS:
            d.box(skin.side((a + b) / 2, 1.42, 1, -0.01), (0.09, 0.03, 0.9), "matte", BLACK)
            d.box((a / 2 + b / 2, 1.215, 0.37), (b - a, 0.1, 0.03), "metal", 0x8d9194)
        for y in (-0.62, 0.36):
            wiper(d, skin, (y, 1.15), (y + 0.30, 1.40), (0.33, 0.13))
        for i in range(7):  # Engine louvres.
            d.sweep([skin.back(y, 0.78 + 0.055 * i, 0.004) for y in (-0.7, 0, 0.7)], 0.014, "matte", BLACK, sides=4)
        d.lathe([(0.11, 0), (0.11, 0.015), (0.09, 0.025), (0, 0.028)], "metal", CHROME, at=skin.front(0, 1.02), turn=(0, math.pi / 2, 0), sides=16)
        for z in (0.74, 0.80, 0.86):
            d.sweep([skin.front(y, z, 0.004) for y in (-0.48, 0, 0.48)], 0.016, "matte", BLACK, sides=4)
        d.box(skin.back(0, 2.60, 0.0), (0.05, 0.7, 0.05), "taillamp", TAIL)
        d.box(skin.side(3.0, 2.68, 1, 0.004), (0.9, 0.03, 0.17), "matte", BLACK)
        d.box(skin.side(3.0, 2.68, 1, 0.024), (0.78, 0.03, 0.09), "lamp", 0xe09a3a)
    else:
        for z in (0.8, 1.0):
            d.face([skin.back(0.7, z, 0.01), skin.back(-0.7, z, 0.01), skin.back(-0.7, z + 0.12, 0.01), skin.back(0.7, z + 0.12, 0.01)], "matte", BLACK)
        d.box(skin.front(0, 0.80, 0.0), (0.02, 0.95, 0.14), "matte", BLACK)
    plate(d, skin.front(0, 0.47, 0.03), False, q)
    plate(d, skin.back(0, 1.36, 0.012), True, q)
    return grime(k.join(finish(d).occlude(0.5, reach=0.3)), high=1.0, low=0.3, amount=0.9)


def far():
    """At most 110 triangles."""
    h = Shell(lambda x, z: SIDE(z) * (1 - 0.03 * smooth(4.8, 5.9, x)), 0.5)
    P = [(5.80, 0.34, 0.22), (5.90, 1.22, 0.22), (5.75, 2.52, 0.18), (5.62, 3.04), (-5.72, 3.04), (-5.90, 1.35), (-5.82, 0.34)]
    h.across(*P[:2]).across(P[1], P[2], mat="glass", col=GLASS).across(*P[2:5]).across(P[4], P[5], mat="matte", col=CREAM).across(*P[5:])
    h.side([P[0], P[1], P[2], P[3], P[4], P[5], P[6]])
    h.side([(5.12, LOW - 0.03), (-5.58, LOW - 0.03), (-5.58, HIGH + 0.03), (5.12, HIGH + 0.03)], "glass", GLASS, 0.014)
    h.side([(5.0, 0.86), (5.0, 1.20), (-5.88, 1.28), (-5.88, 0.86)], "matte", CREAM, 0.014)  # The cream belt, and the cream back above it.
    h.side([(5.0, 0.76), (5.0, 0.83), (-4.6, 0.83), (-4.6, 0.76)], "matte", YELLOW, 0.014)
    for a, b in DOORS:
        h.side([(a, 0.42), (b, 0.42), (b, 2.48), (a, 2.48)], "glass", 0x25323a, 0.03, sides=(1,))
    h.end([-5.866, -5.866, -5.79, -5.79], [(-0.95, 1.72), (0.95, 1.72), (0.92, 2.48), (-0.92, 2.48)], "glass", GLASS)
    h.end([5.755, 5.755, 5.69, 5.69], [(-0.80, 2.60), (0.80, 2.60), (0.80, 2.84), (-0.80, 2.84)], "lamp", 0xe09a3a)
    h.end(5.862, [(-0.60, 0.40), (0.60, 0.40), (0.60, 0.72), (-0.60, 0.72)], "matte", TRIM)
    h.lamps(5.87, (0.62, 1.20, 0.68, 0.96), (1.0, 1.20, 0.68, 0.96), -5.88, (0.90, 1.20, 0.76, 1.52), (0.90, 1.20, 1.0, 1.38), 0.22)
    h.lid(-3.45, -0.95, 1.6, 3.02, 3.24, "matte", 0xd9dbd8, top=(0.92, 0.88))
    for x in (1.0, 3.4):
        h.k.face([(x - 0.42, -0.36, 3.08), (x + 0.42, -0.36, 3.08), (x + 0.42, 0.36, 3.08), (x - 0.42, 0.36, 3.08)], "matte", 0xc9cccb)
    h.tyres(WHEELS, W + 0.035, R, 0x7f8386)
    return h.done(1.0)


if __name__ == "__main__":
    save("vehicles", "bus", close=build(2), near=build(1), far=far(), smooth=40)
