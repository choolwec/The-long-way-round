"""One bay of a plastered boundary wall: a pier, a plinth and a rounded coping. 4.2 m along y, to be repeated and stretched a little.
The plaster takes the colour of the house."""
from home_parts import *

L, T, H = 4.2, 0.21, 1.34


def near():
    m = Kit()
    h, t = L / 2, T / 2 + 0.02
    for s in (1, -1):
        for a, b, mat, c in ((-0.7, 0.2, "concrete", 0x8d7c69), (0.2, H, "body", 0xe9e9e9)):
            q = [(s * t, -h, a), (s * t, h, a), (s * t, h, b), (s * t, -h, b)]
            m.face(q if s > 0 else q[::-1], mat, c)
    e = T / 2 + 0.07
    slab(m, (-e, -h, H), (e, h, H + 0.1), "concrete", CONCRETE, "ulr")
    p = 0.19
    slab(m, (-p, -h - p, -0.7), (p, -h + p, H + 0.16), "body", 0xf6f6f6, "ut")
    slab(m, (-p - 0.05, -h - p - 0.05, H + 0.16), (p + 0.05, -h + p + 0.05, H + 0.27), "concrete", CONCRETE, "u")
    return weather(m.occlude(0.3, 0.6), 0.6, 0.6, 0.06)


def wall(lod):
    m = Kit()
    h = L / 2
    b = 0.012 if lod == 0 else 0
    if lod == 0:
        # Cut into squares so that dirt and patches show.
        for s in (1, -1):
            for i in range(14):
                for j in range(5):
                    y0, y1, z0, z1 = -h + i * L / 14, -h + (i + 1) * L / 14, 0.2 + (H - 0.2) * j / 5, 0.2 + (H - 0.2) * (j + 1) / 5
                    q = [(s * T / 2, y0, z0), (s * T / 2, y1, z0), (s * T / 2, y1, z1), (s * T / 2, y0, z1)]
                    m.face(q if s > 0 else q[::-1], "body", 0xf2f2f2)
    else:
        slab(m, (-T / 2, -h, 0.2), (T / 2, h, H), "body", 0xf2f2f2, "utlr")
    bar(m, (-T / 2 - 0.03, -h, -0.7), (T / 2 + 0.03, h, 0.2), "concrete", 0x9c8d7a, 0, "ulr")
    # Coping with two slopes.
    e = T / 2 + 0.06
    ring = lambda y: [(-e, y, H), (e, y, H), (e, y, H + 0.05), (0.03, y, H + 0.11), (-0.03, y, H + 0.11), (-e, y, H + 0.05)]
    n = 4 if lod == 0 else 1
    for i in range(n):
        gap = 0.006 if lod == 0 else 0
        m.loft([ring(-h + L * i / n + gap), ring(-h + L * (i + 1) / n - gap)][::-1], "concrete", shade(CONCRETE, 1.0 + 0.04 * (i - 1)), caps=lod == 0)
    # The pier at one end.
    p = 0.19
    bar(m, (-p, -h - p, -0.7), (p, -h + p, H + 0.16), "body", 0xffffff, b, "u")
    m.box((0, -h, H + 0.2), (p * 2 + 0.12, p * 2 + 0.12, 0.09), "concrete", CONCRETE, bevel=b, steps=1)
    m.box((0, -h, H + 0.285), (p * 2 + 0.08, p * 2 + 0.08, 0.09), "concrete", CONCRETE, top=(0.3, 0.3))
    m.occlude(0.5 if lod == 0 else 0.3, 0.6)

    def fn(q, nn, c, k):
        # Rain has washed dirt down from the coping.
        t = max(0, n3((q.x, q.y * 2.4, 0), 1.3) - 0.42) * max(0, (q.z - 0.3) / H) * 0.9
        return mix(c, 0x8b7d68, t)
    return weather(m.paint(fn), 0.6, 0.6, 0.06)


far = Kit()
slab(far, (-T / 2, -L / 2, -0.7), (T / 2, L / 2, H + 0.08), "body", 0xe8e8e8, "ulr")
slab(far, (-0.19, -L / 2 - 0.19, -0.7), (0.19, -L / 2 + 0.19, H + 0.3), "body", 0xdcdcdc, "u")
save("buildings", "home_wall", close=wall(0), near=near(), far=far)
