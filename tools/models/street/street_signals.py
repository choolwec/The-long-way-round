"""Traffic lights. They look back along -x, towards the drivers who come along +x.
signalhead            replaces the built-in model: the lamps keep its size and height, because the player reads the junction by them
street_signal_mast    a post with an arm over two lanes, for wide roads: the kerb head, and one over the second lane
street_signal_mast_3  the same over three lanes
The arm reaches along -y. Lane middles are 2.25, 5.65 and 9.05 m from the post."""
from street_common import *

BLACK, POLE = 0x1d1f21, 0xa39d92
LENS = [0xff1408, 0xffa000, 0x00ff50]


def head(m, y, top, level, board=True):
    """Three lamps, the red one with its middle at height top."""
    n = {"close": 20, "near": 10, "far": 5}[level]
    mid = top - 0.32
    if level == "far":
        m.box((0, y, mid), (0.22, 0.42, 1.06), "matte", BLACK)
    else:
        c = level == "close"
        if board:
            # A dark board with a light edge behind the lamps, so that they stand out against a bright street.
            out = rounded([(-0.32, -0.64), (0.32, -0.64), (0.32, 0.64), (-0.32, 0.64)], 0.09, 4 if c else 1)
            plate(m, out, [(1, WHITE), (0.94, BLACK)], (-0.03, y, mid), thick=0.012, back=0x303335)
        for i in range(3):
            z = top - i * 0.32
            m.box((-0.03, y, z), (0.19, 0.36, 0.312), "matte", BLACK, bevel=0.03 if c else 0)
        if c:
            m.box((0.04, y, mid), (0.09, 0.16, 1.1), "matte", 0x303335, bevel=0.01, steps=1)
    for i in range(3):
        z = top - i * 0.32
        r = 0.125
        x = -0.127
        ring = lambda k, dx: [(x - dx, y - math.cos(j / n * math.tau) * r * k, z + math.sin(j / n * math.tau) * r * k) for j in range(n)]
        # The lens bulges, so that it is seen from the side and from above.
        rings = [ring(1, 0), ring(0.72, 0.035)] if level != "far" else [ring(1, 0.01)]
        for a, b in zip(rings, rings[1:]):
            for j in range(n):
                k = (j + 1) % n
                m.face([a[j], a[k], b[k], b[j]], "signal", LENS[i])
        m.face(rings[-1], "signal", LENS[i])
        # A short visor over the lamp: longer ones would hide it from the player, who looks from above.
        if level == "far":
            m.face([(-0.27, y - 0.13, z + 0.12), (-0.12, y - 0.13, z + 0.14), (-0.12, y + 0.13, z + 0.14), (-0.27, y + 0.13, z + 0.12)], "matte", BLACK)
            continue
        k = 10 if level == "close" else 4
        r2 = 0.142
        pts = [(math.radians(8 + 164 * j / k)) for j in range(k + 1)]
        reach = lambda a: 0.06 + 0.10 * math.sin(a)
        back = [(x + 0.005, y + math.cos(a) * r2, z + math.sin(a) * r2) for a in pts]
        front = [(x - reach(a), y + math.cos(a) * r2 * 1.01, z + math.sin(a) * r2 * 0.99 - 0.004) for a in pts]
        for j in range(k):
            q = [back[j], back[j + 1], front[j + 1], front[j]]
            m.face(q, "matte", 0x2a2d30).face(q[::-1], "matte", 0x101112)


def pole(m, h, r, close):
    s = 12 if close else 6
    if close:
        m.lathe([(0.17, 0), (0.17, 0.03), (0.1, 0.05)], "concrete", 0xa39c90, sides=14)
        m.lathe([(r + 0.03, 0.03), (r + 0.03, 0.42), (r, 0.46)], "metal", shade(POLE, 0.8), sides=s)
    post(m, h, r, r * 0.88, sides=s, col=POLE)
    # Bands in black and white at bumper height.
    for i in range(4 if close else 2):
        z = 0.55 + i * (0.16 if close else 0.32)
        m.lathe([(r + 0.004, z), (r + 0.004, z + 0.16)], "matte", BLACK if i % 2 == 0 else WHITE, sides=s)


def button(m):
    m.box((-0.02, 0.1, 1.05), (0.12, 0.1, 0.26), "matte", 0xe0a92e, bevel=0.018)
    m.lathe([(0.03, 0), (0.03, 0.02), (0, 0.022)], "metal", 0xd0ccc0, at=(-0.02, 0.15, 1.02), turn=(-math.pi / 2, 0, 0), sides=12)


def kerb(level):
    m = Kit()
    c = level == "close"
    if level == "far":
        m.tube((0.05, 0, 0), (0.05, 0, 2.8), 0.07, "metal", POLE, sides=3, caps=False)
        head(m, 0, 3.55, level)
        return m
    pole(m, 2.76, 0.06, c)
    if c:
        m.lathe([(0.06, 2.7), (0.09, 2.72), (0.09, 2.77), (0.06, 2.79)], "matte", BLACK, sides=12)
        button(m)
    head(m, 0, 3.55, level)
    return finish(m, earth=0.45, reach=0.5, strength=0.5)


def mast(lanes, level):
    m = Kit()
    c = level == "close"
    end = 2.25 + 3.4 * (lanes - 1) + 0.35
    Z = 6.05
    if level == "far":
        m.tube((0.12, 0, 0), (0.12, 0, Z), 0.1, "metal", POLE, sides=3, caps=False)
        m.tube((0.12, 0, Z - 0.1), (0.12, -end, Z + 0.15), 0.075, "metal", POLE, sides=3, caps=False)
    else:
        if c:
            m.box((0.12, 0, 0.012), (0.46, 0.46, 0.024), "metal", shade(POLE, 0.8), bevel=0.004, steps=1)
            for sx in (1, -1):
                for sy in (1, -1):
                    m.lathe([(0.022, 0.02), (0.022, 0.06), (0, 0.06)], "metal", shade(POLE, 0.6), at=(0.12 + 0.17 * sx, 0.17 * sy, 0), sides=6)
        s = 12 if c else 6
        m.lathe([(0.12, 0), (0.118, 0.5), (0.09, Z + 0.25), (0, Z + 0.29)], "metal", POLE, at=(0.12, 0, 0), sides=s)
        for i in range(4 if c else 2):
            z = 0.55 + i * (0.16 if c else 0.32)
            m.lathe([(0.122, z), (0.122, z + 0.16)], "matte", BLACK if i % 2 == 0 else WHITE, at=(0.12, 0, 0), sides=s)
        m.sweep([(0.12, -0.05, Z - 0.12), (0.12, -end * 0.33, Z + 0.03), (0.12, -end * 0.66, Z + 0.12), (0.12, -end, Z + 0.15)], [0.08, 0.07, 0.058, 0.045], "metal", POLE, sides=10 if c else 5)
        # A stay from the top of the post.
        if c:
            m.lathe([(0.13, Z - 0.26), (0.13, Z + 0.04)], "metal", shade(POLE, 0.85), at=(0.12, 0, 0), sides=12)
    # The kerb head hangs on the post where a driver at the line sees it.
    head(m, 0, 3.55, level)
    for i in range(1, lanes):
        y = -(2.25 + 3.4 * i)
        head(m, y, Z + 0.42, level, board=True)
        if c:
            m.box((0.08, y, Z + 0.12), (0.12, 0.1, 0.2), "metal", shade(POLE, 0.7))
    if c:
        button(m)
    return m if level == "far" else finish(m, earth=0.45, reach=0.6, strength=0.5)


save("street", "signalhead", close=kerb("close"), near=kerb("near"), far=kerb("far"))
save("street", "street_signal_mast", close=mast(2, "close"), near=mast(2, "near"), far=mast(2, "far"))
save("street", "street_signal_mast_3", close=mast(3, "close"), near=mast(3, "near"), far=mast(3, "far"))
