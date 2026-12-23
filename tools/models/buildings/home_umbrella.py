"""A parasol of eight panels on a pole with a weighted foot. The cloth takes the colour the game gives it. 2.7 m across."""
from home_parts import *

R, EDGE, TOP = 1.35, 2.18, 2.66


def parasol(lod):
    m = Kit()
    n = 8
    steps = 5 if lod == 0 else 1
    pt = lambda i, t, sag=0.0: (R * t * math.cos(i / n * math.tau), R * t * math.sin(i / n * math.tau), TOP + (EDGE - TOP) * t ** 1.25 - sag)
    for i in range(n):
        mat, c = ("body", 0xf4f4f4) if i % 2 or lod == 2 else ("body", 0xd2d2d2)
        for j in range(steps):
            t0, t1 = j / steps, (j + 1) / steps
            q = 4 if lod == 0 else 1
            for k in range(q):
                a, b = i + k / q, i + (k + 1) / q
                # Panels hang a little between the ribs.
                s = lambda u, t: 0.07 * t * math.sin(math.pi * (u - i)) * (lod == 0)
                r0 = [pt(a, t0, s(a, t0)), pt(a, t1, s(a, t1)), pt(b, t1, s(b, t1)), pt(b, t0, s(b, t0))]
                if j == 0:
                    r0 = r0[:3]
                m.face(r0, mat, c)
                m.face([(x, y, z - 0.012) for x, y, z in r0][::-1], mat, shade(c, 0.6))
                if j == steps - 1:
                    # Hem.
                    p, w = Vector(r0[1]), Vector(r0[2])
                    d = Vector((0, 0, -0.15))
                    m.face([tuple(p), tuple(p + d), tuple(w + d), tuple(w)], "matte", 0xe8e0cc, both=lod == 0)
        if lod == 0:
            m.tube(tuple(Vector(pt(i, 0.04)) - Vector((0, 0, 0.03))), tuple(Vector(pt(i, 1.0)) - Vector((0, 0, 0.03))), 0.009, "metal", STEEL, sides=4)
            m.tube((0.03 * math.cos(i / n * math.tau), 0.03 * math.sin(i / n * math.tau), 1.95), tuple(Vector(pt(i, 0.5)) - Vector((0, 0, 0.04))), 0.007, "metal", STEEL, sides=4)
    s = 12 if lod == 0 else 5
    m.tube((0, 0, 0.05), (0, 0, TOP), 0.024 if lod == 0 else 0.032, "matte", 0xc9a878, sides=s, caps=False)
    m.lathe([(0.28, 0), (0.28, 0.05), (0.1, 0.09), (0.05, 0.22), (0, 0.22)] if lod == 0 else [(0.28, 0), (0.26, 0.07), (0, 0.12)], "concrete", 0x8f8a80, sides=16 if lod == 0 else 6)
    m.lathe([(0.03, TOP - 0.03), (0.045, TOP + 0.03), (0, TOP + 0.1)], "matte", 0xc9a878, sides=8 if lod == 0 else 4)
    return m.occlude(0.35, 0.8)


far = Kit()
for i in range(8):
    a, b = i / 8 * math.tau, (i + 1) / 8 * math.tau
    p, q = (R * math.cos(a), R * math.sin(a), EDGE - 0.06), (R * math.cos(b), R * math.sin(b), EDGE - 0.06)
    far.face([p, q, (0, 0, TOP + 0.06)], "body", 0xf0f0f0 if i % 2 else 0xd2d2d2)
    far.face([(0, 0, TOP), q, p], "body", 0x808080)
far.tube((0, 0, 0), (0, 0, TOP), 0.035, "matte", 0xc9a878, sides=3, caps=False)
save("buildings", "home_umbrella", close=parasol(0), near=parasol(1), far=far)
