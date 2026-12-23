"""A dugout canoe with a man paddling, a basket of fish and a net. The water is at height 0; the shirt has the colour of the game."""
from people import *

WOOD, WET, RIM, TONE, SHORTS, NET, FISH = 0x7a5638, 0x3d2c20, 0x9a7450, 0x80523a, 0x55503f, 0x5d8a86, 0xb4bcc0
H = (0.024, 1.624)
SEAT = Vector((-1.35, 0, -0.52))


def side(x):
    """Half the width and the height of the rim of the hull, and its bottom outside and inside."""
    t = abs(x) / 3.0
    top, solid = 0.335 + 0.185 * t ** 3, max(0.0, min(1.0, (abs(x) - 2.35) / 0.30))
    # The ends are left solid.
    return 0.045 + 0.375 * (1 - t ** 2.7) ** 0.8 if t < 1 else 0.045, top, -0.15 + 0.50 * t ** 5, 0.10 + (top - 0.10) * solid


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


def man():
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
    head(m, H, TONE, 500, True, hide=crop(H, 0.004))
    short_hair(m, H, 120, True, TONE)
    straw_hat(m, H, True)
    body = torso([(0.90, -0.004, 0, 0.130, 0.162), (1.00, 0.0, 0, 0.126, 0.156), (1.18, 0.002, 0, 0.122, 0.160), (1.29, -0.002, 0, 0.124, 0.170), (1.37, -0.012, 0, 0.110, 0.158), (1.43, -0.022, 0, 0.082, 0.102), (1.466, -0.024, 0, 0.068, 0.070)], p)
    for s, out in ((1, (-0.5, 0.8, -0.5)), (-1, (0.1, -1.0, -0.6))):
        p.elbow[s], p.wrist[s] = bend(p.shoulder[s], grips[s] - (grips[s] - p.shoulder[s]).normalized() * 0.075, out)
    shirt = join(0.05, body, *[sleeve(p, s, 0.80, (0.055, 0.060, 0.061)) for s in (1, -1)])
    shirt = rumple(shirt, 0.05, 0.006)
    skin(m, shirt, (-0.26, -0.45, 0.90), (0.35, 0.45, 1.49), 0.007, 430, "body", lambda q, n: shade(0xffffff, 0.92 + 0.08 * grain(q, 0.07) - 0.1 * max(0, -n.z)))
    parts = [limb([Vector((0.0, s * 0.09, 0.95)), p.knee[s], p.knee[s].lerp(p.ankle[s], 0.40)], [0.105, 0.080, 0.078], 0.03) for s in (1, -1)]
    shorts = join(0.03, ball((0, 0, 0.94), (0.135, 0.165, 0.10)), *parts)
    skin(m, shorts, (-0.2, -0.27, 0.8), (0.55, 0.27, 1.17), 0.008, 200, "matte", lambda q, n: shade(SHORTS, 0.85 + 0.3 * grain(q, 0.06)), hide=shirt)
    for s in (1, -1):
        shin = limb([p.knee[s].lerp(p.ankle[s], 0.3), p.knee[s].lerp(p.ankle[s], 0.6), p.ankle[s]], [0.052, 0.044, 0.032])
        c = p.ankle[s]
        skin(m, shin, c - Vector((0.3, 0.12, 0.06)), c + Vector((0.12, 0.12, 0.36)), 0.007, 60, "matte", skin_of(TONE))
        shoe(m, p, s, 70, True, TONE, TONE, "shoe", TONE, 0.9)
        arm(m, p, s, TONE, 90, True, start=0.70)
        reach = (p.wrist[s] - p.elbow[s]).normalized()
        hand(m, s, p.wrist[s], reach + way * 0.2, way * -1, TONE, 150, True, grip=0.9)
    # The paddle.
    n = 6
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


def canoe():
    m = Kit()
    hull(m, np.linspace(-3, 3, 21), True)
    m.join(man(), at=SEAT)
    # What he sits on, a rib in the bow, a basket of fish and a net.
    m.box((-1.38, 0, 0.330), (0.26, 0.74, 0.035), "matte", RIM, bevel=0.008)
    m.box((1.75, 0, 0.330), (0.14, 0.62, 0.035), "matte", RIM, bevel=0.008)
    k = 14
    was = len(m.bm.faces)
    m.lathe([(0.0, 0.10), (0.17, 0.10), (0.235, 0.36), (0.215, 0.37), (0.19, 0.27), (0.0, 0.27)], "matte", 0xb08a52, at=(0.15, 0, 0), sides=k)
    tint(m, was, lambda p, n: shade(0xb08a52, 0.75 + 0.5 * (int(p.z * 40 + 0.5) % 2)))
    import random
    r = random.Random(4)
    for i in range(7):
        a, d = r.random() * 6.28, r.random() * 0.11
        c = Vector((0.15 + d * math.cos(a), d * math.sin(a), 0.285 + 0.004 * i))
        egg(m, c, (0.085, 0.018, 0.028), "matte", shade(FISH, 0.8 + 0.3 * r.random()), turn=(0.6, 0.1, r.random() * 6.28), sides=6, rings=4)
    heap = join(0.05, ball((1.05, 0.02, 0.16), (0.30, 0.22, 0.12)), ball((1.22, -0.06, 0.20), (0.17, 0.15, 0.11)), ball((0.92, 0.07, 0.21), (0.13, 0.12, 0.10)))
    heap = rumple(heap, 0.035, 0.018, 5)
    skin(m, heap, (0.7, -0.25, 0.09), (1.45, 0.27, 0.36), 0.014, 170, "matte", lambda p, n: shade(NET, 0.6 + 0.7 * grain(p, 0.035)))
    for x, y, z in [(0.85, 0.17, 0.27), (1.05, 0.16, 0.29), (1.30, 0.06, 0.31), (1.18, -0.15, 0.27), (0.93, -0.1, 0.29)]:
        egg(m, (x, y, z), (0.035, 0.024, 0.024), "matte", 0xd8702c, sides=5, rings=3)
    return m


def plain():
    """For near: the hull, the man, his hat and his load, in outline."""
    m = Kit()
    hull(m, (-3, -2.35, -1.2, 1.2, 2.35, 3), False)
    p = Pose(wide=0.180)
    top, blade = Vector((0.22, 0.10, 1.46)), Vector((0.60, 0.66, 0.42))
    way = (blade - top).normalized()
    for s, g, out in ((-1, top + way * 0.03, (0.1, -1.0, -0.6)), (1, top + way * 0.42, (-0.5, 0.8, -0.5))):
        p.elbow[s], p.wrist[s] = bend(p.shoulder[s], g, out, 0.29, 0.28)

    def lower(k):
        for s in (1, -1):
            knee, ankle = Vector((0.40, s * 0.150, 1.06)), Vector((0.60, s * 0.125, 0.66))
            rod(k, [(-0.05, s * 0.09, 0.94), knee, knee.lerp(ankle, 0.40)], [0.110, 0.084, 0.080], "matte", SHORTS)
            rod(k, [knee.lerp(ankle, 0.35), ankle, ankle + Vector((0.12, 0, -0.03))], [0.050, 0.040, 0.0], "matte", TONE)
        x, z = H
        rod(k, [(x - 0.012, 0, z + 0.050), (x - 0.012, 0, z + 0.092), (x - 0.012, 0, z + 0.185)], [0.215, 0.105, 0.070], "matte", 0xc6a468, 6, 0.0, (True, True))
        rod(k, [top, top.lerp(blade, 0.70)], [0.022, 0.020], "matte", RIM)
        a, w = top.lerp(blade, 0.68), Vector((0.075, 0, 0.02))
        flat(k, [a, a.lerp(blade, 0.4) + w, blade, a.lerp(blade, 0.4) - w], "matte", RIM)
    rows = [(0.90, -0.004, 0, 0.132, 0.164), (1.29, -0.002, 0, 0.126, 0.172), (1.40, -0.016, 0, 0.098, 0.146), (1.466, -0.024, 0, 0.068, 0.070)]
    m.join(sketch(p, TONE, HAIR, rows, 0.80, lower, None, hands=False), at=SEAT)
    for x in (-1.38, 1.75):
        m.face([(x - 0.12, -0.36, 0.34), (x + 0.12, -0.36, 0.34), (x + 0.12, 0.36, 0.34), (x - 0.12, 0.36, 0.34)], "matte", RIM)
    pipe(m, [oval((0.15, 0, z), r, r, 6) for z, r in ((0.10, 0.16), (0.36, 0.22), (0.27, 0.18))], "matte", [0xb08a52, 0xa8aca8], (False, True))
    pipe(m, [oval((1.08, 0, 0.09), 0.34, 0.23, 5), oval((1.12, 0, 0.29), 0.19, 0.13, 5)], "matte", NET, (False, True))
    return m


if __name__ == "__main__":
    far_ = Kit()
    keel, rim, dark = shade(WOOD, 0.85), 0.34, shade(WOOD, 0.55)
    for s in (1, -1):
        way = [(-3.0, 0.03, 0.45), (-1.3, 0.38, rim), (1.3, 0.38, rim), (3.0, 0.03, 0.45)]
        for (x0, y0, z0), (x1, y1, z1) in zip(way, way[1:]):
            q = [(x0, s * y0, z0), (x1, s * y1, z1), (x1, 0, -0.14 if abs(x1) < 2 else 0.2), (x0, 0, -0.14 if abs(x0) < 2 else 0.2)]
            far_.face(q if s < 0 else q[::-1], "matte", keel)
    far_.face([(-3.0, 0, 0.44), (-1.3, -0.36, 0.30), (1.3, -0.36, 0.30), (3.0, 0, 0.44), (1.3, 0.36, 0.30), (-1.3, 0.36, 0.30)], "matte", dark)
    rod(far_, [(-1.30, 0, 0.28), (-1.36, 0, 0.98)], [0.21, 0.17], "body", 0xe6e6e6, 3, math.pi, (False, True))
    rod(far_, [(-1.35, 0, 0.96), (-1.33, 0, 1.18)], [0.055, 0.080], "matte", TONE)
    pipe(far_, [oval((-1.33, 0, 1.15), 0.21, 0.21, 4), [(-1.33, 0, 1.30)]], "matte", 0xc6a468, (True, False))
    flat(far_, [(-1.16, 0.08, 0.98), (-1.10, 0.08, 0.98), (-0.75, 0.66, -0.05)], "matte", RIM)
    save("life", "canoe", close=canoe().occlude(0.5, reach=0.4), near=plain().occlude(0.45, reach=0.4), far=far_, smooth=60)
