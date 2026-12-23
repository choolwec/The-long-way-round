"""Three hoops with two bicycles, 2 m along x. The bicycles stand across, along y."""
from street_common import *

STEEL2 = 0xb4aea3


def ring(m, c, r, thick, mat, col, n, sides):
    """A wheel in the y-z plane."""
    pts = [(c[0], c[1] + r * math.cos(i / n * math.tau), c[2] + r * math.sin(i / n * math.tau)) for i in range(n)]
    rings = []
    for i in range(n):
        a = i / n * math.tau
        out = Vector((0, math.cos(a), math.sin(a)))
        rings.append([Vector(pts[i]) + (out * math.cos(k / sides * math.tau) + Vector((1, 0, 0)) * math.sin(k / sides * math.tau)) * thick for k in range(sides)])
    rings.append(rings[0])
    m.loft(rings, mat, col, caps=False)


def bicycle(m, x, col, close, flip):
    R = 0.33
    s = 8 if close else 3
    f = -1 if flip else 1
    y = lambda v: v * f
    front, back = (x, y(0.52), R), (x, y(-0.5), R)
    for w in (front, back):
        ring(m, w, R - 0.02, 0.02, "matte", 0x242527, 22 if close else 9, 6 if close else 3)
        if close:
            ring(m, w, R - 0.045, 0.01, "metal", 0xc0bab0, 22, 4)
            for i in range(10):
                a = i / 10 * math.tau
                m.tube((x, w[1], R), (x, w[1] + 0.285 * math.cos(a), R + 0.285 * math.sin(a)), 0.003, "metal", 0xc9c4b8, sides=3, caps=False)
            m.tube((x - 0.05, w[1], R), (x + 0.05, w[1], R), 0.022, "metal", 0x9a958a, sides=8)
    crank, seat, headt = (x, y(-0.05), 0.29), (x, y(-0.22), 0.78), (x, y(0.36), 0.8)
    for a, b, r in ((crank, seat, 0.017), (crank, headt, 0.018), (seat, (x, y(0.34), 0.84), 0.015), (back, crank, 0.012), (back, seat, 0.011), (headt, front, 0.014), (headt, (x, y(0.33), 0.98), 0.013)):
        m.tube(a, b, r if close else r * 1.3, "matte", col, sides=s, caps=False)
    m.tube(seat, (x, y(-0.25), 0.9), 0.012, "metal", 0xb0aaa0, sides=s, caps=False)
    m.box((x, y(-0.26), 0.92), (0.15, 0.26, 0.06), "matte", 0x2a2522, bevel=0.02 if close else 0)
    m.sweep([(x - 0.27, y(0.22), 0.99), (x - 0.18, y(0.33), 1.01), (x + 0.18, y(0.33), 1.01), (x + 0.27, y(0.22), 0.99)], 0.013, "metal", 0xb0aaa0, sides=s)
    if close:
        for sx in (1, -1):
            m.tube((x + 0.27 * sx, y(0.22), 0.99), (x + 0.28 * sx, y(0.13), 0.985), 0.017, "matte", 0x242527, sides=8)
            m.box((x + 0.12 * sx, y(-0.05 + 0.15 * sx), 0.29 - 0.0), (0.09, 0.09, 0.02), "matte", 0x242527)
        m.tube((x - 0.02, y(-0.05), 0.29), (x + 0.05, y(-0.05), 0.29), 0.085, "metal", 0x8f897f, sides=14)
        # A carrier over the back wheel, and mudguards.
        m.box((x, y(-0.55), 0.72), (0.13, 0.36, 0.02), "metal", 0x8f897f)
        for q in (0.07, -0.07):
            m.tube((x + q, y(-0.62), 0.72), (x + q * 0.6, y(-0.5), 0.33), 0.006, "metal", 0x8f897f, sides=4, caps=False)
    else:
        m.box((x, y(-0.55), 0.72), (0.12, 0.34, 0.025), "metal", 0x8f897f)


def rack(close):
    m = Kit()
    for x in (-0.8, 0, 0.8):
        n = 10 if close else 4
        pts = [(x, -0.32, 0.0), (x, -0.32, 0.55)] + [(x, -0.32 * math.cos(math.pi * i / n), 0.55 + 0.27 * math.sin(math.pi * i / n)) for i in range(1, n)] + [(x, 0.32, 0.55), (x, 0.32, 0.0)]
        m.sweep(pts, 0.024, "metal", STEEL2, sides=10 if close else 4)
        if close:
            for y in (-0.32, 0.32):
                m.lathe([(0.06, 0), (0.06, 0.012), (0.026, 0.02)], "metal", shade(STEEL2, 0.75), at=(x, y, 0), sides=12)
    bicycle(m, -0.66, 0x2c5f94, close, False)
    bicycle(m, 0.14, 0xb03a2c, close, True)
    return finish(m, earth=0.35, high=0.3, strength=0.4, reach=0.4)


far = Kit()
for x, c, t in ((-0.66, 0x2c5f94, 1), (0.14, 0xb03a2c, -1)):
    for y in (0.5, -0.5):
        p = [(x, y + 0.33 * math.cos(i / 5 * math.tau), 0.33 + 0.33 * math.sin(i / 5 * math.tau)) for i in range(5)]
        far.face(p, "matte", 0x4a4b4c, both=True)
    far.box((x, 0, 0.6), (0.04, 0.7, 0.3), "matte", c).box((x, 0.33 * t, 1.0), (0.5, 0.04, 0.04), "metal", 0x8f897f)
for x in (0, 0.8):
    far.box((x, 0, 0.8), (0.05, 0.6, 0.05), "metal", STEEL2).box((x, 0.32, 0.4), (0.05, 0.05, 0.8), "metal", STEEL2)
save("street", "street_bicycle_rack", close=rack(True), near=rack(False), far=far)
