"""Small things of the pavement: a fire hydrant, a letter box and a cabinet for cables. They look along +x."""
from street_common import *

RED, YELLOW, GREEN = 0xc23a28, 0xe3ab2d, 0x7f8c74


def hydrant(close):
    m = Kit()
    s = 18 if close else 7
    if close:
        m.lathe([(0.17, 0), (0.17, 0.04), (0.11, 0.05), (0.105, 0.1), (0.1, 0.48), (0.125, 0.5), (0.125, 0.54), (0.105, 0.56), (0.1, 0.62), (0.075, 0.68), (0.04, 0.705), (0.03, 0.71), (0.03, 0.75), (0, 0.752)], "matte", RED, sides=s)
        for i in range(8):
            a = i / 8 * math.tau
            m.lathe([(0.014, 0.04), (0.014, 0.062), (0, 0.062)], "metal", 0x8c867b, at=(0.143 * math.cos(a), 0.143 * math.sin(a), 0), sides=6)
    else:
        m.lathe([(0.16, 0), (0.105, 0.05), (0.1, 0.5), (0.12, 0.53), (0.09, 0.65), (0, 0.75)], "matte", RED, sides=s)
    for a, r, l in ((0, 0.062, 0.18), (math.pi / 2, 0.048, 0.165), (-math.pi / 2, 0.048, 0.165)):
        d = Vector((math.cos(a), math.sin(a), 0))
        z = Vector((0, 0, 0.4))
        m.tube(z + d * 0.08, z + d * l, r, "matte", RED, sides=12 if close else 5)
        m.tube(z + d * l, z + d * (l + 0.035), r * 1.18, "matte", YELLOW, sides=8 if close else 5)
    return finish(m, earth=0.6, high=0.3, reach=0.3)


def letter_box(close):
    m = Kit()
    s = 28 if close else 10
    m.lathe([(0.27, 0), (0.27, 0.12), (0.245, 0.14)] if close else [(0.26, 0), (0.245, 0.12)], "matte", DARK, sides=s)
    m.lathe([(0.24, 0.13), (0.24, 1.22)], "matte", YELLOW, sides=s)
    m.lathe([(0.24, 1.22), (0.285, 1.235), (0.285, 1.29), (0.26, 1.32), (0.2, 1.36), (0.1, 1.385), (0, 1.39)] if close else [(0.24, 1.22), (0.285, 1.25), (0.26, 1.32), (0, 1.39)], "matte", shade(YELLOW, 0.92), sides=s)
    m.lathe([(0.243, 0.98), (0.243, 1.04)], "matte", 0x2d4f7c, sides=s)
    m.box((0.235, 0, 1.12), (0.06, 0.27, 0.07), "matte", 0x2d4f7c, bevel=0.012 if close else 0)
    m.box((0.268, 0, 1.115), (0.004, 0.2, 0.025), "matte", 0x101112)
    if close:
        # Door, lock, and a plate with an envelope.
        m.box((0.226, 0, 0.55), (0.04, 0.3, 0.6), "matte", shade(YELLOW, 0.95), bevel=0.008, steps=1)
        m.tube((0.24, -0.11, 0.55), (0.252, -0.11, 0.55), 0.014, "metal", 0x55534e, sides=8)
        at = (0.25, 0, 0.72)
        f = lambda pts, col, k=0.0: m.face([(at[0] + k, at[1] + u, at[2] + v) for u, v in pts], "matte", col)
        f([(-0.09, -0.06), (0.09, -0.06), (0.09, 0.06), (-0.09, 0.06)], WHITE)
        f([(-0.07, 0.045), (0.0, -0.015), (0.07, 0.045), (0.07, 0.03), (0.0, -0.03), (-0.07, 0.03)][::-1][:3], 0x2d4f7c, 0.002)
        f([(-0.07, 0.03), (0.0, -0.03), (0.0, -0.015), (-0.07, 0.045)], 0x2d4f7c, 0.002)
        f([(0.07, 0.045), (0.0, -0.015), (0.0, -0.03), (0.07, 0.03)], 0x2d4f7c, 0.002)
    return finish(m, earth=0.5, high=0.35, reach=0.4)


def cabinet(close):
    m = Kit()
    b = 0.015 if close else 0
    m.box((0, 0, 0.07), (0.46, 1.26, 0.14), "concrete", 0xb0a99d, bevel=b)
    m.box((0, 0, 0.72), (0.4, 1.2, 1.16), "matte", GREEN, bevel=b)
    m.box((0, 0, 1.335), (0.48, 1.28, 0.07), "matte", shade(GREEN, 0.9), bevel=b, top=(0.9, 0.96))
    if close:
        for y in (-0.295, 0.295):
            m.box((0.202, y, 0.72), (0.016, 0.56, 1.06), "matte", shade(GREEN, 1.06), bevel=0.006, steps=1)
            for i in range(6):
                m.box((0.213, y, 0.3 + i * 0.035), (0.008, 0.36, 0.014), "matte", shade(GREEN, 0.5))
        m.box((0.22, 0.06, 0.8), (0.03, 0.03, 0.16), "metal", 0x55534e, bevel=0.005, steps=1)
        # Torn bills, stuck on by somebody.
        for y, z, w, h, c, t in ((-0.32, 0.98, 0.2, 0.28, 0xe9dfc2, 0.05), (-0.18, 0.86, 0.16, 0.22, 0xd88a3a, -0.08), (0.4, 0.95, 0.18, 0.24, 0xc9d8d2, 0.1)):
            q = [(-w / 2, -h / 2), (w / 2, -h / 2 + 0.03), (w / 2, h / 2), (-w / 2, h / 2)]
            m.face([(0.2115, y + u * math.cos(t) - v * math.sin(t), z + u * math.sin(t) + v * math.cos(t)) for u, v in q], "matte", c)
        # A warning triangle.
        tri = [(0.29 + 0.07 * math.cos(math.radians(a)), 1.12 + 0.07 * math.sin(math.radians(a))) for a in (90, 210, 330)]
        m.face([(0.2125, u, v) for u, v in tri], "matte", 0xe3ab2d)
    else:
        m.box((0.2, 0, 0.72), (0.012, 0.02, 1.1), "matte", shade(GREEN, 0.5))
        m.box((0.202, -0.28, 0.95), (0.008, 0.3, 0.28), "matte", 0xdac8a0)
    return finish(m, earth=0.6, high=0.5, reach=0.5)


save("street", "street_hydrant", close=hydrant(True), near=hydrant(False), far=Kit().lathe([(0.14, 0), (0.1, 0.55), (0, 0.75)], "matte", RED, sides=5).box((0, 0, 0.4), (0.12, 0.4, 0.1), "matte", YELLOW))
save("street", "street_letter_box", close=letter_box(True), near=letter_box(False), far=Kit().lathe([(0.25, 0), (0.25, 1.22)], "matte", YELLOW, sides=6).lathe([(0.28, 1.22), (0.26, 1.32), (0, 1.39)], "matte", shade(YELLOW, 0.92), sides=6))
save("street", "street_cabinet", close=cabinet(True), near=cabinet(False), far=Kit().box((0, 0, 0.68), (0.42, 1.24, 1.36), "matte", GREEN))
