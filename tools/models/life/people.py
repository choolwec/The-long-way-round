"""What the people have in common: heads, hands, limbs, shoes and clothes. Facing +x, left is +y.
`full` parts are for close; without it they are for the people in the ferry. `sketch` makes near and `far` the farthest,
both from as few faces as hold the outline, as people are drawn by the hundred."""
from flesh import *

HAIR = 0x17130f


class Pose:
    """An easy walking step, that also passes for standing. Places are for a figure of 1.75 m."""

    def __init__(self, wide=0.185, stride=1.0, arms=1.0, hip=0.088, out=0.0):
        s, a = stride, arms
        self.hip = {1: Vector((0.0, hip, 0.90)), -1: Vector((0.0, -hip, 0.90))}
        # The left leg is in front with its foot flat, the right one behind on the ball of the foot.
        self.knee = {1: Vector((0.115 * s, hip + 0.003, 0.495)), -1: Vector((-0.01 * s, -hip - 0.003, 0.49))}
        self.ankle = {1: Vector((0.17 * s, hip + 0.008, 0.085)), -1: Vector((-0.2 * s, -hip - 0.008, 0.085 + 0.045 * s))}
        self.foot = {1: (0.0, 0.10), -1: (0.33 * s, -0.12)}
        self.shoulder = {k: Vector((-0.014, k * wide, 1.383)) for k in (1, -1)}
        self.elbow = {1: Vector((-0.012 - 0.10 * a, wide + 0.052 + out, 1.13)), -1: Vector((0.02 + 0.03 * a, -wide - 0.052 - out, 1.125))}
        self.wrist = {1: Vector((0.01 - 0.09 * a, wide + 0.066 + out, 0.885)), -1: Vector((0.05 + 0.13 * a, -wide - 0.04 - out, 0.90))}


def far(shirt, legs, tone, hair, skirt=None, top=1.75, shins=None):
    """A whole figure in some thirty triangles, the arms taken in with the trunk. `shirt` is rows of (height, half depth, half width);
    a skirt likewise, instead of legs, or with `shins` below it from that height."""
    m = Kit()
    box = lambda z, a, b, x=0.0: [(x + a, -b, z), (x + a, b, z), (x - a, b, z), (x - a, -b, z)]
    (z0, a0, b0), (z1, a1, b1) = shirt[0], shirt[-1]
    pipe(m, [box(z0, a0, b0 + 0.028), box(z1, a1 * 0.9, b1 + 0.018)], "body", 0xe6e6e6, (False, True))
    if skirt:
        pipe(m, [box(*r) for r in skirt], "matte", legs)
    if shins or not skirt:
        for s in (1, -1):
            rod(m, [(0.0, s * 0.085, shins or z0), (0.14 * s - 0.01, s * 0.09, 0.0)], [0.060, 0.045] if shins else [0.095, 0.062], "matte", shade(tone if shins else legs, 0.9))
    ring = lambda z, a, b: [(a * 0.8, b, z), (-a, 0, z), (a * 0.8, -b, z)]
    pipe(m, [ring(top - 0.30, 0.065, 0.060), ring(top - 0.09, 0.115, 0.095), [(-0.01, 0, top + 0.02)]], "matte", [tone, hair])
    return m


def sketch(p, tone, hair, shirt, sleeves=0.80, lower=None, feet=0x2a1d16, wrap=0.0, at=(0.024, 1.624), sleeve_r=0.062, hands=True, tall=0.0):
    """A figure for near: its outline in about two hundred triangles, on the same joints as the full one.
    `shirt` is rows as for `torso`; `lower` adds what is worn below, or is a colour for trousers; `wrap` thickens the hair."""
    m = Kit()
    pipe(m, [oval((r[1], 0, r[0]), r[3], r[4], 6, math.pi / 6) for r in shirt], "body", lambda c: shade(0xffffff, 0.96))
    for s in (1, -1):
        a, b, c = p.shoulder[s], p.elbow[s], p.wrist[s]
        lean = Vector((0, -s * 0.070, 0.015))
        if sleeves <= 1:
            e = a.lerp(b, sleeves)
            rod(m, [a + lean, a.lerp(b, 0.25), e], [0.050, 0.066, sleeve_r], "body", shade(0xffffff, 0.94), 4, math.pi / 4, (True, True))
            way = [e, b, c]
            rs = [0.044, 0.042, 0.029]
        else:
            e = b.lerp(c, sleeves - 1)
            rod(m, [a + lean, a.lerp(b, 0.25), b, e], [0.050, 0.062, 0.054, 0.046], "body", shade(0xffffff, 0.94), 4, math.pi / 4, (True, True))
            way = [e, c]
            rs = [0.036, 0.029]
        if hands:
            d = (c - b).normalized() * 0.15 + Vector((0.02, 0, -0.03))
            rod(m, way + [c + d * 0.45, c + d], rs + [0.044, 0.018], "matte", tone, 3, 0.0, (False, True))
        else:
            rod(m, way, rs, "matte", tone, 3, 0.0, (False, True))
    if callable(lower):
        lower(m)
    elif lower is not None:
        top = max(shirt[0][0] + 0.02, 0.94)
        pipe(m, [oval((-0.002, 0, 0.80), 0.100, 0.165, 6, math.pi / 6), oval((-0.006, 0, 0.88), 0.118, 0.170, 6, math.pi / 6), oval((0, 0, top), 0.112, 0.150, 6, math.pi / 6)], "matte", lower)
        for s in (1, -1):
            a, b, c = p.hip[s], p.knee[s], p.ankle[s]
            rod(m, [a + Vector((0, 0, -0.03)), b, c + (c - b).normalized() * 0.03], [0.096, 0.076, 0.068], "matte", [shade(lower, 1.0), shade(lower, 0.92)], 4, math.pi / 4, (False, True))
    for s in (1, -1):
        if feet is not None:
            shoe_(m, p, s, feet)
    x, z = at
    k = 1 + wrap
    cap = lambda c: hair if c.z > z + 0.052 or c.x < x - 0.022 and c.z > z - 0.055 else tone
    pipe(m, [oval((x - 0.040, 0, 1.44), 0.055, 0.055, 6, math.pi / 6), oval((x - 0.004, 0, z - 0.070), 0.074, 0.056, 6, math.pi / 6), oval((x - 0.004, 0, z + 0.030), 0.099 * k, 0.079 * k, 6, math.pi / 6),
              oval((x - 0.016, 0, z + 0.092 + tall), 0.082 * k, 0.066 * k, 6, math.pi / 6), [(x - 0.022, 0, z + 0.133 + tall + wrap * 0.06)]], "matte", cap)
    return m


def shoe_(m, p, s, col, long=0.90):
    """A wedge for a foot."""
    pitch, yaw = p.foot[s]
    t = Euler((0, pitch, yaw)).to_matrix()
    at = p.ankle[s] - t @ Vector((0.0, 0, 0.085))
    if pitch:
        at.z = 0.115 * math.sin(pitch) + 0.002
    q = [(-0.085, -0.036, 0.0), (0.195 * long, -0.040, 0.0), (0.195 * long, 0.040, 0.0), (-0.085, 0.036, 0.0)]
    u = [(-0.070, -0.030, 0.095), (0.045, -0.030, 0.090), (0.045, 0.030, 0.090), (-0.070, 0.030, 0.095)]
    pipe(m, [[at + t @ Vector(v) for v in r] for r in (q, u)], "matte", col)


def skin_of(base):
    """Skin with a little change over the body: warmer in the light, darker in the folds."""
    return lambda p, n: shade(mix(base, 0x2e1a10, 0.10 + 0.25 * max(0, -n.z)), 0.93 + 0.14 * grain(p, 0.09, 3))


# --- head ---
def skull(at, woman=False):
    x, z = at
    jaw = 0.92 if woman else 1.0
    return join(0.035,
                ball((x - 0.012, 0, z + 0.035), (0.098, 0.0775, 0.090)),
                ball((x + 0.020, 0, z - 0.022), (0.068, 0.060 * jaw, 0.080)),
                ball((x + 0.052, 0, z - 0.075), (0.030 * jaw, 0.030 * jaw, 0.024)))


def head(kit, at, tone, n, full, woman=False, hide=None):
    """The head and neck without hair. `at` is the middle of the head, forward and up. `hide` is the hair that covers it."""
    x, z = at
    f = [skull(at, woman), cone((x - 0.045, 0, 1.40), (x - 0.022, 0, z - 0.05), 0.058 if not woman else 0.050, 0.055 if not woman else 0.047)]
    f.append(mirrored(cone((x + 0.064, 0.030, z - 0.012), (x + 0.058, 0.042, z - 0.006), 0.020, 0.016)))
    f = join(0.03, *f)
    f = join(0.012, f, cone((x + 0.082, 0, z + 0.020), (x + 0.099, 0, z - 0.012), 0.008, 0.013), mirrored(ball((x + 0.089, 0.014, z - 0.017), (0.013, 0.012, 0.009))))
    f = join(0.014, f, mirrored(cone((x + 0.077, 0.010, z + 0.040), (x + 0.066, 0.044, z + 0.040), 0.010, 0.009)))
    if full:
        f = cut(f, mirrored(ball((x + 0.094, 0.032, z + 0.021), (0.016, 0.019, 0.011))), k=0.012)
        f = join(0.006, f, ball((x + 0.083, 0, z - 0.040), (0.013, 0.024, 0.008)), ball((x + 0.081, 0, z - 0.053), (0.014, 0.021, 0.008)))
        f = join(0.008, f, mirrored(ball((x - 0.006, 0.079, z + 0.004), (0.018, 0.008, 0.032), Euler((0, 0, -0.35)).to_matrix())))
    else:
        f = join(0.008, f, mirrored(ball((x - 0.006, 0.078, z + 0.004), (0.020, 0.012, 0.032))))
    skin(kit, f, (x - 0.13, -0.1, 1.42), (x + 0.13, 0.1, z + 0.14), 0.0035 if full else 0.006, n, "matte", skin_of(tone), hide=hide)
    if full:
        for s in (1, -1):
            egg(kit, (x + 0.0745, s * 0.031, z + 0.020), (0.0085, 0.0125, 0.0050), "matte", 0xb9aa9b, sides=8, rings=4)
            egg(kit, (x + 0.0803, s * 0.0318, z + 0.020), (0.0045, 0.0066, 0.0056), "matte", 0x140d0a, sides=6, rings=4)
            # Eyebrows.
            kit.sweep([(x + 0.088, s * 0.014, z + 0.043), (x + 0.085, s * 0.030, z + 0.048), (x + 0.072, s * 0.048, z + 0.043)], [0.003, 0.004, 0.002], "matte", HAIR, sides=4)
        lips = mix(tone, 0x6e2f2b, 0.5)
        for up, r in ((-0.0405, 0.0050), (-0.0510, 0.0062)):
            kit.sweep([(x + 0.080, -0.026, z - 0.046), (x + 0.0945, -0.010, z + up), (x + 0.0945, 0.010, z + up), (x + 0.080, 0.026, z - 0.046)], [0.0015, r, r, 0.0015], "matte", shade(lips, 0.85 if up > -0.045 else 1.05), sides=4)
    return kit


def crop(at, thick=0.007, top=0.0, line=0.016):
    """The shape of close-cropped hair, with a hairline over the forehead, round the ears and down to the neck."""
    x, z = at
    f = ball((x - 0.012, 0, z + 0.035 + top * 0.5), (0.098, 0.0775, 0.090 + top * 0.5))
    f = join(0.02, f, ball((x - 0.035, 0, z + 0.0), (0.072, 0.064, 0.07)))
    # Square at the temples, with a point of hair in front of each ear.
    edge = lambda p: p[:, 2] - (z + line) - 0.62 * (p[:, 0] - x) + 0.022 * np.clip((np.abs(p[:, 1]) - 0.045) / 0.02, 0, 1) * np.clip((p[:, 0] - x) / 0.03, 0, 1)
    # Thin at the edge, so that it does not sit on the head like a cap.
    return common(lambda p: f(p) - 0.0015 - thick * np.clip(edge(p) / 0.035, 0, 1), lambda p: -edge(p))


def short_hair(kit, at, n, full, tone, thick=0.007, top=0.0, line=0.016, col=HAIR, fade=0.035):
    x, z = at
    f = crop(at, thick, top, line)
    # Shaved closer towards the edge, where the skin shows through.
    def colour(p, nn):
        d = p.z - (z + line) - 0.62 * (p.x - x)
        return mix(mix(tone, col, 0.6), shade(col, 0.85 + 0.5 * grain(p, 0.012 if full else 0.03)), d / fade)
    skin(kit, f, (x - 0.14, -0.1, z - 0.1), (x + 0.12, 0.1, z + 0.17 + top), 0.004 if full else 0.007, n, "matte", colour, hide=ball((x - 0.012, 0, z + 0.035), (0.092, 0.072, 0.084)))
    return kit


# --- arms, hands, legs, feet ---
def hand(kit, s, wrist, along, thumb, tone, n, full, grip=0.0, size=1.0):
    """A hand hanging at ease, or half closed round a strap when `grip` is more than nothing. `thumb` is the way the thumb looks."""
    m = frame(along, Vector(along).cross(Vector(thumb)))
    # Local places: x along the fingers, y to the thumb, z out of the back of the hand.
    c = 0.022 + 0.03 * grip
    if full:
        parts = [slab((0.046, 0, 0), (0.046, 0.038, 0.013), 0.012), cone((-0.045, 0, 0), (0.03, 0, 0), 0.0255, 0.021)]
        fs = []
        for i, (y, l) in enumerate([(0.029, 0.92), (0.010, 1.0), (-0.010, 0.95), (-0.028, 0.78)]):
            fs.append(limb([(0.085, y, 0), (0.085 + 0.040 * l, y * 0.98, -c * 0.45), (0.085 + 0.068 * l - 0.01 * grip, y * 0.92, -c * 1.3), (0.085 + 0.084 * l - 0.04 * grip, y * 0.9, -c * 2.3)], [0.0098, 0.0092, 0.0084, 0.0074], 0.004))
        t = limb([(0.018, 0.026, -0.004), (0.050, 0.050, -0.012), (0.080, 0.056, -0.022), (0.098, 0.052, -0.030)], [0.015, 0.012, 0.0105, 0.009], 0.006)
        f = join(0.012, *parts, t)
        f = join(0.006, f, join(0.001, *fs))
    else:
        f = join(0.014, ball((0.052, 0, 0), (0.060, 0.042, 0.019)), cone((0.09, 0.0, 0), (0.150 - 0.02 * grip, 0, -c * 1.8), 0.024, 0.016), cone((0.02, 0.03, 0), (0.088, 0.055, -0.02), 0.014, 0.011), cone((-0.03, 0, 0), (0.03, 0, 0), 0.026, 0.02))
    # The left hand is the right one's image.
    g = placed(lambda p: f(p * np.array((1, 1, -s), np.float32) / size) * size, wrist, m)
    back = m.col[2] * -s
    skin(kit, g, Vector(wrist) - Vector((0.2, 0.2, 0.21)), Vector(wrist) + Vector((0.2, 0.2, 0.2)), 0.0028 if full else 0.006, n, "matte",
         lambda p, nn: mix(skin_of(tone)(p, nn), 0xa9785c, 0.5 if nn.dot(back) < -0.5 else 0.0))
    return kit


def arm(kit, pose, s, tone, n, full, start=0.55, thick=1.0, wrist=None, elbow=None, hide=None):
    """Bare arm from `start` along the upper arm to the wrist."""
    a, b, c = pose.shoulder[s], elbow or pose.elbow[s], wrist or pose.wrist[s]
    u, v = (b - a), (c - b)
    f = limb([a + u * start, a + u * 0.8, b, b + v * 0.22, b + v * 0.65, c + v * 0.06], [x * thick for x in (0.046, 0.043, 0.038, 0.041, 0.033, 0.0265)], 0.03)
    lo = Vector([min(a[i], b[i], c[i]) - 0.08 for i in range(3)])
    hi = Vector([max(a[i], b[i], c[i]) + 0.08 for i in range(3)])
    return skin(kit, f, lo, hi, 0.005 if full else 0.008, n, "matte", skin_of(tone), hide=hide)


def sleeve(pose, s, end=0.78, r=(0.066, 0.063, 0.062), flare=0.0, wrist=None, elbow=None):
    """A sleeve to `end` along the upper arm, or on to the wrist when `end` is over 1."""
    a, b, c = pose.shoulder[s], elbow or pose.elbow[s], wrist or pose.wrist[s]
    if end <= 1:
        e = a + (b - a) * end
        f = limb([a, a + (e - a) * 0.5, e, e + (b - a) * 0.12], [r[0], r[1], r[2] + flare, r[2] + flare], 0.03)
        return cut(f, beyond(e, b - a), k=0.004)
    e = b + (c - b) * (end - 1)
    f = limb([a, a + (b - a) * 0.6, b, b + (c - b) * 0.5, e, e + (c - b) * 0.1], [r[0], r[1], r[1] * 0.86, r[2] * 0.84, r[2] * 0.70, r[2] * 0.70], 0.03)
    return cut(f, beyond(e, c - b), k=0.003)


def rumple(f, size=0.05, deep=0.006, seed=0, up=0.6):
    """Creases in cloth: long soft waves, more across than down."""
    w = [(1.0, 0.3, 1.9, 0.0), (-0.7, 1.1, 1.3, 1.7), (0.4, -1.2, 2.3, 4.0)]

    def g(p):
        d = f(p)
        near = np.abs(d) < 0.05
        q = p[near] / size
        t = sum(np.sin(q[:, 0] * a + q[:, 1] * b + q[:, 2] * c * up + e + seed) for a, b, c, e in w) / 3
        d = d.copy()
        d[near] -= t * deep
        return d
    return g


def shoe(kit, pose, s, n, full, col, sole=0x1b1714, kind="shoe", tone=0x5a3a28, long=1.0):
    """A shoe, trainer, sandal or court shoe on the foot of one leg."""
    pitch, yaw = pose.foot[s]
    an = pose.ankle[s]
    m = Euler((0, pitch, yaw)).to_matrix()
    at = an - m @ Vector((0.0, 0, 0.085))
    if pitch:
        # On the ball of the foot, which stays on the ground.
        at.z = 0.0 + 0.115 * math.sin(pitch) + 0.002
    base = limb([(-0.052, 0, 0.040), (0.03, 0.002 * s, 0.040), (0.115, 0.004 * s, 0.032), (0.168 * long, 0.000, 0.028)], [0.036, 0.036, 0.041, 0.030], 0.03)
    if kind in ("sandal", "court"):
        base = limb([(-0.050, 0, 0.034), (0.03, 0, 0.032), (0.105, 0.002 * s, 0.026), (0.158 * long, 0, 0.022)], [0.029, 0.027, 0.033, 0.021], 0.03)
    up = join(0.03, base, cone((-0.010, 0, 0.04), (-0.014, 0, 0.125), 0.036, 0.034 if kind in ("shoe", "trainer") else 0.026))
    step = 0.0035 if full else 0.007
    lo, hi = Vector((-0.12, -0.08, -0.02)), Vector((0.23, 0.08, 0.15))
    flat = beyond((0, 0, 0), (0, 0, -1))
    k = Kit()
    if not full and kind in ("sandal", "court"):
        skin(k, cut(up, flat, k=0.004), lo, hi, step, n, "matte", lambda p, nn: sole if p.z < 0.016 else col if p.z < (0.030 if kind == "court" else 0.0) + 0.3 * abs(p.x - 0.05) and p.x > -0.08 and kind == "court" or kind == "sandal" and 0.06 < p.x < 0.12 else tone, relax=2)
    elif kind == "trainer":
        f = cut(common(up, beyond((0, 0, 0.10), (0, 0, -1))), flat, k=0.006)
        skin(k, f, lo, hi, step, n * 7 // 10, "matte", lambda p, nn: shade(sole if p.z < 0.026 else col if not (0.02 < p.x < 0.10 and p.z > 0.055) else 0x8d9296, 0.9 + 0.2 * grain(p, 0.05)))
        if full:
            f = common(grown(base, 0.006), beyond((0, 0, 0.026), (0, 0, -1)), beyond((0, 0, 0), (0, 0, 1)), k=0.004)
            skin(k, f, lo, hi, step, n * 3 // 10, "matte", sole)
    elif kind == "sandal":
        f = cut(up, flat, k=0.004)
        skin(k, f, lo, hi, step, n * 6 // 10, "matte", skin_of(tone))
        f = common(grown(base, 0.007), beyond((0, 0, 0.014), (0, 0, -1)), beyond((0, 0, 0), (0, 0, 1)), k=0.003)
        skin(k, f, lo, hi, step, n * 2 // 10, "matte", sole)
        f = common(grown(up, 0.005), slab((0.088, 0, 0.05), (0.020, 0.08, 0.05)), beyond((0, 0, 0.012), (0, 0, 1)), k=0.003)
        skin(k, f, lo, hi, step, n * 2 // 10, "matte", col)
    elif kind == "court":
        f = cut(up, flat, k=0.004)
        skin(k, f, lo, hi, step, n * 5 // 10, "matte", skin_of(tone))
        f = common(grown(base, 0.004), lambda p: p[:, 2] - 0.030 - 0.35 * np.abs(p[:, 0] - 0.05), beyond((0, 0, 0), (0, 0, 1)), k=0.003)
        skin(k, f, lo, hi, step, n * 5 // 10, "matte", col)
    else:
        f = cut(common(up, beyond((0, 0, 0.09), (0, 0, -1))), flat, k=0.006)
        skin(k, f, lo, hi, step, n * 7 // 10, "matte", lambda p, nn: shade(sole if p.z < 0.012 else col, 0.85 + 0.4 * grain(p, 0.04)))
        if full:
            f = common(grown(base, 0.005), beyond((0, 0, 0.014), (0, 0, -1)), beyond((0, 0, 0), (0, 0, 1)), k=0.003)
            skin(k, f, lo, hi, step, n * 3 // 10, "matte", sole)
    kit.bm.verts.index_update()
    t = Matrix.Translation(at) @ m.to_4x4()
    k.bm.transform(t)
    return kit.join(k)


def leg(kit, pose, s, tone, n, full, top=0.62, thick=1.0, hide=None):
    """Bare leg from `top` metres up down to the ankle."""
    a, b, c = pose.hip[s], pose.knee[s], pose.ankle[s]
    v = c - b
    f = limb([a, b, b + v * 0.28 + Vector((-0.014, 0, 0)), b + v * 0.65, c], [0.075 * thick, 0.050 * thick, 0.054 * thick, 0.038 * thick, 0.031], 0.04)
    f = common(f, beyond((0, 0, top), (0, 0, -1)))
    lo = Vector([min(b[i], c[i], a[i]) - 0.1 for i in range(3)])
    hi = Vector([max(b[i], c[i], a[i]) + 0.1 for i in range(3)])
    return skin(kit, f, lo, hi, 0.006 if full else 0.01, n, "matte", skin_of(tone), hide=hide)


def trousers(pose, waist=1.02, hem=0.055, r=(0.098, 0.074, 0.064), seat=(0.112, 0.160), loose=1.0):
    parts = []
    for s in (1, -1):
        a, b, c = pose.hip[s], pose.knee[s], pose.ankle[s]
        v = c - b
        parts.append(limb([a + Vector((0, 0, -0.03)), b, b + v * 0.5 + Vector((-0.01, 0, 0)), c + v.normalized() * 0.10], [r[0] * loose, r[1] * loose, r[2] * 1.03 * loose, r[2] * loose], 0.05))
    legs = join(0.02, *parts)
    seatf = stack([(0.76, 0.0, 0, seat[0] * 0.45, seat[1] * 0.70), (0.85, -0.006, 0, seat[0] * 0.92, seat[1] * 0.99), (0.93, -0.010, 0, seat[0] * 1.02, seat[1] * 1.03), (waist, 0.0, 0, seat[0] * 0.95, seat[1] * 0.90)], 2.3)
    f = join(0.06, seatf, legs)
    cuts = []
    for s in (1, -1):
        c, v = pose.ankle[s], (pose.ankle[s] - pose.knee[s]).normalized()
        cuts.append(lambda p, c=c, v=v, s=s: np.maximum(beyond(c + v * (0.085 - hem), v)(p), np.where(p[:, 1] * s > 0, -1.0, 1.0)))
    return cut(f, *cuts, k=0.004)


def torso(rows, pose, slope=0.052, power=2.35):
    """The trunk, with the slope of the shoulders from the neck to the arms."""
    s = pose.shoulder[1]
    return join(0.05, stack(rows, power), mirrored(cone((-0.024, 0.045, 1.440), (s.x, s.y - 0.012, s.z + 0.002), 0.042, slope)))


def collar(kit, shirt, at, n, col=0xffffff, high=0.0, open=0.012):
    """A folded collar lying round the neck and on the shirt, open in front."""
    x, z = at
    neck = cone((x - 0.045, 0, 1.40), (x - 0.022, 0, z - 0.05), 0.060, 0.057)
    f = grown(join(0.03, neck, shirt), 0.0075)
    level = lambda p: p[:, 2] - 1.462 - high + 0.36 * (p[:, 0] + 0.02)
    flap = lambda p: np.maximum(level(p) - 0.026, -level(p) - 0.004 - 0.020 * np.clip(p[:, 0] / 0.05, 0, 1) * np.clip(1.3 - np.abs(p[:, 1]) / 0.05, 0, 1))
    slit = lambda p: np.where(p[:, 0] > 0, open - level(p) * 0.6 - np.abs(p[:, 1]), -1.0)
    f = common(f, flap, slit, k=0.003)
    return skin(kit, f, (-0.16, -0.15, 1.36), (0.13, 0.15, 1.53), 0.004, n, "body", col, hide=join(0.02, neck, shirt))


def onto(f, a, way):
    """Where a line from `a` leaves the solid `f`."""
    t = np.linspace(0, 0.4, 401, dtype=np.float32)
    d = f(np.array(a, np.float32) + t[:, None] * np.array(Vector(way).normalized(), np.float32))
    return Vector(a) + Vector(way).normalized() * float(t[int(np.argmax(d > 0))])


def above(z):
    return beyond((0, 0, z), (0, 0, 1))


def bust(pose, at=(0.066, 0.068, 1.268), r=0.066):
    return mirrored(ball(at, r))



def bend(a, c, way, upper=0.265, fore=0.250):
    """Where the elbow is when the shoulder is at `a`, the wrist at `c` and the elbow points roughly `way`. Also the wrist, no further than the arm is long."""
    a, c = Vector(a), Vector(c)
    d = c - a
    l = min(d.length, (upper + fore) * 0.985)
    d.normalize()
    t = (l * l + upper * upper - fore * fore) / (2 * l)
    side = Vector(way) - d * Vector(way).dot(d)
    return a + d * t + side.normalized() * math.sqrt(max(0.0, upper * upper - t * t)), a + d * l


def straw_hat(kit, at, full, col=0xc6a468, band=0x6a3326):
    x, z = at
    n = 16 if full else 8
    prof = [(0.085, z + 0.075), (0.215, z + 0.050), (0.218, z + 0.058), (0.098, z + 0.092), (0.092, z + 0.150), (0.070, z + 0.176), (0.0, z + 0.180)]
    was = len(kit.bm.faces)
    kit.lathe([(r, h) for r, h in (prof if full else [prof[0], prof[1], prof[3], prof[5], prof[6]])], "matte", col, at=(x - 0.012, 0, 0), sides=n)
    tint(kit, was, lambda p, nn: band if full and z + 0.090 < p.z < z + 0.095 else shade(col, 0.85 + 0.25 * grain(p, 0.03)))
    if not full:
        return kit
    kit.lathe([(0.0995, z + 0.090), (0.0965, z + 0.112)], "matte", band, at=(x - 0.012, 0, 0), sides=n)
    return kit


def dressed(kit, shirt):
    """A figure whose shirt has a colour of its own, for standing in a boat or by a cart that is painted by the game."""
    for f in kit.bm.faces:
        if MATS[f.material_index] == "body":
            f.material_index = MATS.index("matte")
            for l in f.loops:
                l[kit.col] = (*(a * b for a, b in zip(rgb(tuple(l[kit.col])[:3]), rgb(shirt))), 1.0)
    return kit
