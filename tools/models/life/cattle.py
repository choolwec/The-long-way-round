"""The cattle of the plains: lean, humped at the shoulder, with long lyre horns. Facing +x."""
from flesh import *

HORN, TIP, HOOF, NOSE = 0xd9cdb2, 0x3a322b, 0x2c2622, 0x3b2f2c


def cow(full, poll=(1.00, 0, 1.27), pitch=0.88, step=0.07, pied=None, points=0.62, udder=True, hump=0.11, spread=1.0):
    """`poll` is the top of the head and `pitch` how far the face looks down. `pied` gives white patches from its number."""
    m = Kit()
    poll = Vector(poll)
    turn = Euler((0, pitch, 0)).to_matrix()
    trunk = stack([(-0.84, 0, 1.06, 0.07, 0.10), (-0.72, 0, 1.00, 0.200, 0.235), (-0.45, 0, 0.965, 0.250, 0.285), (-0.10, 0, 0.930, 0.285, 0.320), (0.25, 0, 0.930, 0.250, 0.325), (0.50, 0, 0.955, 0.195, 0.300), (0.70, 0, 0.98, 0.09, 0.17)], 2.15, axis=0)
    trunk = join(0.10, trunk, mirrored(ball((-0.52, 0.150, 1.185), 0.075)), mirrored(ball((-0.80, 0.075, 1.130), 0.050)), ball((0.40, 0, 1.265), (0.19, 0.075, hump)))
    # Neck and dewlap.
    a, b = Vector((0.46, 0, 1.07)), poll + turn @ Vector((-0.02, 0, -0.045))
    mid = a.lerp(b, 0.5) + Vector((0, 0, 0.02))
    neck = limb([a, mid, b], [0.200, 0.135, 0.100], 0.05)
    down = Vector((0.35, 0, -1)).normalized() if poll.z > 0.9 else Vector((-0.2, 0, -1)).normalized()
    fold = limb([a.lerp(b, 0.92) + down * 0.075, a.lerp(b, 0.62) + down * 0.150, a.lerp(b, 0.30) + down * 0.255, Vector((0.50, 0, 0.690))], [0.040, 0.075, 0.105, 0.080], 0.08)
    flap = lambda p: fold(p * np.array((1, 3.4, 1), np.float32)) * 0.6
    # The face, along its own axis.
    face = join(0.05, ball((0.035, 0, -0.045), (0.115, 0.098, 0.090)), cone((0.06, 0, -0.055), (0.335, 0, -0.050), 0.086, 0.056), ball((0.335, 0, -0.052), (0.055, 0.068, 0.058)), mirrored(ball((0.10, 0.066, -0.015), 0.030)))
    f = join(0.09, trunk, neck)
    f = join(0.045, f, flap)
    # Legs: the front pair a little apart, the hind pair the other way.
    feet = []
    legs = []
    for s in (1, -1):
        d = step * s
        fore = [Vector((0.44, s * 0.135, 0.82)), Vector((0.44 + d * 0.3, s * 0.140, 0.62)), Vector((0.455 + d * 0.8, s * 0.130, 0.385)), Vector((0.44 + d, s * 0.130, 0.125))]
        hind = [Vector((-0.56, s * 0.130, 0.93)), Vector((-0.45 - d * 0.4, s * 0.165, 0.70)), Vector((-0.69 - d * 0.8, s * 0.135, 0.455)), Vector((-0.645 - d, s * 0.130, 0.125))]
        legs += [join(0.03, limb(fore, [0.135, 0.088, 0.054, 0.037], 0.05), ball(tuple(fore[2]), 0.056)), join(0.03, limb(hind, [0.195, 0.120, 0.050, 0.038], 0.06), ball(tuple(hind[2]), 0.052))]
        feet += [fore[3], hind[3]]
    f = join(0.08, f, join(0.0, *legs))
    hooves = [limb([p, p + Vector((0.020, 0, -0.060)), p + Vector((0.040, 0, -0.115))], [0.038, 0.044, 0.052], 0.02) for p in feet]
    f = join(0.03, f, join(0.0, *hooves))
    head = placed(face, tuple(poll), turn)
    f = join(0.05, f, head)
    f = common(f, beyond((0, 0, 0.0), (0, 0, 1)))

    inv = turn.transposed()

    def colour(p, n):
        """The hide, darker on the face, the legs and the hump; the nose and hooves are black."""
        q = inv @ (p - poll)
        k = 1.0 - 0.26 * grain((p.x, p.y, p.z * 0.6), 0.20, 5) + 0.08 * grain(p, 0.05) - 0.10 * max(0, 1 - abs(p.y) / 0.05) * (p.z > 1.1)
        dark = max(0.0, 1.25 - p.z / 0.50) if q.x < 0.05 or p.x < 0.9 else 0.0
        if p.x > poll.x - 0.15 and p.z < poll.z + 0.1:
            dark = max(dark, min(1, q.x / 0.30))
        dark = max(dark, 0.8 * max(0, 1 - abs(p.x - 0.42) / 0.25) * max(0, (p.z - 1.18) / 0.15))
        c = shade(0xffffff, k * (1 - (1 - points) * min(1, dark)))
        return c
    skin(m, f, (-1.0, -0.36, 0.0), (1.55, 0.36, 1.45), 0.014 if full else 0.022, 3300 if full else 470, "body", colour)
    m.bm.faces.ensure_lookup_table()
    for g in m.bm.faces:
        c = g.calc_center_median()
        q = inv @ (c - poll)
        special = None
        if c.z < 0.075 and g.normal.z > -2:
            special = HOOF
        elif q.x > 0.345 and abs(q.y) < 0.09 and abs(q.z) < 0.16 and c.x > 0.9:
            special = NOSE
        elif pied is not None:
            z = grain((c.x, c.y * 0.6, c.z * 0.8), 0.34, pied) + 0.18 * max(0, 0.75 - c.z) / 0.5
            blaze = abs(q.y) < 0.030 and q.z > 0.0 and 0.05 < q.x and c.x > 0.9
            if z > 0.60 or blaze or 0.10 < c.z < 0.30:
                special = shade(0xded5c4, 0.95 + 0.08 * grain(c, 0.1) - 0.18 * max(0, 0.5 - c.z))
        if special is not None:
            g.material_index = MATS.index("matte")
            for l in g.loops:
                l[m.col] = (*rgb(special), 1.0)
    # Horns, ears, eyes, tail and udder.
    at = lambda v: poll + turn @ Vector(v)
    # Horns keep upright whatever the head does, but lean with it a little.
    lean = Euler((0, pitch * 0.28, 0)).to_matrix()
    for s in (1, -1):
        root = at((0.0, s * 0.070, 0.015))
        path = [(0, 0, 0), (0.00, 0.085, 0.025), (0.03, 0.195, 0.085), (0.05, 0.270, 0.200), (0.04, 0.285, 0.330), (-0.02, 0.250, 0.450), (-0.05, 0.215, 0.520)]
        rs = [0.036, 0.035, 0.031, 0.026, 0.019, 0.011, 0.003]
        if not full:
            path, rs = [path[i] for i in (0, 2, 4, 6)], [0.040, 0.034, 0.022, 0.003]
        path = [root + lean @ Vector((x, s * y * spread, z)) for x, y, z in path]
        first = len(m.bm.faces)
        m.sweep(path, rs, "matte", HORN, sides=8 if full else 3)
        tint(m, first, lambda p, n: mix(shade(HORN, 0.9 + 0.2 * grain(p, 0.05)), TIP, ((p - root).length - 0.36) / 0.16))
        ear = ball((0, 0, 0), (0.105, 0.042, 0.018) if full else (0.11, 0.05, 0.022))
        axis = lean @ Vector((-0.25, s * 1.0, -0.32))
        e = placed(ear, tuple(at((0.005, s * 0.095, -0.030)) + axis.normalized() * 0.09), frame(axis, (1, 0, 0.6)))
        c = at((0, s * 0.18, 0))
        skin(m, e, c - Vector((0.2, 0.2, 0.25)), c + Vector((0.2, 0.2, 0.2)), 0.008 if full else 0.012, 70 if full else 10, "body", shade(0xffffff, points + 0.1))
        if full:
            egg(m, at((0.115, s * 0.086, -0.012)), (0.020, 0.012, 0.016), "matte", 0x120d0a, turn=(0, pitch, 0), sides=8, rings=4)
            egg(m, at((0.372, s * 0.030, -0.030)), (0.014, 0.012, 0.010), "matte", 0x0f0b0a, turn=(0, pitch, 0), sides=6, rings=3)
    tail = [(-0.835, 0, 1.165), (-0.905, 0.005, 1.10), (-0.925, 0.015, 0.90), (-0.905, 0.030, 0.66), (-0.890, 0.035, 0.52)]
    m.sweep(tail if full else tail[::2], [0.034, 0.028, 0.021, 0.016, 0.015] if full else [0.036, 0.022, 0.018], "body", shade(0xffffff, 0.8), sides=6 if full else 3)
    brush = limb([(-0.890, 0.035, 0.54), (-0.888, 0.038, 0.42), (-0.880, 0.040, 0.29)], [0.016, 0.034, 0.010], 0.02)
    skin(m, brush, (-1.0, -0.05, 0.22), (-0.8, 0.12, 0.60), 0.008 if full else 0.012, 80 if full else 12, "matte", 0x211a16)
    if udder:
        bag = join(0.03, ball((-0.40, 0, 0.645), (0.140, 0.110, 0.075)), *([mirrored(cone((x, 0.045, 0.60), (x, 0.050, 0.540), 0.017, 0.012)) for x in (-0.45, -0.35)] if full else []))
        skin(m, bag, (-0.6, -0.15, 0.5), (-0.2, 0.15, 0.75), 0.008 if full else 0.02, 130 if full else 16, "matte", lambda p, n: shade(0xb08a76, 0.9 + 0.15 * grain(p, 0.05)), hide=trunk)
    return m


def far_cow(poll=(1.00, 0, 1.27), pitch=0.88, pied=False, points=0.62, spread=1.0):
    m = Kit()
    poll = Vector(poll)
    ring = lambda x, z, b, h: [(x, 0, z + h), (x, b, z + h * 0.25), (x, b * 0.75, z - h), (x, -b * 0.75, z - h), (x, -b, z + h * 0.25)]
    rows = [(-0.86, 1.03, 0.13, 0.17), (-0.55, 0.95, 0.27, 0.31), (0.05, 0.92, 0.30, 0.34), (0.42, 1.00, 0.24, 0.36), (0.66, 0.98, 0.12, 0.20)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        m.loft([ring(*a), ring(*b)], "matte" if pied and i == 3 else "body", 0xd9d0c0 if pied and i == 3 else shade(0xffffff, 0.92), caps=False)
    m.face(ring(*rows[0])[::-1], "body", shade(0xffffff, 0.75))
    m.face(ring(*rows[-1]), "body", shade(0xffffff, 0.8))
    for x, y in [(0.50, 0.13), (0.40, -0.13), (-0.70, 0.13), (-0.58, -0.13)]:
        m.tube((x * 0.92, y, 0.75), (x, y, 0.0), 0.075, "matte" if pied else "body", 0xb9b0a2 if pied else shade(0xffffff, points), sides=3, r2=0.045, caps=False)
    turn = Euler((0, pitch, 0)).to_matrix()
    end = poll + turn @ Vector((0.38, 0, -0.05))
    m.tube((0.45, 0, 1.08), poll - Vector((0, 0, 0.05)), 0.20, "body", shade(0xffffff, 0.88), sides=4, r2=0.11, caps=False)
    m.tube(poll - Vector((0.06, 0, 0.02)), end, 0.115, "body", shade(0xffffff, points), sides=4, r2=0.065)
    lean = Euler((0, pitch * 0.28, 0)).to_matrix()
    for s in (1, -1):
        p = [poll + lean @ Vector((x, s * y * spread, z)) for x, y, z in [(0, 0.05, 0.0), (0.02, 0.29, 0.10), (0.05, 0.30, 0.17), (-0.05, 0.27, 0.50)]]
        m.face([p[0], p[1], p[2]], "matte", HORN, both=True)
        m.face([p[1], p[3], p[2]], "matte", HORN, both=True)
    return m
