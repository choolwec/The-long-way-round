"""Three-axle lorry with a closed box body. Replaces the built-in lorry."""
from trucks import *

L, HALF = 5.75, 1.25
R = 0.50
AXLES = (-4.35, -3.15, 4.6)
BOX = (-5.62, 3.52, 1.12, 3.58)  # from, to, floor, roof
SKIN, EDGE = 0xdedbd0, 0x8b9095


class LorryCab(Cab):
    axle = 4.6 - 5.75


def box_body(k, small, q):
    x0, x1, z0, z1 = BOX
    hi = q == 2
    mid, ln, h = (x0 + x1) / 2, x1 - x0, z1 - z0
    if hi:
        # Pressed ribs along the sides, made as one folded sheet.
        n = 26
        for s in (1, -1):
            row = []
            for i in range(n):
                a, st = x0 + 0.06 + (ln - 0.12) * i / n, (ln - 0.12) / n
                row += [(a, 0.0), (a + st * 0.62, 0.0), (a + st * 0.70, 0.022), (a + st * 0.92, 0.022)]
            row.append((x1 - 0.06, 0.0))
            y = HALF - 0.035
            stripe = [(z0 + 0.10, SKIN), (1.72, SKIN), (2.50, SKIN), (z1 - 0.1, SKIN)]
            for (za, c), (zb, _) in zip(stripe, stripe[1:]):
                mat, col = ("body", 0xffffff) if za == 1.72 else ("matte", c)
                rings = [[(x, (y + d) * s, z) for x, d in row] for z in (za, zb)]
                k.loft(rings if s < 0 else rings[::-1], mat, col, closed=False)
    else:
        for s in (1, -1):
            y = HALF - 0.02
            for za, zb, mat, col in ((z0, 1.72, "matte", SKIN), (1.72, 2.50, "body", 0xf4f4f4), (2.50, z1, "matte", SKIN)):
                xs = [x0, x0 + ln / 3, x1 - ln / 3, x1]
                for a, b in zip(xs, xs[1:]):
                    p = [(a, y * s, za), (b, y * s, za), (b, y * s, zb), (a, y * s, zb)]
                    k.face(p if s < 0 else p[::-1], mat, col)
    # Roof, front wall, floor edge.
    m = 5 if hi else 2
    for i in range(m):
        a, b = x0 + ln * i / m, x0 + ln * (i + 1) / m
        k.face([(a, -HALF + 0.04, z1), (b, -HALF + 0.04, z1), (b, 0, z1 + 0.03), (a, 0, z1 + 0.03)], "matte", 0xd2d0c8)
        k.face([(a, 0, z1 + 0.03), (b, 0, z1 + 0.03), (b, HALF - 0.04, z1), (a, HALF - 0.04, z1)], "matte", 0xd2d0c8)
        if hi and i:
            k.box((a, 0, z1 + 0.02), (0.05, 2 * HALF - 0.1, 0.03), "metal", EDGE)
    k.face([(x1, -HALF + 0.02, z0), (x1, HALF - 0.02, z0), (x1, HALF - 0.02, z1), (x1, -HALF + 0.02, z1)], "matte", SKIN)
    # Edges and corner posts.
    b = 0.02 if hi else 0.0
    for s in (1, -1):
        for z, t in ((z0 + 0.02, 0.17), (z1 - 0.01, 0.10)):
            small.box((mid, (HALF - 0.02) * s, z), (ln + 0.02, 0.06, t), "metal", EDGE, bevel=b, steps=1)
        for x in (x0 + 0.03, x1 - 0.03):
            small.box((x, (HALF - 0.03) * s, (z0 + z1) / 2), (0.10, 0.08, h), "metal", EDGE, bevel=b, steps=1)
    small.box((x1 - 0.02, 0, z1 - 0.01), (0.07, 2 * HALF - 0.06, 0.10), "metal", EDGE, bevel=b, steps=1)
    # Back doors.
    k.box((x0 + 0.01, 0, (z0 + z1) / 2), (0.04, 2 * HALF - 0.08, h), "matte", shade(SKIN, 0.96))
    if hi:
        k.box((x0 - 0.012, 0, (z0 + z1) / 2), (0.012, 0.02, h - 0.1), "matte", BLACK)
        for s in (1, -1):
            for y in (0.28, 0.92):
                small.tube((x0 - 0.045, y * s, z0 + 0.08), (x0 - 0.045, y * s, z1 - 0.08), 0.017, "metal", 0xb0b4b7, sides=6)
                for z in (z0 + 0.14, z0 + 0.9, z1 - 0.7, z1 - 0.14):
                    small.box((x0 - 0.035, y * s, z), (0.04, 0.09, 0.06), "metal", 0x8d9194)
                small.box((x0 - 0.06, (y - 0.12) * s, z0 + 0.78), (0.03, 0.28, 0.035), "metal", 0x707477)
            for z in (z0 + 0.3, z0 + 0.95, z0 + 1.6, z1 - 0.25):
                small.box((x0 - 0.02, (HALF - 0.05) * s, z), (0.05, 0.12, 0.07), "metal", 0x707477)
            small.box((x0 - 0.02, 0.62 * s, z0 + 0.42), (0.012, 0.62, 0.10), "matte", 0xd23a2a)
            small.box((x0 - 0.026, 0.62 * s, z0 + 0.42), (0.012, 0.18, 0.10), "matte", 0xe9e7df)
        # Side marker lamps and a cooler on the front wall.
        for s in (1, -1):
            for x in (-5.2, -2.2, 0.6, 3.2):
                small.box((x, (HALF + 0.018) * s, z0 + 0.02), (0.10, 0.02, 0.05), "taillamp" if x < -5 else "matte", TAIL if x < -5 else AMBER)
            small.box((x0 - 0.02, 1.0 * s, z1 - 0.02), (0.03, 0.14, 0.05), "taillamp", TAIL)
    c = hull(((-0.20, 0.20), (-0.80, 0.80), (0, 0.72)), (1, 2, 1), 0.08, 2 if hi else 1, lambda x, y, z: (x + (0.10 if x > 0 else 0) * (1 - z / 0.72), y, z), "matte", 0xe4e3dc)
    k.join(c, at=(x1 + 0.18, 0, 2.90))
    if hi:
        for i in range(5):
            small.box((x1 + 0.40 - 0.01 * i, 0, 3.02 + 0.09 * i), (0.03, 1.1, 0.03), "matte", 0x4c5052)


def under(k, small, q):
    hi = q == 2
    frame(k, -5.6, 4.0, 0.88, q)
    for x in AXLES[:2]:
        mudguard(k, x, 1.0, 0.56, 0.27, q, R)
        if hi:
            k.tube((x, -0.9, R), (x, 0.9, R), 0.09, "matte", FRAME, sides=8)
            k.lathe([(0, -0.2), (0.2, -0.1), (0.2, 0.1), (0, 0.2)], "matte", FRAME, at=(x, 0, R), sides=8)
    drum(k, (0.6, -0.92, 0.70), (2.0, -0.92, 0.70), 0.30, q, 0xb4b8bb)
    if hi:
        small.box((1.1, 0.92, 0.72), (0.62, 0.5, 0.46), "matte", 0x3a3d40, bevel=0.03, steps=1)
        for x in (1.75, 2.15):
            small.tube((x - 0.0, 0.92, 0.52), (x, 0.92, 0.95), 0.14, "matte", 0x4a4e50, sides=10)
        # Side guards.
        for s in (1, -1):
            for z in (0.56, 0.80):
                small.box((-1.0 if s < 0 else -0.95, 1.17 * s, z), (2.7, 0.03, 0.10), "metal", 0xa4a8ab)
            for x in (-2.1, -1.0, 0.1):
                small.box((x, 1.13 * s, 0.76), (0.05, 0.04, 0.5), "matte", FRAME)
            small.box((-5.06, 0.98 * s, 0.42), (0.02, 0.5, 0.45), "matte", BLACK)
        k.tube((3.40, 0.55, 0.95), (3.40, 0.55, 2.98), 0.07, "metal", 0x85898c, sides=10)
        k.tube((3.40, 0.55, 1.4), (3.40, 0.55, 2.4), 0.11, "metal", 0x9a9ea1, sides=12)
    k.box((-5.62, 0, 0.62), (0.08, 2.30, 0.13), "matte", 0x4a4e50)
    for s in (1, -1):
        if hi:
            k.box((-5.5, 0.5 * s, 0.80), (0.1, 0.1, 0.3), "matte", FRAME)
    back_lamps(small, -5.66 if hi else -5.665, 0.86, 0.88, q)
    plate(small, (-5.68, 0, 0.88), True, q)


def truck_wheels(k, q, axles=AXLES, r=R, y=1.0):
    front = wheel(r, 0.15, q, **TRUCK_WHEEL)
    back = wheel(r, 0.28 if q else 0.2, q, **{**DUAL, "dish": -0.75})
    wheels(k, axles[-1:], front, y + 0.03, r)
    wheels(k, axles[:-1], back, y - 0.09 if q else y, r)


def build(q, cab=LorryCab, load=box_body, under=under):
    panels, bits = place(cab(), q, (L, 0, 0))
    k, small = Kit(), Kit()
    load(k, small, q)
    under(k, small, q)
    k.join(panels)
    truck_wheels(k, q)
    finish(k, 0.5).occlude(0.6, reach=1.1)
    return grime(k.join(finish(small.join(bits)).occlude(0.5, reach=0.3)), high=1.15, low=0.3, amount=0.95)


def far_under(h, wheels=AXLES, high=1.14):
    """The far version from the floor down: frame, back lamps and wheels."""
    h.width = lambda x, z: 0.96
    h.side([(3.6, 0.55), (3.6, high), (-5.6, high), (-5.6, 0.55)], "matte", FRAME)
    h.end(-5.655, [(-1.15, 0.55), (1.15, 0.55), (1.15, high), (-1.15, high)], "matte", FRAME)
    h.lamps(None, None, None, -5.655, (0.56, 1.14, 0.76, 1.0), (0.80, 1.14, 0.76, 1.0))
    h.tyres(wheels, HALF - 0.09, R, 0x7f8386)


def far():
    """At most 110 triangles."""
    x0, x1, z0, z1 = BOX
    h = Shell(lambda x, z: HALF)
    P = [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    h.across(*P, mat="matte", col=SKIN).side(P, "matte", SKIN)
    h.side([(x1 - 0.08, 1.72), (x1 - 0.08, 2.5), (x0 + 0.08, 2.5), (x0 + 0.08, 1.72)], "body", 0xf4f4f4, 0.015)
    h.side([(x1, z1 - 0.10), (x1, z1), (x0, z1), (x0, z1 - 0.10)], "metal", EDGE, 0.015)
    h.lid(x1, x1 + 0.45, 1.55, 2.92, 3.56, "matte", 0xe4e3dc, open=((-1, 0),))
    far_under(h)
    return finish(far_cab(LorryCab(), h.k, L, back=False)).occlude(0.4, reach=1.0)


if __name__ == "__main__":
    save("vehicles", "lorry", close=build(2), near=build(1), far=far(), smooth=40)
