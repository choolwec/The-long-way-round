"""The stadium, in quarters so that each is drawn at the detail its own distance needs:
landmark_stadium (front left, and turned about: back right), landmark_stadium_b (the other two), landmark_stadium_gate and landmark_stadium_board."""
from lib import *

COPPER, GREEN, CREAM, CONC = 0xc0622c, 0x2c7350, 0xe9e1cd, 0xc3bcae
AISLES = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
LOW, HIGH = 9, 12
MID = 18.5


def ring(a, b, r, s):
    """A quarter of a rounded rectangle, from the x axis at s 0 to the y axis at s 3."""
    if s <= 1:
        return a, (b - r) * s
    if s <= 2:
        t = (s - 1) * math.pi / 2
        return a - r + r * math.cos(t), b - r + r * math.sin(t)
    return (a - r) * (3 - s), b


def P(s, t, z=0.0):
    x0, y0 = ring(17.2, 25.4, 5.0, s)
    x1, y1 = ring(36.0, 36.2, 13.0, s)
    return (lerp(x0, x1, t), lerp(y0, y1, t), z)


def tall(s):
    k = min(1, max(0, (s - 0.9) / 1.5))
    return 1 - 0.36 * k * k * (3 - 2 * k)


def Z(s, z):
    return 1.25 + (z - 1.25) * tall(s)


def steps(m, k):
    """Places along the quarter, close together in the corner."""
    return [i / k for i in range(k + 1)] + [1 + i / k for i in range(1, k + 1)] + [2 + i / k for i in range(1, k + 1)]


def rows():
    """(from, to, height) of each tread, and the walkway between the tiers."""
    out, t, z, n = [], 0.0, 1.25, LOW + HIGH + 2.6
    for i in range(LOW):
        out.append((t, t + 1 / n, z, 0, i))
        t, z = t + 1 / n, z + 0.42
    walk = (t, t + 1.8 / n, z - 0.42)
    t, z = t + 1.8 / n, z + 1.7
    for i in range(HIGH):
        out.append((t, t + 1 / n, z, 1, i))
        t, z = t + 1 / n, z + 0.58
    return out, walk, z


def seat_colour(s, tier, i):
    f = i / (LOW if tier == 0 else HIGH)
    w = abs((s * 2) % 1 - 0.5) * 2
    if tier == 1:
        return CREAM if abs(w - f) < 0.17 else COPPER
    return CREAM if i == LOW - 1 else GREEN


def quarter(lod):
    m = M(lod, 11)
    k = (5, 7, 16)[lod]
    ss = steps(m, k)
    rs, walk, top = rows()
    # --- the ground inside ---
    # The grass is lit by the floodlights at night, so it counts as a lamp. Mown in stripes, worn in the middle and at the goal.
    q = (3.0, 1.5, 1.0)[lod]
    def turf(i, j):
        x, y = (i + 0.5) * q, (j + 0.5) * q
        c = 0x2c5024 if int(y / 3) % 2 else 0x24441e
        worn = max(0, 1 - math.hypot(x, y - 22.5) / 5) * 0.5 + max(0, 1 - math.hypot(x, y) / 5) * 0.25
        return mix(shade(c, 1 + 0.3 * noise.noise(Vector((x * 0.4, y * 0.4, 0)))), 0x4a4022, max(0, worn + 0.25 * noise.noise(Vector((x * 0.9, y * 0.9, 5)))))
    z = 0.08 if lod == FAR else 0.06
    m.sheet([[(i * q, j * q, z) for i in range(round(15 / q) + 1)] for j in range(round(24 / q) + 1)], "lamp", turf)
    # A running strip of red earth round the pitch.
    inner = [(15.0 if s < 1 else 15.0 * min(1, 3 - s) if s > 2 else 15.0, 24.0 * min(1, s) if s < 2 else 24.0) for s in ss]
    m.strip([P(s, 0, 0.05) for s in ss], [(x, y, 0.05) for x, y in inner], "dirt", 0xa8573a)
    w = 0.12 if lod else 0.2
    e = 0.085 if lod else 0.12
    def line(x0, y0, x1, y1):
        m.poly([(x0, y0, e), (x1, y0, e), (x1, y1, e), (x0, y1, e)], "lamp", 0xb4b6a8)
    line(14.2 - w, 0, 14.2, 23.2); line(0, 23.2 - w, 14.2, 23.2); line(0, 0, 14.2, w / 2)
    line(8.0 - w, 17.2, 8.0, 23.2); line(0, 17.2, 8.0, 17.2 + w); line(3.6 - w, 21, 3.6, 23.2); line(0, 21, 3.6, 21 + w)
    n = 6 if lod < 2 else 14
    for i in range(n):
        a, b = i / n * math.pi / 2, (i + 1) / n * math.pi / 2
        m.poly([(5 * math.cos(a), 5 * math.sin(a), e), (5.0 * math.cos(b), 5.0 * math.sin(b), e), ((5 - w) * math.cos(b), (5 - w) * math.sin(b), e), ((5 - w) * math.cos(a), (5 - w) * math.sin(a), e)], "lamp", 0xb4b6a8)
    # Half a goal.
    r = 0.07 if lod else 0.1
    m.rod((2.6, 23.2, 0), (2.6, 23.2, 1.9), r, "matte", 0xffffff)
    m.rod((0, 23.2, 1.9), (2.6, 23.2, 1.9), r, "matte", 0xffffff)
    if lod:
        m.rod((2.6, 23.2, 1.9), (2.6, 24.2, 0), 0.04, "matte", 0xe8e8e8)
        n = 13 if lod == CLOSE else 6
        for i in range(n + 1):
            x = 2.6 * i / n
            m.bar((x, 24.2, 0), (x, 23.25, 1.9), 0.015, 0.015, "matte", 0xd8dcdc)
            z = 1.9 * i / n
            m.bar((0, 24.2 - 0.95 * i / n, z), (2.6, 24.2 - 0.95 * i / n, z), 0.015, 0.015, "matte", 0xd8dcdc)
        # The dugout.
        m.blk(15.3, 4.0, 0, 16.6, 8.6, 0.25, "concrete", 0xb8b2a6)
        for i in range(8):
            m.blk(15.9, 4.2 + i * 0.54, 0.25, 16.3, 4.6 + i * 0.54, 0.65, "matte", COPPER)
        q = [(15.2 + 1.5 * math.cos(a), 0.2 + 1.9 * math.sin(a)) for a in (0, 0.5, 1.0, 1.5, 1.9)]
        m.sheet([[(x, 4.0, z) for x, z in q], [(x, 8.6, z) for x, z in q]], "glass", 0x3a4a50)
        m.sheet([[(x, 8.6, z) for x, z in q], [(x, 4.0, z) for x, z in q]], "glass", 0x3a4a50)
    # --- boards round the pitch ---
    ads = [0x1f5c86, 0xe9e4d8, 0xc8452f, 0xe0b23a, 0x2c7350, 0xe9e4d8, 0x7a3f82, 0xdf7a2a]
    m.strip([P(s, 0) for s in ss[::-1]], [P(s, 0, 1.25) for s in ss[::-1]], "matte", lambda i: ads[(i * 3 // k) % 8])
    # --- terraces ---
    walk_c, riser = 0xb5aea2, 0xa39c90
    if lod == FAR:
        for tier in (0, 1):
            tr = [q for q in rs if q[3] == tier]
            def on(s, f, up=0.0, tr=tr):
                return P(s, lerp(tr[0][0], tr[-1][1], f), Z(s, lerp(tr[0][2], tr[-1][2] + 0.55, f)) + up)
            def dull(c, tier=tier):
                return mix(c, 0x2a2622, 0.25 if tier else 0.42)
            top = 1.0 if tier else 1 - 1 / LOW
            ss = steps(m, k)
            m.strip([on(s, top) for s in ss], [on(s, 0) for s in ss], "matte", lambda i: dull(m.jit(COPPER if tier else GREEN, 0.05)))
            if tier == 0:
                m.strip([on(s, 1) for s in ss], [on(s, top) for s in ss], "matte", dull(CREAM))
                continue
            # The pale zigzag of the upper tier.
            for i in range(24):
                p = []
                for s in (i / 8, (i + 1) / 8):
                    w = abs((s * 2) % 1 - 0.5) * 2
                    p.append([on(s, min(1, max(0, w + d)), 0.12) for d in (0.2, -0.2)])
                m.poly([p[0][0], p[1][0], p[1][1], p[0][1]], "matte", dull(CREAM))
        ss = steps(m, k)
        for a in AISLES[1:-1]:
            for q0, q1 in ((rs[0], rs[LOW - 1]), (rs[LOW], rs[-1])):
                m.poly([P(a - 0.03, q0[0], Z(a, q0[2]) + 0.35), P(a + 0.03, q0[0], Z(a, q0[2]) + 0.35), P(a + 0.03, q1[1], Z(a, q1[2]) + 0.85), P(a - 0.03, q1[1], Z(a, q1[2]) + 0.85)], "concrete", 0xd4cec0)
    else:
        for t0, t1, z, tier, i in rs:
            m.strip([P(s, t1, Z(s, z)) for s in ss], [P(s, t0, Z(s, z)) for s in ss], "concrete", walk_c)
            nz = 0.42 if tier == 0 else 0.58
            if not (tier == 0 and i == LOW - 1) and not (tier == 1 and i == HIGH - 1):
                m.strip([P(s, t1, Z(s, z)) for s in ss[::-1]], [P(s, t1, Z(s, z + nz)) for s in ss[::-1]], "concrete", riser)
            # The seats.
            pts = [Vector(P(j / 60, lerp(t0, t1, 0.5))) for j in range(181)]
            run = [0.0]
            for p, q in zip(pts, pts[1:]):
                run.append(run[-1] + (q - p).length)
            n, j = int(run[-1] / 0.52), 0
            for g in range(n):
                d = (g + 0.5) * run[-1] / n
                while run[j + 1] < d:
                    j += 1
                s = (j + (d - run[j]) / (run[j + 1] - run[j])) / 60
                near_aisle = min(range(len(AISLES)), key=lambda q: abs(AISLES[q] - s))
                sd = Vector(P(AISLES[near_aisle], (t0 + t1) / 2)) - Vector(P(s, (t0 + t1) / 2))
                if sd.length < 0.75:
                    continue
                c0, c1 = Vector(P(s, t0)), Vector(P(s, t1))
                out = (c1 - c0)
                deep = out.length
                out.normalize()
                al = Vector((-out.y, out.x, 0))
                zz = Z(s, z)
                c = m.jit(seat_colour(s, tier, i), 0.07)
                f, b = c0 + out * deep * 0.38, c0 + out * deep * 0.86
                h = al * 0.21
                F, B = Vector((0, 0, zz + 0.40)), Vector((0, 0, zz + 0.37))
                if lod == NEAR:
                    # Seat and back in one slope.
                    T = Vector((0, 0, zz + 0.80))
                    m.poly([b + h + T, f + h + F, f - h + F, b - h + T], "matte", shade(c, 1.04))
                    continue
                m.poly([f - h + F, b - h + B, b + h + B, f + h + F], "matte", shade(c, 0.95))
                T = Vector((0, 0, zz + 0.82))
                b2 = b + out * 0.07
                m.poly([b + h + B, b - h + B, b2 - h + T, b2 + h + T], "matte", shade(c, 1.12))
                if lod == CLOSE:
                    m.poly([b + h + B, b - h + B, b2 - h + T, b2 + h + T][::-1], "matte", shade(c, 0.8))
                    G = Vector((0, 0, zz))
                    m.poly([f - h + F, f + h + F, f + h + G + out * 0.06, f - h + G + out * 0.06], "matte", shade(c, 0.6))
        # Steps in the aisles, with a pale edge.
        for a in AISLES:
            for t0, t1, z, tier, i in rs:
                nz = 0.42 if tier == 0 else 0.58
                if tier == 1 and i == HIGH - 1:
                    continue
                c0, c1 = Vector(P(a, t0)), Vector(P(a, t1))
                out = (c1 - c0).normalized()
                al = Vector((-out.y, out.x, 0)) * 0.5
                mid, zz = lerp(c0, c1, 0.5), Z(a, z) + nz * tall(a) / 2
                u = Vector((0, 0, zz))
                d = Vector((0, 0, Z(a, z)))
                lo, hi = (0 if a == 0 else -1), (0 if a == 3 else 1)
                m.poly([mid + al * lo + d, mid + al * lo + u, mid + al * hi + u, mid + al * hi + d], "concrete", 0xe0b23a if lod else 0xd4cec0)
                m.poly([mid + al * lo + u, c1 + al * lo + u, c1 + al * hi + u, mid + al * hi + u], "concrete", 0xcfc8ba)
    # The walkway, its back wall and the ways in.
    t0, t1, z = walk
    m.strip([P(s, t1, Z(s, z)) for s in ss], [P(s, t0, Z(s, z)) for s in ss], "concrete", 0xc4bdb0)
    z1 = z + 0.42 + 1.7
    m.strip([P(s, t1, Z(s, z)) for s in ss[::-1]], [P(s, t1, Z(s, z1)) for s in ss[::-1]], "concrete", 0xd6cfc0)
    for a in (0.25, 0.75, 1.25, 1.75, 2.25, 2.75):
        q = 0.045 if 1 <= a < 2 else 0.05 if a < 1 else 0.06
        e = -0.004
        z2 = Z(a, z) + (z1 - z) * tall(a) * 0.86
        m.poly([P(a + q, t1 + e, Z(a, z) + 0.02), P(a - q, t1 + e, Z(a, z) + 0.02), P(a - q, t1 + e, z2), P(a + q, t1 + e, z2)], "matte", 0x1a1a1a)
        if lod:
            m.poly([P(a + q, t1 + e * 2, z2), P(a - q, t1 + e * 2, z2), P(a - q, t1 + e * 2, z2 + 0.22), P(a + q, t1 + e * 2, z2 + 0.22)], "lamp", 0x3f6f52)
    if lod:
        for t, zz in ((0.004, 1.25), (t1 + 0.004, z1), (t0 + 0.002, z)):
            pts = [P(s, t, Z(s, zz)) for s in ss]
            for p, q in zip(pts, pts[1:]):
                for hh in ((0.95, 0.5) if lod == CLOSE else (0.95,)):
                    m.bar(Vector(p) + Vector((0, 0, hh)), Vector(q) + Vector((0, 0, hh)), 0.05, 0.05, "metal", 0xc9ccce)
                m.bar(p, Vector(p) + Vector((0, 0, 0.95)), 0.05, 0.05, "metal", 0xc9ccce)
    # --- the rim and the outside ---
    last = rs[-1]
    zr = last[2] + 0.1
    m.strip([P(s, 1.0, Z(s, zr) + 1.0) for s in ss], [P(s, last[1] - 0.012, Z(s, zr) + 1.0) for s in ss], "concrete", 0xd6cfc0)
    m.strip([P(s, last[1] - 0.012, Z(s, last[2])) for s in ss[::-1]], [P(s, last[1] - 0.012, Z(s, zr) + 1.0) for s in ss[::-1]], "concrete", 0xcac3b4)
    bands = [(0.0, 0.7, "concrete", 0x8d867b), (0.7, 3.6, None, None), (3.6, 4.5, "concrete", CONC), (4.5, 0.62, "matte", 0x2b2a28), (0.62, 0.70, "concrete", CONC), (0.70, 0.93, "matte", COPPER), (0.93, 1.0, "concrete", 0xd6cfc0)]
    def hz(s, v):
        return v if v > 1 or v == 0 or v == 0.7 and False else v * (Z(s, zr) + 1.0)
    m.strip([P(s, 1.0, 0) for s in ss], [P(s, 1.0, 0.6) for s in ss], "concrete", 0x8d867b)
    m.strip([P(s, 0.985, 0.6) for s in ss], [P(s, 0.985, 3.6) for s in ss], "matte", 0x24221f)
    m.strip([P(s, 1.0, 3.6) for s in ss], [P(s, 1.0, 4.5) for s in ss], "concrete", CONC)
    lo, hi = lambda s: 4.5, lambda s: 0.60 * (Z(s, zr) + 1.0)
    m.strip([P(s, 0.988, lo(s)) for s in ss], [P(s, 0.988, hi(s)) for s in ss], "matte", 0x34312d)
    m.strip([P(s, 1.0, hi(s)) for s in ss], [P(s, 1.0, hi(s) + 0.8) for s in ss], "concrete", CONC)
    cols = [i / 5 for i in range(16)] if lod else [i / 4 for i in range(13)]
    skin = steps(m, k)
    # Copper sheets below the rim, set forward, with gaps.
    if lod:
        fine = steps(m, 20 if lod == CLOSE else 10)
        for a, b in zip(fine, fine[1:]):
            g = (b - a) * 0.06
            z0a, z0b, z1a, z1b = hi(a) + 0.95, hi(b) + 0.95, Z(a, zr) + 0.8, Z(b, zr) + 0.8
            m.poly([P(a + g, 1.018, z0a), P(b - g, 1.018, z0b), P(b - g, 1.018, z1b), P(a + g, 1.018, z1a)], "roof", m.jit(COPPER if int(a * 5) % 5 else 0xd08044, 0.1))
        m.strip([P(s, 1.0, hi(s) + 0.8) for s in ss], [P(s, 1.0, Z(s, zr) + 1.0) for s in ss], "concrete", 0x57504a)
        m.strip([P(s, 1.0, 3.6) for s in ss[::-1]], [P(s, 0.985, 3.6) for s in ss[::-1]], "concrete", shade(CONC, 0.7))
        m.strip([P(s, 1.0, hi(s)) for s in ss[::-1]], [P(s, 0.985, hi(s)) for s in ss[::-1]], "concrete", shade(CONC, 0.7))
    else:
        m.strip([P(s, 1.004, hi(s) + 0.8) for s in ss], [P(s, 1.004, Z(s, zr) + 1.0) for s in ss], "roof", COPPER)
    # Raking ribs.
    for s in cols:
        p, q = Vector(P(s, 1.0)), Vector(P(s, 0.9))
        out = (p - q).normalized()
        al = Vector((-out.y, out.x, 0)) * 0.2
        ht = Z(s, zr) + 1.25
        prof = [(0.75, 0), (0.35, ht * 0.55), (0.62, ht)]
        for (d0, z0), (d1, zz1) in zip(prof, prof[1:]):
            a, b = p + out * d0, p + out * d1
            A0, A1 = Vector((0, 0, z0)), Vector((0, 0, zz1))
            m.poly([a - al + A0, a + al + A0, b + al + A1, b - al + A1], "concrete", 0xd2ccbe)
            m.poly([q.lerp(p, 0.9) - al + A0, a - al + A0, b - al + A1, q.lerp(p, 0.9) - al + A1], "concrete", 0xc4bdb0)
            m.poly([a + al + A0, q.lerp(p, 0.9) + al + A0, q.lerp(p, 0.9) + al + A1, b + al + A1], "concrete", 0xc4bdb0)
        m.poly([p + out * 0.62 - al + Vector((0, 0, ht)), p + out * 0.62 + al + Vector((0, 0, ht)), p - out * 0.3 + al + Vector((0, 0, ht)), p - out * 0.3 - al + Vector((0, 0, ht))], "concrete", 0xd8d2c4)
    if lod:
        # Slats before the dark concourse, and its lights.
        for i in range(15):
            for j in range(1, 5):
                a = (i + j / 5) / 5
                p, q = P(a - 0.004, 1.0), P(a + 0.004, 1.0)
                m.poly([(*p[:2], 4.5), (*q[:2], 4.5), (*q[:2], hi(a)), (*p[:2], hi(a))], "concrete", 0x8f887c)
            a, b = (i + 0.2) / 5, (i + 0.8) / 5
            m.poly([P(a, 0.991, hi(a) - 0.75), P(b, 0.991, hi(b) - 0.75), P(b, 0.991, hi(b) - 0.55), P(a, 0.991, hi(a) - 0.55)], "lamp", 0x6a5a3e)
        # Turnstiles and gates in the arcade, some of them lit.
        for i in range(15):
            a, b = i / 5 + 0.04, (i + 1) / 5 - 0.04
            if i in (0,):
                continue
            c = [("matte", 0x2c7350), ("lamp", 0x5e4a34), ("matte", 0x8a4a2a), ("matte", 0x2c7350)][i % 4]
            m.poly([P(a, 0.992, 0.0), P(b, 0.992, 0.0), P(b, 0.992, 2.6), P(a, 0.992, 2.6)], *c)
            if c[0] == "matte":
                n = 5 if lod == NEAR else 14
                for j in range(1, n):
                    u = lerp(a, b, j / n)
                    m.bar(P(u, 0.996, 0), P(u, 0.996, 2.6), 0.05, 0.05, "metal", shade(c[1], 1.35))
    # --- the roof over the side stand ---
    kr = (3, 5, 9)[lod]
    rs_ = [i / kr for i in range(kr + 1)] + [1 + 0.62 * i / kr for i in range(1, kr + 1)]
    def R(s, t, up=0.0):
        u = (t - 0.36) / 0.68
        return P(s, t, 18.0 + 3.2 * (1 - u) - 1.6 * math.sin(u * math.pi) * 0.45 + up)
    ts = [0.36 + 0.68 * i / (2, 4, 7)[lod] for i in range((2, 4, 7)[lod] + 1)]
    fine = rs_ if lod == FAR else [i / 18 for i in range(19)] + [1 + 0.62 * i / 11 for i in range(1, 12)]
    for a, b in zip(fine, fine[1:]):
        c = m.jit(0xd3d4cd, 0.06)
        for t0, t1 in zip(ts, ts[1:]):
            clear = 0.60 < (t0 + t1) / 2 < 0.68 and lod and int(a * 18) % 3 == 1
            m.poly([R(a, t1), R(b, t1), R(b, t0), R(a, t0)], "glass" if clear else "roof", 0x9fb4bc if clear else m.jit(c, 0.045))
            m.poly([R(a, t0, -0.3), R(b, t0, -0.3), R(b, t1, -0.3), R(a, t1, -0.3)], "matte", 0x8f9496)
    m.strip([R(s, 0.36, -0.75) for s in rs_[::-1]], [R(s, 0.36, 0.12) for s in rs_[::-1]], "matte", COPPER)
    m.strip([R(s, 1.04, -0.45) for s in rs_], [R(s, 1.04, 0.05) for s in rs_], "matte", 0xd8d8d2)
    e = rs_[-1]
    m.poly([R(e, 1.04, -0.45), R(e, 0.36, -0.75), R(e, 0.36, 0.12), R(e, 0.7, 0.0), R(e, 1.04, 0.05)], "matte", 0xd8d8d2)
    for s in ((0.14, 0.56, 0.98, 1.5) if lod == FAR else (0.14, 0.42, 0.7, 0.98, 1.24, 1.5)):
        g = 0.32 if lod == FAR else 0.2
        c = 0x44525c
        mast, tip = Vector(P(s, 0.965, 23.4)), Vector(R(s, 0.40, 0.25))
        m.rod(P(s, 0.965, Z(s, zr) - 1.0), mast, g * 0.85, "metal", c)
        m.bar(mast, tip, g, g, "metal", c)
        m.bar(mast, P(s, 1.03, Z(s, zr) + 1.0), g * 0.6, g * 0.6, "metal", c)
        n = (2, 5, 8)[lod]
        prev = None
        for i in range(1, n):
            t = lerp(0.965, 0.40, i / n)
            low, high = Vector(R(s, t, 0.08)), mast.lerp(tip, i / n)
            m.bar(low, high, g * 0.5, g * 0.5, "metal", c)
            m.bar(prev or Vector(R(s, 0.965, 0.0)), high, g * 0.45, g * 0.45, "metal", c)
            prev = low
        if lod:
            m.bar(R(s, 0.965, -0.4), R(s, 0.38, -0.55), 0.2, 0.35, "metal", 0x6a757c)
    if lod:
        # Lights along the front edge of the roof.
        for s in [i / 9 + 0.05 for i in range(14)]:
            x, y, z = R(s, 0.38, -0.62)
            m.blk(x - 0.25, y - 0.45, z - 0.16, x + 0.25, y + 0.45, z, "lamp", 0x8f8a76, "fblrd")
    # --- floodlight tower in the corner ---
    c = Vector((34.6, 34.6, 0))
    h = 33.0
    inward = Vector((-1, -1, 0)).normalized()
    sideways = Vector((-inward.y, inward.x, 0))
    feet = [c + inward * a * 1.1 + sideways * b * 1.1 for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    tops = [c + inward * (a * 0.45 + 0.6) + sideways * b * 0.45 + Vector((0, 0, h)) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    g = 0.2 if lod else 0.3
    n = (4, 9, 14)[lod]
    for i in range(4):
        m.bar(feet[i], tops[i], g, g, "metal", 0xb9bfc2)
        j = (i + 1) % 4
        for q in range(n):
            a, b = q / n, (q + 1) / n
            lo, hi = (feet[i].lerp(tops[i], a), feet[j].lerp(tops[j], b)) if (q + i) % 2 else (feet[j].lerp(tops[j], a), feet[i].lerp(tops[i], b))
            m.bar(lo, hi, g * 0.5, g * 0.5, "metal", 0xa9b0b4)
            if lod:
                m.bar(feet[i].lerp(tops[i], b), feet[j].lerp(tops[j], b), g * 0.5, g * 0.5, "metal", 0xa9b0b4)
    m.box(c + Vector((0, 0, 0.2)), (3.2, 3.2, 0.5), "concrete", 0xaaa498, turn=(0, 0, math.pi / 4))
    head = c + inward * 0.9 + Vector((0, 0, h))
    face = (inward * math.cos(0.42) + Vector((0, 0, -math.sin(0.42)))).normalized()
    upw = sideways.cross(face) * (1 if sideways.cross(face).z > 0 else -1)
    def H(a, b, d=0.0):
        return head + sideways * a + upw * b + face * d
    m.poly([H(-2.9, -0.3, -0.05), H(2.9, -0.3, -0.05), H(2.9, 3.6, -0.05), H(-2.9, 3.6, -0.05)], "metal", 0x6a757c)
    m.poly([H(-2.9, 3.6, -0.05), H(2.9, 3.6, -0.05), H(2.9, -0.3, -0.05), H(-2.9, -0.3, -0.05)], "metal", 0x6a757c)
    nx, ny = 6, 4
    for i in range(nx):
        for j in range(ny):
            a, b = -2.4 + i * 0.96, 0.15 + j * 0.92
            if lod == FAR:
                pts = [H(a + x * 0.36, b + y * 0.34, 0.12) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            else:
                pts = [H(a + 0.4 * math.cos(q / 8 * math.tau), b + 0.38 * math.sin(q / 8 * math.tau), 0.28) for q in range(8)]
                back = [H(a + 0.28 * math.cos(q / 8 * math.tau), b + 0.28 * math.sin(q / 8 * math.tau), 0.0) for q in range(8)]
                nn = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
                if nn.dot(face) < 0:
                    pts, back = pts[::-1], back[::-1]
                for q in range(8) if lod == CLOSE else ():
                    m.poly([back[q], back[(q + 1) % 8], pts[(q + 1) % 8], pts[q]], "metal", 0x50585c)
                m.poly(pts, "lamp", 0xf6f0d8)
                continue
            nn = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
            m.poly(pts if nn.dot(face) > 0 else pts[::-1], "lamp", 0xf6f0d8)
    if lod:
        for b in (-0.3, 3.6):
            m.bar(H(-3, b), H(3, b), 0.14, 0.14, "metal", 0x50585c, True)
        m.rail([H(-3, -0.4, 0.5), H(3, -0.4, 0.5)], 0.9, 0x8a9296)
    m.weather(1.2, streak=0.18)
    m.shift(-MID, -MID)
    # Hidden parts are few here; shade falls into the arcade and under the roof.
    return m.finish(0.48, 3.0)


def mirrored(lod):
    m = M(lod)
    return m.join(quarter(lod), size=(1, -1, 1))


def gate(lod):
    """The main entrance in the middle of the front. Origin 37.6 m in front of the middle of the pitch."""
    m = M(lod, 5)
    w, x0, x1 = 7.6, -2.2, 1.9
    glaze = [(0.6 + i * 1.75, 0.6 + i * 1.75 + 1.5, b0, b1, "glaze", 0x4a4540, 0.5, 2, u) for i in range(8) if not 2 <= i <= 5 for b0, b1, u in ((0.3, 3.4, 2),)] + [(0.6 + i * 1.75, 0.6 + i * 1.75 + 1.5, 4.6, 8.6, "glaze", 0x4a4540, 0.45, 2, 3) for i in range(8)] + [(0.6 + i * 1.75, 0.6 + i * 1.75 + 1.5, 0.05, 3.4, "door", 0x2c7350) for i in range(2, 6)]
    m.wall((x1, -w + 0.3), (0, 1), 2 * w - 0.6, 0, 11.8, glaze, "concrete", 0xd9d0bd, 0.3)
    for s, o, u in (("l", (x1, w - 0.3), (-1, 0)), ("r", (x0, -w + 0.3), (1, 0))):
        m.wall(o, u, x1 - x0, 0, 11.8, [(1.2, 3.0, 4.6, 8.6, "glaze", 0x4a4540, 0.4, 2, 3)], "concrete", 0xd9d0bd, 0.3)
    m.poly([(x0, -w + 0.3, 11.8), (x1, -w + 0.3, 11.8), (x1, w - 0.3, 11.8), (x0, w - 0.3, 11.8)], "concrete", 0xb5aea2)
    # Two copper towers hold the sign between them.
    for s in (1, -1):
        y0, y1 = sorted((s * (w - 1.3), s * (w + 0.5)))
        m.blk(x0, y0, 0, x1 + 0.35, y1, 14.6, "concrete", 0xc3bcae)
        m.blk(x0 + 0.2, y0 - 0.0, 0, x1 + 0.42, y1, 14.62, "concrete", 0xc3bcae, "t")
        n = 14 if lod else 4
        for i in range(n):
            z = 0.6 + i * 13.6 / n
            m.blk(x1 + 0.3, y0 - 0.06, z, x1 + 0.45, y1 + 0.06, z + 13.6 / n - (0.1 if lod else 0), "roof", m.jit(COPPER, 0.09), "tfblrd" if lod else "tfb")
    # The sign.
    m.blk(x1 - 0.2, -w + 1.3, 9.4, x1 + 0.3, w - 1.3, 12.6, "matte", 0x2c5a44)
    m.text("STADIUM", (x1 + 0.34, 0, 11.0), 2.5, GLOW, "lamp", wide=11.4)
    if lod:
        m.blk(x1 + 0.35, -5.8, 9.62, x1 + 0.42, 5.8, 9.74, "lamp", 0xb89a5a, "tdfbl")
        # The canopy.
        m.blk(x1 - 0.1, -5.8, 3.75, x1 + 2.6, 5.8, 4.05, "concrete", 0xd6cfc0, "tdfblr")
        m.blk(x1 + 2.6, -5.85, 3.6, x1 + 2.7, 5.85, 4.15, "matte", COPPER)
        for y in (-5.4, -1.9, 1.9, 5.4):
            m.rod((x1 + 2.2, y, 0), (x1 + 2.2, y, 3.8), 0.12, "metal", 0xd8d8d4, caps=False)
            m.bar((x1 + 2.4, y, 4.05), (x1 + 0.3, y, 7.8), 0.06, 0.06, "metal", 0x50585c)
        for y in (-3.6, 0, 3.6):
            m.blk(x1 + 0.6, y - 0.6, 3.68, x1 + 1.6, y + 0.6, 3.75, "lamp", 0x8a8470, "dfblr")
        # Steps, rails and planters.
        for i in range(2):
            m.blk(x1, -5.6 + i * 0.0, 0.0, x1 + 2.9 - i * 0.4, 5.6, 0.13 * (i + 1), "concrete", 0xc9c2b4, "tfblr")
        for s in (1, -1):
            m.blk(x1 + 0.9, s * 6.7 - 0.7, 0, x1 + 2.4, s * 6.7 + 0.7, 0.55, "concrete", 0xb8ad9a)
            m.leaves((x1 + 1.65, s * 6.7, 0.75), 0.65, 0x5a7a38)
    else:
        m.blk(x1 - 0.1, -5.8, 3.75, x1 + 2.6, 5.8, 4.05, "concrete", 0xd6cfc0, "tdflr")
    # Flag masts carry nothing but a brass ball.
    for y in (-3.9, 3.9):
        m.rod((x0 + 1, y, 11.8), (x0 + 1, y, 17.0), 0.07, "metal", 0xd8dadc)
    return m.weather(0.8, streak=0.12).finish(0.6, 2.5)


def board(lod):
    """The score board on legs behind one end. Origin 34.4 m to the left of the middle."""
    m = M(lod, 6)
    y = -0.6
    for x in (-4.6, 0, 4.6) if lod else (-4.4, 4.4):
        m.bar((x, 0.4, 0), (x, 0.4, 17.4), 0.35, 0.45, "metal", 0x56626a)
        m.bar((x, 1.5, 0), (x, 0.5, 14.0), 0.28, 0.28, "metal", 0x56626a)
    m.blk(-6.6, y, 11.4, 6.6, 0.4, 17.6, "matte", 0x23282b, "tdfblr")
    def F(x, z, d=0.0):
        return (x, y - 0.03 - d, z)
    def pane(x0, z0, x1, z1, mat, c, d=0.0):
        m.poly([F(x0, z0, d), F(x1, z0, d), F(x1, z1, d), F(x0, z1, d)], mat, c)
    pane(-6.2, 11.8, 6.2, 15.9, "lamp", 0x10181a)
    pane(-6.4, 16.1, 6.4, 17.4, "matte", COPPER)
    if lod:
        t = -math.pi / 2
        m.text("HOME", (-3.7, y - 0.08, 15.1), 0.95, 0xd8c890, "lamp", t, 0.03)
        m.text("AWAY", (3.7, y - 0.08, 15.1), 0.95, 0xd8c890, "lamp", t, 0.03)
        m.text("2", (-3.7, y - 0.08, 13.2), 2.4, 0xd8a030, "lamp", t, 0.03)
        m.text("1", (3.7, y - 0.08, 13.2), 2.4, 0xd8a030, "lamp", t, 0.03)
        m.text("67", (0, y - 0.08, 13.9), 1.4, 0x9ab8a0, "lamp", t, 0.03)
        m.text("SECOND HALF", (0, y - 0.08, 12.25), 0.5, 0x9ab8a0, "lamp", t, 0.03)
        m.text("CITY STADIUM", (0, y - 0.08, 16.7), 1.0, 0xf4eedc, "matte", t, 0.04)
        for i in range(9):
            m.bar((-6.4 + i * 1.6, 0.45, 11.4), (-6.4 + i * 1.6, 0.45, 17.6), 0.1, 0.12, "metal", 0x56626a)
        for z in (12.2, 14.6, 17.0):
            m.bar((-6.5, 0.5, z), (6.5, 0.5, z), 0.1, 0.12, "metal", 0x56626a)
        m.blk(-6.6, 0.4, 11.0, 6.6, 1.3, 11.1, "metal", 0x6a757c, "tdfblr")
        m.rail([(-6.6, 1.3, 11.1), (6.6, 1.3, 11.1)], 1.0)
        for i in range(5):
            m.blk(-5.4 + i * 2.7 - 0.3, y - 1.1, 17.6, -5.4 + i * 2.7 + 0.3, y - 0.7, 17.85, "metal", 0x50585c, "tdfblr")
            m.bar((-5.4 + i * 2.7, y - 0.9, 17.7), (-5.4 + i * 2.7, 0.2, 17.7), 0.08, 0.08, "metal", 0x50585c)
    else:
        for x, c in ((-3.7, 0xb08a38), (3.7, 0xb08a38), (0, 0x6a8a74)):
            pane(x - 0.7, 12.4, x + 0.7, 14.6, "lamp", c, 0.05)
    return m.weather(0.8).finish(0.5, 2.0)


if __name__ == "__main__":
    make("landmark_stadium", quarter)
    make("landmark_stadium_b", mirrored)
    make("landmark_stadium_gate", gate)
    make("landmark_stadium_board", board)
