"""Crash barrier, 6 m along x, to be repeated. The same from both sides, so that it serves on a median as well."""
from street_common import *

ZINC = 0xb4aea3
Z = 0.62


def rail(m, s):
    """The waved beam on one side: s is 1 for the left and -1 for the right."""
    prof = [(-0.155, 0.035), (-0.13, 0.055), (-0.1, 0.1), (-0.055, 0.115), (-0.03, 0.09), (0, 0.055), (0.03, 0.09), (0.055, 0.115), (0.1, 0.1), (0.13, 0.055), (0.155, 0.035)]
    for (z0, y0), (z1, y1) in zip(prof, prof[1:]):
        k = 0.86 if abs(z0 + z1) < 0.13 else 1.0
        q = [(-3, y0 * s, Z + z0), (3, y0 * s, Z + z0), (3, y1 * s, Z + z1), (-3, y1 * s, Z + z1)]
        m.face(q if s < 0 else q[::-1], "metal", shade(ZINC, k))
    # The lap where two lengths meet, with its bolts, and a reflector.
    for x in (-2.83, -2.6):
        for z in (-0.075, 0.075):
            m.lathe([(0.018, 0), (0.014, 0.014), (0, 0.016)], "metal", shade(ZINC, 0.6), at=(x, 0.112 * s, Z + z), turn=(-math.pi / 2 * s, 0, 0), sides=6)
    m.box((0, 0.085 * s, Z), (0.09, 0.05, 0.07), "matte", 0xe0ae2c)


def barrier():
    m = Kit()
    for s in (1, -1):
        rail(m, s)
    for x in (-2, 0, 2):
        m.box((x, 0, 0.37), (0.012, 0.07, 0.8), "metal", shade(ZINC, 0.75))
        for sx in (1, -1):
            m.box((x + 0.045 * sx, 0, 0.37), (0.09, 0.009, 0.8), "metal", shade(ZINC, 0.75))
    return finish(m, strength=0.45, reach=0.6)


def near():
    m = Kit()
    for s in (1, -1):
        prof = [(-0.155, 0.05), (-0.07, 0.115), (0.0, 0.06), (0.075, 0.115), (0.155, 0.05)]
        for i, ((z0, y0), (z1, y1)) in enumerate(zip(prof, prof[1:])):
            q = [(-3, y0 * s, Z + z0), (3, y0 * s, Z + z0), (3, y1 * s, Z + z1), (-3, y1 * s, Z + z1)]
            m.face(q if s < 0 else q[::-1], "metal", shade(ZINC, 0.88 if i in (1, 2) else 1.0))
    for x in (-2, 0, 2):
        m.face([(x - 0.05, 0, 0), (x + 0.05, 0, 0), (x + 0.05, 0, 0.6), (x - 0.05, 0, 0.6)], "metal", shade(ZINC, 0.7), both=True)
    return finish(m, strength=0.35, reach=0.5, earth=0.3)


far = hull(Kit(), (0, 0, Z), (6, 0.2, 0.31), "metal", ZINC, "yYZ")
for x in (-2, 2):
    far.face([(x - 0.05, 0, 0), (x + 0.05, 0, 0), (x + 0.05, 0, 0.5), (x - 0.05, 0, 0.5)], "metal", shade(ZINC, 0.7), both=True)
save("street", "street_guardrail", close=barrier(), near=near(), far=far)
