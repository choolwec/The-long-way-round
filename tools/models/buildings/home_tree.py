"""A small fruit tree for a yard: a short crooked trunk with a whitewashed foot under a round crown, 3.3 m high and 2.4 m across.
The leaves take twice the colour the game gives."""
from home_parts import *

GREEN = 0x4f7434
CROWN = (((0.05, 0.0, 2.25), (0.98, 0.95, 0.8)), ((-0.42, 0.42, 1.95), (0.68, 0.66, 0.55)), ((0.4, -0.45, 1.95), (0.72, 0.68, 0.55)), ((0.05, 0.1, 2.72), (0.62, 0.62, 0.5)))


def tone(p, n, c, k):
    """Lighter on top."""
    return shade(c, 0.6 + 0.5 * max(0, min(1, (p.z - 1.3) / 1.7))) if k == "leaf" else c


def tree():
    m = Kit()
    r = random.Random(7)
    m.sweep([(0, 0, -0.3), (0.02, 0.01, 0.1), (0.05, -0.03, 0.75)], [0.13, 0.105, 0.09], "matte", 0xe4dfd2, sides=9)
    m.sweep([(0.05, -0.03, 0.75), (0.0, 0.05, 1.3), (0.08, 0.02, 2.2)], [0.09, 0.08, 0.04], "bark", 0x6b553f, sides=8)
    for a, z, e in ((0.8, 1.05, (0.5, 0.45, 1.9)), (3.4, 1.2, (-0.55, 0.3, 1.9)), (5.0, 1.15, (0.2, -0.6, 1.9))):
        m.sweep([(0.02, 0.02, z), (e[0] * 0.5, e[1] * 0.5, z + 0.3), e], [0.06, 0.045, 0.025], "bark", 0x6b553f, sides=6)
    for i, (c, e) in enumerate(CROWN):
        blob(m, c, [x * 0.9 for x in e], 2, 0.4, 5 + i, lambda p, q: ("leaf", shade(GREEN, q.uniform(0.8, 1.15))))
        # Leaves that break the outline.
        for _ in range(115):
            z, a = r.uniform(-0.75, 1), r.uniform(0, math.tau)
            q = math.sqrt(1 - z * z)
            d = Vector((q * math.cos(a), q * math.sin(a), z))
            p = Vector(c) + Vector((d.x * e[0], d.y * e[1], d.z * e[2])) * r.uniform(0.82, 1.0)
            t = d.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized() * 0.045
            tip = (d + Vector((0, 0, -0.35))).normalized() * r.uniform(0.14, 0.24)
            m.face([p, p + tip * 0.5 + t, p + tip, p + tip * 0.5 - t], "leaf", shade((GREEN, 0x62873c, 0x7a9a48)[r.randrange(3)], r.uniform(0.85, 1.2)), both=True)
    # Fruit.
    for _ in range(16):
        a, z = r.uniform(0, math.tau), r.uniform(1.6, 2.4)
        m.lathe([(0, -0.07), (0.05, 0), (0, 0.06)], "matte", (0xd89a34, 0xc8742f)[r.randrange(2)], at=(0.86 * math.cos(a), 0.86 * math.sin(a), z), sides=6)
    return m.occlude(0.45, 0.6).paint(tone)


def plain(n, near):
    m = Kit()
    if near:
        m.tube((0, 0, -0.3), (0.04, 0, 1.7), 0.11, "matte", 0x8a7862, sides=3, caps=False)
        m.lathe([(0.55, 1.42), (1.12, 2.0), (0.8, 2.75), (0, 3.2)], "leaf", GREEN, sides=n)
        m.lathe([(0.3, 1.3), (0.62, 1.75), (0, 2.45)], "leaf", shade(GREEN, 0.9), at=(0.55, -0.6, 0), sides=4)
        m.occlude(0.35, 0.6)
    else:
        strip(m, (-0.07, -0.07, -0.3), (-0.07, -0.07, 1.6), (0.14, 0.14, 0), "matte", 0x6f5d48)
        m.lathe([(0.55, 1.4), (1.12, 2.1), (0, 3.15)], "leaf", GREEN, sides=n)
    return m.paint(tone)


save("buildings", "home_tree", close=tree(), near=plain(6, True), far=plain(5, False), smooth=60)
