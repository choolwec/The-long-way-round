"""Lattice mast for telephones, 37 m high, banded in red and white, with aerials, dishes, a red lamp and a cabin."""
from yard_common import *

H, W0, W1 = 34.0, 1.35, 0.42
RED, PALE = 0xc8322b, 0xefebe2


def simple():
    m = Kit()
    w = lambda z: (W0 + (W1 - W0) * min(1, z / (H * 0.9))) * 0.55
    for k in range(5):
        z0, z1 = H * k / 5, H * (k + 1) / 5
        m.tube((0, 0, z0), (0, 0, z1), w(z0), "matte", RED if k % 2 == 0 else PALE, sides=3, r2=w(z1), caps=False)
    m.tube((0, 0, H - 2.2), (0, 0, H - 0.2), 0.95, "matte", 0xe4e6e4, sides=3, caps=False)
    m.lathe([(0.2, H), (0, H + 2.8)], "lamp", 0xff3a28, sides=3)
    m.box((-2.4, 1.9, 1.3), (2.0, 2.7, 2.6), "matte", 0xb9bdb6)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    n = 3
    w = lambda z: W0 + (W1 - W0) * min(1, z / (H * 0.9))
    C = lambda i, z: Vector((w(z) * math.cos(i / n * math.tau), w(z) * math.sin(i / n * math.tau), z))
    band = lambda z: RED if int(z / (H / 7)) % 2 == 0 else PALE
    bays = (7, 8, 23)[q]
    r = (0.13, 0.09, 0.055)[q]
    for k in range(bays):
        z0, z1 = H * k / bays, H * (k + 1) / bays
        c = band((z0 + z1) / 2)
        if q == 0:
            # From afar: one solid shaft with the bands.
            m.tube((0, 0, z0), (0, 0, z1), w(z0) * 0.62, "matte", c, sides=3, r2=w(z1) * 0.62, caps=False)
            continue
        for i in range(n):
            m.tube(C(i, z0), C(i, z1), r, "matte", c, sides=(3, 3, 6)[q], caps=False)
            out = C(i, z0) + C(i + 1, z0)
            out.z = 0
            a, b = (C(i, z0), C(i + 1, z1)) if (k + i) % 2 else (C(i + 1, z0), C(i, z1))
            if q == 2:
                m.tube(a, b, r * 0.5, "matte", c, sides=4, caps=False)
                m.tube(C(i, z0), C(i + 1, z0), r * 0.45, "matte", c, sides=4, caps=False)
            else:
                strip(m, a, b, 0.13, "matte", c, out=out)
                strip(m, C(i, z0), C(i + 1, z0), 0.1, "matte", c, out=out)
    # Panel aerials in two rings, and dishes.
    for z in (H - 1.2, H - 4.6) if q else (H - 1.2,):
        for i in range(3):
            a = i / 3 * math.tau + 0.5
            d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            if q:
                m.tube(d * 0.2 + Vector((0, 0, z)), d * 1.0 + Vector((0, 0, z)), 0.035, "metal", GALV, sides=3, caps=False)
            for t in (-0.38, 0.38) if q else (0,):
                p = d * 1.12 + s * t + Vector((0, 0, z))
                m.box(p, (0.16, 0.3 if q else 1.1, 2.0), "matte", 0xe4e6e4, turn=(0, 0.05, a), bevel=0.04 if q == 2 else 0)
                if q == 2:
                    m.tube(p - d * 0.14 - Vector((0, 0, 1.05)), p - d * 0.14 + Vector((0, 0, 1.05)), 0.03, "metal", GALV, sides=6)
            if q:
                e = (i + 1) / 3 * math.tau + 0.5
                m.tube(d * 1.0 - s * 0.6 + Vector((0, 0, z)), d * 1.0 + s * 0.6 + Vector((0, 0, z)), 0.03, "metal", GALV, sides=3, caps=False)
    for z, a, rr in ((27.0, 0.0, 0.85), (23.0, 2.2, 0.6), (20.5, 4.3, 0.45)) if q else ((27.0, 0.0, 0.85),):
        d = Vector((math.cos(a), math.sin(a), 0))
        k = (4, 7, 18)[q]
        base = w(z)
        prof = [(0, -0.12), (rr * 0.6, -0.08), (rr, 0.1), (rr, 0.32), (rr * 0.6, 0.38), (0, 0.4)] if q == 2 else [(rr * 0.5, -0.08), (rr, 0.1), (rr, 0.32), (0, 0.4)] if q else [(0, -0.1), (rr, 0.1), (0, 0.35)]
        m.lathe(prof, "matte", 0xe8e9e6, at=d * (base + 0.25) + Vector((0, 0, z)), turn=(0, math.pi / 2, a), sides=k)
        if q:
            m.tube(d * base * 0.6 + Vector((0, 0, z)), d * (base + 0.25) + Vector((0, 0, z)), 0.05, "metal", GALV, sides=5)
    m.tube((0, 0, H - 0.4), (0, 0, H + 2.4), 0.045 if q else 0.07, "matte", PALE, sides=(3, 4, 8)[q], caps=q > 0)
    m.lathe([(0.14, H + 2.4), (0.17, H + 2.55), (0.1, H + 2.75), (0, H + 2.78)] if q else [(0.17, H + 2.4), (0, H + 2.78)], "lamp", 0xff3a28, sides=(3, 6, 12)[q])
    if q:
        for i in range(3):
            p = C(i, H * 0.5) * 1.0
            if q == 2:
                m.lathe([(0.09, 0), (0.1, 0.12), (0, 0.2)], "lamp", 0xff3a28, at=(p.x * 1.1, p.y * 1.1, p.z), sides=8 if q == 2 else 4)
            slab(m, (W0 * math.cos(i / 3 * math.tau), W0 * math.sin(i / 3 * math.tau), 0.2), (0.7, 0.7, 0.4), "concrete", CONCRETE, q, 0.03)
        # Cable ladder, and the cabin it leads to.
        for y in (0.12, -0.12):
            m.tube((-W0 * 0.4, y, 2.4), (-W1 * 0.4, y, H - 1), 0.03, "matte", 0x33363a, sides=3, caps=False)
        m.tube((-0.5, 0, 2.45), (-1.9, 1.7, 2.45), 0.06, "metal", GALV, sides=4)
    slab(m, (-2.4, 1.9, 1.32), (1.9, 2.6, 2.35), "matte", 0xc9cdc4, q, 0.03)
    slab(m, (-2.4, 1.9, 2.55), (2.1, 2.8, 0.12), "matte", 0x8d9294, q, 0.02)
    if q:
        m.box((-2.4, 1.9, 0.08), (2.1, 2.8, 0.16), "concrete", CONCRETE)
        m.box((-1.43, 1.6, 1.2), (0.05, 0.9, 2.0), "matte", 0x5f7a6a)
        m.box((-1.38, 2.65, 1.7), (0.4, 0.75, 0.65), "matte", 0xe0e2de, bevel=0.02 if q == 2 else 0)
        m.tube((-1.18, 2.65, 1.7), (-1.16, 2.65, 1.7), 0.26, "matte", 0x3a3d40, sides=14 if q == 2 else 7)
    return m


finish("yard_mast", build, near=440, shadow=0.3, dust=0.3)
