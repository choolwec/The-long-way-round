"""Bench with cast ends and timber slats, 1.8 m along y. It looks along +x."""
from street_common import *

WOOD, IRON = 0xa5784c, 0x33363a


def bench(close):
    m = Kit()
    if close:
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
    else:
        for y in (-0.78, 0.78):
            m.box((-0.02, y, 0.21), (0.44, 0.05, 0.42), "metal", IRON)
        for i in range(2):
            m.box((0.13 - i * 0.21, 0, 0.45), (0.19, 1.8, 0.035), "matte", WOOD)
        for i in range(2):
            m.box((-0.27 - i * 0.045, 0, 0.6 + i * 0.16), (0.03, 1.8, 0.13), "matte", WOOD, turn=(0, -0.27, 0))
    return finish(m, earth=0.4, high=0.3, reach=0.5)


far = Kit().box((0.02, 0, 0.45), (0.44, 1.8, 0.05), "matte", WOOD).box((-0.29, 0, 0.68), (0.05, 1.8, 0.32), "matte", WOOD, turn=(0, -0.27, 0))
far.box((0, 0.75, 0.21), (0.4, 0.05, 0.42), "metal", IRON).box((0, -0.75, 0.21), (0.4, 0.05, 0.42), "metal", IRON)
save("street", "street_bench", close=bench(True), near=bench(False), far=far)
