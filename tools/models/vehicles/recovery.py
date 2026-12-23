"""Recovery truck with a crane arm, winch and lockers, and an amber light bar. Replaces the built-in recovery truck."""
from trucks import *

L, HALF, R = 3.6, 1.10, 0.42
AXLES = (-2.2, 2.5)
SIZE = 0.92
WHITE, RED, STEELY = 0xece9e0, 0xc23a28, 0x7d8286


class RecoveryCab(Cab):
    axle, tyre, arch = (2.5 - 3.6) / SIZE, R / SIZE, 0.53 / SIZE + 0.01
    z0, z1 = 0.50, 2.62
    front = curve((0.50, -0.06), (0.8, 0.0), (1.35, -0.01), (1.5, -0.04), (2.28, -0.27), (2.45, -0.38), (2.62, -0.62))
    side = curve((0.50, 1.17), (0.8, 1.21), (1.4, 1.22), (2.3, 1.13), (2.62, 1.08))
    glass_low, glass_high = 1.48, 2.30
    grille = [(-0.62, 1.12), (0.62, 1.12), (0.58, 1.38), (-0.58, 1.38)]
    lamp_z = (0.78, 1.00)
    visor = False
    shirt = 0xe07a24

    def more(self, k, q):
        super().more(k, q)
        # The light bar on the roof.
        if q == 2:
            k.box((-0.98, 0, 2.70), (0.30, 1.50, 0.05), "matte", BLACK, bevel=0.015, steps=1)
            for s in (1, -1):
                k.join(hull(((-0.14, 0.14), (-0.27, 0.27), (0, 0.15)), (2, 3, 1), 0.05, 2, lambda x, y, z: (x, y, z), "siren", 0xf09a18), at=(-0.98, 0.47 * s, 2.725))
                k.box((-0.98, 0.70 * s, 2.66), (0.06, 0.06, 0.12), "matte", BLACK)
            k.box((-0.98, 0, 2.77), (0.24, 0.36, 0.10), "matte", 0xd8d8d4, bevel=0.02, steps=1)
        else:
            for s in (1, -1):
                k.box((-0.98, 0.45 * s, 2.77), (0.28, 0.58, 0.16), "siren", 0xf09a18)
            k.box((-0.98, 0, 2.76), (0.26, 0.32, 0.12), "matte", 0xd8d8d4)


def build(q):
    hi = q == 2
    b = 0.02 if hi else 0
    panels, bits = place(RecoveryCab(), q, (L, 0, 0), SIZE)
    k, small = Kit(), Kit()
    frame(k, -3.45, 2.2, 0.74, q, 0.40)
    # Lockers along both sides, the back wheel under an arch.
    x0, x1, z0, z1 = -3.40, 1.52, 0.62, 1.32
    side = Kit().box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 2 * HALF, z1 - z0), "body", 0xffffff, bevel=0.03 if hi else 0, steps=2)
    side = cut(side, Kit().box(((x0 + x1) / 2 - 0.1, 0, z1 + 0.3), (x1 - x0 - 0.5, 1.30, 0.9), "metal", STEELY))
    side = cut(side, arches(AXLES[:1], (0.53, R + 0.01), 0.55, 18 if hi else 9))
    skin = Skin(side)
    if hi:
        for s in (1, -1):
            for a, c in ((-1.50, -0.55), (-0.50, 0.45), (0.50, 1.42)):
                side, g = grooves(side, s, [(a, 0.72), (c, 0.72), (c, 1.22), (a, 1.22), (a, 0.72)], deep=1.0)
                k.join(g)
                small.box(((a + c) / 2, 1.112 * s, 1.14), (0.16, 0.03, 0.05), "metal", CHROME, bevel=0.008, steps=1)
    # A red and white band along the lockers.
    side, band = split(side, prism([(-3.6, 0.90), (1.7, 0.90), (1.7, 1.02), (-3.6, 1.02)], "y", -2, 2))
    parts = 11 if hi else 1
    for i in range(parts - 1):
        x = x0 + (x1 - x0) * (i + 1) / parts
        band, piece = split(band, prism([(-4, 0), (x, 0), (x + 0.10, 2), (-4, 2)], "y", -2, 2))
        k.join(tint(piece, "matte", RED if i % 2 else WHITE, only="body"))
    k.join(tint(band, "matte", WHITE, only="body")).join(side)
    # Chequer plate on the locker tops.
    for s in (1, -1):
        small.box(((x0 + x1) / 2 - 0.1, 0.87 * s, z1 + 0.012), (x1 - x0 - 0.56, 0.38, 0.02), "metal", 0x9a9fa3)
    # Mast, arm and winch.
    Y = 0xffffff
    k.box((0.72, 0, 1.45), (0.56, 0.66, 1.10), "matte", 0x3a3d40, bevel=b, steps=1)
    for s in (1, -1):
        small.tube((0.72, 0.40 * s, 1.35), (0.72, 0.22 * s, 1.35), 0.22, "metal", STEELY, sides=14 if hi else 6)
        if hi:
            k.sweep([(-1.75, 0.30 * s, 1.0), (0.45, 0.24 * s, 1.95)], 0.045, "metal", 0xb8bcc0, sides=8)
            k.sweep([(-1.75, 0.30 * s, 1.0), (-0.75, 0.27 * s, 1.43)], 0.07, "matte", 0x3a3d40, sides=8)
    a, c = Vector((0.85, 0, 1.98)), Vector((-3.05, 0, 2.62))
    turn = (0, math.atan2(c.z - a.z, a.x - c.x), 0)
    ln = (c - a).length
    k.box(a.lerp(c, 0.36), (ln * 0.72, 0.30, 0.30), "body", Y, turn=turn, bevel=b, steps=1)
    k.box(a.lerp(c, 0.80), (ln * 0.40, 0.21, 0.21), "body", 0xdedede, turn=turn, bevel=b, steps=1)
    k.box(a.lerp(c, 0.995), (0.16, 0.26, 0.28), "matte", 0x3a3d40, turn=turn, bevel=b, steps=1)
    if hi:
        for i in range(5):
            for s in (1, -1):
                p = a.lerp(c, 0.10 + 0.13 * i)
                small.box((p.x, 0.153 * s, p.z), (0.22, 0.012, 0.17), "matte", BLACK, turn=(0, turn[1] + 0.5, 0))
        for s in (1, -1):
            small.lathe([(0.11, -0.03), (0.09, -0.012), (0.09, 0.012), (0.11, 0.03)], "metal", STEELY, at=(-3.10, 0.07 * s, 2.60), turn=(math.pi / 2, 0, 0), sides=14)
            small.sweep([(-3.20, 0.07 * s, 2.58), (-3.22, 0.07 * s, 1.95)], 0.012, "matte", BLACK, sides=5)
            small.box((-3.22, 0.07 * s, 1.88), (0.07, 0.05, 0.14), "matte", RED, bevel=0.012, steps=1)
            small.sweep([(-3.22, 0.07 * s, 1.80), (-3.22, 0.07 * s, 1.72), (-3.16, 0.07 * s, 1.67), (-3.10, 0.07 * s, 1.71)], 0.014, "metal", STEELY, sides=6)
    else:
        small.box((-3.22, 0, 2.2), (0.05, 0.16, 0.9), "matte", BLACK)
        small.box((-3.22, 0, 1.74), (0.09, 0.2, 0.18), "matte", RED)
    # The lift at the back, folded up, with its cross bar and forks.
    k.box((-3.42, 0, 0.95), (0.12, 0.30, 0.80), "matte", 0x3a3d40, bevel=b, steps=1)
    k.box((-3.52, 0, 0.62), (0.13, 1.75, 0.14), "body", 0xf0f0f0, bevel=b, steps=1)
    for s in (1, -1):
        k.box((-3.50, 0.72 * s, 0.80), (0.10, 0.12, 0.34), "matte", 0x3a3d40, bevel=b, steps=1)
        if hi:
            small.box((-3.0, 0.83 * s, 0.38), (0.02, 0.44, 0.36), "matte", BLACK)
            # Work lamps on a hoop behind the cab, and dollies on the deck.
            small.box((1.28, 0.72 * s, 2.52), (0.10, 0.18, 0.13), "matte", BLACK, bevel=0.015, steps=1)
            small.box((1.222, 0.72 * s, 2.52), (0.02, 0.14, 0.09), "lamp", 0xfff0cc)
            t = wheel(0.19, 0.06, 1, "steel", 0.55, 0xb0b4b7, hide=9)
            for x in (-0.55, -1.05):
                small.join(t, at=(x, 0.45 * s, 1.08), size=(1, s, 1))
    if hi:
        small.sweep([(1.30, 0.98, 1.30), (1.30, 0.98, 2.42), (1.30, 0.90, 2.50), (1.30, -0.90, 2.50), (1.30, -0.98, 2.42), (1.30, -0.98, 1.30)], 0.03, "matte", BLACK, sides=7)
        for i in range(4):  # Cones in a stack.
            small.lathe([(0.16, 0.0), (0.03, 0.44)], "matte", 0xe8641c, at=(-2.62, 0.30, 0.90 + 0.09 * i), sides=10)
        small.box((-2.62, 0.30, 0.89), (0.38, 0.38, 0.04), "matte", BLACK)
        small.sweep([(-2.0 + 0.20 * math.cos(t), -0.28 + 0.20 * math.sin(t), 0.90 + 0.01 * t) for t in [i * 0.7 for i in range(22)]], 0.02, "matte", 0xd8a02a, sides=4)
    else:
        for s in (1, -1):
            small.box((1.30, 0.96 * s, 1.90), (0.06, 0.06, 1.2), "matte", BLACK)
        small.box((1.30, 0, 2.50), (0.06, 1.95, 0.06), "matte", BLACK)
        small.box((-2.62, 0.30, 1.05), (0.3, 0.3, 0.5), "matte", 0xe8641c, top=(0.2, 0.2))
    k.box((-3.32, 0, 0.66), (0.10, 2.0, 0.12), "matte", FRAME)
    back_lamps(small, -3.44, 0.78, 1.16, q)
    plate(small, (-3.425, -0.42, 0.80), True, q)
    drum(k, (0.75, -0.72, 0.56), (1.42, -0.72, 0.56), 0.20, q)
    k.join(panels)
    wheels(k, AXLES[1:], wheel(R, 0.13, q, **TRUCK_WHEEL), 0.95, R)
    wheels(k, AXLES[:1], wheel(R, 0.23 if q else 0.18, q, **{**DUAL, "dish": -0.7}), 0.84, R)
    finish(k, 0.46).occlude(0.6, reach=0.9)
    return grime(k.join(finish(small.join(bits)).occlude(0.5, reach=0.3)), high=0.95, low=0.25, amount=0.9)


def far():
    """At most 110 triangles."""
    h = Shell(lambda x, z: HALF)
    P = [(1.52, 0.60), (1.52, 1.32), (-3.42, 1.32), (-3.42, 0.60)]
    h.side(P).across(*P[1:])
    h.side([(1.52, 0.88), (1.52, 1.04), (-3.40, 1.04), (-3.40, 0.88)], "matte", 0xdca898, 0.015)
    h.k.face([(-3.2, -0.66, 1.335), (1.4, -0.66, 1.335), (1.4, 0.66, 1.335), (-3.2, 0.66, 1.335)], "metal", 0x5d6164)
    h.lid(0.46, 0.98, 0.66, 1.33, 2.02, "matte", 0x3a3d40)
    # The arm, rising to the back, with its hook.
    arm = [[(x, y, z) for y, z in ((0.15, z0 - 0.15), (0.15, z0 + 0.15), (-0.15, z0 + 0.15), (-0.15, z0 - 0.15))] for x, z0 in ((0.9, 1.98), (-3.1, 2.62))]
    for i in range(3):
        h.k.face([arm[1][i], arm[1][i + 1], arm[0][i + 1], arm[0][i]], "body", 0xf4f4f4)
    h.end(-3.1, [p[1:] for p in arm[1]], "matte", 0x3a3d40)
    h.width = lambda x, z: 0.05
    h.side([(-3.18, 1.68), (-3.18, 2.5), (-3.28, 2.5), (-3.28, 1.68)], "matte", 0x8a2f24)
    h.end(-3.45, [(-0.88, 0.52), (0.88, 0.52), (0.88, 0.72), (-0.88, 0.72)], "body", 0xf0f0f0)
    h.lamps(None, None, None, -3.43, (0.50, 1.06, 1.05, 1.28), (0.75, 1.06, 1.05, 1.28))
    far_cab(RecoveryCab(), h.k, L, SIZE)
    h.lid(L - 1.04, L - 0.76, 1.35, 2.42, 2.63, "siren", 0xf09a18)
    h.tyres(AXLES, HALF - 0.01, R, 0x7f8386)
    return finish(h.k).occlude(0.4, reach=0.9)


if __name__ == "__main__":
    save("vehicles", "recovery", close=build(2), near=build(1), far=far(), smooth=40)
