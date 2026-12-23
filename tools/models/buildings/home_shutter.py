"""Roller shutter, closed, over one shop front: 4.1 m along y and 2.5 m high, with its box and rails. The wall is at x = 0."""
from home_parts import *

L, H = 4.1, 2.5


def shutter():
    m = Kit()
    h = L / 2
    b = 0.015
    n = 30
    r = random.Random(6)
    x = 0.07
    for i in range(n):
        z0, z1 = 0.08 + (H - 0.3) * i / n, 0.08 + (H - 0.3) * (i + 1) / n
        c = shade(0xe2e2e2, r.uniform(0.94, 1.04))
        zm = z0 + (z1 - z0) * 0.55
        m.face([(x, -h, z0), (x, h, z0), (x + 0.028, h, zm), (x + 0.028, -h, zm)], "body", shade(c, 0.86))
        m.face([(x + 0.028, -h, zm), (x + 0.028, h, zm), (x, h, z1), (x, -h, z1)], "body", c)
    for s in (1, -1):
        bar(m, (0, min(s * h, s * (h + 0.09)), 0), (0.13, max(s * h, s * (h + 0.09)), H), "metal", 0x9a9d9c, b, "bu")
    bar(m, (0, -h - 0.09, H - 0.24), (0.32, h + 0.09, H + 0.1), "body", 0xd2d2d2, 0.04, "b")
    bar(m, (0.02, -h, 0.02), (0.13, h, 0.1), "metal", 0x8a8d8c, b, "b")
    for y in (-1.2, 1.2):
        m.box((0.14, y, 0.13), (0.05, 0.13, 0.07), "metal", 0xb79a4a, bevel=0.012, steps=1)
    m.box((0.13, 0, 0.62), (0.02, 0.24, 0.05), "metal", 0x7d8080, bevel=0.008, steps=1)
    m.occlude(0.5, 0.5)

    def fn(p, nn, c, k):
        c = mix(c, RUST, 0.5 * max(0, n3(p, 2.0) - 0.55) * 2 * max(0.2, 1 - p.z / 1.2))
        return c
    return weather(m.paint(fn), 0.6, 0.7, 0.08)


def near():
    m = Kit()
    h = L / 2
    plate(m, 0.08, -h, h, 0, H - 0.2, "body", 0xe0e0e0)
    for z in (0.42, 1.02, 1.62):
        plate(m, 0.09, -h, h, z, z + 0.3, "body", 0xb8b8b8)
    for y in (-h - 0.09, h):
        plate(m, 0.13, y, y + 0.09, 0, H, "metal", 0x9a9d9c)
    slab(m, (0, -h - 0.09, H - 0.24), (0.32, h + 0.09, H + 0.1), "body", 0xd2d2d2, "b")
    return weather(m.occlude(0.5, 0.5), 0.6, 0.7, 0.08)


def far():
    m = plate(Kit(), 0.09, -L / 2, L / 2, 0, H - 0.2, "body", 0xc4c4c4)
    return slab(m, (0, -L / 2 - 0.09, H - 0.24), (0.32, L / 2 + 0.09, H + 0.1), "body", 0xc0c0c0, "b")


save("buildings", "home_shutter", close=shutter(), near=near(), far=far())
