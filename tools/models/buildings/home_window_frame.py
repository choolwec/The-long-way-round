"""Window frame with a sill and burglar bars. The glass is left to the wall behind it, so that lit rooms show at night.
The opening is 2.04 m wide and 1.44 m high, and its lower edge is the origin."""
from home_parts import *

W, H = 2.04, 1.44


def frame(lod):
    m = Kit()
    b = 0.01 if lod == 0 else 0
    w = W / 2
    # Outer frame, middle post and the bar below the top lights.
    for s in (1, -1):
        bar(m, (0, s * w - 0.05, 0), (0.09, s * w + 0.05, H), "body", 0xf4f4f4, b)
    bar(m, (0, -w - 0.05, H - 0.05), (0.1, w + 0.05, H + 0.05), "body", 0xf4f4f4, b)
    bar(m, (0, -0.045, 0), (0.075, 0.045, H - 0.05), "body", 0xececec, b)
    bar(m, (0, -w + 0.05, H * 0.72), (0.065, w - 0.05, H * 0.72 + 0.05), "body", 0xececec, b)
    # Plaster band above and a sloping sill below.
    bar(m, (0, -w - 0.16, H + 0.05), (0.07, w + 0.16, H + 0.15), "concrete", 0xcfc6b4, b)
    m.box((0.09, 0, -0.06), (0.2, W + 0.34, 0.09), "concrete", 0xb9ab97, turn=(0, 0.12, 0), bevel=0.015 if lod == 0 else 0, steps=1)
    if lod == 0:
        # Opening leaves.
        for a, c in ((-w + 0.05, -0.045), (0.045, w - 0.05)):
            for y in (a + 0.018, c - 0.018):
                m.box((0.03, y, H * 0.36), (0.04, 0.035, H * 0.72), "body", 0xe2e2e2)
            m.box((0.05, (a + c) / 2 - 0.3 * (1 if a < 0 else -1), H * 0.36), (0.02, 0.03, 0.14), "metal", STEEL)
        # Bars, with a diamond in the middle of each half.
        for i in range(8):
            z = 0.09 + i * 0.165
            m.box((0.085, 0, z), (0.012, W, 0.016), "metal", 0x3a3734)
        for y in (-w * 0.5, w * 0.5):
            for t in (-0.3, 0.3):
                m.box((0.087, y + t * 1.2, H / 2), (0.012, 0.016, H), "metal", 0x3a3734)
            for s in (1, -1):
                for q in (1, -1):
                    m.box((0.092, y + s * 0.1, 0.66 + q * 0.16), (0.01, 0.014, 0.38), "metal", 0x3a3734, turn=(s * q * 0.56, 0, 0))
        r = random.Random(3)
        for y in (-0.62, 0.4):
            pot(m, (0.115, y, -0.01), 0.07, 0.13, sides=10, blades=12, seed=int(y * 10) + 9, flower=0xc8452f if y > 0 else 0xe8b52f, tall=0.16)
    else:
        for i in range(4):
            z = 0.17 + i * 0.33
            m.face([(0.08, -w, z - 0.012), (0.08, w, z - 0.012), (0.08, w, z + 0.012), (0.08, -w, z + 0.012)], "matte", 0x4a4642)
    m.occlude(0.55, 0.5, ground=False)
    return m.paint(lambda p, n, c, k: mix(c, EARTH, 0.22 * n3(p, 3.0) if k == "concrete" and n.z > 0.3 else 0.0))


def near():
    m = Kit()
    w = W / 2
    x = 0.09
    c = 0xf0f0f0
    for s in (1, -1):
        plate(m, x, s * w - 0.05, s * w + 0.05, 0, H, "body", c)
        y = s * (w - 0.05)
        m.face([(0, y, 0), (x, y, 0), (x, y, H), (0, y, H)][:: -1 if s < 0 else 1], "body", shade(c, 0.6))
    plate(m, x, -w - 0.05, w + 0.05, H - 0.05, H + 0.05, "body", c)
    m.face([(0, -w, H - 0.05), (0, w, H - 0.05), (x, w, H - 0.05), (x, -w, H - 0.05)], "body", shade(c, 0.45))
    plate(m, 0.07, -0.045, 0.045, 0, H, "body", shade(c, 0.95))
    plate(m, 0.065, -w, w, H * 0.72, H * 0.72 + 0.05, "body", shade(c, 0.95))
    for z in (0.22, 0.52, 0.82):
        plate(m, 0.08, -w, w, z - 0.012, z + 0.012, "matte", 0x4a4642)
    slab(m, (0, -w - 0.16, H + 0.05), (0.07, w + 0.16, H + 0.15), "concrete", 0xcfc6b4, "blr")
    slab(m, (0, -w - 0.17, -0.1), (0.19, w + 0.17, -0.01), "concrete", 0xb5a590, "b")
    return m


def far():
    m = Kit()
    w = W / 2
    for s in (1, -1):
        m.face([(0.09, s * w - 0.06, 0), (0.09, s * w + 0.06, 0), (0.09, s * w + 0.06, H), (0.09, s * w - 0.06, H)], "body", 0xe0e0e0)
    m.face([(0.09, -w - 0.06, H - 0.06), (0.09, w + 0.06, H - 0.06), (0.09, w + 0.06, H + 0.08), (0.09, -w - 0.06, H + 0.08)], "body", 0xe0e0e0)
    return slab(m, (0, -w - 0.17, -0.1), (0.19, w + 0.17, -0.01), "concrete", 0xb9ab97, "bu")


save("buildings", "home_window_frame", close=frame(0), near=near(), far=far())
