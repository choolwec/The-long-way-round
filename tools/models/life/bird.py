"""An egret on spread wings, seen mostly from above. White, with a yellow bill, its neck drawn in and its legs trailing."""
from flesh import *

WHITE, CREAM, QUILL, BILL, LEG = 0xf6f4ee, 0xe9dcc0, 0xd7d6d2, 0xe0a030, 0x2e2925


def bird():
    m = Kit()
    # Body from tail to shoulders, then the neck folded back and the head.
    rows = [(-0.42, 0.012, 0.100, 0.006), (-0.27, 0.006, 0.058, 0.036), (-0.06, -0.012, 0.102, 0.078), (0.12, 0.0, 0.082, 0.072), (0.225, 0.030, 0.046, 0.054), (0.33, 0.036, 0.036, 0.036)]
    k = 5
    a0 = math.pi / 2
    ring = lambda x, z, b, h: [(x, b * math.cos(a0 + i / k * math.tau), z + h * math.sin(a0 + i / k * math.tau)) for i in range(k)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        m.loft([ring(*a), ring(*b)], "matte", CREAM if i == 2 else WHITE, caps=False)
    m.tube((0.325, 0, 0.035), (0.455, 0, 0.020), 0.024, "matte", BILL, sides=3, r2=0.003, caps=False)
    for s in (1, -1):
        m.face([(-0.30, s * 0.030, 0.0), (-0.56, s * 0.028, -0.012), (-0.57, s * 0.010, -0.012), (-0.30, s * 0.008, 0.0)], "matte", LEG, both=True)
    # Wings: front edge, back edge and height at steps outwards. They rise to the wrist and droop to the tip.
    steps = [(0.04, 0.130, -0.170, 0.035), (0.22, 0.165, -0.150, 0.105), (0.42, 0.185, -0.120, 0.150), (0.62, 0.110, -0.150, 0.150), (0.76, 0.000, -0.150, 0.135), (0.84, -0.130, -0.175, 0.120)]
    for s in (1, -1):
        for i, ((y0, f0, b0, z0), (y1, f1, b1, z1)) in enumerate(zip(steps, steps[1:])):
            c = mix_(WHITE, QUILL, i / 4)
            p = lambda y, x, z: (x, s * y, z)
            m0, m1 = f0 * 0.62 + b0 * 0.38, f1 * 0.62 + b1 * 0.38
            hi = 0.022
            quads = [([p(y0, f0, z0), p(y1, f1, z1), p(y1, m1, z1 + hi), p(y0, m0, z0 + hi)], c), ([p(y0, m0, z0 + hi), p(y1, m1, z1 + hi), p(y1, b1, z1), p(y0, b0, z0)], shade(c, 0.95))]
            for q, col in quads:
                m.face(q if s > 0 else q[::-1], "matte", col)
            q = [p(y0, b0, z0 - 0.002), p(y1, b1, z1 - 0.002), p(y1, f1, z1 - 0.002), p(y0, f0, z0 - 0.002)]
            m.face(q if s > 0 else q[::-1], "matte", shade(c, 0.86))
    return m


def mix_(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def outline(steps, trunk):
    """For near and far: wings bent once or twice, a body between them and the yellow bill."""
    m = Kit()
    ring = lambda x, z, b, h: [(x, 0, z + h), (x, b, z), (x, 0, z - h), (x, -b, z)]
    if trunk:
        pipe(m, [ring(-0.42, 0.012, 0.095, 0.010), ring(-0.03, 0.0, 0.110, 0.085), ring(0.33, 0.036, 0.040, 0.040)], "matte", WHITE)
        rod(m, [(0.325, 0, 0.035), (0.455, 0, 0.020)], [0.026, 0.0], "matte", BILL)
        flat(m, [(-0.36, 0.03, 0.0), (-0.36, -0.03, 0.0), (-0.57, 0, -0.012)], "matte", LEG)
    else:
        flat(m, [(-0.42, 0.09, 0.02), (-0.42, -0.09, 0.02), (0.36, 0, 0.06)], "matte", WHITE)
    for s in (1, -1):
        for i, ((y0, f0, b0, z0), (y1, f1, b1, z1)) in enumerate(zip(steps, steps[1:])):
            c = mix_(WHITE, QUILL, i / 2)
            q = [(f0, s * y0, z0), (f1, s * y1, z1), (b1, s * y1, z1), (b0, s * y0, z0)]
            m.face(q if s > 0 else q[::-1], "matte", c)
            m.face(q[::-1] if s > 0 else q, "matte", shade(c, 0.86))
    return m


save("life", "bird", close=bird(), near=outline([(0.0, 0.130, -0.170, 0.040), (0.42, 0.185, -0.120, 0.155), (0.66, 0.090, -0.150, 0.150), (0.84, -0.130, -0.175, 0.120)], True),
     far=outline([(0.0, 0.130, -0.170, 0.040), (0.42, 0.185, -0.120, 0.155), (0.84, -0.120, -0.175, 0.120)], False), smooth=60)
