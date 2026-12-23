"""Railing that keeps people off the road near a junction: 2 m along x, to be repeated."""
from street_common import *

GREEN = 0x35604a


def railing():
    m = Kit()
    s = 10
    for x in (-0.97, 0.97):
        m.lathe([(0.032, 0), (0.032, 0.25), (0.032, 1.08)] + ([(0.02, 1.11)]) + [(0, 1.12)], "metal", GREEN, at=(x, 0, 0), sides=s)
        m.lathe([(0.07, 0), (0.07, 0.012), (0.033, 0.02)], "metal", shade(GREEN, 0.8), at=(x, 0, 0), sides=10)
    for z, r in ((1.02, 0.024), (0.16, 0.019)) + (((0.9, 0.014),)):
        m.tube((-0.97, 0, z), (0.97, 0, z), r, "metal", GREEN, sides=s, caps=False)
    n = 13
    for i in range(n):
        x = -0.97 + 1.94 * (i + 1) / (n + 1)
        m.tube((x, 0, 0.16), (x, 0, 0.9), 0.009, "metal", GREEN, sides=6, caps=False)
    return finish(m, strength=0.4)


def bars(m, xs, wide):
    for x in xs:
        m.face([(x - wide / 2, 0, 0.16), (x + wide / 2, 0, 0.16), (x + wide / 2, 0, 1.02), (x - wide / 2, 0, 1.02)], "metal", GREEN, both=True)


def near():
    m = Kit()
    for x in (-0.97, 0.97):
        rod(m, (x, 0, 0), (x, 0, 1.1), 0.036, "metal", GREEN)
    rod(m, (-0.97, 0, 1.02), (0.97, 0, 1.02), 0.028, "metal", GREEN)
    m.face([(-0.97, 0, 0.14), (0.97, 0, 0.14), (0.97, 0, 0.18), (-0.97, 0, 0.18)], "metal", GREEN, both=True)
    bars(m, [-0.97 + 1.94 * (i + 1) / 8 for i in range(7)], 0.022)
    return finish(m, strength=0.3)


far = Kit()
for z in (1.0, 0.16):
    far.face([(-1, 0, z - 0.03), (1, 0, z - 0.03), (1, 0, z + 0.03), (-1, 0, z + 0.03)], "metal", GREEN, both=True)
for x in (-0.97, 0.97):
    far.face([(x - 0.035, 0, 0), (x + 0.035, 0, 0), (x + 0.035, 0, 1.1), (x - 0.035, 0, 1.1)], "metal", GREEN, both=True)
save("street", "street_railing", close=railing(), near=near(), far=far)
