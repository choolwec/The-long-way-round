"""Rain pipe from a gutter 0.6 m out, back to the wall at x = 0 and down to a splash stone. For eaves 3.4 m up, to be stretched in height."""
from home_parts import *

H = 3.4


def pipe():
    m = Kit()
    r, s = 0.042, 8
    c = 0xd2d0c8
    m.sweep([(0.62, 0, H - 0.1), (0.62, 0, H - 0.18), (0.55, 0, H - 0.25), (0.14, 0, H - 0.46), (0.075, 0, H - 0.55), (0.075, 0, H - 0.7), (0.075, 0, 0.2), (0.12, 0, 0.12), (0.22, 0, 0.09)], r, "metal", c, sides=s)
    for z in (0.6, 1.6, 2.5):
        m.box((0.05, 0, z), (0.12, 0.13, 0.035), "metal", 0xa9a7a0, bevel=0.006, steps=1)
    m.box((0.28, 0, 0.02), (0.42, 0.34, 0.07), "concrete", 0xa79d8e, bevel=0.012, steps=1)
    return weather(m.occlude(0.45, 0.6), 0.5, 0.6)


def plain(both):
    m = Kit()
    c = 0xc4c2ba
    m.face([(0.12, -0.05, 0), (0.12, 0.05, 0), (0.12, 0.05, H - 0.5), (0.12, -0.05, H - 0.5)], "metal", c)
    m.face([(0.12, -0.05, H - 0.5), (0.12, 0.05, H - 0.5), (0.66, 0.05, H - 0.1), (0.66, -0.05, H - 0.1)], "metal", c, both=True)
    if both:
        strip(m, (0.075, 0, 0), (0.075, 0, H - 0.5), (0.07, 0, 0), "metal", shade(c, 0.85))
    return m


save("buildings", "home_downpipe", close=pipe(), near=plain(True), far=plain(False))
