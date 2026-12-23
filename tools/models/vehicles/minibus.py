"""Shared taxi: a boxy, high-roofed van in blue and white. Replaces the built-in minibus."""
from shell import *

WHITE = 0xf1efe8
L, W, Z0, Z1 = 2.75, 0.95, 0.27, 2.24
FRONT = curve((0.27, 2.66), (0.42, 2.72), (0.7, 2.75), (0.92, 2.72), (1.06, 2.66), (1.18, 2.53), (1.92, 2.02), (2.08, 1.86), (2.17, 1.62), (2.24, 1.25))
BACK = curve((0.27, -2.68), (0.5, -2.73), (1.2, -2.73), (1.9, -2.67), (2.24, -2.56))
SIDE = curve((0.27, 0.90), (0.5, 0.94), (0.9, 0.955), (1.15, 0.945), (1.9, 0.865), (2.24, 0.81))
ROOF = curve((-2.7, -0.03), (-1.6, 0.0), (0.4, 0.0), (1.4, -0.03), (2.7, -0.05))
BOW = 0.17  # how far the nose curves in plan
WHEELS, R = (-1.7, 1.7), 0.335


def shape(x, y, z):
    v, up = y / W, (z - Z0) / (Z1 - Z0)
    if x > 0.1:
        x = 0.1 + (x - 0.1) * (FRONT(z) - 0.1) / (L - 0.1)
        x -= BOW * v * v * smooth(0.6, 2.4, x)
    else:
        x = x * BACK(z) / -L
        x += 0.05 * v * v * smooth(-1.8, -2.7, x)
    y = v * SIDE(z) * (1 - 0.05 * smooth(1.7, 2.75, x) - 0.015 * smooth(-1.8, -2.75, x))
    return x, y, z + (ROOF(x) + 0.05 * (1 - v * v)) * up**5


SIDES = [  # Side windows, as (x, z) outlines: front door, middle, back.
    [(2.10, 1.21), (1.06, 1.21), (1.06, 1.89), (1.74, 1.89)],
    [(0.92, 1.21), (-0.42, 1.21), (-0.42, 1.89), (0.92, 1.89)],
    [(-0.54, 1.21), (-1.78, 1.21), (-1.78, 1.89), (-0.54, 1.89)],
    [(-1.88, 1.21), (-2.46, 1.21), (-2.42, 1.89), (-1.88, 1.89)],
]


def lines_in(k, s, *a, **o):
    s, strips = grooves(s, *a, **o)
    k.join(strips)
    return s


def body(q):
    hi = q == 2
    n = 3 if hi else 1
    parts = ([-2.3, -1.9, -1.5, -1.1, -0.4, 0.4, 0.9, 1.3, 1.7, 2.0, 2.3, 2.5], 7, 11) if hi else ([-1.6, 0.4, 1.5, 2.2], 3, [0.62, 0.95, 1.18, 1.9])
    s = hull(((-L, L), (-W, W), (Z0, Z1)), parts, (0.13, 0.11, 0.10), 3 if hi else 1, shape)
    skin, k, whole = Skin(s), Kit(), s.copy()
    s = cut(s, arches(WHEELS, (0.405, R), 0.5, 26 if hi else 10))
    if hi:
        s = lines_in(k, s, 0, [(1.35, 0.40), (1.0, 0.40), (1.0, 1.96), (1.72, 1.96), (2.13, 1.24), (2.19, 1.02), (2.12, 0.64)], deep=0.75)
        s = lines_in(k, s, 1, [(0.96, 0.40), (-0.48, 0.40), (-0.48, 1.96), (0.96, 1.96), (0.96, 0.40)], deep=0.75)
        s = lines_in(k, s, 1, [(-0.52, 1.12), (-2.15, 1.12)], deep=0.75, wide=0.035)
        s = lines_in(k, s, -1, [(-2.24, 0.76), (-2.24, 0.92), (-2.42, 0.92), (-2.42, 0.76), (-2.24, 0.76)], deep=0.75, wide=0.008)
        s = lines_in(k, s, "front", [(-0.99, 1.02), (-0.5, 0.995), (0, 0.985), (0.5, 0.995), (0.99, 1.02)], deep=2.3)
        s = lines_in(k, s, "back", [(-0.785, 0.60), (-0.785, 1.95), (0, 1.99), (0.785, 1.95), (0.785, 0.60)], deep=-2.5)
        s, g = inlay(s, prism([(-0.80, 1.10), (0.80, 1.10), (0.79, 1.16), (-0.79, 1.16)], "x", 2.2, 3), "matte", TRIM, lambda x, y, z: (x - 0.01, y, z))
        k.join(g)
    inn = lambda x, y, z: (x, y * 0.985, z)
    # Glass. The front door windows are wound down in the close version: the driver is seen through them.
    for i, w in enumerate(SIDES):
        s, g = inlay(s, prism(rounded(w, 0.07, n if hi else 0), "y", -1.5, 1.5), "glass", GLASS, inn)
        if i or not hi:
            k.join(g)
    screen = rounded([(-0.79, 1.17), (0.79, 1.17), (0.715, 1.97), (-0.715, 1.97)], 0.09, n)
    s, g = inlay(s, prism(screen, "x", 1.45, 3), "glass", GLASS, lambda x, y, z: (x - 0.014, y, z))
    g, strip = split(g, prism([(-1, 1.84), (1, 1.84), (1, 2.2), (-1, 2.2)], "x", 1, 3))
    k.join(g).join(tint(strip, "matte", 0xe3b53a))
    s, g = inlay(s, prism(rounded([(-0.74, 1.24), (0.74, 1.24), (0.69, 1.88), (-0.69, 1.88)], 0.08, n), "x", -3, -2.2), "glass", GLASS, lambda x, y, z: (x + 0.012, y, z))
    k.join(g)
    # Lamps: at the front a wide lamp with the indicator at its corner, at the back tall ones.
    for sgn, ind in ((1, "indicatorleft"), (-1, "indicatorright")):
        m = lambda pts: [(y * sgn, z) for y, z in pts]
        s, g = inlay(s, prism(rounded(m([(0.40, 0.71), (0.99, 0.72), (0.99, 0.98), (0.42, 0.965)]), 0.03, n - 1), "x", 2.36, 3), "headlamp", HEAD_DIM, lambda x, y, z: (x - 0.012, y * 0.992, z))
        g, side = split(g, prism(m([(0.86, 0.6), (1.2, 0.6), (1.2, 1.1), (0.84, 1.1)]), "x", 2, 3))
        k.join(g).join(tint(side, ind, AMBER))
        if hi:
            for y, r in ((0.69, 0.092), (0.505, 0.072)):
                p = skin.front(y * sgn, 0.848, -0.018)
                lens(k, p, (1, 0.12 * sgn, 0.05), r, "headlamp", HEAD, 14, 0.3, ("metal", CHROME))
        else:
            p = skin.front(0.60 * sgn, 0.85, -0.004)
            k.box(p, (0.012, 0.3, 0.16), "headlamp", HEAD, turn=(0, 0, -0.17 * sgn))
        s, g = inlay(s, prism(rounded(m([(0.80, 0.78), (1.1, 0.78), (1.1, 1.30), (0.80, 1.30)]), 0.02, n - 1), "x", -3, -2.62), "taillamp", TAIL, lambda x, y, z: (x + 0.006, y * 0.995, z))
        g, mid = split(g, prism(m([(0.6, 1.0), (1.2, 1.0), (1.2, 1.13), (0.6, 1.13)]), "x", -3, -2))
        if hi:
            g, low = split(g, prism(m([(0.6, 0.7), (1.2, 0.7), (1.2, 0.87), (0.6, 0.87)]), "x", -3, -2))
            k.join(tint(low, "matte", 0xd9d6d0))
        k.join(g).join(tint(mid, ind, AMBER))
    # Grille and bumpers.
    s, g = inlay(s, prism(rounded([(-0.36, 0.74), (0.36, 0.74), (0.38, 0.95), (-0.38, 0.95)], 0.03, n - 1), "x", 2.3, 3), "matte", BLACK, lambda x, y, z: (x - 0.03, y, z))
    k.join(g)
    if hi:
        for z in (0.785, 0.825, 0.865, 0.905):
            k.sweep([skin.front(y, z, -0.012) for y in (-0.35, -0.18, 0, 0.18, 0.35)], 0.009, "matte", 0x5d6164, sides=4)
        k.lathe([(0.055, 0), (0.055, 0.012), (0.045, 0.018), (0, 0.02)], "metal", CHROME, at=skin.front(0, 0.845, -0.01), turn=(0, math.pi / 2, 0), sides=14)
    else:
        k.box(skin.front(0, 0.85, -0.02), (0.02, 0.68, 0.03), "matte", 0x5d6164)
    for a, b, d in (([(2.2, 0.2), (2.2, 0.60), (3, 0.62), (3, 0.2)], 0.035, 1), ([(-2.24, 0.2), (-2.24, 0.56), (-3, 0.56), (-3, 0.2)], 0.06, -1)):
        s, g = inlay(s, prism(a, "y", -1.5, 1.5), "matte", TRIM)
        recolour(g, "matte", TRIM)
        k.join(bend(g, lambda x, y, z: (x + b * d, y * 1.022, z)))
        if d > 0:
            nose = Skin(g)
    if hi:
        # Air intake and fog lamps in the front bumper, a step on the back one.
        for y0, y1 in ((-0.34, 0.34),):
            k.box(nose.front(0, 0.38, -0.008), (0.03, y1 - y0, 0.07), "matte", BLACK, bevel=0.01, steps=1)
        for sgn in (1, -1):
            lens(k, nose.front(0.62 * sgn, 0.44, 0.004), (1, 0.2 * sgn, 0), 0.05, "headlamp", 0xdfe3e4, 12, 0.2, ("matte", BLACK))
            k.box((-2.72, 0.7 * sgn, 0.565), (0.13, 0.36, 0.012), "metal", 0x7a7d80)
    # The white band along the sides and round the back, with a thin line under it.
    s, band = split(s, prism([(2.20, 1.03), (1.42, 1.98), (1.15, 2.03), (-3, 2.03), (-3, 1.03)], "y", -1.5, 1.5))
    k.join(tint(band, "matte", WHITE, only="body"))
    s, line = split(s, prism([(2.0, 0.90), (2.0, 0.955), (-2.58, 0.955), (-2.58, 0.90)], "y", -1.5, 1.5))
    k.join(tint(line, "matte", WHITE, only="body"))
    k.join(s)
    return k, skin, whole


def trim(k, skin):
    """Shut lines, handles, wipers, mirrors and the roof: the close version."""
    for s in (1, -1):
        p = skin.side(1.14, 1.08, s, 0.012)
        k.box(p, (0.15, 0.03, 0.035), "matte", TRIM, bevel=0.008, steps=1)
        # Mirror on two arms.
        for z in (1.28, 1.44):
            k.sweep([skin.side(2.0, z - 0.02, s, -0.01), (2.12, 1.02 * s, z)], 0.011, "matte", BLACK, sides=5)
        k.box((2.13, 1.06 * s, 1.37), (0.07, 0.16, 0.27), "matte", BLACK, bevel=0.03, steps=2)
        k.box((2.093, 1.06 * s, 1.37), (0.01, 0.13, 0.23), "metal", 0x8fa0aa)
        k.box(skin.side(0.0, 0.64, s, 0.006), (1.95, 0.02, 0.045), "matte", TRIM, bevel=0.006, steps=1)
        k.box(skin.side(-2.17, 0.64, s, 0.004), (0.1, 0.02, 0.045), "matte", TRIM)
    k.box(skin.side(0.84, 1.08, 1, 0.012), (0.15, 0.03, 0.035), "matte", TRIM, bevel=0.008, steps=1)
    k.box(skin.back(0, 0.95, 0.02), (0.05, 0.62, 0.05), "matte", TRIM, bevel=0.01, steps=1)
    k.box(skin.back(0, 1.955, 0.015), (0.04, 0.34, 0.03), "taillamp", TAIL)
    # Wipers.
    for y in (-0.42, 0.36):
        wiper(k, skin, (y, 1.13), (y + 0.10, 1.40), (0.10, 0.21))
    # Roof: pressed ribs, a hatch and an aerial.
    for y in (-0.56, -0.28, 0.0, 0.28, 0.56):
        for x0, x1 in ((-2.2, 0.98),) if abs(y) > 0.3 else ((-2.2, -0.9), (-0.1, 0.98)):
            m = 6
            for i in range(m):
                a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m
                pa, pb = skin.top(a, y), skin.top(b, y)
                e0, e1 = (0 if i == 0 else 0.012), (0 if i == m - 1 else 0.012)
                l0, l1, r0, r1 = [Vector((p.x, y + o, p.z + h)) for o, h, p in ((0.045, 0.001, pa), (0.045, 0.001, pb), (-0.045, 0.001, pa), (-0.045, 0.001, pb))]
                t0, t1 = Vector((pa.x, y, pa.z + e0)), Vector((pb.x, y, pb.z + e1))
                k.face([l0, t0, t1, l1], "body", 0xffffff).face([t0, r0, r1, t1], "body", 0xffffff)
    k.box(skin.top(-0.5, 0, 0.02), (0.62, 0.6, 0.05), "body", 0xe4e4e4, bevel=0.02)
    k.box(skin.top(-0.5, 0, 0.05), (0.5, 0.48, 0.02), "body", 0xf4f4f4, bevel=0.01)
    k.sweep([skin.top(1.15, -0.55), skin.top(1.15, -0.55) + Vector((-0.12, -0.02, 0.3)), skin.top(1.15, -0.55) + Vector((-0.30, -0.03, 0.55))], [0.008, 0.005, 0.003], "matte", BLACK, sides=4)


def cabin(k, skin):
    """What is seen through the open front windows."""
    for y in (-0.42, 0.42):
        seat(k, (1.18, y, 1.02), 0x3b4a63)
    steering(k, (1.62, -0.42, 1.24), tilt=-0.9)
    driver(k, (1.24, -0.42, 1.03), 0xd8d2c4, wheel_at=(1.62, -0.42, 1.24))
    k.box((1.75, 0, 1.2), (0.2, 1.5, 0.1), "matte", 0x2f3236, bevel=0.03, steps=1)
    riders(k, skin, [(0.60, 1, 1.25, 0xc8553a), (0.02, 1, 1.28, 0xe6dcc0), (-0.95, 1, 1.25, 0x7a9a52), (-1.42, 1, 1.27, 0xd9a13a), (0.55, -1, 1.27, 0x3f78a8), (-0.10, -1, 1.25, 0xf0f0ea), (-1.10, -1, 1.26, 0x8a4a7a), (-1.50, -1, 1.24, 0xe6dcc0)], inset=0.985)


def build(q):
    main, skin, whole = body(q)
    if q == 1:
        main = lighten(finish(main, 0.45), 880)
    wheels(main, WHEELS, wheel(R, 0.10, q, "steel", 0.62, 0xc9ccce, dish=0.3), 0.845, R)
    finish(main, 0.45).occlude(0.6, reach=0.9)
    k = Kit()  # Small parts are shaded by themselves, or they would leave smears on the large panels.
    if q == 2:
        cabin(k, skin)
        trim(k, skin)
    else:
        for s in (1, -1):
            k.box((2.13, 1.05 * s, 1.36), (0.07, 0.2, 0.27), "matte", BLACK)
        k.box(skin.top(-0.5, 0, 0.02), (0.62, 0.6, 0.07), "body", 0xe4e4e4)
    plate(k, skin.front(0, 0.52, 0.04), False, q)
    plate(k, skin.back(0, 0.72, 0.015), True, q)
    return grime(main.join(finish(k).occlude(0.5, reach=0.3)))


def far():
    """60 to 90 triangles."""
    h = Shell(lambda x, z: SIDE(z) * (1 - 0.05 * smooth(1.7, 2.75, x)), 0.45)
    P = [(2.68, 0.29, 0.17), (2.74, 1.05, 0.17), (2.02, 1.95), (1.60, 2.22), (-2.58, 2.20), (-2.73, 1.03), (-2.68, 0.29)]
    h.across(*P[:2]).across(P[1], P[2], mat="glass", col=GLASS).across(*P[2:5]).across(P[4], P[5], mat="matte", col=WHITE).across(*P[5:])
    h.side([P[0], P[1], P[5], P[6]]).side(P[1:6], "matte", WHITE)
    h.side([(2.10, 1.21), (-2.46, 1.21), (-2.42, 1.89), (1.70, 1.89)], "glass", GLASS, 0.014)
    h.side([(2.45, 0.86), (-2.71, 0.86), (-2.71, 0.95), (2.45, 0.95)], "matte", WHITE, 0.014)
    h.end([-2.72, -2.72, -2.636, -2.636], [(-0.74, 1.24), (0.74, 1.24), (0.69, 1.88), (-0.69, 1.88)], "glass", GLASS)
    h.end(2.752, [(-0.38, 0.74), (0.38, 0.74), (0.38, 0.95), (-0.38, 0.95)], "matte", BLACK)
    h.lamps(2.74, (0.42, 0.90, 0.71, 0.97), (0.72, 0.90, 0.71, 0.97), -2.73, (0.72, 0.93, 0.78, 1.30), (0.72, 0.93, 0.93, 1.18), 0.17)
    h.lid(-0.83, -0.17, 0.62, 2.22, 2.30, "body", 0xe4e4e4)
    h.tyres(WHEELS, W, R, 0x7f8386)
    return h.done(0.9)


if __name__ == "__main__":
    save("vehicles", "minibus", close=build(2), near=build(1), far=far(), smooth=40)
