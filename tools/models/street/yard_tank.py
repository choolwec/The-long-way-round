"""Storage tank, 6 m across and 7 m high, with stairs that wind up its side. It takes the colour given by the game."""
from yard_common import *

R, H = 3.0, 7.0


def build(q):
    m = Kit()
    n = (9, 16, 56)[q]
    if q:
        m.lathe([(R + 0.18, 0), (R + 0.18, 0.18), (R, 0.2)], "concrete", CONCRETE, sides=n)
    # Courses of plate: each has its own shade, with a weld between.
    k = (1, 2, 5)[q]
    for i in range(k):
        z0, z1 = 0.18 + (H - 0.18) * i / k, 0.18 + (H - 0.18) * (i + 1) / k
        c = 0xffffff if i % 2 else 0xf0f0f0
        prof = [(R + 0.012, z0), (R + 0.012, z0 + 0.03), (R, z0 + 0.035), (R, z1)] if q == 2 else [(R, z0), (R, z1)]
        part = Kit().lathe(prof, "body", c, sides=n)
        if q:
            for f in part.bm.faces:
                a = math.atan2(*f.calc_center_median()[:2][::-1])
                u = 0.94 + 0.08 * ((math.floor((a / math.tau + 0.5) * 7 + i * 0.5) * 3 + i) % 4) / 3
                for l in f.loops:
                    l[part.col] = (*shade(c, u), 1.0)
        m.join(part)
    m.lathe([(R + 0.06, H - 0.1), (R + 0.06, H), (R * 0.5, H + 0.32), (0, H + 0.45)] if q == 2 else [(R + 0.06, H - 0.1), (R + 0.06, H), (0, H + 0.45)] if q else [(R, H), (0, H + 0.6)], "body", 0xe6e6e6, sides=n)
    # Stairs: treads and rails, a quarter turn and more.
    a0, a1 = -0.5, 2.4
    steps = (3, 7, 30)[q]
    ro = R + 0.8
    P = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    for i in range(steps):
        t, u = i / steps, (i + 1) / steps
        a, b = a0 + (a1 - a0) * t, a0 + (a1 - a0) * u
        z = 0.2 + (H - 0.2) * u
        if q:
            m.face([P(R, a, z), P(ro, a, z), P(ro, b, z), P(R, b, z)], "metal", 0x8d9294, both=True)
        zp = 0.2 + (H - 0.2) * t
        if q < 2:
            m.face([P(ro, a, zp - 0.1), P(ro, b, z - 0.1), P(ro, b, z + 0.12), P(ro, a, zp + 0.12)], "matte", 0xd9b02c, both=True)
        if q == 1:
            m.face([P(ro, a, zp + 0.95), P(ro, b, z + 0.95), P(ro, b, z + 1.03), P(ro, a, zp + 1.03)], "matte", 0xd9b02c, both=True)
            if i % 2 == 0:
                m.tube(P(ro, a, zp), P(ro, a, zp + 1.0), 0.03, "matte", 0xd9b02c, sides=3, caps=False)
        if q == 2 and i % 3 == 0:
            m.tube(P(ro, a, zp), P(ro, a, zp + 1.05), 0.018, "matte", 0xd9b02c, sides=5, caps=False)
            m.tube(P(R, a, zp - 0.45), P(ro, a, zp), 0.025, "metal", STEEL, sides=5, caps=False)
    if q == 2:
        for h, r in ((1.05, 0.022), (0.55, 0.014), (-0.04, 0.05)):
            m.sweep([P(ro, a0 + (a1 - a0) * i / 24, 0.2 + (H - 0.2) * i / 24 + h) for i in range(25)], r, "matte", 0xd9b02c, sides=6)
    # Rail round the roof, near the head of the stairs.
    if q:
        k = 22 if q == 2 else 8
        for i in range(k):
            a, b = i / k * math.tau, (i + 1) / k * math.tau
            m.tube(P(R - 0.02, a, H), P(R - 0.02, a, H + 1.0), 0.02 if q == 2 else 0.028, "matte", 0xd9b02c, sides=5 if q == 2 else 3, caps=False)
            for h in (0.55, 1.0) if q == 2 else (1.0,):
                m.tube(P(R - 0.02, a, H + h), P(R - 0.02, b, H + h), 0.018 if q == 2 else 0.028, "matte", 0xd9b02c, sides=5 if q == 2 else 3, caps=False)
        # Hatches, a vent, a manhole and pipes at the foot.
        m.lathe([(0.3, H + 0.3), (0.3, H + 0.55), (0.42, H + 0.58), (0.0, H + 0.75)], "metal", GALV, sides=12 if q == 2 else 6)
        m.tube((-R + 0.05, 0, 0.8), (-R - 0.22, 0, 0.8), 0.42, "metal", 0x9aa0a2, sides=20 if q == 2 else 8)
        for s in (1, -1):
            y = s * 0.55
            if q == 2:
                m.sweep([(R - 0.1, y, 0.65), (R + 0.6, y, 0.65), (R + 0.75, y, 0.5), (R + 0.75, y, 0.0)], 0.13, "metal", (0x9aa0a2, 0xa8553a)[s > 0], sides=12)
                m.tube((R + 0.3, y, 0.65), (R + 0.36, y, 0.65), 0.21, "metal", 0x7a7f82, sides=14)
                m.tube((R + 0.45, y, 0.65), (R + 0.45, y, 0.98), 0.03, "metal", 0x7a7f82, sides=6)
                m.lathe([(0.13, 0.96), (0.15, 0.98), (0.13, 1.0)], "matte", 0xc8322b, at=(R + 0.45, y, 0), sides=14)
            else:
                m.tube((R - 0.1, y, 0.6), (R + 0.75, y, 0.6), 0.14, "metal", (0x9aa0a2, 0xa8553a)[s > 0], sides=6)
                m.tube((R + 0.68, y, 0.0), (R + 0.68, y, 0.6), 0.14, "metal", (0x9aa0a2, 0xa8553a)[s > 0], sides=6)
    return m


def streaks(p, n, c, k):
    """Rust and rain marks below the rim."""
    if k != "body" or n.z > 0.5:
        return c
    a = math.atan2(p.y, p.x) * R
    s = max(0.0, bump((a, 0, p.z * 0.12), 0.42, 5)) * (0.35 + 0.65 * p.z / H)
    return shade(c, 1 - 0.35 * s)


kits = [worn(build(q).occlude(0.45, rays=40).paint(streaks), foot=0.8, dust=0.35, patch=0.03, size=2.0) for q in (2, 1, 0)]
lean(kits[1], 400), lean(kits[2], 40)
save("street", "yard_tank", close=kits[0], near=kits[1], far=kits[2])
