"""Table of ten solar panels on steel legs, 5 m long along y. It leans forward."""
from yard_common import *

TILT, LY, LX = 0.42, 5.0, 2.7


def build(q):
    m = Kit()
    top = Kit()
    nx, ny = 2, 5
    if q == 0:
        top.box((0, 0, 0), (LX, LY - 0.06, 0.05), "glass", 0x22406a)
    else:
        for i in range(nx):
            for j in range(ny):
                x, y = (i + 0.5) / nx * LX - LX / 2, (j + 0.5) / ny * LY - LY / 2
                a, b = LX / nx - 0.03, LY / ny - 0.03
                if q == 2:
                    top.box((x, y, 0), (a, b, 0.04), "metal", 0xc2c6c8)
                elif i == j == 0:
                    top.box((0, 0, 0), (LX, LY, 0.04), "metal", 0xc2c6c8)
                top.face([(x - a / 2 + 0.035, y - b / 2 + 0.035, 0.024), (x + a / 2 - 0.035, y - b / 2 + 0.035, 0.024), (x + a / 2 - 0.035, y + b / 2 - 0.035, 0.024), (x - a / 2 + 0.035, y + b / 2 - 0.035, 0.024)], "glass", shade(0x1c3560, 0.92 + 0.14 * ((i * 3 + j * 2) % 4) / 3))
                if q == 2:
                    for k in range(1, 6):
                        t = k / 6
                        top.box((x, y - b / 2 + b * t, 0.026), (a - 0.08, 0.008, 0.002), "matte", 0x8fa0b4)
                    for k in range(1, 8):
                        t = k / 8
                        top.box((x - a / 2 + a * t, y, 0.026), (0.008, b - 0.08, 0.002), "matte", 0x8fa0b4)
    if q == 2:
        for x in (-0.75, 0.75):
            top.box((x, 0, -0.06), (0.06, LY, 0.08), "metal", GALV)
    m.join(top, at=(0, 0, 1.25), turn=(0, TILT, 0))
    for y in (-1.7, 1.7):
        for x in (-0.75, 0.75) if q else (0,):
            z = 1.18 - math.tan(TILT) * x
            m.tube((x, y, 0), (x, y, z), 0.045 if q else 0.07, "metal", GALV, sides=(3, 3, 8)[q], caps=False)
        if q:
            m.tube((0.75, y, 0.25), (-0.75, y, 1.3), 0.03, "metal", GALV, sides=3 if q == 1 else 6, caps=False)
    if q == 2:
        m.box((-0.75, 2.1, 0.95), (0.14, 0.4, 0.55), "matte", 0xd8dad6, bevel=0.02)
        m.tube((-0.75, 2.1, 0), (-0.75, 2.1, 0.7), 0.025, "matte", 0x33363a, sides=6)
    return m


finish("yard_solar_panel", build, near=96, far=24, shadow=0.45, dust=0.3)
