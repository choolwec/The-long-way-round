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


def middle():
    m = Kit()
    for x in (-4.3, -2.7):
        slab(m, (x - 0.07, x + 0.07), (-3.5, 3.5), (0, 0.16), "metal", 0x767c80, "blr")
    slab(m, (-4.55, -2.45), (-1.35, 1.35), (0.15, 0.72), "matte", GRY, "b")
    m.lathe([(0.75, 0.7), (0.75, 0.96)], "metal", DARK, at=(-3.5, 0, 0), sides=6)
    slab(m, (-4.9, -2.7), (-0.75, 0.75), (0.95, 2.55), "matte", YEL, "b")
    slab(m, (-5.4, -4.88), (-0.75, 0.75), (1.0, 2.1), "concrete", 0x8d8880, "f")
    for s in (-1, 1):
        q = [(s * -0.45 - 3.6, s * 0.77, 1.55), (s * -0.45 - 3.6, s * 0.77, 2.25), (s * 0.45 - 3.6, s * 0.77, 2.25), (s * 0.45 - 3.6, s * 0.77, 1.55)]
        m.face(q, "matte", 0x4a4a40)
    slab(m, (-3.38, -2.82), (-0.28, 0.28), (2.5, 3.8), "matte", GRY, "bt")
    lean(m, (-3.9, 0, 3.75), (1.0, 0, 4.15), 0.42, 0.46, "matte", YEL)
    slab(m, (0.85, 1.25), (-1.8, 1.8), (3.96, 4.28), "matte", YEL, "")
    for s in (-1, 1):
        m.tube((1.05, s * 1.6, 3.96), (1.05, s * 1.58, -1.5), 0.045, "metal", 0x50565a, sides=3, caps=False)
    z = -2.7
    slab(m, (0.68, 1.42), (-1.85, 1.85), (z - 0.05, z + 0.25), "matte", YEL, "")
    for x in (0.7, 1.4):
        strip(m, (x, -1.85, z + 1.1), (x, 1.85, z + 1.1), 0.07, "metal", YEL)
        strip(m, (x, -1.85, z + 0.65), (x, 1.85, z + 0.65), 0.06, "metal", YEL)
        for y in (-1.85, 0, 1.85):
            strip(m, (x, y, z), (x, y, z + 1.1), 0.07, "metal", YEL)
    for s in (-1, 1):
        strip(m, (0.7, s * 1.85, z + 1.1), (1.4, s * 1.85, z + 1.1), 0.07, "metal", YEL)
        slab(m, (0.9, 1.2), (s * 1.55 - 0.13, s * 1.55 + 0.13), (z + 1.0, z + 1.4), "matte", GRY, "b")
    m.occlude(reach=0.9, strength=0.35, ground=False)
    m.lathe([(0.14, 2.55), (0, 2.8)], "lamp", 0xff9a28, at=(-4.7, 0, 0), sides=4)
    return m


far = Kit()
slab(far, (-5.3, -2.6), (-0.9, 0.9), (0, 2.55), "matte", YEL, "b", {"k": 0x8d8880})
far.face([(-4.4, -3.5, 0.1), (-2.6, -3.5, 0.1), (-2.6, 3.5, 0.1), (-4.4, 3.5, 0.1)], "metal", 0x767c80)
strip(far, (-3.1, 0, 2.5), (-3.1, 0, 3.8), 0.55, "matte", GRY)
slab(far, (-3.9, 1.0), (-0.22, 0.22), (3.65, 4.2), "matte", YEL, "bk")
slab(far, (0.85, 1.25), (-1.8, 1.8), (3.95, 4.28), "matte", YEL, "blr")
for s in (-1, 1):
    flat(far, (1.05, s * 1.6, 3.9), (1.05, s * 1.6, -1.9), 0.1, (1, 0, 0), "metal", 0x50565a)
slab(far, (0.68, 1.42), (-1.88, 1.88), (-2.75, -1.7), "matte", YEL, "")
save("buildings", "centre_cleaning_crane", close=build(True), near=middle(), far=far)
