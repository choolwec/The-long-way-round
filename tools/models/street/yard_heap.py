"""Heap of sand, gravel or earth, 6 m across. It takes the colour given by the game."""
from yard_common import *

R, H = 3.0, 2.25


def build(q):
    m = Kit()
    n, k = ((7, 2), (12, 4), (44, 16))[q]
    def at(i, j):
        t = j / k
        a = i / n * math.tau
        d = Vector((math.cos(a), math.sin(a), 0))
        # Slopes at their natural angle, a blunt top off the middle and a skirt that runs out.
        r = R * (1 - t) * (1 + 0.13 * bump(d * 1.3 + Vector((0, 0, t * 0.5)), 1.0, 2.0))
        z = H * (1.06 - 1.05 * math.sqrt((1 - t) ** 2 + 0.02)) if j else 0
        p = d * r + Vector((0.28 * t, -0.18 * t, z * (0.94 + 0.1 * bump(d * 2, 1.0, 4))))
        if q:
            gully = bump((a * 3.2, 0, t * 0.6), 0.55, 6)
            p += (d * 0.75 + Vector((0, 0, 0.6))) * gully * 0.17 * math.sin(math.pi * min(1, t * 1.15)) + Vector((0, 0, 0.05 * bump(p, 0.35, 1))) * (t > 0) * (t < 1)
        # A second load, tipped beside the first.
        p.z += 0.75 * math.exp(-((p.x - 1.0) ** 2 + (p.y + 0.9) ** 2) / 0.7) if j else 0
        p.z = max(p.z, 0) if j else 0
        return p
    top = sum((at(i, k) for i in range(n)), Vector()) / n
    rows = [[at(i, j) for i in range(n)] for j in range(k)]
    tone = lambda p: shade(0x8c8c8c, 0.93 + 0.13 * bump(p, 0.8, 3) + 0.1 * bump(p, 0.22, 9) - 0.12 * max(0, 1 - p[2] / 0.4))
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rows]
    t = bm.verts.new(top)
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    for i in range(n):
        bm.faces.new([vs[-1][i], vs[-1][(i + 1) % n], t])
    m._take(bm, "leaf", 0xffffff)
    m.paint(lambda p, nn, c, kk: tone(p))
    # Lumps that rolled down.
    for i in range((0, 4, 60)[q]):
        a = i * 2.4
        r = R * (0.8 + 0.3 * abs(bump((i, 1, 0), 0.7)))
        s = 0.05 + 0.11 * abs(bump((i, 5, 0), 0.7))
        bmx = bmesh.new()
        bmesh.ops.create_icosphere(bmx, subdivisions=1, radius=s * (1.3 if q == 1 else 1))
        z = max(0.0, H * (1 - r / R) * 0.9)
        m._take(bmx, "leaf", shade(0x8c8c8c, 0.85 + 0.3 * bump((i, 9, 0), 0.7)), (r * math.cos(a), r * math.sin(a), z + s * 0.4), (i, i * 2, 0))
    return m


kits = [build(q).occlude(0.35, rays=40) for q in (2, 1, 0)]
lean(kits[1], 170), lean(kits[2])
save("street", "yard_heap", close=kits[0], near=kits[1], far=kits[2], smooth=50)
