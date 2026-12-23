"""Railing that keeps people off the road near a junction: 2 m along x, to be repeated."""
from street_common import *

GREEN = 0x35604a


def railing(close):
    m = Kit()
    s = 10 if close else 4
    for x in (-0.97, 0.97):
        m.lathe([(0.032, 0), (0.032, 0.25), (0.032, 1.08)] + ([(0.02, 1.11)] if close else []) + [(0, 1.12)], "metal", GREEN, at=(x, 0, 0), sides=s)
        if close:
            m.lathe([(0.07, 0), (0.07, 0.012), (0.033, 0.02)], "metal", shade(GREEN, 0.8), at=(x, 0, 0), sides=10)
    for z, r in ((1.02, 0.024), (0.16, 0.019)) + (((0.9, 0.014),) if close else ()):
        m.tube((-0.97, 0, z), (0.97, 0, z), r, "metal", GREEN, sides=s, caps=False)
    n = 13 if close else 7
    for i in range(n):
        x = -0.97 + 1.94 * (i + 1) / (n + 1)
        m.tube((x, 0, 0.16), (x, 0, 0.9 if close else 1.02), 0.009 if close else 0.014, "metal", GREEN, sides=6 if close else 3, caps=False)
    return finish(m, strength=0.4)


far = Kit()
for z in (1.0, 0.16):
    far.box((0, 0, z), (2, 0.04, 0.05), "metal", GREEN)
for x in (-0.97, 0.0, 0.97):
    far.box((x, 0, 0.54), (0.05, 0.03, 1.08), "metal", GREEN)
save("street", "street_railing", close=railing(True), near=railing(False), far=far)
