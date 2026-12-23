"""Water tank of ribbed plastic on a steel stand, with its pipes. The tank takes the colour the game gives it."""
from home_parts import *

STAND, R, HT = 2.05, 0.68, 1.42


def tank():
    m = Kit()
    a = 0.62
    legs = [(sx, sy) for sx in (1, -1) for sy in (1, -1)]
    t = 0.07
    grey = 0x7f8486
    for sx, sy in legs:
        foot, head = (sx * (a + 0.1), sy * (a + 0.1), 0.0), (sx * a, sy * a, STAND)
        # Angle iron.
        d = Vector(head) - Vector(foot)
        for off, size in (((-sx * t / 2, 0), (t, 0.01)), ((0, -sy * t / 2), (0.01, t))):
            q = [(-size[0] / 2, -size[1] / 2), (size[0] / 2, -size[1] / 2), (size[0] / 2, size[1] / 2), (-size[0] / 2, size[1] / 2)]
            m.loft([[(p[0] + off[0] + x, p[1] + off[1] + y, p[2]) for x, y in q] for p in (foot, head)], "metal", grey)
        m.box((foot[0], foot[1], 0.02), (0.3, 0.3, 0.12), "concrete", 0xa39a8c, bevel=0.02, steps=1)
    # Braces crossed on each side.
    k = lambda z: a + 0.1 * (1 - z / STAND)
    for s in (1, -1):
        for z0, z1 in ((0.25, 1.05), (1.05, 1.85)):
            for q in (1, -1):
                y0, y1 = q * k(z0), -q * k(z1)
                for p0, p1 in (((s * k(z0), y0, z0), (s * k(z1), y1, z1)), ((y0, s * k(z0), z0), (y1, s * k(z1), z1))):
                    m.tube(p0, p1, 0.013, "metal", 0x74797b, sides=5, caps=False)
    for z in (0.25, 1.05, 1.85):
        for s in (1, -1):
            m.box((s * k(z), 0, z), (0.012, 2 * k(z), 0.05), "metal", grey)
            m.box((0, s * k(z), z), (2 * k(z), 0.012, 0.05), "metal", grey)
    for i in range(7):
        m.box((-0.72 + i * 0.24, 0, STAND + 0.02), (0.2, 1.52, 0.045), "matte", shade(0x8b7355, 0.85 + 0.05 * (i * 3 % 5)), bevel=0.006, steps=1)
    # The tank: ribs, a sloping shoulder and a screwed lid.
    z = STAND + 0.045
    prof = [(0, 0), (R - 0.03, 0), (R, 0.03)]
    for i in range(5):
        b = 0.1 + i * 0.2
        prof += [(R, b), (R + 0.03, b + 0.035), (R + 0.03, b + 0.085), (R, b + 0.12)]
    prof += [(R, 1.1), (R - 0.05, 1.16), (0.3, HT - 0.1), (0.25, HT - 0.1), (0.25, HT - 0.02), (0.22, HT), (0, HT + 0.015)]
    m.lathe(prof, "body", 0xeeeeee, at=(0, 0, z), sides=22)
    for i in range(8):
        t2 = i / 8 * math.tau
        m.box((0.245 * math.cos(t2), 0.245 * math.sin(t2), z + HT - 0.055), (0.03, 0.03, 0.07), "body", 0xc0c0c0, turn=(0, 0, t2))
    # Pipes: down to the house, an overflow, and a tap.
    m.sweep([(-R + 0.02, 0.25, z + 0.12), (-R - 0.12, 0.25, z + 0.12), (-R - 0.14, 0.25, z + 0.06), (-R - 0.14, 0.25, 0.1)], 0.02, "matte", 0xe6e6e0, sides=6)
    m.sweep([(R - 0.04, -0.3, z + 1.06), (R + 0.1, -0.3, z + 1.06), (R + 0.12, -0.3, z + 0.98), (R + 0.12, -0.3, 0.7)], 0.02, "matte", 0x35506a, sides=6)
    m.lathe([(0.05, 0), (0.05, 0.05), (0, 0.06)], "metal", 0xb03a2c, at=(-R - 0.14, 0.25, z - 0.35), turn=(0, -1.57, 0), sides=8)
    m.occlude(0.6, 1.0)
    # Water stains down the side.
    def fn(p, n, c, kind):
        if kind != "body":
            return c
        a2 = math.atan2(p.y, p.x)
        return mix(c, 0xb8b0a0, 0.35 * max(0, n3((a2 * 2, 0, 0), 1.6) - 0.45) * 2 * (0.4 + (p.z - STAND)))
    return weather(m.paint(fn), 0.5, 0.6)


def near():
    m = Kit()
    for sx in (1, -1):
        for sy in (1, -1):
            m.tube((sx * 0.72, sy * 0.72, 0), (sx * 0.62, sy * 0.62, STAND), 0.055, "metal", 0x7f8486, sides=3, caps=False)
    slab(m, (-0.75, -0.76, STAND - 0.02), (0.75, 0.76, STAND + 0.06), "matte", 0x8b7355, "")
    barrel(m, [(R + 0.02, 0), (R + 0.03, 1.12), (0.27, HT - 0.02)], "body", 0xe2e2e2, (0, 0, STAND + 0.05), 7)
    m.tube((-R - 0.12, 0.25, 0), (-R - 0.12, 0.25, STAND + 0.2), 0.03, "matte", 0xe6e6e0, sides=3, caps=False)
    return weather(m.occlude(0.6, 1.0), 0.5, 0.6)


def far():
    m = Kit()
    m.lathe([(R + 0.03, STAND), (R + 0.03, STAND + 1.13), (0, STAND + HT + 0.08)], "body", 0xd8d8d8, sides=6)
    m.face([(-0.75, -0.75, STAND), (0.75, -0.75, STAND), (0.75, 0.75, STAND), (-0.75, 0.75, STAND)], "matte", 0x4a4238)
    for s in (1, -1):
        for q in (1, -1):
            strip(m, (s * 0.67, q * 0.67, 0), (s * 0.67, q * 0.67, STAND), (0.05, 0.08 * q * s, 0), "metal", 0x6b7072)
    return m


save("buildings", "home_tank", close=tank(), near=near(), far=far())
