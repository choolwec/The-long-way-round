"""Power line for the edge of town.
street_power_pole    timber pole with a crossarm along y and three insulators; the wires meet it at 8.32 m
street_power_pole_2  the same with a transformer
street_wire          three wires over 40 m along x, to be stretched; its ends are at z = 0, placed at 8.32 m"""
from street_common import *

WOOD, IRON, CLAY = 0x8a7059, 0x7d7a74, 0x6d3d2c
TOP = 8.32
YS = (-0.85, 0.12, 0.85)


def pole(box):
    m = Kit()
    s = 12
    prof = [(0.155, 0), (0.15, 0.6), (0.145, 2.0), (0.125, 5.0), (0.105, 8.55), (0, 8.6)]
    m.lathe(prof, "bark", WOOD, sides=s)
    m.box((0.12, 0, 7.95), (0.1, 2.0, 0.12), "bark", shade(WOOD, 0.9), bevel=0.012, steps=1)
    for y in YS:
        x = 0.12
        m.tube((x, y, 7.95), (x, y, 8.16), 0.012, "metal", IRON, sides=6)
        m.lathe([(0.03, 8.1), (0.062, 8.12), (0.06, 8.17), (0.035, 8.18), (0.052, 8.2), (0.05, 8.25), (0.028, 8.26), (0.034, 8.31), (0, 8.33)], "matte", CLAY, at=(x, y, 0), sides=12)
    for s2 in (1, -1):
        m.tube((0.12, 0.62 * s2, 7.9), (0.1, 0, 7.4), 0.018, "metal", IRON, sides=6, caps=False)
    m.box((-0.0, 0, 2.6), (0.32, 0.03, 0.02), "metal", IRON)
    # A plate that warns: a yellow diamond.
    q = [(0.15, 0, 2.05), (0.15, 0.13, 2.2), (0.15, 0, 2.35), (0.15, -0.13, 2.2)]
    m.face(q, "matte", 0xe3ab2d)
    m.face([(0.153, 0.03, 2.29), (0.153, -0.035, 2.19), (0.153, 0.005, 2.19), (0.153, -0.03, 2.11), (0.153, 0.04, 2.215), (0.153, 0.0, 2.215)][:3][::-1], "matte", 0x222222)
    # Bands of tin that keep climbers and rats off.
    for z in (3.1, 3.3):
        m.lathe([(0.147, z), (0.146, z + 0.12)], "metal", 0xa39d92, sides=12)
    for i in range(6):
        m.tube((0, 0.1 * (1 if i % 2 else -1), 4.0 + i * 0.4), (0, 0.27 * (1 if i % 2 else -1), 4.02 + i * 0.4), 0.01, "metal", IRON, sides=5)
    if box:
        n = 16
        m.box((0.32, 0, 5.62), (0.5, 0.12, 0.1), "metal", IRON)
        m.box((0.32, 0, 6.62), (0.5, 0.08, 0.06), "metal", IRON)
        m.lathe([(0.0, 5.66), (0.27, 5.67), (0.29, 5.72), (0.29, 6.48), (0.31, 6.5), (0.31, 6.55), (0.2, 6.62), (0, 6.65)], "metal", 0x9da094, at=(0.45, 0, 0), sides=n)
        for i in range(12):
            a = i / 12 * math.tau
            m.box((0.45 + 0.32 * math.cos(a), 0.32 * math.sin(a), 6.07), (0.09, 0.012, 0.62), "metal", 0x8f9286, turn=(0, 0, a))
        for y in (-0.13, 0.13):
            m.lathe([(0.04, 6.6), (0.055, 6.66), (0.035, 6.7), (0.05, 6.74), (0.03, 6.78), (0.02, 6.86), (0, 6.87)], "matte", CLAY, at=(0.45, y, 0), sides=10)
        for y, t in ((-0.13, -0.85), (0.13, 0.12)):
            m.sweep([(0.45, y, 6.84), (0.5, (y + t) / 2, 7.3), (0.12, t, 8.05)], 0.01, "matte", DARK, sides=4)
        # The house supply runs down the pole.
        m.tube((0.12, 0.12, 0.2), (0.1, 0.1, 5.7), 0.022, "matte", DARK, sides=6, caps=False)
    return finish(m, earth=0.55, high=0.9, strength=0.45, reach=0.8)


def light(box, near):
    m = Kit()
    m.tube((0, 0, 0), (0, 0, 8.6), 0.155, "bark", WOOD, sides=4 if near else 3, r2=0.105, caps=False)
    hull(m, (0.12, 0, 7.95), (0.1, 2.0, 0.13), "bark", shade(WOOD, 0.88), "xXyYZ" if near else "xXZ")
    if near:
        for y in YS:
            m.lathe([(0.065, 7.98), (0, 8.36)], "matte", CLAY, at=(0.12, y, 0), sides=4)
        for s2 in (1, -1):
            m.face([(0.12, 0.62 * s2, 7.9), (0.12, 0.62 * s2, 7.85), (0.11, 0, 7.37), (0.11, 0, 7.43)], "metal", IRON, both=True)
    if box:
        n = 6 if near else 4
        m.lathe([(0.3, 5.66), (0.3, 6.5), (0, 6.66)], "metal", 0x9da094, at=(0.45, 0, 0), sides=n)
        if near:
            m.face([(0.45 + 0.28 * math.cos(-i / n * math.tau), 0.28 * math.sin(-i / n * math.tau), 5.67) for i in range(n)], "metal", 0x77796f)
            for a, b in (((0.45, -0.13, 6.6), (0.12, -0.85, 8.05)), ((0.45, 0.13, 6.6), (0.12, 0.12, 8.05))):
                rod(m, a, b, 0.014, "matte", DARK)
    return m


def wire(n, r, col=0x2e2f31):
    """Each wire is a thin strip with three sides, so that it is seen from everywhere."""
    m = Kit()
    for y in YS:
        pts = [(-20 + 40 * i / n, y, -0.95 * (1 - ((i / n) * 2 - 1) ** 2)) for i in range(n + 1)]
        sec = [Vector((0, r * math.cos(a), r * math.sin(a))) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
        m.loft([[Vector(p) + s for s in sec] for p in pts], "matte", col, caps=False)
    return m


save("street", "street_power_pole", close=pole(False), near=lite(light(False, True)), far=light(False, False))
save("street", "street_power_pole_2", close=pole(True), near=lite(light(True, True)), far=light(True, False))
# Far away two wires stand for three.
far = Kit()
for y in (YS[0], YS[2]):
    p = [(-20 + 40 * i / 3, y, -0.95 * (1 - (i / 1.5 - 1) ** 2)) for i in range(4)]
    for a, b in zip(p, p[1:]):
        far.face([(a[0], y - 0.03, a[2] - 0.045), (b[0], y - 0.03, b[2] - 0.045), (b[0], y + 0.03, b[2] + 0.045), (a[0], y + 0.03, a[2] + 0.045)], "matte", 0x3a3b3d, both=True)
save("street", "street_wire", close=wire(16, 0.014), near=wire(5, 0.028), far=far)
