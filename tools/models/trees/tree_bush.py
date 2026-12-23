"""A garden bush, 1.7 m wide and 1.2 m high, thick to the ground."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

GREEN, DEEP, LIGHT = 0x5f8848, 0x364d2a, 0x9abf66
rnd = random.Random(6)
clumps = [Clump((0.05, 0, 0.66), (0.55, 0.52, 0.5)), Clump((0.42, 0.22, 0.36), (0.42, 0.4, 0.46)), Clump((-0.4, 0.25, 0.32), (0.43, 0.42, 0.44)), Clump((-0.12, -0.42, 0.3), (0.44, 0.4, 0.44)), Clump((0.42, -0.3, 0.24), (0.38, 0.38, 0.38))]


def colours(p, n, rnd):
    k = clamp(0.25 + 0.3 * n.z + 0.5 * p.z) * rnd.uniform(0.82, 1.15)
    base = mix(GREEN, 0xa0a850, 0.5) if rnd.random() < 0.1 else GREEN
    return shade(mix(DEEP, base, 0.3 + 0.45 * k), 0.9), shade(mix(base, LIGHT, 0.6 * k), 0.6 + 0.46 * k)


close = Tree().cores(clumps, 0.8, mix(DEEP, GREEN, 0.3), sides=9, rings=5, rnd=rnd, low=0.3)
close.dress(clumps, 760, 0.15, 0.075, colours, rnd, fan=2, spread=0.8, lift=0.45, droop=0.2, under=0.6, bend=0.2)
# Long new shoots stand out of the top.
for i in range(16):
    c = clumps[i % 5]
    d = Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), 1)).normalized()
    p = c.on(d, 0.92)
    q = p + (d + UP * 0.6).normalized() * rnd.uniform(0.1, 0.18)
    for k in range(5):
        a = k * 2.4
        x = (Vector((math.cos(a), math.sin(a), 0.5))).normalized()
        close.leaflet(p.lerp(q, 0.1 + 0.2 * k) - x * 0.02, x, x.cross(UP).normalized(), 0.12, 0.055, (x + UP).normalized(), GREEN, LIGHT, both=0.7)
near = Tree().cores(clumps, 0.94, mix(DEEP, GREEN, 0.65), sides=5, rings=2, rnd=rnd, low=0.35)
near.occlude(0.5, reach=0.5, rays=20)
near.dress(clumps, 190, 0.27, 0.19, colours, rnd, fan=1, lift=0.4, droop=0.2, under=0.5, plain=0.6)
close.occlude(0.5, reach=0.5, rays=20)
far = Tree()
shell(far, near, clumps, range(5), 8, (42, 98), col=1.12, size=1.05, least=0.75, mottle=0.2, lid=False, drop=0.38)
print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
save("trees", "tree_bush", close=close, near=near, far=far)
