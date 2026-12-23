"""Park fountain, 6 m across: a stone basin, two bowls and falling water."""
from yard_common import *

STONE, WATER, FOAM = 0xc6bca8, 0x3d8799, 0xd3e6ea


def fall(m, r0, z0, r1, z1, n, wide, q, seed):
    """Tongues of water from a lip down to the bowl below."""
    k = (2, 2, 6)[q]
    for i in range(n):
        a = (i + 0.5) / n * math.tau
        rows = []
        for j in range(k + 1):
            t = j / k
            r = r0 + (r1 - r0) * t
            z = z0 + 0.05 * math.sin(t * 3.1) * (1 if j < k else 0) - (z0 - z1) * t * t
            h = wide * (1 - 0.35 * t) / r / 2
            rows.append([(r * math.cos(a - h), r * math.sin(a - h), z), (r * math.cos(a + h), r * math.sin(a + h), z)])
        for u, v in zip(rows, rows[1:]):
            m.face([u[0], v[0], v[1], u[1]], "glass", FOAM, both=q == 2)


def build(q):
    m = Kit()
    n = (9, 16, 56)[q]
    if q == 2:
        rim = [(3.05, 0), (3.05, 0.1), (2.93, 0.14), (2.9, 0.42), (2.95, 0.46), (3.0, 0.5), (3.0, 0.57), (2.95, 0.62), (2.6, 0.62), (2.56, 0.58), (2.56, 0.3)]
    elif q:
        rim = [(3.05, 0), (2.92, 0.13), (2.9, 0.44), (3.0, 0.5), (3.0, 0.62), (2.57, 0.62), (2.56, 0.4)]
    else:
        rim = [(3.05, 0), (3.0, 0.62), (2.57, 0.62), (2.57, 0.44)]
    m.lathe(rim, "concrete", STONE, sides=n)
    m.lathe([(2.58, 0.44), (1.2, 0.455), (0, 0.45)] if q == 2 else [(2.58, 0.44), (0, 0.44)], "glass", WATER, sides=n)
    if q == 2:
        # Coping stones: narrow joints cut across the rim.
        for i in range(28):
            a = i / 28 * math.tau
            m.box((2.78 * math.cos(a), 2.78 * math.sin(a), 0.6205), (0.42, 0.012, 0.004), "concrete", 0x857c6c, turn=(0, 0, a))
    s = (6, 8, 24)[q]
    if q:
        m.lathe([(0.75, 0.3), (0.75, 0.6), (0.62, 0.66), (0.42, 0.72), (0.3, 0.85), (0.27, 1.05), (0.34, 1.2), (0.5, 1.28)] if q == 2 else [(0.72, 0.3), (0.7, 0.62), (0.34, 0.74), (0.27, 1.02), (0.5, 1.28)], "concrete", STONE, sides=s)
        m.lathe([(0.45, 1.24), (0.85, 1.3), (1.16, 1.46), (1.24, 1.58), (1.24, 1.64), (1.14, 1.64), (1.1, 1.58)] if q == 2 else [(0.45, 1.24), (0.9, 1.32), (1.24, 1.58), (1.22, 1.64), (1.1, 1.6)], "concrete", STONE, sides=s)
        m.lathe([(0.22, 1.5), (0.2, 1.8), (0.15, 1.95), (0.15, 2.1), (0.24, 2.2)] if q == 2 else [(0.2, 1.5), (0.15, 2.0), (0.24, 2.2)], "concrete", STONE, sides=max(6, s // 2))
        m.lathe([(0.2, 2.17), (0.42, 2.22), (0.6, 2.34), (0.62, 2.42), (0.55, 2.42), (0.52, 2.37)] if q == 2 else [(0.2, 2.17), (0.45, 2.23), (0.62, 2.4), (0.52, 2.38)], "concrete", STONE, sides=s)
    else:
        m.lathe([(0.4, 0.4), (1.24, 1.62)], "concrete", STONE, sides=s)
        m.lathe([(0.2, 1.62), (0.62, 2.42)], "concrete", STONE, sides=5)
        m.lathe([(0.12, 2.4), (0, 2.72)], "concrete", STONE, sides=3)
    m.lathe([(1.12, 1.6), (0, 1.61)], "glass", WATER, sides=s)
    m.lathe([(0.55 if q else 0.6, 2.39), (0, 2.4)], "glass", WATER, sides=s if q else 5)
    if q:
        m.lathe([(0.1, 2.35), (0.08, 2.5), (0.13, 2.6), (0.05, 2.7), (0, 2.72)] if q == 2 else [(0.11, 2.35), (0.11, 2.62), (0, 2.72)], "concrete", STONE, sides=max(5, s // 2))
        fall(m, 0.62, 2.42, 0.9, 1.62, 6, 0.2, q, 1)
        fall(m, 1.24, 1.64, 1.75, 0.46, 10, 0.3, q, 2)
        # Rings where the water lands, and a low jet round the rim.
        for i in range(10):
            a = (i + 0.5) / 10 * math.tau
            disc(m, (1.78 * math.cos(a), 1.78 * math.sin(a), 0.47), 0.24, 0.24, "glass", 0xa9cdd4, 6 if q == 1 else 12, 0.3, i)
        for i in range(8):
            a = i / 8 * math.tau
            ps = [((2.42 - 1.0 * t) * math.cos(a), (2.42 - 1.0 * t) * math.sin(a), 0.46 + 3.0 * t * (1 - t)) for t in ([0, 0.2, 0.4, 0.6, 0.8, 1] if q == 2 else [0, 0.35, 0.7, 1])]
            if q == 2:
                m.sweep(ps, [0.012, 0.016, 0.02, 0.024, 0.028, 0.034], "glass", FOAM, sides=5)
            else:
                for u, v in zip(ps, ps[1:]):
                    rod(m, u, v, 0.024, "glass", FOAM, 0, caps=False)
    return m


def tone(p, n, c, k):
    """Green water marks under the lips and on the inside of the stone."""
    if k != "concrete":
        return c
    r = math.hypot(p.x, p.y)
    wet = max(0, 1 - abs(p.z - 0.44) / 0.25) * (r < 2.6) + max(0.0, -n.z) * 0.7 * (r < 1.5)
    return mix(c, 0x6f7a5c, 0.45 * min(1.0, wet) + 0.12 * max(0, bump(p, 0.8)))


if __name__ == "__main__":
    kits = [worn(build(q).occlude(0.55, rays=48).paint(tone), foot=0.35, dust=0.35) for q in (2, 1, 0)]
    lean(kits[1], 520), lean(kits[2], 106)
    save("street", "yard_fountain", close=kits[0], near=kits[1], far=kits[2])
