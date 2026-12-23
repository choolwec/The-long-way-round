"""A dugout canoe with a man paddling, a basket of fish and a net. The water is at height 0; the shirt has the colour of the game."""
from people import *

WOOD, WET, RIM, TONE, SHORTS, NET, FISH = 0x7a5638, 0x3d2c20, 0x9a7450, 0x6f452e, 0x55503f, 0x5d8a86, 0xb4bcc0
H = (0.024, 1.624)
SEAT = Vector((-1.35, 0, -0.52))


def side(x):
    """Half the width and the height of the rim of the hull, and its bottom outside and inside."""
    t = abs(x) / 3.0
    top, solid = 0.335 + 0.185 * t ** 3, max(0.0, min(1.0, (abs(x) - 2.35) / 0.30))
    # The ends are left solid.
    return 0.045 + 0.375 * (1 - t ** 2.7) ** 0.8 if t < 1 else 0.045, top, -0.15 + 0.50 * t ** 5, 0.10 + (top - 0.125) * solid


def hull(m, xs, full):
    rings = []
    for x in xs:
        w, top, low, floor = side(x)
        thick = min(0.045, w * 0.45)
        bump = (lambda k: 0.008 * math.sin(x * 9 + k * 2.1)) if full else (lambda k: 0.0)
        out = [(w + bump(0), top), (w * 1.04 + bump(1), top * 0.45), (w * 0.72, low * 0.75), (0.0, low), (-w * 0.72, low * 0.75), (-w * 1.04 + bump(4), top * 0.45), (-w + bump(5), top)]
        inn = [(-w + thick, top), (-(w - thick) * 0.95, (top + floor) / 2), (-(w - thick) * 0.55, floor), ((w - thick) * 0.55, floor), ((w - thick) * 0.95, (top + floor) / 2), (w - thick, top)]
        if not full:
            out, inn = [out[0], out[1], out[3], out[5], out[6]], [inn[0], inn[2], inn[3], inn[5]]
        rings.append([(x, y, z) for y, z in out + inn])
    was = len(m.bm.faces)
    m.loft(rings, "matte", WOOD)

    def colour(p, n):
        w, top, low, floor = side(p.x)
        inside = abs(p.y) < w - 0.02 and p.z > floor - 0.01
        c = shade(WOOD, 0.75 + 0.5 * grain((p.x * 0.35, p.y, p.z * 1.5), 0.10))
        if p.z > top - 0.01:
            return mix(c, RIM, 0.75)
        if inside:
            return shade(c, 0.72)
        return mix(WET, c, (p.z - 0.02) / 0.14)
    tint(m, was, colour)


def man(full):
    """Seated, both hands on the paddle, as if standing at the origin; moved to his seat afterwards."""
    m, p = Kit(), Pose(wide=0.180)
    water = 0.52
    # The paddle dips in on his left.
    top, blade = Vector((0.22, 0.10, 1.46)), Vector((0.60, 0.66, water - 0.10))
    way = (blade - top).normalized()
    grips = {-1: top + way * 0.03, 1: top + way * 0.42}
    p.knee = {s: Vector((0.40, s * 0.150, 1.06)) for s in (1, -1)}
    p.ankle = {s: Vector((0.60, s * 0.125, 0.70)) for s in (1, -1)}
    p.foot = {1: (0.0, 0.1), -1: (0.0, -0.1)}
    head(m, H, TONE, 500 if full else 70, full, hide=crop(H, 0.004))
    short_hair(m, H, 120 if full else 14, full, TONE)
    straw_hat(m, H, full)
    body = torso([(0.90, -0.004, 0, 0.130, 0.162), (1.00, 0.0, 0, 0.126, 0.156), (1.18, 0.002, 0, 0.122, 0.160), (1.29, -0.002, 0, 0.124, 0.170), (1.37, -0.012, 0, 0.110, 0.158), (1.43, -0.022, 0, 0.082, 0.102), (1.466, -0.024, 0, 0.068, 0.070)], p)
    for s, out in ((1, (-0.5, 0.8, -0.5)), (-1, (0.1, -1.0, -0.6))):
        p.elbow[s], p.wrist[s] = bend(p.shoulder[s], grips[s] - (grips[s] - p.shoulder[s]).normalized() * 0.075, out)
    shirt = join(0.05, body, *[sleeve(p, s, 0.80, (0.055, 0.060, 0.061)) for s in (1, -1)])
    if full:
        shirt = rumple(shirt, 0.05, 0.006)
    skin(m, shirt, (-0.26, -0.45, 0.90), (0.35, 0.45, 1.49), 0.007 if full else 0.013, 430 if full else 110, "body", lambda q, n: shade(0xffffff, 0.92 + 0.08 * grain(q, 0.07) - 0.1 * max(0, -n.z)))
    parts = [limb([Vector((0.0, s * 0.09, 0.95)), p.knee[s], p.knee[s].lerp(p.ankle[s], 0.40)], [0.105, 0.080, 0.078], 0.03) for s in (1, -1)]
    shorts = join(0.03, ball((0, 0, 0.94), (0.135, 0.165, 0.10)), *parts)
    skin(m, shorts, (-0.2, -0.27, 0.8), (0.55, 0.27, 1.17), 0.008 if full else 0.014, 200 if full else 56, "matte", lambda q, n: shade(SHORTS, 0.85 + 0.3 * grain(q, 0.06)), hide=shirt)
    for s in (1, -1):
        shin = limb([p.knee[s].lerp(p.ankle[s], 0.3), p.knee[s].lerp(p.ankle[s], 0.6), p.ankle[s]], [0.052, 0.044, 0.032])
        c = p.ankle[s]
        skin(m, shin, c - Vector((0.3, 0.12, 0.06)), c + Vector((0.12, 0.12, 0.36)), 0.007 if full else 0.012, 60 if full else 10, "matte", skin_of(TONE))
        shoe(m, p, s, 70 if full else 14, full, TONE, TONE, "shoe", TONE, 0.9)
        arm(m, p, s, TONE, 90 if full else 24, full, start=0.70)
        reach = (p.wrist[s] - p.elbow[s]).normalized()
        hand(m, s, p.wrist[s], reach + way * 0.2, way * -1, TONE, 150 if full else 18, full, grip=0.9)
    # The paddle.
    n = 6 if full else 3
    m.tube(top, top.lerp(blade, 0.72), 0.017, "matte", RIM, sides=n)
    m.tube(top - way * 0.02, top + way * 0.01, 0.028, "matte", RIM, sides=n)
    flat = way.cross(Vector((1, 0, 0.2))).normalized()
    a, b = top.lerp(blade, 0.68), blade
    across = way.cross(flat).normalized()
    out = [a - across * 0.018, a.lerp(b, 0.35) - across * 0.075, a.lerp(b, 0.85) - across * 0.080, b, a.lerp(b, 0.85) + across * 0.080, a.lerp(b, 0.35) + across * 0.075, a + across * 0.018]
    for k in (1, -1):
        q = [v + flat * 0.009 * k for v in out]
        m.face([q[i] for i in (range(7) if k > 0 else range(6, -1, -1))], "matte", shade(RIM, 0.9))
    return m


def canoe(full):
    m = Kit()
    hull(m, np.linspace(-3, 3, 21) if full else (-3, -2.65, -2.35, -1.2, 1.2, 2.35, 2.65, 3), full)
    m.join(man(full), at=SEAT)
    # What he sits on, a rib in the bow, a basket of fish and a net.
    m.box((-1.38, 0, 0.330), (0.26, 0.74, 0.035), "matte", RIM, bevel=0.008 if full else 0)
    m.box((1.75, 0, 0.330), (0.14, 0.62, 0.035), "matte", RIM, bevel=0.008 if full else 0)
    k = 14 if full else 6
    was = len(m.bm.faces)
    m.lathe([(0.0, 0.10), (0.17, 0.10), (0.235, 0.36), (0.215, 0.37), (0.19, 0.27), (0.0, 0.27)] if full else [(0.17, 0.10), (0.235, 0.37), (0.20, 0.28), (0.0, 0.29)], "matte", 0xb08a52, at=(0.15, 0, 0), sides=k)
    tint(m, was, lambda p, n: shade(0xb08a52, 0.75 + 0.5 * (int(p.z * 40 + 0.5) % 2)))
    if full:
        import random
        r = random.Random(4)
        for i in range(7):
            a, d = r.random() * 6.28, r.random() * 0.11
            c = Vector((0.15 + d * math.cos(a), d * math.sin(a), 0.285 + 0.004 * i))
            egg(m, c, (0.085, 0.018, 0.028), "matte", shade(FISH, 0.8 + 0.3 * r.random()), turn=(0.6, 0.1, r.random() * 6.28), sides=6, rings=4)
    heap = join(0.05, ball((1.05, 0.02, 0.16), (0.30, 0.22, 0.12)), ball((1.22, -0.06, 0.20), (0.17, 0.15, 0.11)), ball((0.92, 0.07, 0.21), (0.13, 0.12, 0.10)))
    if full:
        heap = rumple(heap, 0.035, 0.018, 5)
    skin(m, heap, (0.7, -0.25, 0.09), (1.45, 0.27, 0.36), 0.014 if full else 0.03, 170 if full else 34, "matte", lambda p, n: shade(NET, 0.6 + 0.7 * grain(p, 0.035)))
    if full:
        for x, y, z in [(0.85, 0.17, 0.27), (1.05, 0.16, 0.29), (1.30, 0.06, 0.31), (1.18, -0.15, 0.27), (0.93, -0.1, 0.29)]:
            egg(m, (x, y, z), (0.035, 0.024, 0.024), "matte", 0xd8702c, sides=5, rings=3)
    return m


if __name__ == "__main__":
    far_ = Kit()
    rings = []
    for x in (-3, -1.5, 1.5, 3):
        w, top, low, floor = side(x)
        rings.append([(x, w, top), (x, 0, low), (x, -w, top)])
    far_.loft(rings, "matte", shade(WOOD, 0.85), caps=False, closed=False)
    far_.face([(-3, -0.055, 0.42), (-1.5, -0.36, 0.30), (1.5, -0.36, 0.30), (3, -0.055, 0.42), (3, 0.055, 0.42), (1.5, 0.36, 0.30), (-1.5, 0.36, 0.30), (-3, 0.055, 0.42)], "matte", shade(WOOD, 0.55))
    far_.loft([[(x + a, -b, z), (x + a, b, z), (x - a, b, z), (x - a, -b, z)] for x, z, a, b in [(-1.35, 0.33, 0.12, 0.16), (-1.36, 0.95, 0.08, 0.18)]], "body", 0xe6e6e6)
    far_.box((-1.05, 0, 0.45), (0.50, 0.36, 0.16), "matte", SHORTS)
    far_.tube((-1.33, 0, 0.92), (-1.33, 0, 1.18), 0.06, "matte", TONE, sides=3, r2=0.09, caps=False)
    far_.lathe([(0.21, 1.16), (0.0, 1.30)], "matte", 0xc6a468, at=(-1.33, 0, 0), sides=6)
    far_.tube((-1.13, 0.10, 0.94), (-0.75, 0.66, -0.1), 0.03, "matte", RIM, sides=3, caps=False)
    far_.tube((-1.36, 0.2, 0.86), (-1.02, 0.30, 0.68), 0.05, "matte", TONE, sides=3, caps=False)
    save("life", "canoe", close=canoe(True).occlude(0.5, reach=0.4), near=canoe(False).occlude(0.45, reach=0.4), far=far_, smooth=60)
