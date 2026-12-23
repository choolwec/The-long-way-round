"""A shipping container of 20 feet, in the colour it is given. The doors look to +x."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


L, W, H = 6.06, 2.44, 2.59


def build(fine):
    m = Kit()
    x1, y1 = L / 2, W / 2
    # Ribbed sides: a zigzag of flat and sloping strips.
    n = 20 if fine else 9
    step = (L - 0.36) / n
    prof = []
    for i in range(n):
        a = -x1 + 0.18 + i * step
        prof += [(a, 0.0), (a + step * 0.34, 0.0), (a + step * 0.5, 0.045), (a + step * 0.84, 0.045)]
    prof.append((x1 - 0.18, 0.0))
    for s in (-1, 1):
        for (xa, ia), (xb, ib) in zip(prof, prof[1:]):
            q = [(xb, s * (y1 - 0.03 - ib), 0.3), (xa, s * (y1 - 0.03 - ia), 0.3), (xa, s * (y1 - 0.03 - ia), H - 0.1), (xb, s * (y1 - 0.03 - ib), H - 0.1)]
            tone = 0xf2f2ee if ia == ib == 0 else (0xdededa if ia == ib else 0xc2c2be)
            m.face(q if s > 0 else q[::-1], "body", tone)
    k = 10 if fine else 5
    for i in range(k):
        a, b = -x1 + 0.18 + i * (L - 0.36) / k, -x1 + 0.18 + (i + 1) * (L - 0.36) / k
        c = (a + b) / 2
        m.face([(a, -y1 + 0.05, H - 0.03), (c, -y1 + 0.05, H - 0.055), (c, y1 - 0.05, H - 0.055), (a, y1 - 0.05, H - 0.03)], "body", 0xe2e2de)
        m.face([(c, -y1 + 0.05, H - 0.055), (b, -y1 + 0.05, H - 0.03), (b, y1 - 0.05, H - 0.03), (c, y1 - 0.05, H - 0.055)], "body", 0xccccc8)
    # Blank end, rails, posts, corner castings.
    m.face([(-x1 + 0.05, y1, 0.2), (-x1 + 0.05, -y1, 0.2), (-x1 + 0.05, -y1, H), (-x1 + 0.05, y1, H)], "body", 0xe2e2de)
    if fine:
        for i in range(8):
            m.box((-x1 + 0.03, -y1 + 0.3 + i * 0.262, H / 2 + 0.05), (0.05, 0.12, H - 0.5), "body", 0xf2f2ee)
    b = 0.015 if fine else 0
    for y in (-y1 + 0.05, y1 - 0.05):
        m.box((0, y, H - 0.06), (L, 0.1, 0.12), "body", 0xffffff)
        m.box((0, y, 0.22), (L, 0.1, 0.18), "body", 0xe6e6e2)
        if fine:
            for x in (-0.95, 0.95):
                m.box((x, y, 0.21), (0.34, 0.11, 0.11), "matte", 0x25282a)
        for x in (-x1 + 0.08, x1 - 0.08):
            m.box((x, y, H / 2 + 0.05), (0.16, 0.12, H - 0.2), "body", 0xf4f4f0)
            for z in (0.12, H - 0.06):
                m.box((x, y, z), (0.18, 0.17, 0.13), "metal", 0x6d7275, bevel=b)
    for x in (-x1 + 0.05, x1 - 0.05):
        m.box((x, 0, H - 0.06), (0.1, W, 0.12), "body", 0xffffff)
        m.box((x, 0, 0.2), (0.1, W, 0.16), "body", 0xe6e6e2)
    slab(m, (-x1 + 0.09, x1 - 0.09), (-y1 + 0.06, y1 - 0.06), (0.12, 0.3), "matte", 0x33373a, "t")
    # Doors with four bars, handles, hinges, and plain labels.
    for s in (-1, 1):
        m.box((x1 - 0.02, s * 0.57, H / 2 + 0.05), (0.07, 1.1, H - 0.42), "body", 0xeeeeea, bevel=b)
        for y in (0.28, 0.82):
            m.tube((x1 + 0.05, s * y, 0.2), (x1 + 0.05, s * y, H - 0.1), 0.022, "metal", 0xc4c8c8, sides=6 if fine else 3)
            m.box((x1 + 0.07, s * (y - 0.12), 1.15), (0.03, 0.34, 0.05), "metal", 0xd4d8d8)
            if fine:
                for z in (0.32, 0.9, 1.7, H - 0.2):
                    m.box((x1 + 0.04, s * y, z), (0.05, 0.14, 0.06), "metal", 0x8d9396)
        if fine:
            for z in (0.5, 1.0, 1.6, 2.1):
                m.box((x1 + 0.02, s * 1.12, z), (0.05, 0.14, 0.1), "body", 0xc8c8c4)
    m.box((x1 + 0.017, 0.58, 1.95), (0.01, 0.42, 0.3), "matte", 0xe8e6de)
    m.occlude(reach=1.0, strength=0.45)

    def rust(p, n, c, k):
        if k != "body":
            return c
        t = max(0.0, noise.noise(Vector((p.x * 1.4, p.y * 1.4 + 5, p.z * 0.5)))) * (1.2 if p.z < 0.6 or p.z > H - 0.15 else 0.35)
        r = (0.62, 0.40, 0.28)
        t = min(0.6, t)
        return tuple(x * (1 - t) + y * t for x, y in zip(c, r))
    return m.paint(rust)


def middle():
    m = Kit()
    x1, y1 = L / 2, W / 2
    n = 6
    for s in (-1, 1):
        q = lambda x0, x2, z0, z1, e: [(x2, s * (y1 + e), z0), (x0, s * (y1 + e), z0), (x0, s * (y1 + e), z1), (x2, s * (y1 + e), z1)][:: s]
        m.face(q(-x1, x1, 0.1, H, -0.05), "body", 0xe8e8e4)
        for i in range(n):
            x = -x1 + (i + 0.5) * L / n
            m.face(q(x - 0.16, x + 0.16, 0.3, H - 0.12, -0.04), "body", 0xb8b8b4)
        m.face(q(-x1, x1, H - 0.14, H, 0), "body", 0xffffff)
        m.face(q(-x1, x1, 0.1, 0.3, 0), "body", 0xdededa)
        for x in (-x1 + 0.08, x1 - 0.08):
            m.face(q(x - 0.09, x + 0.09, 0.05, H, 0.01), "body", 0xf8f8f4)
    for i in range(3):
        a, b = -x1 + i * L / 3, -x1 + (i + 1) * L / 3
        m.face([(a, -y1, H), (b, -y1, H), (b, y1, H), (a, y1, H)], "body", (0xdededa, 0xccccc8)[i % 2])
    m.face([(-x1, y1, 0.1), (-x1, -y1, 0.1), (-x1, -y1, H), (-x1, y1, H)], "body", 0xdcdcd8)
    f = lambda x, y0, y2, z0, z1: [(x, y0, z0), (x, y2, z0), (x, y2, z1), (x, y0, z1)]
    m.face(f(x1 - 0.02, -y1, y1, 0.1, H), "body", 0xc8c8c4)
    for s in (-1, 1):
        m.face(f(x1, s * 0.56 - 0.53, s * 0.56 + 0.53, 0.25, H - 0.12), "body", 0xeeeeea)
        for y in (0.28, 0.82):
            m.face(f(x1 + 0.04, s * y - 0.035, s * y + 0.035, 0.2, H - 0.1), "metal", 0xc4c8c8)
    return m


far = Kit()
slab(far, (-L / 2, L / 2), (-W / 2, W / 2), (0.1, H), "body", 0xd4d4d0, "b", {"t": 0xdcdcd8, "f": 0xe0e0dc})
far.face([(L / 2 + 0.03, -0.07, 0.2), (L / 2 + 0.03, 0.07, 0.2), (L / 2 + 0.03, 0.07, H - 0.1), (L / 2 + 0.03, -0.07, H - 0.1)], "body", 0x8a8a86)
save("buildings", "centre_container", close=build(True), near=middle(), far=far)
