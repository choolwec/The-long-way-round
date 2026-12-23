"""A patch of sunflowers, 5.7 by 6 m: four rows along y, 1.43 m apart. The leaves take the colour of the field; the heads all look forward."""
from yard_common import *

GAP, LONG = 1.428, 6.0
GOLD, HEART = 0xf0b81e, 0x4a2f1c


def head(m, o, r, q, seed):
    """A flower that looks forward and up a little."""
    f = Vector((0.75, 0.25 * bump((seed, 0, 0), 0.7), 0.6)).normalized()
    s = f.cross(Vector((0, 0, 1))).normalized()
    u = s.cross(f)
    if q == 2:
        n = 12
        for i in range(n):
            a = i / n * math.tau
            d, e = s * math.cos(a) + u * math.sin(a), u * math.cos(a) - s * math.sin(a)
            m.face([o + d * r * 0.4 - e * r * 0.17, o + d * r - f * r * 0.12, o + d * r * 0.4 + e * r * 0.17], "matte", shade(GOLD, 0.9 + 0.1 * (i % 2)), both=True)
        k = 8
        ring = [o + (s * math.cos(i / k * math.tau) + u * math.sin(i / k * math.tau)) * r * 0.5 + f * 0.012 for i in range(k)][::-1]
        m.face(ring, "matte", HEART)
        m.face([p - f * 0.05 for p in ring[::-1]], "leaf", 0x7a805f)
    else:
        k = 6
        ring = [o + (s * math.cos(i / k * math.tau) + u * math.sin(i / k * math.tau)) * r for i in range(k)]
        nrm = (ring[1] - ring[0]).cross(ring[2] - ring[1])
        if nrm.dot(f) < 0:
            ring.reverse()
        m.face(ring, "matte", GOLD)
        inner = [o + (p - o) * 0.5 + f * 0.02 for p in ring[::2]]
        m.face(inner, "matte", HEART)


def build(q):
    m = Kit()
    for r in range(4):
        x = (r - 1.5) * GAP
        if q == 0:
            z = lambda y: 1.45 + 0.12 * bump((x, y, 0), 0.8)
            for i in range(4):
                y0, y1 = -LONG / 2 + LONG * i / 4, -LONG / 2 + LONG * (i + 1) / 4
                for s in (1, -1):
                    ps = [(x + s * 0.42, y0, 0.3), (x + s * 0.42, y1, 0.3), (x + s * 0.1, y1, 1.25), (x + s * 0.1, y0, 1.25)]
                    m.face(ps if s > 0 else ps[::-1], "leaf", 0x868a70)
                m.face([(x + 0.26, y0, 1.25), (x + 0.26, y1, 1.25), (x - 0.12, y1, z(y1) + 0.1), (x - 0.12, y0, z(y0) + 0.1)], "matte", (0xb08c24, 0x9c7c22)[(i + r) % 2])
            continue
        n = 12
        for i in range(n):
            seed = r * 23 + i * 5.7
            y = -LONG / 2 + LONG * (i + 0.5) / n + 0.08 * bump((seed, 3, 0), 0.7)
            o = Vector((x + 0.08 * bump((seed, 4, 0), 0.7), y, 0))
            h = 1.45 + 0.25 * bump((seed, 6, 0), 0.7)
            top = o + Vector((0.08, 0, h))
            if q == 2:
                m.tube(o, top, 0.02, "leaf", 0x7e8466, sides=3, caps=False)
            else:
                m.face([o - Vector((0, 0.03, 0)), o + Vector((0, 0.03, 0)), top], "leaf", 0x7e8466, both=True)
            k = 3 if q == 1 else 6
            for j in range(k):
                a = seed + j * 2.4
                t = 0.25 + 0.6 * j / k
                d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
                b = o + Vector((0.08 * t, 0, h * t))
                mid = b + d * 0.2 + Vector((0, 0, 0.09))
                tip = b + d * 0.42 + Vector((0, 0, -0.03))
                wide = 0.17 if q == 1 else 0.12
                c = shade(0x868c70, 0.75 + 0.35 * t)
                m.face([b, mid - s * wide, mid + s * wide], "leaf", c, both=q == 2)
                m.face([mid - s * wide, tip, mid + s * wide], "leaf", shade(c, 1.1), both=q == 2)
            head(m, top + Vector((0.03, 0, 0.02)), 0.2 + 0.03 * bump((seed, 8, 0), 0.7), q, seed)
    return m


kits = [build(q).occlude(0.45, reach=0.8, rays=24) if q else build(0) for q in (2, 1, 0)]
save("street", "yard_sunflower", close=kits[0], near=kits[1], far=kits[2])
