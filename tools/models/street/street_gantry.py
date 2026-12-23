"""Sign gantry over the lanes of a big road, in three parts, because roads have all widths:
street_gantry_post   one lattice post on its plinth; the beam rests at 6.1 m
street_gantry_beam   1.5 m of beam along y, to be repeated; stands on z = 0, placed at 6.1 m
street_gantry_panel  a blank board 2.9 m wide, to be stretched along y to its lane; looks back along -x, its face at x = -0.05"""
from street_common import *

GREY, GREEN = 0xa39d92, 0x2c8451


def bar(m, a, b, r, sides=6):
    return m.tube(a, b, r, "metal", GREY, sides=sides, caps=False)


def gantry_post():
    m = Kit()
    m.box((0, 0, 0.3), (1.15, 0.72, 0.6), "concrete", 0xb3aca0, bevel=0.05, top=(0.9, 0.88))
    # Warning stripes on the end that meets the traffic.
    for i in range(4):
        m.box((-0.553 + 0.0, 0, 0.09 + i * 0.13), (0.012, 0.6, 0.065), "matte", 0xd9ac2f if i % 2 == 0 else DARK, turn=(0, 0.095, 0))
    for sx in (1, -1):
        m.box((0.27 * sx, 0, 0.62), (0.3, 0.34, 0.03), "metal", shade(GREY, 0.8), bevel=0.005, steps=1)
        for sy in (1, -1):
            m.lathe([(0.02, 0.63), (0.02, 0.67), (0, 0.67)], "metal", shade(GREY, 0.6), at=(0.38 * sx, 0.13 * sy, 0), sides=6)
    for sx in (1, -1):
        prof = [(0.09, 0.6), (0.09, 1.2), (0.085, 6.85)] + ([(0.05, 6.88)]) + [(0, 6.88)]
        m.lathe(prof, "metal", GREY, at=(0.27 * sx, 0, 0), sides=12)
    n = 6
    for i in range(n + 1):
        z = 0.95 + i * 5.05 / n
        bar(m, (-0.27, 0, z), (0.27, 0, z), 0.035)
        if i < n:
            s = 1 if i % 2 else -1
            bar(m, (-0.27 * s, 0, z), (0.27 * s, 0, z + 5.05 / n), 0.032)
    m.box((0.02, 0.1, 1.5), (0.34, 0.14, 0.5), "metal", 0x8b8a80, bevel=0.012)
    for i in range(14):
        bar(m, (0.27, 0.08, 1.9 + i * 0.32), (0.27, 0.32, 1.9 + i * 0.32), 0.012, 3)
    bar(m, (0.27, 0.32, 1.8), (0.27, 0.32, 6.2), 0.014, 3)
    return finish(m)


def beam():
    m = Kit()
    L = 0.75
    pts = [(x, z) for x in (-0.27, 0.27) for z in (0.06, 0.64)]
    for x, z in pts:
        m.tube((x, -L, z), (x, L, z), 0.055, "metal", GREY, sides=8, caps=False)
    for x in (-0.27, 0.27):
        bar(m, (x, -L, 0.06), (x, 0, 0.64), 0.028)
        bar(m, (x, 0, 0.64), (x, L, 0.06), 0.028)
        bar(m, (x, 0, 0.06), (x, 0, 0.64), 0.022)
    for z in (0.06, 0.64):
        bar(m, (-0.27, -L, z), (0.27, 0, z), 0.024)
        bar(m, (-0.27, 0, z), (0.27, L, z), 0.024)
        bar(m, (-0.27, 0, z), (0.27, 0, z), 0.022)
    m.box((0, 0, 0.1), (0.4, 1.5, 0.02), "metal", shade(GREY, 0.75))
    return finish(m, high=0, strength=0.4)


def panel():
    m = Kit()
    out = rounded([(-1.45, 0.0), (1.45, 0.0), (1.45, 1.7), (-1.45, 1.7)], 0.13, 4)
    shift = [(u, v - 0.85) for u, v in out]
    at = (0.0, 0, 0.85)
    n = len(shift)
    inset = lambda d: [(u - math.copysign(d, u), v - math.copysign(d, v)) for u, v in shift]
    ring = lambda pts, x: [on_face(u, v, x, at) for u, v in pts]
    a, b, c = ring(shift, -0.05), ring(inset(0.035), -0.05), ring(inset(0.075), -0.05)
    for p, q, col in ((a, b, GREEN), (b, c, WHITE)):
        for j in range(n):
            k = (j + 1) % n
            m.face([p[j], p[k], q[k], q[j]], "matte", col)
    m.face(c, "matte", GREEN)
    r = ring(shift, 0.0)
    m.face(r[::-1], "metal", 0x9d978c)
    for j in range(n):
        k = (j + 1) % n
        m.face([a[k], a[j], r[j], r[k]], "metal", 0x8f897f)
    # Stiffening rails, and the hangers to the beam.
    for z in (0.3, 0.85, 1.4):
        m.box((0.03, 0, z), (0.06, 2.7, 0.07), "metal", 0x8f897f)
    for y in (-0.9, 0.9):
        m.box((0.075, y, 0.95), (0.07, 0.08, 1.5), "metal", GREY)
    # Lights on arms below the board.
    for y in (-0.7, 0.7):
        m.tube((0.05, y, 0.06), (-0.62, y, -0.1), 0.018, "metal", GREY, sides=6, caps=True)
        m.box((-0.62, y, -0.1), (0.14, 0.34, 0.07), "metal", 0x55585a, bevel=0.012, steps=1)
        m.box((-0.6, y, -0.055), (0.09, 0.28, 0.02), "lamp", 0xffe9c4)
    return finish(m, high=0, uneven=0.04, strength=0.45)


def near_post():
    m = Kit()
    hull(m, (0, 0, 0.3), (1.15, 0.72, 0.6), "concrete", 0xb3aca0, top=(0.9, 0.88))
    for z in (0.16, 0.42):
        m.face([on_face(u * 0.3, v * 0.07, 0.095 * (z + v * 0.07), (-0.59, 0, z)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "matte", 0xd9ac2f)
    for x in (-0.27, 0.27):
        m.tube((x, 0, 0.6), (x, 0, 6.88), 0.1, "metal", GREY, sides=4)
    n = 6
    for i in range(n):
        z, s = 0.95 + i * 5.05 / n, 1 if i % 2 else -1
        rod(m, (-0.27 * s, 0, z), (0.27 * s, 0, z + 5.05 / n), 0.04, "metal", GREY)
    return lite(m)


def near_beam():
    m = Kit()
    for x in (-0.27, 0.27):
        for z in (0.06, 0.64):
            m.tube((x, -0.75, z), (x, 0.75, z), 0.06, "metal", GREY, sides=3, caps=False)
        for a, b in ((0.06, 0.64), (0.64, 0.06)):
            y = -0.75 if a < b else 0.0
            m.face([(x, y, a - 0.03), (x, y + 0.75, b - 0.03), (x, y + 0.75, b + 0.03), (x, y, a + 0.03)], "metal", shade(GREY, 0.9), both=True)
    m.face([(-0.2, -0.75, 0.1), (0.2, -0.75, 0.1), (0.2, 0.75, 0.1), (-0.2, 0.75, 0.1)], "metal", shade(GREY, 0.75), both=True)
    return finish(m, high=0, strength=0.3)


def near_panel():
    m = Kit()
    out = rounded([(-1.45, -0.85), (1.45, -0.85), (1.45, 0.85), (-1.45, 0.85)], 0.13, 1)
    inner = lambda d: [(u - math.copysign(d, u), v - math.copysign(d, v)) for u, v in out]
    card(m, [(out, GREEN), (inner(0.035), WHITE), (inner(0.075), GREEN)], (-0.035, 0, 0.85))
    for y in (-0.9, 0.9):
        hull(m, (0.05, y, 0.95), (0.13, 0.08, 1.5), "metal", GREY, "XyY")
    for y in (-0.7, 0.7):
        rod(m, (0.05, y, 0.06), (-0.62, y, -0.1), 0.025, "metal", GREY)
        hull(m, (-0.62, y, -0.1), (0.14, 0.34, 0.07), "metal", 0x55585a, "xyYz")
        hull(m, (-0.61, y, -0.06), (0.1, 0.28, 0.02), "lamp", 0xffe9c4, "Z")
    return finish(m, high=0, uneven=0.03, strength=0.3)


far = hull(Kit(), (0, 0, 0.3), (1.05, 0.66, 0.6), "concrete", 0xa39c90)
hull(far, (0, 0, 3.74), (0.7, 0.14, 6.28), "metal", GREY)
save("street", "street_gantry_post", close=gantry_post(), near=near_post(), far=far)
far = hull(Kit(), (0, 0, 0.35), (0.6, 1.5, 0.62), "metal", shade(GREY, 0.85), "xXzZ")
save("street", "street_gantry_beam", close=beam(), near=near_beam(), far=far)
far = hull(Kit(), (-0.02, 0, 0.85), (0.06, 2.9, 1.7), "matte", GREEN)
hull(far, (-0.62, 0, -0.1), (0.12, 1.7, 0.07), "metal", 0x55585a)
save("street", "street_gantry_panel", close=panel(), near=near_panel(), far=far)
