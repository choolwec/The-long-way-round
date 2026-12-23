"""Ironwork that lies flat in the road: a manhole cover, and a drain at the kerb (long along x)."""
from street_common import *

IRON = 0x514d48


def cover(close):
    m = Kit()
    n = 24 if close else 10
    ring = lambda r, z: [(r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z) for i in range(n)]
    steps = [(0.42, 0.002, 0x413f3c), (0.38, 0.016, 0x413f3c), (0.33, 0.016, 0x413f3c), (0.325, 0.008, 0x2a2927), (0.305, 0.008, 0x2a2927), (0.3, 0.016, IRON)]
    if not close:
        steps = [(0.42, 0.004, 0x413f3c), (0.33, 0.014, 0x3a3835), (0.3, 0.016, IRON)]
    rs = [ring(r, z) for r, z, _ in steps]
    for a, b, s in zip(rs, rs[1:], steps[1:]):
        for i in range(n):
            j = (i + 1) % n
            m.face([a[i], a[j], b[j], b[i]], "metal", s[2])
    m.face(rs[-1], "metal", IRON)
    if close:
        # A pattern of raised bars.
        for r in range(-2, 3):
            for q in range(-2, 3):
                if r * r + q * q < 7:
                    t = 0.785 if (r + q) % 2 else -0.785
                    m.box((r * 0.095, q * 0.095, 0.019), (0.085, 0.02, 0.008), "metal", shade(IRON, 1.25), turn=(0, 0, t))
    return m


def drain(close):
    m = Kit()
    m.box((0, 0, 0.004), (0.66, 0.42, 0.012), "metal", 0x413f3c)
    m.face([(-0.28, -0.16, 0.0115), (0.28, -0.16, 0.0115), (0.28, 0.16, 0.0115), (-0.28, 0.16, 0.0115)], "matte", 0x0d0d0e)
    n = 9 if close else 4
    for i in range(n):
        m.box((-0.28 + 0.56 * (i + 0.5) / n, 0, 0.012), (0.56 / n * 0.5, 0.33, 0.01), "metal", IRON)
    return m


save("street", "street_manhole", close=cover(True), near=cover(False), far=Kit().lathe([(0.4, 0.004), (0.36, 0.014), (0, 0.014)], "metal", 0x55514c, sides=6))
save("street", "street_drain", close=drain(True), near=drain(False), far=Kit().box((0, 0, 0.004), (0.66, 0.42, 0.012), "metal", 0x35332f))
