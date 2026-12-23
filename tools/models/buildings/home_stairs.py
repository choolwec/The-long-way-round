"""One floor of an outside stair of concrete: two flights with a landing between them, 3 m up, 2.3 m out from the wall at x = 0.
To be repeated upwards. The top landing is at z = 3, at the end towards -y."""
from home_parts import *

D, RUN, H = 2.3, 2.6, 3.0
A, B = -RUN / 2, RUN / 2


def flight(m, x0, x1, ya, yb, za, zb, lod, steps):
    c = 0xb3ab9c
    s = 1 if yb > ya else -1
    # The sloping slab under the steps.
    q = [(x0, ya, za - 0.2), (x1, ya, za - 0.2), (x1, yb, zb - 0.2), (x0, yb, zb - 0.2)]
    m.face(q if s < 0 else q[::-1], "concrete", shade(c, 0.6))
    for x, out in ((x0, -1), (x1, 1)):
        p = [(x, ya, za - 0.2), (x, yb, zb - 0.2), (x, yb, zb), (x, ya, za)]
        m.face(p if out * s > 0 else p[::-1], "concrete", c)
    n = steps
    for i in range(n):
        y0, y1, z0, z1 = ya + (yb - ya) * i / n, ya + (yb - ya) * (i + 1) / n, za + (zb - za) * i / n, za + (zb - za) * (i + 1) / n
        t = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        m.face(t if s > 0 else t[::-1], "concrete", shade(c, 1.08))
        r = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
        m.face(r if s > 0 else r[::-1], "concrete", shade(c, 0.85))
        if lod == 0:
            for x, out in ((x0, -1), (x1, 1)):
                w = [(x, y0, z0), (x, y1, z1), (x, y0, z1)]
                m.face(w if out * s < 0 else w[::-1], "concrete", c)


def rail(m, a, b, lod, n):
    a, b = Vector(a), Vector(b)
    up = Vector((0, 0, 0.95))
    s = 6 if lod == 0 else 3
    m.tube(a + up, b + up, 0.024, "metal", 0x4f6470, sides=s, caps=False)
    if lod:
        n = 1
    if lod == 0:
        m.tube(a + up * 0.5, b + up * 0.5, 0.013, "metal", 0x4f6470, sides=5, caps=False)
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        if lod == 0:
            m.tube(p, p + up, 0.014, "metal", 0x4f6470, sides=5, caps=False)
        else:
            m.face([p - Vector((0, 0.02, 0)), p + Vector((0, 0.02, 0)), p + Vector((0, 0.02, 0)) + up, p - Vector((0, 0.02, 0)) + up], "metal", 0x4f6470, both=True)


def stairs(lod):
    m = Kit()
    w = 1.06
    steps = 9 if lod == 0 else 3
    # Outer flight going towards +y, inner one coming back.
    flight(m, D - w, D, A, B, 0.0, 1.5, lod, steps)
    flight(m, 0.06, 0.06 + w, B, A, 1.5, 3.0, lod, steps)
    # Landings: half way, and at the top.
    c = 0xb9b1a2
    for z, y0, y1 in ((1.5, B, B + 1.1), (3.0, A - 1.1, A)):
        bar(m, (0, y0, z - 0.18), (D, y1, z), "concrete", c, 0.012 if lod == 0 else 0, "b" if lod else "")
    e = D - 0.05
    n = 5 if lod == 0 else 2
    rail(m, (e, A, 0.05), (e, B, 1.5), lod, n)
    rail(m, (e, B, 1.5), (e, B + 1.05, 1.5), lod, n - 1 if lod == 0 else 1)
    rail(m, (e, B + 1.05, 1.5), (0.05, B + 1.05, 1.5), lod, n if lod == 0 else 1)
    rail(m, (0.06 + w + 0.03, B, 1.5), (0.06 + w + 0.03, A, 3.0), lod, n)
    rail(m, (e, A - 1.05, 3.0), (e, A, 3.0), lod, n - 1 if lod == 0 else 1)
    rail(m, (0.05, A - 1.05, 3.0), (e, A - 1.05, 3.0), lod, n if lod == 0 else 1)
    # Columns at the outer corners, from floor to floor.
    for y in (A - 1.0, B + 1.0):
        bar(m, (D - 0.22, y - 0.1, -0.02), (D - 0.02, y + 0.1, 3.0 if y < 0 else 1.32), "concrete", 0xa9a192, 0.012 if lod == 0 else 0, "ut" if lod else "")
    # The door of each floor, and a lamp.
    y = A - 0.55
    slab(m, (0, y - 0.52, 0), (0.07, y + 0.52, 2.12), "matte", CREAM, "bu")
    slab(m, (0.07, y - 0.43, 0.02), (0.09, y + 0.43, 2.03), "matte", 0x5a7480, "bu")
    if lod == 0:
        m.box((0.1, y, 1.5), (0.03, 0.3, 0.42), "glass", 0x2c3a40)
        m.box((0.12, y + 0.33, 1.0), (0.05, 0.03, 0.14), "metal", STEEL)
    slab(m, (0, y - 0.13, 2.28), (0.16, y + 0.13, 2.4), "lamp", 0xffe2b0)
    m.occlude(0.5, 1.0, ground=False)
    return m.paint(lambda p, nn, col, k: mix(col, 0x7d7264, 0.45 * max(0, n3(p, 1.3) - 0.4)) if k == "concrete" else col)


far = Kit()
w = 1.06
for x0, x1, ya, yb, za, zb in ((D - w, D, A, B, 0.0, 1.5), (0.06, 0.06 + w, B, A, 1.5, 3.0)):
    s = 1 if yb > ya else -1
    q = [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]
    far.face(q if s > 0 else q[::-1], "concrete", 0xb3ab9c)
    p = [(x1, ya, za - 0.2), (x1, yb, zb - 0.2), (x1, yb, zb + 0.1), (x1, ya, za + 0.1)]
    far.face(p if s > 0 else p[::-1], "concrete", 0xa39b8c)
    r = [(x1, ya, za + 0.85), (x1, yb, zb + 0.85), (x1, yb, zb + 0.95), (x1, ya, za + 0.95)]
    far.face(r, "metal", 0x4f6470, both=True)
for z, y0, y1 in ((1.5, B, B + 1.1), (3.0, A - 1.1, A)):
    slab(far, (0, y0, z - 0.18), (D, y1, z), "concrete", 0xb0a899, "b")
    far.face([(D, y0, z + 0.85), (D, y1, z + 0.85), (D, y1, z + 0.95), (D, y0, z + 0.95)], "metal", 0x4f6470)
slab(far, (D - 0.22, A - 1.1, 0), (D - 0.02, A - 0.9, 2.9), "concrete", 0xa9a192, "ut")
save("buildings", "home_stairs", close=stairs(0), near=stairs(1), far=far)
