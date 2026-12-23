"""Shop and workshop of a fuel station, 5.6 by 18 m. The band above the windows takes the colour given by the game, and the windows glow a little at night."""
from yard_common import *

F, Y0, YM, Y1, H, HW = 2.8, -9.0, 3.6, 9.0, 3.5, 4.4
WALL, FRAME, PANE = 0xe6dfcd, 0xf0eee6, 0x48413a


def goods(m, y0, y1, seed):
    """Shelves behind a pane: rows of packets, as flat strips of colour just in front of the glass."""
    cols = (0xc9543a, 0xe2b12e, 0x3f8a52, 0x3a6ea5, 0xe8e2d4, 0xb0703a)
    for r, z in enumerate((0.62, 1.0, 1.38)):
        y = y0 + 0.06
        i = 0
        while y < y1 - 0.1:
            w = 0.16 + 0.1 * abs(bump((seed + i, r, 0), 0.7))
            h = 0.17 + 0.12 * abs(bump((seed + i, r, 4), 0.7))
            e = min(y + w, y1 - 0.05)
            m.face([(F + 0.012, y, z), (F + 0.012, e, z), (F + 0.012, e, z + h), (F + 0.012, y, z + h)], "matte", shade(cols[(i * 5 + r * 2 + int(seed * 3)) % 6], 0.6))
            y = e + 0.03
            i += 1


def build(q):
    m = Kit()
    if q == 0:
        m.box((0, (Y0 + YM) / 2, H / 2), (F * 2, YM - Y0, H), "matte", WALL)
        m.box((-0.1, (YM + Y1) / 2, HW / 2), (F * 2 - 0.2, Y1 - YM, HW), "matte", WALL)
        for y0, y1, z in ((Y0, YM, H), (YM, Y1, HW)):
            m.face([(-F + 0.2, y0 + 0.2, z + 0.01), (F - 0.2, y0 + 0.2, z + 0.01), (F - 0.2, y1 - 0.2, z + 0.01), (-F + 0.2, y1 - 0.2, z + 0.01)], "roof", 0x9d9e98)
        m.box((F - 0.1, (Y0 + YM) / 2, 3.3), (1.0, YM - Y0 + 0.1, 0.8), "body", 0xffffff)
        m.face([(F + 0.02, Y0 + 0.4, 0.4), (F + 0.02, YM - 0.4, 0.4), (F + 0.02, YM - 0.4, 2.7), (F + 0.02, Y0 + 0.4, 2.7)], "lamp", PANE)
        m.face([(F - 0.18, YM + 0.8, 0.05), (F - 0.18, Y1 - 0.8, 0.05), (F - 0.18, Y1 - 0.8, 3.2), (F - 0.18, YM + 0.8, 3.2)], "metal", 0x8f999e)
        m.box((-0.6, -5, H + 0.45), (1.4, 2.0, 0.9), "metal", 0xb9bcbc)
        m.box((F + 0.35, 1.9, 0.6), (0.6, 2.4, 1.2), "matte", 0x9fb4bd)
        return m
    fine = q == 2
    # Two walls of plaster with a parapet, the workshop higher than the shop.
    for x0, y0, y1, h in ((F, Y0, YM, H), (F - 0.2, YM, Y1, HW)):
        cx, cy, wx, wy = (x0 - F) / 2, (y0 + y1) / 2, x0 + F, y1 - y0
        m.box((cx, cy, h / 2), (wx, wy, h), "matte", WALL)
        m.box((cx, cy, 0.18), (wx + 0.05, wy + 0.05, 0.36), "matte", 0x8d8578)
        t = 0.16
        for x, y, a, b in ((cx + wx / 2 - t / 2, cy, t, wy), (cx - wx / 2 + t / 2, cy, t, wy), (cx, cy + wy / 2 - t / 2, wx, t), (cx, cy - wy / 2 + t / 2, wx, t)):
            m.box((x, y, h + 0.15), (a + 0.04, b + 0.04, 0.34), "matte", 0xd8d1c0, bevel=0.025 if fine else 0, steps=1)
        m.box((cx, cy, h + 0.02), (wx - 0.3, wy - 0.3, 0.05), "roof", 0x9d9e98)
        for i in range(1, round(wy / 1.8) if fine else 0):
            m.box((cx, y0 + i * 1.8, h + 0.05), (wx - 0.34, 0.06, 0.03), "roof", 0x84857f)
    # The band, which also shades the windows, with a white line and lights beneath.
    cy, wy = (Y0 + YM) / 2, YM - Y0
    slab(m, (F + 0.02, cy, 3.32), (1.0, wy + 0.16, 0.82), "body", 0xffffff, q, 0.05)
    m.box((F + 0.03, cy, 2.98), (1.02, wy + 0.18, 0.1), "matte", FRAME)
    m.box((F + 0.03, cy, 3.62), (1.02, wy + 0.18, 0.05), "matte", FRAME)
    m.box((F + 0.25, cy, 2.89), (0.22, wy - 0.6, 0.05), "lamp", 0xfff2d6)
    # A drop on the band, as on the price sign.
    n = 14 if fine else 7
    drop = [(0.17 * math.sin(t) * (1 if math.cos(t) < 0.3 else 1 - 0.75 * (math.cos(t) - 0.3) / 0.7), 0.2 * math.cos(t) + (0.06 if math.cos(t) > 0.8 else 0)) for t in (i / n * math.tau for i in range(n))]
    m.face([(F + 0.535, -2.7 + a, 3.3 + b) for a, b in drop[::-1]], "matte", 0xffffff)
    # Shop windows, with a door in the middle.
    bays = [(-8.6, -6.7), (-6.6, -4.7), (-4.6, -2.75), (-1.0, 0.5)]
    for k, (a, b) in enumerate(bays):
        m.face([(F + 0.01, a, 0.55), (F + 0.01, b, 0.55), (F + 0.01, b, 2.75), (F + 0.01, a, 2.75)], "lamp", PANE)
        for y in (a, b):
            m.box((F + 0.03, y, 1.65), (0.08, 0.09, 2.3), "matte", FRAME)
        for z in (2.78, 0.5, 2.2)[:3 if fine else 1]:
            m.box((F + 0.03, (a + b) / 2, z), (0.08, b - a + 0.08, 0.09 if z != 2.2 else 0.05), "matte", FRAME)
        if fine:
            goods(m, a, b, k * 3.3)
    m.box((F + 0.02, -1.87, 1.25), (0.05, 1.6, 2.5), "matte", 0x5c666a)
    for y in (-2.27, -1.47):
        m.face([(F + 0.05, y - 0.33, 0.25), (F + 0.05, y + 0.33, 0.25), (F + 0.05, y + 0.33, 2.35), (F + 0.05, y - 0.33, 2.35)], "lamp", shade(PANE, 1.15))
        if fine:
            m.tube((F + 0.1, y + (0.25 if y < -1.87 else -0.25), 0.95), (F + 0.1, y + (0.25 if y < -1.87 else -0.25), 1.5), 0.015, "metal", 0xc8ccce, sides=6)
    m.box((F + 0.55, -1.87, 0.05), (1.0, 2.2, 0.1), "concrete", CONCRETE)
    if fine:
        m.box((F + 0.5, -1.87, 0.108), (0.6, 1.3, 0.02), "matte", 0x3a3d40)
    # The side towards the road end: one more window, and a painted door behind.
    m.box((1.2, Y0 - 0.02, 1.65), (2.2, 0.06, 2.2), "matte", FRAME)
    m.face([(0.2, Y0 - 0.056, 0.65), (2.2, Y0 - 0.056, 0.65), (2.2, Y0 - 0.056, 2.65), (0.2, Y0 - 0.056, 2.65)], "lamp", PANE)
    m.box((1.2, Y0 - 0.06, 1.65), (0.05, 0.03, 2.1), "matte", FRAME)
    m.box((-1.7, Y0 - 0.02, 1.05), (0.95, 0.06, 2.1), "matte", 0x6d7d84)
    # Workshop: a roller door with slats in a dark frame, and a lamp over it.
    x = F - 0.2
    m.box((x + 0.01, 6.3, 1.75), (0.1, 3.9, 3.5), "matte", 0x4a5054)
    k = 16 if fine else 4
    for i in range(k):
        z = 0.06 + 3.2 * i / k
        m.box((x + 0.05, 6.3, z + 1.6 / k), (0.09, 3.5, 3.2 / k - 0.02), "metal", (0x98a2a7, 0x8d979c)[i % 2], top=(0.55, 1))
    slab(m, (x + 0.12, 6.3, 3.4), (0.3, 3.8, 0.34), "body", 0xffffff, q, 0.03)
    m.box((x + 0.2, 6.3, 3.75), (0.32, 0.5, 0.1), "matte", 0x3a3d40)
    m.box((x + 0.22, 6.3, 3.69), (0.24, 0.42, 0.03), "lamp", 0xfff2d6)
    # In front of the shop: a chest for ice, and a cage of gas bottles.
    slab(m, (F + 0.45, 1.5, 0.55), (0.75, 1.5, 0.9), "matte", 0xe9eef0, q, 0.05)
    slab(m, (F + 0.43, 1.5, 1.05), (0.72, 1.46, 0.12), "matte", 0x4e8fb5, q, 0.03)
    m.box((F + 0.835, 1.5, 0.62), (0.01, 1.2, 0.4), "matte", 0x4e8fb5)
    gy = 2.95
    m.box((F + 0.45, gy, 0.06), (0.8, 1.1, 0.1), "metal", STEEL)
    m.box((F + 0.45, gy, 1.75), (0.86, 1.16, 0.06), "metal", 0xc9ccc9)
    for sx in (0.08, 0.82):
        for sy in (-0.52, 0.52):
            m.tube((F + sx, gy + sy, 0.1), (F + sx, gy + sy, 1.73), 0.022, "metal", STEEL, sides=6 if fine else 3, caps=False)
    for z in (0.12, 0.92):
        if z > 0.5:
            m.box((F + 0.45, gy, z - 0.03), (0.78, 1.06, 0.03), "metal", STEEL)
        for j in range(3):
            y = gy - 0.34 + j * 0.34
            c = (0xd4652c, 0x2f74a8, 0xd4652c)[(j + (z > 0.5)) % 3]
            if fine:
                for bx in (0.62, 0.26):
                    m.lathe([(0.12, 0), (0.15, 0.05), (0.15, 0.4), (0.09, 0.5), (0.04, 0.52), (0.04, 0.6), (0, 0.6)], "matte", c, at=(F + bx, y, z), sides=9)
            else:
                m.tube((F + 0.6, y, z), (F + 0.6, y, z + 0.52), 0.17, "matte", c, sides=4, r2=0.09, caps=False)
    if fine:
        for i in range(8):
            y = gy - 0.52 + i * 1.04 / 7
            m.tube((F + 0.83, y, 0.1), (F + 0.83, y, 1.73), 0.007, "metal", 0xb9bcbe, sides=3, caps=False)
        for z in (0.6, 1.2):
            m.tube((F + 0.83, gy - 0.52, z), (F + 0.83, gy + 0.52, z), 0.007, "metal", 0xb9bcbe, sides=3, caps=False)
    # Bin, tyres by the workshop, and bollards.
    m.tube((F + 0.4, -3.05, 0.02), (F + 0.4, -3.05, 0.85), 0.21, "matte", 0x35624a, sides=14 if fine else 7, r2=0.25)
    for j in range(4 if fine else 1):
        s = 0.04 * math.sin(j * 2.6)
        if fine:
            m.lathe([(0.17, 0.02), (0.25, 0), (0.32, 0.04), (0.33, 0.1), (0.32, 0.16), (0.25, 0.2), (0.17, 0.18), (0.17, 0.02)], "matte", 0x2a2a2c, at=(F + 0.15 + s, 8.55 + s, j * 0.2), sides=16)
        else:
            m.tube((F + 0.15 + s, 8.55 + s, j * 0.2), (F + 0.15 + s, 8.55 + s, 0.8), 0.33, "matte", 0x2a2a2c, sides=7)
    # Roof: two cooling units, a tank on a stand, a vent.
    for y in (-6.3, -4.2):
        slab(m, (-0.7, y, H + 0.55), (0.9, 1.3, 0.85), "metal", 0xc3c7c8, q, 0.04)
        m.tube((-0.7, y, H + 0.97), (-0.7, y, H + 1.0), 0.36, "matte", 0x33373a, sides=14 if fine else 7)
        if fine:
            for t in range(4):
                a = t * math.pi / 4
                m.box((-0.7, y, H + 1.01), (0.7, 0.03, 0.015), "metal", 0x9da2a4, turn=(0, 0, a))
        if fine:
            m.tube((-0.25, y, H + 0.3), (1.2, y, H + 0.12), 0.05, "metal", 0xb9bcbe, sides=6, caps=False)
    m.lathe([(0.55, 0.0), (0.58, 0.1), (0.58, 1.0), (0.45, 1.18), (0.18, 1.24), (0.18, 1.3), (0, 1.3)] if fine else [(0.58, 0), (0.58, 1.0), (0.3, 1.24), (0, 1.26)], "matte", 0x2f6f4a, at=(-1.3, 1.6, H + 0.35), sides=18 if fine else 8)
    m.box((-1.3, 1.6, H + 0.22), (1.2, 1.2, 0.26), "concrete", CONCRETE)
    m.tube((-1.2, 6.3, HW), (-1.2, 6.3, HW + 0.7), 0.16, "metal", 0xb9bcbe, sides=10 if fine else 5)
    m.tube((-1.2, 6.3, HW + 0.75), (-1.2, 6.3, HW + 0.95), 0.3, "metal", 0xb9bcbe, sides=10 if fine else 5, r2=0.04)
    return m


if __name__ == "__main__":
    finish("yard_fuel_shop", build, near=440, far=40, shadow=0.6, foot=0.7, dust=0.4, patch=0.05, size=2.0)
