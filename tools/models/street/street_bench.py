"""Bench with cast ends and timber slats, 1.8 m along y. It looks along +x."""
from street_common import *

WOOD, IRON = 0xa5784c, 0x33363a


def bench():
    m = Kit()
    for y in (-0.78, 0.0, 0.78):
        for path in ([(0.24, y, 0.0), (0.21, y, 0.2), (0.24, y, 0.41), (0.05, y, 0.42), (-0.2, y, 0.4), (-0.27, y, 0.6), (-0.33, y, 0.86)], [(-0.3, y, 0.0), (-0.22, y, 0.2), (-0.2, y, 0.4)]):
            m.sweep(path, 0.022, "metal", IRON, sides=8)
        for x in (0.24, -0.3):
            m.box((x, y, 0.01), (0.1, 0.07, 0.02), "metal", IRON)
        if y:
            m.sweep([(-0.27, y, 0.63), (0.0, y, 0.66), (0.2, y, 0.62), (0.24, y, 0.41)], 0.018, "metal", IRON, sides=8)
    for i in range(5):
        m.box((0.22 - i * 0.095, 0, 0.45 - i * 0.004), (0.078, 1.8, 0.032), "matte", shade(WOOD, 0.93 + 0.05 * (i * 7 % 3)), bevel=0.008, steps=1)
    for i in range(3):
        m.box((-0.262 - i * 0.03, 0, 0.58 + i * 0.105), (0.03, 1.8, 0.085), "matte", shade(WOOD, 0.96 + 0.04 * (i % 2)), turn=(0, -0.27, 0), bevel=0.008, steps=1)
    return finish(m, earth=0.4, high=0.3, reach=0.5)


def light(slats):
    m = Kit()
    hull(m, (0.02, 0, 0.45), (0.46, 1.8, 0.04), "matte", WOOD)
    for z0, z1 in ((0.53, 0.67), (0.72, 0.86)) if slats else ((0.53, 0.86),):
        x = lambda z: -0.25 - (z - 0.53) * 0.28
        m.face([(x(z0), -0.9, z0), (x(z0), 0.9, z0), (x(z1), 0.9, z1), (x(z1), -0.9, z1)], "matte", WOOD, both=True)
    for y in (-0.78, 0.78):
        m.face([(-0.28, y, 0), (0.24, y, 0), (0.24, y, 0.43), (-0.28, y, 0.43)], "metal", IRON, both=True)
    return m


save("street", "street_bench", close=bench(), near=lite(light(True)), far=light(False))
