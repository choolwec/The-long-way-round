"""Two more signs. They look back along -x.
street_chevron   the board on the island of a roundabout, opposite each road that comes in: arrows to the left
street_crossing  a warning triangle with a walking figure, before a crossing without lights"""
from street_common import *


def chevron(level):
    m = Kit()
    c = level == "close"
    at = (0, 0, 0.78)
    W, H = 1.8, 0.56
    for y in (-0.62, 0.62):
        if level == "far":
            m.box((0.05, y, 0.3), (0.07, 0.07, 0.6), "metal", STEEL)
        else:
            post(m, 1.0, 0.034, sides=8 if c else 4, at=(0.05, y))
    out = rounded([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], 0.05, 3) if c else [(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)]
    if level == "far":
        plate(m, out, [(1, 0x1f2123)], at, thick=0.02)
    else:
        plate(m, out, [(1, WHITE), (0.955, 0x1f2123)], at, thick=0.014)
    for i in range(3):
        u = 0.52 - i * 0.54
        x = -0.018 if level != "far" else -0.03
        half, wide = 0.2, 0.2
        tip = u - 0.17
        # Each arrow head is two slanted bars that point to the left.
        for s in (1, -1):
            q = [(tip, 0), (tip + wide, 0), (tip + 0.17 + wide, half * s), (tip + 0.17, half * s)]
            m.face([on_face(a, b, x, at) for a, b in (q if s > 0 else q[::-1])], "matte", 0xf2efe6)
    return m if level == "far" else finish(m, uneven=0.03)


Z = 2.35
SHAPE = [(0.52 * math.cos(math.radians(a)), 0.52 * math.sin(math.radians(a)) - 0.06) for a in (90, 210, 330)]


def crossing(close):
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.3, close, 8 if close else 4, Z - 0.05, 0.4)
    out = rounded(SHAPE, 0.05, 4 if close else 2)
    mid = -0.06
    plate(m, [(u, v - mid) for u, v in out], [(1, WHITE), (0.965, RED), (0.68, WHITE)], (0, 0, Z + mid), thick=0.014)
    ink = 0x1c1c1e
    x = -0.0175
    head = [(0.012 + 0.037 * math.cos(i / 10 * math.tau), 0.1 + 0.037 * math.sin(i / 10 * math.tau)) for i in range(10)] if close else [(0.05, 0.1), (0.012, 0.14), (-0.025, 0.1), (0.012, 0.06)]
    m.face([on_face(u, v, x, at) for u, v in head], "matte", ink)
    for path, w in (([(0.012, 0.055), (0.02, -0.07)], 0.062), ([(0.02, -0.06), (-0.03, -0.14), (-0.08, -0.215)], 0.034), ([(0.02, -0.06), (0.065, -0.135), (0.075, -0.215)], 0.034), ([(0.0, 0.035), (-0.07, -0.03)], 0.026), ([(0.03, 0.035), (0.08, -0.04)], 0.026)):
        stroke(m, path, w, x, at, "matte", ink)
    return finish(m, uneven=0.03)


save("street", "street_chevron", close=chevron("close"), near=chevron("near"), far=chevron("far"))
far = Kit().tube((0.045, 0, 0), (0.045, 0, Z), 0.035, "metal", STEEL, sides=3, caps=False)
plate(far, [(u, v + 0.06) for u, v in SHAPE], [(1, RED), (0.62, WHITE)], (0, 0, Z - 0.06), thick=0.02)
far.face([on_face(u, v, -0.026, (0, 0, Z)) for u, v in [(-0.035, -0.2), (0.045, -0.2), (0.045, 0.1), (-0.035, 0.1)]], "matte", 0x3a3a3c)
save("street", "street_crossing", close=crossing(True), near=crossing(False), far=far)
