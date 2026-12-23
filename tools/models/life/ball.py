"""A leather football of black and white patches, a little dusty. It lies on the ground, a touch larger than life."""
from flesh import *

R, MID = 0.170, Vector((0, 0, 0.165))
G = (1 + 5 ** 0.5) / 2


def patches():
    """The twelve five-sided and twenty six-sided faces of the ball, as corner points on a unit ball."""
    ico = [Vector(v).normalized() for a in (1, -1) for b in (G, -G) for v in ((0, a, b), (a, b, 0), (b, 0, a))]
    near = lambda v: [w for w in ico if 0.1 < (w - v).length < 1.1]
    out = []

    def round_(mid, pts):
        x = (pts[0] - mid * pts[0].dot(mid)).normalized()
        y = mid.cross(x)
        return sorted(pts, key=lambda p: math.atan2(p.dot(y), p.dot(x)))
    for v in ico:
        out.append((v, round_(v, [v.lerp(w, 1 / 3) for w in near(v)]), True))
    for i, a in enumerate(ico):
        for j, b in enumerate(ico[:i]):
            for c in ico[:j]:
                if max((a - b).length, (b - c).length, (a - c).length) < 1.1:
                    mid = (a + b + c).normalized()
                    out.append((mid, round_(mid, [p.lerp(q, 1 / 3) for p, q in [(a, b), (b, a), (b, c), (c, b), (c, a), (a, c)]]), False))
    return out


def ball_(full):
    m = Kit()
    for k, (mid, ring, black) in enumerate(patches()):
        c = shade(0x24262a if black else 0xf1ede2, 0.96 + 0.08 * (k * 7 % 5) / 5)
        put = lambda p, r=R: tuple(MID + p.normalized() * r)
        n = len(ring)
        if not full:
            m.face([put(p) for p in ring], "matte", c)
            continue
        # Each patch bulges a little and sinks at its stitched edge.
        edge = [ring[i].lerp(ring[(i + 1) % n], t) for i in range(n) for t in (0, 0.5)]
        inner = [mid.lerp(p, 0.90) for p in edge]
        half = [mid.lerp(p, 0.5) for p in edge]
        for i in range(2 * n):
            j = (i + 1) % (2 * n)
            m.face([put(inner[i]), put(edge[i], R * 0.975), put(edge[j], R * 0.975), put(inner[j])], "matte", shade(c, 0.55))
            m.face([put(half[i], R * 1.004), put(inner[i]), put(inner[j]), put(half[j], R * 1.004)], "matte", c)
            if i % 2 == 0:
                m.face([put(mid, R * 1.006), put(half[i], R * 1.004), put(half[j], R * 1.004), put(half[(i + 2) % (2 * n)], R * 1.004)], "matte", c)
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=1e-4)
    # Dust from the pitch.
    return m.paint(lambda p, n, c, k: mix(c, 0xb08a5c, 0.30 * grain(p, 0.12) + 0.15 * max(0, -n.z)))


far = Kit()
far.lathe([(0, MID.z - R), (R * 0.85, MID.z - R * 0.5), (R * 0.9, MID.z + R * 0.45), (0, MID.z + R)], "matte", 0xc9c5ba, at=(0, 0, 0), sides=6)
save("life", "ball", close=ball_(True), near=ball_(False), far=far, smooth=60)
