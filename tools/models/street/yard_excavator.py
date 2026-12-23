"""Tracked excavator, 8.6 m long, with its bucket on the ground in front."""
from yard_common import *

YELLOW, DARK, STEELY = 0xdf9f1c, 0x26282b, 0x9aa0a4


def bar2(m, a, b, w0, w1, wide, mat, col, q, bevel=0.03):
    """A plate beam in the xz plane from a to b, w0 deep at a and w1 at b."""
    ax, az = a
    bx, bz = b
    d = math.hypot(bx - ax, bz - az)
    n = (-(bz - az) / d, (bx - ax) / d)
    pts = [(ax - n[0] * w0 / 2, az - n[1] * w0 / 2), (bx - n[0] * w1 / 2, bz - n[1] * w1 / 2), (bx + n[0] * w1 / 2, bz + n[1] * w1 / 2), (ax + n[0] * w0 / 2, az + n[1] * w0 / 2)]
    return m.loft([[(x, wide / 2, z) for x, z in pts], [(x, -wide / 2, z) for x, z in pts]], mat, col, bevel=bevel if q == 2 else 0)


def ram(m, a, b, y, r, q):
    """Hydraulic cylinder with a bright rod."""
    a, b = Vector((a[0], y, a[1])), Vector((b[0], y, b[1]))
    c = a.lerp(b, 0.58)
    n = (3, 5, 12)[q]
    m.tube(a, c, r, "matte", DARK, sides=n, caps=q == 2)
    m.tube(c, b, r * 0.6, "metal", 0xd2d6d8, sides=n, caps=False)


def simple():
    m = Kit()
    for s in (1, -1):
        m.box((0, s * 1.05, 0.42), (3.7, 0.56, 0.84), "matte", 0x35322f, top=(0.8, 1))
    m.box((-0.2, -0.1, 1.45), (2.5, 2.3, 1.0), "matte", YELLOW)
    m.box((-1.75, 0, 1.48), (0.7, 2.5, 0.95), "matte", 0x33363a, top=(0.7, 0.9))
    m.box((0.55, 0.78, 2.3), (1.3, 0.98, 1.1), "glass", 0x3a4038, top=(0.75, 1))
    m.box((0.47, 0.78, 2.84), (1.35, 1.0, 0.08), "matte", YELLOW)
    for a, b, k in (((0.75, 1.45), (2.55, 3.85), 0.5), ((2.4, 3.75), (4.45, 3.6), 0.42), ((4.05, 4.15), (5.15, 1.15), 0.3)):
        m.box(((a[0] + b[0]) / 2, -0.05, (a[1] + b[1]) / 2), (math.dist(a, b), 0.34, k), "matte", YELLOW, turn=(0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0))
    m.box((5.2, -0.05, 0.62), (0.95, 1.04, 1.2), "metal", 0x55504a, top=(0.4, 1))
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    # Tracks.
    for s in (1, -1):
        y = s * 1.05
        r, hx = 0.42, 1.45
        n = (2, 4, 9)[q]
        loop = [(hx + r * math.cos(a), r + r * math.sin(a)) for a in [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]] + [(-hx + r * math.cos(a), r + r * math.sin(a)) for a in [math.pi / 2 + math.pi * i / n for i in range(n + 1)]]
        m.loft([[(x, y + 0.27, z) for x, z in loop], [(x, y - 0.27, z) for x, z in loop]], "matte", 0x35322f)
        if q == 2:
            # Shoes round the track, wheels inside.
            step = 0.2
            for i in range(int(hx * 2 / step)):
                x = -hx + step * (i + 0.5)
                m.box((x, y, 2 * r + 0.012), (0.15, 0.56, 0.035), "matte", 0x47423d)
            for x0, sg in ((hx, 1), (-hx, -1)):
                for i in range(6):
                    a = -math.pi / 2 + math.pi * (i + 0.5) / 6
                    m.box((x0 + sg * (r + 0.012) * math.cos(a), y, r + (r + 0.012) * math.sin(a)), (0.035, 0.56, 0.15), "matte", 0x47423d, turn=(0, -a if sg > 0 else a, 0))
            for x, rr in ((hx, 0.3), (-hx, 0.3), (-0.8, 0.13), (-0.27, 0.13), (0.27, 0.13), (0.8, 0.13)):
                z = r if rr > 0.2 else 0.17
                m.tube((x, y + 0.29 * s, z), (x, y + 0.2 * s, z), rr, "matte", shade(YELLOW, 0.7), sides=14)
        m.box((0, y + s * 0.02, r), (hx * 1.7, 0.56, 0.26), "matte", shade(YELLOW, 0.65))
    m.box((0, 0, 0.58), (1.5, 1.7, 0.4), "matte", DARK)
    if q:
        m.tube((0, 0, 0.7), (0, 0, 0.98), 0.62, "metal", 0x4a4d50, sides=20 if q == 2 else 10)
    # House with a rounded counterweight.
    slab(m, (-0.35, -0.0, 1.1), (3.1, 2.5, 0.24), "matte", YELLOW, q, 0.03)
    n = (2, 4, 10)[q]
    arc = [(-1.5 - 0.62 * math.cos(a) ** 0.6, 1.25 * math.sin(a)) for a in [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]]
    arc = [(-1.4, -1.25)] + arc[1:-1] + [(-1.4, 1.25)]
    m.loft([[(x, y, z) for x, y in arc[::-1]] for z in (1.0, 1.95)], "matte", 0x33363a, bevel=0.05 if q == 2 else 0)
    slab(m, (-0.6, -0.12, 1.6), (1.7, 2.22, 0.82), "matte", YELLOW, q, 0.05)
    slab(m, (0.66, -0.8, 1.5), (0.95, 0.85, 0.6), "matte", YELLOW, q, 0.05)
    if q:
        for i in range(8 if q == 2 else 3):
            k = 8 if q == 2 else 3
            m.box((-1.25 + 1.2 * (i + 0.5) / k, -1.236, 1.62), (1.2 / k * 0.55, 0.02, 0.45), "matte", DARK)
        m.tube((-1.0, -0.5, 2.0), (-1.0, -0.5, 2.42), 0.06, "metal", 0x4a4238, sides=10 if q == 2 else 5)
        m.box((-0.5, 0.35, 2.03), (1.1, 0.9, 0.06), "matte", shade(YELLOW, 0.92), bevel=0.02 if q == 2 else 0)
    # Cab: dark glass within a frame.
    cx, cy, cw = 0.55, 0.78, 0.98
    side = [(-0.72, 1.22), (0.78, 1.22), (0.86, 1.75), (0.55, 2.78), (-0.72, 2.78)]
    m.loft([[(cx + x, cy + cw / 2 - 0.03, z) for x, z in side][::-1], [(cx + x, cy - cw / 2 + 0.03, z) for x, z in side][::-1]], "glass", 0x27343b)
    slab(m, (cx - 0.08, cy, 2.82), (1.4, cw + 0.04, 0.1), "matte", YELLOW, q, 0.03)
    if q:
        r = 0.04 if q == 2 else 0.05
        for s in (1, -1):
            y = cy + s * (cw / 2 - 0.02)
            for (x0, z0), (x1, z1) in zip(side, side[1:] + side[:1]):
                m.tube((cx + x0, y, z0), (cx + x1, y, z1), r, "matte", YELLOW, sides=6 if q == 2 else 3, caps=False)
            m.box((cx + 0.0, y, 1.48), (1.44, 0.03, 0.5), "matte", YELLOW)
            if q == 2:
                m.tube((cx - 0.05, y, 1.25), (cx - 0.05, y, 2.75), r * 0.8, "matte", YELLOW, sides=6, caps=False)
        if q == 2:
            m.box((cx + 0.2, cy, 2.9), (0.12, 0.6, 0.06), "matte", DARK)
            for y in (0.2, -0.2):
                m.box((cx + 0.28, cy + y, 2.92), (0.08, 0.18, 0.12), "headlamp", 0xf2ead2)
            m.sweep([(cx + 0.8, cy + 0.52, 1.8), (cx + 0.95, cy + 0.66, 1.9), (cx + 0.95, cy + 0.66, 2.1)], 0.015, "matte", DARK, sides=5)
            m.box((cx + 0.95, cy + 0.68, 2.18), (0.03, 0.18, 0.26), "matte", DARK, bevel=0.01)
            for i in range(3):
                m.box((0.95, cy + 0.42, 0.62 + 0.0 * i), (0.1, 0.1, 0.1), "matte", DARK)
            # Handrails.
            m.sweep([(-0.2, -1.2, 2.0), (-0.2, -1.2, 2.32), (-1.3, -1.2, 2.32), (-1.3, -1.2, 2.0)], 0.02, "matte", DARK, sides=5)
    # Boom, stick and bucket.
    y = -0.05
    p0, p1, p2, p3 = (0.75, 1.45), (2.55, 3.75), (4.35, 3.55), (5.15, 1.15)
    part = Kit()
    bar2(part, p0, p1, 0.42, 0.62, 0.36, "matte", YELLOW, q)
    bar2(part, (p1[0] - 0.18, p1[1] - 0.05), p2, 0.6, 0.3, 0.34, "matte", YELLOW, q)
    bar2(part, (4.05, 4.15), p3, 0.3, 0.24, 0.28, "matte", YELLOW, q)
    m.join(part, at=(0, y, 0))
    for s in ((1, -1) if q else (0,)):
        ram(m, (0.95, 1.05), (2.45, 3.1), y + s * 0.3, 0.075, q)
    ram(m, (2.3, 4.05), (4.0, 4.2), y, 0.08, q)
    ram(m, (4.35, 3.75), (5.25, 1.75), y, 0.06, q)
    if q:
        for x, z in ((p2[0], p2[1]), (p3[0], p3[1]), (2.5, 3.35)):
            m.tube((x, y - 0.25, z), (x, y + 0.25, z), 0.075, "metal", STEELY, sides=10 if q == 2 else 5)
        bar2(m, (5.2, 1.7), (5.5, 1.2), 0.1, 0.1, 0.3, "metal", 0x5a5d60, q, 0.01)
    # Bucket: a curved shell, open towards the cab.
    n = (2, 4, 9)[q]
    outer = [(5.05 + 0.62 * math.sin(a), 0.62 - 0.62 * math.cos(a)) for a in [math.pi * (1.02 - 1.12 * i / n) for i in range(n + 1)]]
    inner = [(5.05 + (x - 5.05) * 0.87, 0.62 + (z - 0.62) * 0.87) for x, z in outer]
    prof = outer + inner[::-1]
    m.loft([[(x, y + 0.52, z) for x, z in prof][::-1], [(x, y - 0.52, z) for x, z in prof][::-1]], "metal", 0x55504a)
    for s in (1, -1):
        part = Kit().face([(x, y + s * 0.5, z) for x, z in outer], "metal", 0x55504a, both=True)
        m.join(part)
    if q:
        x, z = outer[-1]
        for i in range(5):
            m.box((x - 0.08, y - 0.44 + 0.22 * i, z + 0.02), (0.24, 0.09, 0.06), "metal", 0xa9a49a, turn=(0, 0.1, 0))
    return m


if __name__ == "__main__":
    finish("yard_excavator", build, near=330, far=100, foot=0.8, dust=0.55, rust=0.0, patch=0.08, shadow=0.55)
