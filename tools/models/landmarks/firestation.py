"""landmark_firestation: three red doors under three barrel roofs, one open with an engine in it, a watch house and a drill tower.
Made for a plot 20 m deep and 26 m wide."""
from lib import *

BRICK, CREAM, RED, SLATE = 0xa85a42, 0xeae0c8, 0xb3211a, 0x6d747a


def build(lod):
    m = M(lod, 71)
    r = m.r
    # --- three bays, y from right to left ---
    x0, x1 = -8.6, 5.0
    ya, wide = -12.4, 5.7
    h, rise = 5.6, 1.35
    k = (5, 9, 18)[lod]
    for b in range(3):
        y0, y1 = ya + b * wide, ya + (b + 1) * wide
        mid = (y0 + y1) / 2
        def arc(i, x, lift=0.0, grow=0.0):
            t = i / k
            return (x, lerp(y0 - grow, y1 + grow, t), h + lift + rise * (1 - (2 * t - 1) ** 2))
        # The front: a deep frame, the door, a glazed arch over it.
        z1 = 4.5
        p0, p1 = y0 + 0.62, y1 - 0.62
        m.wall((x1, y0), (0, 1), wide, 0, 5.05, [(0.62, wide - 0.62, 0.02, z1, "hole")] if lod or b == 1 else [], "concrete", BRICK, 0.55)
        inner = x1 - 0.5 if lod or b == 1 else x1 + 0.06
        if b == 1:
            # The open one: a lit hall, the engine, the door rolled up.
            back = x0 + 0.4
            m.poly([(back, p0 - 0.5, 0.03), (back, p1 + 0.5, 0.03), (back, p1 + 0.5, 5), (back, p0 - 0.5, 5)], "lamp", 0x4a4234)
            for s, y in ((1, p1 + 0.45), (-1, p0 - 0.45)):
                m.poly([(inner, y, 0), (back, y, 0), (back, y, 5), (inner, y, 5)][::-s], "matte", 0xb8a88c)
                if lod:
                    # Coats and helmets on pegs.
                    for i in range(6):
                        x = 3.4 - i * 0.9
                        m.box((x, y - s * 0.12, 1.5), (0.5, 0.18, 1.0), "matte", 0x2f3a44)
                        m.box((x, y - s * 0.14, 1.42), (0.52, 0.2, 0.1), "matte", 0xd8d040)
                        m.lathe([(0.17, 0), (0.12, 0.13), (0, 0.17)], "matte", 0xd8b030, at=(x, y - s * 0.14, 2.08), sides=6 if lod == CLOSE else 4)
            m.poly([(inner, p0 - 0.45, 4.9), (back, p0 - 0.45, 4.9), (back, p1 + 0.45, 4.9), (inner, p1 + 0.45, 4.9)], "matte", 0x8a8272)
            m.ground(back, p0 - 0.45, x1, p1 + 0.45, 0.04, "concrete", 0x9a948a, 2.0)
            m.blk(inner - 0.7, p0, z1 - 0.55, inner, p1, z1 + 0.05, "matte", RED, "tdfblr")
            m.vehicle((2.9, mid, 0.05), 0.0, "fire", 0xc02418, 0xf0ead8, 4)
        else:
            n = 6 if lod else 1
            for i in range(n):
                q0, q1 = 0.04 + i * (z1 - 0.04) / n, 0.04 + (i + 1) * (z1 - 0.04) / n
                c = m.jit(RED, 0.05)
                if i == 3 and lod:
                    m.poly([(inner, p0, q0), (inner, p1, q0), (inner, p1, q1), (inner, p0, q1)], "matte", c)
                    for j in range(5):
                        a = p0 + 0.2 + j * (p1 - p0 - 0.4) / 5
                        m.poly([(inner + 0.02, a + 0.06, q0 + 0.1), (inner + 0.02, a + (p1 - p0 - 0.4) / 5 - 0.06, q0 + 0.1), (inner + 0.02, a + (p1 - p0 - 0.4) / 5 - 0.06, q1 - 0.1), (inner + 0.02, a + 0.06, q1 - 0.1)], *(("lamp", LIT[1]) if b == 2 else ("glass", GLASS[1])))
                    continue
                m.poly([(inner, p0, q0), (inner, p1, q0), (inner, p1, q1 - 0.03), (inner, p0, q1 - 0.03)], "matte", c)
                if lod:
                    m.poly([(inner, p0, q1 - 0.03), (inner, p1, q1 - 0.03), (inner - 0.03, p1, q1), (inner - 0.03, p0, q1)], "matte", shade(RED, 0.5))
                    if i < 3:
                        for j in range(4):
                            a, w = p0 + 0.15 + j * (p1 - p0) / 4, (p1 - p0) / 4 - 0.3
                            m.poly([(inner + 0.025, a, q0 + 0.12), (inner + 0.025, a + w, q0 + 0.12), (inner + 0.025, a + w, q1 - 0.16), (inner + 0.025, a, q1 - 0.16)], "matte", shade(RED, 1.15))
            if lod == FAR:
                m.poly([(inner + 0.03, p0 + 0.2, 2.3), (inner + 0.03, p1 - 0.2, 2.3), (inner + 0.03, p1 - 0.2, 2.9), (inner + 0.03, p0 + 0.2, 2.9)], "glass", GLASS[1])
        # A white frame round each door, and its number.
        if lod:
            for a, c in ((p0 - 0.24, p0), (p1, p1 + 0.24)):
                m.blk(x1, a, 0, x1 + 0.07, c, z1 + 0.24, "concrete", CREAM, "tflr")
                m.blk(x1 - 0.1, (a + c) / 2 - 0.3, 0, x1 + 0.35, (a + c) / 2 + 0.3, 0.9, "concrete", 0xe0b23a, "tflr")
            m.blk(x1, p0 - 0.24, z1, x1 + 0.07, p1 + 0.24, z1 + 0.24, "concrete", CREAM, "tdflr")
            m.poly([(x1 + 0.09, mid + 0.34 * math.cos(i / 12 * math.tau), 4.62 + 0.34 * math.sin(i / 12 * math.tau)) for i in range(12)], "matte", CREAM)
            m.text(str(3 - b), (x1 + 0.12, mid, 4.62), 0.5, RED, deep=0.03)
        # The arch above the door.
        low = [(x1 - 0.12, y, 5.05) for _, y, _ in (arc(i, 0) for i in range(k + 1))]
        up = [arc(i, x1 - 0.12) for i in range(k + 1)]
        m.strip(low, up, "lamp", 0x54493a) if lod else m.strip(low, up, "glass", GLASS[1])
        for i in range(1, k):
            if lod and (i % 2 == 0 or lod == NEAR):
                m.bar(low[i], up[i], 0.06, 0.1, "matte", CREAM)
        m.poly([(x1, y0, 5.05), (x1, y1, 5.05), (x1 - 0.15, y1, 5.05), (x1 - 0.15, y0, 5.05)], "concrete", CREAM)
        # The roof, with its edge.
        o = 0.75
        for i in range(k):
            n = 6 if lod else 1
            for j in range(n):
                a, c = lerp(x1 + o, x0 - 0.3, j / n), lerp(x1 + o, x0 - 0.3, (j + 1) / n)
                m.poly([arc(i, a, 0.16), arc(i + 1, a, 0.16), arc(i + 1, c, 0.16), arc(i, c, 0.16)], "roof", m.jit(SLATE if (i + j) % 7 else 0x8b9196, 0.07))
            m.poly([arc(i, x1 + o, -0.1), arc(i + 1, x1 + o, -0.1), arc(i + 1, x1 + o, 0.2), arc(i, x1 + o, 0.2)], "matte", RED)
            m.poly([arc(i + 1, x1 + o, -0.1), arc(i, x1 + o, -0.1), arc(i, x1 - 0.1, -0.1), arc(i + 1, x1 - 0.1, -0.1)], "matte", CREAM)
    ye = ya + 3 * wide
    # Back and side walls.
    m.wall((x0, ye), (0, -1), 3 * wide, 0, h, [(1.6 + i * 2.85, 3.2 + i * 2.85, 2.6, 4.2, "win", CREAM, 0.4, 3, 2) for i in range(5)] , "concrete", BRICK)
    for b in range(3):
        y0, y1 = ya + b * wide, ya + (b + 1) * wide
        n = 6 if lod else 3
        for i in range(n):
            a, c = lerp(y0, y1, i / n), lerp(y0, y1, (i + 1) / n)
            f = lambda y: h + rise * (1 - (2 * (y - y0) / wide - 1) ** 2)
            m.poly([(x0, c, h), (x0, a, h), (x0, a, f(a) + 0.1), (x0, c, f(c) + 0.1)], "concrete", BRICK)
    m.wall((x0, ya), (1, 0), x1 - x0, 0, h + 0.1, [(1.2 + i * 2.5, 2.7 + i * 2.5, 2.6, 4.2, "win", CREAM, 0.4, 3, 2) for i in range(5)], "concrete", BRICK)
    if lod:
        for i in range(6):
            x = x0 + 0.25 + i * (x1 - x0 - 0.5) / 5
            m.blk(x - 0.25, ya - 0.2, 0, x + 0.25, ya, h, "concrete", shade(BRICK, 1.06), "tfbr")
        for b in (1, 2):
            m.rod((x1 + 0.12, ya + b * wide, 0.9), (x1 + 0.12, ya + b * wide, h + 0.1), 0.07, "metal", 0x8a9094)
        for b in range(3):
            y = ya + (b + 0.5) * wide
            m.lathe([(0.3, 0), (0.3, 0.5), (0.5, 0.55), (0, 0.85)], "metal", 0xb4b8ba, at=(-3.5, y, h + rise + 0.1), sides=8)
    # --- the watch house, two floors ---
    hx0, hx1, hy0, hy1, S = -3.4, 6.0, ye, 12.2, 3.5
    top = 2 * S
    def ops(s, n):
        if s == "f":
            return [(0.6, 1.7, 0.1, 2.5, "door", RED), (2.3, n - 0.6, 0.9, 2.6, "win", CREAM, 1.0, 4, 1), (0.7, n - 0.7, S + 0.7, S + 2.7, "glaze", 0x3a4246, 1.0, 5, 2)]
        if s == "l":
            return [(1.0 + i * 2.9, 2.7 + i * 2.9, f * S + 0.95, f * S + 2.55, "win", CREAM, 0.6, 3, 2) for f in (0, 1) for i in range(3)]
        return [(2.0 + i * 3.4, 3.6 + i * 3.4, S + 0.95, S + 2.55, "win", CREAM, 0.6, 3, 2) for i in range(1)]
    m.walls(hx0, hy0, hx1, hy1, 0, top + 0.6, ops, "concrete", CREAM, 0.18, only="flb")
    m.blk(hx0, hy0 - 0.01, h, hx1, hy0, top + 0.6, "concrete", CREAM, "r")
    m.blk(x1, hy0 - 0.02, 0, hx1, hy0, h + 0.2, "concrete", CREAM, "r")
    m.flat_roof(hx0, hy0, hx1, hy1, top - 0.3, CREAM, 0.9)
    for z in (S - 0.1, top + 0.28):
        m.blk(hx0 - 0.08, hy0, z, hx1 + 0.12, hy1 + 0.12, z + 0.3, "matte", RED, "fbl" if z > S else "tdfbl")
    if lod:
        # A balcony before the watch room.
        m.blk(hx1, hy0 + 0.2, S - 0.15, hx1 + 1.3, hy1, S, "concrete", 0xd8ceb8, "tdfblr")
        m.rail([(hx1 + 1.25, hy0 + 0.25, S), (hx1 + 1.25, hy1 - 0.05, S)], 1.0, RED, 0.8, 3)
        for y in (hy0 + 0.25, hy1 - 0.05):
            m.rail([(hx1 + 0.05, y, S), (hx1 + 1.25, y, S)], 1.0, RED, 0.8, 3)
        for y in (hy0 + 0.35, hy1 - 0.15):
            m.rod((hx1 + 1.15, y, 0), (hx1 + 1.15, y, S - 0.1), 0.08, "matte", CREAM)
        m.ac((0, 7.2, top - 0.3)); m.ac((0, 9.4, top - 0.3)); m.tank((3.4, 10.4, top - 0.3), 0.7, 1.4)
    # --- the drill tower: open floors round a stair, hose hung to dry ---
    tx, ty, q, th = -6.9, 9.2, 1.95, 17.4
    fl = 5
    s = th / fl - 0.55
    for sx in (1, -1):
        for sy in (1, -1):
            cx, cy = tx + sx * (q - 0.3), ty + sy * (q - 0.3)
            m.blk(cx - 0.3, cy - 0.3, 0, cx + 0.3, cy + 0.3, th, "concrete", BRICK, "fblr")
    for f in range(fl + 1):
        z = 0.6 + f * (th - 1.0) / fl
        if f == 0:
            z = 0
        m.blk(tx - q - 0.06, ty - q - 0.06, z, tx + q + 0.06, ty + q + 0.06, z + 0.4, "concrete", CREAM, "tdfblr")
        if f < fl:
            # A breast wall, red, and dark inside.
            m.blk(tx - q + 0.12, ty - q + 0.12, z + 0.4, tx + q - 0.12, ty + q - 0.12, z + 1.4, "matte", RED if f else BRICK, "tfblr", 0x8a8070)
            m.blk(tx - 0.8, ty - 0.8, z + 1.4, tx + 0.8, ty + 0.8, z + (th - 1) / fl, "concrete", 0x7a5242, "fblr")
            if lod:
                m.blk(tx + 0.8, ty - 0.5, z + 1.5, tx + 0.84, ty + 0.5, z + 2.3, "lamp", LIT[f % 4], "flr")
    m.blk(tx - q - 0.3, ty - q - 0.3, th, tx + q + 0.3, ty + q + 0.3, th + 0.25, "concrete", CREAM, "tdfblr")
    zt = th + 0.25
    c = [(tx - q, ty - q, zt), (tx + q, ty - q, zt), (tx + q, ty + q, zt), (tx - q, ty + q, zt)]
    peak = (tx, ty, zt + 1.7)
    for i in range(4):
        m.slope(c[i], c[(i + 1) % 4], peak, peak, "roof", RED, 1.0, 1, 0.08)
    m.rod(peak, (tx, ty, zt + 4.2), 0.05, "metal", 0xd8dadc)
    if lod:
        # The siren on its arm, ladders up the front, hoses down the side.
        for a in (0, math.pi):
            m.lathe([(0.1, 0), (0.12, 0.3), (0.3, 0.6)], "matte", RED, at=(tx, ty, zt + 2.5), turn=(0, math.pi / 2, a), sides=8 if lod == NEAR else 16)
            m.lathe([(0.3, 0.6), (0.12, 0.3), (0, 0.25)], "matte", 0x5a1410, at=(tx, ty, zt + 2.5), turn=(0, math.pi / 2, a), sides=8 if lod == NEAR else 16)
        fx = tx + q + 0.18
        for y in (ty - 0.3, ty + 0.3):
            m.bar((fx, y, 0.3), (fx, y, th - 0.4), 0.06, 0.06, "metal", 0xd8dadc)
        n = 24 if lod == NEAR else 48
        for i in range(n):
            z = lerp(0.6, th - 0.6, i / (n - 1))
            m.bar((fx, ty - 0.3, z), (fx, ty + 0.3, z), 0.045, 0.045, "metal", 0xd8dadc)
        for i in range(5):
            y0 = ty + q + 0.14
            x = tx - 1.2 + i * 0.6
            m.bar((x, y0, th - 0.5), (x, y0 + 0.05, lerp(1.6, 4.0, (i * 3 % 5) / 5)), 0.16, 0.05, "matte", [0xd8c9a0, 0xb8a47a, 0xc8482f][i % 3])
        m.bar((tx - 1.6, ty + q + 0.12, th - 0.45), (tx + 1.6, ty + q + 0.12, th - 0.45), 0.1, 0.1, "metal", 0x6a7074)
    # --- the name along the front ---
    m.blk(x1 + 0.6, -11.2, 7.1, x1 + 0.8, 3.6, 8.5, "matte", RED, "tdfblr")
    m.text("FIRE STATION", (x1 + 0.84, -3.8, 7.8), 1.15, GLOW, "lamp", wide=12.6, deep=0.12)
    for y in (-10, -6.7, -0.9, 2.4) if lod else (-9, 1.6):
        m.bar((x1 + 0.55, y, 5.9), (x1 + 0.55, y, 8.4), 0.12, 0.12, "metal", 0x50585c)
        m.bar((x1 - 1.4, y, 6.0), (x1 + 0.55, y, 8.0), 0.09, 0.09, "metal", 0x50585c)
    # --- the forecourt ---
    z = 0.03 if lod else 0.07
    m.ground(x1 + 0.0, -12.6, 12.6, 5.0, z, "concrete", 0x8a867e, 2.0, 0.03)
    for i in range(9 if lod else 5):
        # Yellow stripes to keep the way out clear.
        w = 17.6 / (9 if lod else 5)
        y = -12.6 + i * w
        e = z + (0.02 if lod else 0.05)
        m.poly([(9.6, y, e), (12.6, y + w * 0.5, e), (12.6, y + w * 0.72, e), (9.6, y + w * 0.22, e)], "paint", 0xe6b93a)
    if lod:
        for x in (9.6, 12.6):
            m.poly([(x - 0.08, -12.6, z + 0.02), (x + 0.08, -12.6, z + 0.02), (x + 0.08, 5.0, z + 0.02), (x - 0.08, 5.0, z + 0.02)], "paint", 0xe6b93a)
        # Hydrant, bell on its post, bench, planters.
        m.lathe([(0.2, 0), (0.2, 0.08), (0.13, 0.12), (0.13, 0.55), (0.19, 0.6), (0.16, 0.75), (0, 0.86)], "matte", RED, at=(10.6, 6.2, 0), sides=8 if lod == NEAR else 16)
        for s in (1, -1):
            m.tube((10.6, 6.2 + s * 0.1, 0.45), (10.6, 6.2 + s * 0.26, 0.45), 0.075, "matte", 0xe0b23a, sides=8)
        m.bar((9.6, 11.6, 0), (9.6, 11.6, 2.3), 0.14, 0.14, "matte", 0x5a4634)
        m.bar((9.6, 11.6, 2.25), (9.6, 10.8, 2.25), 0.1, 0.1, "matte", 0x5a4634)
        m.lathe([(0.32, 0), (0.24, 0.16), (0.18, 0.42), (0, 0.5)], "metal", 0xc09a40, at=(9.6, 10.9, 1.66), sides=10)
        m.blk(7.8, 7.0, 0, 8.7, 11.0, 0.5, "concrete", 0xb8ad9a, "tfblr", 0x5a4030)
        for i in range(4):
            m.leaves((8.25, 7.5 + i, 0.7), 0.5, 0x8a3a3a if i % 2 else 0x4a632f)
        m.bench((8.6, 5.9, 0), 0.0, 1.6)
        m.rod((11.6, 8.8, 0), (11.6, 8.8, 8.2), 0.06, "metal", 0xe8e8e4)
        m.lathe([(0, -0.13), (0.12, 0), (0, 0.13)], "metal", 0xd0a040, at=(11.6, 8.8, 8.3), sides=6)
    return m.weather(0.9, streak=0.16, tone=0.11).finish(0.6, 2.6)


if __name__ == "__main__":
    make("landmark_firestation", build)
