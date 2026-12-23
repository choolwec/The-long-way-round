"""Three metres of garden wall along y, 0.95 m high: plastered blocks with a coping, the plaster gone in places."""
from yard_common import *


def build(q):
    m = Kit()
    if q < 2:
        m.box((0, 0, 0.4), (0.2, 3.02, 1.0), "concrete", 0xc9bca4)
        if q:
            m.box((0, 0, 0.93), (0.3, 3.02, 0.08), "concrete", 0xb4a890)
            for y, z, w, h in ((-0.9, 0.3, 0.6, 0.35), (0.75, 0.52, 0.45, 0.3)):
                for s in (1, -1):
                    ps = [(s * 0.105, y * s - w / 2, z - h / 2), (s * 0.105, y * s + w / 2, z - h / 2), (s * 0.105, y * s + w / 2 * 0.7, z + h / 2)]
                    m.face(ps if s > 0 else ps[::-1], "matte", 0x9a8468)
        return m
    # Courses of blocks, with plaster over most of them.
    for c in range(5):
        y = -1.51 - (0.2 if c % 2 else 0)
        while y < 1.5:
            a, b = max(y, -1.51), min(y + 0.4, 1.51)
            if b - a > 0.05:
                k = 0.92 + 0.14 * bump((y, c, 0), 0.5)
                m.box((0, (a + b) / 2, 0.0 + c * 0.2), (0.19, b - a - 0.012, 0.188), "concrete", shade(0xa08a6c, k), bevel=0.008, steps=1)
            y += 0.4
    m.box((0, 0, 0.4), (0.17, 3.0, 1.0), "concrete", 0x8c7c66)
    for s in (1, -1):
        n, r = 26, 9
        for i in range(n):
            for j in range(r):
                y0, y1 = -1.51 + 3.02 * i / n, -1.51 + 3.02 * (i + 1) / n
                z0, z1 = -0.08 + 0.97 * j / r, -0.08 + 0.97 * (j + 1) / r
                mid = Vector((s * 3.0, (y0 + y1) / 2, (z0 + z1) / 2))
                if bump(mid, 0.45, 4.0) - 0.25 * max(0.0, 0.3 - mid.z) > 0.3:
                    continue
                ps = [(s * 0.108, y0, z0), (s * 0.108, y1, z0), (s * 0.108, y1, z1), (s * 0.108, y0, z1)]
                m.face(ps if s > 0 else ps[::-1], "concrete", 0xcfc2aa)
    slab(m, (0, 0, 0.93), (0.3, 3.02, 0.08), "concrete", 0xb8ac94, q, 0.02)
    return m


kits = [worn(build(q).occlude(0.4, rays=24), foot=0.35, dust=0.55, patch=0.08) for q in (2, 1, 0)]
save("street", "yard_low_wall", close=kits[0], near=lean(kits[1], 30), far=lean(kits[2], 10))
