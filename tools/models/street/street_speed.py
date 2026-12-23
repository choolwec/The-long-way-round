"""Speed limit signs, one for each limit in the game, and a bare one. They look back along -x.
street_speed has no figure, for any other limit; street_speed_40 and the like are placed where the limit is known."""
from street_common import *

Z = 2.3
R = 0.4


def sign(figure):
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.3, 8, Z, 0.55)
    plate(m, poly(28, R), [(1, WHITE), (0.97, RED), (0.74, WHITE)], at, thick=0.014)
    if figure:
        w, h, line = (0.17, 0.32, 0.052) if len(figure) < 3 else (0.115, 0.27, 0.042)
        write(m, figure, h, w, 0.062, line, -0.0175, at, 0x1c1c1e, n=4)
    return finish(m, uneven=0.03)


def near(figure):
    m = Kit()
    at = (0, 0, Z)
    rod(m, (0.045, 0, 0), (0.045, 0, Z + 0.3), 0.036, "metal", STEEL)
    card(m, [(poly(12, R), RED), (poly(12, R * 0.74), WHITE)], at)
    if figure:
        w, h, line = (0.17, 0.31, 0.052) if len(figure) < 3 else (0.115, 0.27, 0.042)
        write(m, figure, h, w, 0.062, line, -0.024, at, 0x1c1c1e, n=0)
    return lite(m)


def far(figure):
    m = rod(Kit(), (0.045, 0, 0), (0.045, 0, Z), 0.036, "metal", STEEL)
    card(m, [(poly(8, R), RED), (poly(8, R * 0.72), WHITE)], (0, 0, Z))
    if figure:
        m.face([on_face(u, v, -0.026, (0, 0, Z)) for u, v in [(-0.17, -0.1), (0.17, -0.1), (0.17, 0.1), (-0.17, 0.1)]], "matte", 0x6a6a6a)
    return m


for figure in ["", "20", "30", "40", "50", "60", "70", "80", "100", "120"]:
    save("street", "street_speed" + ("_" + figure if figure else ""), close=sign(figure), near=near(figure), far=far(figure))
