"""A tuft of garden flowers, 1 m across and 0.55 m high: orange, yellow, pink and white heads over green leaves. Set many for a bed."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

GREEN, DEEP, LIGHT = 0x5f8a48, 0x34502c, 0x98bc62
HEADS = [0xf08a24, 0xf4bd2c, 0xe2558e, 0xf3ece0, 0xd8402f]
rnd = random.Random(12)
spots = []
while len(spots) < 30:
    a, r = rnd.uniform(0, math.tau), 0.45 * math.sqrt(rnd.random())
    p = Vector((r * math.cos(a), r * math.sin(a), 0))
    if all((p - q[0]).length > 0.11 for q in spots):
        # Flowers of one sort keep together.
        sort = int((a / math.tau * 5 + 0.35 * math.sin(r * 9)) % 5)
        spots.append((p, 0.5 - 0.35 * r + rnd.uniform(-0.08, 0.06), HEADS[sort], rnd.uniform(0.85, 1.15)))


def head(m, p, r, col, petals, up):
    s = up.orthogonal().normalized()
    t = up.cross(s)
    if petals < 7:
        ring = [p + (s * math.cos(i / petals * math.tau) + t * math.sin(i / petals * math.tau)) * r - up * r * 0.2 for i in range(petals)]
        m.poly(ring, [col] * petals, up, mat="matte")
        return
    for i in range(petals):
        a = i / petals * math.tau
        d, e = s * math.cos(a) + t * math.sin(a), t * math.cos(a) - s * math.sin(a)
        w = r * math.pi / petals * 1.25
        m.poly([p, p + d * r * 0.65 + up * r * 0.18 - e * w, p + d * r * 1.05 - up * r * 0.12, p + d * r * 0.65 + up * r * 0.18 + e * w], [shade(col, 0.72), col, shade(col, 1.1), col], (up + d * 0.4).normalized(), mat="matte", both=0.6)
    m.core(Clump(p + up * r * 0.12, r * 0.26), 1.0, 0x8a5a1e if col != 0xf4bd2c else 0x6b3f1c, 5, 2, None, 0.6, 1.0, [])


def tuft(count, long, wide, petals, stalks):
    r = random.Random(5)
    m = Tree()
    low = [Clump((0, 0, 0.1), (0.46, 0.46, 0.27))]
    m.cores(low, 0.85, DEEP, sides=8 if stalks else 6, rings=3 if stalks else 2, rnd=r, low=0.4)
    for i in range(count):
        a, k = r.uniform(0, math.tau), 0.44 * math.sqrt(r.random())
        d = Vector((math.cos(a), math.sin(a), 0))
        p = d * k + UP * (0.24 - 0.35 * k)
        b = r.uniform(0, math.tau)
        axis = (Vector((math.cos(b), math.sin(b), 0)) * 0.7 + d * 0.5 + UP * r.uniform(0.3, 1.1)).normalized()
        c = r.uniform(0.75, 1.15)
        side, n = axis.cross(UP).normalized(), (UP + d * 0.5).normalized()
        long1, inner, outer = long * r.uniform(0.7, 1.2), shade(mix(DEEP, GREEN, 0.4), c), shade(mix(GREEN, LIGHT, 0.5), c)
        if stalks:
            m.leaflet(p, axis, side, long1, wide, n, inner, outer, both=0.65)
        else:
            m.poly([p + side * wide / 2, p + axis * long1, p - side * wide / 2], [inner, outer, inner], n, both=0.65)
    for p, h, col, k in spots:
        up = (UP + Vector((p.x, p.y, 0)) * 1.1 + Vector((r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), 0))).normalized()
        q = p + Vector((p.x * 0.18, p.y * 0.18, h))
        if stalks:
            m.limb([p + UP * 0.05, q], [0.008, 0.006], GREEN, sides=3, mat="leaf", tip=False)
        head(m, q, (0.062 if petals > 6 else 0.068) * k, shade(col, r.uniform(0.9, 1.05)), petals, up)
    return m


close = tuft(230, 0.24, 0.07, 8, True).occlude(0.4, reach=0.25, rays=20)
near = tuft(56, 0.27, 0.14, 4, False).occlude(0.3, reach=0.25, rays=20)
far = Tree()
shell(far, near, [Clump((0, 0, 0.1), (0.46, 0.46, 0.22))], [0], 7, (86,), col=1.25, size=1.3, lid=False, drop=0.16)
for p, h, col, k in spots[::2]:
    head(far, p + Vector((p.x * 0.18, p.y * 0.18, h * 0.72)), 0.105, col, 3, UP)
save("trees", "tree_flowers", close=close, near=near, far=far)
