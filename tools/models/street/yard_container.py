"""Shipping container, 6.1 m long along x, with ribbed sides and its doors in front. It takes the colour given by the game."""
from yard_common import *

L, W, H = 6.1, 2.44, 2.55


def build(q):
    m = Kit()
    hx, hy = L / 2, W / 2
    if q == 0:
        m.box((0, 0, H / 2), (L, W, H), "body", 0xe8e8e8)
        for y in (0.05, -1.17):
            m.face([(hx + 0.01, y, 0.15), (hx + 0.01, y + 1.12, 0.15), (hx + 0.01, y + 1.12, H - 0.15), (hx + 0.01, y, H - 0.15)], "body", 0xc4c4c4)
        return m
    # Corrugated walls: the outline seen from above, pulled up.
    ribs = 22 if q == 2 else 6
    d = 0.045 if q == 2 else 0.06
    def side(x0, x1, y, s):
        """Points along one wall, with ribs that go in and out."""
        out = []
        for i in range(ribs):
            for t, e in ((0.0, 0), (0.32, 0), (0.5, 1), (0.82, 1)):
                out.append((x0 + (x1 - x0) * (i + t) / ribs, y - s * d * e))
        return out + [(x1, y)]
    x = hx - 0.08
    wall = side(-x, x, -hy + 0.03, -1), side(x, -x, hy - 0.03, 1)
    for pts in wall:
        for a, b in zip(pts, pts[1:]):
            deep = abs(a[1]) < hy - 0.05 and abs(b[1]) < hy - 0.05
            m.face([(*a, 0.14), (*b, 0.14), (*b, H - 0.1), (*a, H - 0.1)], "body", 0xd8d8d8 if deep else 0xf0f0f0)
    # Roof, ribbed close by.
    if q == 2:
        n = 20
        for i in range(n):
            x0, x1 = -x + 2 * x * i / n, -x + 2 * x * (i + 1) / n
            u = x0 + (x1 - x0) * 0.35
            zt, zb = H - 0.02, H - 0.045
            m.face([(x0, -hy + 0.06, zb), (u, -hy + 0.06, zt), (u, hy - 0.06, zt), (x0, hy - 0.06, zb)], "body", 0xdcdcdc)
            m.face([(u, -hy + 0.06, zt), (x1, -hy + 0.06, zb), (x1, hy - 0.06, zb), (u, hy - 0.06, zt)], "body", 0xe8e8e8)
    else:
        for i in range(3):
            x0, x1 = -x + 2 * x * i / 3, -x + 2 * x * (i + 1) / 3
            m.face([(x0, -hy + 0.06, H - 0.03), (x1, -hy + 0.06, H - 0.03), (x1, hy - 0.06, H - 0.03), (x0, hy - 0.06, H - 0.03)], "body", 0xe0e0e0 if i % 2 else 0xd8d8d8)
    # The frame.
    fr = 0xc4c4c4
    for s in (1, -1):
        for z, h in ((0.075, 0.15), (H - 0.05, 0.1)):
            slab(m, (0, s * (hy - 0.04), z), (L - 0.2, 0.08, h), "body", fr, q, 0.012)
            slab(m, (s * (hx - 0.05), 0, z), (0.1, W - 0.2, h), "body", fr, q, 0.012)
        for t in (1, -1):
            slab(m, (s * (hx - 0.06), t * (hy - 0.06), H / 2), (0.12, 0.12, H), "body", fr, q, 0.012)
            if q == 2:
                for z in (0.06, H - 0.06):
                    m.box((s * (hx - 0.085), t * (hy - 0.078), z), (0.18, 0.165, 0.125), "metal", 0x8a8d8e, bevel=0.01)
                    m.box((s * (hx + 0.003), t * (hy - 0.078), z), (0.01, 0.06, 0.05), "matte", 0x1c1d1f)
                    m.box((s * (hx - 0.085), t * (hy + 0.003), z), (0.08, 0.01, 0.05), "matte", 0x1c1d1f)
    # The closed end, ribbed; and the doors.
    e = -hx + 0.07
    k = 7 if q == 2 else 2
    for i in range(k):
        y0, y1 = -hy + 0.1 + (W - 0.2) * i / k, -hy + 0.1 + (W - 0.2) * (i + 1) / k
        u = y0 + (y1 - y0) * 0.55
        m.face([(e, u, 0.14), (e, y0, 0.14), (e, y0, H - 0.1), (e, u, H - 0.1)], "body", 0xeeeeee)
        m.face([(e + 0.03, y1, 0.14), (e, u, 0.14), (e, u, H - 0.1), (e + 0.03, y1, H - 0.1)], "body", 0xcccccc)
    e = hx - 0.05
    for s in (1, -1):
        m.box((e - 0.03, s * (hy - 0.12) / 2, H / 2 + 0.02), (0.06, hy - 0.14, H - 0.26), "body", 0xe6e6e6, bevel=0.012 if q == 2 else 0)
        for y in ((0.18, 0.8) if q else ()):
            m.tube((e + 0.035, s * y, 0.12), (e + 0.035, s * y, H - 0.1), 0.022, "metal", 0xb9bcbc, sides=8 if q == 2 else 3, caps=False)
            if q == 2:
                m.box((e + 0.05, s * (y + 0.1), 1.05), (0.02, 0.26, 0.035), "metal", 0xa3a6a6)
                for z in (0.3, 1.25, 2.25):
                    m.box((e + 0.03, s * y, z), (0.03, 0.1, 0.05), "metal", 0x8a8d8e)
        if q == 2:
            for z in (0.4, 1.0, 1.6, 2.2):
                m.box((e + 0.01, s * (hy - 0.12), z), (0.05, 0.09, 0.09), "body", 0xb0b0b0)
    # A plain plate and marks without words.
    m.box((e + 0.004, 0.62, 1.75), (0.012, 0.36, 0.26), "matte", 0xe9e7df)
    if q == 2:
        for i in range(4):
            m.box((e + 0.012, 0.62, 1.84 - i * 0.06), (0.004, 0.26 - 0.05 * (i % 2), 0.022), "matte", 0x33363a)
    return m


def wear(p, n, c, k):
    """Rust that runs down from the roof and along the lower edge."""
    if k != "body":
        return c
    t = max(0.0, bump((p.x, p.y, p.z * 0.25), 0.5, 3)) * 0.9 + max(0.0, 1 - p.z / 0.35) * 0.35 * (0.6 + bump(p, 0.4, 8))
    return shade(c, 1 - 0.45 * max(0, min(1, t))) if t > 0.12 else c


kits = [worn(build(q).occlude(0.45, rays=40), foot=0.3, dust=0.3, patch=0.06).paint(wear) for q in (2, 1, 0)]
lean(kits[1], 200), lean(kits[2], 16)
save("street", "yard_container", close=kits[0], near=kits[1], far=kits[2])
