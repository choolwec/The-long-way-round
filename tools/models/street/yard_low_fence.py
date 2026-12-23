"""3 m of low fence with rounded bars, for playgrounds and parks. Long along y; takes the colour given by the game."""
from yard_common import *


def build(q):
    m = Kit()
    if q == 0:
        rail(m, -1.5, 1.5, 0.95, 0.12, "body", 0xf0f0f0)
        for y in (0, 1.5):
            strip(m, (0, y, 0), (0, y, 0.98), 0.14, "body", 0xffffff, out=(1, 0.6, 0))
        return m
    r = (0.03, 0.026, 0.02)[q]
    for z in (0.18, 0.82):
        if q == 2:
            m.tube((0, -1.5, z), (0, 1.5, z), r, "body", 0xf0f0f0, sides=8, caps=False)
        else:
            strip(m, (0, -1.5, z), (0, 1.5, z), 0.06, "body", 0xf0f0f0, out=(1, 0, 0.5))
    m.tube((0, 1.5, 0), (0, 1.5, 0.98), r * 1.7, "body", 0xffffff, sides=(3, 3, 10)[q], caps=False)
    if q == 2:
        m.lathe([(0.05, 0.96), (0.06, 1.0), (0.04, 1.05), (0, 1.06)], "matte", 0xe2b12e, at=(0, 1.5, 0), sides=10)
    if q == 2:
        for i in range(12):
            y = -1.5 + (i + 0.5) * 0.25
            path = [(0, y - 0.08, 0.05), (0, y - 0.08, 0.9)] + [(0, y - 0.08 * math.cos(a), 0.9 + 0.08 * math.sin(a)) for a in (0.8, 1.57, 2.34)] + [(0, y + 0.08, 0.9), (0, y + 0.08, 0.05)]
            m.sweep(path, 0.011, "body", 0xffffff, sides=5)
    elif q:
        for i in range(5):
            y = -1.5 + (i + 0.5) * 0.6
            strip(m, (0, y, 0.05), (0, y, 0.98), 0.055, "body", 0xffffff, out=(1, 0, 0))
    else:
        for i in range(3):
            y = -1.5 + (i + 0.5) * 0.9
            strip(m, (0, y, 0.05), (0, y, 0.95), 0.1, "body", 0xffffff, out=(1, 0, 0))
    return m


finish("yard_low_fence", build, near=34, far=24, dust=0.3)
