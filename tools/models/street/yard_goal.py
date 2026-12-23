"""Football goal, 3.9 m wide, with a net. It stands on the line and faces forward."""
from yard_common import *

W, H, D = 1.95, 2.1, 1.25


def build(q):
    m = Kit()
    r = (0.06, 0.055, 0.05)[q]
    s = (4, 6, 14)[q]
    white = 0xf2f2ee
    for y in (W, -W):
        m.tube((0, y, 0), (0, y, H + r), r, "matte", white, sides=s, caps=q > 0)
        back = [(0, y, H), (-0.5, y, H - 0.02), (-D, y, 0.05)]
        for a, b in zip(back, back[1:]):
            m.tube(a, b, r * 0.45, "metal", 0xb9bcbe, sides=max(3, s // 2), caps=False)
        if q:
            m.tube((-D, y, 0.04), (0, y, 0.04), r * 0.45, "metal", 0xb9bcbe, sides=max(3, s // 2), caps=False)
    m.tube((0, -W, H), (0, W, H), r, "matte", white, sides=s, caps=False)
    m.tube((-0.5, -W, H - 0.02), (-0.5, W, H - 0.02), r * 0.45, "metal", 0xb9bcbe, sides=3 if q < 2 else 7, caps=False)
    m.tube((-D, -W, 0.05), (-D, W, 0.05), r * 0.45, "metal", 0xb9bcbe, sides=3 if q < 2 else 7, caps=False)
    # The net: thin cords, seen from both sides. It bulges a little.
    step = (0.98, 0.39, 0.195)[q]
    wide = (0.03, 0.026, 0.009)[q]
    cord = 0xe9ebe6
    nx = round(2 * W / step)
    prof = [(-0.0, H), (-0.5, H - 0.03), (-0.5 - 0.18, H * 0.72), (-0.5 - 0.42, H * 0.36), (-D, 0.05)] if q else [(0, H), (-0.5, H), (-D, 0.05)]
    for i in range(nx + 1):
        y = -W + 2 * W * i / nx
        for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
            strip(m, (x0, y, z0), (x1, y, z1), wide, "matte", cord, out=(-1, 0, 0.8))
    if q:
        length = [math.dist(a, b) for a, b in zip(prof, prof[1:])]
        total = sum(length)
        k = round(total / step)
        for i in range(1, k):
            t = total * i / k
            for (a, b), ln in zip(zip(prof, prof[1:]), length):
                if t <= ln:
                    x, z = a[0] + (b[0] - a[0]) * t / ln, a[1] + (b[1] - a[1]) * t / ln
                    break
                t -= ln
            strip(m, (x, -W, z), (x, W, z), wide, "matte", cord, out=(-1, 0, 0.8))
            # Sides.
            for y in (W, -W):
                strip(m, (0, y, z), (x, y, z), wide, "matte", cord, out=(0, 1, 0))
        for i in range(1, round(D / step)):
            x = -i * step
            z = H if x > -0.5 else H - (H - 0.05) * (-x - 0.5) / (D - 0.5)
            for y in (W, -W):
                strip(m, (x, y, 0.04), (x, y, z), wide, "matte", cord, out=(0, 1, 0))
    disc(m, (0.35, 0, 0.012), 0.6, 1.0, "dirt", 0x8a7048, 18 if q else 7, 0.25)
    return m


finish("yard_goal", build, near=190, far=70, shadow=0.35, dust=0.3)
