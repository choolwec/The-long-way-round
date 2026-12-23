"""Work on the top floor of an unfinished building, 8 m square: columns started, bars sticking up, boards, blocks and a rail towards +x."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *

RUST, BOARD, CONC = 0x8a5236, 0xb08a58, 0xb3aca0


def build(fine):
    m = Kit()
    b = 0.02 if fine else 0
    spots = [(x, y) for x in (-3, 3) for y in (-3, 1.2)]
    for i, (x, y) in enumerate(spots):
        cast = i % 2 == 0
        h = 1.5 if cast else 2.7
        if cast:
            slab(m, (x - 0.22, x + 0.22), (y - 0.22, y + 0.22), (0, h), "concrete", CONC, "b")
        else:
            # Still in its boards, held by clamps and a prop.
            slab(m, (x - 0.32, x + 0.32), (y - 0.32, y + 0.32), (0, h), "matte", BOARD, "b", {"t": 0x5a5650})
            for z in (0.5, 1.3, 2.1) if fine else (0.8, 1.9):
                slab(m, (x - 0.38, x + 0.38), (y - 0.38, y + 0.38), (z, z + 0.1), "metal", 0xb8862e, "" if fine else "b")
            for s in (-1, 1):
                strip(m, (x + s * 0.92, y, 0.02), (x + s * 0.3, y, 1.9), 0.08, "metal", 0xb8862e)
        n = 8 if fine else 4
        for k in range(n):
            a = (k + 0.5) / n * math.tau
            p = (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a))
            if fine:
                m.tube((*p, h), (*p, h + 1.0 + 0.12 * (k % 3)), 0.016, "matte", RUST, sides=4, caps=False)
            else:
                strip(m, (*p, h), (*p, h + 1.05), 0.045, "matte", RUST)
    # Bars laid out in a mat, a stack of boards, blocks on a pallet, a mixer drum.
    for i in range(9 if fine else 5):
        y = -1.9 + i * (0.3 if fine else 0.6)
        strip(m, (-1.9, y, 0.08), (1.9, y, 0.08), 0.035 if fine else 0.06, "matte", RUST)
        m.face([(-1.8 + i * (0.42 if fine else 0.85) + s * 0.02, yy, 0.1) for s, yy in ((-1, -2.1), (1, -2.1), (1, 0.7), (-1, 0.7))], "matte", RUST)
    for i in range(5 if fine else 2):
        h = 0.09 if fine else 0.22
        m.box((-0.8, 2.9, 0.1 + i * h), (3.0, 1.1, h * 0.9), "matte", shade(BOARD, 0.88 + 0.22 * ((i * 0.618) % 1)), turn=(0, 0, 0.04 * ((i * 3) % 4 - 1.5)))
    slab(m, (1.7, 2.8), (2.4, 3.5), (0, 0.14), "matte", BOARD, "b")
    slab(m, (1.75, 2.75), (2.45, 3.45), (0.14, 0.95), "concrete", 0xa59e92, "b")
    slab(m, (1.75, 2.45), (2.45, 3.05), (0.95, 1.15), "concrete", 0xaea79b, "b")
    if fine:
        for z in (0.34, 0.54, 0.74):
            slab(m, (1.74, 2.76), (2.44, 3.46), (z, z + 0.015), "matte", 0x7a746a, "tb")
    # Edge protection along the front.
    for y in (-4, -2, 0, 2, 4):
        strip(m, (3.85, y, 0), (3.85, y, 1.1), 0.06, "metal", 0xa4aaad)
    for z in (0.5, 1.05):
        strip(m, (3.85, -4, z), (3.85, 4, z), 0.06, "metal", 0xb8862e)
    m.face([(3.88, -4, 0), (3.88, 4, 0), (3.88, 4, 0.2), (3.88, -4, 0.2)], "matte", BOARD, both=True)
    m.occlude(reach=1.0, strength=0.45)
    return grime(m, foot=0, blot=0.2)


SPOTS = [(x, y) for x in (-3, 3) for y in (-3, 1.2)]


def middle():
    m = Kit()
    for i, (x, y) in enumerate(SPOTS):
        cast = i % 2 == 0
        r, h = (0.22, 1.5) if cast else (0.33, 2.7)
        slab(m, (x - r, x + r), (y - r, y + r), (0, h), "concrete" if cast else "matte", CONC if cast else BOARD, "b")
        for s in (-1, 1):
            strip(m, (x + s * 0.13, y + s * 0.1, h), (x + s * 0.13, y - s * 0.1, h + 1.05), 0.07, "matte", RUST)
            if not cast:
                flat(m, (x + s * 0.92, y, 0.02), (x + s * 0.3, y, 1.9), 0.09, (s, 0, 0.3), "metal", 0xb8862e)
    for i in range(4):
        y, x = -1.9 + i * 0.75, -1.6 + i * 1.05
        flat(m, (-1.9, y, 0.08), (1.9, y, 0.08), 0.07, (0, 0, 1), "matte", RUST)
        flat(m, (x, -2.1, 0.1), (x, 0.7, 0.1), 0.07, (0, 0, 1), "matte", RUST)
    slab(m, (-2.3, 0.7), (2.35, 3.45), (0, 0.45), "matte", BOARD, "b")
    slab(m, (1.75, 2.75), (2.45, 3.45), (0, 1.05), "concrete", 0xa59e92, "b")
    for y in (-4, 0, 4):
        strip(m, (3.85, y, 0), (3.85, y, 1.1), 0.07, "metal", 0xa4aaad)
    strip(m, (3.85, -4, 1.05), (3.85, 4, 1.05), 0.08, "metal", 0xb8862e)
    strip(m, (3.86, -4, 0.1), (3.86, 4, 0.1), 0.2, "matte", BOARD)
    m.occlude(reach=0.8, strength=0.35)
    return grime(m, foot=0, blot=0.2)


far = Kit()
for i, (x, y) in enumerate(SPOTS):
    r, h = (0.25, 1.9) if i % 2 == 0 else (0.34, 3.1)
    slab(far, (x - r, x + r), (y - r, y + r), (0, h), "matte", CONC if i % 2 == 0 else BOARD, "bt")
strip(far, (3.85, -4, 0.8), (3.85, 4, 0.8), 0.5, "metal", 0xb08a4a)
save("buildings", "centre_site_deck", close=build(True), near=middle(), far=far)
