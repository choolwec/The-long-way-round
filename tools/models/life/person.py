"""A man in a short-sleeved shirt and trousers. Replaces the built-in person, with person_2, person_3 and person_4."""
from people import *

TONE, TROUSERS, SHOES = 0x986446, 0x4a4f5c, 0x2a1d16
H = (0.024, 1.624)
ROWS = [(0.99, 0.0, 0, 0.120, 0.154), (1.29, -0.002, 0, 0.127, 0.174), (1.40, -0.016, 0, 0.100, 0.150), (1.468, -0.024, 0, 0.066, 0.068)]


def man(full):
    m, p = Kit(), Pose(stride=0.8, arms=0.9)
    head(m, H, TONE, 860 if full else 96, full, hide=grown(crop(H, 0.006 if full else 0.012), -0.004))
    short_hair(m, H, 300 if full else 44, full, TONE, thick=0.006 if full else 0.012)

    body = torso([(0.99, 0.0, 0, 0.115, 0.150), (1.06, 0.004, 0, 0.118, 0.152), (1.18, 0.004, 0, 0.122, 0.162), (1.29, -0.002, 0, 0.126, 0.172), (1.37, -0.012, 0, 0.112, 0.160), (1.43, -0.022, 0, 0.082, 0.105), (1.468, -0.024, 0, 0.066, 0.068)], p)
    shirt = join(0.055, body, *[sleeve(p, s, 0.80, (0.055, 0.058, 0.060)) for s in (1, -1)])
    shirt = rumple(shirt, 0.042, 0.0045 if full else 0.0)
    cloth = lambda q, n: shade(0xffffff, 0.90 + 0.10 * grain(q, 0.07) - 0.10 * max(0, -n.z))
    skin(m, common(shirt, above(1.005)), (-0.25, -0.33, 0.98), (0.25, 0.33, 1.49), 0.006 if full else 0.012, 820 if full else 150, "body", cloth)
    if full:
        # Collar, front band, buttons and a pocket.
        collar(m, shirt, H, 230)
        band = common(grown(shirt, 0.0035), slab((0.12, 0, 1.22), (0.12, 0.015, 0.225), 0.0))
        skin(m, band, (0, -0.03, 0.98), (0.2, 0.03, 1.46), 0.005, 90, "body", 0xf4f4f4, hide=shirt)
        pocket = common(grown(shirt, 0.004), slab((0.12, 0.085, 1.285), (0.10, 0.043, 0.052), 0.004))
        skin(m, pocket, (0, 0.02, 1.2), (0.2, 0.14, 1.36), 0.005, 70, "body", 0xf6f6f6, hide=shirt)
        for z in (1.40, 1.32, 1.24, 1.16, 1.08):
            egg(m, onto(grown(shirt, 0.0035), (0, 0, z), (1, 0, 0)), (0.003, 0.006, 0.006), "matte", 0xd8d2c4, sides=5, rings=3)
    legs = trousers(p)
    if full:
        legs = rumple(legs, 0.055, 0.004, 2)
    drill = lambda q, n: shade(mix(TROUSERS, 0x7a6a58, 0.35 * max(0, 1 - q.z / 0.30)), 0.86 + 0.22 * grain(q, 0.06))
    skin(m, legs, (-0.32, -0.22, 0.02), (0.32, 0.22, 1.03), 0.007 if full else 0.012, 680 if full else 130, "matte", drill, relax=0 if full else 3)
    belt = common(grown(stack([(0.98, 0, 0, 0.118, 0.154), (1.03, 0, 0, 0.118, 0.154)], 2.35), 0.002), slab((0, 0, 1.006), (0.3, 0.3, 0.017)))
    if full:
        skin(m, belt, (-0.15, -0.2, 0.98), (0.15, 0.2, 1.04), 0.006, 130, "matte", 0x2b1c14)
        m.box((0.122, 0, 1.006), (0.008, 0.045, 0.036), "metal", 0xb9ab86, bevel=0.002, steps=1)
    for s in (1, -1):
        arm(m, p, s, TONE, 190 if full else 26, full, start=0.72)
        along = (p.wrist[s] - p.elbow[s]).normalized() + Vector((0.10, 0, -0.25))
        hand(m, s, p.wrist[s], along, (1, -s * 0.35, 0.1), TONE, 225 if full else 26, full)
        shoe(m, p, s, 210 if full else 34, full, SHOES)
    return m


if __name__ == "__main__":
    save("life", "person", close=man(True).occlude(0.45, reach=0.30), near=sketch(Pose(stride=0.8, arms=0.9), TONE, HAIR, ROWS, 0.80, TROUSERS, SHOES).occlude(0.42, reach=0.30), smooth=70,
         far=far([(0.98, 0.115, 0.15), (1.45, 0.095, 0.165)], TROUSERS, TONE, HAIR))
