"""A row of solar panels on a flat roof, 6 m along y and 2.2 m deep, leaning towards +x."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


T = 0.22  # slope


def build(fine):
    m = Kit()
    p = Kit()
    n = 6
    for i in range(n):
        y = -3 + i + 0.5
        p.box((0, y, 0), (1.96, 0.97, 0.045), "metal", 0xa4a9ac)
        # Cells: dark blue glass in a light frame, no two panels quite alike.
        tone = shade(0x0f1c33, 0.9 + 0.35 * ((i * 0.618) % 1))
        if fine:
            for a in range(6):
                for b in range(3):
                    x0, y0 = -0.94 + a * 0.3135, y - 0.45 + b * 0.3
                    p.face([(x0 + 0.008, y0 + 0.008, 0.026), (x0 + 0.305, y0 + 0.008, 0.026), (x0 + 0.305, y0 + 0.292, 0.026), (x0 + 0.008, y0 + 0.292, 0.026)], "glass", tone)
        else:
            for a in range(2):
                x0 = -0.94 + a * 0.945
                p.face([(x0, y - 0.45, 0.026), (x0 + 0.93, y - 0.45, 0.026), (x0 + 0.93, y + 0.45, 0.026), (x0, y + 0.45, 0.026)], "glass", tone)
    for x in (-0.6, 0.6):
        p.box((x, 0, -0.05), (0.05, 5.9, 0.06), "metal", STEEL)
    m.join(p, at=(0, 0, 0.55), turn=(0, T, 0))
    for y in (-2.5, -0.85, 0.85, 2.5):
        m.box((-0.6, y, 0.33), (0.05, 0.05, 0.6), "metal", STEEL)
        m.box((0.6, y, 0.2), (0.05, 0.05, 0.4), "metal", STEEL)
        m.box((0, y, 0.05), (1.7, 0.16, 0.1), "concrete", 0xa09a90, bevel=0.015 if fine else 0)
        if fine:
            m.tube((-0.6, y, 0.12), (0.0, y, 0.5), 0.018, "metal", STEEL, sides=4)
    if fine:
        m.box((-0.75, 2.75, 0.4), (0.18, 0.34, 0.45), "matte", 0xc9ccc6, bevel=0.01)
        m.sweep([(-0.7, 2.6, 0.5), (-0.62, 0, 0.42), (-0.62, -2.6, 0.46)], 0.02, "matte", 0x2a2d2f, sides=4)
    return m.occlude(reach=0.8, strength=0.5)


def middle():
    m = Kit()
    p = Kit()
    slab(p, (-0.98, 0.98), (-3, 3), (-0.03, 0.022), "metal", 0xa4a9ac, "")
    for i in range(6):
        y = -3 + i + 0.5
        tone = shade(0x0f1c33, 0.9 + 0.35 * ((i * 0.618) % 1))
        p.face([(-0.94, y - 0.45, 0.026), (0.94, y - 0.45, 0.026), (0.94, y + 0.45, 0.026), (-0.94, y + 0.45, 0.026)], "glass", tone)
    m.join(p, at=(0, 0, 0.55), turn=(0, T, 0))
    for y in (-2.5, 0, 2.5):
        m.face([(-0.85, y, 0), (0.85, y, 0), (0.6, y, 0.4), (-0.6, y, 0.66)], "metal", 0x7d8386, both=True)
    return m.occlude(reach=0.8, strength=0.5)


far = Kit()
c, s = math.cos(T), math.sin(T)
q = lambda x, y, z=0: (x * c + z * s, y, 0.56 - x * s + z * c)
far.face([q(-0.98, -3), q(0.98, -3), q(0.98, 3), q(-0.98, 3)], "metal", 0x9aa0a4)
for i in range(3):
    y = -3 + 2 * i
    far.face([q(-0.92, y + 0.08, 0.02), q(0.92, y + 0.08, 0.02), q(0.92, y + 1.92, 0.02), q(-0.92, y + 1.92, 0.02)], "glass", shade(0x13233e, 0.9 + 0.12 * i))
far.face([q(-0.98, -3), q(-0.98, 3), (-0.96, 3, 0), (-0.96, -3, 0)][::-1], "matte", 0x3a3d40)
far.face([q(0.98, -3), (0.96, -3, 0), (0.96, 3, 0), q(0.98, 3)], "matte", 0x5a5d60)
save("buildings", "centre_solar_row", close=build(True), near=middle(), far=far)
