"""The crane that lets a cradle down for the window cleaners. The edge of the roof is at x = 0; the cradle hangs in front of it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


YEL, GRY = 0xbf9638, 0xc9ccc8


def build(fine):
    m = Kit()
    b = 0.025 if fine else 0
    k = 8 if fine else 4
    # Rails, bogie and turntable.
    for x in (-4.3, -2.7):
        m.box((x, 0, 0.08), (0.12, 7.0, 0.16), "metal", 0x767c80)
        for y in (-1.1, 1.1):
            m.tube((x - 0.06, y, 0.28), (x + 0.06, y, 0.28), 0.17, "matte", 0x33373a, sides=k + 2)
    m.box((-3.5, 0, 0.55), (2.1, 2.7, 0.35), "matte", GRY, bevel=b)
    m.tube((-3.5, 0, 0.7), (-3.5, 0, 0.95), 0.75, "metal", DARK, sides=k * 2)
    # Machine house with a counterweight behind, a door and a window.
    m.box((-3.8, 0, 1.75), (2.2, 1.5, 1.6), "matte", YEL, bevel=0.05 if fine else 0)
    m.box((-5.1, 0, 1.55), (0.6, 1.5, 1.1), "concrete", 0x8d8880, bevel=b)
    for s in (-1, 1):
        m.box((-3.6, s * 0.76, 1.9), (0.9, 0.03, 0.7), "matte", 0x3a3f42)
        slats(m, (-3.6, s * 0.77, 1.9), (0.9, 0.7), 6 if fine else 3, "metal", 0xb7a060, "y" if s > 0 else "-y")
        m.box((-3.8, s * 0.755, 1.2), (2.0, 0.03, 0.16), "matte", 0x2e3133)
    # Column and jib out over the edge, with a cross arm.
    m.box((-3.1, 0, 3.0), (0.55, 0.55, 1.4), "matte", GRY, bevel=b)
    lean(m, (-3.9, 0, 3.75), (1.0, 0, 4.15), 0.42, 0.46, "matte", YEL)
    m.box((1.05, 0, 4.12), (0.4, 3.6, 0.32), "matte", YEL, bevel=b)
    m.tube((-3.6, 0, 3.1), (-1.6, 0, 3.75), 0.07, "metal", STEEL, sides=k)
    for s in (-1, 1):
        m.tube((1.05, s * 1.6 - 0.06, 3.9), (1.05, s * 1.6 + 0.06, 3.9), 0.18, "metal", DARK, sides=k + 2)
        for dx in (-0.12, 0.12):
            m.tube((1.05 + dx, s * 1.6, 3.9), (1.05 + dx, s * 1.55, -1.5), 0.022 if fine else 0.03, "metal", 0x50565a, sides=3, caps=False)
    # Cradle, with rails, wheels against the glass and a yellow bucket.
    z = -2.7
    m.box((1.05, 0, z), (0.75, 3.7, 0.08), "metal", 0xaab0b2)
    for x in (0.7, 1.4):
        m.box((x, 0, z + 0.14), (0.03, 3.7, 0.2), "matte", YEL)
        for h in (0.6, 1.1):
            m.tube((x, -1.85, z + h), (x, 1.85, z + h), 0.025, "metal", YEL, sides=5 if fine else 3)
        for y in (-1.85, -0.62, 0.62, 1.85):
            m.tube((x, y, z), (x, y, z + 1.1), 0.025, "metal", YEL, sides=5 if fine else 3)
    for y in (-1.85, 1.85):
        for h in (0.6, 1.1):
            m.tube((0.7, y, z + h), (1.4, y, z + h), 0.025, "metal", YEL, sides=5 if fine else 3)
        m.tube((0.42, y * 0.9 - 0.05, z + 0.4), (0.42, y * 0.9 + 0.05, z + 0.4), 0.14, "matte", 0x2e3133, sides=k)
        m.tube((0.42, y * 0.9, z + 0.4), (0.7, y * 0.9, z + 0.4), 0.03, "metal", STEEL, sides=4)
    for s in (-1, 1):
        m.box((1.05, s * 1.55, z + 1.2), (0.3, 0.26, 0.4), "matte", GRY, bevel=b)
    m.tube((1.05, 0.3, z + 0.04), (1.05, 0.3, z + 0.36), 0.14, "matte", 0x3a6f9a, sides=k, r2=0.17)
    m.occlude(reach=1.2, strength=0.5, ground=False)
    m.box((-4.7, 0, 2.62), (0.2, 0.2, 0.18), "lamp", 0xff9a28)
    return m


far = Kit()
for x in (-4.3, -2.7):
    slab(far, (x - 0.08, x + 0.08), (-3.5, 3.5), (0, 0.16), "metal", 0x767c80, "bfk")
slab(far, (-4.4, -2.5), (-1.35, 1.35), (0.1, 0.75), "matte", GRY, "b")
slab(far, (-5.3, -2.7), (-0.75, 0.75), (0.75, 2.55), "matte", YEL, "b", {"k": 0x8d8880})
slab(far, (-3.4, -2.8), (-0.3, 0.3), (2.5, 3.8), "matte", GRY, "bt")
lean(far, (-3.9, 0, 3.75), (1.1, 0, 4.15), 0.45, 0.5, "matte", YEL)
slab(far, (0.85, 1.25), (-1.8, 1.8), (3.95, 4.28), "matte", YEL, "")
for s in (-1, 1):
    far.tube((1.05, s * 1.6, 3.9), (1.05, s * 1.6, -1.9), 0.04, "metal", 0x50565a, sides=3, caps=False)
slab(far, (0.68, 1.42), (-1.88, 1.88), (-2.75, -2.25), "matte", YEL, "t")
slab(far, (0.68, 1.42), (-1.88, 1.88), (-1.7, -1.58), "matte", YEL, "")
save("buildings", "centre_cleaning_crane", close=build(True), near=build(False), far=far)
