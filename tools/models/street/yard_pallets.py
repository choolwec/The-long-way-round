"""A stack of empty pallets, one loaded with sacks and one leaning, 3 m long along y."""
from yard_common import *
from yard_forklift import pallet


def build(q):
    m = Kit()
    k = 7
    if q == 0:
        m.box((0, -0.85, 0.5), (1.12, 1.07, 1.0), "matte", 0x8f6e44)
        pallet(m, q, 0.05, 0.65, 0)
        m.box((0.05, 0.65, 0.62), (1.05, 1.0, 0.95), "matte", 0xcfc3a4, top=(0.9, 0.9))
        return m
    if q == 2:
        for i in range(k):
            pallet(m, q, 0.04 * bump((i, 0, 0), 0.7), -0.85 + 0.05 * bump((i, 3, 0), 0.7), i * 0.147, c=(0xa9824f, 0x96754a, 0xb18c5a)[i % 3])
    else:
        pallet(m, q, 0, -0.85, (k - 1) * 0.147)
        for i in range(k - 1):
            m.box((0.04 * bump((i, 0, 0), 0.7), -0.85, i * 0.147 + 0.128), (1.1, 1.05, 0.04), "matte", (0xa9824f, 0x96754a, 0xb18c5a)[i % 3])
            for s in (1, -1):
                m.box((0, -0.85 + s * 0.46, i * 0.147 + 0.055), (1.06, 0.1, 0.11), "matte", 0x7a5c38)
    pallet(m, q, 0.05, 0.65, 0)
    # Sacks in courses that cross.
    rows = 5 if q == 2 else 4
    h = 0.95 / rows
    for r in range(rows):
        for i in range(2):
            for j in range(3):
                a, b = (i - 0.5) * 0.5, (j - 1) * 0.33
                lx, ly = 0.52, 0.34
                x, y = (a, b) if r % 2 == 0 else (b, a)
                if r % 2:
                    lx, ly = ly, lx
                c = shade(0xd6caac, 0.9 + 0.14 * abs(bump((r, i, j), 0.7)))
                if q == 2:
                    # A soft bag: a rounded box pinched at its ends.
                    m.box((0.05 + x, 0.65 + y, 0.15 + h * (r + 0.5)), (lx, ly, h * 1.02), "matte", c, bevel=0.07, steps=1, turn=(0, 0, 0.06 * bump((r, i, j + 9), 0.7)))
                elif i == 0 and j == 0:
                    m.box((0.05, 0.65, 0.15 + h * (r + 0.5)), (1.02 - 0.05 * (r % 2), 1.0 - 0.05 * ((r + 1) % 2), h * 0.94), "matte", c, top=(0.96, 0.96))
    # One leans against the stack.
    lean = Kit()
    pallet(lean, q, 0, 0, 0)
    m.join(lean, at=(0.76, -0.85, 0.5), turn=(0, 1.35, 0))
    return m


finish("yard_pallets", build, near=230, far=26, foot=0.25, dust=0.35, patch=0.12, size=0.4)
