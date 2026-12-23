"""Two more signs. They look back along -x.
street_chevron   the board on the island of a roundabout, opposite each road that comes in: arrows to the left
street_crossing  a warning triangle with a walking figure, before a crossing without lights"""
from street_common import *


def chevron():
    m = Kit()
    at = (0, 0, 0.78)
    W, H = 1.8, 0.56
    for y in (-0.62, 0.62):
        post(m, 1.0, 0.034, sides=8, at=(0.05, y))
    out = rounded([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], 0.05, 3)
    plate(m, out, [(1, WHITE), (0.955, 0x1f2123)], at, thick=0.014)
    for i in range(3):
        u = 0.52 - i * 0.54
        x = -0.018
        half, wide = 0.2, 0.2
        tip = u - 0.17
        # Each arrow head is two slanted bars that point to the left.
        for s in (1, -1):
            q = [(tip, 0), (tip + wide, 0), (tip + 0.17 + wide, half * s), (tip + 0.17, half * s)]
            m.face([on_face(a, b, x, at) for a, b in (q if s > 0 else q[::-1])], "matte", 0xf2efe6)
    return finish(m, uneven=0.03)


Z = 2.35
SHAPE = [(0.52 * math.cos(math.radians(a)), 0.52 * math.sin(math.radians(a)) - 0.06) for a in (90, 210, 330)]


def crossing():
    m = Kit()
    at = (0, 0, Z)
    sign_post(m, Z + 0.3, 8, Z - 0.05, 0.4)
    out = rounded(SHAPE, 0.05, 4)
    mid = -0.06
    plate(m, [(u, v - mid) for u, v in out], [(1, WHITE), (0.965, RED), (0.68, WHITE)], (0, 0, Z + mid), thick=0.014)
    ink = 0x1c1c1e
    x = -0.0175
    head = [(0.012 + 0.037 * math.cos(i / 10 * math.tau), 0.1 + 0.037 * math.sin(i / 10 * math.tau)) for i in range(10)]
    m.face([on_face(u, v, x, at) for u, v in head], "matte", ink)
    for path, w in (([(0.012, 0.055), (0.02, -0.07)], 0.062), ([(0.02, -0.06), (-0.03, -0.14), (-0.08, -0.215)], 0.034), ([(0.02, -0.06), (0.065, -0.135), (0.075, -0.215)], 0.034), ([(0.0, 0.035), (-0.07, -0.03)], 0.026), ([(0.03, 0.035), (0.08, -0.04)], 0.026)):
        stroke(m, path, w, x, at, "matte", ink)
    return finish(m, uneven=0.03)


def light_chevron(foot):
    m = Kit()
    at = (0, 0, 0.78)
    for y in (-0.62, 0.62):
        if foot:
            rod(m, (0.05, y, 0), (0.05, y, 1.0), 0.036, "metal", STEEL)
        else:
            m.face([(0.02, y - 0.035, 0), (0.02, y + 0.035, 0), (0.02, y + 0.035, 0.55), (0.02, y - 0.035, 0.55)], "metal", STEEL, both=True)
    board = [(-0.9, -0.28), (0.9, -0.28), (0.9, 0.28), (-0.9, 0.28)]
    card(m, ([(board, WHITE)] if foot else []) + [([(u * 0.98, v * 0.93) for u, v in board], 0x1f2123)], at)
    for i in range(3):
        tip = 0.35 - i * 0.54
        for s in (1, -1):
            q = [(tip, 0), (tip + 0.2, 0), (tip + 0.37, 0.2 * s), (tip + 0.17, 0.2 * s)]
            m.face([on_face(a, b, -0.026, at) for a, b in (q if s > 0 else q[::-1])], "matte", 0xf2efe6)
    return m


def near_crossing():
    m = Kit()
    rod(m, (0.045, 0, 0), (0.045, 0, Z + 0.3), 0.036, "metal", STEEL)
    out = rounded(SHAPE, 0.05, 1)
    inner = [(u * 0.66, (v + 0.06) * 0.66 - 0.06) for u, v in SHAPE]
    at = (0, 0, Z)
    card(m, [(out, RED), (inner, WHITE)], at)
    ink = 0x1c1c1e
    m.face([on_face(u, v, -0.024, at) for u, v in [(0.05, 0.1), (0.012, 0.14), (-0.025, 0.1), (0.012, 0.06)]], "matte", ink)
    for path, w in (([(0.012, 0.055), (0.02, -0.07)], 0.062), ([(0.02, -0.06), (-0.08, -0.215)], 0.036), ([(0.02, -0.06), (0.075, -0.215)], 0.036), ([(0.0, 0.035), (-0.07, -0.03)], 0.026), ([(0.03, 0.035), (0.08, -0.04)], 0.026)):
        stroke(m, path, w, -0.024, at, "matte", ink)
    return lite(m)


save("street", "street_chevron", close=chevron(), near=lite(light_chevron(True)), far=light_chevron(False))
far = rod(Kit(), (0.045, 0, 0), (0.045, 0, Z), 0.036, "metal", STEEL)
card(far, [(SHAPE, RED), ([(u * 0.62, (v + 0.06) * 0.62 - 0.06) for u, v in SHAPE], WHITE)], (0, 0, Z))
far.face([on_face(u, v, -0.026, (0, 0, Z)) for u, v in [(-0.035, -0.2), (0.045, -0.2), (0.045, 0.1), (-0.035, 0.1)]], "matte", 0x3a3a3c)
save("street", "street_crossing", close=crossing(), near=near_crossing(), far=far)
