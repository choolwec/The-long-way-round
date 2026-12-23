"""Timber deck in front of a lodge, with a railing, steps and lanterns: 10 m along y and 3.3 m deep, its boards 0.35 m above the ground.
The wall is at x = 0. The posts reach down for sloping land."""
from home_parts import *

L, D, Z = 10.0, 3.3, 0.35
WOOD = (0x8d7459, 0x836b52, 0x967d61, 0x7c654e)


def deck():
    m = Kit()
    h = L / 2
    r = random.Random(5)
    n = 22
    # Boards along y.
    for i in range(n):
        x0, x1 = D * i / n, D * (i + 1) / n
        c = shade(WOOD[r.randrange(4)], r.uniform(0.92, 1.08))
        cut = r.uniform(-h * 0.6, h * 0.6)
        for a, b in ((-h, cut - 0.004), (cut + 0.004, h)):
            m.box(((x0 + x1) / 2, (a + b) / 2, Z - 0.02), (x1 - x0 - 0.012, b - a, 0.04), "matte", shade(c, r.uniform(0.95, 1.05)))
    m.face([(0, h, Z - 0.05), (D, h, Z - 0.05), (D, -h, Z - 0.05), (0, -h, Z - 0.05)], "matte", 0x4a3828)
    bar(m, (D - 0.03, -h, Z - 0.24), (D + 0.03, h, Z - 0.02), "matte", 0x73543a, 0.01, "")
    for s in (1, -1):
        slab(m, (0, s * h - 0.03, Z - 0.24), (D, s * h + 0.03, Z - 0.02), "matte", 0x73543a, "bfut" + ("r" if s > 0 else "l"))
    # Posts, rails and wires. The way in is in the middle.
    ys = (-h, -h / 2 - 0.4, -0.85, 0.85, h / 2 + 0.4, h)
    s = 10
    for y in ys:
        m.tube((D - 0.02, y, -1.6), (D - 0.02, y, Z + 1.0), 0.065, "matte", 0x735c46, sides=s, caps=True)
    for y in (-h, h):
        m.tube((0.08, y, Z), (0.08, y, Z + 1.0), 0.055, "matte", 0x735c46, sides=s, caps=True)
    runs = [((D, ys[0]), (D, ys[1])), ((D, ys[1]), (D, ys[2])), ((D, ys[3]), (D, ys[4])), ((D, ys[4]), (D, ys[5])), ((D, -h), (0.08, -h)), ((D, h), (0.08, h))]
    for (xa, ya), (xb, yb) in runs:
        p, q = Vector((xa - 0.02, ya, 0)), Vector((xb - 0.02 if xb > 1 else xb, yb, 0))
        up = lambda z: Vector((0, 0, Z + z))
        m.tube(p + up(1.0), q + up(1.0), 0.05, "matte", 0x82694e, sides=8, caps=True)
        m.tube(p + up(0.16), q + up(0.16), 0.035, "matte", 0x82694e, sides=6)
        # Crossed poles between the rails.
        k = max(1, round((q - p).length / 1.2))
        for i in range(k):
            a, b = p.lerp(q, i / k), p.lerp(q, (i + 1) / k)
            m.tube(a + up(0.18), b + up(0.97), 0.024, "matte", 0x77614a, sides=6, caps=False)
            m.tube(b + up(0.18), a + up(0.97), 0.024, "matte", 0x77614a, sides=6, caps=False)
            if i:
                m.tube(a + up(0.16), a + up(1.0), 0.03, "matte", 0x77614a, sides=6, caps=False)
    # Two steps.
    for i in range(2):
        bar(m, (D + 0.03 + 0.32 * i, -0.8, -1.6), (D + 0.35 + 0.32 * i, 0.8, Z - 0.13 * (i + 1)), "matte", 0x7f6850, 0.012, "bu")
    # Lanterns on the posts by the steps.
    for y in (ys[2], ys[3]):
        m.lathe([(0.05, 0), (0.075, 0.02), (0.075, 0.03)], "matte", IRON, at=(D - 0.02, y, Z + 1.0), sides=8)
        m.lathe([(0.055, 0.03), (0.055, 0.19), (0, 0.2)], "lamp", 0xffd9a0, at=(D - 0.02, y, Z + 1.0), sides=8)
        m.lathe([(0.09, 0.19), (0.02, 0.27), (0, 0.27)], "matte", IRON, at=(D - 0.02, y, Z + 1.0), sides=8)
    m.occlude(0.45, 0.8)
    return m.paint(lambda p, nn, c, k: mix(c, 0x9a9184, 0.35 * max(0, n3(p, 1.1) - 0.3)) if k == "matte" and nn.z > 0.5 else c)


def plain(near):
    m = Kit()
    h = L / 2
    if near:
        for i in range(3):
            x0, x1 = D * i / 3, D * (i + 1) / 3
            m.face([(x0, -h, Z), (x1, -h, Z), (x1, h, Z), (x0, h, Z)], "matte", WOOD[i])
    slab(m, (0, -h, Z - 0.24), (D, h, Z), "matte", 0x7c6248, "but" if near else "bu")
    ys = (-h, -h / 2 - 0.4, -0.85, 0.85, h / 2 + 0.4, h) if near else (-h, -0.85, 0.85, h)
    for y in ys:
        if near:
            m.tube((D - 0.02, y, -1.6), (D - 0.02, y, Z + 1.0), 0.07, "matte", 0x735c46, sides=3, caps=False)
        else:
            plate(m, D + 0.01, y - 0.07, y + 0.07, -1.6, Z + 1.0, "matte", 0x735c46)
    for a, b in (((D, -h), (D, -0.85)), ((D, 0.85), (D, h)), ((0.05, -h), (D, -h)), ((0.05, h), (D, h))):
        strip(m, (*a, Z + 0.93), (*b, Z + 0.93), (0, 0, 0.11), "matte", 0x82694e)
        if near:
            strip(m, (*a, Z + 0.45), (*b, Z + 0.45), (0, 0, 0.09), "matte", 0x77614a)
    if near:
        for i in range(2):
            slab(m, (D + 0.32 * i, -0.8, -1.6), (D + 0.35 + 0.32 * i, 0.8, Z - 0.13 * (i + 1)), "matte", 0x7f6850, "bulr")
        for y in (-0.85, 0.85):
            m.lathe([(0.09, 0), (0, 0.27)], "lamp", 0xffd9a0, at=(D - 0.02, y, Z + 1.0), sides=4)
        return m.occlude(0.45, 0.8)
    return slab(m, (D, -0.8, -0.3), (D + 0.64, 0.8, Z - 0.13), "matte", 0x7f6850, "bulr")


save("buildings", "home_deck", close=deck(), near=plain(True), far=plain(False))
