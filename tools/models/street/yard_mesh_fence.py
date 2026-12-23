"""3 m of chain-link fence, 2 m high, long along y."""
from yard_common import *


def build(q):
    m = Kit()
    H = 2.0
    if q == 0:
        rail(m, -1.5, 1.5, H, 0.09, "metal", GALV)
        strip(m, (0, 1.5, 0), (0, 1.5, H + 0.05), 0.1, "metal", GALV, out=(1, 0.6, 0))
        strip(m, (0, -1.5, 0.1), (0, 1.5, H - 0.1), 0.05, "metal", 0x8f9698, out=(1, 0, 0))
        return m
    r = (0.035, 0.032, 0.028)[q]
    m.tube((0, 1.5, 0), (0, 1.5, H + 0.05), r * 1.35, "metal", GALV, sides=(3, 3, 10)[q], caps=False)
    if q:
        m.tube((0, -1.5, H - 0.03), (0, 1.5, H - 0.03), r, "metal", GALV, sides=(3, 3, 8)[q], caps=False)
    else:
        strip(m, (0, -1.5, H - 0.03), (0, 1.5, H - 0.03), 0.06, "metal", GALV, out=(1, 0, 0.5))
    if q == 2:
        m.lathe([(0.04, H + 0.04), (0.045, H + 0.06), (0.03, H + 0.09), (0, H + 0.1)], "metal", GALV, at=(0, 1.5, 0), sides=10)
        for z in (0.08, 1.0):
            m.tube((0, -1.5, z), (0, 1.5, z), 0.004, "metal", GALV, sides=3, caps=False)
    if q == 0:
        # From afar: a bar below and two crossing wires.
        for u, v in (((0, -1.5, 0.08), (0, 1.5, 0.08)), ((0, -1.5, 0.08), (0, 1.5, H - 0.1)), ((0, 1.5, 0.08), (0, -1.5, H - 0.1))):
            strip(m, u, v, 0.04, "metal", 0x8f9698, out=(1, 0, 0))
        return m
    step = (0, 0.62, 0.13)[q]
    wide = (0, 0.028, 0.007)[q]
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


finish("yard_mesh_fence", build, near=76, far=30, shadow=0.2, dust=0.35, rust=0.35)
