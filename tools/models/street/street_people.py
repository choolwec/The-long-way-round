"""Two traders, who belong to the kiosk and to the umbrella table. They are part of those models, so they never walk."""
from street_common import *


def oval(cx, cy, z, rx, ry, n, turn=0.0):
    return [(cx + rx * math.cos(i / n * math.tau), cy + ry * math.sin(i / n * math.tau), z) for i in range(n)]


def body(m, rings, col, n, mat="matte"):
    return m.loft([oval(x, y, z, rx, ry, n) for x, y, z, rx, ry in rings], mat, col)


def head(m, x, y, z, skin, n, scarf=None, hair=0x1d1715):
    """Head with its chin at z, looking along +x."""
    body(m, [(x, y, z - 0.07, 0.05, 0.05), (x + 0.005, y, z + 0.01, 0.05, 0.05)], skin, n)
    body(m, [(x + 0.03, y, z - 0.005, 0.03, 0.035), (x + 0.02, y, z + 0.03, 0.075, 0.062), (x + 0.012, y, z + 0.1, 0.095, 0.075), (x + 0.005, y, z + 0.17, 0.09, 0.075), (x, y, z + 0.225, 0.045, 0.04)], skin, n)
    c = scarf or hair
    k = 1.0 if scarf else 0.93
    body(m, [(x - 0.03, y, z + 0.07, 0.085 * k, 0.088 * k), (x - 0.02, y, z + 0.13, 0.105 * k, 0.092 * k), (x - 0.015, y, z + 0.2, 0.095 * k, 0.085 * k), (x - 0.03, y, z + 0.255 * (1 if scarf else 0.96), 0.045, 0.045)], c, n)
    if scarf:
        body(m, [(x - 0.12, y, z + 0.1, 0.02, 0.03), (x - 0.135, y, z + 0.14, 0.045, 0.05), (x - 0.12, y, z + 0.18, 0.02, 0.03)], shade(scarf, 0.85), max(5, n // 2))


def seated():
    """A woman on a stool, in a wrapped cloth and a scarf. The seat is at the origin, 0.44 m up."""
    m = Kit()
    n = 12
    skin, blouse, wrap = 0x6a4631, 0xe9e2d0, 0xb5452f
    # The cloth over the lap and down to the shins.
    m.loft([[(0.36, 0.17 * math.cos(a), 0.1 + 0.05 * math.sin(a)) for a in [i / n * math.tau for i in range(n)]],
            [(0.4, 0.19 * math.cos(a), 0.36 + 0.09 * math.sin(a)) for a in [i / n * math.tau for i in range(n)]],
            [(0.33, 0.2 * math.cos(a), 0.51 + 0.085 * math.sin(a)) for a in [i / n * math.tau for i in range(n)]],
            [(0.0, 0.2 * math.cos(a), 0.55 + 0.11 * math.sin(a)) for a in [i / n * math.tau for i in range(n)]],
            [(-0.13, 0.15 * math.cos(a), 0.55 + 0.08 * math.sin(a)) for a in [i / n * math.tau for i in range(n)]]], "matte", wrap)
    # A printed border on the cloth, and sandals.
    m.loft([[(0.362 + k * 0.012, 0.178 * math.cos(a), 0.13 + k * 0.06 + 0.055 * math.sin(a)) for a in [i / n * math.tau for i in range(n)]] for k in (0, 1)], "matte", 0xe3b23c, caps=False)
    for y in (0.08, -0.08):
        m.tube((0.37, y, 0.02), (0.37, y, 0.16), 0.035, "matte", skin, sides=8)
        m.box((0.42, y, 0.03), (0.2, 0.075, 0.05), "matte", 0x3a2c22, bevel=0.012, steps=1)
    body(m, [(-0.02, 0, 0.56, 0.13, 0.17), (-0.03, 0, 0.72, 0.115, 0.15), (0.0, 0, 0.9, 0.12, 0.175), (-0.01, 0, 1.0, 0.085, 0.15), (-0.01, 0, 1.03, 0.05, 0.06)], blouse, n)
    for s in (1, -1):
        m.sweep([(-0.01, 0.17 * s, 0.97), (0.02, 0.235 * s, 0.78), (0.1, 0.24 * s, 0.7)], [0.055, 0.05, 0.045], "matte", blouse, sides=8)
        m.sweep([(0.1, 0.24 * s, 0.7), (0.24, 0.15 * s, 0.66), (0.3, 0.08 * s, 0.65)], [0.036, 0.03, 0.034], "matte", skin, sides=8)
    head(m, 0.0, 0, 1.11, skin, 14, scarf=0xd9992b)
    return m


def standing():
    """A man behind a counter: only what is seen above it. The floor is at the origin."""
    m = Kit()
    n = 12
    skin, shirt = 0x5f3f2c, 0x3d6f8f
    body(m, [(0, 0, 0.85, 0.12, 0.16), (0, 0, 1.1, 0.125, 0.18), (0.01, 0, 1.32, 0.125, 0.205), (0.0, 0, 1.44, 0.08, 0.17), (0, 0, 1.48, 0.05, 0.06)], shirt, n)
    for s in (1, -1):
        m.sweep([(0.0, 0.2 * s, 1.4), (0.05, 0.26 * s, 1.24), (0.12, 0.27 * s, 1.17)], [0.06, 0.055, 0.05], "matte", shirt, sides=8)
        m.sweep([(0.12, 0.27 * s, 1.17), (0.26, 0.2 * s, 1.11), (0.34, 0.14 * s, 1.1)], [0.038, 0.032, 0.036], "matte", skin, sides=8)
    head(m, 0.02, 0, 1.55, skin, 14)
    return m


def plain_figure(m, x, y, z, shirt, skin, hair, n=5):
    """Shoulders and head for the lighter copies; the waist is at z."""
    m.lathe([(0.17, z), (0.19, z + 0.36), (0.06, z + 0.48)], "matte", shirt, at=(x, y, 0), sides=n)
    m.lathe([(0.075, z + 0.46), (0.1, z + 0.66)], "matte", skin, at=(x + 0.01, y, 0), sides=n)
    return m.lathe([(0.12, z + 0.62), (0.1, z + 0.74), (0, z + 0.79)], "matte", hair, at=(x - 0.02, y, 0), sides=n)
