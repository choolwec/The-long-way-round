"""Stop sign. It looks back along -x, towards the drivers it is for."""
from street_common import *

Z = 2.35


def sign():
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.36, 8, Z, 0.62)
    plate(m, poly(8, 0.44, math.pi / 8), [(1, WHITE), (0.925, RED)], at, thick=0.014)
    write(m, "STOP", 0.26, 0.135, 0.044, 0.042, -0.0175, at, WHITE, n=4)
    return finish(m, uneven=0.03)


def near():
    m = Kit()
    at = (0, 0, Z)
    rod(m, (0.045, 0, 0), (0.045, 0, Z + 0.36), 0.036, "metal", STEEL)
    out = poly(8, 0.44, math.pi / 8)
    card(m, [(out, WHITE), (scaled(out, 0.925), RED)], at)
    write(m, "STOP", 0.25, 0.135, 0.044, 0.045, -0.024, at, WHITE, n=0)
    return lite(m)


far = rod(Kit(), (0.045, 0, 0), (0.045, 0, Z), 0.036, "metal", STEEL)
card(far, [(poly(8, 0.44, math.pi / 8), shade(RED, 1.05)), ([(-0.33, -0.07), (0.33, -0.07), (0.33, 0.07), (-0.33, 0.07)], WHITE)], (0, 0, Z))
save("street", "street_stop", close=sign(), near=near(), far=far)
