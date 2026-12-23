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
    n = 7
    w = (L - 0.3) / n
    for s in (-1, 1):
        for i in range(n):
            a = -x1 + 0.15 + i * w
            for u0, u1, i0, i1, tone in ((0, 0.5, 0, 0, 0xf0f0ec), (0.5, 0.6, 0, 0.05, 0xb4b4b0), (0.6, 0.9, 0.05, 0.05, 0xd8d8d4), (0.9, 1, 0.05, 0, 0xc8c8c4)):
                y0, y2 = s * (y1 - 0.02 - i0), s * (y1 - 0.02 - i1)
                q = [(a + u1 * w, y2, 0.3), (a + u0 * w, y0, 0.3), (a + u0 * w, y0, H - 0.1), (a + u1 * w, y2, H - 0.1)]
                m.face(q if s > 0 else q[::-1], "body", tone)
        slab(m, (-x1, x1), (s * (y1 - 0.05) - 0.05, s * (y1 - 0.05) + 0.05), (H - 0.12, H), "body", 0xffffff, "")
        slab(m, (-x1, x1), (s * (y1 - 0.05) - 0.05, s * (y1 - 0.05) + 0.05), (0.1, 0.32), "body", 0xe2e2de, "b")
        for x in (-x1 + 0.08, x1 - 0.08):
            slab(m, (x - 0.09, x + 0.09), (s * (y1 - 0.05) - 0.07, s * (y1 - 0.05) + 0.07), (0.05, H + 0.01), "body", 0xf4f4f0, "b")
    for i in range(4):
        a, b = -x1 + i * L / 4, -x1 + (i + 1) * L / 4
        m.face([(a, -y1 + 0.1, H - 0.03), (b, -y1 + 0.1, H - 0.03), (b, y1 - 0.1, H - 0.03), (a, y1 - 0.1, H - 0.03)], "body", (0xdededa, 0xccccc8)[i % 2])
    m.face([(-x1 + 0.03, y1, 0.1), (-x1 + 0.03, -y1, 0.1), (-x1 + 0.03, -y1, H), (-x1 + 0.03, y1, H)], "body", 0xdcdcd8)
    for s in (-1, 1):
        q = [(x1 - 0.01, s * 0.01, 0.25), (x1 - 0.01, s * 1.1, 0.25), (x1 - 0.01, s * 1.1, H - 0.1), (x1 - 0.01, s * 0.01, H - 0.1)]
        m.face(q if s > 0 else q[::-1], "body", 0xeeeeea)
        for y in (0.28, 0.82):
            m.tube((x1 + 0.03, s * y, 0.2), (x1 + 0.03, s * y, H - 0.1), 0.028, "metal", 0xc4c8c8, sides=3, caps=False)
    m.face([(x1 - 0.03, -y1, 0.1), (x1 - 0.03, y1, 0.1), (x1 - 0.03, y1, H), (x1 - 0.03, -y1, H)], "body", 0xc4c4c0)
    m.occlude(reach=1.0, strength=0.45)
    return m


far = Kit()
slab(far, (-L / 2, L / 2), (-W / 2, W / 2), (0.1, H), "body", 0xe4e4e0, "b", {"t": 0xdcdcd8, "f": 0xd4d4d0})
for s in (-1, 1):
    for i in range(6):
        x = -2.5 + i
        q = [(x + 0.18, s * (W / 2 + 0.01), 0.3), (x - 0.18, s * (W / 2 + 0.01), 0.3), (x - 0.18, s * (W / 2 + 0.01), H - 0.15), (x + 0.18, s * (W / 2 + 0.01), H - 0.15)]
        far.face(q if s > 0 else q[::-1], "body", 0xb8b8b4)
for y in (-0.8, -0.28, 0.28, 0.8):
    far.face([(L / 2 + 0.03, y - 0.04, 0.2), (L / 2 + 0.03, y + 0.04, 0.2), (L / 2 + 0.03, y + 0.04, H - 0.1), (L / 2 + 0.03, y - 0.04, H - 0.1)], "metal", 0xc4c8c8)
save("buildings", "centre_container", close=build(True), near=middle(), far=far)
