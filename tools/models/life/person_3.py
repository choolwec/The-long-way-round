"""A woman dressed for the office, with a bag on her shoulder and her braids in a bun."""
from people import *

TONE, SKIRT, SHOES, BAG = 0xa57251, 0x36405a, 0x1c1a1d, 0x8a5730
H = (0.024, 1.624)


def woman(full):
    m, p = Kit(), Pose(wide=0.158, stride=0.62, arms=0.8, hip=0.078)
    # The left hand holds the strap.
    p.elbow[1], p.wrist[1] = Vector((-0.050, 0.262, 1.120)), Vector((0.115, 0.215, 1.225))
    x, z = H
    hair = join(0.012, crop(H, 0.009 if full else 0.014, 0.004, 0.022), ball((x - 0.112, 0, z + 0.070), (0.046, 0.052, 0.050)))
    head(m, H, TONE, 790 if full else 88, full, woman=True, hide=grown(hair, -0.004))

    def braids(q, n):
        if q.x < x - 0.085:
            return shade(HAIR, 1.6 if math.sin(math.atan2(q.z - z - 0.07, q.y) * 5 + (q.x - x) * 160) > 0 else 0.8)
        return shade(HAIR, 0.8 + 0.7 * grain(q, 0.015))
    skin(m, hair, (x - 0.18, -0.11, z - 0.1), (x + 0.12, 0.11, z + 0.17), 0.004 if full else 0.007, 470 if full else 62, "matte", braids, hide=ball((x - 0.012, 0, z + 0.035), (0.088, 0.068, 0.080)))
    if full:
        for s in (1, -1):
            egg(m, (x - 0.002, s * 0.086, z - 0.036), (0.006, 0.004, 0.011), "metal", 0xd2a640, sides=5, rings=4)

    body = torso([(0.98, 0.0, 0, 0.112, 0.142), (1.06, 0.004, 0, 0.106, 0.126), (1.13, 0.004, 0, 0.104, 0.122), (1.26, 0.0, 0, 0.110, 0.140), (1.36, -0.012, 0, 0.100, 0.142), (1.42, -0.022, 0, 0.076, 0.096), (1.455, -0.024, 0, 0.066, 0.070)], p, slope=0.046)
    blouse = join(0.05, body, bust(p), *[sleeve(p, s, 1.35, (0.052, 0.054, 0.056) if full else (0.052, 0.050, 0.048)) for s in (1, -1)])
    if full:
        blouse = rumple(blouse, 0.045, 0.004, 1)
    skin(m, common(blouse, above(1.018)), (-0.25, -0.34, 0.99), (0.25, 0.36, 1.48), 0.006 if full else 0.010, 840 if full else 180, "body", lambda q, n: shade(0xffffff, 0.92 + 0.08 * grain(q, 0.07) - 0.10 * max(0, -n.z)))
    if full:
        collar(m, blouse, H, 190, open=0.018)
    # A pencil skirt to the knee.
    pencil = stack([(0.50, 0.012, 0, 0.125, 0.140), (0.60, 0.008, 0, 0.128, 0.150), (0.74, 0.0, 0, 0.132, 0.166), (0.87, -0.010, 0, 0.134, 0.172), (0.96, -0.004, 0, 0.120, 0.154), (1.035, 0.002, 0, 0.110, 0.132)], 2.2)
    if full:
        pencil = rumple(pencil, 0.07, 0.004, 3, 0.25)
    skin(m, pencil, (-0.2, -0.22, 0.49), (0.2, 0.22, 1.05), 0.007 if full else 0.013, 330 if full else 60, "matte", lambda q, n: shade(SKIRT, 0.88 + 0.24 * grain(q, 0.08)))
    for s in (1, -1):
        leg(m, p, s, TONE, 150 if full else 22, full, top=0.56, thick=0.92)
        shoe(m, p, s, 170 if full else 22, full, SHOES, SHOES, "court", TONE, 0.92)
    hand(m, -1, p.wrist[-1], (p.wrist[-1] - p.elbow[-1]).normalized() + Vector((0.10, 0, -0.25)), (1, 0.35, 0.1), TONE, 210 if full else 24, full, size=0.93)
    for s in (1, -1):
        a, b = p.elbow[s], p.wrist[s]
        skin(m, limb([a.lerp(b, 0.24), a.lerp(b, 0.6), a.lerp(b, 1.06)], [0.030, 0.031, 0.0245]), a.lerp(b, 0.5) - Vector((0.2, 0.2, 0.2)), a.lerp(b, 0.5) + Vector((0.2, 0.2, 0.2)), 0.005 if full else 0.008, 70 if full else 14, "matte", skin_of(TONE))
    hand(m, 1, p.wrist[1], (0.15, -0.75, 0.55), (-0.2, 0.5, 0.9), TONE, 200 if full else 20, full, grip=0.8, size=0.93)
    # The bag and its strap, over the left shoulder.
    grey = lambda q, n: shade(BAG, 0.85 + 0.3 * grain(q, 0.05))
    bag = slab((-0.045, 0.232, 0.875), (0.150, 0.052, 0.112), 0.030)
    bag = join(0.01, bag, slab((-0.045, 0.268, 0.905), (0.146, 0.022, 0.070), 0.012))
    skin(m, bag, (-0.22, 0.15, 0.74), (0.13, 0.31, 1.01), 0.006 if full else 0.012, 230 if full else 36, "matte", grey)
    loop = [(0.075, 0.228, 0.965), (0.105, 0.205, 1.12), (0.108, 0.158, 1.27), (0.055, 0.130, 1.405), (-0.02, 0.124, 1.446), (-0.085, 0.140, 1.40), (-0.140, 0.180, 1.25), (-0.165, 0.226, 1.08), (-0.160, 0.230, 0.965)]
    m.sweep(loop, 0.0085 if full else 0.012, "matte", shade(BAG, 0.75), sides=5 if full else 3)
    if full:
        m.box((-0.045, 0.292, 0.862), (0.034, 0.006, 0.022), "metal", 0xc9ab62, bevel=0.002, steps=1)
    return scaled(m, 0.975)


def plain():
    p = Pose(wide=0.158, stride=0.62, arms=0.8, hip=0.078)
    p.elbow[1], p.wrist[1] = Vector((-0.050, 0.262, 1.120)), Vector((0.115, 0.215, 1.225))
    rows = [(1.01, 0.0, 0, 0.114, 0.136), (1.26, 0.012, 0, 0.126, 0.144), (1.39, -0.014, 0, 0.096, 0.130), (1.455, -0.024, 0, 0.068, 0.074)]

    def lower(m):
        pipe(m, [oval((x, 0, z), a, b, 6, math.pi / 6) for z, x, a, b in [(0.50, 0.012, 0.130, 0.145), (0.82, -0.006, 0.136, 0.172), (1.035, 0.002, 0.112, 0.138)]], "matte", SKIRT, (True, True))
        for s in (1, -1):
            a, b, c = p.hip[s].lerp(p.knee[s], 0.80), p.knee[s], p.ankle[s]
            rod(m, [a, b.lerp(c, 0.25), c], [0.052, 0.052, 0.034], "matte", TONE)
        x, z = H
        rod(m, [(x - 0.080, 0, z + 0.072), (x - 0.115, 0, z + 0.075), (x - 0.160, 0, z + 0.073)], [0.030, 0.052, 0.0], "matte", HAIR, 4)
        m.box((-0.045, 0.240, 0.875), (0.29, 0.105, 0.22), "matte", BAG)
        # The strap.
        for a, b in (((0.090, 0.190, 1.27), (0.075, 0.232, 0.98)), ((0.0, 0.130, 1.455), (0.090, 0.190, 1.27)), ((-0.140, 0.195, 1.25), (-0.155, 0.232, 0.98)), ((0.0, 0.130, 1.455), (-0.140, 0.195, 1.25))):
            w = Vector((0.014, 0, 0))
            m.face([Vector(a) - w, Vector(a) + w, Vector(b) + w, Vector(b) - w][::-1], "matte", shade(BAG, 0.75), both=True)
    return scaled(sketch(p, TONE, HAIR, rows, 1.35, lower, SHOES), 0.975)


if __name__ == "__main__":
    f = far([(1.0, 0.112, 0.13), (1.43, 0.09, 0.145)], SKIRT, TONE, HAIR, skirt=[(0.50, 0.130, 0.150), (1.01, 0.120, 0.150)], shins=0.52)
    save("life", "person_3", close=woman(True).occlude(0.45, reach=0.30), near=plain().occlude(0.42, reach=0.30), smooth=70, far=scaled(f, 0.975))
