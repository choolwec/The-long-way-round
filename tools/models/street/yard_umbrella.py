"""Large parasol of eight panels with a hanging edge. The cloth takes the colour given by the game."""
from yard_common import *

R, EDGE, PEAK = 1.55, 2.12, 2.78


def build(q):
    m = Kit()
    n = 8
    P = lambda r, i, z: (r * math.cos((i + 0.5) / n * math.tau), r * math.sin((i + 0.5) / n * math.tau), z)

    def cloth(r, i, dz=0.0):
        """Height of the cloth: it sags a little between the ribs."""
        t = r / R
        return PEAK - (PEAK - EDGE) * (t ** 1.15) + dz

    steps = {2: [0.12, 0.45, 0.8, 1.15, R], 1: [0.0, R], 0: [0.0, R]}[q]
    for i in range(n):
        k = 0xffffff if i % 2 else 0xd2d2d2
        for a, b in zip(steps, steps[1:]):
            if q == 2:
                # Each panel is split along its middle, which hangs lower.
                for h0, h1 in ((0, 0.5), (0.5, 1)):
                    def at(r, h):
                        p, s = Vector(P(r, i, cloth(r, i))), Vector(P(r, i + 1, cloth(r, i)))
                        return p.lerp(s, h) + Vector((0, 0, -0.05 * (r / R) * (1 if h == 0.5 else 0)))
                    pts = [at(a, h0), at(b, h0), at(b, h1), at(a, h1)]
                    m.face(pts, "body", k)
                    m.face([p - Vector((0, 0, 0.008)) for p in pts[::-1]], "body", shade(k, 0.75))
            else:
                p = [P(a, i, cloth(a, i)), P(b, i, cloth(b, i)), P(b, i + 1, cloth(b, i)), P(a, i + 1, cloth(a, i))]
                p = p[1:3] + [(0, 0, PEAK)] if a == 0 else p
                m.face(p, "body", k, both=q == 1)
        # The hanging edge.
        e0, e1 = Vector(P(R, i, EDGE)), Vector(P(R, i + 1, EDGE))
        if q == 2:
            for j in range(4):
                a, b = e0.lerp(e1, j / 4), e0.lerp(e1, (j + 1) / 4)
                sag = lambda t: Vector((0, 0, -0.05 * (1 - abs(t * 2 - 1))))
                a, b = a + sag(j / 4), b + sag((j + 1) / 4)
                mid = a.lerp(b, 0.5)
                d = Vector((0, 0, 0.13))
                m.face([a - d, mid - d * 1.35, b - d, b, a], "body", 0xf4f4f4 if (i + j) % 2 else 0xd8d8d8, both=True)
        elif q:
            d = Vector((0, 0, 0.16))
            m.face([e0 - d, e1 - d, e1, e0], "body", 0xd8d8d8, both=True)
    s = (3, 4, 12)[q]
    m.tube((0, 0, 0), (0, 0, PEAK), 0.03 if q else 0.045, "matte", 0xc9b48c, sides=s, caps=False)
    if q:
        m.lathe([(0.3, 0), (0.3, 0.05), (0.26, 0.08), (0.05, 0.09), (0.045, 0.32), (0.0, 0.32)] if q == 2 else [(0.3, 0), (0.29, 0.07), (0.05, 0.1), (0.05, 0.3)], "concrete", 0x9b968c, sides=(0, 6, 20)[q])
        m.lathe([(0.06, PEAK - 0.02), (0.05, PEAK + 0.05), (0, PEAK + 0.09)], "matte", 0xe9e2d0, sides=s)
    if q == 2:
        m.lathe([(0.1, 2.62), (0.13, 2.68), (0.13, PEAK - 0.02), (0.02, PEAK + 0.02)], "body", 0xffffff, sides=8)
        for i in range(n):
            a, b = Vector(P(0.06, i, PEAK - 0.07)), Vector(P(R - 0.03, i, EDGE - 0.015))
            m.tube(a, b, 0.009, "matte", 0xb59d72, sides=4, caps=False)
            m.tube((0, 0, 2.1), a.lerp(b, 0.5) - Vector((0, 0, 0.01)), 0.007, "matte", 0xb59d72, sides=4, caps=False)
        m.tube((0, 0, 2.05), (0, 0, 2.15), 0.05, "matte", 0xb59d72, sides=10)
    return m


finish("yard_umbrella", build, near=70, far=14, shadow=0.45, foot=0.12, dust=0.3, patch=0.04)
