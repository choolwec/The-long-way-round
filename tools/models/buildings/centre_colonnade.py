"""One bay of a covered walk along the foot of a tower: 4 m wide, a round column in its middle. x = 0 is the wall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(sides, fine):
    m = Kit()
    X = 1.4
    # Floor, a step above the pavement, laid in slabs.
    for i in range(4 if fine else 2):
        n = 4 if fine else 2
        y0 = -2 + i * 4 / n
        m.box((0.95, y0 + 2 / n, 0.07), (1.9, 4 / n - (0.02 if fine else 0), 0.14), "concrete", (0xb5ada0, 0xaaa295)[i % 2])
    # Plinth, base, shaft with a slight belly, and head.
    m.box((X, 0, 0.27), (0.78, 0.78, 0.26), "body", 0xb9b6b0, bevel=0.02 if fine else 0)
    r = 0.27
    pts = [(0.36, 0.40), (0.37, 0.46), (0.31, 0.52), (r + 0.01, 0.58), (r, 1.4), (r * 0.97, 2.4), (r * 0.9, 3.42)]
    if fine:
        pts += [(r * 0.9, 3.42), (0.3, 3.45), (0.3, 3.5), (0.27, 3.52), (0.29, 3.6), (0.38, 3.70)]
    else:
        pts = [(0.36, 0.40), (r, 0.58), (r * 0.9, 3.42), (0.36, 3.70)]
    m.lathe(pts, "body", 0xf6f4f0, at=(X, 0, 0), sides=sides)
    m.box((X, 0, 3.76), (0.8, 0.8, 0.12), "body", 0xe4e1da, bevel=0.015 if fine else 0)
    # Beam, frieze and cornice, open at both ends so that bays join.
    prof = [(0.0, 3.98), (1.12, 3.98), (1.12, 3.82), (1.68, 3.82), (1.68, 4.12), (1.73, 4.12), (1.73, 4.17), (1.70, 4.19), (1.70, 4.46), (1.80, 4.52), (1.92, 4.58), (1.92, 4.70), (1.74, 4.73), (0.0, 4.78)]
    if not fine:
        prof = [(0.0, 3.98), (1.12, 3.98), (1.12, 3.82), (1.70, 3.82), (1.70, 4.46), (1.92, 4.58), (1.92, 4.70), (0.0, 4.78)]
    cols = 4 if fine else 1
    for i in range(cols):
        a, b = -2 + i * 4 / cols, -2 + (i + 1) * 4 / cols
        for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
            top = z0 > 4.65
            m.face([(x0, b, z0), (x0, a, z0), (x1, a, z1), (x1, b, z1)][::-1], "body", 0x9c9a94 if top else 0xf0eee8)
    for s in (-1, 1):
        ring = [(x, s * 2.0, z) for x, z in prof]
        m.face(ring if s < 0 else ring[::-1], "body", 0xe4e1da)
    if fine:
        # Small blocks under the cornice, a round lamp in each half of the ceiling.
        for i in range(10):
            m.box((1.76, -1.8 + i * 0.4, 4.38), (0.12, 0.16, 0.13), "body", 0xe4e1da)
    else:
        for i in range(10):
            y = -1.8 + i * 0.4
            m.face([(1.78, y - 0.08, 4.32), (1.78, y + 0.08, 4.32), (1.83, y + 0.08, 4.46), (1.83, y - 0.08, 4.46)], "body", 0xffffff)
    for s in (-1, 1):
        if fine:
            m.lathe([(0.2, 3.90), (0.2, 3.985)], "metal", DARK, at=(0.6, s * 1.0, 0), sides=12)
            m.face([(0.6 + 0.17 * math.cos(-i / 12 * math.tau), s + 0.17 * math.sin(-i / 12 * math.tau), 3.91) for i in range(12)], "lamp", 0xffe0a8)
        else:
            m.face([(0.6 + 0.2 * math.cos(-i / 6 * math.tau), s + 0.2 * math.sin(-i / 6 * math.tau), 3.96) for i in range(6)], "lamp", 0xffe0a8)
    m.occlude(reach=1.8)
    return grime(m, foot=0.2, high=0.8)


def middle():
    m = Kit()
    slab(m, (0, 1.9), (-2, 2), (0, 0.14), "concrete", 0xb0a89b, "bklr")
    m.lathe([(0.42, 0.14), (0.27, 0.6), (0.24, 3.45), (0.44, 3.84)], "body", 0xf4f2ee, at=(1.4, 0, 0), sides=7)
    prof = [(0.0, 3.98), (1.12, 3.98), (1.12, 3.82), (1.70, 3.82), (1.70, 4.42), (1.92, 4.56), (1.92, 4.70), (0.0, 4.78)]
    for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
        m.face([(x0, 2, z0), (x0, -2, z0), (x1, -2, z1), (x1, 2, z1)][::-1], "body", 0x9c9a94 if z0 > 4.65 else 0xf0eee8)
    for s in (-1, 1):
        ring = [(0, s * 2.0, 3.98), (1.70, s * 2.0, 3.82), (1.92, s * 2.0, 4.56), (1.92, s * 2.0, 4.70), (0, s * 2.0, 4.78)]
        m.face(ring if s < 0 else ring[::-1], "body", 0xe4e1da)
        m.face([(0.4, s + 0.2, 3.96), (0.8, s + 0.2, 3.96), (0.8, s - 0.2, 3.96), (0.4, s - 0.2, 3.96)], "lamp", 0xffe0a8)
    m.occlude(reach=1.2, strength=0.45)
    return grime(m, foot=0.2, high=0.8)


far = Kit()
far.lathe([(0.3, 0), (0.3, 3.9)], "body", 0xdcd9d2, at=(1.4, 0, 0), sides=4)
slab(far, (0, 1.9), (-2, 2), (3.85, 4.74), "body", 0xe8e5de, "k", {"b": 0x6a6862, "t": 0x9c9a94})
slab(far, (0, 1.9), (-2, 2), (0, 0.14), "concrete", 0xa59d91, "bklr")
save("buildings", "centre_colonnade", close=build(20, True), near=middle(), far=far)
