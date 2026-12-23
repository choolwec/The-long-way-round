"""Framed sign boards for shops, 4.2 m along y and 0.86 m high, with lamps on arms. No words: a picture of what is sold.
The wall is at x = 0 and the lower edge of the board at z = 0. Writes four files."""
from home_parts import *

L, H, X = 4.2, 0.86, 0.3
PALE = 0xf0e8d2


def disc(m, y, z, r, col, sides, x, wide=1.0, a0=0.0, a1=math.tau):
    n = max(3, round(sides * (a1 - a0) / math.tau))
    pts = [(x, y + math.cos(a0 + (a1 - a0) * i / n) * r * wide, z + math.sin(a0 + (a1 - a0) * i / n) * r) for i in range(n if a1 - a0 > 6.28 else n + 1)]
    m.face(pts, "matte", col)


def plate(m, y0, y1, z0, z1, col, x, mat="matte"):
    m.face([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], mat, col)


def stripe(m, a, b, wide, col, x):
    d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
    s = Vector((0, -d.z, d.y)) * wide / 2
    p, q = Vector((x, *a)), Vector((x, *b))
    pts = [p - s, q - s, q + s, p + s]
    m.face([tuple(v) for v in pts], "matte", col)


def cup(m, y, z, k, x):
    disc(m, y, z - 0.21, 0.27, PALE, 24 * k, x, 1.0)
    disc(m, y, z - 0.2, 0.22, 0xc9b48c, 24 * k, x + 0.004)
    plate(m, y - 0.18, y + 0.18, z - 0.12, z + 0.14, PALE, x + 0.008)
    disc(m, y, z - 0.12, 0.18, PALE, 24 * k, x + 0.008, a0=math.pi, a1=math.tau)
    disc(m, y + 0.2, z + 0.02, 0.1, PALE, 16 * k, x + 0.006)
    disc(m, y + 0.2, z + 0.02, 0.055, 0x5a3a28, 16 * k, x + 0.007)
    for s in (-0.09, 0.0, 0.09):
        stripe(m, (y + s, z + 0.19), (y + s + 0.03, z + 0.3), 0.025, PALE, x + 0.008)


def scissors(m, y, z, k, x):
    for s in (1, -1):
        disc(m, y - 0.27, z + s * 0.14, 0.115, PALE, 18 * k, x)
        disc(m, y - 0.27, z + s * 0.14, 0.065, 0x4a3a3a, 18 * k, x + 0.004)
        stripe(m, (y - 0.18, z + s * 0.09), (y + 0.4, z - s * 0.15), 0.06, 0xdfe4e4, x + 0.005 + 0.003 * s)
    disc(m, y + 0.02, z, 0.025, 0x4a4a4a, 12 * k, x + 0.012)


def loaf(m, y, z, k, x):
    disc(m, y, z - 0.03, 0.3, 0xc78a48, 20 * k, x, 1.35)
    disc(m, y, z - 0.02, 0.24, 0xe0ab68, 20 * k, x + 0.004, 1.42)
    for s in (-0.2, 0.0, 0.2):
        stripe(m, (y + s - 0.05, z - 0.14), (y + s + 0.05, z + 0.12), 0.045, 0x9a6434, x + 0.008)


def bolt(m, y, z, k, x):
    disc(m, y, z, 0.31, 0xf2cf4a, 24 * k, x)
    m.face([(x + 0.005, y + 0.06, z + 0.26), (x + 0.005, y - 0.15, z - 0.03), (x + 0.005, y - 0.02, z - 0.03)], "matte", 0x33363a)
    m.face([(x + 0.005, y - 0.06, z - 0.26), (x + 0.005, y + 0.15, z + 0.05), (x + 0.005, y + 0.0, z + 0.05)], "matte", 0x33363a)
    m.face([(x + 0.005, y - 0.09, z - 0.03), (x + 0.005, y + 0.09, z - 0.03), (x + 0.005, y + 0.09, z + 0.05), (x + 0.005, y - 0.03, z + 0.05)], "matte", 0x33363a)


def sign(picture):
    m = Kit()
    h = L / 2
    b = 0.015
    slab(m, (0, -h, 0), (X - 0.04, h, H), "body", 0xf2f2f2, "b")
    f = 0.055
    m.box((X - 0.03, 0, f / 2), (0.08, L + 0.02, f), "metal", 0xc9cccb, bevel=b, steps=1)
    m.box((X - 0.03, 0, H - f / 2), (0.08, L + 0.02, f), "metal", 0xc9cccb, bevel=b, steps=1)
    for s in (1, -1):
        m.box((X - 0.03, s * (h - f / 2), H / 2), (0.08, f, H), "metal", 0xc9cccb, bevel=b, steps=1)
    x = X - 0.035
    # A frieze of diamonds and dots, as on printed cloth, where writing would be.
    picture(m, -h + 0.62, H / 2, 1, x)
    plate(m, -0.95, h - 0.3, 0.2, 0.235, PALE, x)
    n = 7
    for i in range(n):
        y, s = -0.72 + (h + 0.22) * i / (n - 1), 0.17
        m.face([(x, y - s, 0.47), (x, y, 0.33), (x, y + s, 0.47), (x, y, 0.61)], "matte", PALE)
        m.face([(x + 0.004, y - s * 0.5, 0.47), (x + 0.004, y, 0.4), (x + 0.004, y + s * 0.5, 0.47), (x + 0.004, y, 0.54)], "body", 0xf0f0f0)
        if i < n - 1:
            disc(m, y + (h + 0.22) / (n - 1) / 2, 0.47, 0.035, PALE, 10, x)
    # Lamps on arms.
    for y in (-1.4, 0.0, 1.4):
        m.sweep([(0.1, y, H), (0.14, y, H + 0.2), (0.32, y, H + 0.27), (0.62, y, H + 0.2)], 0.013, "metal", IRON, sides=6)
        m.lathe([(0, 0.02), (0.09, -0.035), (0.095, -0.03), (0.035, 0.05), (0.02, 0.06)], "matte", IRON, at=(0.65, y, H + 0.17), turn=(0, 0.45, 0), sides=12)
        m.lathe([(0, -0.035), (0.05, -0.028), (0.07, -0.015), (0, 0.0)], "lamp", 0xffe6b8, at=(0.65, y, H + 0.17), turn=(0, 0.45, 0), sides=10)
    m.occlude(0.12, 0.3, ground=False)
    return m.paint(lambda p, n, c, k: mix(c, 0x9a8668, 0.28 * max(0, n3((p.x, p.y * 1.5, p.z), 1.4) - 0.3) * (1.2 - p.z / H)) if k in ("body", "matte") else c)


def far(col):
    m = Kit()
    slab(m, (0, -L / 2, 0), (X, L / 2, H), "body", 0xe6e6e6, "b")
    plate(m, -0.9, 1.7, 0.38, 0.54, 0xd8d0ba, X + 0.02)
    plate(m, -1.75, -1.22, 0.18, 0.7, col, X + 0.02)
    return m


def near(simple):
    m = Kit()
    h, f = L / 2, 0.055
    slab(m, (0, -h, 0), (X, h, H), "metal", 0xc9cccb, "b")
    plate(m, -h + f, h - f, f, H - f, 0xf2f2f2, X + 0.005, "body")
    simple(m, -h + 0.62, H / 2, X + 0.015)
    plate(m, -0.95, h - 0.3, 0.2, 0.235, PALE, X + 0.015)
    for y in (-0.5, 0.35, 1.2):
        m.face([(X + 0.015, y - 0.3, 0.47), (X + 0.015, y, 0.31), (X + 0.015, y + 0.3, 0.47), (X + 0.015, y, 0.63)], "matte", PALE)
    for y in (-1.4, 0.0, 1.4):
        plate(m, y - 0.1, y + 0.1, H + 0.1, H + 0.2, 0xffe6b8, 0.72, "lamp")
        m.face([(0.1, y - 0.03, H), (0.72, y - 0.1, H + 0.2), (0.72, y + 0.1, H + 0.2), (0.1, y + 0.03, H)], "matte", IRON)
    return m


def plain_cup(m, y, z, x):
    disc(m, y, z - 0.21, 0.27, PALE, 6, x)
    disc(m, y + 0.18, z + 0.02, 0.13, 0xd8ccb0, 4, x + 0.004)
    plate(m, y - 0.18, y + 0.18, z - 0.14, z + 0.16, PALE, x + 0.01)


def plain_scissors(m, y, z, x):
    for s in (1, -1):
        disc(m, y - 0.27, z + s * 0.14, 0.12, PALE, 4, x)
        stripe(m, (y - 0.2, z + s * 0.1), (y + 0.4, z - s * 0.15), 0.07, 0xdfe4e4, x + 0.006 + 0.004 * s)


def plain_loaf(m, y, z, x):
    disc(m, y, z - 0.03, 0.3, 0xc78a48, 8, x, 1.35)
    disc(m, y, z, 0.2, 0xe0ab68, 6, x + 0.006, 1.6)


def plain_bolt(m, y, z, x):
    disc(m, y, z, 0.31, 0xf2cf4a, 8, x)
    m.face([(x + 0.006, y + 0.06, z + 0.26), (x + 0.006, y - 0.15, z - 0.03), (x + 0.006, y + 0.02, z - 0.03)], "matte", 0x33363a)
    m.face([(x + 0.006, y - 0.06, z - 0.26), (x + 0.006, y + 0.15, z + 0.05), (x + 0.006, y - 0.02, z + 0.05)], "matte", 0x33363a)


for name, pic, simple, col in (("", bolt, plain_bolt, 0xf2cf4a), ("_cup", cup, plain_cup, PALE), ("_scissors", scissors, plain_scissors, 0xdfe4e4), ("_loaf", loaf, plain_loaf, 0xe0ab68)):
    save("buildings", "home_shop_sign" + name, close=sign(pic), near=near(simple), far=far(col))
