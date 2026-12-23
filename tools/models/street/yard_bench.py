"""Park bench of timber slats on iron legs. It faces forward."""
from yard_common import *

IRON = 0x2f3a36


def build(q):
    m = Kit()
    lx = 1.8
    if q:
        n = 5 if q == 2 else 3
        for i in range(n):
            t = (i + 0.5) / n
            x = 0.24 - 0.44 * t
            z = 0.445 - 0.03 * math.sin(t * math.pi)
            slab(m, (x, 0, z), (0.44 / n * 0.8, lx, 0.035), "matte", shade(0x8c6a4a, 0.9 + 0.12 * ((i * 5) % 3) / 2), q, 0.008)
        n = 4 if q == 2 else 2
        for i in range(n):
            t = (i + 0.5) / n
            slab(m, (-0.225 - 0.13 * t, 0, 0.52 + 0.36 * t), (0.032, lx, 0.36 / n * 0.8), "matte", shade(0x8c6a4a, 0.88 + 0.12 * ((i * 7) % 3) / 2), q, 0.008, turn=(0, -0.33, 0))
        for y in (-0.72, 0, 0.72) if q == 2 else (-0.7, 0.7):
            if q == 2:
                m.sweep([(0.27, y, 0.0), (0.21, y, 0.2), (0.22, y, 0.42), (0, y, 0.405), (-0.2, y, 0.42), (-0.3, y, 0.66), (-0.38, y, 0.93)], 0.021, "metal", IRON, sides=6)
                m.sweep([(-0.3, y, 0.0), (-0.2, y, 0.2), (-0.17, y, 0.42)], 0.021, "metal", IRON, sides=6)
                for x in (0.27, -0.3):
                    m.box((x, y, 0.01), (0.1, 0.07, 0.02), "metal", IRON)
                if y:
                    m.sweep([(-0.265, y, 0.64), (-0.1, y, 0.68), (0.12, y, 0.67), (0.24, y, 0.61), (0.22, y, 0.42)], 0.018, "metal", IRON, sides=6)
            else:
                rod(m, (0.25, y, 0), (0.2, y, 0.43), 0.03, "metal", IRON, q, sides=(3, 4, 6))
                rod(m, (-0.28, y, 0), (-0.18, y, 0.43), 0.03, "metal", IRON, q, sides=(3, 4, 6))
                rod(m, (-0.2, y, 0.42), (-0.38, y, 0.92), 0.025, "metal", IRON, q, sides=(3, 4, 6))
                rod(m, (-0.27, y, 0.65), (0.23, y, 0.64), 0.022, "metal", IRON, q, sides=(3, 4, 6))
    else:
        m.box((0.02, 0, 0.44), (0.46, lx, 0.05), "matte", 0x7d5f43)
        m.box((-0.3, 0, 0.7), (0.05, lx, 0.38), "matte", 0x7d5f43, turn=(0, -0.33, 0))
        for y in (-0.7, 0.7):
            m.box((0, y, 0.21), (0.5, 0.05, 0.42), "matte", IRON)
    return m


finish("yard_bench", build, foot=0.2, dust=0.4, patch=0.12, size=0.35)
