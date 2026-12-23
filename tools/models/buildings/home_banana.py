"""A clump of banana plants for the corner of a yard, 2.9 m high and 2.4 m across. The leaves take twice the colour the game gives."""
from home_parts import *

GREEN = 0x5f8a35
STEMS = ((0.0, 0.0, 1.75, 9), (0.42, 0.3, 1.25, 7), (-0.35, 0.38, 0.95, 6), (-0.1, -0.45, 1.1, 6))


def leaf(m, foot, a, long, wide, rise, parts, c, both=True):
    """An arching blade with a folded middle."""
    d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    at = lambda t: Vector(foot) + d * long * t + Vector((0, 0, rise * (1.9 * t - 2.3 * t * t)))
    w = lambda t: wide * math.sin(math.pi * min(1, 0.12 + t * 0.88)) ** 0.6 * (1 if t < 0.99 else 0)
    for i in range(parts):
        t, u = i / parts, (i + 1) / parts
        for q in (1, -1):
            p = [at(t), at(u), at(u) + s * q * w(u) + Vector((0, 0, 0.05)), at(t) + s * q * w(t) + Vector((0, 0, 0.05))]
            if (p[1] - p[2]).length < 0.06:
                p = [p[0], p[1], p[3]]
            m.face(p[::q], "leaf", shade(c, 1.0 if q > 0 else 0.86), both=both)


def clump():
    m = Kit()
    r = random.Random(3)
    for x, y, h, n in STEMS:
        m.sweep([(x, y, -0.2), (x * 1.03, y * 1.03, h * 0.5), (x * 1.08, y * 1.08, h)], [0.12, 0.1, 0.06], "matte", 0x8a9455, sides=9)
        for i in range(3):
            a = r.uniform(0, 6)
            m.face([(x + 0.1 * math.cos(a), y + 0.1 * math.sin(a), h * 0.9), (x + 0.16 * math.cos(a + 0.4), y + 0.16 * math.sin(a + 0.4), h * 0.35), (x + 0.12 * math.cos(a + 0.8), y + 0.12 * math.sin(a + 0.8), h * 0.88)], "matte", 0x94774a, both=True)
        for i in range(n):
            a = i * 2.4 + r.uniform(-0.3, 0.3)
            up = i / n
            leaf(m, (x * 1.08, y * 1.08, h - 0.05 + 0.1 * up), a, h * r.uniform(0.62, 0.78) * (1 - 0.25 * up), h * 0.14, h * (0.32 + 0.75 * up), 7, shade(GREEN, r.uniform(0.85, 1.2)))
    # A bunch of fruit with its purple flower.
    for i in range(5):
        m.lathe([(0.11, -0.05), (0.13, 0.03), (0.05, 0.06)], "matte", 0xa8b04a, at=(0.34, -0.1, 1.5 - 0.09 * i), sides=8)
    m.sweep([(0.05, 0, 1.75), (0.28, -0.08, 1.72), (0.34, -0.1, 1.5), (0.34, -0.1, 0.98)], 0.018, "matte", 0x7a8448, sides=5)
    m.lathe([(0, -0.12), (0.05, -0.02), (0, 0.06)], "matte", 0x7a2f4a, at=(0.34, -0.1, 0.98), sides=7)
    return m.occlude(0.4, 0.6)


def plain(stems, each):
    m = Kit()
    for x, y, h, _ in stems:
        strip(m, (x, y - 0.08, -0.2), (x, y - 0.08, h), (0.04, 0.16, 0), "matte", 0x7d8850)
        for i in range(each):
            a = i * math.tau / each + x * 3 + 0.4
            d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * h * 0.13
            p, e, t = Vector((x, y, h)), Vector((x, y, h + h * 0.38)) + d * h * 0.38, Vector((x, y, h * 0.92)) + d * h * 0.72
            m.face([p, e + s, t, e - s], "leaf", shade(GREEN, 0.9 + 0.2 * (i % 2)), both=True)
    return m


save("buildings", "home_banana", close=clump(), near=plain(STEMS[:3], 5), far=plain(STEMS[:1], 4))
