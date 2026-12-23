"""Give way sign: a triangle on its point. It looks back along -x."""
from street_common import *

Z = 2.35
SHAPE = [(0.55 * math.cos(math.radians(a)), 0.55 * math.sin(math.radians(a))) for a in (-90, 30, 150)]


def sign(close):
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.24, close, 8 if close else 4, Z + 0.06, 0.4)
    plate(m, rounded(SHAPE, 0.05, 4 if close else 2), [(1, WHITE), (0.965, RED), (0.62, WHITE)], at, thick=0.014)
    return finish(m, uneven=0.03)


far = Kit().tube((0.045, 0, 0), (0.045, 0, Z), 0.035, "metal", STEEL, sides=3, caps=False)
plate(far, SHAPE, [(1, RED), (0.6, WHITE)], (0, 0, Z), thick=0.02)
save("street", "street_give_way", close=sign(True), near=sign(False), far=far)
