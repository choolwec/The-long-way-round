"""Stop sign. It looks back along -x, towards the drivers it is for."""
from street_common import *

Z = 2.35


def sign(close):
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.36, close, 8 if close else 4, Z, 0.62)
    plate(m, poly(8, 0.44, math.pi / 8), [(1, WHITE), (0.925, RED)], at, thick=0.014)
    write(m, "STOP", 0.26, 0.135, 0.044, 0.042, -0.0175, at, WHITE, n=4 if close else 2)
    return finish(m, uneven=0.03)


far = Kit().tube((0.045, 0, 0), (0.045, 0, Z), 0.035, "metal", STEEL, sides=3, caps=False)
plate(far, poly(8, 0.44, math.pi / 8), [(1, shade(RED, 1.05))], (0, 0, Z), thick=0.02)
save("street", "street_stop", close=sign(True), near=sign(False), far=far)
