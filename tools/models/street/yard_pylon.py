"""Portal of a substation, 17.6 m wide along y and 9.5 m high: two lattice towers, a lattice beam, insulators and wires."""
from yard_common import *

HY, HB = 8.8, 8.7


def lattice(m, a, b, w0, w1, q, bays, r, up=(1, 0, 0)):
    """Four corner bars that taper from w0 to w1, with crossing braces."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = Vector(up)
    v = d.cross(u)
    corner = lambda t, i: a.lerp(b, t) + (u * (1, 1, -1, -1)[i] + v * (1, -1, -1, 1)[i]) * (w0 + (w1 - w0) * t) / 2
    s = 4 if q == 2 else 3
    for i in range(4):
        m.tube(corner(0, i), corner(1, i), r, "metal", GALV, sides=s, caps=False)
    for k in range(bays):
        t0, t1 = k / bays, (k + 1) / bays
        for i in range(4):
            j = (i + 1) % 4
            p0, p1, q0, q1 = corner(t0, i), corner(t1, j), corner(t0, j), corner(t1, i)
            out = (p0 + p1 + q0 + q1) / 4 - a.lerp(b, (t0 + t1) / 2)
            if q == 2:
                m.tube(p0, p1, r * 0.55, "metal", GALV, sides=4, caps=False)
                m.tube(q0, q1, r * 0.55, "metal", GALV, sides=4, caps=False)
            elif k % 2:
                strip(m, p0, p1, r * 1.8, "metal", GALV, out=out)
            else:
                strip(m, q0, q1, r * 1.8, "metal", GALV, out=out)


def build(q):
    m = Kit()
    if q == 0:
        for s in (1, -1):
            m.tube((0, s * HY, 0), (0, s * HY, HB + 1.7), 0.35, "metal", 0x8d9294, sides=4, r2=0.1, caps=False)
        m.box((0, 0, HB), (0.35, HY * 2, 0.3), "metal", 0x8d9294)
        for y in (-6, 0, 6):
            strip(m, (-3.1, y, HB - 4.9), (0, y, HB - 1.3), 0.06, "matte", 0x33363a, out=(0, 1, 0))
            strip(m, (3.1, y, HB - 4.9), (0, y, HB - 1.3), 0.06, "matte", 0x33363a, out=(0, 1, 0))
            m.tube((0, y, HB - 0.1), (0, y, HB - 1.3), 0.09, "matte", 0x7a4632, sides=3, caps=False)
        return m
    for s in (1, -1):
        lattice(m, (0, s * HY, 0.2), (0, s * HY, HB + 0.9), 0.85, 0.28, q, 9 if q == 2 else 6, 0.04 if q == 2 else 0.06)
        slab(m, (0, s * HY, 0.12), (1.25, 1.25, 0.24), "concrete", CONCRETE, q, 0.03)
        m.tube((0, s * HY, HB + 0.9), (0, s * HY, HB + 1.7), 0.02, "metal", GALV, sides=4)
    lattice(m, (0, -HY + 0.15, HB), (0, HY - 0.15, HB), 0.42, 0.42, q, 20 if q == 2 else 12, 0.032 if q == 2 else 0.05)
    for y in (-6, 0, 6):
        n = 12 if q == 2 else 5
        if q == 2:
            prof = [(0.03, HB - 1.35)]
            for i in range(7):
                z = HB - 1.3 + i * 0.15
                prof += [(0.05, z), (0.13, z + 0.03), (0.05, z + 0.09)]
            prof += [(0.03, HB - 0.2)]
        else:
            prof = [(0.03, HB - 1.35), (0.13, HB - 1.0), (0.05, HB - 0.8), (0.13, HB - 0.5), (0.03, HB - 0.2)]
        m.lathe(prof, "matte", 0x7a4632, at=(0, y, 0), sides=n)
        # Wires that sag away to both sides, down to the transformers.
        for s in (1, -1):
            pts = [(0, y, HB - 1.35), (s * 1.6, y, HB - 3.3), (s * 3.1, y, HB - 4.9)]
            if q == 2:
                m.sweep(pts, 0.016, "matte", 0x33363a, sides=4)
            else:
                for a, b in zip(pts, pts[1:]):
                    m.tube(a, b, 0.03, "matte", 0x33363a, sides=3, caps=False)
    return m


finish("yard_pylon", build, near=350, far=40, shadow=0.25, dust=0.2, rust=0.3)
