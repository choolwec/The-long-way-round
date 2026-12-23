"""Tennis net, 14 m long along y, with posts and a white band on top."""
from yard_common import *

L = 6.6


def top(y):
    return 0.93 + 0.14 * (y / L) ** 2


def build(q):
    m = Kit()
    for s in (1, -1):
        m.tube((0, s * L, 0), (0, s * L, 1.12), 0.05, "matte", 0x2f6a4a, sides=(3, 6, 14)[q], caps=q > 0)
        if q == 2:
            m.box((0.06, s * L, 0.8), (0.06, 0.08, 0.14), "metal", STEEL, bevel=0.01)
    n = (4, 10, 20)[q]
    for i in range(n):
        y0, y1 = -L + 2 * L * i / n, -L + 2 * L * (i + 1) / n
        z0, z1 = top(y0), top(y1)
        m.face([(0.012, y0, z0 - 0.08), (0.012, y1, z1 - 0.08), (0.012, y1, z1), (0.012, y0, z0)], "matte", 0xf4f4ee, both=False)
        m.face([(-0.012, y1, z1 - 0.08), (-0.012, y0, z0 - 0.08), (-0.012, y0, z0), (-0.012, y1, z1)], "matte", 0xf4f4ee)
        if q:
            m.face([(-0.012, y0, z0), (0.012, y0, z0), (0.012, y1, z1), (-0.012, y1, z1)], "matte", 0xf4f4ee)
        for k in range((2, 6, 9)[q]):
            t = (k + 0.5) / (2, 6, 9)[q]
            strip(m, (0, y0, 0.06 + (z0 - 0.12) * t), (0, y1, 0.06 + (z1 - 0.12) * t), (0.06, 0.03, 0.01)[q], "matte", 0x2a332e, out=(1, 0, 0))
    k = (0, 66, 200)[q]
    for i in range(k):
        y = -L + 2 * L * (i + 0.5) / k
        strip(m, (0, y, 0.05), (0, y, top(y) - 0.08), (0, 0.022, 0.008)[q], "matte", 0x2a332e, out=(1, 0, 0))
    m.box((0.0, 0, 0.47), (0.03, 0.06, 0.9), "matte", 0xf4f4ee)
    return m


finish("yard_net", build, near=300, far=50, shadow=0.3, dust=0.2)
