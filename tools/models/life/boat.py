"""The pontoon ferry: a planked deck on two floats, a sheet roof on posts, an outboard motor and people crossing. The water is at height 0."""
from people import *
import person, person_2, person_3, person_4

STEEL, DARK, PLANK, SHEET, RUBBER, ORANGE = 0xa9aeb0, 0x2c2f33, 0x8f7354, 0xd3cfc2, 0x232426, 0xe0662a
DECK = 0.74
CREW = [  # where, which way, who, shirt
    ((-3.75, 0.05), 0.0, person.man, 0x3f7f5a), ((2.55, 0.75), 0.35, person_2.woman, 0xe0c24a), ((3.05, -0.55), -0.2, person_4.youth, 0xc8452f),
    ((1.75, -0.95), 2.6, person_3.woman, 0xe8e4da), ((0.2, 0.55), 1.2, person.man, 0x3d6ea8)]


def floats(m):
    prof = [(-5.0, 0.24), (-4.88, 0.38), (-4.6, 0.43), (-1.5, 0.43), (1.5, 0.43), (3.9, 0.43), (4.55, 0.36), (5.05, 0.20), (5.25, 0.03)]
    n = 12
    for s in (1, -1):
        was = len(m.bm.faces)
        m.loft([[(x, s * 1.18 + r * math.cos(i / n * math.tau + 0.2), 0.16 + 0.10 * max(0, x - 3.9) + r * math.sin(i / n * math.tau + 0.2)) for i in range(n)] for x, r in prof], "body", 0xffffff)
        # Green slime and rust at the water, bleached above.
        tint(m, was, lambda p, nn: mix(mix(0x57503c, 0xffffff, (p.z - 0.02) / 0.16), 0xb9a08a, 0.35 * grain(p, 0.35, 2)))
        for x in (-2.6, 1.6):
            m.lathe([(0.434, -0.03), (0.442, 0.0), (0.434, 0.03)], "body", 0xd8d8d8, at=(x, s * 1.18, 0.16), turn=(0, math.pi / 2, 0), sides=n)


def deck(m):
    n = 26
    x0, x1 = -5.0, 4.45
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        c = shade(PLANK, 0.80 + 0.30 * ((i * 7) % 5) / 4)
        gap = 0.010
        m.face([(a + gap, -1.68, DECK), (b - gap, -1.68, DECK), (b - gap, 1.68, DECK), (a + gap, 1.68, DECK)], "matte", c)
    m.box(((x0 + x1) / 2, 0, DECK - 0.06), (x1 - x0, 3.40, 0.10), "matte", 0x4a3b2c)
    for x in (-4.4, -2.6, -0.8, 1.0, 2.8, 4.2):
        m.box((x, 0, DECK - 0.16), (0.12, 3.1, 0.12), "matte", DARK)


def sides_(m):
    """Painted panels, a rail and hanging tyres."""
    for s in (1, -1):
        for a, b in ([(-4.95, -2.95), (-2.85, -0.85), (-0.75, 1.25), (1.35, 3.30)]):
            m.box(((a + b) / 2, s * 1.70, DECK + 0.20), (b - a, 0.045, 0.50), "body", 0xf4f4f4, )
            m.box(((a + b) / 2, s * 1.725, DECK + 0.28), (b - a - 0.04, 0.012, 0.09), "matte", 0xefe9da)
        for z in (0.72, 1.00):
            m.tube((-4.95, s * 1.69, DECK + z), (3.30, s * 1.69, DECK + z), 0.022, "metal", STEEL, sides=6, caps=False)
        for x in (-4.95, -2.9, -0.8, 1.3, 3.30):
            m.tube((x, s * 1.69, DECK - 0.05), (x, s * 1.69, DECK + 1.02), 0.027, "metal", STEEL, sides=6)
        for x in (-3.9, -1.8, 0.25, 2.35):
            m.lathe([(0.15, -0.05), (0.27, -0.07), (0.27, 0.07), (0.15, 0.05)], "matte", RUBBER, at=(x, s * 1.82, 0.52), turn=(math.pi / 2, 0, 0), sides=11)
            m.sweep([(x, s * 1.80, 0.76), (x, s * 1.735, 1.02), (x, s * 1.70, 1.22)], 0.012, "matte", 0xb9a67e, sides=3)
        for x, c in ((-3.0, ORANGE), (0.9, ORANGE)):
            for k in range(8):
                a, b = k / 8 * math.tau, (k + 1) / 8 * math.tau
                p = lambda t, r=0.23: (x + r * math.cos(t), s * 1.75, DECK + 0.72 + r * math.sin(t))
                m.tube(p(a), p(b), 0.050, "matte", c if k % 2 else 0xf0ece0, sides=4, caps=False)


def roof(m):
    x0, x1, half = -4.45, 1.95, 1.72
    for s in (1, -1):
        for x in ((-4.2, -2.2, -0.2, 1.7)):
            m.tube((x, s * 1.52, DECK), (x, s * 1.52, 2.60), 0.034, "metal", STEEL, sides=8, caps=False)
            m.sweep([(x, s * 1.52, 2.25), (x, s * 1.35, 2.50), (x, s * 1.10, 2.66)], 0.018, "metal", STEEL, sides=4)
    # Ribbed sheet, bent over the bows, streaked with rust from its screws.
    n, k = (32, 4)
    z = lambda y: 2.80 - 0.17 * (y / half) ** 2
    bm = bmesh.new()
    g = [[bm.verts.new((x0 + (x1 - x0) * i / n, y, z(y) + (0.012 * (i % 2)))) for i in range(n + 1)] for y in np.linspace(-half, half, k + 1)]
    for a, b in zip(g, g[1:]):
        for i in range(n):
            bm.faces.new([a[i], a[i + 1], b[i + 1], b[i]])
    was = len(m.bm.faces)
    m._take(bm, "matte", 0xffffff)
    tint(m, was, lambda p, nn: mix(shade(SHEET, (0.80 if round((p.x - x0) / (x1 - x0) * n) % 2 else 0.94) + 0.14 * grain((p.x, p.y * 0.3, 0), 0.6)), 0x9a6a48, 0.55 * max(0, grain((p.x * 1.0, p.y * 0.25, 0), 0.28, 4) - 0.55) * 2))
    m.face([(x0, half, z(half) - 0.02), (x1, half, z(half) - 0.02), (x1, -half, z(half) - 0.02), (x0, -half, z(half) - 0.02)], "matte", shade(SHEET, 0.55))
    # A painted board all round the edge.
    for s in (1, -1):
        m.box(((x0 + x1) / 2, s * half, z(half) - 0.045), (x1 - x0 + 0.06, 0.035, 0.16), "body", 0xffffff)
    for x in (x0, x1):
        m.box((x, 0, z(half) + 0.02), (0.035, 2 * half, 0.22), "body", 0xffffff)
    # On the roof: a solar panel, a spare tyre and a bundle under a cloth.
    m.box((-2.9, 0.05, 2.875), (1.30, 1.0, 0.045), "metal", 0xb4b9bc, turn=(0, 0.05, 0))
    m.box((-2.9, 0.05, 2.888), (1.22, 0.92, 0.045), "glass", 0x1b2c4c, turn=(0, 0.05, 0))
    for i in range(1, 6):
        m.box((-2.9 - 0.61 + 1.22 * i / 6, 0.05, 2.9135 - 0.05 * (-0.61 + 1.22 * i / 6)), (0.012, 0.92, 0.004), "metal", 0x8d979f)
    m.lathe([(0.16, -0.08), (0.30, -0.10), (0.35, 0.0), (0.30, 0.10), (0.16, 0.08), (0.14, 0.0)], "matte", RUBBER, at=(0.95, -0.55, 2.88), sides=14)
    heap = join(0.08, slab((-0.75, 0.35, 2.90), (0.42, 0.34, 0.16), 0.08), ball((-0.65, 0.15, 3.0), (0.30, 0.25, 0.12)))
    heap = rumple(heap, 0.08, 0.015, 2)
    skin(m, heap, (-1.3, -0.2, 2.76), (-0.2, 0.8, 3.2), 0.03, 110, "matte", lambda p, nn: shade(0x3d7a86, 0.8 + 0.4 * grain(p, 0.12)))


def ferry():
    m = Kit()
    floats(m)
    deck(m)
    sides_(m)
    roof(m)
    # The ramp, drawn up at the bow.
    slope = math.atan2(0.62, 1.15)
    m.box((5.02, 0, DECK + 0.30), (1.30, 2.5, 0.05), "metal", 0x8f9496, turn=(0, -slope, 0))
    for i in range(5):
        t = -0.5 + i * 0.25
        m.box((5.02 + t * math.cos(slope) - 0.03, 0, DECK + 0.335 + t * math.sin(slope)), (0.05, 2.4, 0.035), "metal", 0x74797c, turn=(0, -slope, 0))
    for s in (1, -1):
        m.tube((5.50, s * 1.22, DECK + 0.58), (3.30, s * 1.69, DECK + 1.0), 0.012, "metal", 0x5c6063, sides=4)
    # Benches along both sides.
    for s in (1, -1):
        m.box((-0.95, s * 1.36, DECK + 0.43), (4.6, 0.34, 0.05), "matte", 0x9a7a55, bevel=0.01, steps=1)
        for x in (-3.0, -1.6, -0.2, 1.1):
            m.box((x, s * 1.36, DECK + 0.20), (0.06, 0.28, 0.42), "matte", 0x6b5338)
    # Motor and tiller at the stern, with the fuel beside it.
    m.box((-4.92, 0, 1.22), (0.36, 0.30, 0.42), "matte", DARK, bevel=0.07, steps=2, top=(0.8, 0.85))
    m.tube((-4.98, 0, 1.05), (-5.02, 0, -0.25), 0.075, "matte", 0x3a3e42, sides=8)
    m.box((-4.92, 0, 1.17), (0.375, 0.31, 0.05), "matte", 0xd9d4c8)
    m.tube((-4.75, 0, 1.18), (-4.02, 0.10, 1.32), 0.022, "matte", DARK, sides=6)
    m.box((-4.55, -0.62, DECK + 0.16), (0.42, 0.30, 0.30), "matte", 0xb23a2c, bevel=0.05, steps=2)
    # Cargo on the open deck: sacks, crates and water cans.
    r = [((3.62, 0.62), 0.3), ((3.72, 1.02), -0.2), ((3.60, 0.84), 0.1)]
    for i, ((x, y), t) in enumerate(r[: 3]):
        s = slab((0, 0, 0), (0.36, 0.20, 0.10), 0.09)
        s = rumple(s, 0.07, 0.012, i)
        skin(m, placed(s, (x, y, DECK + 0.10 + 0.19 * (i == 2)), (0, 0, t)), (x - 0.5, y - 0.45, DECK - 0.02), (x + 0.5, y + 0.45, DECK + 0.45), 0.025, 64, "matte", lambda p, nn: shade(0xe4dcc6, 0.82 + 0.25 * grain(p, 0.1)))
    m.box((3.75, -1.15, DECK + 0.19), (0.62, 0.52, 0.36), "matte", 0xa07d50, turn=(0, 0, 0.1), bevel=0.01, steps=1)
    m.box((3.72, -1.13, DECK + 0.53), (0.50, 0.44, 0.30), "matte", 0x87653f, turn=(0, 0, -0.15), bevel=0.01, steps=1)
    for i, (x, y) in enumerate([(2.75, -1.42), (2.98, -1.42), (2.86, -1.18)][: 3]):
        m.box((x, y, DECK + 0.20), (0.18, 0.26, 0.38), "matte", (0xe2b52c, 0xe2b52c, 0x2f63a8)[i], turn=(0, 0, i * 0.3), bevel=0.035, steps=1)
    # People.
    for (x, y), t, who, shirt in CREW:
        one = who(False).thin(200)
        m.join(dressed(one, shirt), at=(x, y, DECK), turn=(0, 0, t))
    return m


four = lambda x0, x1, y0, y1, z: [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def plain():
    """For near: the outline, with the people of the far level."""
    m = Kit()
    for s in (1, -1):
        rod(m, [(-5.0, s * 1.18, 0.16), (3.9, s * 1.18, 0.16), (5.25, s * 1.18, 0.30)], [0.43, 0.43, 0.0], "body", [0xe2ddd4, 0xd8d2c8], 5, 0.0, (True, False))
        pipe(m, [four(-4.95, 3.30, s * 1.70 - 0.022, s * 1.70 + 0.022, z) for z in (DECK - 0.05, DECK + 0.45)], "body", 0xf4f4f4, (False, True))
        q = [(-4.93, s * 1.727, DECK + 0.23), (3.28, s * 1.727, DECK + 0.23), (3.28, s * 1.727, DECK + 0.33), (-4.93, s * 1.727, DECK + 0.33)]
        m.face(q if s < 0 else q[::-1], "matte", 0xefe9da)
        rod(m, [(-4.95, s * 1.69, DECK + 1.0), (3.30, s * 1.69, DECK + 1.0)], [0.030, 0.030], "metal", STEEL)
        for x in (-4.92, -0.8, 3.27):
            rod(m, [(x, s * 1.69, DECK + 0.4), (x, s * 1.69, DECK + 1.0)], [0.032, 0.032], "metal", STEEL)
        for x in (-4.2, -1.2, 1.7):
            rod(m, [(x, s * 1.52, DECK), (x, s * 1.52, 2.64)], [0.050, 0.050], "metal", STEEL)
        for x in (-3.0, -0.2, 2.4):
            q = [(x + 0.29 * math.cos(k / 6 * math.tau), s * 1.80, 0.52 + 0.29 * math.sin(k / 6 * math.tau)) for k in range(6)]
            m.face(q if s < 0 else q[::-1], "matte", RUBBER)
        pipe(m, [four(-3.25, 1.35, s * 1.36 - 0.17, s * 1.36 + 0.17, z) for z in (DECK, DECK + 0.45)], "matte", 0x8a6d4b, (False, True))
        # The painted board along the roof.
        q = [(-4.48, s * 1.74, 2.55), (1.98, s * 1.74, 2.55), (1.98, s * 1.74, 2.71), (-4.48, s * 1.74, 2.71)]
        m.face(q if s < 0 else q[::-1], "body", 0xffffff)
    n = 3
    for i in range(n):
        a, b = -5.0 + 9.45 * i / n, -5.0 + 9.45 * (i + 1) / n
        m.face(four(a, b, -1.68, 1.68, DECK), "matte", shade(PLANK, 0.86 + 0.08 * i))
    m.face([(4.45, -1.68, DECK - 0.12), (4.45, 1.68, DECK - 0.12), (4.45, 1.68, DECK), (4.45, -1.68, DECK)], "matte", 0x4a3b2c)
    m.face([(-5.0, 1.68, DECK - 0.12), (-5.0, -1.68, DECK - 0.12), (-5.0, -1.68, DECK), (-5.0, 1.68, DECK)], "matte", 0x4a3b2c)
    # The roof in three bends, and what lies on it.
    ys = (-1.74, -0.6, 0.6, 1.74)
    z = lambda y: 2.80 - 0.17 * (y / 1.72) ** 2
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        m.face([(-4.47, a, z(a)), (1.97, a, z(a)), (1.97, b, z(b)), (-4.47, b, z(b))], "matte", shade(SHEET, (0.96, 1.0, 0.92)[i]))
    m.face(four(-4.47, 1.97, -1.74, 1.74, 2.62)[::-1], "matte", shade(SHEET, 0.55))
    m.face([(1.98, -1.74, 2.55), (1.98, 1.74, 2.55), (1.98, 1.74, 2.71), (1.98, 0, 2.86), (1.98, -1.74, 2.71)], "body", 0xffffff)
    m.face([(-4.48, 1.74, 2.55), (-4.48, -1.74, 2.55), (-4.48, -1.74, 2.71), (-4.48, 0, 2.86), (-4.48, 1.74, 2.71)], "body", 0xffffff)
    m.face([(-3.55, -0.45, 2.92), (-2.25, -0.45, 2.85), (-2.25, 0.55, 2.85), (-3.55, 0.55, 2.92)], "glass", 0x1b2c4c)
    pipe(m, [four(-1.15, -0.35, 0.02, 0.68, 2.76), four(-1.05, -0.45, 0.10, 0.60, 3.05)], "matte", 0x3d7a86, (False, True))
    pipe(m, [oval((0.95, -0.55, z), r, r, 6) for z, r in ((2.76, 0.34), (2.97, 0.32), (2.90, 0.12))], "matte", RUBBER, (False, True))
    m.face([(4.45, -1.25, DECK), (5.58, -1.25, 1.36), (5.58, 1.25, 1.36), (4.45, 1.25, DECK)], "metal", 0x8f9496, both=True)
    m.box((-4.92, 0, 1.22), (0.36, 0.30, 0.42), "matte", DARK, top=(0.8, 0.85))
    rod(m, [(-4.98, 0, 1.05), (-5.02, 0, -0.25)], [0.085, 0.085], "matte", 0x3a3e42)
    for x0, x1, y0, y1, h, c in ((3.25, 4.05, 0.42, 1.10, 0.26, 0xd2c9b2), (3.44, 4.06, -1.41, -0.89, 0.37, 0xa07d50), (3.48, 3.96, -1.35, -0.92, 0.67, 0x87653f), (2.68, 3.08, -1.55, -1.20, 0.38, 0xe2b52c)):
        pipe(m, [four(x0, x1, y0, y1, zz) for zz in (DECK, DECK + h)], "matte", c, (False, True))
    who_wears = {person.man: (person.TROUSERS, HAIR, None), person_2.woman: (mix(person_2.GROUND, person_2.MOTIF, 0.15), person_2.MOTIF, [(0.05, 0.16, 0.15), (1.0, 0.12, 0.145)]),
                 person_3.woman: (person_3.SKIRT, HAIR, [(0.0, 0.10, 0.10), (1.0, 0.12, 0.145)]), person_4.youth: (person_4.JEANS, HAIR, None)}
    for (x, y), t, who, shirt in CREW:
        legs, hair, skirt = who_wears[who]
        m.join(dressed(far([(0.96, 0.115, 0.15), (1.42, 0.09, 0.15)], legs, 0x8a573d, hair, top=1.71, skirt=skirt), shirt), at=(x, y, DECK), turn=(0, 0, t))
    return m


if __name__ == "__main__":
    f = Kit()
    for s in (1, -1):
        rod(f, [(-5.0, s * 1.18, 0.14), (5.25, s * 1.18, 0.14)], [0.44, 0.20], "body", 0xdedede)
        q = [(-4.95, s * 1.72, DECK - 0.05), (3.3, s * 1.72, DECK - 0.05), (3.3, s * 1.72, DECK + 0.45), (-4.95, s * 1.72, DECK + 0.45)]
        flat(f, q, "body", 0xf4f4f4)
    f.face(four(-5.0, 4.45, -1.70, 1.70, DECK), "matte", shade(PLANK, 0.85))
    flat(f, [(4.45, -1.25, DECK), (5.58, -1.25, 1.36), (5.58, 1.25, 1.36), (4.45, 1.25, DECK)], "metal", 0x8f9496)
    f.face(four(-4.45, 1.95, -1.75, 1.75, 2.74), "matte", SHEET)
    f.face(four(-4.45, 1.95, -1.75, 1.75, 2.62)[::-1], "matte", shade(SHEET, 0.5))
    f.face(four(-3.5, -2.3, -0.45, 0.55, 2.80), "matte", 0x1b2c4c)
    rod(f, [(2.8, 0.1, DECK), (2.8, 0.1, DECK + 1.6)], [0.30, 0.16], "matte", 0xb0563a)
    save("life", "boat", close=ferry().occlude(0.5, reach=0.8), near=plain().occlude(0.45, reach=0.8), far=f, smooth=40)
