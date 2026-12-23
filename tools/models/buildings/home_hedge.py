"""One bay of a clipped hedge: 3 m along y, to be repeated and stretched a little. The game multiplies its green by twice the colour given."""
from home_parts import *

L = 3.0
GREEN = 0x55753a


def hedge(lod):
    m = Kit()
    if lod == 0:
        bush(m, (-0.36, -L / 2, -0.2), (0.36, L / 2, 1.42), 0.2, 0.07, 3, "leaf", shade(GREEN, 0.85), 3.4)
        r = random.Random(8)
        # Leaves that stand out of the clipped faces.
        for i in range(820):
            y, side = r.uniform(-L / 2, L / 2), r.random()
            if side < 0.36:
                p, d = Vector((r.uniform(-0.34, 0.34), y, 1.4)), Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0.55))
            else:
                s = 1 if side < 0.7 else -1
                p, d = Vector((s * 0.34, y, r.uniform(0.05, 1.36))), Vector((s, r.uniform(-0.8, 0.8), r.uniform(-0.2, 0.9)))
            d = d.normalized()
            t = d.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized() * 0.05
            q = p + d * r.uniform(0.07, 0.13)
            m.face([p - t, p + t, q + t * 0.4, q - t * 0.4], "leaf", shade((GREEN, 0x68853f, 0x7b9a48)[r.randrange(3)], r.uniform(0.85, 1.2)), both=True)
    else:
        bush(m, (-0.37, -L / 2, -0.2), (0.37, L / 2, 1.46), 0.75, 0.13, 3, "leaf", GREEN, 2.2)
    m.occlude(0.5 if lod == 0 else 0.35, 0.6)
    return m.paint(lambda p, n, c, k: shade(c, 0.62 + 0.42 * min(1, max(0, p.z) / 1.2)))


far = Kit()
slab(far, (-0.36, -L / 2, -0.2), (0.36, L / 2, 1.4), "leaf", shade(GREEN, 0.88), "u")
save("buildings", "home_hedge", close=hedge(0), near=hedge(1), far=far)
