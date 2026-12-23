"""landmark_market: three long open halls of sheet iron, lanes full of umbrellas between them, lock-up shops along the back and a painted gateway.
Made for a plot 40 m deep and 50 m wide."""
from lib import *

RED, YEL, GRN, BLU, ORG, PUR, TEAL = 0xc23b2c, 0xe2ae2c, 0x2f7d4f, 0x2b5f9e, 0xd9702a, 0x7b3f86, 0x1f8c94
BRIGHT = [RED, YEL, GRN, BLU, ORG, PUR, TEAL, 0xb8325a]
FOOD = [0xb8301f, 0xc4391f, 0x5d8a2c, 0x7ca038, 0xe0a22a, 0xd8781f, 0x5a2c4a, 0xd8c48a, 0xe6d9b0, 0x8a5a30, 0x3f6b2a, 0xc9982f]
CLOTH = [0xb8432f, 0x2c5fa0, 0xe0b030, 0x2f7f5a, 0x7a3f82, 0xe8e0d0, 0xd8642a, 0x1f8c94, 0x3a3f4a, 0xc04a7a]
WOOD = 0x8a6644


def heap(m, x, y, z, r, c, h=None):
    """A pile of fruit, beans or meal."""
    h = h or r * 0.75
    n = 5 if m.lod == CLOSE else 4
    a0 = m.r.uniform(0, 1)
    ring = [(x + r * math.cos(a0 + i / n * math.tau), y + r * math.sin(a0 + i / n * math.tau), z) for i in range(n)]
    if m.lod == NEAR or r < 0.2:
        for i in range(n):
            m.poly([ring[i], ring[(i + 1) % n], (x, y, z + h)], "matte", m.jit(c, 0.24))
        return m
    mid = [(x + r * 0.62 * math.cos(a0 + (i + 0.5) / n * math.tau), y + r * 0.62 * math.sin(a0 + (i + 0.5) / n * math.tau), z + h * m.r.uniform(0.55, 0.85)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        m.poly([ring[i], ring[j], mid[i]], "matte", m.jit(c, 0.22))
        m.poly([ring[j], mid[j], mid[i]], "matte", m.jit(c, 0.22))
        m.poly([mid[i], mid[j], (x, y, z + h)], "matte", m.jit(shade(c, 1.12), 0.16))
    return m


def table(m, x, y, long, wide, turn, theme, z=0.0):
    """A stall table along y with goods for sale."""
    r = m.r
    t = M(m.lod, r.randrange(1 << 30))
    top = 0.82
    if m.lod == FAR:
        t.blk(-wide / 2, -long / 2, 0, wide / 2, long / 2, top + 0.15, "matte", shade(WOOD, 0.7), "tfb", mix(r.choice(FOOD), r.choice(CLOTH if theme == "cloth" else FOOD), 0.5))
        return m.join(t, (x, y, z), (0, 0, turn))
    cover = r.choice(CLOTH) if r.random() < 0.6 else WOOD
    t.blk(-wide / 2, -long / 2, top - 0.06, wide / 2, long / 2, top, "matte", shade(cover, 0.9), "tfblr", shade(cover, 1.0))
    if cover != WOOD and m.lod == NEAR:
        t.blk(-wide / 2 - 0.02, -long / 2 - 0.02, top - r.uniform(0.3, 0.6), wide / 2 + 0.02, long / 2 + 0.02, top - 0.06, "matte", t.jit(cover), "fblr")
    elif cover != WOOD:
        t.blk(-wide / 2 - 0.02, -long / 2 - 0.02, top - r.uniform(0.3, 0.6), wide / 2 + 0.02, long / 2 + 0.02, top - 0.01, "matte", t.jit(cover), "fblr")
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = sx * (wide / 2 - 0.08), sy * (long / 2 - 0.1)
            t.blk(a - 0.04, b - 0.04, 0, a + 0.04, b + 0.04, top - 0.06, "matte", shade(WOOD, 0.8), "fblr" if m.lod == CLOSE else "f" if sx > 0 else "b")
    if theme == "food":
        n = max(2, int(long / (0.52 if m.lod == CLOSE else 0.7)))
        c = [r.choice(FOOD) for _ in range(3)]
        for i in range(n):
            for s in (-1, 1):
                if r.random() < 0.9:
                    heap(t, s * wide * 0.24, -long / 2 + (i + 0.5) * long / n, top, (0.2 if m.lod == CLOSE else 0.26) + r.uniform(0, 0.05), c[(i // 2 + (s > 0)) % 3])
    elif theme == "crates":
        n = max(2, int(long / (0.62 if m.lod == CLOSE else 0.8)))
        for i in range(n):
            y0 = -long / 2 + i * long / n + 0.05
            for s in (0, 1):
                x0, h = -wide / 2 + 0.05 + s * (wide - 0.1) / 2, r.choice((0.2, 0.2, 0.42))
                c = r.choice(FOOD)
                t.blk(x0, y0, top, x0 + (wide - 0.1) / 2 - 0.04, y0 + long / n - 0.08, top + h, "matte", t.jit(0xb08a5a, 0.1), "tfblr" if m.lod == CLOSE else "tlr" + "bf"[s], shade(c, 0.8))
                if m.lod == CLOSE:
                    heap(t, x0 + (wide - 0.1) / 4 - 0.02, (y0 + y0 + long / n - 0.08) / 2, top + h - 0.03, 0.19, c, 0.13)
    elif theme == "cloth":
        n = max(3, int(long / (0.42 if m.lod == CLOSE else 0.7)))
        for i in range(n):
            y0 = -long / 2 + i * long / n + 0.03
            for s in (0, 1):
                z0, x0 = top, -wide / 2 + 0.06 + s * wide * 0.48
                k = r.randint(1, 2) if m.lod == CLOSE else 1
                h = 0.13 if m.lod == CLOSE else r.uniform(0.15, 0.4)
                for q in range(k):
                    t.blk(x0, y0, z0, x0 + wide * 0.42, y0 + long / n - 0.06, z0 + h, "matte", t.jit(r.choice(CLOTH), 0.1), "tfblr" if m.lod == CLOSE else "tlr" + "bf"[s])
                    z0 += h
    else:
        # Buckets, basins and pots.
        n = max(2, int(long / (0.5 if m.lod == CLOSE else 0.75)))
        for i in range(n):
            for s in (-1, 1):
                c, q, h = r.choice(BRIGHT), r.uniform(0.14, 0.22), r.uniform(0.18, 0.34)
                t.lathe([(q * 0.72, 0), (q, h), (0, h * 0.45)], "matte", c, at=(s * wide * 0.24, -long / 2 + (i + 0.5) * long / n, top), sides=4 if m.lod == NEAR else 9)
    return m.join(t, (x, y, z), (0, 0, turn))


def umbrella(m, x, y, r=1.35, h=2.35, c=None, d=None, tilt=0.0):
    c = c or m.r.choice(BRIGHT)
    d = d or m.r.choice([c, 0xeae4d6, m.r.choice(BRIGHT)])
    n = 8 if m.lod else 6
    a0 = m.r.uniform(0, 1)
    tip = (x, y, h + 0.42)
    pts = [(x + r * math.cos(a0 + i / n * math.tau), y + r * math.sin(a0 + i / n * math.tau), h - 0.05 + tilt * math.cos(a0 + i / n * math.tau)) for i in range(n)]
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        cc = m.jit(c if i % 2 else d, 0.05)
        m.poly([p, q, tip], "matte", cc)
        if m.lod:
            m.poly([q, p, tip], "matte", shade(cc, 0.6))
            m.poly([(*p[:2], p[2] - 0.16), (*q[:2], q[2] - 0.16), q, p], "matte", shade(cc, 0.94))
    if m.lod:
        m.rod((x, y, 0), (x, y, h + 0.4), 0.03, "matte", 0xd8d0c0)
    if m.lod == CLOSE:
        m.lathe([(0.22, 0), (0.2, 0.18), (0, 0.18)], "concrete", 0x9a948a, at=(x, y, 0), sides=6)


def sacks(m, x, y, n=4):
    for i in range(n):
        a, b = x + m.r.uniform(-0.7, 0.7), y + m.r.uniform(-0.7, 0.7)
        c = m.jit(m.r.choice([0xcfc09a, 0xe0dccb, 0x3a3a38, 0xc8b48a]), 0.08)
        s = (3, 4, 7)[m.lod]
        m.lathe([(0.24, 0), (0.31, 0.25), (0.28, 0.6), (0.12, 0.72), (0.17, 0.82), (0, 0.8)] if m.lod == CLOSE else [(0.27, 0), (0.29, 0.6), (0.08, 0.8)] if m.lod else [(0.3, 0), (0.2, 0.8)], "matte", c, at=(a, b, 0), sides=s)


def hall(m, y0, y1, x0, x1, eave, rise, col, vent=False, seed=0):
    """A long roof on posts with its ridge along x, tables below."""
    lod = m.lod
    mid = (y0 + y1) / 2
    w = (y1 - y0) / 2
    r = random.Random(seed)
    # Sheets of several ages.
    def tone(i, j):
        q = r.random()
        c = col if q < 0.72 else mix(col, 0x8a5236, 0.55) if q < 0.86 else mix(col, 0xb8b6ae, 0.6)
        return shade(c, r.uniform(0.86, 1.1))
    n = round((x1 - x0) / (1.1 if lod == CLOSE else 1.4 if lod else 2.4))
    k = (1, 2, 3)[lod]
    for s in (1, -1):
        for i in range(n):
            a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
            if s > 0:
                a, b = b, a
            for j in range(k):
                q0, q1 = j / k, (j + 1) / k
                up = 0.05 * (k - 1 - j)
                yy0, yy1 = mid + s * lerp(w, 0, q0), mid + s * lerp(w, 0, q1)
                zz0, zz1 = eave + rise * q0 + up, eave + rise * q1 + up
                c = tone(i, j)
                p = [(a, yy0, zz0), (b, yy0, zz0), (b, yy1, zz1), (a, yy1, zz1)]
                m.poly(p, "roof", c)
                if lod == CLOSE:
                    d = 0.05 if b > a else -0.05
                    m.poly([(a - d, yy0, zz0 + 0.004), (a, yy0, zz0 + 0.06), (a, yy1, zz1 + 0.06), (a - d, yy1, zz1 + 0.004)], "roof", shade(c, 1.05))
                    m.poly([(a, yy0, zz0 + 0.06), (a + d, yy0, zz0 + 0.004), (a + d, yy1, zz1 + 0.004), (a, yy1, zz1 + 0.06)], "roof", shade(c, 0.8))
        p = [(x0, mid + s * w, eave - 0.05), (x1, mid + s * w, eave - 0.05), (x1, mid, eave + rise - 0.05), (x0, mid, eave + rise - 0.05)]
        m.poly(p if s > 0 else p[::-1], "matte", 0x6a6258)
        e = [(x0, mid + s * w, eave - 0.18), (x1, mid + s * w, eave - 0.18), (x1, mid + s * w, eave + 0.1), (x0, mid + s * w, eave + 0.1)]
        m.poly(e[::-1] if s > 0 else e, "roof", shade(col, 0.72))
    if vent:
        # A raised ridge that lets the heat out.
        m.gable(x0 + 2, mid - 1.4, x1 - 2, mid + 1.4, eave + rise + 0.5, 0.55, shade(col, 1.08), over=0.35, across=1.1)
        m.blk(x0 + 2, mid - 1.2, eave + rise - 0.6, x1 - 2, mid + 1.2, eave + rise + 0.5, "matte", 0x2e2c2a, "fblr")
        if lod:
            for i in range(round((x1 - x0 - 4) / 1.5) + 1):
                x = x0 + 2 + i * 1.5
                for s in (1, -1):
                    m.bar((x, mid + s * 1.24, eave + rise - 0.6), (x, mid + s * 1.24, eave + rise + 0.5), 0.1, 0.06, "matte", 0xd8d2c4)
    elif lod:
        m.bar((x0, mid, eave + rise + 0.05), (x1, mid, eave + rise + 0.05), 0.4, 0.1, "roof", shade(col, 0.9), True)
    # Gable boards.
    for x, turn in ((x1, 1), (x0, -1)):
        p = [(x, mid - w, eave - 0.18), (x, mid + w, eave - 0.18), (x, mid + w, eave + 0.05), (x, mid, eave + rise + 0.05), (x, mid - w, eave + 0.05)]
        m.poly(p[::turn], "matte", shade(col, 0.8))
    # Posts and trusses.
    np = 7
    for i in range(np):
        x = lerp(x0 + 0.6, x1 - 0.6, i / (np - 1))
        for s in (1, -1):
            y = mid + s * (w - 0.7)
            if lod or i % 2 == 0:
                m.blk(x - 0.11, y - 0.11, 0, x + 0.11, y + 0.11, eave + 0.25, "metal", 0xcfc9ba, "fblr")
            if lod:
                m.blk(x - 0.2, y - 0.2, 0, x + 0.2, y + 0.2, 0.9, "concrete", [RED, BLU, GRN][seed % 3], "tfblr")
                m.bar((x, y, eave - 0.4), (x, y - s * 0.9, eave + 0.28), 0.07, 0.07, "metal", 0xb0aca0)
        if lod:
            m.bar((x, mid - w + 0.7, eave + 0.1), (x, mid + w - 0.7, eave + 0.1), 0.09, 0.12, "metal", 0xb0aca0)
            m.bar((x, mid, eave + 0.1), (x, mid, eave + rise - 0.1), 0.08, 0.08, "metal", 0xb0aca0)
            if i % 2:
                m.blk(x - 0.6, mid - 0.09, eave - 0.05, x + 0.6, mid + 0.09, eave + 0.03, "lamp", 0x8a8672, "dfblr")
    # A slab, and the stalls.
    m.blk(x0, y0 + 0.3, 0, x1, y1 - 0.3, 0.12, "concrete", 0xb0a48e, "fblr")
    m.ground(x0, y0 + 0.3, x1, y1 - 0.3, 0.12, "concrete", 0xb0a48e, 2.4)
    themes = ["food", "crates", "food", "cloth", "pots", "food"]
    for row, y in enumerate((y0 + 1.6, mid - 0.85, mid + 0.85, y1 - 1.6)):
        nt = 10
        for i in range(nt):
            if lod == FAR and row in (1, 2) or row in (1, 2) and i % 2:
                continue
            x = lerp(x0 + 1.6, x1 - 1.6, i / (nt - 1))
            if r.random() < 0.08:
                continue
            table(m, x, y, 2.6, 1.0, math.pi / 2, themes[(i // 2 + row + seed) % 6], 0.12)
            if lod == CLOSE and r.random() < 0.2:
                sacks(m, x, y + 1.0 * (1 if row % 2 else -1), 2)


def build(lod):
    m = M(lod, 33)
    r = m.r
    halls = [(-24.2, -14.2, -15.4, 17.6, 3.5, 1.7, 0x456c7c, False), (-6.0, 6.0, -15.4, 16.2, 4.1, 2.1, 0x9c452e, True), (14.2, 24.2, -15.4, 17.6, 3.5, 1.7, 0x4a6848, False)]
    for i, (y0, y1, x0, x1, e, up, c, v) in enumerate(halls):
        hall(m, y0, y1, x0, x1, e, up, c, v, i)
    # --- the lanes ---
    for lane, (a, b) in enumerate(((-14.2, -6.0), (6.0, 14.2))):
        mid = (a + b) / 2
        if lod:
            m.ground(-16, a + 0.2, 20.5, b - 0.2, 0.03, "dirt", 0x9c7350, 2.0, 0.05)
        for i in range(9):
            x = -13.8 + i * 3.7
            for s in (1, -1):
                if r.random() < 0.06:
                    continue
                y = mid + s * 2.3 + r.uniform(-0.3, 0.3)
                xx = x + r.uniform(-0.4, 0.4)
                umbrella(m, xx, y, r.uniform(1.15, 1.6), r.uniform(2.1, 2.5))
                th = r.choice(["food", "crates", "cloth", "pots", "food"])
                table(m, xx + 0.5, y, 1.9, 0.9, r.uniform(-0.15, 0.15), th)
                if lod and r.random() < 0.3:
                    sacks(m, xx - 0.8, y + s * 0.4, 3)
        if lod:
            # Cloths spread on the ground with goods.
            for i in range(9):
                x, y = -15 + i * 4.0 + r.uniform(-0.6, 0.6), mid + r.uniform(-0.3, 0.3) - 0.2
                c = r.choice(CLOTH)
                m.poly([(x - 0.75, y - 0.5, 0.06), (x + 0.75, y - 0.55, 0.06), (x + 0.8, y + 0.5, 0.06), (x - 0.7, y + 0.55, 0.06)], "matte", c)
                for k in range(4):
                    heap(m, x - 0.45 + (k % 2) * 0.8, y - 0.24 + (k // 2) * 0.46, 0.06, 0.2, r.choice(FOOD))
    # --- lock-up shops along the back ---
    n = 13
    names = ["TAILOR", "PHONES", "TEA ROOM", "SHOES", "HAIR", "HARDWARE", "MAIZE MILL", "RADIO", "CHEMIST", "SEEDS", "BICYCLES", "FISH", "BREAD"]
    for i in range(n):
        y0, y1 = -24.6 + i * 49.2 / n, -24.6 + (i + 1) * 49.2 / n
        c = [0xd8c08a, 0x8fb5b0, 0xd99a72, 0xc9d0b0, 0xe0d6c2, 0xb8a0b4, 0x9ab4cc][i % 7]
        m.wall((-17.3, y0), (0, 1), y1 - y0, 0, 3.1, [(0.6, y1 - y0 - 0.6, 0.12, 2.4, "roll" if (i * 5) % 7 else "void", BRIGHT[(i * 3) % 8])], "concrete", c, 0.25)
        m.blk(-17.3, y0 + 0.02, 2.55, -17.2, y1 - 0.02, 3.3, "matte", BRIGHT[(i * 3 + 2) % 8], "tdflr")
        if lod:
            m.text(names[i], (-17.13, (y0 + y1) / 2, 2.92), 0.4, 0xf2ecdc, deep=0.04)
            m.poly([(-17.2, y0 + 0.1, 2.5), (-15.9, y0 + 0.1, 2.2), (-15.9, y1 - 0.1, 2.2), (-17.2, y1 - 0.1, 2.5)][:2] + [(-15.9, y1 - 0.1, 2.2), (-17.2, y1 - 0.1, 2.5)], "roof", m.jit(BRIGHT[(i * 5 + 1) % 8], 0.1))
            m.poly([(-17.2, y1 - 0.1, 2.48), (-15.9, y1 - 0.1, 2.18), (-15.9, y0 + 0.1, 2.18), (-17.2, y0 + 0.1, 2.48)], "matte", 0x5a544c)
    m.wall((-19.8, 24.6), (0, -1), 49.2, 0, 3.0, [(1.4 + i * 3.78, 2.2 + i * 3.78, 1.6, 2.3, "louvre", 0x6a6a64) for i in range(n)], "concrete", 0xc9b99a)
    for s in (1, -1):
        m.wall((-17.3 if s > 0 else -19.8, 24.6 * s), (-s, 0), 2.5, 0, 3.0, [], "concrete", 0xc9b99a)
    m.slope((-20.1, 24.9, 3.0), (-20.1, -24.9, 3.0), (-17.1, -24.9, 3.55), (-17.1, 24.9, 3.55), "roof", 0x9a8a74, 1.1, 2, 0.12, 0.08)
    m.poly([(-17.1, -24.9, 3.0), (-17.1, 24.9, 3.0), (-17.1, 24.9, 3.55), (-17.1, -24.9, 3.55)], "matte", 0x8a7a66)
    # --- the gateway ---
    gx, z = 20.4, 5.2
    for s in (1, -1):
        m.blk(gx - 0.5, s * 5.2 - 0.55, 0, gx + 0.5, s * 5.2 + 0.55, z + 1.9, "concrete", 0xe2b13a, "tfblr")
        if lod:
            for i in range(7):
                m.poly([(gx + 0.52, s * 5.2 - 0.55, 0.5 + i * 0.9), (gx + 0.52, s * 5.2 + 0.55, 0.5 + i * 0.9), (gx + 0.52, s * 5.2, 1.2 + i * 0.9)], "matte", [RED, GRN, BLU][i % 3])
            m.blk(gx - 0.7, s * 5.2 - 0.75, 0, gx + 0.7, s * 5.2 + 0.75, 0.4, "concrete", 0xa8a090)
            m.blk(gx - 0.65, s * 5.2 - 0.7, z + 1.9, gx + 0.65, s * 5.2 + 0.7, z + 2.1, "concrete", RED)
            m.lathe([(0.42, 0), (0.5, 0.35), (0.25, 0.7), (0.32, 0.85), (0, 0.85)], "matte", 0x9a4f2e, at=(gx, s * 5.2, z + 2.1), sides=8 if lod == NEAR else 16)
    # A curved board with the name.
    k = 10 if lod else 4
    top = [(lerp(-4.7, 4.7, i / k), z + 1.5 + 0.9 * math.sin(i / k * math.pi)) for i in range(k + 1)]
    for x, turn in ((gx + 0.22, 1), (gx - 0.22, -1)):
        p = [(x, -4.7, z - 0.2), (x, 4.7, z - 0.2)] + [(x, a, b) for a, b in top[::-1]]
        m.poly(p[::turn], "matte", 0x1f6f63)
    m.strip([(gx + 0.22, a, b) for a, b in top], [(gx - 0.22, a, b) for a, b in top], "matte", YEL)
    m.poly([(gx + 0.22, -4.7, z - 0.2), (gx - 0.22, -4.7, z - 0.2), (gx - 0.22, 4.7, z - 0.2), (gx + 0.22, 4.7, z - 0.2)], "matte", 0x164f48)
    m.text("MARKET", (gx + 0.27, 0, z + 0.8), 1.75, 0xb0a070, "lamp", wide=7.4, deep=0.12)
    if lod:
        m.text("MARKET", (gx - 0.27, 0, z + 0.8), 1.75, 0xb0a070, "lamp", turn=math.pi, wide=7.4, deep=0.12)
        # Strings of small flags along the lanes.
        for y in (-10.1, 10.1):
            for x0 in (-14, -2, 10):
                a, b = Vector((x0, y - 3.9, 4.0)), Vector((x0 + 9, y + 3.9, 4.0))
                for i in range(16):
                    q0, q1 = i / 16, (i + 1) / 16
                    p0, p1 = [a.lerp(b, q) - Vector((0, 0, 0.9 * math.sin(q * math.pi))) for q in (q0, q1)]
                    c = BRIGHT[i % 8]
                    t = p0.lerp(p1, 0.5) - Vector((0, 0, 0.42))
                    m.poly([p0, p1, t], "matte", c)
                    m.poly([p1, p0, t], "matte", c)
    # Bulbs on wires for the evening.
    for y in (-10.1, 10.1):
        for i in range(12 if lod else 6):
            x = lerp(-14.5, 17.5, i / (11 if lod else 5))
            z = 3.35 - 0.3 * (i % 2)
            q = 0.13 if lod else 0.2
            m.lathe([(0, -q), (q, 0), (0, q)], "lamp", 0xb8a070, at=(x, y + (0.5 if i % 2 else -0.5), z), sides=4)
        if lod:
            for i in range(11):
                a, b = [(lerp(-14.5, 17.5, j / 11), y + (0.5 if j % 2 else -0.5), 3.47 - 0.3 * (j % 2)) for j in (i, i + 1)]
                m.bar(a, b, 0.014, 0.014, "matte", 0x4a4640)
    # Water tower, trees, a hand cart and a pick-up being unloaded.
    m.tank((-18.4, -22.0, 3.3), 1.05, 2.0, 0x2c5a8a, 3.6)
    m.tree((19.2, -12.5, 0), 7.0, 0x44602c)
    m.tree((19.6, 13.0, 0), 6.2, 0x4c6630)
    if lod:
        for x, y in ((21.3, -8.6), (21.5, 8.4)):
            m.box((x, y, 0.72), (1.7, 0.95, 0.1), "matte", WOOD)
            for s in (1, -1):
                m.tube((x, y + s * 0.48, 0.38), (x, y + s * 0.58, 0.38), 0.38, "matte", 0x2a2a2a, sides=8 if lod == NEAR else 16)
                m.box((x, y + s * 0.45, 0.92), (1.7, 0.05, 0.3), "matte", WOOD)
                m.bar((x + 0.8, y + s * 0.4, 0.75), (x + 1.7, y + s * 0.3, 0.95), 0.05, 0.05, "matte", WOOD)
            for i in range(3):
                heap(m, x - 0.5 + i * 0.5, y, 0.78, 0.36, [0x5f8a30, 0xd8a030, 0x5f8a30][i], 0.42)
        for y in (-23, -20.5, -17.5, 17, 20, 23):
            sacks(m, 19.6, y, 4)
        for i in range(12):
            y = r.choice((-1, 1)) * r.uniform(15, 24)
            c = r.choice(BRIGHT)
            m.lathe([(0.2, 0), (0.28, 0.36), (0.24, 0.36), (0, 0.1)], "matte", c, at=(18.7 + r.uniform(0, 1.6), y, 0), sides=5 if lod == NEAR else 14)
    m.vehicle((20.9, 20.6, 0.02), math.pi / 2, "minibus", 0x3d7fb0, 0xe8e4da)
    return m.weather(0.7, streak=0.12, tone=0.12).finish(0.62, 2.4)


if __name__ == "__main__":
    make("landmark_market", build)
