"""One metre of an upright fin on a front, to be stretched upwards. x = 0 is the wall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(ring, cap=True):
    m = Kit()
    n = len(ring)
    for i in range(n):
        (x0, y0, c), (x1, y1, _) = ring[i], ring[(i + 1) % n]
        if c is not None:
            m.face([(x0, y0, 0), (x1, y1, 0), (x1, y1, 1), (x0, y0, 1)], "body", c)
    if cap:
        m.face([(x, y, 1) for x, y, _ in ring], "body", 0xd8d5ce)
    return m


# Round the fin from its right foot: a broad base, a narrow blade and a flat nose. Darker towards the wall.
fine = [(0, -0.20, 0x9d9a94), (0.10, -0.20, 0xb8b5ae), (0.12, -0.09, 0xcfccc5), (0.40, -0.09, 0xf2f0ea), (0.44, -0.12, 0xffffff), (0.52, -0.12, 0xffffff), (0.52, 0.12, 0xffffff), (0.44, 0.12, 0xf2f0ea), (0.40, 0.09, 0xcfccc5), (0.12, 0.09, 0xb8b5ae), (0.10, 0.20, 0x9d9a94), (0, 0.20, None)]
near = [(0, -0.2, 0xaaa7a0), (0.12, -0.12, 0xd0cdc6), (0.52, -0.12, 0xffffff), (0.52, 0.12, 0xd0cdc6), (0.12, 0.12, 0xaaa7a0), (0, 0.2, None)]
far = [(0, -0.15, 0xc8c5be), (0.52, -0.13, 0xffffff), (0.52, 0.13, 0xc8c5be), (0, 0.15, None)]
save("buildings", "centre_fin", close=build(fine), near=build(near, False), far=build(far, False))
