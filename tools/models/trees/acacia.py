"""Umbrella thorn: a thin forked trunk under flat layers of fine leaves, with daylight between them. acacia_2 and acacia_3 are made with it too."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

BARK, GREEN, DEEP, LIGHT = 0x75634f, 0x72894a, 0x46562c, 0xa2b362


def plan(seed, pads, fork=1.75, lean=0.22, sag=0.6):
    """Pads of leaves, and the wood that carries them."""
    rnd = random.Random(seed)
    clumps = [Clump((x, y, z), (r * rnd.uniform(0.92, 1.12), r * rnd.uniform(0.92, 1.12), 0.24 + 0.1 * r)) for x, y, z, r in pads]
    a = towards(clumps, fork) + rnd.uniform(-0.4, 0.4)
    top = Vector((lean * math.cos(a), lean * math.sin(a), fork))
    trunk = [(0, 0, -0.15), (0, 0, 0.12), (top.x * 0.2, top.y * 0.3, fork * 0.34), (top.x * 0.8, top.y * 0.5, fork * 0.7), top]
    ends = [c.c - UP * c.r.z * 0.3 for c in clumps]
    return clumps, grow(trunk, ends, rnd, 0.17, twig=0.022, sag=sag, steps=6, wander=0.02, forks_from=0.7, follow=0.1), trunk


def wood(m, limbs, seed, sides, least=0.0, skip=1):
    rnd = random.Random(seed + 5)
    for i, (path, rs) in enumerate(limbs):
        if i == 0:
            rs = [rs[0] * 1.5, rs[0] * 1.12] + rs[2:]
            path, rs = coarse(path, rs, skip, 4)
            m.limb(path, rs, lambda p, t: shade(BARK, 0.72 + 0.28 * clamp(p.z / 0.8)), sides=sides[0], rough=0.13, rnd=rnd)
            continue
        path, rs = coarse(path, rs, skip)
        rs = [max(r, least) for r in rs]
        m.limb(path, rs, lambda p, t: shade(BARK, 1.02 - 0.42 * clamp((p.z - 2.6) / 2.0)), sides=sides[1], rough=0.08, rnd=rnd)


def paints(green, deep, light):
    """Brighter on top and towards the tips; a few sprays run yellow or grey."""
    def colours(p, n, rnd):
        k = clamp(0.5 + 0.55 * n.z) * rnd.uniform(0.84, 1.14)
        hue = rnd.random()
        base = mix(green, 0xa89f48, 0.4) if hue < 0.14 else mix(green, 0x6c8566, 0.5) if hue > 0.86 else green
        return shade(mix(deep, base, 0.35 + 0.4 * k), 0.9), shade(mix(base, light, 0.55 * k), 0.62 + 0.52 * k)
    return colours


def acacia(name, seed, pads, look=(GREEN, DEEP, LIGHT), sprays=(1890, 680), parts=5, size=1.12, **how):
    clumps, limbs, trunk = plan(seed, pads, **how)
    green, deep, light = look
    colours = paints(*look)
    r = lambda k: random.Random(seed + k)
    close = Tree()
    wood(close, limbs, seed, (10, 6))
    close.cores(clumps, 0.7, mix(deep, green, 0.45), sides=9, rings=4, rnd=r(1), low=0.4)
    close.dress(clumps, sprays[0], 0.31, 0.105, colours, r(2), fan=2, spread=0.9, lift=0.24, droop=0.05, under=0.3, bury=0.78)
    close.occlude(0.42, reach=1.0, rays=20)
    near = Tree()
    wood(near, limbs, seed, (5, 3), least=0.03, skip=3)
    near.cores(clumps, 0.74, mix(deep, green, 0.6), sides=6, rings=3, rnd=r(1), low=0.4, lumps=1.2)
    near.occlude(0.42, reach=1.0, rays=20)
    near.dress(clumps, sprays[1], 0.45, 0.25, colours, r(3), fan=1, plain=0.8, lift=0.2, droop=0.04, under=0.25, bury=0.78)
    far = Tree()
    for g in groups(clumps, parts):
        shell(far, near, clumps, g, 5, (52, 90), col=0.95, fit=0.9, rough=0.25, size=size)
    fringe(far, 5, 0.9, 0.55, lambda *a: [shade(c, 0.75) for c in colours(*a)], r(4))
    far.limb([(0, 0, -0.15), limbs[0][0][4], limbs[0][0][-1] + UP * 0.25], [0.2, 0.14, 0.07], shade(BARK, 0.8), sides=3, tip=False)
    print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
    save("trees", name, close=close, near=near, far=far)


if __name__ == "__main__":
    acacia("acacia", 4, [(0.1, 0.1, 5.1, 1.5), (1.9, 0.7, 4.85, 1.35), (-1.75, 1.0, 4.95, 1.4), (-0.6, -1.9, 4.8, 1.35), (0.5, 2.2, 4.7, 1.2), (1.4, -1.5, 4.95, 1.2), (-2.3, -0.8, 4.55, 1.05), (2.7, -0.6, 4.4, 0.85), (-1.3, 2.4, 4.4, 0.85), (0.6, -2.7, 4.35, 0.8)])
