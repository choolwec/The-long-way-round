"""Edge and lights for the flat canopy over a shop: 4.6 m along y. The wall is at x = 0; the canopy itself reaches 1.65 m out and is 0.1 m thick,
with its underside at z = 0."""
from home_parts import *

L, D = 4.6, 1.65


def near():
    m = Kit()
    h = L / 2
    slab(m, (D, -h, -0.1), (D + 0.07, h, 0.2), "body", 0xf2f2f2, "blru")
    plate(m, D + 0.08, -h, h, 0.02, 0.09, "matte", 0xeae2cc)
    m.face([(0, -h, 0.13), (D, -h, 0.13), (D, h, 0.13), (0, h, 0.13)], "matte", 0x9c948a)
    m.face([(0, h, -0.03), (D, h, -0.03), (D, -h, -0.03), (0, -h, -0.03)], "matte", 0xd8d0be)
    for y in (-1.5, 0, 1.5):
        m.face([(0.72, y + 0.13, -0.045), (0.98, y + 0.13, -0.045), (0.98, y - 0.13, -0.045), (0.72, y - 0.13, -0.045)], "lamp", 0xffeecb)
    for y in (-h + 0.08, h - 0.08):
        m.tube((0.02, y, 0.62), (D - 0.08, y, 0.14), 0.025, "metal", 0x8a8f92, sides=3, caps=False)
    return m


def canopy(lod):
    m = Kit()
    h = L / 2
    b = 0.012 if lod == 0 else 0
    # A deeper edge round the slab.
    bar(m, (D, -h, -0.1), (D + 0.07, h, 0.2), "body", 0xf2f2f2, b, "blr" if not b else "")
    slab(m, (D + 0.07, -h, 0.02), (D + 0.075, h, 0.08), "matte", 0xeae2cc, "blr")
    slab(m, (0.0, -h, 0.1), (D, h, 0.13), "matte", 0x9c948a, "blrfu")
    slab(m, (0.0, -h, -0.03), (D, h, -0.02), "matte", 0xe2dccc, "blrft")
    for y in (-1.5, 0, 1.5):
        if lod == 0:
            m.lathe([(0.13, 0), (0.13, -0.035), (0.1, -0.05), (0, -0.05)][::-1], "lamp", 0xffeecb, at=(0.85, y, -0.03), sides=14)
        else:
            slab(m, (0.74, y - 0.12, -0.07), (0.96, y + 0.12, -0.03), "lamp", 0xffeecb, "t")
    # Rods up to the wall.
    for y in (-h + 0.08, h - 0.08):
        m.tube((0.02, y, 0.62), (D - 0.08, y, 0.14), 0.016 if lod == 0 else 0.02, "metal", 0x8a8f92, sides=6 if lod == 0 else 3, caps=False)
        if lod == 0:
            m.box((0.02, y, 0.62), (0.04, 0.12, 0.12), "metal", 0x8a8f92, bevel=0.01, steps=1)
            m.box((D - 0.08, y, 0.13), (0.12, 0.08, 0.03), "metal", 0x8a8f92, bevel=0.008, steps=1)
    return m.occlude(0.4, 0.6, ground=False)


far = Kit()
far.face([(D + 0.07, -L / 2, -0.1), (D + 0.07, L / 2, -0.1), (D + 0.07, L / 2, 0.2), (D + 0.07, -L / 2, 0.2)], "body", 0xeaeaea)
far.face([(0, -L / 2, 0.13), (D + 0.07, -L / 2, 0.13), (D + 0.07, L / 2, 0.13), (0, L / 2, 0.13)], "matte", 0x9c948a)
far.face([(0.7, 1.6, -0.03), (1.0, 1.6, -0.03), (1.0, -1.6, -0.03), (0.7, -1.6, -0.03)], "lamp", 0xb8a888)
far.face([(0.0, 0, 0.68), (0.05, 0, 0.68), (D, 0, 0.1), (D - 0.05, 0, 0.1)], "metal", 0x8a8f92, both=True)
save("buildings", "home_canopy", close=canopy(0), near=near(), far=far)
