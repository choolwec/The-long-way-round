"""3 m of chain-link fence, 2 m high, long along y."""
from yard_common import *


def build(q):
    m = Kit()
    H = 2.0
    r = (0.035, 0.032, 0.028)[q]
    m.tube((0, 1.5, 0), (0, 1.5, H + 0.05), r * 1.35, "metal", GALV, sides=(3, 5, 10)[q], caps=False)
    m.tube((0, -1.5, H - 0.03), (0, 1.5, H - 0.03), r, "metal", GALV, sides=(3, 4, 8)[q], caps=False)
    if q == 2:
        m.lathe([(0.04, H + 0.04), (0.045, H + 0.06), (0.03, H + 0.09), (0, H + 0.1)], "metal", GALV, at=(0, 1.5, 0), sides=10)
        for z in (0.08, 1.0):
            m.tube((0, -1.5, z), (0, 1.5, z), 0.004, "metal", GALV, sides=3, caps=False)
    step = (0.75, 0.3, 0.13)[q]
    wide = (0.03, 0.018, 0.007)[q]
    c = 0x8f9698
    z0, z1 = 0.05, H - 0.05
    h = z1 - z0
    n = int((3 + h) / step) + 1
    for i in range(n):
        o = -1.5 - h + (i + 0.5) * step
        for s in (1, -1):
            # A wire from (o, bottom) to (o + h, top), cut off at the ends of the piece.
            y0, y1 = max(o, -1.5), min(o + h, 1.5)
            if y1 <= y0:
                continue
            a, b = (0, s * y0, z0 + (y0 - o)), (0, s * y1, z0 + (y1 - o))
            strip(m, a, b, wide, "metal", c, out=(1, 0, 0))
    return m


finish("yard_mesh_fence", build, shadow=0.2, dust=0.35, rust=0.35)
