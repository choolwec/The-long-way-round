"""Front door of a small house: planks in a timber frame, painted, with a printed curtain, a swept step of stone and a mat.
Stands against the wall at x = 0; 1.35 m along y."""
from home_parts import *

W, H = 1.3, 2.08


def door():
    m = Kit()
    w = W / 2
    b = 0.012
    for s in (1, -1):
        bar(m, (0, min(s * w, s * (w - 0.1)), 0), (0.1, max(s * w, s * (w - 0.1)), H), "matte", 0x7a5c40, b, "bu")
    bar(m, (0, -w - 0.03, H - 0.1), (0.12, w + 0.03, H + 0.02), "matte", 0x7a5c40, b, "b")
    r = random.Random(2)
    n = 7
    y0, y1 = -w + 0.1, w - 0.1
    for i in range(n):
        a, c = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        slab(m, (0, a + 0.005, 0.05), (0.045, c - 0.005, H - 0.1), "body", shade(0xf0f0f0, r.uniform(0.84, 1.05)), "but")
    for z in (0.45, 1.6):
        slab(m, (0.045, y0, z), (0.07, y1, z + 0.11), "body", 0xd6d6d6, "b")
    m.box((0.06, 0, 1.06), (0.022, 0.12, 1.42), "body", 0xd6d6d6, turn=(0.42, 0, 0))
    for z in (0.5, 1.65):
        m.box((0.078, y0 + 0.14, z), (0.012, 0.3, 0.05), "metal", 0x4a4744, bevel=0.004, steps=1)
    m.sweep([(0.06, y1 - 0.1, 0.95), (0.11, y1 - 0.1, 0.97), (0.11, y1 - 0.1, 1.13), (0.06, y1 - 0.1, 1.15)], 0.011, "metal", 0x4a4744, sides=6)
    # Step, mat and two tins with flowers.
    m.box((0.34, 0, -0.05), (0.66, W + 0.24, 0.22), "concrete", 0xa3937e, bevel=0.03, steps=1)
    m.box((0.38, 0, 0.067), (0.36, 0.7, 0.016), "matte", 0xa04a3c)
    for i in range(5):
        m.box((0.38, -0.28 + 0.14 * i, 0.076), (0.36, 0.05, 0.006), "matte", (0xe0b04a, 0x3f6a7a)[i % 2])
    for y, fl in ((-w - 0.32, 0xd8584a), (w + 0.34, 0xe8b53a)):
        m.lathe([(0.12, 0), (0.12, 0.27), (0.105, 0.27), (0.1, 0.23), (0, 0.23)], "metal", 0xb0aca0, at=(0.22, y, 0), sides=14)
        leaves(m, (0.22, y, 0.25), (0.16, 0.16, 0.2), 24, int(y * 10) + 30, long=0.24, wide=0.09)
        leaves(m, (0.22, y, 0.36), (0.2, 0.2, 0.22), 9, int(y * 10) + 40, cols=(fl, shade(fl, 1.15)), long=0.08, wide=0.08, droop=0)
    return weather(m.occlude(0.5, 0.6), 0.6, 0.5, 0.08)


def near():
    m = Kit()
    w = W / 2
    slab(m, (0, -w - 0.02, 0), (0.1, w + 0.02, H), "matte", 0x7a5c40, "bu")
    plate(m, 0.105, -w + 0.1, w - 0.1, 0.05, H - 0.1, "body", 0xe4e4e4)
    for z in (0.45, 1.6):
        plate(m, 0.11, -w + 0.1, w - 0.1, z, z + 0.11, "body", 0xc4c4c4)
    slab(m, (0, -w - 0.12, -0.16), (0.67, w + 0.12, 0.06), "concrete", 0xa3937e, "bu")
    for y, fl in ((-w - 0.32, 0xd8584a), (w + 0.34, 0xe8b53a)):
        m.lathe([(0.12, 0), (0.12, 0.27)], "metal", 0xb0aca0, at=(0.22, y, 0), sides=3)
        m.lathe([(0.24, 0.27), (0, 0.6)], "matte", 0x5a7a3c, at=(0.22, y, 0), sides=4)
        m.face([(0.33, y - 0.09, 0.42), (0.33, y + 0.09, 0.42), (0.24, y + 0.06, 0.56), (0.24, y - 0.06, 0.56)], "matte", fl)
    return weather(m.occlude(0.5, 0.6), 0.6, 0.5, 0.08)


def far():
    m = Kit()
    w = W / 2
    plate(m, 0.1, -w - 0.02, w + 0.02, 0, H, "matte", 0x70553c)
    plate(m, 0.105, -w + 0.1, w - 0.1, 0.05, H - 0.1, "body", 0xd0d0d0)
    slab(m, (0, -w - 0.12, -0.16), (0.67, w + 0.12, 0.06), "concrete", 0x9c886f, "bulr")
    for y in (-w - 0.32, w + 0.34):
        m.lathe([(0.2, 0), (0, 0.6)], "matte", 0x7a7a40, at=(0.24, y, 0), sides=3)
    return m


save("buildings", "home_plank_door", close=door(), near=near(), far=far())
