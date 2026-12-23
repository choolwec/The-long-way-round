"""Keep left: a white arrow on blue, low on the nose of a traffic island. It looks back along -x."""
from street_common import *

Z = 1.02


def sign(close):
    m = Kit()
    at = (0, 0, Z)
    # A short striped post, so that the island is seen at night too.
    for i, c in enumerate([DARK, WHITE, DARK, WHITE]):
        m.lathe([(0.055, i * 0.15 + 0.03), (0.055, i * 0.15 + 0.18)], "matte", c, at=(0.06, 0, 0), sides=10 if close else 5)
    m.lathe([(0.055, 0.63), (0.055, Z + 0.24), (0, Z + 0.25)], "metal", STEEL, at=(0.06, 0, 0), sides=10 if close else 5)
    if close:
        m.lathe([(0.16, 0), (0.15, 0.03), (0.06, 0.05)], "matte", DARK, at=(0.06, 0, 0), sides=12)
    plate(m, poly(28 if close else 14, 0.33), [(1, WHITE), (0.94, BLUE)], at, thick=0.014)
    # The arrow points down and to the left.
    d = Vector((-1, -1)).normalized()
    s = Vector((-d.y, d.x))
    a, tip = d * -0.21, d * 0.225
    stroke(m, [a, d * 0.08], 0.085, -0.0175, at, "matte", WHITE)
    neck = d * 0.03
    m.face([on_face(*q, -0.018, at) for q in (tip, neck + s * 0.165, neck - s * 0.165)][:: 1], "matte", WHITE)
    return finish(m, uneven=0.03, high=0.3)


far = Kit().tube((0.06, 0, 0), (0.06, 0, Z), 0.05, "matte", 0x77787a, sides=3, caps=False)
plate(far, poly(8, 0.33), [(1, BLUE)], (0, 0, Z), thick=0.02)
stroke(far, [(0.14, 0.14), (-0.15, -0.15)], 0.13, -0.026, (0, 0, Z), "matte", WHITE)
save("street", "street_keep_left", close=sign(True), near=sign(False), far=far)
