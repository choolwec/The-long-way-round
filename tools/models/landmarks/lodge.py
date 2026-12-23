"""landmark_lodge: a great thatched hall on a timber deck, a pool that glows at night, four round chalets on board walks, a fire circle and a baobab.
Made for a plot 26 m deep and 44 m wide, with no paving: everything stands on decks and stones that reach down into sloping ground."""
from lib import *

THATCH, WOOD, DARKWOOD, CLAY, ROCK = 0x9c8354, 0x8f6b48, 0x4f3a28, 0xc58f62, 0x9a8c7c
DOWN = -2.2


def thatch(m, a, b, c, d, courses, across=0.8, lift=0.12):
    """A slope of thatch laid in courses from the eaves a, b to the ridge d, c, with uneven ends."""
    a, b, c, d = map(Vector, (a, b, c, d))
    up = (b - a).cross(d - a).normalized()
    if m.lod == FAR:
        courses, across, lift = max(1, courses // 2), 3.0, 0.08
    n = max(1, round((b - a).length / across))
    r = m.r
    for j in range(courses):
        t0, t1 = max(0.0, (j - 0.15) / courses), (j + 1) / courses
        lower = []
        for i in range(n + 1):
            s = i / n
            wob = r.uniform(-0.035, 0.035) if 0 < i < n and m.lod else 0
            lower.append(a.lerp(b, s).lerp(d.lerp(c, s), max(0.0, t0 + (wob if j else wob * 0.5))) + up * lift)
        upper = [a.lerp(b, i / n).lerp(d.lerp(c, i / n), t1) for i in range(n + 1)]
        tone = shade(THATCH, 0.92 + 0.16 * j / max(1, courses - 1))
        for i in range(n):
            col = m.jit(mix(tone, 0x6f6450, 0.35 * r.random()), 0.1)
            q = [lower[i], lower[i + 1], upper[i + 1], upper[i]]
            if (q[3] - q[2]).length < 1e-4:
                q = q[:3]
            m.poly(q, "matte", col)
            if m.lod and j:
                # The cut ends of the course.
                m.poly([lower[i] - up * lift, lower[i + 1] - up * lift, lower[i + 1], lower[i]], "matte", shade(col, 0.55))
    return m


def hip(m, x0, y0, x1, y1, z, rise, over, courses, along="y"):
    """A steep hipped thatched roof with a thick edge and a bound ridge."""
    o = over
    A, B, C, D = (x0 - o, y0 - o, z), (x1 + o, y0 - o, z), (x1 + o, y1 + o, z), (x0 - o, y1 + o, z)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if along == "y":
        k = (x1 - x0) / 2 * 0.8
        P, Q = (mx, y0 + k, z + rise), (mx, y1 - k, z + rise)
        faces = ((B, C, Q, P), (D, A, P, Q), (A, B, P, P), (C, D, Q, Q))
    else:
        k = (y1 - y0) / 2 * 0.8
        P, Q = (x0 + k, my, z + rise), (x1 - k, my, z + rise)
        faces = ((A, B, Q, P), (C, D, P, Q), (B, C, Q, Q), (D, A, P, P))
    for f in faces:
        thatch(m, *f, courses)
    c = [A, B, C, D]
    for i in range(4):
        # The edge, a forearm thick, and the dark underside.
        p, q = Vector(c[i]), Vector(c[(i + 1) % 4])
        e = Vector((0, 0, -0.32))
        n = max(1, round((q - p).length / 1.2)) if m.lod else 1
        for j in range(n):
            u, v = p.lerp(q, j / n), p.lerp(q, (j + 1) / n)
            m.poly([u + e, v + e, v + Vector((0, 0, 0.1)), u + Vector((0, 0, 0.1))], "matte", m.jit(shade(THATCH, 0.62), 0.12))
        # A roll of thatch over each hip.
        m.sweep([p + Vector((0, 0, 0.12)), Vector(P if (p - Vector(P)).length < (p - Vector(Q)).length else Q) + Vector((0, 0, 0.1))], 0.27 if m.lod else 0.34, "matte", shade(THATCH, 0.8), sides=(3, 5, 8)[m.lod])
    if m.lod:
        ins = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            j = (i + 1) % 4
            m.poly([(*c[j][:2], z - 0.32), (*c[i][:2], z - 0.32), (*ins[i], z + 0.25), (*ins[j], z + 0.25)], "matte", 0x4a3c2a)
        # The ridge: a thick bundle bound with twine.
        P, Q = Vector(P), Vector(Q)
        d = (Q - P).normalized() * 0.5
        m.sweep([P - d + Vector((0, 0, 0.0)), P + Vector((0, 0, 0.12)), Q + Vector((0, 0, 0.12)), Q + d], [0.22, 0.36, 0.36, 0.22], "matte", shade(THATCH, 0.7), sides=6 if m.lod == NEAR else 10)
        n = int((Q - P).length / 1.1)
        for i in range(n + 1):
            p = P.lerp(Q, i / max(1, n)) + Vector((0, 0, 0.12))
            g = d.normalized() * 0.06
            m.tube(p - g, p + g, 0.42, "matte", DARKWOOD, sides=6 if m.lod == NEAR else 10)


def deck(m, x0, y0, x1, y1, z, posts=True, col=WOOD):
    """Boards along y on posts that reach into the ground."""
    n = 1 if m.lod == FAR else max(1, round((x1 - x0) / (0.42 if m.lod == NEAR else 0.24)))
    k = 1 if m.lod == FAR else max(1, round((y1 - y0) / 3.5))
    for i in range(n):
        a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
        g = 0.02 if m.lod else 0
        for j in range(k):
            m.poly([(a + g, lerp(y0, y1, j / k), z), (b - g, lerp(y0, y1, j / k), z), (b - g, lerp(y0, y1, (j + 1) / k), z), (a + g, lerp(y0, y1, (j + 1) / k), z)], "matte", m.jit(col, 0.11))
    m.blk(x0, y0, z - 0.3, x1, y1, z - 0.02, "matte", shade(col, 0.7), "tfblr")
    if posts:
        for i in range(max(2, round((x1 - x0) / 2.6)) + 1):
            for j in range(max(2, round((y1 - y0) / 2.8)) + 1):
                x, y = lerp(x0 + 0.15, x1 - 0.15, i / max(2, round((x1 - x0) / 2.6))), lerp(y0 + 0.15, y1 - 0.15, j / max(2, round((y1 - y0) / 2.8)))
                if min(x - x0, x1 - x) < 0.3 or min(y - y0, y1 - y) < 0.3:
                    if m.lod or (i + j) % 4 == 0:
                        m.blk(x - 0.11, y - 0.11, DOWN, x + 0.11, y + 0.11, z - 0.3, "bark", DARKWOOD, "fblr")


def poles(m, a, b, z, n):
    """A rail of crooked poles."""
    if m.lod == FAR:
        return
    a, b = Vector((*a, z)), Vector((*b, z))
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        m.rod(p, p + Vector((0, 0, 1.0)), 0.06, "bark", DARKWOOD)
    for h in (0.95, 0.5):
        m.rod(a + Vector((0, 0, h)), b + Vector((0, 0, h + 0.03)), 0.05, "bark", 0x6a4e36)
    if m.lod == CLOSE:
        for i in range(n):
            p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
            m.rod(p + Vector((0, 0, 0.1)), q + Vector((0, 0, 0.92)), 0.03, "bark", 0x6a4e36)


def rondavel(m, x, y, turn, seed):
    """A round chalet on a stone foot, its door along turn, with a small deck and two chairs."""
    k = M(m.lod, seed)
    r, h, n = 2.55, 2.5, (8, 13, 32)[m.lod]
    k.lathe([(r + 0.3, DOWN), (r + 0.3, 0.45), (r, 0.5)] if m.lod else [(r + 0.3, DOWN), (r, 0.5)], "concrete", ROCK, sides=n)
    k.lathe([(r, 0.5), (r, 0.95), (r, 2.4), (r, h + 0.4)] if m.lod else [(r, 0.5), (r, h + 0.2)], "concrete", CLAY, sides=n)
    k.lathe([(r + 0.02, 0.5), (r + 0.02, 0.95)], "concrete", 0x8a4a32, sides=n)
    def F(t, z, d=0.05):
        return ((r + d) * math.cos(t), (r + d) * math.sin(t), z)
    def patch(t, half, z0, z1, mat, col, d=0.05):
        k.poly([F(t - half, z0, d), F(t + half, z0, d), F(t + half, z1, d), F(t - half, z1, d)], mat, col)
    patch(0, 0.27, 0.5, 2.5, "matte", DARKWOOD, 0.1)
    patch(0, 0.2, 0.55, 2.4, "matte", 0x7a5232, 0.13)
    for i, t in enumerate((0.95, -0.95, 2.2, -2.2)):
        patch(t, 0.24, 1.2, 2.3, "matte", DARKWOOD, 0.06)
        patch(t, 0.19, 1.28, 2.22, *(("lamp", LIT[i]) if i != 2 else ("glass", GLASS[1])), 0.09)
        if m.lod:
            patch(t, 0.012, 1.28, 2.22, "matte", DARKWOOD, 0.11)
    # A band of painted diamonds under the eaves.
    if m.lod:
        q = 18 if m.lod == CLOSE else 12
        for i in range(q):
            t, w = i / q * math.tau, math.tau / q * 0.36
            k.poly([F(t - w, 0.73, 0.035), F(t, 0.56, 0.035), F(t + w, 0.73, 0.035), F(t, 0.9, 0.035)], "matte", 0xe8d9b8 if i % 2 else 0x3a2a20)
    # The cone of thatch, in courses.
    R, z0, z1, cs = r + 0.95, h, h + 3.0, (1, 4, 6)[m.lod]
    for j in range(cs):
        t0, t1 = max(0, (j - 0.12) / cs), (j + 1) / cs
        lo, hi = [], []
        for i in range(n):
            a = i / n * math.tau
            wob = k.r.uniform(-0.03, 0.03) if m.lod else 0
            q0 = max(0.0, t0 + wob)
            lo.append(((R * (1 - q0) + 0.07) * math.cos(a), (R * (1 - q0) + 0.07) * math.sin(a), lerp(z0, z1, q0) + 0.09))
            hi.append((R * (1 - t1) * math.cos(a), R * (1 - t1) * math.sin(a), lerp(z0, z1, t1)))
        for i in range(n):
            e = (i + 1) % n
            col = k.jit(mix(THATCH, 0x6f6450, 0.35 * k.r.random()), 0.1)
            k.poly([lo[i], lo[e], hi[e], hi[i]] if j < cs - 1 else [lo[i], lo[e], (0, 0, z1)], "matte", col)
            if m.lod:
                k.poly([(lo[i][0] * 0.97, lo[i][1] * 0.97, lo[i][2] - (0.1 if j else 0.3)), (lo[e][0] * 0.97, lo[e][1] * 0.97, lo[e][2] - (0.1 if j else 0.3)), lo[e], lo[i]], "matte", shade(col, 0.55))
    if m.lod:
        k.lathe([(R - 0.02, z0 - 0.2), (r - 0.1, z0 + 0.5)][::-1], "matte", 0x4a3c2a, sides=n)
        k.lathe([(0.4, 0), (0.3, 0.35), (0.12, 0.5), (0.1, 0.8), (0, 0.8)] if m.lod == CLOSE else [(0.4, 0), (0.12, 0.5), (0, 0.8)], "matte", shade(THATCH, 0.62), at=(0, 0, z1 - 0.25), sides=8 if m.lod == CLOSE else 5)
        # A lantern by the door and two chairs.
        k.box((r + 0.15, 0.85, 2.0), (0.16, 0.16, 0.26), "lamp", 0xb8924e)
        for s in (1, -1):
            k.box((r + 1.2, s * 1.0, 0.85), (0.55, 0.55, 0.08), "matte", 0xd8c49a)
            k.box((r + 0.95, s * 1.0, 1.15), (0.08, 0.55, 0.55), "matte", 0xd8c49a, turn=(0, -0.25, 0))
            k.box((r + 1.2, s * 1.0, 0.68), (0.5, 0.5, 0.3), "matte", DARKWOOD)
    deck(k, r - 0.3, -1.7, r + 2.1, 1.7, 0.52)
    m.join(k, (x, y, 0), (0, 0, turn))


def baobab(m, x, y, z, s=1.0):
    """The fat old tree by the pool."""
    n = (7, 14, 26)[m.lod]
    prof = [(1.75, -0.6), (1.45, 0.2), (1.25, 1.4), (1.35, 2.8), (1.15, 4.4), (0.75, 5.3), (0.0, 5.7)]
    rows = []
    for r, h in prof:
        rows.append([(x + s * r * (1 + 0.13 * math.sin(i % n / n * math.tau * 5 + h)) * math.cos(i % n / n * math.tau), y + s * r * (1 + 0.13 * math.sin(i % n / n * math.tau * 5 + h)) * math.sin(i % n / n * math.tau), z + s * h) for i in range(n + 1)])
    m.sheet(rows, "bark", lambda i, j: m.jit(0x94806c, 0.07))
    b = (5, 9, 11)[m.lod]
    for i in range(b):
        a = i / b * math.tau + m.r.uniform(-0.25, 0.25)
        lng, up = s * m.r.uniform(2.4, 3.6), s * m.r.uniform(1.0, 2.4)
        p0 = Vector((x + 0.7 * s * math.cos(a), y + 0.7 * s * math.sin(a), z + s * 4.7))
        p1 = p0 + Vector((math.cos(a) * lng * 0.5, math.sin(a) * lng * 0.5, up * 0.75))
        p2 = p0 + Vector((math.cos(a + 0.2) * lng, math.sin(a + 0.2) * lng, up))
        m.sweep([p0, p1, p2], [0.34 * s, 0.2 * s, 0.08 * s], "bark", 0x8c7864, sides=(3, 5, 8)[m.lod])
        for q in range(2 if m.lod else 1):
            m.leaves(p2 + Vector((m.r.uniform(-0.6, 0.6), m.r.uniform(-0.6, 0.6), 0.2 + q * 0.4)) * s, 0.95 * s, 0x5c7434, (5, 14, 40)[m.lod], 0.6)


def build(lod):
    m = M(lod, 111)
    r = m.r
    fz = 0.7
    # --- the great hall ---
    x0, x1, w = -9.6, 1.6, 9.6
    m.blk(x0 - 0.5, -w - 0.5, DOWN, x1 + 0.3, w + 0.5, fz, "concrete", ROCK, "fblr")
    if lod:
        # Rounded stones in the foot of the hall.
        for i in range(60 if lod == CLOSE else 34):
            t = i / (60 if lod == CLOSE else 34)
            s = 1 if i % 2 else -1
            p = (lerp(x0, x1, t * 1.0), s * (w + 0.5)) if i % 4 < 2 else (x0 - 0.5, lerp(-w, w, t))
            m.lathe([(0, -0.22), (0.34, -0.1), (0.38, 0.12), (0, 0.26)] if lod == CLOSE else [(0.37, -0.15), (0.35, 0.14), (0, 0.26)], "concrete", m.jit(ROCK, 0.16), at=(*p, r.uniform(0.0, 0.45)), sides=5)
    top = 3.7
    glaze = [(0.9 + i * 2.55, 0.9 + i * 2.55 + 2.1, fz + 0.05, 3.2, "glaze", DARKWOOD, 0.75, 3, 2) for i in range(7)]
    side = lambda s, n: glaze if s == "f" else [(1.2 + i * 2.9, 2.9 + i * 2.9, 1.5, 3.0, "win", DARKWOOD, 0.6, 2, 2) for i in range(int((n - 1) / 2.9))]
    m.walls(x0, -w, x1, w, fz, top, side, "concrete", CLAY, 0.2)
    hip(m, x0, -w, x1, w, top - 0.35, 6.6, 1.5, (4, 6, 9)[lod])
    # A lower wing to the left for the dining room, crossing the hall.
    wx0, wx1, wy0, wy1 = -7.4, 3.8, 8.0, 15.0
    m.blk(wx0 - 0.3, w, DOWN, wx1 + 0.3, wy1 + 0.3, fz, "concrete", ROCK, "fbl")
    m.walls(wx0, w, wx1, wy1, fz, 3.4, lambda s, n: [(0.7 + i * 2.3, 2.6 + i * 2.3, fz + 0.2, 3.0, "glaze", DARKWOOD, 0.8, 2, 2) for i in range(int((n - 0.6) / 2.3))], "concrete", CLAY, 0.2, only="fbl")
    hip(m, wx0, wy0, wx1, wy1, 3.05, 4.3, 1.1, (3, 4, 6)[lod], "x")
    # A chimney of rough stone.
    m.blk(-6.9, -w - 1.15, DOWN, -4.7, -w + 0.2, 4.4, "concrete", shade(ROCK, 0.95), "tfblr")
    m.blk(-6.5, -w - 0.95, 4.4, -5.1, -w + 0.05, 9.6, "concrete", ROCK, "tfblr", 0x3a342e)
    m.blk(-6.65, -w - 1.1, 9.1, -4.95, -w + 0.2, 9.35, "concrete", shade(ROCK, 1.1), "tdfblr")
    # --- the veranda and the pool deck ---
    vx = 5.2
    deck(m, x1, -w - 0.6, vx, w - 0.6 + 1.0, fz - 0.02)
    for i in range(8):
        y = lerp(-w + 0.1, w - 0.2, i / 7)
        m.rod((x1 + 1.35, y, fz), (x1 + 1.35, y, 3.5), 0.13, "bark", 0x6a4e36)
        if lod:
            for s in (1, -1):
                m.rod((x1 + 1.35, y, 2.5), (x1 + 1.35, y + s * 0.8, 3.35), 0.07, "bark", 0x6a4e36)
    if lod:
        for i in range(4):
            y = -7.4 + i * 4.6
            # Low tables and easy chairs.
            m.lathe([(0.12, 0), (0.12, 0.4), (0.5, 0.42), (0.5, 0.48), (0, 0.48)], "matte", 0x7a5232, at=(3.6, y, fz), sides=8)
            for s in (1, -1):
                m.box((3.6, y + s * 1.0, fz + 0.3), (0.75, 0.7, 0.35), "matte", 0xd8c49a)
                m.box((3.6, y + s * 1.32, fz + 0.62), (0.75, 0.14, 0.55), "matte", 0xc8a878)
        for y in (-6, -1.5, 3, 7.4):
            m.lathe([(0.04, 0.3), (0.16, 0.18), (0.16, -0.12), (0, -0.2)][::-1], "lamp", 0xb8924e, at=(x1 + 1.35, y, 2.75), sides=6)
    pz = 0.28
    px, py = 9.9, -1.2
    x2 = 14.4
    # The lower deck, with a pool of soft outline let into it.
    n = (14, 28, 48)[lod]
    def shore(k, g=0.0):
        t = k / n * math.tau
        rad = 1 + 0.16 * math.sin(2 * t + 0.6) + 0.07 * math.sin(3 * t)
        return (px + (2.75 * rad + g) * math.cos(t), py + (5.6 * rad + g) * math.sin(t))
    edge = [shore(i) for i in range(n)]
    ring = []
    dx0, dx1, dy0, dy1 = vx, x2, -9.2, 7.4
    for i in range(n):
        x, y = shore(i, 0.35)
        # Out from the middle to the edge of the deck.
        u, v = x - px, y - py
        k = min((dx1 - px) / u if u > 0 else (dx0 - px) / u if u < 0 else 1e9, (dy1 - py) / v if v > 0 else (dy0 - py) / v if v < 0 else 1e9)
        ring.append((px + u * k, py + v * k))
    for i in range(n):
        j = (i + 1) % n
        a, b = shore(i, 0.35), shore(j, 0.35)
        m.poly([(*a, pz), (*ring[i], pz), (*ring[j], pz), (*b, pz)], "matte", m.jit(WOOD, 0.1))
        m.poly([(*edge[i], pz + 0.05), (*a, pz + 0.05), (*b, pz + 0.05), (*edge[j], pz + 0.05)], "concrete", m.jit(0xd8c8a8, 0.05))
        if lod:
            m.poly([(*b, pz + 0.05), (*a, pz + 0.05), (*a, pz), (*b, pz)][::-1], "concrete", 0xb8a888)
        m.poly([(*edge[i], pz + 0.05), (*edge[j], pz + 0.05), (*edge[j], pz - 0.2), (*edge[i], pz - 0.2)], "matte", 0x5fa0a8)
        # Water, deeper to the middle, with a light in it at night.
        def inner(q, f):
            return (lerp(px, edge[q][0], f), lerp(py, edge[q][1], f), pz - 0.08)
        shallow, deep = m.jit(0x1d5762, 0.05), m.jit(0x113947, 0.06)
        m.poly([inner(i, 1), inner(j, 1), inner(j, 0.6), inner(i, 0.6)], "lamp", shallow)
        m.poly([inner(i, 0.6), inner(j, 0.6), (px, py, pz - 0.08)], "lamp", deep)
    # Corners of the deck that the rays miss, and its skirt.
    m.blk(dx0, dy0, DOWN, dx1, dy1, pz - 0.25, "matte", DARKWOOD, "fblr")
    m.poly([(dx0, dy0, pz - 0.02), (dx0 + 2.2, dy0, pz - 0.02), (dx0, dy0 + 2.2, pz - 0.02)], "matte", WOOD)
    m.poly([(dx1, dy0, pz - 0.02), (dx1, dy0 + 2.2, pz - 0.02), (dx1 - 2.2, dy0, pz - 0.02)], "matte", WOOD)
    m.poly([(dx1, dy1, pz - 0.02), (dx1 - 2.2, dy1, pz - 0.02), (dx1, dy1 - 2.2, pz - 0.02)], "matte", WOOD)
    m.poly([(dx0, dy1, pz - 0.02), (dx0, dy1 - 2.2, pz - 0.02), (dx0 + 2.2, dy1, pz - 0.02)], "matte", WOOD)
    m.blk(vx, -3.0, 0.2, vx + 0.4, 1.0, 0.5, "matte", WOOD)
    # Loungers and thatched shades.
    for i, (x, y) in enumerate(((13.4, -7.6), (13.5, -5.4), (13.5, 3.4), (13.4, 5.6), (6.4, 5.6))):
        if lod:
            m.box((x, y, pz + 0.28), (1.7, 0.65, 0.1), "matte", [0xe8dcc0, 0xc8682f, 0x2f7f86][i % 3])
            m.box((x + (0.75 if x > 9 else -0.75), y, pz + 0.5), (0.7, 0.65, 0.1), "matte", [0xe8dcc0, 0xc8682f, 0x2f7f86][i % 3], turn=(0, -0.7 if x > 9 else 0.7, 0))
            for a in (-0.7, 0.7):
                m.box((x + a, y, pz + 0.12), (0.08, 0.6, 0.24), "matte", DARKWOOD)
        else:
            m.blk(x - 0.85, y - 0.33, pz, x + 0.85, y + 0.33, pz + 0.3, "matte", 0xd8c49a, "tfblr")
    for x, y in ((13.3, -6.5), (13.4, 4.5), (6.5, 6.6)):
        m.rod((x, y, pz), (x, y, 2.8), 0.07, "bark", 0x6a4e36)
        k = (7, 12, 20)[lod]
        for j in range(1 if lod == FAR else 3):
            q0, q1 = j / (1 if lod == FAR else 3), (j + 1) / (1 if lod == FAR else 3)
            for i in range(k):
                a0, a1 = i / k * math.tau, (i + 1) / k * math.tau
                R0, R1 = 1.55 * (1 - q0) + 0.06, 1.55 * (1 - q1)
                h0, h1 = lerp(2.15, 3.2, q0) + 0.06 * (j > 0), lerp(2.15, 3.2, q1)
                p = [(x + R0 * math.cos(a0), y + R0 * math.sin(a0), h0), (x + R0 * math.cos(a1), y + R0 * math.sin(a1), h0), (x + R1 * math.cos(a1), y + R1 * math.sin(a1), h1), (x + R1 * math.cos(a0), y + R1 * math.sin(a0), h1)]
                m.poly(p if R1 > 0.01 else p[:3], "matte", m.jit(THATCH, 0.12))
        if lod:
            m.lathe([(1.5, 2.12), (0, 2.95)][::-1], "matte", 0x4a3c2a, at=(x, y, 0), sides=k)
    poles(m, (vx, -w - 0.5), (vx, -3.2), fz, 5)
    poles(m, (vx, 1.2), (vx, w + 0.3), fz, 6)
    poles(m, (x2 - 0.05, dy0), (x2 - 0.05, dy1), pz, 12)
    # --- chalets and the walks to them ---
    for x, y, t in ((9.6, 17.6, -2.4), (-9.6, 18.9, -0.4), (9.2, -17.4, 2.3), (-8.6, -17.6, 0.5)):
        rondavel(m, x, y, t, int(100 + x * 3 + y))
    for a, b, c, d in ((6.4, 7.4, 7.6, 14.0), (-1.2, -17.9, 0.0, -w - 0.4), (-5.8, -18.2, 6.6, -17.0), (4.9, 10.0, 7.6, 11.2)):
        deck(m, a, b, c, d, 0.42, True, shade(WOOD, 0.92))
    # --- the fire circle, to the right between two chalets ---
    fx, fy = 3.6, -13.2
    k = (8, 14, 24)[lod]
    m.lathe([(2.6, DOWN), (2.6, 0.12), (0, 0.14)], "dirt", 0xb88a62, at=(fx, fy, 0), sides=k)
    m.lathe([(0.8, 0.12), (0.72, 0.42), (0.5, 0.42), (0.45, 0.2)], "concrete", 0x6f665c, at=(fx, fy, 0), sides=k)
    m.lathe([(0.48, 0.24), (0.2, 0.4), (0, 0.42)], "lamp", 0x9a4a1a, at=(fx, fy, 0), sides=6)
    if lod:
        for i in range(5):
            a = i / 5 * math.tau
            m.rod((fx + 0.4 * math.cos(a), fy + 0.4 * math.sin(a), 0.25), (fx, fy, 0.95), 0.06, "bark", DARKWOOD)
        m.lathe([(0.16, 0.0), (0.22, 0.25), (0.05, 0.75), (0, 0.8)], "lamp", 0xb8641e, at=(fx, fy, 0.35), sides=5)
        for i in range(8):
            a = i / 8 * math.tau + 0.2
            m.tube((fx + 1.8 * math.cos(a) - 0.4 * math.sin(a), fy + 1.8 * math.sin(a) + 0.4 * math.cos(a), 0.36), (fx + 1.8 * math.cos(a) + 0.4 * math.sin(a), fy + 1.8 * math.sin(a) - 0.4 * math.cos(a), 0.36), 0.2, "bark", 0x7a5f46, sides=6 if lod == NEAR else 12)
    # --- trees, lanterns, and the sign by the road ---
    baobab(m, 11.6, 10.9, 0, 1.0)
    m.tree((-11.6, -12.4, -0.2), 7.4, 0x5c6e32)
    m.tree((-12.4, 11.4, -0.2), 6.6, 0x526a30)
    m.palm((13.2, -11.6, -0.2), 6.4)
    m.palm((2.0, 18.4, -0.2), 7.2)
    for x, y in ((7.0, 13.4), (0.4, -12.6), (-5.0, -16.6), (6.0, -16.6), (14.6, 9.0), (4.6, 11.6)):
        m.rod((x, y, -0.4), (x, y, 1.05), 0.05, "bark", DARKWOOD)
        m.lathe([(0.1, 0), (0.16, 0.12), (0.12, 0.32), (0, 0.4)], "lamp", 0xb8924e, at=(x, y, 1.05), sides=(4, 6, 10)[lod])
    for s in (1, -1):
        m.rod((15.0, -13.6 + s * 2.1, DOWN), (15.0, -13.6 + s * 2.1, 2.9), 0.16, "bark", 0x6a4e36)
    m.box((15.0, -13.6, 1.95), (0.16, 4.6, 1.25), "matte", 0x5a4028, bevel=0.04 if lod == CLOSE else 0)
    m.text("LODGE", (15.1, -13.6, 1.95), 1.0, GLOW, "lamp", wide=3.6, deep=0.06)
    if lod:
        for i in range(8):
            m.leaves((14.4 + r.uniform(-0.3, 0.3), -17.0 + i * 0.95, 0.25), 0.5, r.choice([0x5a7032, 0x7a8a4a, 0x8a5a3a]))
        for x, y in ((-10.8, -6), (-11.0, 0.5), (-10.6, 6.5), (4.4, 15.8), (-3.0, 16.6), (3.4, -10.9), (7.6, -10.6)):
            m.leaves((x, y, 0.35), r.uniform(0.6, 0.9), r.choice([0x5a7032, 0x6d7d3c]))
        # A open car for drives, by the walk.
        c = M(lod, 5)
        c.box((0, 0, 0.75), (3.9, 1.7, 0.6), "matte", 0x6a7048, bevel=0.06 if lod == CLOSE else 0)
        c.box((1.35, 0, 1.12), (1.2, 1.6, 0.22), "matte", 0x6a7048)
        for i, x in enumerate((0.35, -0.6, -1.5)):
            c.box((x, 0, 1.2 + i * 0.16), (0.5, 1.5, 0.12), "matte", 0x8a6a44)
            c.box((x - 0.28, 0, 1.45 + i * 0.16), (0.1, 1.5, 0.5), "matte", 0x8a6a44)
        for x in (0.75, -1.85):
            for s in (0.75, -0.75):
                c.rod((x, s, 1.0), (x, s, 2.45), 0.035, "metal", 0x3a3d32)
        c.box((-0.55, 0, 2.48), (3.0, 1.75, 0.06), "matte", 0xc8b48a)
        for x in (1.2, -1.25):
            for s in (1, -1):
                c.tube((x, s * 0.6, 0.42), (x, s * 0.9, 0.42), 0.42, "matte", 0x1e1f20, sides=9 if lod == NEAR else 18)
                c.tube((x, s * 0.8, 0.42), (x, s * 0.93, 0.42), 0.2, "metal", 0x8a8c80, sides=9 if lod == NEAR else 18)
        m.join(c, (12.0, -14.2, 0.0), (0, 0, 1.75))
    return m.weather(0.5, streak=0.1, tone=0.12).finish(0.6, 2.6)


if __name__ == "__main__":
    make("landmark_lodge", build)
