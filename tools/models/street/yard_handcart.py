"""Two-wheeled handcart with sacks and a crate, as porters push at a market; 2.6 m long. The box takes the colour given by the game."""
from yard_common import *


def build(q):
    m = Kit()
    wood = 0x9a7a4e
    slab(m, (0.1, 0, 0.66), (1.6, 0.95, 0.06), "body", 0xf4f4f4, q, 0.01)
    for s in (1, -1):
        if q:
            m.box((0.1, s * 0.47, 0.82), (1.6, 0.04, 0.26), "body", 0xffffff)
            rod(m, (0.9, s * 0.36, 0.6), (-1.35, s * 0.36, 0.86), 0.03, "matte", wood, q, sides=(3, 4, 7), caps=True)
            rod(m, (-0.55, s * 0.36, 0.7), (-0.6, s * 0.38, 0.0), 0.025, "matte", wood, q, sides=(3, 4, 7))
        else:
            strip(m, (0.9, s * 0.36, 0.66), (-1.35, s * 0.36, 0.86), 0.07, "matte", wood)
        n = (6, 8, 24)[q]
        if q < 2:
            m.lathe([(0.34, 0), (0, 0)], "matte", 0x2b2b2d, at=(0.3, s * 0.58, 0.34), turn=(-s * math.pi / 2, 0, 0), sides=(6, 10)[q])
            if q:
                m.lathe([(0.24, 0), (0, 0)], "matte", 0xa9a290, at=(0.3, s * 0.59, 0.34), turn=(-s * math.pi / 2, 0, 0), sides=6)
            continue
        w = Kit().lathe([(0.27, -0.04), (0.33, -0.045), (0.34, 0), (0.33, 0.045), (0.27, 0.04)] if q == 2 else [(0.27, 0.0), (0.34, -0.045), (0.34, 0.045), (0.27, 0.0)], "matte", 0x2b2b2d, sides=n)
        if q == 2:
            for i in range(6 if q == 2 else 4):
                a = i / (6 if q == 2 else 4) * math.tau
                w.tube((0.04 * math.cos(a), 0.04 * math.sin(a), 0), (0.29 * math.cos(a), 0.29 * math.sin(a), 0), 0.014, "metal", 0xb9bcbe, sides=4 if q == 2 else 3, caps=False)
        m.join(w, at=(0.3, s * 0.58, 0.34), turn=(math.pi / 2, 0, 0))
    if q == 2:
        m.tube((0.3, -0.6, 0.34), (0.3, 0.6, 0.34), 0.025, "metal", STEEL, sides=8)
    if q:
        m.box((0.9, 0, 0.82), (0.04, 0.95, 0.26), "body", 0xf0f0f0)
        m.box((0.3, 0, 0.5), (0.1, 0.7, 0.26), "matte", wood)
    # Load: sacks and a crate of oranges.
    for i, (x, y, z, t) in enumerate(((0.5, 0.2, 0.83, 0.1), (0.5, -0.22, 0.83, -0.1), (-0.05, 0.02, 0.84, 1.5), (0.45, 0.0, 1.07, 0.3))):
        if q:
            m.box((x, y, z), (0.75, 0.42, 0.24), "matte", (0xd6caac, 0xcbbd98, 0xddd2b8, 0xd0c4a4)[i], turn=(0, 0, t), bevel=0.09 if q == 2 else 0.07, steps=1)
    if q == 0:
        m.box((0.3, 0, 0.95), (1.1, 0.8, 0.45), "matte", 0xd6caac, top=(0.7, 0.7))
    if q:
        m.box((-0.45, 0, 0.8), (0.36, 0.7, 0.2), "matte", 0xb08d5c)
        heap(m, (-0.45, 0, 0.9), 0.17, 0.33, 0.14, q, "matte", 0xe08a2a, 3, 0.05, (0, 0, 16))
    return m


finish("yard_handcart", build, near=230, far=32, foot=0.2, dust=0.35)
