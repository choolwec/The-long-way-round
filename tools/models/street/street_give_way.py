"""Give way sign: a triangle on its point. It looks back along -x."""
from street_common import *

Z = 2.35
SHAPE = [(0.55 * math.cos(math.radians(a)), 0.55 * math.sin(math.radians(a))) for a in (-90, 30, 150)]


def sign():
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.24, 8, Z + 0.06, 0.4)
    plate(m, rounded(SHAPE, 0.05, 4), [(1, WHITE), (0.965, RED), (0.62, WHITE)], at, thick=0.014)
    return finish(m, uneven=0.03)


def near():
    m = Kit()
    rod(m, (0.045, 0, 0), (0.045, 0, Z + 0.24), 0.036, "metal", STEEL)
    out = rounded(SHAPE, 0.05, 1)
    card(m, [(out, RED), (scaled(SHAPE, 0.6), WHITE)], (0, 0, Z))
    return lite(m)


far = rod(Kit(), (0.045, 0, 0), (0.045, 0, Z), 0.036, "metal", STEEL)
card(far, [(SHAPE, RED), (scaled(SHAPE, 0.6), WHITE)], (0, 0, Z))
save("street", "street_give_way", close=sign(), near=near(), far=far)
