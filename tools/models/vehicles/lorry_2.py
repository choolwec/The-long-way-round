"""Older lorry with drop sides, carrying sacks under a roped canvas. A variant of the lorry."""
from lorry import *

CANVAS = 0x5f6a50
ROPE = 0xc9b98c


class OldCab(Cab):
    """Upright and rounder, with a wide bright grille and round lamps in a painted bumper."""
    deep, z1 = 1.95, 2.72
    front = curve((0.56, -0.04), (0.9, 0.0), (1.5, 0.0), (1.7, -0.02), (2.4, -0.17), (2.58, -0.26), (2.72, -0.48))
    side = curve((0.56, 1.15), (0.9, 1.20), (1.55, 1.22), (2.4, 1.12), (2.72, 1.02))
    r = (0.16, 0.18, 0.17)
    axle = 4.6 - 5.75
    corner = 0.24
    glass_low, glass_high = 1.66, 2.40
    grille = [(-0.78, 1.14), (0.78, 1.14), (0.78, 1.50), (-0.78, 1.50)]
    visor = False
    shirt = 0xc8b48a

    def more(self, k, q):
        super().more(k, q)
        if q == 2:
            # A roof rack with a spare tyre on it,.
            for s in (1, -1):
                k.sweep([(-1.75, 0.8 * s, 2.72), (-1.75, 0.8 * s, 2.92), (-0.75, 0.8 * s, 2.92), (-0.75, 0.8 * s, 2.72)], 0.018, "matte", BLACK, sides=5)
            for x in (-1.75, -1.42, -1.08, -0.75):
                k.tube((x, -0.8, 2.92), (x, 0.8, 2.92), 0.016, "matte", BLACK, sides=5)
        t = wheel(0.46, 0.13, 1, hide=9, **TRUCK_WHEEL)
        k.join(t, at=(-1.25, -0.15, 3.06 if q == 2 else 2.92), turn=(math.pi / 2, 0, 0))
        if q != 2:
            k.box((-1.25, -0.15, 2.76), (0.6, 0.6, 0.1), "matte", BLACK)


X0, X1, ZF = -5.60, 3.55, 1.20


def bump(x, y):
    return noise.noise(Vector((x * 1.1, y * 1.3, 3.0))) * 0.10 + noise.noise(Vector((x * 2.7, y * 2.9, 9.0))) * 0.04


def flatbed(k, small, q):
    hi = q == 2
    b = 0.015 if hi else 0
    ln = X1 - X0
    k.box(((X0 + X1) / 2, 0, ZF - 0.07), (ln, 2.46, 0.14), "matte", 0x4c4843)
    n = 5 if hi else 1
    for s in (1, -1):
        for i in range(n):  # Side boards with posts between them.
            a, c = X0 + ln * i / n, X0 + ln * (i + 1) / n
            k.box(((a + c) / 2, 1.215 * s, ZF + 0.29), (c - a - 0.09, 0.05, 0.56), "body", 0xf4f4f4, bevel=b, steps=1)
            if hi:
                for z in (0.16, 0.42):
                    small.box(((a + c) / 2, 1.246 * s, ZF + z), (c - a - 0.16, 0.016, 0.055), "body", 0xe2e2e2)
                for t in (0.25, 0.75):
                    small.box((a + (c - a) * t, 1.25 * s, ZF + 0.02), (0.06, 0.03, 0.14), "matte", BLACK)
        for i in range(6):
            x = min(X1 - 0.04, max(X0 + 0.04, X0 + ln * i / 5))
            if hi:
                small.box((x, 1.215 * s, ZF + 0.30), (0.08, 0.075, 0.66), "matte", 0x35383a)
            else:
                p = [(x - 0.04, 1.25 * s, ZF - 0.03), (x + 0.04, 1.25 * s, ZF - 0.03), (x + 0.04, 1.25 * s, ZF + 0.6), (x - 0.04, 1.25 * s, ZF + 0.6)]
                small.face(p if s < 0 else p[::-1], "matte", 0x35383a)
    k.box((X0 + 0.03, 0, ZF + 0.29), (0.05, 2.38, 0.56), "body", 0xf4f4f4, bevel=b, steps=1)
    # Headboard: posts and slats.
    for y in (-1.15, -0.4, 0.4, 1.15) if hi else (-1.15, 1.15):
        small.box((X1 - 0.03, y, ZF + 0.85), (0.07, 0.07, 1.7), "matte", 0x35383a)
    for i in range(6 if hi else 2):
        z = ZF + 0.18 + 0.29 * i if hi else ZF + 0.45 + 0.8 * i
        k.box((X1 - 0.02, 0, z), (0.05, 2.36, 0.20 if hi else 0.72), "body" if hi else "body", 0xececec, bevel=b, steps=1)

    # The load: a canvas over sacks, uneven on top and tied down.
    def lump(x, y, z):
        v, t = y / 1.12, z / 1.55
        z = z + (bump(x, y) - 0.22 * v**4 - 0.10 * smooth(1.6, 3.3, abs(x + 0.2)) * 1.5) * t
        return x, y * (1 - 0.05 * t) + 0.03 * math.sin(x * 5.2) * (1 if y > 0 else -1) * (abs(v) > 0.8), z
    grid = (11, 4, 2) if hi else (5, 3, 1)
    c = hull(((-3.55, 3.3), (-1.12, 1.12), (0.1, 1.55)), grid, (0.30, 0.28, 0.28), 2 if hi else 1, lump, "matte", CANVAS)
    c.paint(lambda p, nr, col, m: shade(col, 1 + 0.9 * bump(p.x * 1.7, p.y * 1.7 + p.z)))
    finish(c, 0.4)
    skin = Skin(c)
    k.join(c, at=(0.05, 0, ZF))
    if hi:
        for i in range(5):
            x = -2.9 + 1.42 * i
            path = [skin.side(x, z, -1, 0.012) for z in (0.45, 0.9, 1.15)] + [skin.top(x, y, 0.012) for y in (-0.75, -0.35, 0, 0.35, 0.75)] + [skin.side(x, z, 1, 0.012) for z in (1.15, 0.9, 0.45)]
            small.join(Kit().sweep(path, 0.014, "matte", ROPE, sides=3), at=(0.05, 0, ZF))
    else:
        for i in range(2):
            x = -1.7 + 3.2 * i
            small.box((x, 0, ZF + skin.top(x, 0).z), (0.03, 1.5, 0.03), "matte", ROPE)
    # Sacks that the canvas does not cover.
    tones = (0xe0d8c0, 0xd2c6a4, 0xe6e0d0, 0xcabd98)
    i = 0
    for z in range(4):
        for y in (-0.76, 0.0, 0.76):
            for x in (-5.15, -4.45, -3.75) if hi else (-4.45,):
                if z == 3 and x < -4.8:
                    continue
                i += 1
                at = (x + 0.05 * math.sin(i * 2.1), y + 0.03 * math.sin(i * 3.7), ZF + 0.02 + z * 0.24)
                if hi:
                    if z < 2 and x > -5 or z < 1 or z == 2 and x > -5 and y == 0:
                        continue
                    s = hull(((-0.33, 0.33), (-0.36, 0.36), (0, 0.25)), (1, 1, 1), (0.11, 0.10, 0.10), 1, lambda x, y, z: (x, y * (1 - 0.18 * (abs(x) / 0.33) ** 3), z), "matte", tones[i % 4])
                    k.join(s, at=at, turn=(0, 0, 0.08 * math.sin(i * 5.3)))
                elif z in (2, 3):
                    ln2 = 2.0 if z < 3 else 1.3
                    k.box((-3.55 - ln2 / 2, at[1], at[2] + 0.06), (ln2, 0.70, 0.36), "matte", tones[i % 4], top=(0.96, 0.8))


def far2():
    """At most 110 triangles."""
    h = Shell(lambda x, z: 1.24)
    P = [(X1, ZF - 0.12), (X1, ZF + 0.58), (X0, ZF + 0.58), (X0, ZF - 0.12)]
    h.side(P, "body", 0xf0f0f0).across(*P[2:], mat="body", col=0xf0f0f0)
    h.across((X1, ZF - 0.1), (X1, ZF + 1.68), mat="body", col=0xe6e6e6).across((X1 - 0.02, ZF + 1.68), (X1 - 0.02, ZF + 1.2), mat="body", col=0xe6e6e6)
    # The canvas, rounded over the load, and the sacks behind it.
    h.lid(-3.5, 3.66, 2.26, ZF + 0.3, ZF + 1.42, "matte", CANVAS, top=(0.97, 0.66), open=((1, 0),))
    h.lid(-5.5, -3.5, 2.2, ZF + 0.3, ZF + 0.98, "matte", 0xd8ceb0, top=(0.9, 0.86), open=((1, 0),))
    h.lid(L - 1.72, L - 0.78, 0.92, 2.70, 3.0, "matte", 0x2d2c2b, open=((-1, 0),))
    far_under(h, AXLES, ZF - 0.12)
    return finish(far_cab(OldCab(), h.k, L)).occlude(0.4, reach=1.0)


if __name__ == "__main__":
    save("vehicles", "lorry_2", close=build(2, OldCab, flatbed), near=build(1, OldCab, flatbed), far=far2(), smooth=50)
