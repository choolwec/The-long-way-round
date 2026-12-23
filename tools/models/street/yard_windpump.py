"""Farm windpump, 9.5 m high: a lattice tower, a wheel of blades and a tail, beside its water tank."""
from yard_common import *

H, R = 8.2, 1.35


def simple():
    m = Kit()
    for x, y in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        strip(m, (x, y, 0), (x * 0.12, y * 0.12, H), 0.11, "metal", GALV, out=(x, -y, 0))
    z = H + 0.22
    m.face([(0.5, R * math.cos(i / 7 * math.tau), z + R * math.sin(i / 7 * math.tau)) for i in range(7)], "metal", 0xb4b8b9, both=True)
    m.face([(-0.2, 0, z), (-2.6, 0, z - 0.4), (-2.6, 0, z + 0.7)], "body", 0xffffff, both=True)
    m.lathe([(1.0, 0), (1.0, 1.0)], "concrete", 0xb0a898, at=(0, 2.3, 0), sides=5)
    m.lathe([(1.0, 1.0), (0, 1.0)], "glass", 0x35606a, at=(0, 2.3, 0), sides=5)
    m.face([(1.2, 1.5, 0.4), (1.8, 1.5, 0.4), (1.8, 3.1, 0.4), (1.2, 3.1, 0.4)], "concrete", 0xa89f8e)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    r = (0.05, 0.045, 0.035)[q]
    s = (3, 3, 5)[q]
    w = lambda z: 1.0 * (1 - z / H) + 0.12 * z / H
    C = lambda i, z: (w(z) * (1, 1, -1, -1)[i % 4], w(z) * (1, -1, -1, 1)[i % 4], z)
    levels = [0, 1.9, 3.6, 5.1, 6.4, 7.5] if q else [0]
    for i in range(4):
        m.tube(C(i, 0), C(i, H), r, "metal", GALV, sides=s, caps=False)
        for a, b in zip(levels, levels[1:]):
            strip(m, C(i, b), C(i + 1, b), r * 1.6, "metal", GALV, out=(0, 0, 1) if q == 2 else Vector(C(i, b)) + Vector(C(i + 1, b)))
            out = Vector(C(i, b)) + Vector(C(i + 1, b))
            strip(m, C(i, a), C(i + 1, b), r * 1.1, "metal", GALV, out=out)
            if q:
                strip(m, C(i + 1, a), C(i, b), r * 1.1, "metal", GALV, out=out)
    if q:
        m.tube((0, 0, 0.2), (0, 0, H + 0.2), 0.02 if q == 2 else 0.03, "metal", STEEL, sides=3, caps=False)
        m.box((0, 0, 6.9), (0.95, 0.95, 0.05), "matte", 0x7d6142)
    m.box((0.05, 0, H + 0.2), (0.62, 0.24, 0.3), "matte", 0x5a5d60, bevel=0.04 if q == 2 else 0)
    # The wheel faces forward.
    hub = Vector((0.5, 0, H + 0.22))
    n = (6, 12, 18)[q]
    rot = 0.11
    for i in range(n):
        a = i / n * math.tau + rot
        d, t = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
        half0, half1 = 0.07 * 18 / n, 0.20 * 18 / n * (0.92 if q else 0.8)
        tilt = Vector((0.11, 0, 0))
        p0, p1 = hub + d * 0.42, hub + d * R
        ps = [p0 - t * half0 - tilt * 0.4, p1 - t * half1 - tilt, p1 + t * half1 + tilt, p0 + t * half0 + tilt * 0.4]
        m.face(ps, "metal", shade(0xc4c8c9, 0.92 + 0.12 * (i % 3) / 2), both=True)
        if q == 2:
            m.tube(hub, p1, 0.012, "metal", STEEL, sides=3, caps=False)
    if q:
        k = 24 if q == 2 else 12
        for rr in (0.62, 1.12):
            for i in range(k):
                a, b = i / k * math.tau, (i + 1) / k * math.tau
                o = Vector((-0.06, 0, 0))
                strip(m, hub + o + Vector((0, math.cos(a), math.sin(a))) * rr, hub + o + Vector((0, math.cos(b), math.sin(b))) * rr, 0.035, "metal", STEEL, out=(1, 0, 0))
        m.tube(hub - Vector((0.1, 0, 0)), hub + Vector((0.1, 0, 0)), 0.1, "matte", 0x5a5d60, sides=10 if q == 2 else 5)
    # Tail: a boom and a painted vane.
    m.tube((-0.2, 0, H + 0.25), (-2.0, 0, H + 0.35), 0.035, "metal", GALV, sides=s, caps=False)
    vane = [(-1.45, H + 0.2), (-2.5, H - 0.1), (-2.65, H + 0.4), (-2.5, H + 0.9), (-1.45, H + 0.52)]
    for y, o in ((0.012, 1), (-0.012, -1)):
        ps = [(x, y, z) for x, z in vane]
        m.face(ps[::-1] if o > 0 else ps, "body", 0xffffff)
        part = Kit().face(ps[::-1] if o > 0 else ps, "body", 0xffffff)
    # Tank and trough at the foot.
    k = (6, 14, 28)[q]
    m.lathe([(1.0, 0), (1.0, 1.05), (0.94, 1.05), (0.94, 0.85)] if q else [(1.0, 0), (1.0, 1.05), (0.9, 0.95)], "concrete", 0xb0a898, at=(0, 2.3, 0), sides=k)
    m.lathe([(0.96, 0.88), (0, 0.88)], "glass", 0x35606a, at=(0, 2.3, 0), sides=k)
    if not q:
        m.box((1.5, 2.3, 0.22), (0.6, 1.7, 0.44), "concrete", 0xa89f8e)
    if q:
        m.tube((0, 0, 1.2), (0, 1.5, 1.2), 0.035, "metal", GALV, sides=6 if q == 2 else 3)
        m.box((1.5, 2.3, 0.22), (0.6, 1.7, 0.44), "concrete", 0xa89f8e, bevel=0.03 if q == 2 else 0)
        m.box((1.5, 2.3, 0.446), (0.42, 1.5, 0.01), "glass", 0x35606a)
        disc(m, (1.6, 2.2, 0.012), 0.9, 1.6, "dirt", 0x7a5f3e, 16, 0.3)
    return m


finish("yard_windpump", build, near=300, shadow=0.35, dust=0.3, rust=0.3)
