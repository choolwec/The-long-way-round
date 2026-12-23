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
            if q == 1:
                strip(m, (-0.225 - 0.13 * t, -lx / 2, 0.52 + 0.36 * t), (-0.225 - 0.13 * t, lx / 2, 0.52 + 0.36 * t), 0.15, "matte", shade(0x8c6a4a, 0.9 + 0.1 * i), out=(1, 0, 0.33))
                continue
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
                for u, v in (((0.25, 0), (0.2, 0.43)), ((-0.28, 0), (-0.18, 0.43)), ((-0.27, 0.65), (0.23, 0.64))):
                    strip(m, (u[0], y, u[1]), (v[0], y, v[1]), 0.06, "metal", IRON, out=(0, 1, 0))
    else:
        m.face([(-0.2, -lx / 2, 0.45), (0.25, -lx / 2, 0.45), (0.25, lx / 2, 0.45), (-0.2, lx / 2, 0.45)], "matte", 0x7d5f43)
        strip(m, (-0.3, -lx / 2, 0.7), (-0.3, lx / 2, 0.7), 0.38, "matte", 0x7d5f43, out=(1, 0, 0.33))
        for y in (-0.7, 0.7):
            strip(m, (-0.02, y, 0), (-0.02, y, 0.44), 0.3, "matte", IRON, out=(0, 1, 0))
    return m


finish("yard_bench", build, near=42, far=20, foot=0.2, dust=0.4, patch=0.12, size=0.35)
