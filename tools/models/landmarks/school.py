"""landmark_school: two floors of classrooms along the back and low blocks on both sides of a yard, with a netball court and a flagpole without a flag.
Made for a plot 28 m deep and 46 m wide."""
from lib import *

WALL, BLUE, ROOF, TRIM = 0xe6d3a4, 0x2f6488, 0x4a6f86, 0xf1ebda
SHAPES = [0xd8452f, 0xe8b52e, 0x3a8a58, 0x2f78b0, 0xd9702a, 0x7b4a92]


def veranda(m, a, b, n, out, z0, z1, floor, col=TRIM):
    """Posts and a low wall between a and b on the floor at z0; out is the way the yard lies."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        if m.lod == FAR and i % 2:
            continue
        m.blk(p.x - 0.1, p.y - 0.1, z0, p.x + 0.1, p.y + 0.1, z1, "matte", col, "fblr")
        if m.lod:
            m.blk(p.x - 0.15, p.y - 0.15, z0, p.x + 0.15, p.y + 0.15, z0 + 0.9, "matte", BLUE, "tfblr")


def painted(m, F, long, z, r):
    """A frieze of simple shapes on a wall. F(a, z, d) gives a place on it."""
    if m.lod == FAR:
        return
    n = int(long / 1.15)
    for i in range(n):
        a, c, k = (i + 0.5) * long / n, SHAPES[i % 6], i % 4
        if k == 0:
            pts = [(-0.32, -0.32), (0.32, -0.32), (0.32, 0.32), (-0.32, 0.32)]
        elif k == 1:
            pts = [(-0.38, -0.32), (0.38, -0.32), (0, 0.36)]
        elif k == 2:
            pts = [(0.36 * math.cos(j / 10 * math.tau), 0.36 * math.sin(j / 10 * math.tau)) for j in range(10)]
        else:
            pts = [((0.4 if j % 2 == 0 else 0.17) * math.cos((j / 10 + 0.25) * math.tau), (0.4 if j % 2 == 0 else 0.17) * math.sin((j / 10 + 0.25) * math.tau)) for j in range(10)]
            mid = F(a, z, 0.03)
            q = [F(a + u, z + v, 0.03) for u, v in pts]
            for j in range(10):
                m.poly([q[j], q[(j + 1) % 10], mid], "matte", c)
            continue
        m.poly([F(a + u, z + v, 0.03) for u, v in pts], "matte", c)


def build(lod):
    m = M(lod, 61)
    r = m.r
    S = 3.3
    # --- the yard: swept red earth, then the court ---
    z = 0.03 if lod else 0.06
    m.ground(-4.6, -13.2, 13.6, 13.2, z, "dirt", 0xb0734c, 2.0, 0.05)
    e = z + (0.02 if lod else 0.05)
    m.ground(-2.6, -10.6, 8.2, 4.4, e, "concrete", 0x3f6f78, 2.7, 0.03)
    f = e + (0.012 if lod else 0.05)
    def line(x0, y0, x1, y1, w=0.09 if lod else 0.16):
        m.poly([(min(x0, x1) - w / 2, min(y0, y1) - w / 2, f), (max(x0, x1) + w / 2, min(y0, y1) - w / 2, f), (max(x0, x1) + w / 2, max(y0, y1) + w / 2, f), (min(x0, x1) - w / 2, max(y0, y1) + w / 2, f)], "paint", 0xf2efe2)
    cx0, cx1, cy0, cy1 = -1.8, 7.4, -10.0, 3.8
    for q in ((cx0, cy0, cx1, cy0), (cx0, cy1, cx1, cy1), (cx0, cy0, cx0, cy1), (cx1, cy0, cx1, cy1), (cx0, cy0 + 4.6, cx1, cy0 + 4.6), (cx0, cy1 - 4.6, cx1, cy1 - 4.6)):
        line(*q)
    mx, my = (cx0 + cx1) / 2, (cy0 + cy1) / 2
    n = 8 if lod < CLOSE else 18
    def arc(x, y, rad, t0, t1, k):
        for i in range(k):
            a, b = lerp(t0, t1, i / k), lerp(t0, t1, (i + 1) / k)
            m.poly([(x + rad * math.cos(a), y + rad * math.sin(a), f), (x + (rad + 0.1) * math.cos(a), y + (rad + 0.1) * math.sin(a), f), (x + (rad + 0.1) * math.cos(b), y + (rad + 0.1) * math.sin(b), f), (x + rad * math.cos(b), y + rad * math.sin(b), f)], "paint", 0xf2efe2)
    arc(mx, my, 0.8, 0, math.tau, n)
    arc(mx, cy0, 3.0, 0, math.pi, n)
    arc(mx, cy1, 3.0, math.pi, math.tau, n)
    for y in (cy0, cy1):
        m.rod((mx, y, 0), (mx, y, 3.05), 0.05, "metal", 0xe8e4d8)
        if lod:
            k = 8
            for i in range(k):
                a, b = i / k * math.tau, (i + 1) / k * math.tau
                q = y + (0.3 if y < 0 else -0.3)
                m.bar((mx + 0.24 * math.cos(a), q + 0.24 * math.sin(a), 3.05), (mx + 0.24 * math.cos(b), q + 0.24 * math.sin(b), 3.05), 0.04, 0.04, "matte", 0xd8542a)
    # --- the long block at the back: two floors with galleries ---
    x0, x1, w = -13.4, -7.4, 22.2
    rooms = 6
    long = 2 * w
    gap = long / rooms
    ops = []
    for fl in (0, 1):
        for i in range(rooms):
            a = i * gap
            ops += [(a + 0.7, a + 1.65, fl * S + 0.12, fl * S + 2.3, "door", [0xc23b2c, 0xe0a82c, 0x2f7d4f, 0x2b5f9e, 0xd9702a, 0x7b3f86][i])]
            ops += [(a + 2.3 + k * 1.65, a + 3.65 + k * 1.65, fl * S + 1.0, fl * S + 2.3, "win", TRIM, 0.3, 3, 2) for k in range(3)]
    m.wall((x1, -w), (0, 1), long, 0, 2 * S, ops, "concrete", WALL, 0.14)
    ops = [(i * gap + 0.9 + k * 2.0, i * gap + 2.4 + k * 2.0, fl * S + 1.1, fl * S + 2.4, "win", TRIM, 0.3, 3, 2) for fl in (0, 1) for i in range(rooms) for k in range(3)]
    m.wall((x0, w), (0, -1), long, 0, 2 * S, ops, "concrete", WALL, 0.14)
    for s in (1, -1):
        m.wall((x1 if s > 0 else x0, s * w), (-s, 0), x1 - x0, 0, 2 * S, [(2.2, 3.8, S + 1.1, S + 2.4, "win", TRIM, 0.3, 3, 2)], "concrete", WALL, 0.14)
    # The blue lower wall, a hand's breadth proud.
    d = 0.03
    if lod:
        m.poly([(x0 - d, w + d, 0), (x0 - d, -w - d, 0), (x0 - d, -w - d, 1.05), (x0 - d, w + d, 1.05)], "concrete", BLUE)
        for s in (1, -1):
            p = [(x0 - d, s * (w + d), 0), (x1 + d, s * (w + d), 0), (x1 + d, s * (w + d), 1.05), (x0 - d, s * (w + d), 1.05)]
            m.poly(p if s < 0 else p[::-1], "concrete", BLUE)
            painted(m, lambda a, z, q, s=s: ((x0 + 0.4 + a) if s < 0 else (x1 - 0.4 - a), s * (w + q), z), 5.2, 3.0, r)
        for i in range(rooms):
            a = -w + i * gap
            for u, v in ((0.0, 0.6), (1.75, gap)):
                for fl in (0, 1):
                    m.poly([(x1 + d, a + u, fl * S + 0.12), (x1 + d, a + v, fl * S + 0.12), (x1 + d, a + v, fl * S + 0.95), (x1 + d, a + u, fl * S + 0.95)], "concrete", BLUE)
    # Gallery floor, posts, rails and the stairs at one end.
    gx = x1 + 2.1
    m.blk(x1, -w, S - 0.2, gx, w, S, "concrete", TRIM, "dflr")
    m.ground(x1, -w, gx, w, S, "concrete", 0xc4b89e, 2.2)
    m.blk(x1, -w - 0.2, 0, gx + 0.15, w + 0.2, 0.14, "concrete", 0xbfb298, "tflr")
    n = 12
    veranda(m, (gx - 0.12, -w + 0.12), (gx - 0.12, w - 0.12), n, 1, 0.14, 2 * S, 0)
    m.blk(gx - 0.08, -w, S, gx, w, S + 0.35, "concrete", BLUE, "tfblr")
    m.rail([(gx - 0.05, -w, S), (gx - 0.05, w, S)], 1.05, TRIM, 0.9 if lod == CLOSE else 1.85, 3)
    # The roof over both, higher at the ridge than over the gallery.
    m.gable(x0, -w, gx + 0.2, w, 2 * S, 2.3, ROOF, 0.55, "y", 1.0, 3, 0.12, wall=WALL, rib=lod == CLOSE)
    if lod:
        for y in (-14, 0, 14):
            m.lathe([(0.32, 0), (0.32, 0.45), (0.55, 0.5), (0, 0.9)], "metal", 0xb0b4b4, at=((x0 + gx) / 2, y, 2 * S + 2.2), sides=8)
        # Stairs at the left end.
        k = 9 if lod == NEAR else 18
        for i in range(k):
            q0, q1 = i / k, (i + 1) / k
            y = lerp(w - 6.2, w - 1.4, q0)
            m.blk(gx, y, 0, gx + 1.3, lerp(w - 6.2, w - 1.4, q1), S * q1, "concrete", 0xc9bfa8, "tfr")
        m.poly([(gx, w - 1.4, 0), (gx + 1.3, w - 1.4, 0), (gx + 1.3, w - 1.4, S), (gx, w - 1.4, S)][::-1], "concrete", BLUE)
        m.blk(gx, w - 1.4, S - 0.2, gx + 1.3, w, S, "concrete", 0xc9bfa8, "tdfr")
        m.rail([(gx + 1.25, w - 6.2, 0), (gx + 1.25, w - 1.4, S), (gx + 1.25, w, S)], 1.0, TRIM)
    # --- the low blocks on both sides ---
    for s in (1, -1):
        a, b = -3.8, 12.6
        ya, yb = sorted((s * 15.2, s * 21.2))
        inner = s * 15.2
        long = b - a
        rooms = 2 if s > 0 else 3
        gap = long / rooms
        def yard(n, rooms=rooms, gap=gap):
            out = []
            for i in range(rooms):
                q = i * gap
                k = 4 if rooms == 2 else 2
                out += [(q + 0.5, q + 1.45, 0.14, 2.3, "door", SHAPES[(i * 2 + (s > 0)) % 6])]
                out += [(q + 2.0 + j * 1.5, q + 3.2 + j * 1.5, 1.05, 2.3, "win", TRIM, 0.35, 2, 2) for j in range(k)]
            return out
        def outer(n):
            return [(0.9 + i * 2.1, 2.3 + i * 2.1, 1.1, 2.3, "win", TRIM, 0.3, 3, 2) for i in range(int((n - 1.2) / 2.1))]
        if s > 0:
            m.wall((a, inner), (1, 0), long, 0, 3.1, yard(long), "concrete", WALL, 0.14)
            m.wall((b, yb), (-1, 0), long, 0, 3.1, outer(long), "concrete", WALL, 0.14)
        else:
            m.wall((b, inner), (-1, 0), long, 0, 3.1, yard(long), "concrete", WALL, 0.14)
            m.wall((a, ya), (1, 0), long, 0, 3.1, outer(long), "concrete", WALL, 0.14)
        m.wall((b, ya), (0, 1), yb - ya, 0, 3.1, [], "concrete", WALL)
        m.wall((a, yb), (0, -1), yb - ya, 0, 3.1, [(2.0, 4.0, 1.1, 2.3, "win", TRIM, 0.3, 3, 2)], "concrete", WALL, 0.14)
        if lod:
            m.poly([(b + d, ya, 0), (b + d, yb, 0), (b + d, yb, 0.95), (b + d, ya, 0.95)], "concrete", BLUE)
            p = [(a, s * (21.2 + d), 0), (b, s * (21.2 + d), 0), (b, s * (21.2 + d), 0.95), (a, s * (21.2 + d), 0.95)]
            m.poly(p if s < 0 else p[::-1], "concrete", BLUE)
            painted(m, lambda q, z, o: (b + o, ya + 0.4 + q, z), yb - ya - 0.8, 2.0, r)
        # Veranda and roof as one long slope to the yard.
        v = inner - s * 1.8
        m.blk(a, min(v, inner), 0, b, max(v, inner), 0.14, "concrete", 0xbfb298, "tfb" + ("r" if s > 0 else "l"))
        veranda(m, (a + 0.15, v + s * 0.12), (b - 0.15, v + s * 0.12), 5, 1, 0.14, 2.75, 0)
        m.gable(a, min(v, s * 21.2), b, max(v, s * 21.2), 2.85, 1.9, 0x9c4a38 if s < 0 else ROOF, 0.45, "x", 1.0, 3, 0.12, wall=WALL, rib=lod == CLOSE)
        if lod:
            for i in range(2):
                m.bench((a + 3.5 + i * 7.5, inner - s * 0.6, 0.14), math.pi / 2, 1.9)
    # --- flagpole on its round step, and it carries no flag ---
    px, py = 10.6, 6.2
    m.lathe([(1.5, 0), (1.5, 0.22), (1.05, 0.24), (1.05, 0.46), (0.6, 0.48), (0.6, 0.7), (0, 0.7)], "concrete", 0xe4dcc6, at=(px, py, 0), sides=(6, 12, 24)[lod])
    m.rod((px, py, 0.6), (px, py, 9.4), 0.075, "metal", 0xf0f0ec, sides=(4, 6, 12)[lod], r2=0.045)
    m.lathe([(0, -0.16), (0.15, 0), (0, 0.16)], "metal", 0xd0a040, at=(px, py, 9.5), sides=8)
    if lod:
        m.bar((px + 0.11, py, 1.4), (px + 0.09, py, 9.1), 0.018, 0.018, "matte", 0xd8d4c8)
        for i in range(8):
            a = i / 8 * math.tau
            m.lathe([(0.17, 0), (0.2, 0.18), (0, 0.24)], "concrete", 0xffffff if i % 2 else BLUE, at=(px + 2.2 * math.cos(a), py + 2.2 * math.sin(a), 0), sides=6)
    # A big shade tree with a seat round it, swings, tank and tap.
    m.tree((9.4, 10.4, 0), 6.8, 0x466028)
    m.tree((-1.6, 9.6, 0), 6.0, 0x50692e)
    m.tank((-5.0, -20.4, 0), 1.0, 2.0, 0x2b3d34, 2.4)
    if lod:
        for i in range(6):
            a = i / 6 * math.tau
            m.box((9.4 + 1.1 * math.cos(a), 10.4 + 1.1 * math.sin(a), 0.42), (0.4, 1.2, 0.07), "matte", 0x8a5f3c, turn=(0, 0, a))
            m.box((9.4 + 1.1 * math.cos(a + 0.5), 10.4 + 1.1 * math.sin(a + 0.5), 0.2), (0.1, 0.1, 0.4), "matte", 0x6a4a30, turn=(0, 0, a))
        # Swings and a climbing frame by the front.
        for y in (-12.4, -8.9):
            for s in (1, -1):
                m.rod((11.2 + s * 0.9, y, 0), (11.2, y, 2.5), 0.05, "metal", 0xd9702a)
        m.rod((11.2, -12.5, 2.5), (11.2, -8.8, 2.5), 0.05, "metal", 0xd9702a)
        for y in (-11.7, -10.65, -9.6):
            for k in (-0.2, 0.2):
                m.bar((11.2, y + k, 2.5), (11.35, y + k, 0.5), 0.02, 0.02, "metal", 0x9aa0a4)
            m.box((11.35, y, 0.48), (0.22, 0.5, 0.05), "matte", 0x2b5f9e)
        for i in range(4):
            c = SHAPES[i]
            x = 10.0 + i * 0.75
            for y in (-5.6, -3.4):
                m.rod((x, y, 0), (x, y, 1.9 + 0.2 * (i % 2)), 0.045, "metal", c)
            m.rod((x, -5.6, 1.9 + 0.2 * (i % 2)), (x, -3.4, 1.9 + 0.2 * (i % 2)), 0.045, "metal", c)
        for y in (-5.6, -4.5, -3.4):
            for zz in (0.7, 1.4):
                m.rod((10.0, y, zz), (12.25, y, zz), 0.035, "metal", SHAPES[5])
        # The bell: an old wheel rim on a frame.
        m.bar((-4.0, 11.6, 0), (-4.0, 11.6, 2.4), 0.12, 0.12, "matte", 0x6a4a30)
        m.bar((-4.0, 12.8, 0), (-4.0, 12.8, 2.4), 0.12, 0.12, "matte", 0x6a4a30)
        m.bar((-4.0, 11.4, 2.4), (-4.0, 13.0, 2.4), 0.12, 0.12, "matte", 0x6a4a30)
        m.tube((-4.05, 12.2, 1.7), (-3.95, 12.2, 1.7), 0.32, "metal", 0x7a4a34, sides=10)
    # --- front wall, gate and sign ---
    gx = 15.2
    for a, b in ((-22.0, -3.0), (3.0, 22.0)):
        m.blk(gx - 0.12, a, 0, gx + 0.12, b, 1.1, "concrete", WALL, "tfblr")
        if lod:
            m.poly([(gx + 0.13, a, 0), (gx + 0.13, b, 0), (gx + 0.13, b, 0.5), (gx + 0.13, a, 0.5)], "concrete", BLUE)
            k = int((b - a) / 3.2)
            for i in range(k + 1):
                y = lerp(a, b, i / k)
                m.blk(gx - 0.2, y - 0.2, 0, gx + 0.2, y + 0.2, 1.45, "concrete", TRIM, "tfblr")
        m.hedge((gx - 0.9, a + 0.5), (gx - 0.9, b - 0.5), 0.8, 0.95)
    for s in (1, -1):
        m.blk(gx - 0.3, s * 3.3 - 0.3, 0, gx + 0.3, s * 3.3 + 0.3, 4.4, "concrete", BLUE, "tfblr")
    m.blk(gx - 0.16, -3.8, 3.2, gx + 0.16, 3.8, 4.6, "matte", TRIM, "tdfblr")
    m.text("SCHOOL", (gx + 0.2, 0, 3.9), 1.15, BLUE, wide=5.6, deep=0.1)
    if lod:
        for i in range(7):
            m.lathe([(0, -0.17), (0.17, 0), (0, 0.17)], "matte", SHAPES[i % 6], at=(gx, -3.3 + i * 1.1, 4.78), sides=6)
        m.ground(13.4, -2.8, 16.8, 2.8, 0.035, "paving", 0xc2b498, 1.7, 0.04)
        for s in (1, -1):
            for i in range(8):
                m.bar((gx - 0.2 - i * 0.32, s * 2.85, 0.1), (gx - 0.2 - i * 0.32, s * 2.85, 1.8), 0.04, 0.04, "metal", 0x2f4a5c)
            for zz in (0.3, 1.5):
                m.bar((gx - 0.1, s * 2.85, zz), (gx - 2.5, s * 2.85, zz), 0.05, 0.05, "metal", 0x2f4a5c)
    return m.weather(0.9, streak=0.16, tone=0.12).finish(0.6, 2.4)


if __name__ == "__main__":
    make("landmark_school", build)
