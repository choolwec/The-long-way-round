"""Traffic lights. They look back along -x, towards the drivers who come along +x.
signalhead            replaces the built-in model: the lamps keep its size and height, because the player reads the junction by them
street_signal_mast    a post with an arm over two lanes, for wide roads: the kerb head, and one over the second lane
street_signal_mast_3  the same over three lanes
The arm reaches along -y. Lane middles are 2.25, 5.65 and 9.05 m from the post."""
from street_common import *

BLACK, POLE = 0x1d1f21, 0xa39d92
LENS = [0xff1408, 0xffa000, 0x00ff50]


def head(m, y, top, board=True):
    """Three lamps, the red one with its middle at height top."""
    n = 20
    mid = top - 0.32
    if board:
        # A dark board with a light edge behind the lamps, so that they stand out against a bright street.
        out = rounded([(-0.32, -0.64), (0.32, -0.64), (0.32, 0.64), (-0.32, 0.64)], 0.09, 4)
        plate(m, out, [(1, WHITE), (0.94, BLACK)], (-0.03, y, mid), thick=0.012, back=0x303335)
    for i in range(3):
        z = top - i * 0.32
        m.box((-0.03, y, z), (0.19, 0.36, 0.312), "matte", BLACK, bevel=0.03)
    m.box((0.04, y, mid), (0.09, 0.16, 1.1), "matte", 0x303335, bevel=0.01, steps=1)
    for i in range(3):
        z = top - i * 0.32
        r = 0.125
        x = -0.127
        ring = lambda k, dx: [(x - dx, y - math.cos(j / n * math.tau) * r * k, z + math.sin(j / n * math.tau) * r * k) for j in range(n)]
        # The lens bulges, so that it is seen from the side and from above.
        rings = [ring(1, 0), ring(0.72, 0.035)]
        for a, b in zip(rings, rings[1:]):
            for j in range(n):
                k = (j + 1) % n
                m.face([a[j], a[k], b[k], b[j]], "signal", LENS[i])
        m.face(rings[-1], "signal", LENS[i])
        # A short visor over the lamp: longer ones would hide it from the player, who looks from above.
        k = 10
        r2 = 0.142
        pts = [(math.radians(8 + 164 * j / k)) for j in range(k + 1)]
        reach = lambda a: 0.05 + 0.065 * math.sin(a)
        back = [(x + 0.005, y + math.cos(a) * r2, z + math.sin(a) * r2) for a in pts]
        front = [(x - reach(a), y + math.cos(a) * r2 * 1.01, z + math.sin(a) * r2 * 0.99 - 0.004) for a in pts]
        for j in range(k):
            q = [back[j], back[j + 1], front[j + 1], front[j]]
            m.face(q, "matte", 0x2a2d30).face(q[::-1], "matte", 0x101112)


def pole(m, h, r):
    s = 12
    m.lathe([(0.17, 0), (0.17, 0.03), (0.1, 0.05)], "concrete", 0xa39c90, sides=14)
    m.lathe([(r + 0.03, 0.03), (r + 0.03, 0.42), (r, 0.46)], "metal", shade(POLE, 0.8), sides=s)
    post(m, h, r, r * 0.88, sides=s, col=POLE)
    # Bands in black and white at bumper height.
    for i in range(4):
        z = 0.55 + i * (0.16)
        m.lathe([(r + 0.004, z), (r + 0.004, z + 0.16)], "matte", BLACK if i % 2 == 0 else WHITE, sides=s)


def button(m):
    m.box((-0.02, 0.1, 1.05), (0.12, 0.1, 0.26), "matte", 0xe0a92e, bevel=0.018)
    m.lathe([(0.03, 0), (0.03, 0.02), (0, 0.022)], "metal", 0xd0ccc0, at=(-0.02, 0.15, 1.02), turn=(-math.pi / 2, 0, 0), sides=12)


def kerb():
    m = Kit()
    pole(m, 2.76, 0.06)
    m.lathe([(0.06, 2.7), (0.09, 2.72), (0.09, 2.77), (0.06, 2.79)], "matte", BLACK, sides=12)
    button(m)
    head(m, 0, 3.55)
    return finish(m, earth=0.45, reach=0.5, strength=0.5)


def mast(lanes):
    m = Kit()
    end = 2.25 + 3.4 * (lanes - 1) + 0.35
    Z = 6.05
    m.box((0.12, 0, 0.012), (0.46, 0.46, 0.024), "metal", shade(POLE, 0.8), bevel=0.004, steps=1)
    for sx in (1, -1):
        for sy in (1, -1):
            m.lathe([(0.022, 0.02), (0.022, 0.06), (0, 0.06)], "metal", shade(POLE, 0.6), at=(0.12 + 0.17 * sx, 0.17 * sy, 0), sides=6)
    s = 12
    m.lathe([(0.12, 0), (0.118, 0.5), (0.09, Z + 0.25), (0, Z + 0.29)], "metal", POLE, at=(0.12, 0, 0), sides=s)
    for i in range(4):
        z = 0.55 + i * (0.16)
        m.lathe([(0.122, z), (0.122, z + 0.16)], "matte", BLACK if i % 2 == 0 else WHITE, at=(0.12, 0, 0), sides=s)
    m.sweep([(0.12, -0.05, Z - 0.12), (0.12, -end * 0.33, Z + 0.03), (0.12, -end * 0.66, Z + 0.12), (0.12, -end, Z + 0.15)], [0.08, 0.07, 0.058, 0.045], "metal", POLE, sides=10)
    # A stay from the top of the post.
    m.lathe([(0.13, Z - 0.26), (0.13, Z + 0.04)], "metal", shade(POLE, 0.85), at=(0.12, 0, 0), sides=12)
    # The kerb head hangs on the post where a driver at the line sees it.
    head(m, 0, 3.55)
    for i in range(1, lanes):
        y = -(2.25 + 3.4 * i)
        head(m, y, Z + 0.42, board=True)
        m.box((0.08, y, Z + 0.12), (0.12, 0.1, 0.2), "metal", shade(POLE, 0.7))
    button(m)
    return finish(m, earth=0.45, reach=0.6, strength=0.5)


# --- near and far ---
def lenses(m, y, top, sides, bulge):
    """The three lamps, in the same places and as large as close by."""
    for i in range(3):
        z, r = top - i * 0.32, 0.128
        ring = [(-0.13, y - math.cos((j + 0.5) / sides * math.tau) * r, z + math.sin((j + 0.5) / sides * math.tau) * r) for j in range(sides)]
        if bulge:
            for j in range(sides):
                m.face([ring[j], ring[(j + 1) % sides], (-0.172, y, z)], "signal", LENS[i])
        else:
            m.face(ring, "signal", LENS[i])
    return m


def near_head(m, y, top):
    mid = top - 0.32
    board = [(-0.32, -0.58), (-0.26, -0.64), (0.26, -0.64), (0.32, -0.58), (0.32, 0.58), (0.26, 0.64), (-0.26, 0.64), (-0.32, 0.58)]
    m.face([on_face(u, v, 0, (-0.03, y, mid)) for u, v in board][::-1], "metal", 0x303335)
    m.face([on_face(u, v, -0.012, (-0.03, y, mid)) for u, v in board], "matte", WHITE)
    m.face([on_face(u, v, -0.022, (-0.03, y, mid)) for u, v in ((-0.29, -0.6), (0.29, -0.6), (0.29, 0.6), (-0.29, 0.6))], "matte", BLACK)
    hull(m, (-0.022, y, mid), (0.205, 0.36, 0.952), "matte", BLACK)
    lenses(m, y, top, 7, True)
    for i in range(3):
        z = top - i * 0.32
        m.face([(-0.12, y + 0.15, z + 0.09), (-0.12, y - 0.15, z + 0.09), (-0.24, y - 0.08, z + 0.142), (-0.24, y + 0.08, z + 0.142)], "matte", 0x26292c, both=True)
    return m


def far_head(m, y, top, deep):
    mid = top - 0.32
    if deep:
        hull(m, (-0.03, y, mid), (0.19, 0.6, 1.26), "matte", BLACK, "xXyYZ")
    else:
        m.face([on_face(u, v, -0.12, (0, y, mid)) for u, v in ((-0.31, -0.63), (0.31, -0.63), (0.31, 0.63), (-0.31, 0.63))], "matte", BLACK, both=True)
    return lenses(m, y, top, 5 if deep else 4, False)


def bands(m, x, r, sides):
    for z0, z1, c in ((0.55, 0.85, BLACK), (0.85, 1.19, WHITE)):
        m.lathe([(r, z0), (r, z1)], "matte", c, at=(x, 0, 0), sides=sides)
    return m


def light_kerb(near):
    m = Kit()
    if near:
        m.lathe([(0.09, 0), (0.06, 0.46), (0.056, 2.76)], "metal", POLE, sides=4)
        bands(m, 0, 0.075, 4)
        hull(m, (-0.04, 0.09, 1.05), (0.12, 0.12, 0.26), "matte", 0xe0a92e, "xyYZ")
        near_head(m, 0, 3.55)
    else:
        rod(m, (0, 0, 0), (0, 0, 2.7), 0.075, "metal", POLE)
        far_head(m, 0, 3.55, True)
    return lite(m)


def light_mast(lanes, near):
    m = Kit()
    end = 2.25 + 3.4 * (lanes - 1) + 0.35
    Z = 6.05
    if near:
        m.lathe([(0.13, 0), (0.095, Z + 0.27)], "metal", POLE, at=(0.12, 0, 0), sides=5)
        bands(m, 0.12, 0.14, 5)
        m.sweep([(0.12, 0, Z - 0.12), (0.12, -end * 0.5, Z + 0.09), (0.12, -end, Z + 0.15)], [0.085, 0.07, 0.05], "metal", POLE, sides=4)
        hull(m, (-0.04, 0.09, 1.05), (0.12, 0.12, 0.26), "matte", 0xe0a92e, "xyYZ")
    else:
        rod(m, (0.12, 0, 0), (0.12, 0, Z + 0.25), 0.13, "metal", POLE, r2=0.1)
        rod(m, (0.12, 0, Z - 0.1), (0.12, -end, Z + 0.15), 0.09, "metal", POLE, r2=0.06)
    for i in range(lanes):
        y, top = (-(2.25 + 3.4 * i), Z + 0.42) if i else (0, 3.55)
        near_head(m, y, top) if near else far_head(m, y, top, False)
    return lite(m)


save("street", "signalhead", close=kerb(), near=light_kerb(True), far=light_kerb(False))
for name, lanes in (("street_signal_mast", 2), ("street_signal_mast_3", 3)):
    save("street", name, close=mast(lanes), near=light_mast(lanes, True), far=light_mast(lanes, False))
