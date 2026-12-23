"""A young man in a T-shirt and shorts. The fifth person: with five, the game's way of choosing gives one football team
this one and the other team `person`, where four gave them handbags and backpacks."""
from people import *

TONE, SHORTS, SHOES, SOCKS = 0x8a583b, 0x39415c, 0xb9b3a6, 0xc9c4b8
H = (0.024, 1.624)


def player(full):
    m, p = Kit(), Pose(wide=0.176, stride=0.9, arms=1.2, hip=0.086)
    hair = dict(thick=0.004 if full else 0.011, line=0.024)
    head(m, H, TONE, 800 if full else 92, full, hide=grown(crop(H, **hair), -0.004))
    short_hair(m, H, 260 if full else 44, full, TONE, fade=0.055, **hair)

    body = torso([(0.91, -0.004, 0, 0.122, 0.160), (0.99, 0.0, 0, 0.120, 0.156), (1.08, 0.002, 0, 0.117, 0.152), (1.18, 0.002, 0, 0.118, 0.158), (1.29, -0.002, 0, 0.120, 0.166), (1.37, -0.012, 0, 0.108, 0.156), (1.43, -0.022, 0, 0.080, 0.100), (1.462, -0.024, 0, 0.068, 0.070)], p)
    shirt = join(0.05, body, *[sleeve(p, s, 0.72, (0.054, 0.060, 0.062), flare=0.003) for s in (1, -1)])
    if full:
        shirt = rumple(shirt, 0.05, 0.007, 3)
    skin(m, shirt, (-0.26, -0.34, 0.90), (0.25, 0.34, 1.48), 0.006 if full else 0.012, 860 if full else 156, "body", lambda q, n: shade(0xffffff, 0.92 + 0.08 * grain(q, 0.07) - 0.12 * max(0, -n.z)))
    # Loose shorts to just above the knee.
    parts = []
    for s in (1, -1):
        a, b = p.hip[s], p.knee[s]
        e = a.lerp(b, 0.80)
        parts.append(cut(limb([a + Vector((0, 0, -0.02)), a.lerp(b, 0.5), e + (b - a) * 0.1], [0.098, 0.096, 0.099], 0.04), beyond(e, b - a), k=0.004))
    seat = stack([(0.76, 0.0, 0, 0.05, 0.11), (0.85, -0.006, 0, 0.106, 0.154), (0.94, -0.008, 0, 0.114, 0.152), (1.0, 0, 0, 0.106, 0.140)], 2.3)
    shorts = common(join(0.05, seat, join(0.02, *parts)), beyond((0, 0, 0.945), (0, 0, -1)))
    if full:
        shorts = rumple(shorts, 0.05, 0.005, 1)
    skin(m, shorts, (-0.25, -0.24, 0.48), (0.28, 0.24, 0.96), 0.007 if full else 0.012, 420 if full else 90, "matte", lambda q, n: shade(SHORTS, 0.85 + 0.25 * grain(q, 0.06)), relax=0 if full else 2, hide=shirt)
    for s in (1, -1):
        leg(m, p, s, TONE, 260 if full else 34, full, top=0.62, thick=1.02, hide=shorts)
        shoe(m, p, s, 240 if full else 34, full, SHOES, 0x3a3a3c, "trainer")
        if full:
            v = (p.ankle[s] - p.knee[s]).normalized()
            m.tube(p.ankle[s] - v * 0.075, p.ankle[s] + v * 0.02, 0.0385, "matte", SOCKS, sides=12, r2=0.037)
        arm(m, p, s, TONE, 190 if full else 28, full, start=0.62)
        along = (p.wrist[s] - p.elbow[s]).normalized() + Vector((0.10, 0, -0.25))
        hand(m, s, p.wrist[s], along, (1, -s * 0.35, 0.1), TONE, 215 if full else 26, full)
    return scaled(m, 0.985)


def plain():
    p = Pose(wide=0.176, stride=0.9, arms=1.2, hip=0.086)
    rows = [(0.91, -0.004, 0, 0.126, 0.164), (1.18, 0.002, 0, 0.122, 0.162), (1.37, -0.012, 0, 0.110, 0.160), (1.462, -0.024, 0, 0.068, 0.070)]

    def lower(m):
        pipe(m, [oval((-0.002, 0, 0.78), 0.104, 0.168, 6, math.pi / 6), oval((-0.004, 0, 0.95), 0.118, 0.158, 6, math.pi / 6)], "matte", SHORTS)
        for s in (1, -1):
            a, b, c = p.hip[s], p.knee[s], p.ankle[s]
            e = a.lerp(b, 0.80)
            rod(m, [a, e], [0.100, 0.104], "matte", shade(SHORTS, 0.95), 4, math.pi / 4, (False, True))
            rod(m, [a.lerp(b, 0.75), b.lerp(c, 0.25), c], [0.060, 0.056, 0.038], "matte", TONE)
    return scaled(sketch(p, TONE, HAIR, rows, 0.72, lower, SHOES), 0.985)


if __name__ == "__main__":
    f = far([(0.94, 0.120, 0.155), (1.45, 0.095, 0.155)], SHORTS, TONE, HAIR, skirt=[(0.52, 0.130, 0.170), (0.95, 0.118, 0.158)], shins=0.55)
    save("life", "person_5", close=player(True).occlude(0.45, reach=0.30), near=plain().occlude(0.42, reach=0.30), smooth=70, far=scaled(f, 0.985))
