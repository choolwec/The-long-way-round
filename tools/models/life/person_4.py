"""A young man in a loose T-shirt and jeans, with a backpack."""
from people import *

TONE, JEANS, PACK, TRIM, SOLE = 0x805238, 0x496789, 0x394249, 0x2f7a72, 0xd9d6cc
H = (0.024, 1.624)


def youth(full):
    m, p = Kit(), Pose(wide=0.172, stride=0.85, arms=1.05, hip=0.084)
    hair = dict(thick=0.007 if full else 0.013, top=0.022, line=0.022)
    head(m, H, TONE, 800 if full else 90, full, hide=grown(crop(H, **hair), -0.004))
    short_hair(m, H, 300 if full else 44, full, TONE, fade=0.075, **hair)

    body = torso([(0.90, -0.004, 0, 0.124, 0.162), (0.98, 0.0, 0, 0.124, 0.160), (1.08, 0.002, 0, 0.120, 0.154), (1.18, 0.002, 0, 0.118, 0.156), (1.29, -0.002, 0, 0.118, 0.160), (1.37, -0.012, 0, 0.106, 0.152), (1.43, -0.022, 0, 0.080, 0.100), (1.462, -0.024, 0, 0.068, 0.070)], p)
    shirt = join(0.05, body, *[sleeve(p, s, 0.84, (0.053, 0.060, 0.064), flare=0.004) for s in (1, -1)])
    if full:
        shirt = rumple(shirt, 0.05, 0.007)
    skin(m, shirt, (-0.26, -0.34, 0.89), (0.25, 0.34, 1.48), 0.006 if full else 0.012, 840 if full else 150, "body", lambda q, n: shade(0xffffff, 0.92 + 0.08 * grain(q, 0.07) - 0.12 * max(0, -n.z)))
    legs = trousers(p, waist=1.0, hem=0.050, r=(0.096, 0.076, 0.070), seat=(0.112, 0.152))
    legs = cut(legs, above(0.935))
    if full:
        legs = rumple(legs, 0.045, 0.005, 2)
    # Faded at the thighs and knees.
    denim = lambda q, n: shade(mix(JEANS, 0x8ba0b6, 0.45 * max(0, n.x) * (1 - min(1, abs(q.z - 0.62) / 0.3))), 0.84 + 0.26 * grain(q, 0.05))
    skin(m, legs, (-0.34, -0.22, 0.02), (0.34, 0.22, 0.96), 0.007 if full else 0.012, 640 if full else 126, "matte", denim, relax=0 if full else 3, hide=shirt)
    for s in (1, -1):
        arm(m, p, s, TONE, 170 if full else 26, full, start=0.76, thick=0.92)
        along = (p.wrist[s] - p.elbow[s]).normalized() + Vector((0.10, 0, -0.25))
        hand(m, s, p.wrist[s], along, (1, -s * 0.35, 0.1), TONE, 215 if full else 26, full)
        shoe(m, p, s, 230 if full else 34, full, 0xc9c5ba, SOLE, "trainer")
    # Backpack: the bag, a front pocket, straps over the shoulders and a loop on top.
    bag = lambda q, n: shade(PACK, 0.85 + 0.35 * grain(q, 0.06))
    pack = join(0.02, slab((-0.195, 0, 1.225), (0.075, 0.142, 0.205), 0.060), ball((-0.18, 0, 1.36), (0.075, 0.125, 0.085)))
    skin(m, pack, (-0.30, -0.18, 0.99), (-0.06, 0.18, 1.48), 0.007 if full else 0.014, 330 if full else 60, "matte", bag, hide=shirt)
    pocket = slab((-0.272, 0, 1.145), (0.040, 0.108, 0.100), 0.030)
    skin(m, pocket, (-0.33, -0.14, 1.03), (-0.2, 0.14, 1.27), 0.007 if full else 0.013, 110 if full else 20, "matte", TRIM, hide=pack)
    if not full:
        for s in (1, -1):
            way = [onto(grown(shirt, 0.022), (0, s * 0.10, z), (x, 0, u)) for x, z, u in [(-0.6, 1.36, 1), (0.05, 1.36, 1), (0.8, 1.34, 0.6), (1, 1.27, 0), (1, 1.10, 0)]]
            for a, b in zip(way, way[1:]):
                w = Vector((0, 0.024, 0))
                m.face([a - w, b - w, b + w, a + w], "matte", PACK)
        return scaled(m, 0.975)
    strap = common(grown(shirt, 0.012), mirrored(slab((0.02, 0.098, 1.30), (0.13, 0.022, 0.205), 0.004)))
    skin(m, strap, (-0.13, -0.14, 1.09), (0.17, 0.14, 1.53), 0.005, 220, "matte", bag, hide=shirt)
    zip_ = [onto(grown(pack, 0.001), (-0.15, y, z), (-1, 0, u)) for y, z, u in [(-0.125, 1.18, 0), (-0.115, 1.29, 0), (-0.07, 1.34, 0.1), (0, 1.355, 0.1), (0.07, 1.34, 0.1), (0.115, 1.29, 0), (0.125, 1.18, 0)]]
    m.sweep(zip_, 0.004, "matte", TRIM, sides=3)
    m.sweep([(-0.150, -0.035, 1.42), (-0.150, -0.026, 1.470), (-0.150, 0.026, 1.470), (-0.150, 0.035, 1.42)], 0.007, "matte", PACK, sides=4)
    return scaled(m, 0.975)


def plain():
    p = Pose(wide=0.172, stride=0.85, arms=1.05, hip=0.084)
    rows = [(0.90, -0.004, 0, 0.128, 0.168), (1.18, 0.002, 0, 0.124, 0.160), (1.37, -0.012, 0, 0.108, 0.156), (1.462, -0.024, 0, 0.068, 0.070)]
    m = sketch(p, TONE, HAIR, rows, 0.84, JEANS, 0xc9c5ba, sleeve_r=0.066, tall=0.018)
    pipe(m, [oval((-0.195, 0, z), a, b, 6, math.pi / 6) for z, a, b in [(1.03, 0.075, 0.130), (1.30, 0.085, 0.145), (1.43, 0.055, 0.095)]], "matte", PACK, (True, True))
    m.box((-0.272, 0, 1.145), (0.075, 0.21, 0.19), "matte", TRIM)
    for s in (1, -1):
        way = [(-0.09, 1.478), (0.050, 1.460), (0.120, 1.34), (0.140, 1.12)]
        for (x0, z0), (x1, z1) in zip(way, way[1:]):
            m.face([(x0, s * 0.095 - 0.024, z0), (x1, s * 0.095 - 0.024, z1), (x1, s * 0.095 + 0.024, z1), (x0, s * 0.095 + 0.024, z0)], "matte", PACK)
    return scaled(m, 0.975)


if __name__ == "__main__":
    f = far([(0.90, 0.12, 0.155), (1.45, 0.095, 0.155)], JEANS, TONE, HAIR)
    pipe(f, [[(-0.28, -0.13, z), (-0.28, 0.13, z), (-0.10, 0.13, z), (-0.10, -0.13, z)] for z in (1.03, 1.42)], "matte", PACK)
    save("life", "person_4", close=youth(True).occlude(0.45, reach=0.30), near=plain().occlude(0.42, reach=0.30), smooth=70, far=scaled(f, 0.975))
