"""Ironwork that lies flat in the road: a manhole cover, and a drain at the kerb (long along x)."""
from street_common import *

IRON = 0x514d48


def cover():
    m = Kit()
    n = 24
    ring = lambda r, z: [(r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z) for i in range(n)]
    steps = [(0.42, 0.002, 0x413f3c), (0.38, 0.016, 0x413f3c), (0.33, 0.016, 0x413f3c), (0.325, 0.008, 0x2a2927), (0.305, 0.008, 0x2a2927), (0.3, 0.016, IRON)]
    rs = [ring(r, z) for r, z, _ in steps]
    for a, b, s in zip(rs, rs[1:], steps[1:]):
        for i in range(n):
            j = (i + 1) % n
            m.face([a[i], a[j], b[j], b[i]], "metal", s[2])
    m.face(rs[-1], "metal", IRON)
    # A pattern of raised bars.
    for r in range(-2, 3):
        for q in range(-2, 3):
            if r * r + q * q < 7:
                t = 0.785 if (r + q) % 2 else -0.785
                m.box((r * 0.095, q * 0.095, 0.019), (0.085, 0.02, 0.008), "metal", shade(IRON, 1.25), turn=(0, 0, t))
    return m


def drain():
    m = Kit()
    m.box((0, 0, 0.004), (0.66, 0.42, 0.012), "metal", 0x413f3c)
    m.face([(-0.28, -0.16, 0.0115), (0.28, -0.16, 0.0115), (0.28, 0.16, 0.0115), (-0.28, 0.16, 0.0115)], "matte", 0x0d0d0e)
    n = 9
    for i in range(n):
        m.box((-0.28 + 0.56 * (i + 0.5) / n, 0, 0.012), (0.56 / n * 0.5, 0.33, 0.01), "metal", IRON)
    return m


# From further off both are flat: no more than a darker spot on the road.
def flat(m, pts, z, col, mat="metal"):
    return m.face([(x, y, z) for x, y in pts], mat, col)


def oblong(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


near = flat(flat(Kit(), poly(8, 0.42), 0.006, 0x3a3835), poly(8, 0.31), 0.014, shade(IRON, 0.95))
save("street", "street_manhole", close=cover(), near=near, far=flat(Kit(), poly(6, 0.41), 0.012, 0x474440))
near = flat(flat(Kit(), oblong(0, 0, 0.66, 0.42), 0.006, 0x413f3c), oblong(0, 0, 0.56, 0.32), 0.011, 0x0d0d0e, "matte")
for i in range(3):
    flat(near, oblong(-0.17 + i * 0.17, 0, 0.07, 0.33), 0.016, IRON)
save("street", "street_drain", close=drain(), near=near, far=flat(Kit(), oblong(0, 0, 0.66, 0.42), 0.012, 0x2c2a28))
