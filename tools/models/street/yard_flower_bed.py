"""Round bed with a stone edge and rings of flowers. The main ring takes the colour given by the game."""
from yard_common import *

R = 1.5


def build(q):
    m = Kit()
    n = (8, 16, 36)[q]
    m.lathe([(R, 0), (R, 0.2), (R - 0.03, 0.24), (R - 0.17, 0.24), (R - 0.2, 0.2), (R - 0.2, 0.12)] if q == 2 else [(R, 0), (R, 0.22), (R - 0.18, 0.22), (R - 0.2, 0.12)] if q else [(R, 0), (R - 0.02, 0.22), (R - 0.18, 0.22)], "concrete", 0xb8ae9c, sides=n)
    if q == 2:
        for i in range(18):
            a = (i + 0.5) / 18 * math.tau
            m.box(((R - 0.1) * math.cos(a), (R - 0.1) * math.sin(a), 0.2), (0.215, 0.016, 0.09), "concrete", 0x6f675a, turn=(0, 0, a))
    # Foliage: a low mound.
    rr = R - 0.18
    steps = (2, 5, 12)[q]
    prof = lambda t: 0.13 + 0.34 * (1 - t * t) ** 0.8 if t < 1 else 0.13
    part = Kit().lathe([(rr * (1 - i / steps), prof(1 - i / steps)) for i in range(steps + 1)], "matte", 0x4f6b30, sides=n)
    for v in part.bm.verts:
        if math.hypot(v.co.x, v.co.y) < rr * 0.97:
            v.co.z += 0.09 * bump(v.co, 0.22) * (1 if q else 0)
    part.paint(lambda p, nn, c, k: shade(c, 0.85 + 0.55 * bump(p, 0.2, 2)))
    if q:
        # Bands of bloom, so dense that the leaves hardly show.
        for f in part.bm.faces:
            r = math.hypot(*f.calc_center_median()[:2])
            if 0.3 < r < 0.86:
                f.material_index = MATS.index("body")
                for l in f.loops:
                    l[part.col] = (*shade(0xb8b8b8, 1 + 0.5 * bump(l.vert.co, 0.12, 4)), 1.0)
            elif 0.86 < r < 1.24:
                for l in f.loops:
                    l[part.col] = (*mix(0xcfc28c, 0x55702f, 0.35 + 0.7 * bump(l.vert.co, 0.12, 4)), 1.0)
    m.join(part)
    if q:
        rings = [(1.17, 34, "matte", 0xf0e2a8, 0.09), (0.97, 28, "matte", 0xf0e2a8, 0.09), (0.76, 24, "body", 0xffffff, 0.11), (0.57, 18, "body", 0xf0f0f0, 0.11), (0.38, 12, "body", 0xffffff, 0.11)]
        for k, (r, c, mat, col, s) in enumerate(rings):
            if q == 1:
                c, s = c * 3 // 4, s * 1.35
            for i in range(c):
                a = (i + 0.35 * bump((i, k, 0), 0.7)) / c * math.tau + k
                u = r + 0.07 * bump((i, k, 3), 0.7)
                x, y = u * math.cos(a), u * math.sin(a)
                flower(m, (x, y, prof(u / rr) + 0.1 + 0.05 * bump((i, k, 7), 0.6)), s * (1 + 0.3 * bump((i, k, 9), 0.6)), q, mat, shade(col, 0.92 + 0.1 * bump((i, k, 5), 0.6)), a)
        # A spiky plant in the middle.
        c = 22 if q == 2 else 9
        for i in range(c):
            a = i * 2.4
            lean = 0.25 + 0.5 * (i / c)
            h = 0.75 - 0.25 * i / c
            tip = Vector((math.cos(a) * h * lean, math.sin(a) * h * lean, 0.42 + h * (1 - lean * 0.35)))
            mid = Vector((math.cos(a) * h * lean * 0.42, math.sin(a) * h * lean * 0.42, 0.42 + h * 0.6))
            s = Vector((-math.sin(a), math.cos(a), 0)) * 0.035
            b = Vector((0, 0, 0.4))
            m.face([b - s, b + s, mid + s, mid - s], "matte", 0x7a4a5a, both=True)
            m.face([mid - s, mid + s, tip], "matte", 0x96606c, both=True)
    else:
        part = Kit().lathe([(1.25, 0.25), (0.85, 0.42)], "matte", 0xc9c08a, sides=8).lathe([(0.85, 0.42), (0.0, 0.62)], "body", 0xe8e8e8, sides=8)
        m.join(part)
        m.lathe([(0.12, 0.5), (0, 1.12)], "matte", 0x86505f, sides=3)
    return m


finish("yard_flower_bed", build, shadow=0.45, dust=0.25, foot=0.2)
