"""A black roadster with a carrier, leaning on its side stand. The frame has the colour the game gives it. A prop."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *

STEEL, TYRE, LEATHER, DARK = 0xa7acb0, 0x1d1d1f, 0x5b3521, 0x2a2b2e
R, REAR, FRONT, CRANK = 0.335, Vector((-0.53, 0, 0.335)), Vector((0.56, 0, 0.335)), Vector((-0.075, 0, 0.285))
SEAT, HEAD, FORK = Vector((-0.215, 0, 0.80)), Vector((0.330, 0, 0.880)), Vector((0.385, 0, 0.690))


def wheel(m, at, full, turn=0.0):
    n = 26 if full else 14
    w = Kit()
    if full:
        w.lathe([(R - 0.040, -0.012), (R - 0.022, -0.020), (R, 0.0), (R - 0.022, 0.020), (R - 0.040, 0.012)], "matte", TYRE, sides=n)
        w.lathe([(R - 0.040, 0.012), (R - 0.052, 0.0), (R - 0.040, -0.012)], "metal", STEEL, sides=n)
        w.tube((0, 0, -0.045), (0, 0, 0.045), 0.022, "metal", STEEL, sides=8)
        for i in range(20):
            a, b = i / 20 * math.tau, (i / 20 + (0.06 if i % 2 else -0.06)) * math.tau
            s = 0.034 if i % 4 < 2 else -0.034
            w.tube((0.02 * math.cos(a), 0.02 * math.sin(a), s), ((R - 0.048) * math.cos(b), (R - 0.048) * math.sin(b), 0), 0.0022, "metal", STEEL, sides=3, caps=False)
    else:
        w.lathe([(R - 0.050, 0.0), (R - 0.015, -0.020), (R - 0.0, 0.0), (R - 0.015, 0.020), (R - 0.050, 0.0)], "matte", TYRE, sides=n)
        w.tube((0, 0, -0.04), (0, 0, 0.04), 0.025, "metal", STEEL, sides=4)
        for i in range(8):
            a = i / 8 * math.tau
            t = Vector((-math.sin(a), math.cos(a), 0)) * 0.004
            c = Vector((math.cos(a), math.sin(a), 0))
            w.face([c * 0.02 - t, c * (R - 0.04) - t, c * (R - 0.04) + t, c * 0.02 + t], "metal", shade(STEEL, 0.9), both=True)
    m.join(w, at=at, turn=(math.pi / 2, 0, turn))


def bicycle(full):
    m = Kit()
    k = 7 if full else 3
    bar = lambda a, b, r=0.0145, mat="body", c=0xffffff: m.tube(a, b, r if full else r * 1.15, mat, c, sides=k, caps=full)
    side = lambda v, y: Vector((v.x, y, v.z))
    wheel(m, REAR, full)
    wheel(m, FRONT, full)
    bar(CRANK, SEAT.lerp(CRANK, 0.08), 0.0155)
    bar(CRANK, FORK)
    bar(SEAT.lerp(CRANK, 0.12), HEAD.lerp(FORK, 0.12))
    bar(FORK - (HEAD - FORK) * 0.10, HEAD + (HEAD - FORK) * 0.10, 0.019)
    for s in (1, -1):
        bar(side(CRANK, s * 0.03), side(REAR, s * 0.055), 0.009)
        bar(side(SEAT.lerp(CRANK, 0.12), s * 0.015), side(REAR, s * 0.055), 0.008)
        bar(side(FORK, s * 0.045) + Vector((0.012, 0, -0.02)), side(FRONT, s * 0.048), 0.010)
    bar(side(FORK, -0.05) + Vector((0.012, 0, -0.02)), side(FORK, 0.05) + Vector((0.012, 0, -0.02)), 0.012)
    # Saddle, handlebar, grips and bell.
    bar(SEAT.lerp(CRANK, 0.1), SEAT + Vector((-0.02, 0, 0.075)), 0.0115, "metal", STEEL)
    c = SEAT + Vector((-0.025, 0, 0.105))
    m.loft([[(c.x + x, y * w, c.z + z - 0.02 * abs(y)) for y, z in ((-1, 0), (-0.55, h), (0.55, h), (1, 0), (0, -0.030))] for x, w, h in ((-0.135, 0.075, 0.022), (-0.075, 0.092, 0.030), (0.010, 0.040, 0.022), (0.130, 0.018, 0.016))], "matte", LEATHER)
    t = HEAD + (HEAD - FORK).normalized() * 0.09
    bar(HEAD, t, 0.012, "metal", STEEL)
    grip = lambda s: [(t.x + 0.04, 0, t.z), (t.x + 0.055, s * 0.12, t.z + 0.015), (t.x + 0.00, s * 0.245, t.z + 0.045), (t.x - 0.13, s * 0.275, t.z + 0.040), (t.x - 0.23, s * 0.280, t.z + 0.030)]
    for s in (1, -1):
        p = grip(s)
        if full:
            m.sweep(p, 0.0115, "metal", STEEL, sides=6)
            m.tube(p[3], Vector(p[4]) + Vector((-0.02, 0, 0)), 0.017, "matte", DARK, sides=7)
            m.sweep([Vector(p[3]) + Vector((0.03, 0, -0.012)), Vector(p[3]) + Vector((-0.02, 0, -0.040)), Vector(p[4]) + Vector((0.02, 0, -0.042))], 0.005, "metal", STEEL, sides=4)
        else:
            m.sweep([p[0], p[2], p[4]], [0.013, 0.013, 0.018], "metal", shade(STEEL, 0.8), sides=3)
    if full:
        m.lathe([(0.0, 0.028), (0.018, 0.022), (0.026, 0.0)][::-1], "metal", 0xc8ccce, at=(t.x + 0.045, 0.085, t.z + 0.022), sides=9)
        m.lathe([(0.044, 0.0), (0.040, 0.03), (0.018, 0.075), (0.0, 0.08)], "metal", 0xc8ccce, at=(t.x + 0.13, 0, t.z - 0.035), turn=(0, -math.pi / 2, 0), sides=12)
        m.lathe([(0.0, 0.004), (0.043, 0.0)], "glass", 0xd8dcd6, at=(t.x + 0.13, 0, t.z - 0.035), turn=(0, math.pi / 2, 0), sides=12)
    # Mudguards.
    n = 9 if full else 4
    for hub, a0, a1 in ((REAR, 0.25, 2.75), (FRONT, 0.75, 2.95)):
        arc = [Vector((hub.x + (R + 0.022) * math.cos(a0 + (a1 - a0) * i / n), 0, hub.z + (R + 0.022) * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        for a, b in zip(arc, arc[1:]):
            w = Vector((0, 0.028, 0))
            m.face([a - w, a + w, b + w, b - w], "body", 0xf0f0f0, both=True)
    # Chain, its guard, cranks and pedals.
    m.tube(CRANK + Vector((0, -0.055, 0)), CRANK + Vector((0, 0.055, 0)), 0.022, "metal", STEEL, sides=8 if full else 4)
    guard = [(CRANK.x + 0.10, 0.030), (CRANK.x + 0.06, 0.085), (REAR.x + 0.02, 0.045), (REAR.x - 0.06, 0.020), (REAR.x - 0.06, -0.010), (CRANK.x + 0.04, -0.02)]
    q = [Vector((x, -0.050, 0.285 + 0.05 * (CRANK.x - x) / 0.455 + z)) for x, z in guard]
    m.face(q, "body", 0xe6e6e6, both=True)
    for s in (1, -1):
        a = CRANK + Vector((0, s * 0.062, 0))
        b = a + Vector((s * 0.155, s * 0.012, -s * 0.060))
        m.tube(a, b, 0.009, "metal", STEEL, sides=5 if full else 3, caps=False)
        m.box(b + Vector((0, s * 0.045, 0)), (0.075, 0.085, 0.022), "matte", DARK)
    # Carrier, with a rubber strap, and the stand on the left.
    top = R * 2 + 0.075
    if full:
        for y in (-0.065, -0.022, 0.022, 0.065):
            m.tube((-0.80, y, top), (-0.33, y, top), 0.006, "metal", 0x6d7276, sides=5)
        for x in (-0.79, -0.56, -0.34):
            m.tube((x, -0.070, top), (x, 0.070, top), 0.006, "metal", 0x6d7276, sides=5)
    else:
        m.box((-0.565, 0, top), (0.47, 0.135, 0.012), "metal", 0x6d7276)
    for s in (1, -1):
        m.tube((-0.70, s * 0.066, top), (REAR.x, s * 0.058, REAR.z), 0.0055, "metal", 0x6d7276, sides=4 if full else 3, caps=False)
    m.tube((-0.18, 0.035, 0.29), (-0.225, 0.185, 0.012), 0.010, "metal", STEEL, sides=6 if full else 3)
    # It leans over to the stand, about the line where the wheels touch the ground.
    m.bm.transform(Euler((-0.12, 0, 0)).to_matrix().to_4x4())
    return m


far = Kit()
flat = lambda pts, c, mat="matte": far.face(pts, mat, c, both=True)
for hub in (REAR, FRONT):
    for i in range(6):
        a, b = (i + 0.5) / 6 * math.tau, (i + 1.5) / 6 * math.tau
        p = lambda t, r: (hub.x + r * math.cos(t), 0, hub.z + r * math.sin(t))
        flat([p(a, R + 0.03), p(b, R + 0.03), p(b, R - 0.045), p(a, R - 0.045)], TYRE)
line = lambda a, b, w=0.022: flat([a + Vector((0, 0, w)), b + Vector((0, 0, w)), b - Vector((0, 0, w)), a - Vector((0, 0, w))], 0xffffff, "body")
line(CRANK, FORK)
line(SEAT, HEAD)
line(REAR, CRANK)
flat([SEAT + Vector((-0.02, 0, 0)), SEAT + Vector((0.02, 0, 0)), CRANK + Vector((0.02, 0, 0)), CRANK + Vector((-0.02, 0, 0))], 0xffffff, "body")
flat([HEAD + Vector((-0.02, 0, 0.1)), HEAD + Vector((0.02, 0, 0.1)), FRONT + Vector((0.02, 0, 0)), FRONT + Vector((-0.02, 0, 0))], 0xffffff, "body")
far.face([(-0.38, -0.07, 0.905), (-0.11, -0.02, 0.905), (-0.11, 0.02, 0.905), (-0.38, 0.07, 0.905)], "matte", LEATHER, both=True)
far.face([(0.36, -0.28, 1.02), (0.41, 0.0, 0.98), (0.36, 0.28, 1.02), (0.16, 0.28, 1.01), (0.33, 0.0, 0.97), (0.16, -0.28, 1.01)], "metal", 0x7a7f83, both=True)
far.box((-0.565, 0, R * 2 + 0.075), (0.47, 0.13, 0.02), "metal", 0x6d7276)
far.bm.transform(Euler((-0.12, 0, 0)).to_matrix().to_4x4())
save("life", "life_bicycle", close=bicycle(True).occlude(0.4, reach=0.15), near=bicycle(False).occlude(0.35, reach=0.15), far=far, smooth=45)
