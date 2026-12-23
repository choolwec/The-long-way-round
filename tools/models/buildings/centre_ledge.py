"""One metre of a moulded ledge along a front, to be stretched along y. x = 0 is the wall; it stands 0.45 m high and out."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(prof, ends=False):
    m = Kit()
    for (x0, z0, c), (x1, z1, _) in zip(prof, prof[1:]):
        m.face([(x0, 0.5, z0), (x0, -0.5, z0), (x1, -0.5, z1), (x1, 0.5, z1)][::-1], "body", c)
    # Without ends the ledges of two walls still close the corner between them.
    for s in (-1, 1) if ends else ():
        ring = [(x, s * 0.5, z) for x, z, _ in prof]
        m.face(ring if s < 0 else ring[::-1], "body", 0xd0cdc6)
    return m


U, V, T = 0x86837d, 0xf2f0ea, 0xffffff
fine = [(0, 0, U), (0.10, 0.0, V), (0.10, 0.10, U), (0.17, 0.12, 0xc8c5be), (0.26, 0.20, 0xd8d5ce), (0.28, 0.24, U), (0.40, 0.25, T), (0.40, 0.38, T), (0.37, 0.41, 0xdcdad4), (0, 0.45, None)]
near = [(0, 0, U), (0.10, 0.0, V), (0.10, 0.11, 0xb5b2ab), (0.28, 0.23, U), (0.40, 0.25, T), (0.40, 0.40, 0xe2e0da), (0, 0.45, None)]
far = [(0, 0.05, 0x9a9791), (0.40, 0.2, T), (0.40, 0.40, 0xe2e0da), (0, 0.45, None)]
save("buildings", "centre_ledge", close=build(fine, True), near=build(near), far=build(far))
