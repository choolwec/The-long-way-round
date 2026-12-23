"""One bay of a sprinkler boom, 10 m long along y and 3.4 m high: a pipe on a truss, a wheeled tower and hoses with drops of water."""
from yard_common import *

L, Z = 10.0, 3.0


def build(q):
    m = Kit()
    n = (3, 4, 10)[q]
    k = 5
    # The pipe arches a little between towers, held by a truss below.
    P = lambda t: Vector((0, (t - 0.5) * L, Z + 0.35 * math.sin(math.pi * t)))
    B = lambda t, s: Vector((s * 0.42, (t - 0.5) * L, Z - 0.55 * math.sin(math.pi * t)))
    steps = 1 if q == 0 else k
    for i in range(max(2, steps)):
        a, b = i / max(2, steps), (i + 1) / max(2, steps)
        m.tube(P(a), P(b), 0.1 if q else 0.13, "metal", 0xc4c8ca, sides=n, caps=False)
        if not q:
            continue
        for s in (1, -1):
            m.tube(B(a, s), B(b, s), 0.025 if q == 2 else 0.035, "metal", GALV, sides=4 if q == 2 else 3, caps=False)
            if i:
                m.tube(P(a), B(a, s), 0.03, "metal", GALV, sides=4 if q == 2 else 3, caps=False)
                if q == 2:
                    m.tube(P(a), B(b, s) if i < k - 1 else P(b), 0.018, "metal", GALV, sides=3, caps=False)
        if i:
            m.tube(B(a, 1), B(a, -1), 0.025, "metal", GALV, sides=3, caps=False)
    # The tower at the end of the bay.
    y = L / 2
    for s in (1, -1):
        m.tube((s * 1.7, y, 0.6), (0, y, Z), 0.06, "metal", 0xb4b8ba, sides=n if q else 3, caps=False)
        if q:
            wheel = Kit().lathe([(0.35, -0.14), (0.52, -0.15), (0.6, -0.07), (0.6, 0.07), (0.52, 0.15), (0.35, 0.14)] if q == 2 else [(0.6, -0.13), (0.6, 0.13)], "matte", 0x2b2b2d, sides=20 if q == 2 else 7)
            for t in (1, -1):
                wheel.tube((0, 0, t * 0.1), (0, 0, t * 0.13), 0.6 if q == 1 else 0.36, "matte", 0x2f6a4a if q == 2 else 0x2c3a30, sides=20 if q == 2 else 7)
            m.join(wheel, at=(s * 1.7, y, 0.6), turn=(math.pi / 2, 0, 0))
        else:
            strip(m, (s * 1.7, y, 0), (s * 1.7, y, 1.1), 1.05, "matte", 0x2b2b2d, out=(0, 1, 0))
    m.tube((1.7, y, 0.6), (-1.7, y, 0.6), 0.07, "metal", 0xb4b8ba, sides=n if q else 3, caps=False)
    # Hoses and a fan of drops below each.
    if q:
        for i in range(5):
            t = (i + 0.5) / 5
            p = P(t)
            e = Vector((0, p.y, 1.75))
            m.tube(p, e, 0.018 if q == 2 else 0.025, "matte", 0x2a2b2d, sides=3, caps=False)
            m.lathe([(0.0, 1.66), (0.07, 1.72), (0.03, 1.8)], "matte", 0x2c6fb0, at=(0, p.y, 0), sides=6 if q == 2 else 3)
            d = 14 if q == 2 else 0
            for j in range(d):
                a = j / d * math.tau + i
                r = 0.75 + 0.25 * bump((i, j, 0), 0.7)
                mid = e + Vector((0.5 * r * math.cos(a), 0.5 * r * math.sin(a), -0.12))
                low = e + Vector((r * math.cos(a), r * math.sin(a), -0.85))
                s = Vector((-math.sin(a), math.cos(a), 0)) * 0.012
                m.face([e, mid - s, mid + s], "glass", 0xd8e8ec, both=True)
                m.face([mid - s, low, mid + s], "glass", 0xd8e8ec, both=True)
    return m


finish("yard_pivot", build, near=250, far=36, shadow=0.3, dust=0.3)
