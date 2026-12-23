"""Large letters on a frame for a roof, lit at night: the word HOTEL, 16 m wide and 5 m high. They look to +x."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


# Each stroke from (along, up) to (along, up), in a field one wide and one high.
STROKES = {
    "H": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 0.5), (1, 0.5))],
    "O": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 0), (1, 0)), ((0, 1), (1, 1))],
    "T": [((0.5, 0), (0.5, 1)), ((0, 1), (1, 1))],
    "E": [((0, 0), (0, 1)), ((0, 0), (1, 0)), ((0, 0.5), (0.8, 0.5)), ((0, 1), (1, 1))],
    "L": [((0, 0), (0, 1)), ((0, 0), (1, 0))],
    "B": [((0, 0), (0, 1)), ((0.92, 0), (0.92, 1)), ((0, 0), (0.9, 0)), ((0, 0.5), (0.9, 0.5)), ((0, 1), (0.9, 1))],
    "A": [((0, 0), (0.5, 1)), ((1, 0), (0.5, 1)), ((0.25, 0.35), (0.75, 0.35))],
    "N": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 1), (1, 0))],
    "K": [((0, 0), (0, 1)), ((0, 0.4), (1, 1)), ((0.25, 0.55), (1, 0))],
}
Z0, H, T = 1.3, 3.4, 0.62


def word(m, text, y0, wide, gap, level, col):
    """Letters from y0 on. Level 0 has boxes with a pale rim, 1 has plain fronts and backs, 2 is the same with nothing behind."""
    for n, c in enumerate(text):
        at = y0 + n * (wide + gap)
        for i, ((a0, b0), (a1, b1)) in enumerate(STROKES[c]):
            p, q = Vector((0.3, at + a0 * wide, Z0 + b0 * H)), Vector((0.3, at + a1 * wide, Z0 + b1 * H))
            d = (q - p).normalized() * T / 2
            p, q = p - d, q + d
            s = Vector((1, 0, 0)).cross(d).normalized() * T / 2
            out = Vector((0.004 * (i + 1), 0, 0))
            m.face([x + out for x in (p - s, q - s, q + s, p + s)], "lamp", col)
            back = Vector((0.36 if level == 0 else 0.12, 0, 0))
            m.face([x - back - out for x in (p + s, q + s, q - s, p - s)], "metal", 0x8a8f92)
            if level == 0:
                r = [x + Vector((-0.02, 0, 0)) for x in (p - s * 1.12, q - s * 1.12, q + s * 1.12, p + s * 1.12)]
                m.loft([[x - back for x in r], r], "metal", 0xe4e6e4)


def frame(m, half, level):
    if level == 2:
        for y in (-half + 0.3, half - 0.3):
            strip(m, (-0.3, y, 3.8), (-2.2, y, 0.1), 0.3, "metal", 0x6f767a)
        return
    for z in (Z0 - 0.35, Z0 + H * 0.5):
        slab(m, (-0.3, -0.12), (-half, half), (z - 0.09, z + 0.09), "metal", 0x6f767a, "" if level == 0 else "blr")
    n = 6 if level == 0 else 4
    for i in range(n):
        y = -half + 0.3 + i * (2 * half - 0.6) / (n - 1)
        if level == 0:
            m.box((-0.3, y, 2.4), (0.16, 0.16, 4.8), "metal", 0x6f767a)
            m.tube((-0.3, y, 3.8), (-2.2, y, 0.1), 0.07, "metal", 0x6f767a, sides=6)
            m.box((-1.2, y, 0.08), (2.6, 0.34, 0.16), "concrete", 0x9c968c)
        else:
            strip(m, (-0.3, y, 0), (-0.3, y, 4.8), 0.18, "metal", 0x6f767a)
            strip(m, (-0.3, y, 3.8), (-2.2, y, 0.1), 0.14, "metal", 0x6f767a)


def build(level):
    m = Kit()
    frame(m, 7.9, level)
    word(m, "HOTEL", -7.4, 2.0, 1.2, level, 0xf0dcae)
    return m


if __name__ == "__main__":
    save("buildings", "centre_sign", close=build(0), near=build(1), far=build(2))
