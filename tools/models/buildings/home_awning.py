"""Striped cloth awning over one shop front, 4.4 m along y, on folding arms. The wall is at x = 0 and the ground at z = 0.
The coloured stripes take the colour of the sign."""
from home_parts import *

L, D, HIGH, LOW, DROP = 4.4, 1.55, 3.02, 2.5, 0.24


def awning():
    m = Kit()
    n = 11
    h = L / 2
    steps = 6

    def at(t):
        # The cloth sags between its bars.
        return D * t, HIGH + (LOW - HIGH) * t - 0.045 * math.sin(math.pi * t)
    for i in range(n):
        y0, y1 = -h + L * i / n, -h + L * (i + 1) / n
        mat, c = ("body", 0xf4f4f4) if i % 2 == 0 else ("matte", 0xe8e0cc)
        for j in range(steps):
            (x0, z0), (x1, z1) = at(j / steps), at((j + 1) / steps)
            m.face([(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], mat, c)
            m.face([(x0, y1, z0 - 0.01), (x1, y1, z1 - 0.01), (x1, y0, z1 - 0.01), (x0, y0, z0 - 0.01)], mat, shade(c, 0.62))
        # A scalloped edge hanging in front.
        k = 6
        x = D + 0.005
        if k:
            pts = [(x, y0, LOW), (x, y0, LOW - DROP * 0.62)] + [(x, y0 + (y1 - y0) * q / k, LOW - DROP * (0.62 + 0.38 * math.sin(math.pi * q / k))) for q in range(1, k)] + [(x, y1, LOW - DROP * 0.62), (x, y1, LOW)]
        else:
            pts = [(x, y0, LOW), (x, y0, LOW - DROP * 0.75), (x, (y0 + y1) / 2, LOW - DROP), (x, y1, LOW - DROP * 0.75), (x, y1, LOW)]
        m.face(pts, mat, shade(c, 0.93), both=True)
    # Ends.
    for s in (1, -1):
        m.tube((0.04, s * (h - 0.05), LOW - 0.35), (D - 0.03, s * (h - 0.05), LOW - 0.02), 0.018, "metal", STEEL, sides=8)
        m.lathe([(0.04, -0.03), (0.04, 0.03)], "metal", STEEL, at=(0.05, s * (h - 0.05), LOW - 0.35), turn=(1.57, 0, 0), sides=8)
    m.tube((D - 0.02, -h, LOW), (D - 0.02, h, LOW), 0.02, "metal", STEEL, sides=8)
    m.box((0.05, 0, HIGH + 0.05), (0.14, L + 0.04, 0.15), "metal", 0xb9bdbf, bevel=0.03, steps=2)
    m.occlude(0.35, 0.8, ground=False)
    # Dust settles on the cloth.
    return m.paint(lambda p, nn, c, k: mix(c, 0xb09a80, 0.3 * n3(p, 2.2) * (nn.z > 0.3)) if k in ("body", "matte") else c)


def plain(stripes, edge, wide):
    """The cloth, with its white stripes laid over it."""
    m = Kit()
    h, x = L / 2, D + 0.01
    q = [(0, -h, HIGH), (D, -h, LOW), (D, h, LOW), (0, h, HIGH)]
    m.face(q, "body", 0xeeeeee)
    m.face([(a, b, c - 0.01) for a, b, c in q[::-1]], "body", 0x8c867c)
    plate(m, D, -h, h, LOW - DROP * 0.85, LOW, "body", 0xe0e0e0)
    for i in range(stripes):
        y = -h + L * (i + 0.5) / stripes
        a, b = y - wide / 2, y + wide / 2
        m.face([(0, a, HIGH + 0.02), (x, a, LOW + 0.02), (x, b, LOW + 0.02), (0, b, HIGH + 0.02)], "matte", 0xe0d8c4)
        if edge:
            plate(m, x, a, b, LOW - DROP, LOW + 0.02, "matte", 0xdad2be)
    if edge:
        slab(m, (0, -h, HIGH - 0.02), (0.12, h, HIGH + 0.12), "metal", 0xb9bdbf, "bulr")
    return m


save("buildings", "home_awning", close=awning(), near=plain(5, True, 0.42), far=plain(3, False, 0.72))
