"""Eight-sided bandstand with a bell-shaped roof, 6.6 m across. Its steps face forward."""
from yard_common import *

R, FLOOR, EAVE = 2.95, 0.5, 3.35
STONE, PAINT, TILE = 0xc4b59c, 0xeeeae0, 0x8e4a35


def ring(r, z, i, n=8):
    a = (i + 0.5) / n * math.tau
    return Vector((r * math.cos(a), r * math.sin(a), z))


def build(q):
    m = Kit()
    n = 8
    # Base with a moulded edge, and the deck.
    prof = [(3.45, 0), (3.45, 0.14), (3.3, 0.2), (3.3, 0.4), (3.38, 0.44), (3.38, FLOOR)] if q == 2 else [(3.45, 0), (3.3, 0.18), (3.38, FLOOR)] if q else [(3.45, 0), (3.38, FLOOR)]
    part = Kit().lathe(prof, "concrete", STONE, sides=8)
    m.join(part, turn=(0, 0, math.tau / 16))
    m.face([ring(3.38, FLOOR, i) for i in range(n)], "matte", 0xa07c55)
    if q == 2:
        for k in range(-10, 11):
            y = k * 0.3
            half = min(3.12, 4.41 - abs(y)) - 0.05
            m.box((0, y, FLOOR + 0.003), (half * 2, 0.012, 0.004), "matte", 0x5c452f)
    for k in range(3 if q else 1):
        if q:
            slab(m, (3.12 + 0.3 * (3 - k) * 0.95, 0, FLOOR * (k + 0.5) / 3.6), (0.32, 2.0, FLOOR * (k + 1) / 3.6), "concrete", shade(STONE, 1.03), q, 0.015)
    # Posts, rails and the arches between them.
    pr = (0.07, 0.075, 0.07)[q]
    for i in range(n):
        p = ring(R, 0, i)
        if q == 2:
            m.lathe([(0.15, FLOOR), (0.15, FLOOR + 0.1), (0.1, FLOOR + 0.16), (pr, FLOOR + 0.3), (pr, 2.75), (0.1, 2.82), (0.11, 2.9), (pr, 2.95), (pr, EAVE)], "matte", PAINT, at=(p.x, p.y, 0), sides=8)
        else:
            m.tube((p.x, p.y, FLOOR), (p.x, p.y, EAVE), pr, "matte", PAINT, sides=5 if q else 3, caps=False)
        a, b = ring(R, 0, i), ring(R, 0, i + 1)
        up = lambda t, z: a.lerp(b, t) + Vector((0, 0, z))
        # Spandrels.
        if q:
            k = 8 if q == 2 else 4
            low = lambda t: EAVE - 0.12 - 0.62 * abs(t * 2 - 1) ** 2.2
            for j in range(k):
                t0, t1 = j / k, (j + 1) / k
                m.face([up(t0, low(t0)), up(t1, low(t1)), up(t1, EAVE), up(t0, EAVE)], "matte", PAINT, both=True)
        else:
            m.face([up(0, EAVE - 0.3), up(1, EAVE - 0.3), up(1, EAVE), up(0, EAVE)], "matte", PAINT)
        if i == 7 or not q:
            continue
        d = (b - a).normalized()
        turn = (0, 0, math.atan2(d.y, d.x))
        ln = (b - a).length - 0.14
        c = a.lerp(b, 0.5)
        slab(m, (c.x, c.y, FLOOR + 0.92), (ln, 0.07, 0.06), "matte", 0x7c5a3c, q, 0.012, turn=turn)
        slab(m, (c.x, c.y, FLOOR + 0.14), (ln, 0.05, 0.05), "matte", PAINT, q, 0.008, turn=turn)
        k = 10 if q == 2 else 4
        for j in range(k):
            t = (j + 0.5) / k
            u = a.lerp(b, 0.03 + 0.94 * t)
            if q == 2:
                m.tube((u.x, u.y, FLOOR + 0.14), (u.x, u.y, FLOOR + 0.92), 0.02, "matte", PAINT, sides=4, caps=False)
            else:
                m.tube((u.x, u.y, FLOOR + 0.14), (u.x, u.y, FLOOR + 0.92), 0.025, "matte", PAINT, sides=3, caps=False)
    # The roof: a bell, a small lantern and a cap.
    bell = [(3.62, EAVE), (3.1, EAVE + 0.32), (2.4, EAVE + 0.62), (1.7, EAVE + 0.92), (1.15, EAVE + 1.22), (0.75, EAVE + 1.52)] if q == 2 else [(3.62, EAVE), (2.6, EAVE + 0.55), (1.5, EAVE + 1.03), (0.75, EAVE + 1.52)] if q else [(3.62, EAVE), (1.7, EAVE + 0.95), (0.0, EAVE + 2.2)]
    for i in range(n):
        for (r0, z0), (r1, z1) in zip(bell, bell[1:]):
            k = shade(TILE, 0.93 + 0.1 * (i % 2))
            if q == 2:
                rows = max(1, round((r0 - r1) / 0.42))
                for j in range(rows):
                    u, v = j / rows, (j + 1) / rows
                    ra, rb, za, zb = r0 + (r1 - r0) * u, r0 + (r1 - r0) * v, z0 + (z1 - z0) * u, z0 + (z1 - z0) * v
                    # Each course of tiles steps out a little over the one below.
                    m.face([ring(ra + 0.03, za + 0.02, i), ring(ra + 0.03, za + 0.02, i + 1), ring(rb, zb, i + 1), ring(rb, zb, i)], "roof", shade(k, 0.94 + 0.12 * ((j * 3 + i) % 4) / 3))
                    m.face([ring(ra, za, i), ring(ra, za, i + 1), ring(ra + 0.03, za + 0.02, i + 1), ring(ra + 0.03, za + 0.02, i)], "roof", shade(k, 0.6))
            elif r1 == 0:
                m.face([ring(r0, z0, i), ring(r0, z0, i + 1), (0, 0, z1)], "roof", k)
            else:
                m.face([ring(r0, z0, i), ring(r0, z0, i + 1), ring(r1, z1, i + 1), ring(r1, z1, i)], "roof", k)
        if q:
            m.face([ring(3.62, EAVE - 0.1, i), ring(3.62, EAVE - 0.1, i + 1), ring(3.62, EAVE + 0.01, i + 1), ring(3.62, EAVE + 0.01, i)], "matte", PAINT)
            m.face([ring(3.62, EAVE - 0.1, i + 1), ring(3.62, EAVE - 0.1, i), (0, 0, EAVE - 0.05)], "matte", 0xb9a98c)
        if q == 2:
            path = [ring(r + 0.02, z + 0.03, i) for r, z in bell]
            m.sweep(path, 0.045, "roof", shade(TILE, 0.8), sides=6)
    if q:
        z = EAVE + 1.5
        s = turn_ = (0, 0, math.tau / 16)
        cap = Kit().lathe([(0.7, z), (0.7, z + 0.06), (0.5, z + 0.08), (0.5, z + 0.42), (0.62, z + 0.46)] if q == 2 else [(0.7, z), (0.5, z + 0.06), (0.5, z + 0.44)], "matte", PAINT, sides=8)
        cap.lathe([(0.78, z + 0.44), (0.45, z + 0.66), (0.15, z + 0.82), (0.05, z + 1.0), (0, z + 1.02)] if q == 2 else [(0.78, z + 0.44), (0.15, z + 0.84), (0, z + 1.0)], "roof", TILE, sides=8)
        m.join(cap, turn=s)
        m.lathe([(0.02, z + 1.0), (0.07, z + 1.1), (0.02, z + 1.2), (0.0, z + 1.5)], "metal", 0xc9a24e, sides=10 if q == 2 else 4)
    return m


finish("yard_bandstand", build, near=390, far=40, shadow=0.55, dust=0.3)
