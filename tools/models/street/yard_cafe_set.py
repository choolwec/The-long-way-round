"""Round pavement table with four chairs, cups and a bottle. The chairs take the colour given by the game."""
from yard_common import *

STEELS = 0x9aa0a2


def chair(q):
    m = Kit()
    if q == 2:
        m.lathe([(0, 0.44), (0.2, 0.44), (0.215, 0.452), (0.2, 0.468), (0, 0.468)], "body", 0xffffff, sides=16)
        for x, y in ((0.15, 0.15), (0.15, -0.15)):
            m.tube((x, y, 0.45), (x * 1.35, y * 1.3, 0), 0.012, "metal", STEELS, sides=6)
        for y in (1, -1):
            m.sweep([(-0.24, y * 0.2, 0), (-0.17, y * 0.17, 0.45), (-0.22, y * 0.18, 0.7), (-0.27, y * 0.15, 0.86)], 0.012, "metal", STEELS, sides=6)
        rings = []
        for i in range(7):
            t = i / 6 * 2 - 1
            x, y = -0.29 + 0.07 * t * t, t * 0.21
            h = 0.13 - 0.05 * t ** 4
            rings.append([(x - 0.008, y, 0.77 - h), (x + 0.012, y, 0.77 - h), (x - 0.005, y, 0.77 + h), (x - 0.025, y, 0.77 + h)])
        m.loft(rings, "body", 0xffffff)
    elif q == 1:
        m.box((0, 0, 0.45), (0.38, 0.38, 0.035), "body", 0xffffff)
        m.box((-0.25, 0, 0.76), (0.03, 0.4, 0.24), "body", 0xffffff, turn=(0, -0.12, 0))
        for x, y in ((0.17, 0.17), (0.17, -0.17)):
            m.tube((x, y, 0.44), (x * 1.2, y * 1.2, 0), 0.015, "metal", STEELS, sides=3, caps=False)
        for y in (0.17, -0.17):
            m.tube((-0.18, y, 0.44), (-0.22, y, 0), 0.015, "metal", STEELS, sides=3, caps=False)
            m.tube((-0.18, y, 0.44), (-0.25, y, 0.8), 0.015, "metal", STEELS, sides=3, caps=False)
    else:
        m.face([(0.19, 0.19, 0.45), (-0.19, 0.19, 0.45), (-0.19, -0.19, 0.45), (0.19, -0.19, 0.45)], "body", 0xf0f0f0)
        m.face([(-0.2, 0.19, 0.45), (-0.27, 0.19, 0.88), (-0.27, -0.19, 0.88), (-0.2, -0.19, 0.45)], "body", 0xf0f0f0, both=True)
    return m


def build(q):
    m = Kit()
    n = (6, 8, 32)[q]
    if q:
        m.lathe([(0, 0.70), (0.42, 0.705), (0.45, 0.72), (0.45, 0.738), (0.43, 0.748), (0, 0.748)] if q == 2 else [(0, 0.70), (0.45, 0.71), (0.45, 0.748), (0, 0.748)], "matte", 0xe9e4d6, sides=n)
        m.lathe([(0.27, 0), (0.27, 0.02), (0.06, 0.07), (0.035, 0.12), (0.03, 0.62), (0.12, 0.70)] if q == 2 else [(0.26, 0), (0.24, 0.03), (0.035, 0.08), (0.035, 0.7)], "metal", 0x565b5e, sides=max(6, n // 2))
        for x, y, c in ((0.2, 0.14, 0xf4f1e8), (-0.22, 0.1, 0xf4f1e8), (-0.05, -0.25, 0xf4f1e8)):
            if q == 2:
                m.lathe([(0.0, 0.749), (0.05, 0.752), (0.065, 0.76), (0, 0.757)], "matte", c, at=(x, y, 0), sides=12)
                m.lathe([(0.02, 0.757), (0.034, 0.80), (0.036, 0.815), (0.03, 0.815), (0.028, 0.805), (0, 0.805)], "matte", c, at=(x, y, 0), sides=10)
        m.tube((0.05, -0.02, 0.748), (0.05, -0.02, 0.88), 0.035, "glass", 0x2c5a34, sides=8 if q == 2 else 5)
        m.tube((0.05, -0.02, 0.88), (0.05, -0.02, 0.98), 0.03, "glass", 0x2c5a34, sides=8 if q == 2 else 5, r2=0.012)
    else:
        m.lathe([(0.45, 0.72), (0, 0.748)], "matte", 0xe9e4d6, sides=n)
        m.tube((0, 0, 0), (0, 0, 0.72), 0.06, "matte", 0x565b5e, sides=3, caps=False)
    c = chair(q)
    for k, (a, r) in enumerate(((0.75, 0.74), (2.45, 0.82), (3.95, 0.72), (5.45, 0.9))):
        m.join(c, at=(r * math.cos(a), r * math.sin(a), 0), turn=(0, 0, a + math.pi + (0.25, -0.3, 0.12, 0.5)[k]))
    return m


finish("yard_cafe_set", build, near=185, far=40, foot=0.15, dust=0.3, patch=0.05)
