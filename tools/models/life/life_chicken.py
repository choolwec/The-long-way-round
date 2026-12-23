"""A village hen, her feathers in the colour the game gives her. A prop: small, so place her only near the camera."""
from flesh import *

COMB, BEAK, LEG = 0xb8281e, 0xd6a038, 0xc79a3c


def hen(full):
    m = Kit()
    trunk = ball((-0.010, 0, 0.190), (0.120, 0.074, 0.078), Euler((0, -0.25, 0)).to_matrix())
    f = join(0.05, trunk, limb([(0.065, 0, 0.215), (0.105, 0, 0.275), (0.122, 0, 0.330)], [0.056, 0.036, 0.024], 0.03))
    f = join(0.012, f, ball((0.128, 0, 0.342), (0.027, 0.021, 0.022)))
    # Tail feathers in an upright fan.
    fan = join(0.004, *[cone((-0.085, 0, 0.215), (-0.085 - 0.120 * math.cos(a), 0.0, 0.215 + 0.120 * math.sin(a)), 0.026, 0.017) for a in (0.35, 0.65, 0.95, 1.25)])
    fan = common(fan, lambda p: np.abs(p[:, 1]) - 0.020 + 0.07 * np.clip(-p[:, 0] - 0.09, 0, 0.2))
    f = join(0.03, f, fan)
    wing = mirrored(ball((-0.025, 0.066, 0.195), (0.090, 0.017, 0.046), Euler((0, -0.12, 0)).to_matrix()))
    f = join(0.006, f, wing)

    def colour(p, n):
        # Dark barred feathers; the neck is golden, the tail nearly black.
        bar = 0.5 + 0.5 * math.sin((p.x * 1.0 + p.z * 0.6) * 260 + 5 * grain(p, 0.03))
        c = shade(0xffffff, 0.72 + 0.28 * bar if full else 0.86)
        if p.z > 0.255 and p.x > 0.04:
            c = mix(c, 0xe9b868, 0.6)
        return mix(c, 0x24262a, 0.85 * max(0, min(1, (-p.x - 0.100) / 0.05)))
    skin(m, f, (-0.24, -0.1, 0.09), (0.17, 0.1, 0.39), 0.0032 if full else 0.0055, 1100 if full else 210, "body", colour)
    m.tube((0.148, 0, 0.342), (0.176, 0, 0.334), 0.010, "matte", BEAK, sides=5 if full else 3, r2=0.001, caps=False)
    if full:
        comb = join(0.004, *[cone((x, 0, 0.360), (x - 0.004, 0, 0.360 + h), 0.008, 0.004) for x, h in ((0.112, 0.016), (0.124, 0.022), (0.137, 0.016))])
        comb = common(comb, lambda p: np.abs(p[:, 1]) - 0.0035)
        skin(m, comb, (0.09, -0.01, 0.345), (0.16, 0.01, 0.40), 0.002, 70, "matte", COMB)
        egg(m, (0.144, 0, 0.318), (0.007, 0.008, 0.012), "matte", COMB, sides=6, rings=4)
        for s in (1, -1):
            egg(m, (0.139, s * 0.0185, 0.347), (0.004, 0.003, 0.004), "matte", 0x120d0a, sides=6, rings=3)
    else:
        m.face([(0.100, 0, 0.358), (0.150, 0, 0.356), (0.124, 0, 0.386)], "matte", COMB, both=True)
    for s, d in ((1, 0.022), (-1, -0.014)):
        hip, foot = Vector((0.0, s * 0.032, 0.125)), Vector((0.004 + d, s * 0.036, 0.006))
        m.tube(hip, foot, 0.0075, "matte", LEG, sides=5 if full else 3, r2=0.0055, caps=False)
        for a in ((-0.5, 0.0, 0.5, math.pi) if full else (-0.4, 0.4)):
            m.tube(foot, foot + Vector((math.cos(a), math.sin(a), 0)) * (0.045 if abs(a) < 2 else 0.022), 0.0055, "matte", LEG, sides=4 if full else 3, r2=0.002, caps=False)
    return m


far = Kit()
ring = lambda x, z, b, h: [(x, 0, z + h), (x, b, z), (x, 0, z - h), (x, -b, z)]
far.loft([ring(-0.13, 0.20, 0.03, 0.05), ring(-0.01, 0.19, 0.08, 0.08), ring(0.10, 0.24, 0.035, 0.05)], "body", 0xd8d2c8)
far.tube((0.09, 0, 0.23), (0.13, 0, 0.36), 0.04, "body", 0xe0c090, sides=3, r2=0.02)
far.face([(-0.10, 0, 0.18), (-0.09, 0, 0.26), (-0.20, 0, 0.31), (-0.215, 0, 0.24)], "body", 0x3a3a3c, both=True)
far.face([(0.10, 0, 0.35), (0.15, 0, 0.35), (0.125, 0, 0.39)], "matte", COMB, both=True)
far.face([(-0.01, -0.03, 0.12), (0.02, -0.03, 0.12), (0.005, -0.03, 0)], "matte", LEG, both=True)
far.face([(-0.01, 0.03, 0.12), (0.02, 0.03, 0.12), (0.005, 0.03, 0)], "matte", LEG, both=True)
save("life", "life_chicken", close=hen(True).occlude(0.45, reach=0.12), near=hen(False).occlude(0.42, reach=0.12), far=far, smooth=65)
