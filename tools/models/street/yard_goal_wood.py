"""Home-made football goal of three rough poles, for a dirt pitch."""
from yard_common import *

W, H = 1.95, 2.05


def build(q):
    m = Kit()
    n = (4, 5, 10)[q]
    k = (1, 1, 7)[q]
    def pole(a, b, r, seed):
        a, b = Vector(a), Vector(b)
        pts = [a.lerp(b, i / k) + Vector((0.05 * bump((i, seed, 0), 0.8), 0.06 * bump((i, seed, 5), 0.8), 0.03 * bump((i, seed, 9), 0.8))) * (1 if 0 < i < k else 0) for i in range(k + 1)]
        if q:
            m.sweep(pts, [r * (1 if q == 2 else 1.3) * (1 + 0.15 * bump((i, seed, 3), 0.7)) for i in range(k + 1)], "matte", 0x9b8362, sides=n)
        else:
            m.tube(a, b, r, "matte", 0x9b8362, sides=n)
    pole((0, W, 0), (0.03, W - 0.04, H + 0.12), 0.06, 1)
    pole((0, -W, 0), (-0.04, -W + 0.02, H + 0.05), 0.065, 2)
    pole((0.02, -W - 0.22, H - 0.03), (0, W + 0.15, H + 0.02), 0.05, 3)
    if q == 2:
        # Lashings of old inner tube.
        for y in (W - 0.03, -W + 0.02):
            for i in range(3):
                m.tube((0.0, y - 0.09, H - 0.03 + 0.03 * i), (0.0, y + 0.09, H - 0.05 + 0.03 * i), 0.075, "matte", 0x2b2b2d, sides=8)
    if q:
        disc(m, (0.2, 0, 0.012), 0.45, 1.2, "dirt", 0x86633f, 18, 0.25)
    return m


finish("yard_goal_wood", build, near=90, far=32, shadow=0.35, dust=0.5, foot=0.4, patch=0.2, size=0.3)
