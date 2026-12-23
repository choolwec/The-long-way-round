"""Shade in front of a small house: a sheet roof on poles, a bench against the wall and a stool. 3.6 m along y, 1.7 m deep. The wall is at x = 0."""
from home_parts import *

L, D, HIGH, LOW = 3.6, 1.7, 2.42, 2.05


def shade_roof(lod):
    m = Kit()
    h = L / 2
    r = random.Random(4)
    s = 8 if lod == 0 else 3
    # Poles with the bark off, not quite straight.
    for i, y in enumerate((-h + 0.15, 0.1, h - 0.15)):
        a = r.uniform(-0.04, 0.04)
        if lod == 0:
            m.sweep([(D - 0.15, y, -0.3), (D - 0.13 + a, y + a, 0.9), (D - 0.15, y - a, LOW)], [0.055, 0.05, 0.045], "bark", 0x8a6f52, sides=s)
        else:
            m.tube((D - 0.15, y, -0.3), (D - 0.15, y, LOW), 0.055, "matte", 0x8a6f52, sides=s, caps=False)
    m.tube((D - 0.15, -h - 0.1, LOW + 0.02), (D - 0.15, h + 0.1, LOW + 0.03), 0.045, "matte", 0x7a6048, sides=s, caps=lod == 0)
    if lod == 0:
        for y in (-h + 0.2, 0, h - 0.2):
            m.tube((0, y, HIGH - 0.08), (D + 0.1, y, LOW + 0.03), 0.035, "matte", 0x7a6048, sides=6)
    n = 4
    for i in range(n):
        y0, y1 = -h - 0.1 + (L + 0.2) * i / n, -h - 0.1 + (L + 0.2) * (i + 1) / n + 0.04
        mat, c = [("metal", 0xa9adac), ("body", 0xf0f0f0), ("matte", 0x94745c), ("metal", 0x9a9d98)][i]
        z = 0.012 * (i % 2)
        if lod == 0:
            k = Kit()
            ribbed(k, 0, D + 0.25, y0, y1, HIGH + z, LOW + 0.04 + z, 6, mat, c, 0.02)
            k.paint(lambda p, nn, cc, kk: mix(cc, RUST, 0.6 * max(0, n3(p, 1.5, 3 * i) - 0.5 + 0.1 * p.x)))
            m.join(k)
        else:
            m.face([(0, y0, HIGH + z), (D + 0.25, y0, LOW + 0.04 + z), (D + 0.25, y1, LOW + 0.04 + z), (0, y1, HIGH + z)], mat, c)
    if lod:
        m.face([(0, -h - 0.1, HIGH - 0.02), (0, h + 0.1, HIGH - 0.02), (D + 0.25, h + 0.1, LOW + 0.02), (D + 0.25, -h - 0.1, LOW + 0.02)], "matte", 0x6d6052)
    # A swept floor of beaten earth, higher than the yard.
    m.box((D / 2, 0, -0.1), (D + 0.1, L + 0.1, 0.28), "matte", 0x9a7a60, bevel=0.05 if lod == 0 else 0, steps=1)
    # Bench, stool and a cloth on the bench.
    b = 0.012 if lod == 0 else 0
    bar(m, (0.12, -0.2, 0.44), (0.46, 1.45, 0.49), "matte", 0x8f6b48, b, "bu" if lod else "")
    for y in (-0.05, 1.3):
        bar(m, (0.18, y - 0.03, 0.04), (0.4, y + 0.03, 0.44), "matte", 0x7a5a3c, 0, "utb")
    if lod == 0:
        m.box((0.29, 0.95, 0.5), (0.345, 0.5, 0.012), "matte", 0x2f6a88)
        m.box((0.465, 0.95, 0.42), (0.01, 0.5, 0.16), "matte", 0x2f6a88)
        for i in range(4):
            m.box((0.472, 0.77 + 0.12 * i, 0.42), (0.004, 0.05, 0.12), "matte", 0xe0a03a)
        m.lathe([(0.15, 0.0), (0.12, 0.02), (0.1, 0.18), (0.16, 0.3), (0.17, 0.33), (0.13, 0.31), (0, 0.3)], "matte", 0x7a5236, at=(1.2, 0.35, 0.04), sides=14)
    else:
        plate(m, 0.47, 0.7, 1.2, 0.34, 0.49, "matte", 0x2f6a88)
        m.lathe([(0.13, 0), (0.17, 0.33), (0, 0.31)], "matte", 0x7a5236, at=(1.2, 0.35, 0.04), sides=4)
    m.occlude(0.5, 1.0)
    return weather(m, 0.4, 0.4, 0.06)


far = Kit()
h = L / 2
q = [(0, -h - 0.1, HIGH), (D + 0.25, -h - 0.1, LOW + 0.05), (D + 0.25, h + 0.1, LOW + 0.05), (0, h + 0.1, HIGH)]
far.face(q[:2] + [(D + 0.25, 0, LOW + 0.05), (0, 0, HIGH)], "metal", 0xa3a6a2)
far.face([(0, 0, HIGH), (D + 0.25, 0, LOW + 0.05)] + q[2:], "matte", 0x957a64)
far.face(q[::-1], "matte", 0x5a4f43)
for y in (-h + 0.15, h - 0.15):
    plate(far, D - 0.15, y - 0.06, y + 0.06, -0.3, LOW, "matte", 0x80674c, both=True)
slab(far, (0, -h, -0.24), (D, h, 0.04), "matte", 0x957760, "bu")
save("buildings", "home_lean_to", close=shade_roof(0), near=shade_roof(1), far=far)
