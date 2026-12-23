"""Marker post for the edge of open roads: white, with a slanted black band and reflectors. It looks back along -x."""
from street_common import *


def marker():
    m = Kit()
    n = 12
    # A rounded triangle in section, its flat side towards the traffic.
    sec = rounded([(0.035, -0.065), (0.035, 0.065), (-0.05, 0.0)][::1], 0.02, 3)
    sec = [(-x, y) for x, y in sec][::-1]
    rings = [[(x, y, z + (0.05 if z > 0.6 else 0) * (-x / 0.05)) for x, y in sec] for z in (0, 0.25, 0.68)]
    m.loft(rings, "matte", 0xe9e6dc, caps=False)
    top = [[(x * 1.01, y * 1.01, z + 0.05 * (-x / 0.05)) for x, y in sec] for z in (0.68, 0.9)]
    m.loft(top, "matte", 0x26282a, caps=False)
    cap = [[(x, y, z + 0.05 * (-x / 0.05)) for x, y in sec] for z in (0.9, 1.0)]
    m.loft(cap, "matte", 0xe9e6dc)
    m.box((-0.037, 0, 0.8), (0.012, 0.055, 0.13), "matte", 0xd2402c)
    m.box((0.05, 0, 0.8), (0.012, 0.03, 0.1), "matte", 0xf4f0e2)
    return finish(m, earth=0.7, high=0.4)


def light():
    m = Kit()
    for z0, z1, c in ((0, 0.68, 0xe9e6dc), (0.68, 0.9, 0x26282a), (0.9, 1.02, 0xe9e6dc)):
        ring = lambda z: [(-0.035, 0.065, z), (-0.035, -0.065, z), (0.05, 0.0, z)]
        m.loft([ring(z0), ring(z1)], "matte", c, caps=False)
    m.face([(-0.035, 0.065, 1.02), (-0.035, -0.065, 1.02), (0.05, 0, 1.02)], "matte", 0xe9e6dc)
    return m


near = light()
near.face([on_face(u, v, -0.042, (0, 0, 0.8)) for u, v in [(-0.03, -0.065), (0.03, -0.065), (0.03, 0.065), (-0.03, 0.065)]], "matte", 0xd2402c)
near.face([(0.052, -0.02, 0.75), (0.052, 0.02, 0.75), (0.052, 0.02, 0.85), (0.052, -0.02, 0.85)], "matte", 0xf4f0e2)
save("street", "street_kerb_post", close=marker(), near=lite(near), far=light())
