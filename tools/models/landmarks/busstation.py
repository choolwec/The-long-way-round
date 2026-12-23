"""landmark_busstation: three wing roofs over marked bays with buses waiting, a ticket hall with a clock across the back, and kiosks.
Made for a plot 34 m deep and 54 m wide."""
from lib import *

TEAL, CREAM, ORG, GREY = 0x34666e, 0xe9e2d0, 0xd9742c, 0x9aa0a2
BUS = [0x2f7f5a, 0xe2ae2c, 0xb8402c, 0x2c5fa0, 0xe8e2d4]


def canopy(m, x, y0, y1):
    """A butterfly roof on a row of single posts, with a raised platform, benches and bay signs."""
    lod = m.lod
    n = 5
    w = 3.1
    # The platform.
    m.blk(x - 1.5, y0 + 0.4, 0, x + 1.5, y1 - 0.4, 0.17, "concrete", 0xcfc8b8, "fblr")
    m.ground(x - 1.5, y0 + 0.4, x + 1.5, y1 - 0.4, 0.17, "paving", 0xc4b89e, 1.5 if lod == CLOSE else 3.0, 0.03)
    if lod:
        for s in (1, -1):
            m.poly([(x + s * 1.5 - 0.22 * (s > 0), y0 + 0.4, 0.185), (x + s * 1.5 + 0.22 * (s < 0), y0 + 0.4, 0.185), (x + s * 1.5 + 0.22 * (s < 0), y1 - 0.4, 0.185), (x + s * 1.5 - 0.22 * (s > 0), y1 - 0.4, 0.185)], "matte", 0xe2b13a)
    k = (5, 18, 44)[lod]
    def prof(t):
        # From the middle out: a gutter, then a rising wing with a curled lip.
        return 4.15 + 0.85 * t ** 1.4
    ts = [0.0, 0.5, 1.0] if lod < CLOSE else [0.0, 0.3, 0.6, 0.85, 1.0]
    for s in (1, -1):
        for i in range(k):
            a, b = lerp(y0, y1, i / k), lerp(y0, y1, (i + 1) / k)
            c = m.jit(TEAL if (i // (2 if lod else 1)) % 6 else mix(TEAL, 0xffffff, 0.12), 0.07)
            for t0, t1 in zip(ts, ts[1:]):
                p = [(x + s * w * t0, a, prof(t0)), (x + s * w * t1, a, prof(t1)), (x + s * w * t1, b, prof(t1)), (x + s * w * t0, b, prof(t0))]
                m.poly(p if s > 0 else p[::-1], "roof", c)
            if lod:
                p = [(x, a, prof(0) - 0.1), (x, b, prof(0) - 0.1), (x + s * w, b, prof(1) - 0.1), (x + s * w, a, prof(1) - 0.1)]
                m.poly(p if s > 0 else p[::-1], "matte", 0xd9d6ca)
        e = [(x + s * w, y0, prof(1) - 0.24), (x + s * w, y1, prof(1) - 0.24), (x + s * w, y1, prof(1) + 0.08), (x + s * w, y0, prof(1) + 0.08)]
        m.poly(e if s > 0 else e[::-1], "matte", ORG)
        # A line of light under the edge.
        g = 0.09 if lod else 0.14
        e = [(x + s * (w + 0.02), y0 + 0.3, prof(1) - 0.24 - g), (x + s * (w + 0.02), y1 - 0.3, prof(1) - 0.24 - g), (x + s * (w + 0.02), y1 - 0.3, prof(1) - 0.24), (x + s * (w + 0.02), y0 + 0.3, prof(1) - 0.24)]
        m.poly(e if s > 0 else e[::-1], "lamp", GLOW)
        for y, t in ((y0, -1), (y1, 1)):
            q = [(x, y, prof(0) - 0.24), (x + s * w, y, prof(1) - 0.24), (x + s * w, y, prof(1) + 0.08), (x, y, prof(0) + 0.05)]
            m.poly(q if s * t < 0 else q[::-1], "matte", ORG)
    for i in range(n):
        y = lerp(y0 + 2.0, y1 - 2.0, i / (n - 1))
        m.rod((x, y, 0.1), (x, y, 4.1), 0.17, "matte", CREAM, sides=(4, 8, 14)[lod], r2=0.13)
        if lod:
            m.lathe([(0.26, 0), (0.26, 0.5), (0.17, 0.55)], "matte", ORG, at=(x, y, 0.17), sides=8 if lod == CLOSE else 6)
            for s in (1, -1):
                m.bar((x, y, 3.5), (x + s * w * 0.82, y, prof(0.82) - 0.16), 0.12, 0.16, "matte", CREAM)
                m.bench((x + s * 0.55, y + 1.6, 0.17), 0.0 if s > 0 else math.pi, 1.7, ORG)
            m.blk(x - 0.55, y + 2.2, 3.72, x + 0.55, y + 2.36, 3.84, "lamp", 0x9c9884, "dfblr")
            # The bay number, hung over the platform edge.
            for s in (1, -1):
                m.blk(x + s * 1.75 - 0.5, y - 0.05, 3.1, x + s * 1.75 + 0.5, y + 0.05, 3.8, "matte", 0x22282b, "tdfblr")
        if lod == CLOSE:
            m.lathe([(0.17, 0), (0.22, 0.7), (0.19, 0.7), (0, 0.2)], "matte", 0x3a5a48, at=(x, y - 1.2, 0.17), sides=10)
            m.bar((x, y - 1.8, 0.17), (x, y - 1.8, 2.5), 0.06, 0.06, "metal", GREY)
            m.box((x, y - 1.8, 2.0), (0.06, 0.8, 0.9), "matte", CREAM)


def build(lod):
    m = M(lod, 41)
    r = m.r
    xs = (-6.6, 3.0, 12.6)
    y0, y1 = -23.0, 23.0
    # --- the yard: worn asphalt with bays ---
    z = 0.025 if lod else 0.05
    m.ground(-12.2, -26.6, 19.6, 26.6, z, "asphalt", 0x5c5c5f, 2.6, 0.035)
    e = z + (0.02 if lod else 0.05)
    lanes = [(x + s * 3.15, s) for x in xs for s in (1, -1)]
    for x, s in lanes:
        # Saw-tooth bays: lines at a slant beside each platform.
        for i in range(5):
            y = lerp(y0 + 0.6, y1 - 0.6, i / 4)
            a, b = (x - s * 1.6, y), (x + s * 1.3, y)
            m.poly([(a[0], a[1] - 0.08, e), (b[0], b[1] - 0.08, e), (b[0], b[1] + 0.08, e), (a[0], a[1] + 0.08, e)][::s], "paint", 0xe8e4d4)
        if lod:
            m.poly([(x + s * 1.3 - 0.07, y0 + 0.6, e), (x + s * 1.3 + 0.07, y0 + 0.6, e), (x + s * 1.3 + 0.07, y1 - 0.6, e), (x + s * 1.3 - 0.07, y1 - 0.6, e)], "paint", 0xe8e4d4)
    for y in (-24.9, 24.9):
        for i in range(12 if lod else 0):
            x = -11 + i * 2.6
            m.poly([(x, y - 0.9, e), (x + 0.55, y - 0.9, e), (x + 0.55, y + 0.9, e), (x, y + 0.9, e)], "paint", 0xe8e4d4)
    for x in xs:
        canopy(m, x, y0, y1)
    # Buses and minibuses in some bays, some half out.
    bays = [lerp(y0 + 0.6, y1 - 0.6, (i + 0.5) / 4) for i in range(4)]
    for j, i, kind in ((0, 1, "bus"), (0, 3, "minibus"), (1, 0, "bus"), (1, 2, "minibus"), (2, 2, "bus"), (2, 0, "minibus"), (3, 1, "bus"), (3, 3, "minibus"), (4, 3, "bus"), (4, 1, "minibus"), (5, 0, "bus"), (5, 2, "bus")):
        x, s = lanes[j]
        col, st = BUS[(i * 2 + j) % 5], [CREAM, 0x2f7f5a, ORG][j % 3]
        m.vehicle((x + s * (-0.1 if kind == "bus" else -0.4), bays[i] + r.uniform(-0.3, 0.3), e), math.pi / 2 * (1 if s > 0 else -1), kind, col, st if st != col else CREAM, i + j)
    # --- the ticket hall ---
    hx0, hx1, hy0, hy1, h = -19.4, -12.6, -21.0, 21.0, 5.2
    front = [(0.7 + i * 2.56, 0.7 + i * 2.56 + 2.2, 0.12, 3.3, "glaze", 0x4c5456, 0.6, 3, 2) for i in range(16) if i not in (5, 6, 9, 10)] + [(0.7 + i * 2.56, 0.7 + i * 2.56 + 2.2, 0.05, 3.3, "door", ORG) for i in (5, 6, 9, 10)]
    m.walls(hx0, hy0, hx1, hy1, 0, h, lambda s, n: front if s == "f" else [(1.0 + i * 2.6, 2.3 + i * 2.6, 2.6, 3.8, "win", None, 0.4) for i in range(int((n - 1.6) / 2.6))], "concrete", CREAM, 0.22)
    m.flat_roof(hx0, hy0, hx1, hy1, h - 0.7, CREAM, 0.7)
    m.blk(hx1, hy0 - 0.2, 3.6, hx1 + 1.9, hy1 + 0.2, 3.85, "concrete", 0xd8d0bd, "tdfblr")
    m.blk(hx1 + 1.9, hy0 - 0.25, 3.5, hx1 + 2.0, hy1 + 0.25, 4.0, "matte", ORG, "tdfblr")
    if lod:
        for i in range(17):
            y = hy0 + 0.45 + i * 2.56
            m.blk(hx1, y - 0.14, 0, hx1 + 0.22, y + 0.14, h, "concrete", 0xd6cdb8, "tflr")
        for i in range(9):
            m.blk(hx1 + 0.7, -19 + i * 4.7, 3.54, hx1 + 1.1, -17.6 + i * 4.7, 3.6, "lamp", 0x9c9884, "dfblr")
    # Its name in big letters on the roof, on a frame.
    m.blk(hx1 - 0.35, 1.2, h + 0.5, hx1 - 0.2, 17.6, h + 2.3, "matte", 0x1f5a64, "tdfblr")
    m.text("BUS STATION", (hx1 - 0.12, 9.4, h + 1.4), 1.5, 0xaca27e, "lamp", wide=15.2, deep=0.12)
    if lod:
        for i in range(6):
            y = 1.6 + i * 3.1
            m.bar((hx1 - 0.4, y, h), (hx1 - 0.4, y, h + 2.3), 0.09, 0.09, "metal", GREY)
            m.bar((hx1 - 2.0, y, h - 0.7), (hx1 - 0.4, y, h + 2.0), 0.07, 0.07, "metal", GREY)
        for i in range(5):
            m.ac((-17.6 + (i % 2) * 1.8, -4.5 + i * 3.4, h - 0.7))
        m.panels(-18.4, -19.8, -14.2, -7.5, h - 0.7)
        m.tank((-17.8, 19.2, h - 0.7), 0.8, 1.6)
    else:
        m.panels(-18.4, -19.8, -14.2, -7.5, h - 0.4)
    # --- the clock tower ---
    cx, cy, q, th = -14.2, -2.6, 1.55, 11.6
    m.blk(cx - q, cy - q, 0, cx + q, cy + q, th, "concrete", 0xd9742c, "fblr")
    for f in range(6) if lod else ():
        m.blk(cx - q - 0.05, cy - q - 0.05, 5.4 + f * 0.62, cx + q + 0.05, cy + q + 0.05, 5.55 + f * 0.62, "concrete", 0xb85c20, "tdfblr")
    m.blk(cx - q - 0.25, cy - q - 0.25, th, cx + q + 0.25, cy + q + 0.25, th + 0.3, "concrete", CREAM, "tdfblr")
    m.blk(cx - q * 0.7, cy - q * 0.7, th + 0.3, cx + q * 0.7, cy + q * 0.7, th + 0.8, "concrete", CREAM, "tfblr")
    n = 20 if lod == CLOSE else 12
    for t in range(4):
        a = t * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        def F(u, v, d):
            return (cx + (q + d) * c - u * s, cy + (q + d) * s + u * c, th - 1.6 + v)
        disc = lambda rad, d: [F(rad * math.cos(i / n * math.tau), rad * math.sin(i / n * math.tau), d) for i in range(n)]
        m.poly(disc(1.32, 0.05), "matte", 0x26343a)
        m.poly(disc(1.14, 0.08), "lamp", 0xb8b29a)
        # Ten past ten.
        for ang, long, w in ((math.radians(150), 0.62, 0.13), (math.radians(30), 0.95, 0.09)):
            u, v = math.cos(ang), math.sin(ang)
            m.poly([F(v * w / 2 - u * 0.12, -u * w / 2 - v * 0.12, 0.11), F(u * long + v * w / 2, v * long - u * w / 2, 0.11), F(u * long - v * w / 2, v * long + u * w / 2, 0.11), F(-v * w / 2 - u * 0.12, u * w / 2 - v * 0.12, 0.11)], "matte", 0x1a1c1e)
        if lod:
            for i in range(12):
                b = i / 12 * math.tau
                u, v = math.cos(b), math.sin(b)
                m.poly([F(u * 0.92 + v * 0.035, v * 0.92 - u * 0.035, 0.1), F(u * 1.08 + v * 0.035, v * 1.08 - u * 0.035, 0.1), F(u * 1.08 - v * 0.035, v * 1.08 + u * 0.035, 0.1), F(u * 0.92 - v * 0.035, v * 0.92 + u * 0.035, 0.1)], "matte", 0x1a1c1e)
    # --- kiosks at both ends of the front, and across the ends ---
    for i, (x, y, c, name) in enumerate(((17.6, -25.0, 0xc23b2c, "SNACKS"), (17.6, 25.0, 0x2f7d4f, "TICKETS"), (-15.6, 24.2, 0xe2ae2c, "PHONES"), (-15.6, -24.2, 0x2b5f9e, "PAPERS"))):
        w, d = 1.5, 1.2
        m.wall((x + d, y - w), (0, 1), 2 * w, 0, 2.6, [(0.35, 2 * w - 0.35, 1.05, 2.1, "win", None, 1.0, 2, 1)], "matte", c, 0.3)
        m.walls(x - d, y - w, x + d, y + w, 0, 2.6, None, "matte", c, only="lbr")
        m.blk(x - d - 0.25, y - w - 0.25, 2.6, x + d + 0.7, y + w + 0.25, 2.78, "roof", 0xe6e0d0, "tdfblr")
        m.blk(x + d - 0.1, y - w, 2.78, x + d + 0.05, y + w, 3.35, "matte", shade(c, 0.8), "tdfblr")
        if lod:
            m.text(name, (x + d + 0.1, y, 3.07), 0.42, 0xf2ecdc, deep=0.04)
            m.blk(x + d, y - w + 0.25, 0.95, x + d + 0.35, y + w - 0.25, 1.05, "matte", 0xb09068, "tdfblr")
            for j in range(6):
                m.blk(x + d + 0.05, y - 1.1 + j * 0.38, 1.05, x + d + 0.25, y - 0.85 + j * 0.38, 1.3, "matte", r.choice(BUS), "tfblr")
    if lod:
        # Lamp posts, planters, bollards along the kerb.
        for y in (-18, 0, 18):
            m.rod((18.6, y, 0), (18.6, y, 6.6), 0.08, "metal", GREY)
            m.bar((18.6, y, 6.5), (16.9, y, 6.8), 0.07, 0.07, "metal", GREY)
            m.blk(16.6, y - 0.16, 6.7, 17.4, y + 0.16, 6.82, "lamp", 0xaaa48c, "tdfblr")
        for y in [-21 + i * 3.0 for i in range(15)]:
            if abs(abs(y) - 10) > 4:
                m.rod((19.3, y, 0), (19.3, y, 0.85), 0.09, "matte", ORG, caps=True)
        for y in (-13, 13):
            m.blk(18.0, y - 1.6, 0, 19.2, y + 1.6, 0.5, "concrete", 0xb8b0a0, "tfblr", 0x6b4a34)
            for j in range(3):
                m.leaves((18.6, y - 1.0 + j, 0.75), 0.55)
    m.palm((-11.4, -25.2, 0), 7.0)
    m.palm((-11.4, 25.2, 0), 7.6)
    return m.weather(0.7, streak=0.14).finish(0.6, 2.6)


if __name__ == "__main__":
    make("landmark_busstation", build)
