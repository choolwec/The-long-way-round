"""An abstract bronze on a stone plinth: two leaves that rise and turn about a ball."""
from yard_common import *

BRONZE, GREEN, STONE = 0x8a6538, 0x5f8a74, 0xa9a297


def leaf(q, turn):
    """One leaf: a curved blade that widens, twists and narrows to a point."""
    n, k = ((3, 4), (9, 6), (26, 12))[q]
    rings = []
    for i in range(n + 1):
        t = i / n
        z = 1.35 + 2.95 * t
        wide = 0.10 * (1 - t) + 0.02 + 0.62 * math.sin(math.pi * min(1, t * 0.92 + 0.08)) ** 0.8 * (1 - 0.25 * t)
        thick = 0.13 * (1 - t) ** 0.7 + 0.02
        a = turn + 1.9 * t
        r = 0.16 + 0.55 * math.sin(math.pi * (t * 0.97 + 0.03)) ** 1.2
        cx, cy = r * math.cos(a), r * math.sin(a)
        ring = []
        for j in range(k):
            b = j / k * math.tau
            u, v = wide * math.cos(b), thick * math.sin(b) + 0.28 * (math.cos(b) ** 2 - 0.5) * -wide
            ring.append((cx + v * math.cos(a) - u * math.sin(a), cy + v * math.sin(a) + u * math.cos(a), z))
        rings.append(ring)
    return Kit().loft(rings, "matte", BRONZE)


def build(q):
    m = Kit()
    for a, h0, h1 in ((1.5, 0.0, 0.16), (1.22, 0.16, 0.32)) if q else ((1.5, 0.0, 0.3),):
        slab(m, (0, 0, (h0 + h1) / 2), (a * 2, a * 2, h1 - h0), "concrete", STONE, q, 0.03)
    slab(m, (0, 0, 0.8), (1.7, 1.7, 1.0), "concrete", shade(STONE, 0.95), q, 0.03, top=(0.9, 0.9))
    if q:
        slab(m, (0, 0, 1.33), (1.78, 1.78, 0.13), "concrete", STONE, q, 0.04)
        for s, (dx, dy) in enumerate(((1, 0),)):
            m.box((0.803, 0, 0.86), (0.03, 0.75, 0.34), "metal", 0x7a6238, turn=(0, -0.085, 0), bevel=0.01 if q == 2 else 0)
    m.join(leaf(q, 0.3)).join(leaf(q, 0.3 + math.pi))
    n = (5, 10, 24)[q]
    if q:
        m.lathe([(0.32 * math.sin(math.pi * i / (n // 2)), 2.75 - 0.32 * math.cos(math.pi * i / (n // 2))) for i in range(n // 2 + 1)], "metal", 0xc9a24e, sides=n)
    else:
        m.lathe([(0, 2.43), (0.32, 2.75), (0, 3.07)], "metal", 0xc9a24e, sides=5)
    m.lathe([(0.34, 1.38), (0.2, 1.5), (0.0, 1.5)], "metal", BRONZE, sides=n)
    return m


def patina(p, n, c, k):
    if k == "matte":
        t = 0.3 + 0.9 * bump(p, 0.6, 3) + 0.3 * n.z
        return mix(c, GREEN, min(0.85, t))
    if k == "concrete":
        return mix(c, 0x5d5a50, 0.35 * max(0, bump((p.x * 3, p.y * 3, p.z * 0.6), 0.9)))
    return c


kits = [worn(build(q).paint(patina).occlude(0.55, rays=48), foot=0.35, dust=0.35) for q in (2, 1, 0)]
lean(kits[1], 280), lean(kits[2], 90)
save("street", "yard_statue", close=kits[0], near=kits[1], far=kits[2], smooth=50)
