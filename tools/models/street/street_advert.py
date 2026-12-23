"""Poster stand, 1.3 m wide, seen from both sides, with three posters made of plain shapes. The posters look along +x and -x."""
from street_common import *

FRAME = 0x4d4f50


def stand(poster):
    m = Kit()
    b = 0.025
    m.box((0, 0, 0.05), (0.42, 0.9, 0.1), "concrete", 0xaaa396, bevel=b)
    m.box((0, 0, 0.35), (0.12, 0.5, 0.6), "metal", shade(FRAME, 0.8), bevel=b)
    m.box((0, 0, 1.58), (0.2, 1.34, 1.94), "metal", FRAME, bevel=b)
    m.box((0, 0, 2.565), (0.24, 1.38, 0.05), "metal", shade(FRAME, 1.3), bevel=b / 3)
    for s in (1, -1):
        def flat(pts, col, k=0):
            q = [(s * (0.1015 + k * 0.002), u * s, 1.58 + v) for u, v in pts]
            m.face(q, "matte", col)
        poster(flat)
        for y in (-0.625, 0.625):
            m.box((0.105 * s, y, 1.58), (0.02, 0.025, 1.8), "metal", shade(FRAME, 1.2))
    return finish(m, earth=0.45, high=0.4, reach=0.5)


def rect(u, v, w, h):
    return [(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)]


def disc(u, v, r, n):
    return [(u + r * math.cos(i / n * math.tau), v + r * math.sin(i / n * math.tau)) for i in range(n)]


def bottle(flat):
    """A cold drink."""
    n = 20
    flat(rect(0, 0, 1.2, 1.8), 0xe2642c)
    flat(disc(0, 0.1, 0.5, n), 0xf2c14a, 1)
    flat([(-0.15, -0.7), (0.15, -0.7), (0.15, 0.1), (0.06, 0.38), (0.06, 0.6), (-0.06, 0.6), (-0.06, 0.38), (-0.15, 0.1)], 0x2f6b45, 2)
    flat(rect(0, -0.2, 0.3, 0.3), WHITE, 3)
    flat(disc(0, -0.2, 0.09, 14), 0xc8322b, 4)
    flat(rect(0, 0.63, 0.15, 0.07), 0xc8322b, 3)
    flat(rect(-0.1, -0.05, 0.03, 0.4), 0x5f9b74, 4)


def phone(flat):
    """Cheap calls."""
    n = 18
    flat(rect(0, 0, 1.2, 1.8), 0x2a62a4)
    flat([(-0.6, -0.9), (0.6, -0.9), (0.6, -0.15), (-0.6, -0.5)], 0xf0c040, 1)
    flat(rect(-0.05, 0.05, 0.5, 0.92), 0x1d1f22, 2)
    flat(rect(-0.05, 0.08, 0.42, 0.72), 0xdfeaf0, 3)
    flat(disc(0.3, 0.52, 0.2, n), 0xe2502c, 4)
    for i in range(3):
        flat(rect(-0.05, 0.28 - i * 0.18, 0.3, 0.09), [0x58a06e, 0xe2a53a, 0x4a86c8][i], 4)
    flat(rect(0.3, 0.52, 0.2, 0.05), WHITE, 5)
    flat(rect(0.3, 0.52, 0.05, 0.2), WHITE, 5)


def falls(flat):
    """A day out by the water."""
    n = 18
    flat(rect(0, 0.45, 1.2, 0.9), 0x8fc6dc)
    flat(rect(0, -0.45, 1.2, 0.9), 0x2f7f8c)
    flat(disc(0.28, 0.55, 0.16, n), 0xf6dc7a, 1)
    flat([(-0.6, -0.3), (0.6, -0.3), (0.6, 0.3), (0.2, 0.42), (-0.2, 0.28), (-0.6, 0.4)], 0x4f7a3c, 2)
    flat([(-0.28, -0.42), (0.3, -0.42), (0.22, 0.3), (-0.2, 0.26)], 0xe8f2f2, 3)
    for i in range(3):
        flat(rect(-0.13 + i * 0.13, -0.05, 0.025, 0.6), 0xb4d6dc, 4)
    flat([(-0.45, -0.72), (0.12, -0.72), (0.2, -0.6), (-0.52, -0.6)], 0xc8452f, 4)
    flat([(-0.16, -0.58), (-0.16, -0.25), (0.08, -0.58)], WHITE, 4)
    flat(rect(0, 0.79, 1.2, 0.2), 0xf4efe2, 3)


# For near and far: the same three posters in fewer shapes, from the back to the front.
SIMPLE = {
    bottle: [(rect(0, 0, 1.2, 1.8), 0xe2642c), (disc(0, 0.1, 0.5, 6), 0xf2c14a), ([(-0.15, -0.7), (0.15, -0.7), (0.15, 0.1), (0.06, 0.66), (-0.06, 0.66), (-0.15, 0.1)], 0x2f6b45), (rect(0, -0.2, 0.3, 0.3), WHITE)],
    phone: [(rect(0, 0, 1.2, 1.8), 0x2a62a4), ([(-0.6, -0.9), (0.6, -0.9), (0.6, -0.15), (-0.6, -0.5)], 0xf0c040), (rect(-0.05, 0.05, 0.5, 0.92), 0x1d1f22), (rect(-0.05, 0.08, 0.42, 0.72), 0xdfeaf0), (disc(0.3, 0.52, 0.2, 6), 0xe2502c)],
    falls: [(rect(0, 0, 1.2, 1.8), 0x2f7f8c), (rect(0, 0.5, 1.2, 0.8), 0x8fc6dc), ([(-0.6, -0.3), (0.6, -0.3), (0.6, 0.3), (-0.6, 0.4)], 0x4f7a3c), ([(-0.28, -0.42), (0.3, -0.42), (0.22, 0.3), (-0.2, 0.26)], 0xe8f2f2), (rect(0, 0.79, 1.2, 0.2), 0xf4efe2)],
}
MAIN = {bottle: 0xb0a840, phone: 0xaab8be, falls: 0xdfe8e4}


def light(layers, foot):
    m = Kit()
    if foot:
        hull(m, (0, 0, 0.05), (0.42, 0.9, 0.1), "concrete", 0xaaa396)
    hull(m, (0, 0, 0.35), (0.12, 0.5, 0.5), "metal", shade(FRAME, 0.8), "xXyY")
    hull(m, (0, 0, 1.585), (0.2, 1.36, 1.99), "metal", FRAME)
    for s in (1, -1):
        for k, (pts, col) in enumerate(layers):
            m.face([(s * (0.106 + 0.006 * k), u * s, 1.58 + v) for u, v in pts], "matte", col)
    return lite(m)


for name, p in (("street_advert", bottle), ("street_advert_2", phone), ("street_advert_3", falls)):
    save("street", name, close=stand(p), near=light(SIMPLE[p], True), far=light([SIMPLE[p][0], (rect(0, 0, 0.5, 0.9), MAIN[p])], False))
