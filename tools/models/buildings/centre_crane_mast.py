"""Six metres of the mast of a tower crane, 1.7 m square, to be stacked under centre_tower_crane."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


R, H = 0.85, 6.0
Y = 0xbb9136


def build(fine):
    m = Kit()
    k = 4 if fine else 2
    for x in (-R, R):
        for y in (-R, R):
            m.box((x, y, H / 2), (0.18, 0.18, H), "matte", Y)
    s = Kit()
    for i in range(k):
        z0, z1 = i * H / k, (i + 1) * H / k
        s.box((R, 0, z1 - 0.05), (0.1, 2 * R, 0.1), "matte", shade(Y, 0.95))
        a, b = (-R, R) if i % 2 else (R, -R)
        s.tube((R, a, z0 + 0.05), (R, b, z1 - 0.1), 0.055, "matte", shade(Y, 0.92), sides=5 if fine else 3, caps=False)
    for i in range(4):
        m.join(s, turn=(0, 0, i * math.pi / 2))
    if fine:
        for x in (-R, R):
            for y in (-R, R):
                m.box((x, y, 0.12), (0.26, 0.26, 0.24), "metal", DARK)
        ladder(m, (-0.4, 0.3, 0.0), H, (1, 0), w=0.42, step=0.4, col=0xb4babc, sides=4)
        m.box((0.1, -0.25, 3.0), (1.3, 0.9, 0.05), "metal", 0x868c90)
    return m


def middle():
    m = Kit()
    for x in (-R, R):
        for y in (-R, R):
            slab(m, (x - 0.1, x + 0.1), (y - 0.1, y + 0.1), (0, H), "matte", Y, "tb")
    s = Kit()
    for i in range(2):
        z0, z1 = i * H / 2, (i + 1) * H / 2
        strip(s, (R, -R, z1 - 0.05), (R, R, z1 - 0.05), 0.12, "matte", shade(Y, 0.95))
        a, b = (-R, R) if i % 2 else (R, -R)
        strip(s, (R, a, z0 + 0.05), (R, b, z1 - 0.1), 0.12, "matte", shade(Y, 0.92))
    for i in range(4):
        m.join(s, turn=(0, 0, i * math.pi / 2))
    return m


far = Kit()
for i in range(4):
    s = Kit()
    for y in (-R, R):
        s.face([(R, y - 0.11, 0), (R, y + 0.11, 0), (R, y + 0.11, H), (R, y - 0.11, H)], "matte", Y)
    s.face([(R, -R, 0), (R, -R + 0.24, 0), (R, R, H), (R, R - 0.24, H)], "matte", shade(Y, 0.9))
    far.join(s, turn=(0, 0, i * math.pi / 2))
save("buildings", "centre_crane_mast", close=build(True), near=middle(), far=far)
