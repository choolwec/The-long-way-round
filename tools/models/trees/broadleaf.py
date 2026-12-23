"""A full, uneven crown over a forked trunk: mango and fig in green, and jacaranda where the game tints it purple.
broadleaf_2 and broadleaf_3 are made with it too."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

BARK, GREEN, DEEP, LIGHT = 0x84725f, 0x648a4c, 0x3c5630, 0x98bc6c


def plan(seed, count, middle, size, lean=0.15, low=-0.5, r=(0.95, 1.35), fork=1.35, heart=0.55, follow=0.3, split=0.5, foot=0.21):
    """Clumps spread over an egg, pushed about, and the wood that carries them."""
    rnd = random.Random(seed)
    egg = Clump(middle, size)
    clumps = [Clump(egg.on(Vector((0, 0, 0.12))), [x * heart for x in size])]
    for d in ball(count, rnd, 0.35):
        if d.z < low:
            continue
        k = rnd.uniform(*r) * (1.0 - 0.18 * max(0, d.z))
        clumps.append(Clump(egg.on(d, rnd.uniform(0.86, 1.08)) - egg.out(d) * k * 0.78, (k, k * rnd.uniform(0.88, 1.1), k * rnd.uniform(0.72, 0.88))))
    a = towards(clumps, fork) + rnd.uniform(-0.4, 0.4)
    top = Vector((lean * math.cos(a), lean * math.sin(a), fork))
    trunk = [(0, 0, -0.15), (0, 0, 0.15), (top.x * 0.4, top.y * 0.2, fork * 0.5), top]
    ends = [c.c - UP * c.r.z * 0.2 for c in clumps]
    return clumps, grow(trunk, ends, rnd, foot, twig=0.025, sag=0.35, steps=6, wander=0.02, forks_from=0.7, follow=follow, split=split), trunk


def wood(m, limbs, seed, sides, least=0.0, skip=1):
    rnd = random.Random(seed + 5)
    for i, (path, rs) in enumerate(limbs):
        if i == 0:
            rs = [rs[0] * 1.6, rs[0] * 1.15] + rs[2:]
            path, rs = coarse(path, rs, skip, 4)
            m.limb(path, rs, lambda p, t: shade(BARK, 0.72 + 0.28 * clamp(p.z / 0.8) - 0.4 * clamp((p.z - 2.6) / 1.5)), sides=sides[0], rough=0.15, rnd=rnd)
            continue
        path, rs = coarse(path, [max(r, least) for r in rs], skip)
        m.limb(path, rs, lambda p, t: shade(BARK, 1.0 - 0.45 * clamp((p.z - 2.2) / 1.8)), sides=sides[1], rough=0.1, rnd=rnd, tip=False)


def paints(green, deep, light, old, low, high):
    """Darker inside and low down, brighter on top and at the tips; a few sprays old or young."""
    def colours(p, n, rnd):
        k = clamp(0.42 + 0.4 * n.z + 0.3 * (p.z - low) / (high - low)) * rnd.uniform(0.84, 1.14)
        hue = rnd.random()
        base = mix(green, old, 0.45) if hue < 0.1 else mix(green, light, 0.4) if hue > 0.86 else green
        return shade(mix(deep, base, 0.3 + 0.45 * k), 0.9), shade(mix(base, light, 0.46 * k), 0.62 + 0.42 * k)
    return colours


def broadleaf(name, seed, count=17, middle=(0, 0, 4.55), size=(2.65, 2.65, 2.45), leaf=(0.29, 0.145), sprays=(1720, 440), look=(GREEN, DEEP, LIGHT), old=0x9a9a4c, sides=9, angles=(40, 84, 132), stems=1, tone=0.92, swell=1.06, boughs=7, up=0.3, **how):
    clumps, limbs, trunk = plan(seed, count, middle, size, **how)
    green, deep, light = look
    colours = paints(green, deep, light, old, middle[2] - size[2], middle[2] + size[2])
    r = lambda k: random.Random(seed + k)
    close = Tree()
    wood(close, limbs, seed, (10, 6))
    close.cores(clumps, 0.78, mix(deep, green, 0.7), sides=8, rings=5, rnd=r(1), low=0.5, lumps=1.3)
    close.dress(clumps, sprays[0], *leaf, colours, r(2), fan=2, spread=0.8, lift=0.4, droop=0.35, under=0.85, bury=0.86, bend=0.2, up=up)
    close.occlude(0.36, reach=1.2, rays=20)
    near = Tree()
    wood(near, limbs[:boughs], seed, (5, 3), least=0.04, skip=3)
    near.cores(clumps, 0.82, mix(deep, green, 0.75), sides=5, rings=2, rnd=r(1), low=0.45, lumps=1.3)
    near.occlude(0.42, reach=1.2, rays=20)
    near.dress(clumps, sprays[1], leaf[0] * 1.95, leaf[1] * 3.2, colours, r(3), fan=1, plain=0.7, lift=0.24, droop=0.35, under=0.45, bury=0.86, up=up)
    far = Tree()
    shell(far, near, clumps, range(len(clumps)), sides, angles, col=tone, size=swell, fit=0.8, least=0.86, mottle=0.32)
    far.limb([(0, 0, -0.15), limbs[0][0][7] + UP * 0.9], [0.27, 0.11], shade(BARK, 0.75), sides=3, tip=False)
    for path, rs in sorted(limbs[1:], key=lambda l: l[0][0].z - l[1][0])[: stems - 1]:
        far.limb([path[0], path[-1]], [rs[0], 0.06], shade(BARK, 0.7), sides=3, tip=False)
    print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
    save("trees", name, close=close, near=near, far=far)


if __name__ == "__main__":
    broadleaf("broadleaf", 3)
