"""A clipped hedge, 1 m long from -0.5 to 0.5 along x, 0.7 m wide and 1.15 m high. Stretch it along x up to about six times;
its leaves are narrow that way so as to bear it. The ends are closed, so it can also stand alone or in rows."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

GREEN, DEEP, LIGHT = 0x5c8446, 0x344a28, 0x92b862
LONG, WIDE, HIGH = 1.0, 0.7, 1.15


def skin(rnd, nx, nz, ny, bump):
    """Points and normals of the clipped shape: two sides, a slightly domed top and two ends, uneven by `bump`."""
    sides = []
    y, z = WIDE / 2, HIGH

    def grid(f, a, b, n):
        return [[f(i / a, j / b, n) for j in range(b + 1)] for i in range(a + 1)]

    def rough(p, n, edge):
        return p + n * rnd.uniform(-bump, bump) * (0 if edge else 1)
    lean = lambda v: y * (1 - 0.1 * v * v)
    for s in (1, -1):
        n = Vector((0, s, 0.1)).normalized()
        sides.append((grid(lambda u, v, n: (rough(Vector((LONG * (u - 0.5) * s * -1, s * lean(v), z * v)), n, u in (0, 1) or v in (0, 1)), n), nx, nz, n)))
    top = lambda u, v, n: (rough(Vector((LONG * (u - 0.5), (v * 2 - 1) * lean(1), z + 0.05 * math.sin(math.pi * v))), n, u in (0, 1) or v in (0, 1)), n)
    sides.append(grid(top, nx, ny, UP))
    for s in (1, -1):
        n = Vector((s, 0, 0))
        sides.append(grid(lambda u, v, n: (Vector((s * LONG / 2, (u * 2 - 1) * lean(v) * s, z * v + 0.05 * math.sin(math.pi * u) * (v == 1))), n), ny, nz, n))
    return sides


def body(m, rnd, nx, nz, ny, bump, low):
    for g in skin(rnd, nx, nz, ny, bump):
        tone = [[rnd.uniform(0.85, 1.15) for _ in r] for r in g]
        for i in range(len(g) - 1):
            for j in range(len(g[0]) - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                m.poly([g[a][b][0] for a, b in q], [shade(mix(DEEP, GREEN, low + (0.7 - low) * g[a][b][0].z / HIGH), tone[a][b] * (0.75 + 0.3 * g[a][b][0].z / HIGH)) for a, b in q], [(g[a][b][1] + UP * 0.25).normalized() for a, b in q])


def leaves(m, rnd, count, long, wide, plain):
    y = WIDE / 2
    for i in range(count):
        w = rnd.random()
        x = rnd.uniform(-0.5, 0.5) * (LONG - 0.03)
        if w < 0.58:
            s = 1 if w < 0.29 else -1
            v = rnd.uniform(0.02, 1.0)
            p, n = Vector((x, s * y * (1 - 0.1 * v * v), HIGH * v)), Vector((0, s, 0.12)).normalized()
            axis = Vector((rnd.uniform(-0.12, 0.12), s * rnd.uniform(0.2, 0.5), rnd.choice((1, 1, 1, -0.7)))).normalized()
        elif w < 0.8:
            v = rnd.uniform(-1, 1)
            p, n = Vector((x, v * y * 0.9, HIGH + 0.05 * math.cos(v * math.pi / 2))), UP
            axis = Vector((rnd.uniform(-0.12, 0.12), rnd.choice((1, -1)) * rnd.uniform(0.5, 1), rnd.uniform(0.1, 0.5))).normalized()
        else:
            s, v = rnd.choice((1, -1)), rnd.uniform(0.02, 1)
            p, n = Vector((s * LONG / 2 + s * 0.012, rnd.uniform(-0.9, 0.9) * y, HIGH * v)), Vector((s, 0, 0))
            axis = Vector((s * 0.1, rnd.uniform(-0.7, 0.7), rnd.uniform(0.4, 1))).normalized()
        k = clamp(0.25 + 0.55 * p.z / HIGH + 0.25 * n.z) * rnd.uniform(0.8, 1.15)
        base = mix(GREEN, 0xa8a850, 0.5) if rnd.random() < 0.08 else GREEN
        a, b = shade(mix(DEEP, base, 0.4 + 0.4 * k), 0.9), shade(mix(base, LIGHT, 0.65 * k), 0.62 + 0.45 * k)
        side = axis.cross(n).normalized()
        soft = (n + UP * 0.4 + side * rnd.uniform(-0.3, 0.3)).normalized()
        f = rnd.uniform(0.8, 1.2)
        if plain:
            q = [p + side * wide * f / 2, p + axis * long * f, p - side * wide * f / 2]
            m.poly(q[:: 1 if side.cross(axis).dot(n) > 0 else -1], [a, b, a], soft)
        else:
            m.leaflet(p - axis * long * 0.25, axis, side, long * f, wide * f, soft, a, b, fold=0.2)


rnd = random.Random(3)
close, near, far = Tree(), Tree(), Tree()
body(close, rnd, 6, 6, 4, 0.03, 0.2)
leaves(close, rnd, 1500, 0.11, 0.06, False)
body(near, rnd, 2, 2, 2, 0.03, 0.4)
leaves(near, rnd, 210, 0.2, 0.14, True)
for m in (close, near):
    m.occlude(0.45, reach=0.4, rays=20)
body(far, random.Random(9), 2, 1, 1, 0.02, 0.35)
far.paint(lambda p, n, c, k: shade(c, 0.87))
print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
save("trees", "tree_hedge", close=close, near=near, far=far)
