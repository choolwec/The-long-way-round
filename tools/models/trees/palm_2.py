"""A fan palm, as along the Zambezi: a grey trunk, thicker in the middle, and a round head of stiff fans on long stalks, with a skirt of dead ones."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from palm import *

GREY, BLUE, DARK, PALE, STRAW = 0x968c80, 0x6a8c5c, 0x3c5436, 0xa4be84, 0xa58c5a


def fan(m, root, a, rise, stalk, wide, fingers, colours, rnd, thick=0.022, both=0.62):
    """One leaf: a stalk, and fingers spread from its end like a hand, folded a little along the middle."""
    inner, outer, rod = colours
    d = Vector((math.cos(a), math.sin(a), 0))
    s = Vector((-d.y, d.x, 0))
    u = (d * math.cos(math.radians(rise)) + UP * math.sin(math.radians(rise))).normalized()
    hub = root + u * stalk - UP * 0.06 * stalk
    if thick:
        m.limb([root, root + u * stalk * 0.55, hub], [thick * 1.5, thick, thick * 0.8], rod, sides=3, mat="leaf", tip=False)
    # The hand droops from the stalk.
    v = (u - UP * rnd.uniform(0.25, 0.55)).normalized()
    nn = v.cross(s).normalized()
    nn = nn if nn.z > 0 else -nn
    if fingers == 1:
        # From far away a leaf is one four-cornered face.
        a, b, c = v * wide, s * wide * 0.86, nn * 0.2 * wide
        m.poly([hub - a * 0.45, hub - b + a * 0.12 - c, hub + a * 0.95, hub + b + a * 0.12 - c], [inner, outer, outer, outer], (nn * 0.55 + UP * 0.45).normalized(), both=both)
        return
    for i in range(fingers):
        g = (i / (fingers - 1) - 0.5) * math.radians(265)
        axis = (v * math.cos(g) + s * math.sin(g) - nn * 0.22 * abs(math.sin(g))).normalized()
        side = nn.cross(axis).normalized()
        c, k = rnd.uniform(0.88, 1.12), wide * (1 - 0.24 * abs(g) / 2.3) * rnd.uniform(0.92, 1.06)
        broad = k * math.radians(265) / (fingers - 1) * 0.72
        n = (nn * 0.55 + UP * 0.35 + axis * 0.3).normalized()
        if thick:
            m.leaflet(hub, axis, side, k, broad, n, shade(inner, c), shade(outer, c), fold=0.2, bend=0.16, at=0.62, both=both)
        else:
            p, q = hub + axis * k * 0.55, side * broad * 0.56
            m.poly([hub, p + q, hub + axis * k, p - q][:: 1 if side.cross(axis).dot(nn) > 0 else -1], [shade(inner, c), shade(outer, c), shade(outer, c * 1.1), shade(outer, c)], n, both=both)


def shade3(t):
    g = mix(BLUE, 0x94944e, 0.5 * clamp((t - 0.72) / 0.28))
    return shade(mix(DARK, g, 0.4), 1.0 - 0.12 * t), mix(g, PALE, 0.55 * (1 - t)), mix(g, 0xb0a468, 0.5)


def level(count, fingers, sides, rings, thick, dead, seed=8, height=6.3, lean=-0.3, stalk=1.15, wide=1.15):
    rnd = random.Random(seed)
    m = Tree()
    top = bole(m, height, lean, 0.17, 0.13, sides, rings, col=GREY, belly=0.05)
    if sides > 3:
        m.limb([top - UP * 0.35, top + UP * 0.05, top + UP * 0.35], [0.14, 0.22, 0.06], lambda p, t: shade(STRAW, 0.6 + 0.3 * t), sides=sides, mat="leaf")
    for a, rise, t, turn, k in crown(random.Random(seed + 1), count, high=80, low=-28):
        fan(m, top + UP * (0.25 - 0.25 * t), a, rise, stalk * k * (0.85 + 0.15 * t), wide * k, fingers, shade3(t), rnd, thick)
    for i in range(dead):
        c = rnd.uniform(0.8, 1.1)
        fan(m, top - UP * 0.1, i / dead * math.tau + rnd.uniform(-0.3, 0.3), -66, stalk * 0.62, wide * 0.72, max(4, fingers // 2), (shade(STRAW, 0.55 * c), shade(STRAW, c), shade(STRAW, 0.8)), rnd, thick)
    return m


if __name__ == "__main__":
    close = level(22, 15, 10, 30, 0.022, 7).occlude(0.45, reach=0.9, rays=20)
    near = level(15, 9, 5, 4, 0, 4, wide=1.2).occlude(0.35, reach=0.9, rays=20).paint(lambda p, n, c, k: shade(c, 0.84))
    far = level(14, 1, 3, 1, 0, 0, wide=1.2).paint(lambda p, n, c, k: shade(c, 0.77))
    print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
    save("trees", "palm_2", close=close, near=near, far=far)
