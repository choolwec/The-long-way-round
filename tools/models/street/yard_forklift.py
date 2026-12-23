"""Forklift with a pallet of boxes on its forks, 3.6 m long. The body takes the colour given by the game."""
from yard_common import *

DARK = 0x27292c


def wheel(m, x, y, r, wide, q):
    n = (6, 9, 20)[q]
    s = 1 if y > 0 else -1
    prof = [(r * 0.55, -wide / 2), (r * 0.92, -wide / 2), (r, -wide / 2 + 0.03), (r, wide / 2 - 0.03), (r * 0.92, wide / 2), (r * 0.55, wide / 2)] if q == 2 else [(r, -wide / 2), (r, wide / 2)]
    m.lathe(prof, "matte", DARK, at=(x, y, r), turn=(math.pi / 2, 0, 0), sides=n)
    for t in (1, -1):
        m.tube((x, y + t * (wide / 2 - (0.03 if q == 2 else 0)), r), (x, y + t * (wide / 2 - (0.05 if q == 2 else 0.02)), r), r * (0.56 if q == 2 else 1), "matte" if q < 2 else "metal", DARK if q < 2 else 0xc9c9c2, sides=n)


def simple():
    m = Kit()
    o = -0.62
    m.box((o - 0.05, 0, 0.7), (1.95, 1.0, 0.75), "body", 0xe8e8e8, top=(0.8, 0.95))
    m.box((o - 0.85, 0, 0.72), (0.5, 1.06, 0.72), "matte", 0x3a3d40)
    for x, r in ((0.55, 0.32), (-0.68, 0.26)):
        m.box((o + x, 0, r), (r * 1.8, 1.12, r * 2), "matte", DARK)
    m.box((o - 0.13, 0, 2.12), (1.1, 0.94, 0.04), "matte", DARK)
    for y in (0.45, -0.45):
        strip(m, (o + 0.72, y, 0.85), (o + 0.42, y, 2.12), 0.08, "matte", DARK, out=(0, 1, 0))
        strip(m, (o - 0.82, y, 1.0), (o - 0.68, y, 2.12), 0.08, "matte", DARK, out=(0, 1, 0))
        m.box((o + 1.03, y * 0.7, 1.12), (0.12, 0.09, 2.1), "matte", 0x33363a)
    m.box((o + 1.85, 0, 0.7), (1.05, 1.02, 0.95), "matte", 0xad8353)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    # Centred on the length with its load: the truck stands towards the back.
    o = -0.62
    slab(m, (o - 0.05, 0, 0.55), (1.95, 1.02, 0.5), "body", 0xffffff, q, 0.06)
    slab(m, (o - 0.78, 0, 0.72), (0.62, 1.06, 0.72), "matte", 0x3a3d40, q, 0.12)
    slab(m, (o - 0.45, 0, 0.98), (0.95, 0.86, 0.36), "body", 0xf2f2f2, q, 0.06)
    if q:
        slab(m, (o - 0.3, 0, 1.2), (0.5, 0.52, 0.12), "matte", DARK, q, 0.04)
        slab(m, (o - 0.58, 0, 1.45), (0.12, 0.5, 0.5), "matte", DARK, q, 0.05, turn=(0, -0.15, 0))
        slab(m, (o + 0.62, 0, 1.0), (0.3, 0.8, 0.5), "body", 0xe8e8e8, q, 0.04, turn=(0, -0.2, 0))
        rod(m, (o + 0.5, 0.0, 1.15), (o + 0.28, 0.0, 1.45), 0.025, "matte", DARK, q)
        if q == 2:
            m.lathe([(0.15, -0.015), (0.18, 0), (0.15, 0.015)], "matte", DARK, at=(o + 0.28, 0, 1.45), turn=(0, -0.65, 0), sides=16)
    # Guard over the driver.
    r = (0.04, 0.035, 0.028)[q]
    top = 2.12
    for s in (1, -1):
        y = s * 0.45
        for a, b in (((o + 0.72, y, 0.85), (o + 0.42, y, top)), ((o - 0.82, y, 1.05), (o - 0.68, y, top)), ((o + 0.42, y, top), (o - 0.68, y, top))):
            rod(m, a, b, r, "matte", DARK, q, sides=(3, 4, 8))
    if q:
        for i in range(7 if q == 2 else 4):
            x = o - 0.66 + 1.06 * i / (6 if q == 2 else 3)
            m.box((x, 0, top), (0.035, 0.9, 0.03), "matte", DARK)
        m.lathe([(0.06, top + 0.02), (0.06, top + 0.12), (0, top + 0.16)], "lamp", 0xe88a1c, at=(o - 0.6, 0.3, 0), sides=10 if q == 2 else 5)
    for y in (0.46, -0.46):
        wheel(m, o + 0.55, y, 0.32, 0.2, q)
        wheel(m, o - 0.68, y, 0.26, 0.18, q)
    # Mast and forks.
    x = o + 1.03
    for s in (1, -1):
        m.box((x, s * 0.32, 1.12), (0.12, 0.09, 2.1), "matte", 0x33363a)
        if q == 2:
            m.box((x + 0.05, s * 0.23, 1.12), (0.09, 0.05, 2.0), "metal", STEEL)
            m.tube((x - 0.02, s * 0.12, 0.2), (x - 0.02, s * 0.12, 1.9), 0.03, "metal", 0xc9ccce, sides=8)
    if q:
        for z in (0.2, 1.2, 2.12):
            m.box((x - 0.02, 0, z), (0.1, 0.72, 0.09), "matte", 0x33363a)
        for z in (0.3, 0.62):
            m.box((x + 0.12, 0, z), (0.05, 0.95, 0.08), "matte", DARK)
        for s in (1, -1):
            m.box((x + 0.17, s * 0.25, 0.45), (0.04, 0.11, 0.62), "metal", STEEL)
            m.box((x + 0.65, s * 0.25, 0.17), (1.0, 0.11, 0.04), "metal", STEEL)
    # Load: a pallet with boxes.
    px = x + 0.82
    pallet(m, q, px, 0, 0.19)
    if q:
        for i, (dx, dy, dz, a, b, h, c) in enumerate(((-0.27, -0.26, 0, 0.5, 0.48, 0.42, 0xb58a58), (0.26, -0.25, 0, 0.5, 0.5, 0.42, 0xa97e4e), (-0.27, 0.26, 0, 0.5, 0.5, 0.42, 0xad8353), (0.26, 0.26, 0, 0.5, 0.48, 0.42, 0xb99062), (-0.1, 0.0, 0.42, 0.62, 0.6, 0.38, 0xb08656))):
            slab(m, (px + dx, dy, 0.335 + dz + h / 2), (a, b, h), "matte", c, q, 0.012)
            if q == 2:
                m.box((px + dx, dy, 0.335 + dz + h + 0.001), (a - 0.02, 0.06, 0.004), "matte", 0xd8c49a)
    else:
        m.box((px, 0, 0.7), (1.02, 1.0, 0.8), "matte", 0xad8353)
    return m


def pallet(m, q, x, y, z, lx=1.1, ly=1.05, c=0xa9824f):
    """A pallet with its underside at z, 0.145 m high."""
    if q == 0:
        return m.box((x, y, z + 0.07), (lx, ly, 0.14), "matte", c)
    n = 6 if q == 2 else 3
    for i in range(n):
        m.box((x + lx * ((i + 0.5) / n - 0.5), y, z + 0.134), (lx / n * 0.8, ly, 0.022), "matte", shade(c, 0.88 + 0.2 * ((i * 5) % 4) / 3))
    for k in (-1, 0, 1):
        m.box((x, y + k * (ly / 2 - 0.05), z + 0.062), (lx * 0.98, 0.09, 0.12), "matte", shade(c, 0.72))
    return m


if __name__ == "__main__":
    finish("yard_forklift", build, near=390, far=70, foot=0.4, dust=0.35)
