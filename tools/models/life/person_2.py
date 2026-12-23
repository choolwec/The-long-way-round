"""A woman in a blouse, a long printed wrap skirt and a headwrap."""
from people import *

TONE, GROUND, MOTIF, LIGHT, SOLE = 0x8a573d, 0x1d4470, 0xd57a26, 0xe8d9b4, 0x3a2418
H = (0.024, 1.624)


def print_(i, j, rows):
    """The colour of one patch of the print: medallions on a dark ground, with a border at the hem."""
    if j <= 1:
        return (LIGHT if (i + j) % 2 else MOTIF)
    if j == 2:
        return shade(GROUND, 0.7)
    d = abs(i % 6 - 3) + abs((j + 3 * (i // 6 % 2)) % 6 - 3)
    return [LIGHT, MOTIF, shade(MOTIF, 0.72), GROUND, GROUND, shade(GROUND, 1.35), shade(GROUND, 0.8)][min(d, 6)]


def skirt(m, sides, rows, full):
    """Wrapped once round the hips, with the loose edge lying over the front on the left."""
    prof = [(0.115, 0.170, 0.158), (0.30, 0.158, 0.156), (0.50, 0.148, 0.162), (0.72, 0.140, 0.178), (0.88, 0.138, 0.176), (0.98, 0.126, 0.155), (1.055, 0.119, 0.138)]
    zs, aa, bb = zip(*prof)
    bm = bmesh.new()
    grid = []
    for j in range(rows + 1):
        z = 0.115 + (1.055 - 0.115) * (j / rows if full else max(0, (j - 0.45) / (rows - 0.45)))
        a, b, low = np.interp(z, zs, aa), np.interp(z, zs, bb), max(0.0, 1 - (z - 0.115) / 0.75)
        ring = []
        for i in range(sides):
            t = 0.75 + i / sides * math.tau
            k = 1.0 + 0.055 * (1 - i / sides) + (0.030 * low * math.sin(t * 7 + z * 3) + 0.012 * low * math.sin(t * 13 - z * 5) if full else 0)
            ring.append(bm.verts.new((-0.012 * low + a * k * math.cos(t), b * k * math.sin(t), z + (0.018 * (i / sides) - 0.009) * low)))
        grid.append(ring)
    paint = []
    for j in range(rows):
        for i in range(sides):
            n = (i + 1) % sides
            bm.faces.new([grid[j][i], grid[j][n], grid[j + 1][n], grid[j + 1][i]])
            if full:
                paint.append(print_(i, j, rows))
            else:
                paint.append(mix(MOTIF, LIGHT, 0.35) if j == 0 else mix(GROUND, MOTIF, 0.85) if i % 2 == 0 and j % 2 == i // 2 % 2 else shade(GROUND, 1.05 if i % 2 else 1.25))
    bm.faces.new(grid[-1][:])
    paint.append(GROUND)
    bm.faces.new(grid[0][::-1])
    paint.append(0x15110f)
    was = len(m.bm.faces)
    m._take(bm, "matte", 0xffffff)
    m.bm.faces.ensure_lookup_table()
    for f, c in zip(list(m.bm.faces)[was:], paint):
        for l in f.loops:
            l[m.col] = (*rgb(c), 1.0)


def woman(full):
    m, p = Kit(), Pose(wide=0.160, stride=0.5, arms=0.75, hip=0.080)
    x, z = H
    wrap = ball((x - 0.022, 0, z + 0.050), (0.106, 0.090, 0.096), Euler((0, 0.25, 0)).to_matrix())
    wrap = cut(wrap, lambda q: q[:, 2] - (z + 0.028) - 0.42 * (q[:, 0] - x), k=0.006)
    # The knot, at the back.
    wrap = join(0.02, wrap, ball((x - 0.118, 0, z + 0.052), (0.036, 0.042, 0.034)), mirrored(cone((x - 0.128, 0.012, z + 0.035), (x - 0.140, 0.050, z - 0.030), 0.016, 0.022)))
    if full:
        inner = wrap
        def folds(q):
            d = inner(q)
            return d - 0.0035 * np.sin((q[:, 2] - 0.5 * q[:, 0] + 0.25 * q[:, 1]) * 240) * np.clip(1 - np.abs(d) / 0.03, 0, 1)
        wrap = folds
    head(m, H, TONE, 790 if full else 84, full, woman=True, hide=grown(wrap, -0.004))
    cloth = lambda q, n: shade([GROUND, GROUND, MOTIF, GROUND, LIGHT][int((q.z - 0.5 * q.x + 0.25 * q.y) * 42) % 5] if full else mix(MOTIF, GROUND, 1.0 if q.z < z + 0.05 else 0.15), 0.95)
    skin(m, wrap, (x - 0.2, -0.13, z - 0.08), (x + 0.13, 0.13, z + 0.17), 0.004 if full else 0.008, 490 if full else 52, "matte", cloth, hide=ball((x - 0.012, 0, z + 0.035), (0.085, 0.065, 0.077)))

    body = torso([(0.99, 0.0, 0, 0.112, 0.138), (1.06, 0.004, 0, 0.112, 0.130), (1.14, 0.004, 0, 0.110, 0.128), (1.26, 0.0, 0, 0.112, 0.144), (1.36, -0.012, 0, 0.100, 0.142), (1.42, -0.022, 0, 0.076, 0.096), (1.452, -0.024, 0, 0.066, 0.074)], p, slope=0.046)
    blouse = join(0.05, body, bust(p), *[sleeve(p, s, 0.62, (0.052, 0.062, 0.062), flare=0.006) for s in (1, -1)])
    if full:
        blouse = rumple(blouse, 0.045, 0.004, 1)
    skin(m, common(blouse, above(1.035)), (-0.25, -0.32, 0.99), (0.25, 0.32, 1.48), 0.006 if full else 0.011, 720 if full else 130, "body", lambda q, n: shade(0xffffff, 0.92 + 0.08 * grain(q, 0.07) - 0.10 * max(0, -n.z)))
    skirt(m, 32 if full else 12, 22 if full else 6, full)
    if full:
        # The rolled waist of the wrap.
        band = common(grown(stack([(1.02, 0, 0, 0.124, 0.143), (1.09, 0, 0, 0.122, 0.139)], 2.1), 0.005), slab((0, 0, 1.055), (0.3, 0.3, 0.016), 0.006))
        skin(m, band, (-0.2, -0.2, 1.02), (0.2, 0.2, 1.09), 0.006, 110, "matte", shade(GROUND, 0.85))
    for s in (1, -1):
        arm(m, p, s, TONE, 150 if full else 26, full, start=0.52, thick=0.90)
        along = (p.wrist[s] - p.elbow[s]).normalized() + Vector((0.10, 0, -0.25))
        hand(m, s, p.wrist[s], along, (1, -s * 0.35, 0.1), TONE, 210 if full else 24, full, size=0.93)
        shoe(m, p, s, 170 if full else 22, full, 0x6e2b22, SOLE, "sandal", TONE, 0.92)
    return scaled(m, 0.965)


def plain():
    p = Pose(wide=0.160, stride=0.5, arms=0.75, hip=0.080)
    rows = [(1.03, 0.0, 0, 0.116, 0.134), (1.26, 0.012, 0, 0.128, 0.146), (1.39, -0.014, 0, 0.096, 0.130), (1.452, -0.024, 0, 0.066, 0.074)]

    def lower(m):
        prof = [(0.115, 0.170, 0.158), (0.20, 0.164, 0.157), (0.42, 0.151, 0.159), (0.64, 0.142, 0.172), (0.86, 0.138, 0.176), (1.055, 0.119, 0.140)]
        n = [0]

        def cloth(c):
            # Patches of the print, turn about.
            i, j = int((math.atan2(c.y, c.x) / math.tau + 1.0) * 8 + 0.001) % 8, int(np.searchsorted([q[0] for q in prof], c.z))
            return mix(MOTIF, LIGHT, 0.35) if j <= 1 else mix(GROUND, MOTIF, 0.85) if (i + 2 * j) % 4 == 0 else shade(GROUND, 1.05 if i % 2 else 1.25)
        pipe(m, [oval((-0.012 * max(0, 1 - z), 0, z), a, b, 8) for z, a, b in prof], "matte", cloth, (True, True))
        # The knot of the headwrap.
        x, z = H
        rod(m, [(x - 0.100, 0, z + 0.055), (x - 0.150, 0, z - 0.030)], [0.045, 0.0], "matte", GROUND, 4)
    return scaled(sketch(p, TONE, shade(MOTIF, 0.95), rows, 0.62, lower, 0x5a2a20, wrap=0.10, sleeve_r=0.066), 0.965)


if __name__ == "__main__":
    f = far([(1.04, 0.115, 0.13), (1.43, 0.09, 0.145)], [mix(MOTIF, GROUND, 0.35), mix(GROUND, MOTIF, 0.15)], TONE, shade(MOTIF, 0.85), skirt=[(0.05, 0.17, 0.155), (0.30, 0.150, 0.155), (1.06, 0.120, 0.145)])
    save("life", "person_2", close=woman(True).occlude(0.45, reach=0.30), near=plain().occlude(0.42, reach=0.30), smooth=70,
         far=scaled(f, 0.965))
