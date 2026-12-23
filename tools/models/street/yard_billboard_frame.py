"""The board, legs and lamps that both billboards share. It makes no model of its own."""
from yard_common import *

W, Z0, Z1 = 4.4, 4.0, 7.4


def frame(q):
    m = Kit()
    for s in (1, -1):
        slab(m, (-0.3, s * 2.6, 2.7), (0.26, 0.26, 5.4), "metal", 0x6a7076, q, 0.02)
        if q:
            m.box((-0.3, s * 2.6, 0.12), (0.9, 0.9, 0.24), "concrete", CONCRETE, bevel=0.03 if q == 2 else 0)
            m.tube((-1.15, s * 2.6, 0.1), (-0.3, s * 2.6, 5.3), 0.06, "metal", 0x6a7076, sides=6 if q == 2 else 3)
    m.box((-0.06, 0, (Z0 + Z1) / 2), (0.1, W * 2, Z1 - Z0), "matte", 0x8a8f90)
    if q:
        for z in (Z0 + 0.4, Z1 - 0.4):
            m.box((-0.17, 0, z), (0.12, W * 2, 0.12), "metal", 0x6a7076)
        for i in range(9 if q == 2 else 5):
            m.box((-0.14, -W + 0.2 + (2 * W - 0.4) * i / (8 if q == 2 else 4), (Z0 + Z1) / 2), (0.08, 0.08, Z1 - Z0), "metal", 0x7a8086)
        # A border of colour, a walkway and lamps on arms.
        b = 0.14
        for y, z, a, h in ((0, Z0 - b / 2, W * 2 + 2 * b, b), (0, Z1 + b / 2, W * 2 + 2 * b, b), (-W - b / 2, (Z0 + Z1) / 2, b, Z1 - Z0), (W + b / 2, (Z0 + Z1) / 2, b, Z1 - Z0)):
            slab(m, (0.02, y, z), (0.2, a, h), "body", 0xffffff, q, 0.02)
        m.box((0.45, 0, Z0 - 0.3), (0.7, W * 2, 0.05), "metal", 0x8d9294)
        for y in (-3, -1, 1, 3):
            m.tube((0.0, y, Z0 - 0.28), (1.15, y, Z0 - 0.1), 0.025, "metal", 0x6a7076, sides=5 if q == 2 else 3, caps=False)
            m.box((1.15, y, Z0 - 0.05), (0.16, 0.5, 0.14), "matte", 0x3a3f44, turn=(0, -0.7, 0))
            m.box((1.1, y, Z0 + 0.03), (0.1, 0.42, 0.03), "lamp", 0xfff2d0, turn=(0, -0.7, 0))
    else:
        m.box((0.5, 0, Z0 - 0.25), (1.1, W * 2, 0.05), "metal", 0x8d9294)
        for s in (1, -1):
            m.box((-0.6, s * 2.6, 0.12), (1.1, 0.9, 0.24), "concrete", CONCRETE)
    return m


def flat(m, pts, layer, mat, col):
    """A shape on the board: (y, z) from the lower left as the viewer sees it, in metres. More layers lie on top."""
    ps = [Vector((0.02 + 0.012 * layer, W - y, Z0 + z)) for y, z in pts]
    n = (ps[1] - ps[0]).cross(ps[2] - ps[1])
    m.face(ps if n.x > 0 else ps[::-1], mat, col)
    return m


def round_(y, z, r, n, squash=1.0, a0=0.0):
    return [(y + r * math.cos(a0 + i / n * math.tau), z + r * squash * math.sin(a0 + i / n * math.tau)) for i in range(n)]
