"""One bay and floor of scaffolding: 4 m along y, 3.2 m high, 1.2 m deep. x = 0 is the wall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


def build(fine):
    m = Kit()
    k = 6 if fine else 3
    c = 0xa4aaad
    for x in (0.25, 1.25):
        m.tube((x, -2, 0), (x, -2, 3.2), 0.035, "metal", c, sides=k, caps=False)
        m.tube((x, -2, 3.0), (x, 2, 3.0), 0.03, "metal", c, sides=k, caps=False)
    m.tube((0.05, -2, 3.0), (1.35, -2, 3.0), 0.03, "metal", c, sides=k, caps=False)
    for z in (0.55, 1.05):
        m.tube((1.25, -2, z), (1.25, 2, z), 0.028, "metal", 0xb8862e, sides=k, caps=False)
    m.tube((1.29, -2, 0.1), (1.29, 2, 2.95), 0.028, "metal", c, sides=k, caps=False)
    # Boards and toe board.
    n = 4 if fine else 1
    for i in range(n):
        w = 1.0 / n
        m.box((0.25 + (i + 0.5) * w, 0, 3.07), (w - (0.02 if fine else 0), 3.98, 0.05), "matte", shade(0xa8845a, 0.88 + 0.24 * ((i * 0.618) % 1)))
    m.box((1.29, 0, 3.17), (0.03, 3.98, 0.18), "matte", 0x9a7850)
    if fine:
        for x in (0.25, 1.25):
            for z in (0.55, 1.05, 3.0):
                m.box((x, -2, z), (0.1, 0.1, 0.1), "metal", 0x6f767a)
        ladder(m, (0.9, 1.2, 0.05), 3.0, (0.94, 0.34), w=0.36, step=0.34, col=0xc4c8ca, sides=4)
    # Netting over the lower half, uneven at its upper edge.
    g = 0x4a6b52
    pts = [(-2, 1.9), (-1, 1.72), (0, 1.84), (1, 1.66), (2, 1.9)] if fine else [(-2, 1.9), (0, 1.72), (2, 1.9)]
    for (a, za), (b, zb) in zip(pts, pts[1:]):
        m.face([(1.34, a, 0.05), (1.34, b, 0.05), (1.33, b, zb), (1.33, a, za)], "matte", shade(g, 0.9 + 0.2 * ((a * 0.37) % 1)), both=True)
    return m


def middle():
    m = Kit()
    c = 0xa4aaad
    for x in (0.25, 1.25):
        strip(m, (x, -2, 0), (x, -2, 3.2), 0.09, "metal", c)
    strip(m, (1.25, -2, 1.05), (1.25, 2, 1.05), 0.07, "metal", 0xb8862e)
    strip(m, (1.27, -2, 0.1), (1.27, 2, 2.95), 0.07, "metal", c)
    slab(m, (0.25, 1.3), (-2, 2), (3.0, 3.12), "matte", 0xa8845a, "klr")
    flat(m, (1.31, -2, 3.17), (1.31, 2, 3.17), 0.2, (1, 0, 0), "matte", 0x9a7850)
    pts = [(-2, 1.9), (0, 1.72), (2, 1.9)]
    for (a, za), (b, zb) in zip(pts, pts[1:]):
        m.face([(1.34, a, 0.05), (1.34, b, 0.05), (1.33, b, zb), (1.33, a, za)], "matte", shade(0x4a6b52, 0.9 + 0.2 * ((a * 0.37) % 1)), both=True)
    return m


far = Kit()
slab(far, (0.25, 1.3), (-2, 2), (3.0, 3.2), "matte", 0x98774f, "klr")
strip(far, (1.3, -2, 0), (1.3, -2, 3.2), 0.12, "metal", 0xa4aaad)
far.face([(1.31, -2, 0.05), (1.31, 2, 0.05), (1.31, 2, 1.8), (1.31, -2, 1.8)], "matte", 0x4f6f57, both=True)
save("buildings", "centre_scaffold", close=build(True), near=middle(), far=far)
