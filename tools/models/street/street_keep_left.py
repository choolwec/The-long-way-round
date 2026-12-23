"""Keep left: a white arrow on blue, low on the nose of a traffic island. It looks back along -x."""
from street_common import *

Z = 1.02


def sign():
    m = Kit()
    at = (0, 0, Z)
    # A short striped post, so that the island is seen at night too.
    for i, c in enumerate([DARK, WHITE, DARK, WHITE]):
        m.lathe([(0.055, i * 0.15 + 0.03), (0.055, i * 0.15 + 0.18)], "matte", c, at=(0.06, 0, 0), sides=10)
    m.lathe([(0.055, 0.63), (0.055, Z + 0.24), (0, Z + 0.25)], "metal", STEEL, at=(0.06, 0, 0), sides=10)
    m.lathe([(0.16, 0), (0.15, 0.03), (0.06, 0.05)], "matte", DARK, at=(0.06, 0, 0), sides=12)
    plate(m, poly(28, 0.33), [(1, WHITE), (0.94, BLUE)], at, thick=0.014)
    # The arrow points down and to the left.
    d = Vector((-1, -1)).normalized()
    s = Vector((-d.y, d.x))
    a, tip = d * -0.21, d * 0.225
    stroke(m, [a, d * 0.08], 0.085, -0.0175, at, "matte", WHITE)
    neck = d * 0.03
    m.face([on_face(*q, -0.018, at) for q in (tip, neck + s * 0.165, neck - s * 0.165)][:: 1], "matte", WHITE)
    return finish(m, uneven=0.03, high=0.3)


def near():
    m = Kit()
    at = (0, 0, Z)
    for i, c in enumerate([DARK, WHITE, DARK]):
        rod(m, (0.06, 0, i * 0.2), (0.06, 0, i * 0.2 + 0.2), 0.062, "matte", c)
    rod(m, (0.06, 0, 0.6), (0.06, 0, Z + 0.24), 0.05, "metal", STEEL)
    card(m, [(poly(12, 0.33), WHITE), (poly(12, 0.31), BLUE)], at)
    d = Vector((-1, -1)).normalized()
    s = Vector((-d.y, d.x))
    stroke(m, [d * -0.21, d * 0.08], 0.085, -0.024, at, "matte", WHITE)
    m.face([on_face(*q, -0.024, at) for q in (d * 0.225, d * 0.03 + s * 0.165, d * 0.03 - s * 0.165)], "matte", WHITE)
    return lite(m)


far = rod(Kit(), (0.06, 0, 0), (0.06, 0, Z), 0.055, "matte", 0x77787a)
card(far, [(poly(8, 0.33), BLUE)], (0, 0, Z))
stroke(far, [(0.14, 0.14), (-0.15, -0.15)], 0.13, -0.026, (0, 0, Z), "matte", WHITE)
save("street", "street_keep_left", close=sign(), near=near(), far=far)
