"""A works chimney, 20 m high, in brick with a painted top, a platform, a ladder and red lamps. It may be stretched upwards."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


H = 20.0
rad = lambda z: 1.12 - 0.36 * z / H
BRICK, RIM = 0xa06a52, 0x6b625b


def build(fine):
    m = Kit()
    k = 24 if fine else 12
    m.box((0, 0, 0.7), (3.0, 3.0, 1.4), "concrete", 0x9f978c, bevel=0.06 if fine else 0)
    m.box((0, 0, 1.5), (2.7, 2.7, 0.2), "concrete", 0xb3aa9d, bevel=0.03 if fine else 0)
    # Shaft in lengths, each a little off in colour, with steel bands.
    zs = [1.6, 3.6, 5.6, 7.6, 9.6, 11.6, 13.6] if fine else [1.6, 5.6, 9.6, 13.6]
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        m.lathe([(rad(a), a), (rad(b), b)], "matte", shade(BRICK, 0.9 + 0.2 * ((i * 0.618) % 1)), sides=k)
    paint = (0xb03e30, 0xdcd8ce, 0xb03e30, 0xdcd8ce)
    for i, c in enumerate(paint):
        a, b = 13.6 + i * 1.45, 13.6 + (i + 1) * 1.45
        m.lathe([(rad(a), a), (rad(b), b)], "matte", c, sides=k)
    m.lathe([(rad(19.4), 19.4), (rad(19.4) + 0.14, 19.5), (rad(H) + 0.14, H - 0.1), (rad(H) - 0.02, H), (rad(H) - 0.2, H), (rad(H) - 0.22, 18.6), (0, 18.6)], "matte", RIM, sides=k)
    for z in (2.6, 4.6, 6.6, 8.6, 10.6, 12.8, 16.6) if fine else (4.6, 8.6, 12.8):
        m.lathe([(rad(z) + 0.0, z), (rad(z) + 0.045, z + 0.02), (rad(z) + 0.045, z + 0.16), (rad(z), z + 0.18)], "metal", 0x565c60, sides=k)
    # Platform with a rail, ladder up to the rim.
    z = 13.4
    r = rad(z)
    m.lathe([(r, z - 0.35), (r + 0.75, z), (r + 0.75, z + 0.06), (r, z + 0.06)], "metal", 0x7d8488, sides=k)
    n = 10 if fine else 8
    pts = [((r + 0.7) * math.cos(i / n * math.tau), (r + 0.7) * math.sin(i / n * math.tau), z + 0.06) for i in range(n + 1)]
    rail(m, pts, 1.0, r=0.03, col=0xc4c8c8, sides=5 if fine else 3, mid=fine)
    if fine:
        for i in range(17):
            a, b = 1.8 + i * 1.05, 1.8 + (i + 1) * 1.05
            ladder(m, (rad(a) + 0.14, 0, a), 1.05, (1, 0), w=0.4, step=0.35, col=0x8d9396, sides=4)
        m.sweep([(-rad(2) - 0.05, 0.2, 1.5), (-rad(13) - 0.05, 0.2, 13.0), (-rad(19) - 0.05, 0.2, 19.6), (-rad(19) - 0.05, 0.2, 21.2)], 0.025, "metal", 0xb07a50, sides=4)
    else:
        for s in (-1, 1):
            m.tube((rad(1.6) + 0.14, s * 0.2, 1.6), (rad(H) + 0.18, s * 0.2, H + 0.4), 0.035, "metal", 0x8d9396, sides=3)
    m.occlude(reach=1.5, strength=0.5)

    def soot(p, n, c, k):
        s = max(0.0, (p.z - 17.2) / 2.8) * 0.55
        w = 1 + 0.16 * noise.noise(Vector((math.atan2(p.y, p.x) * 2.2, p.z * 0.22, 3)))
        return shade(c, (1 - s) * w)
    m.paint(soot)
    for z in (13.9, 19.75):
        for i in range(3):
            a = i / 3 * math.tau + 0.6
            r = rad(z) + (0.78 if z < 15 else 0.2)
            m.lathe([(0.08, 0), (0.12, 0.05), (0.12, 0.22), (0, 0.32)], "lamp", 0xff2a18, at=(r * math.cos(a), r * math.sin(a), z + (0.9 if z < 15 else 0)), sides=6 if fine else 4)
    return m


def middle():
    m = Kit()
    k = 12
    slab(m, (-1.5, 1.5), (-1.5, 1.5), (0, 1.4), "concrete", 0x9f978c, "b")
    slab(m, (-1.35, 1.35), (-1.35, 1.35), (1.4, 1.6), "concrete", 0xb3aa9d, "b")
    for a, b, t in ((1.6, 5.6, 0.92), (5.6, 9.6, 1.04), (9.6, 13.6, 0.97)):
        m.lathe([(rad(a) + 0.05, a), (rad(a) + 0.05, a + 0.16), (rad(a), a + 0.17), (rad(b), b)], "matte", shade(BRICK, t), sides=k)
    for i, c in enumerate((0xb03e30, 0xdcd8ce, 0xb03e30, 0xdcd8ce)):
        a, b = 13.6 + i * 1.45, 13.6 + (i + 1) * 1.45
        m.lathe([(rad(a), a), (rad(b), b)], "matte", c, sides=k)
    m.lathe([(rad(19.4), 19.4), (rad(H) + 0.14, 19.5), (rad(H) + 0.14, H), (rad(H) - 0.2, H), (rad(H) - 0.22, 19.0), (0, 19.0)], "matte", RIM, sides=k)
    z = 13.4
    r = rad(z) + 0.75
    m.lathe([(rad(z), z - 0.35), (r, z), (r, z + 0.06), (rad(z), z + 0.06)], "metal", 0x7d8488, sides=8)
    for i in range(8):
        a, b = i / 8 * math.tau, (i + 1) / 8 * math.tau
        p, q = (0.95 * r * math.cos(a), 0.95 * r * math.sin(a)), (0.95 * r * math.cos(b), 0.95 * r * math.sin(b))
        m.tube((*p, z + 1.0), (*q, z + 1.0), 0.03, "metal", 0xc4c8c8, sides=3, caps=False)
        m.tube((*p, z), (*p, z + 1.0), 0.03, "metal", 0xc4c8c8, sides=3, caps=False)
    for s in (-1, 1):
        m.tube((rad(1.6) + 0.14, s * 0.2, 1.6), (rad(H) + 0.18, s * 0.2, H + 0.4), 0.035, "metal", 0x8d9396, sides=3, caps=False)
    m.occlude(reach=1.5, strength=0.5)
    m.paint(lambda p, n, c, k: shade(c, 1 - max(0.0, (p.z - 17.2) / 2.8) * 0.55))
    for z in (14.3, 19.75):
        for i in range(3):
            a = i / 3 * math.tau + 0.6
            r = rad(z) + (0.75 if z < 15 else 0.2)
            m.lathe([(0.12, 0), (0.12, 0.22), (0, 0.32)], "lamp", 0xff2a18, at=(r * math.cos(a), r * math.sin(a), z), sides=3)
    return m


far = Kit()
far.lathe([(1.12, 0), (rad(13.6), 13.6)], "matte", 0x98664f, sides=8)
for i, c in enumerate((0xb03e30, 0xdcd8ce, 0xa23a2e)):
    a, b = 13.6 + i * 2, 13.6 + (i + 1) * 2
    far.lathe([(rad(a), a), (rad(b), b)], "matte", c, sides=8)
far.lathe([(rad(19.6) + 0.13, 19.4), (rad(H) + 0.13, H), (0, H - 0.05)], "matte", 0x4a4541, sides=8)
far.lathe([(rad(13.4) + 0.7, 13.3), (rad(13.4) + 0.7, 13.6), (rad(13.4), 13.61)], "metal", 0x7d8488, sides=5)
far.lathe([(0.2, 0), (0.2, 0.3), (0, 0.4)], "lamp", 0xff2a18, at=(rad(H), 0, H), sides=3)
save("buildings", "centre_chimney_stack", close=build(True), near=middle(), far=far)
