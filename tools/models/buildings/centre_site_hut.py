"""Two site cabins, one on the other, with an outside stair. 6 m long; the doors look to +x, and the cabins take the colour they are given."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


L, W, H = 6.0, 2.5, 2.6


def cabin(m, z, fine, door):
    b = 0.03 if fine else 0
    m.box((0, 0, z + H / 2), (W, L, H - 0.1), "body", 0xf2f2ee, bevel=b)
    # Ribs, frame and roof edge.
    n = 18 if fine else 0
    for i in range(n):
        y = -L / 2 + 0.25 + i * (L - 0.5) / (n - 1)
        m.box((-W / 2 - 0.01, y, z + H / 2), (0.05, 0.1, H - 0.4), "body", 0xe2e2de)
    for zz in (z + 0.06, z + H - 0.08):
        m.box((0, 0, zz), (W + 0.1, L + 0.1, 0.16), "metal", 0x6d7478, bevel=0.015 if fine else 0)
    for x in (-1, 1):
        for y in (-1, 1):
            m.box((x * W / 2, y * L / 2, z + H / 2), (0.14, 0.14, H - 0.1), "metal", 0x6d7478)
    x = W / 2
    # Door and two windows with bars.
    m.box((x + 0.02, door, z + 1.12), (0.08, 0.95, 2.05), "matte", 0x5a6a72, bevel=b * 0.5)
    m.box((x + 0.06, door + 0.33, z + 1.05), (0.06, 0.05, 0.16), "metal", 0xc4c8c8)
    m.box((x + 0.065, door, z + 1.65), (0.02, 0.4, 0.45), "glass", GLASS)
    for y in (-2.0, 1.9) if abs(door) < 1 else (-0.9 if door > 0 else 0.9, -2.2 if door > 0 else 2.2):
        m.box((x + 0.02, y, z + 1.55), (0.08, 1.15, 0.95), "metal", 0xd4d6d2)
        m.box((x + 0.055, y, z + 1.55), (0.04, 1.0, 0.8), "glass", GLASS)
        for i in range(5 if fine else 2):
            m.box((x + 0.09, y - 0.4 + i * (0.2 if fine else 0.8), z + 1.55), (0.02, 0.025, 0.8), "metal", 0x4a5054)
    m.box((-0.2, -L / 2 - 0.2, z + 1.8), (0.8, 0.35, 0.55), "matte", 0xd4d6d0, bevel=b)
    m.box((-0.2, -L / 2 - 0.385, z + 1.8), (0.44, 0.02, 0.42), "matte", 0x33383b)


def build(fine):
    m = Kit()
    k = 6 if fine else 3
    for y in (-2.4, 0, 2.4):
        m.box((0, y, 0.1), (2.3, 0.4, 0.2), "concrete", 0x9c958a)
    cabin(m, 0.2, fine, 2.0)
    cabin(m, 0.2 + H, fine, 2.0)
    top = 0.2 + H
    # Landing before the upper door, steps down to -y.
    x0, x1 = W / 2 + 0.08, W / 2 + 1.0
    m.box(((x0 + x1) / 2, 1.95, top), (x1 - x0, 1.7, 0.07), "metal", 0x868c90)
    n = 12 if fine else 7
    y0, y1 = 1.1, -2.2
    for i in range(n):
        t = (i + 0.5) / n
        m.box(((x0 + x1) / 2, y0 + (y1 - y0) * t, top * (1 - t)), (x1 - x0 - 0.06, 0.27, 0.04), "metal", 0x99a0a3)
    for x in (x0 + 0.02, x1 - 0.02):
        lean(m, (x, y0, top), (x, y1, 0.02), 0.05, 0.2, "metal", 0x6d7478)
    x = x1 - 0.03
    m.tube((x, y0, top + 1.0), (x, y1, 1.0), 0.025, "metal", 0xb8862e, sides=k)
    m.tube((x, y0, top + 1.0), (x, 2.78, top + 1.0), 0.025, "metal", 0xb8862e, sides=k)
    m.tube((x, 2.78, top + 1.0), (x0, 2.78, top + 1.0), 0.025, "metal", 0xb8862e, sides=k)
    for y, z in ((y1, 0.0), (-0.55, top / 2), (y0, top), (2.78, top)):
        m.tube((x, y, z), (x, y, z + 1.0), 0.025, "metal", 0xb8862e, sides=k)
    for y in (1.15, 2.75):
        m.tube((x, y, 0), (x, y, top), 0.045, "metal", 0x6d7478, sides=k)
    # A blank board, helmets' colour bands, and a lamp.
    m.box((x0 - 0.03, -0.9, top + 2.3), (0.05, 1.7, 0.3), "matte", 0xc99a30)
    # The big plain faces of the middle level would take the dark of their corners all over.
    m.occlude(reach=1.2, strength=0.5 if fine else 0.12)
    grime(m, foot=0.25, high=0.7)
    for z in (0.2, top):
        m.box((W / 2 + 0.1, 2.0, z + 2.35), (0.14, 0.24, 0.1), "lamp", 0xffe8bc)
    return m


top = 0.2 + H
SIGN, PANE = 0xc99a30, 0x24343c


def plate(m, x, y, w, z0, z1, mat, col):
    """A flat piece on the front."""
    m.face([(x, y - w / 2, z0), (x, y + w / 2, z0), (x, y + w / 2, z1), (x, y - w / 2, z1)], mat, col)


def middle():
    m = Kit()
    x = W / 2
    slab(m, (-W / 2, W / 2), (-L / 2, L / 2), (0.1, 2 * H), "body", 0xe8e8e4, "bt")
    slab(m, (-W / 2 - 0.06, W / 2 + 0.06), (-L / 2 - 0.06, L / 2 + 0.06), (top - 0.14, top + 0.12), "metal", 0x6d7478, "bt")
    slab(m, (-W / 2 - 0.06, W / 2 + 0.06), (-L / 2 - 0.06, L / 2 + 0.06), (2 * H, top + H), "metal", 0x767d81, "b")
    for s in (-1, 1):
        plate(m, x + 0.03, s * (L / 2 - 0.05), 0.14, 0.1, 2 * H, "metal", 0x6d7478)
    for z in (0.2, top):
        plate(m, x + 0.05, 2.0, 0.95, z + 0.1, z + 2.15, "matte", 0x5a6a72)
        plate(m, x + 0.07, 2.0, 0.4, z + 1.42, z + 1.88, "glass", GLASS)
        plate(m, x + 0.12, 2.0, 0.24, z + 2.3, z + 2.4, "lamp", 0xffe8bc)
        for y in (-2.2, -0.9):
            plate(m, x + 0.04, y, 1.15, z + 1.08, z + 2.02, "metal", 0xd4d6d2)
            plate(m, x + 0.06, y, 1.0, z + 1.15, z + 1.95, "glass", GLASS)
        slab(m, (-0.6, 0.2), (-L / 2 - 0.37, -L / 2), (z + 1.52, z + 2.08), "matte", 0xd4d6d0, "bl")
    plate(m, x + 0.07, -0.9, 1.7, top + 2.12, top + 2.42, "matte", SIGN)
    # Stair: treads between two strings, the landing on posts, one rail.
    x0, x1 = x + 0.08, x + 1.0
    slab(m, (x0, x1), (1.1, 2.8), (top - 0.08, top), "metal", 0x868c90, "k")
    n, y0, y1 = 7, 1.1, -2.2
    for i in range(n):
        t, y = (i + 0.5) / n, y0 + (y1 - y0) * (i + 0.5) / n
        m.face([(x0, y - 0.15, top * (1 - t)), (x1, y - 0.15, top * (1 - t)), (x1, y + 0.15, top * (1 - t)), (x0, y + 0.15, top * (1 - t))], "metal", 0x99a0a3)
    strip(m, (x1 - 0.02, y0, top - 0.05), (x1 - 0.02, y1, 0.0), 0.2, "metal", 0x6d7478)
    x = x1 - 0.03
    pts = [(x, y1, 0.0), (x, y0, top), (x, 2.78, top)]
    for p, q in zip(pts, pts[1:]):
        strip(m, (*p[:2], p[2] + 1.0), (*q[:2], q[2] + 1.0), 0.07, "metal", 0xb8862e)
    for p in pts:
        strip(m, p, (*p[:2], p[2] + 1.0), 0.07, "metal", 0xb8862e)
    for y in (1.15, 2.75):
        m.tube((x, y, 0), (x, y, top), 0.06, "metal", 0x6d7478, sides=3, caps=False)
    return grime(m, foot=0.25, high=0.7)


far = Kit()
x = W / 2
slab(far, (-x, x), (-L / 2, L / 2), (0, top + H), "body", 0xe4e4e0, "b", {"t": 0x868c90})
for z in (0.2, top):
    plate(far, x + 0.03, 2.0, 1.0, z, z + 2.1, "matte", 0x5a6a72)
    for y in (-2.2, -0.9):
        plate(far, x + 0.04, y, 1.0, z + 1.1, z + 1.95, "glass", PANE)
plate(far, x + 0.05, 0, L, top - 0.15, top + 0.1, "metal", 0x767d81)
far.face([(x + 0.1, 1.1, top), (x + 0.1, -2.2, 0), (x + 1.0, -2.2, 0), (x + 1.0, 1.1, top)], "metal", 0x868c90, both=True)
far.face([(x + 0.1, 1.1, top), (x + 1.0, 1.1, top), (x + 1.0, 2.8, top), (x + 0.1, 2.8, top)], "metal", 0x868c90, both=True)
strip(far, (x + 1.0, -2.2, 0.9), (x + 1.0, 1.1, top + 0.9), 0.14, "metal", 0xb8862e)
save("buildings", "centre_site_hut", close=build(True), near=middle(), far=far)
