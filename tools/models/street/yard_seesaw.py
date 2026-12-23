"""Two seesaws on one steel stand, with tyres let into the ground under their ends. One beam takes the colour given by the game."""
from yard_common import *

TILT, L = 0.2, 1.75


def build(q):
    m = Kit()
    m.join(single(q, "body", 0xffffff), at=(0, 0.62, 0))
    m.join(single(q, "matte", 0x2f6fae), at=(0, -0.62, 0), size=(-1, 1, 1))
    rod(m, (0, -0.8, 0.56), (0, 0.8, 0.56), 0.04, "metal", STEEL, q, caps=q > 0, sides=(3, 6, 12))
    return m


def single(q, mat, colour):
    m = Kit()
    z0 = 0.58
    beam = Kit()
    slab(beam, (0, 0, 0), (L * 2, 0.16, 0.09), mat, colour, q, 0.025)
    for s in (1, -1):
        slab(beam, (s * (L - 0.2), 0, 0.075), (0.42, 0.3, 0.06), "matte", 0xe2b12e, q, 0.028)
        x = s * (L - 0.52)
        if q == 2:
            beam.sweep([(x, -0.2, 0.3), (x, -0.13, 0.31), (x, -0.08, 0.27), (x, -0.05, 0.05), (x, 0.05, 0.05), (x, 0.08, 0.27), (x, 0.13, 0.31), (x, 0.2, 0.3)], 0.017, "matte", 0x33363a, sides=7)
            for y in (0.17, -0.17):
                beam.tube((x, y - 0.045, 0.303), (x, y + 0.045, 0.303), 0.024, "matte", 0xb23a2c, sides=8)
        elif q:
            rod(beam, (x, 0, 0.04), (x, 0, 0.3), 0.022, "matte", 0x33363a, q, sides=(3, 4, 8))
            rod(beam, (x, -0.2, 0.3), (x, 0.2, 0.3), 0.022, "matte", 0x33363a, q, sides=(3, 4, 8), caps=True)
    if q == 2:
        beam.box((0, 0, -0.03), (0.3, 0.2, 0.12), "metal", STEEL, bevel=0.02)
    m.join(beam, at=(0, 0, z0), turn=(0, TILT, 0))
    # Stand: two bent legs and an axle.
    for y in (0.16, -0.16):
        if q == 0:
            continue
        for x in (0.3, -0.3):
            rod(m, (x, y * 1.35, 0), (0, y, z0), 0.032, "matte", 0x4a4f54, q, sides=(3, 5, 10))
    # Half-buried tyres that soften the landing.
    if q == 0:
        rod(m, (0, 0, 0), (0, 0, z0), 0.07, "matte", 0x4a4f54, q)
        for s in (1, -1):
            disc(m, (s * (L + 0.05), 0, 0.012), 0.62, 0.5, "dirt", 0x93754e, 6, 0.5, s)
        return m
    n = 24 if q == 2 else 10
    for s in (1, -1):
        prof = [(0.17, -0.07), (0.25, -0.09), (0.3, -0.05), (0.3, 0.05), (0.25, 0.09), (0.17, 0.07), (0.17, -0.07)] if q == 2 else [(0.17, -0.08), (0.3, -0.08), (0.3, 0.08), (0.17, 0.08)]
        part = Kit().lathe(prof, "matte", 0x2b2b2d, at=(s * (L - 0.12), 0, -0.02), turn=(math.pi / 2, 0, 0), sides=n)
        # Only the upper half shows.
        bmesh.ops.bisect_plane(part.bm, geom=part.bm.verts[:] + part.bm.edges[:] + part.bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, -1), clear_outer=True)
        m.join(part)
        disc(m, (s * (L + 0.05), 0, 0.012), 0.62, 0.5, "dirt", 0x93754e, 12, 0.5, s)
    return m


finish("yard_seesaw", build, near=210, far=40, dust=0.35)
