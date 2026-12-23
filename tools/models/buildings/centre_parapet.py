"""One metre of roof edge, to be stretched along y. The outside is at x = 0.12, the roof at x < -0.12."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(prof, fine):
    m = Kit()
    for i in range(len(prof)):
        (x0, z0, mat, col), (x1, z1, _, _) = prof[i], prof[(i + 1) % len(prof)]
        if mat:
            m.face([(x0, 0.5, z0), (x0, -0.5, z0), (x1, -0.5, z1), (x1, 0.5, z1)][::-1], mat, col)
    for s in (-1, 1) if fine else ():
        ring = [(x, s * 0.5, z) for x, z, _, _ in prof]
        m.face(ring if s < 0 else ring[::-1], "body", 0xd0cdc6)
    return m


# Going round from the outside foot: wall, drip of the coping, sloping top, inner face, and the turned-up felt.
W, C, F = 0xeceae4, 0xffffff, 0x4d4a46
fine = [(0.12, 0.0, "body", 0xd8d5ce), (0.12, 0.70, "body", 0x9a968f), (0.19, 0.72, "body", C), (0.19, 0.84, "body", C), (0.17, 0.87, "body", 0xf6f5f2), (-0.18, 0.83, "body", 0xd8d6d0),
        (-0.20, 0.80, "body", 0xc8c5be), (-0.20, 0.72, "body", 0x8d8982), (-0.12, 0.72, "body", 0xb8b5ae), (-0.12, 0.32, "metal", 0x8a8e90), (-0.15, 0.31, "matte", F), (-0.15, 0.12, "matte", F), (-0.30, 0.0, None, 0)]
near = [(0.12, 0.0, "body", 0xd8d5ce), (0.12, 0.71, "body", 0x9a968f), (0.19, 0.72, "body", C), (0.18, 0.87, "body", 0xf2f1ee), (-0.20, 0.82, "body", 0xc0bdb6), (-0.13, 0.70, "body", 0xb0ada6), (-0.13, 0.30, "matte", F), (-0.30, 0.0, None, 0)]
far = Kit()
slab(far, (-0.2, 0.19), (-0.5, 0.5), (0, 0.85), "body", 0xe0ddd6, "blr", {"t": 0xfafaf8, "k": 0xb0ada6})
save("buildings", "centre_parapet", close=build(fine, True), near=build(near, False), far=far)
