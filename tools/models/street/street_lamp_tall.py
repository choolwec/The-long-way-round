"""Lamp for wide roads, 9 m: a straight tapered mast, a braced arm and a flat head with cooling ribs. The arm reaches along +x.
The head stays at 1.5 m out and 9 m up, because the pool of light on the ground is there."""
from street_common import *

H = 9.0
POLE = 0x9a9286


def lamp():
    m = Kit()
    s = 10
    base_plate(m, 0.42, col=POLE, ribs=0.26, r=0.115)
    m.box((-0.102, 0, 1.0), (0.025, 0.11, 0.42), "metal", shade(POLE, 0.8), bevel=0.006, steps=1)
    for z in (0.55, 2.1):
        m.lathe([(0.117, z), (0.126, z + 0.01), (0.126, z + 0.07), (0.115, z + 0.08)], "metal", shade(POLE, 0.8), sides=s, turn=(0, 0, math.pi / s))
    post(m, H + 0.1, 0.12, 0.058, sides=s, col=POLE)
    m.lathe([(0.07, H - 0.22), (0.082, H - 0.2), (0.082, H - 0.02), (0.066, H)], "metal", shade(POLE, 0.85), sides=12)
    m.lathe([(0.075, H + 0.1), (0.07, H + 0.13), (0.0, H + 0.17)], "metal", shade(POLE, 0.7), sides=12)
    m.tube((0.03, 0, H - 0.1), (1.16, 0, H - 0.015), 0.04, "metal", POLE, sides=8, r2=0.032, caps=False)
    m.sweep([(0.05, 0, H - 0.75), (0.3, 0, H - 0.5), (0.6, 0, H - 0.25), (0.8, 0, H - 0.06)][:: 1], 0.02, "metal", POLE, sides=6)
    # The head: a flat housing over a glowing panel that is a little wider, so that it is seen from above at night.
    m.box((1.17, 0, H - 0.01), (0.16, 0.12, 0.09), "metal", 0x7f796f, bevel=0.012, steps=1)
    m.box((1.55, 0, H - 0.005), (0.7, 0.34, 0.07), "metal", 0xaaa498, bevel=0.022, top=(0.96, 0.9))
    m.box((1.56, 0, H - 0.062), (0.76, 0.42, 0.045), "lamp", 0xffdca6, bevel=0.01, steps=1)
    for i in range(9):
        m.box((1.36 + i * 0.05, 0, H + 0.045), (0.012, 0.27, 0.035), "metal", 0x948e84)
    return finish(m)


def near():
    m = Kit()
    m.tube((0, 0, 0), (0, 0, H + 0.1), 0.12, "metal", POLE, sides=4, r2=0.06, caps=False)
    rod(m, (0.03, 0, H - 0.1), (1.16, 0, H - 0.015), 0.042, "metal", POLE)
    rod(m, (0.05, 0, H - 0.75), (0.8, 0, H - 0.06), 0.022, "metal", POLE)
    hull(m, (1.5, 0, H + 0.0), (0.82, 0.32, 0.07), "metal", 0xaaa498, top=(0.94, 0.88))
    m.box((1.56, 0, H - 0.055), (0.84, 0.5, 0.05), "lamp", 0xffdca6)
    return lite(m)


far = rod(Kit(), (0, 0, 0), (0, 0, H + 0.1), 0.115, "metal", POLE, r2=0.055)
rod(far, (0, 0, H - 0.1), (1.2, 0, H - 0.015), 0.045, "metal", POLE)
hull(far, (1.52, 0, H - 0.03), (0.78, 0.36, 0.12), "lamp", 0xffdca6)
save("street", "street_lamp_tall", close=lamp(), near=near(), far=far)
