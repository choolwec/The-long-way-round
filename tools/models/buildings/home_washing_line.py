"""A washing line between two poles, 4.4 m along y, with the week's clothes, school shirts and a bright cloth, and a basin below."""
from home_parts import *

L, H = 4.4, 1.85
ROW = [("shirt", 0xe8e6dc), ("shirt", 0xe8e6dc), ("cloth", 0xc8743a), ("trousers", 0x3a4a6a), ("shirt", 0x4a8a9a), ("dress", 0xb84a5a), ("towel", 0xd8b45a), ("shorts", 0x5a5a4c)]
SIZE = {"shirt": (0.44, 0.56), "cloth": (0.86, 0.98), "trousers": (0.36, 0.86), "dress": (0.42, 0.88), "towel": (0.42, 0.7), "shorts": (0.36, 0.42)}


def line():
    m = Kit()
    h = L / 2
    s = 8
    sag = lambda y: H - 0.05 - 0.13 * (1 - (y / h) ** 2)
    for q in (1, -1):
        m.sweep([(0, q * h, -0.4), (0.02, q * (h + 0.02), 0.9), (0, q * h, H)], [0.05, 0.045, 0.035], "bark", 0x86694c, sides=s)
        m.box((0, q * h, H - 0.04), (0.36, 0.05, 0.05), "matte", 0x86694c, bevel=0.01, steps=1)
        m.tube((0, q * h, H - 0.2), (0, q * (h + 0.55), 0.0), 0.006, "matte", 0x9a9486, sides=4)
    n = 10
    for i in range(n):
        a, b = -h + L * i / n, -h + L * (i + 1) / n
        m.tube((0, a, sag(a)), (0, b, sag(b)), 0.007, "matte", 0xd8d4c4, sides=4, caps=False)
    y = -h + 0.18
    r = random.Random(7)
    for i, (kind, col) in enumerate(ROW):
        w, long = SIZE[kind]
        c, z = y + w / 2, sag(y + w / 2)
        # Outlines in the plane of the line, from the top left, blown a little out of it lower down.
        out = {
            "shirt": [(-0.5, 0), (-0.86, -0.3), (-0.68, -0.44), (-0.5, -0.32), (-0.47, -1), (0.47, -1), (0.5, -0.32), (0.68, -0.44), (0.86, -0.3), (0.5, 0)],
            "dress": [(-0.42, 0), (-0.6, -0.2), (-0.44, -0.24), (-0.34, -0.42), (-0.66, -1), (0.66, -1), (0.34, -0.42), (0.44, -0.24), (0.6, -0.2), (0.42, 0)],
            "trousers": [(-0.5, 0), (-0.54, -1), (-0.1, -1), (0, -0.36), (0.1, -1), (0.54, -1), (0.5, 0)],
            "shorts": [(-0.5, 0), (-0.6, -1), (-0.08, -1), (0, -0.5), (0.08, -1), (0.6, -1), (0.5, 0)],
        }.get(kind)
        sway = r.uniform(-0.05, 0.1)
        if out:
            p = [(sway * -v + 0.02 * math.sin(u * 7 + i), c + u * w, z + v * long) for u, v in out]
            m.face(p, "matte", col, both=True)
            for u in (-0.4, 0.4):
                m.box((0, c + u * w, z), (0.02, 0.02, 0.07), "matte", 0xc09a60)
            if kind == "shirt":
                m.face([(0.012, c - 0.06, z), (0.012, c, z - 0.12), (0.012, c + 0.06, z)], "matte", shade(col, 0.75))
                m.face([(-0.012, c - 0.06, z), (-0.012, c + 0.06, z), (-0.012, c, z - 0.12)], "matte", shade(col, 0.75))
        else:
            k = 9
            for j in range(k):
                a, b = y + w * j / k, y + w * (j + 1) / k
                f = lambda t: 0.035 * math.sin(t * 13)
                g = shade(col, 1 - 0.1 * (j % 2))
                m.face([(sway + f(a), a, z - long), (sway + f(b), b, z - long), (0, b, z), (0, a, z)], "matte", g, both=True)
                if kind == "cloth":
                    # A border and dots, as printed.
                    for t0, t1, cc in ((0.8, 0.92, 0x2f5a6a), (0.36, 0.52, 0xe8d08a)):
                        q = lambda y0, t: (sway * t + f(y0) * t + 0.006, y0, z - long * t)
                        m.face([q(a, t1), q(b, t1), q(b, t0), q(a, t0)], "matte", cc)
                        q2 = lambda y0, t: (sway * t + f(y0) * t - 0.006, y0, z - long * t)
                        m.face([q2(b, t1), q2(a, t1), q2(a, t0), q2(b, t0)], "matte", cc)
        y += w + 0.06
    m.lathe([(0, 0), (0.22, 0), (0.32, 0.17), (0.34, 0.175), (0.3, 0.17), (0.21, 0.02), (0, 0.02)], "matte", 0x3f7ab0, at=(0.45, 1.5, 0), sides=18)
    blob(m, (0.45, 1.5, 0.12), (0.2, 0.17, 0.1), 1, 0.5, 3, lambda p, r: ("matte", shade(0xd8cfc0, r.uniform(0.85, 1.05))))
    return m.occlude(0.25, 0.4)


def plain(near):
    m = Kit()
    h = L / 2
    for q in (h, -h):
        if near:
            m.tube((0, q, -0.4), (0, q, H), 0.05, "matte", 0x86694c, sides=3, caps=False)
        else:
            plate(m, 0, q - 0.05, q + 0.05, -0.4, H, "matte", 0x86694c, both=True)
    if near:
        plate(m, 0, -h, h, H - 0.14, H - 0.11, "matte", 0xc8c4b4, both=True)
    y = -h + 0.18
    for i, (kind, col) in enumerate(ROW):
        w, long = SIZE[kind]
        c, z = y + w / 2, H - 0.13
        if near and kind == "shirt":
            m.face([(0.02, c + u * w, z + v * long) for u, v in ((-0.5, -1), (0.5, -1), (0.86, -0.36), (0.5, 0), (-0.5, 0), (-0.86, -0.36))], "matte", col, both=True)
        elif near or i in (0, 2, 3, 5):
            plate(m, 0.03, c - w / 2, c + w / 2, z - long, z, "matte", col, both=True)
        y += w + 0.06
    if near:
        return barrel(m, [(0.22, 0), (0.33, 0.17)], "matte", 0x3f7ab0, (0.45, 1.5, 0), 5, 0x7a95a8).occlude(0.25, 0.4)
    return m.face([(0.2, 1.25, 0.1), (0.7, 1.25, 0.1), (0.7, 1.75, 0.1), (0.2, 1.75, 0.1)], "matte", 0x3f7ab0)


save("buildings", "home_washing_line", close=line(), near=plain(True), far=plain(False))
