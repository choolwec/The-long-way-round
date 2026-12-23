"""Timber barn with a sheet roof, 10.8 by 16.8 m and 7.4 m high; its big doors face forward. The walls take the colour given by the game."""
from yard_common import *

HX, HY, EAVE, RIDGE = 5.0, 8.0, 4.5, 7.4
SHEET, TRIM = 0x8f9498, 0xe6e0d0


def build(q):
    m = Kit()
    # Walls of upright boards; close by and near every few boards has its own shade.
    n = (1, 5, 40)[q]
    k = (1, 4, 26)[q]
    def tone(i, s):
        return shade(0xffffff, 0.82 + 0.17 * (((i * 7 + s * 3) % 5) / 4)) if q else 0xe8e8e8
    for s in (1, -1):
        for i in range(n):
            y0, y1 = -HY + 2 * HY * i / n, -HY + 2 * HY * (i + 1) / n
            ps = [(s * HX, y0, 0.3), (s * HX, y1, 0.3), (s * HX, y1, EAVE), (s * HX, y0, EAVE)]
            m.face(ps if s > 0 else ps[::-1], "leaf", tone(i, s + 2))
            if q == 2:
                m.box((s * (HX + 0.012), y0, (EAVE + 0.3) / 2), (0.024, 0.05, EAVE - 0.3), "leaf", 0xc8c8c8)
        for i in range(k):
            x0, x1 = -HX + 2 * HX * i / k, -HX + 2 * HX * (i + 1) / k
            top = lambda x: EAVE + (RIDGE - 0.1 - EAVE) * (1 - abs(x) / HX)
            ps = [(x0, s * HY, 0.3), (x1, s * HY, 0.3), (x1, s * HY, top(x1)), (x0, s * HY, top(x0))]
            if k == 1:
                ps = [(-HX, s * HY, 0.3), (HX, s * HY, 0.3), (HX, s * HY, EAVE), (0, s * HY, RIDGE - 0.1), (-HX, s * HY, EAVE)]
            m.face(ps if s < 0 else ps[::-1], "leaf", tone(i, s + 4))
    # Stone footing.
    slab(m, (0, 0, 0.17), (2 * HX + 0.16, 2 * HY + 0.16, 0.34), "concrete", 0x9c9284, 0 if q < 2 else 2, 0.03)
    # Roof: two slopes with an overhang, in sheets that rusted differently.
    ex, ey = HX + 0.45, HY + 0.4
    ez = EAVE - (RIDGE - EAVE) * 0.45 / HX
    n = (1, 4, 16)[q]
    for s in (1, -1):
        for i in range(n):
            y0, y1 = -ey + 2 * ey * i / n, -ey + 2 * ey * (i + 1) / n
            for j in range(2 if q else 1):
                kk = 2 if q else 1
                t0, t1 = j / kk, (j + 1) / kk
                a = Vector((s * ex * (1 - t0), 0, ez + (RIDGE - ez) * t0))
                b = Vector((s * ex * (1 - t1), 0, ez + (RIDGE - ez) * t1))
                r = max(0, bump((i * 1.37, j * 2.1, s), 0.9, 3))
                c = mix(shade(SHEET, 0.9 + 0.16 * abs(bump((i, j, s), 0.7))), 0x96603c, 0.75 * r) if q else SHEET
                ps = [(a.x, y0, a.z), (a.x, y1, a.z), (b.x, y1, b.z), (b.x, y0, b.z)]
                m.face(ps if s > 0 else ps[::-1], "roof", c)
                if q == 2:
                    for u in range(1, 5):
                        y = y0 + (y1 - y0) * u / 5
                        o = Vector((s * 0.02, 0, 0.035))
                        m.face([tuple(Vector((a.x, y - 0.05, a.z))), tuple(Vector((a.x, y, a.z)) + o), tuple(Vector((b.x, y, b.z)) + o), tuple(Vector((b.x, y - 0.05, b.z)))][:: 1 if s > 0 else -1], "roof", shade(c, 1.08))
                        m.face([tuple(Vector((a.x, y, a.z)) + o), tuple(Vector((a.x, y + 0.05, a.z))), tuple(Vector((b.x, y + 0.05, b.z))), tuple(Vector((b.x, y, b.z)) + o)][:: 1 if s > 0 else -1], "roof", shade(c, 0.9))
        ps = [(s * ex, -ey, ez - 0.02), (s * ex, ey, ez - 0.02), (0, ey, RIDGE - 0.04), (0, -ey, RIDGE - 0.04)]
        m.face(ps[::-1] if s > 0 else ps, "matte", 0x5a4a3a)
        if q:
            # Barge boards.
            for t in (1, -1):
                a, b = Vector((s * ex, t * ey, ez)), Vector((0, t * ey, RIDGE))
                d = Vector((0, 0, 0.24))
                ps = [a - d, b - d, b + Vector((0, 0, 0.02)), a + Vector((0, 0, 0.02))]
                m.face(ps, "matte", TRIM, both=True)
    if q:
        m.box((0, 0, RIDGE + 0.02), (0.5, 2 * ey, 0.07), "roof", shade(SHEET, 0.85))
        # Two vents along the ridge.
        for y in (-3.6, 3.6):
            m.box((0, y, RIDGE + 0.28), (0.7, 0.7, 0.6), "matte", TRIM)
            m.lathe([(0.68, 0), (0, 0.42)], "roof", SHEET, at=(0, y, RIDGE + 0.58), turn=(0, 0, math.pi / 4), sides=4)
    # Doors: big ones in front, one above for hay, and a small one at the side.
    def door(x, y, z, wide, high, q):
        for t in (1, -1):
            yy = y + t * wide / 4
            slab(m, (x + 0.05, yy, z + high / 2), (0.08, wide / 2 - 0.04, high), "leaf", 0xb4b4b4, q, 0.01)
            if q:
                w2 = wide / 2 - 0.04
                for a, b in (((yy - w2 / 2 + 0.07, z), (yy - w2 / 2 + 0.07, z + high)), ((yy + w2 / 2 - 0.07, z), (yy + w2 / 2 - 0.07, z + high)), ((yy - w2 / 2, z + 0.07), (yy + w2 / 2, z + 0.07)), ((yy - w2 / 2, z + high - 0.07), (yy + w2 / 2, z + high - 0.07)), ((yy - t * w2 / 2, z + 0.07), (yy + t * w2 / 2, z + high - 0.07))):
                    strip2(m, x + 0.1, a, b, 0.14)
    def strip2(m, x, a, b, w):
        d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
        s = Vector((0, -d.z, d.y)) * w / 2
        A, B = Vector((x, *a)), Vector((x, *b))
        ps = [A + s, A - s, B - s, B + s]
        nrm = (ps[1] - ps[0]).cross(ps[2] - ps[1])
        m.face(ps if nrm.x > 0 else ps[::-1], "matte", TRIM)
    door(HX, 0, 0.12, 4.2, 3.5, q)
    if q:
        m.box((HX + 0.12, 0, 3.72), (0.1, 6.6, 0.1), "metal", 0x4a4d50)
        for y in (-5.2, 5.2):
            m.box((HX + 0.02, y, 2.6), (0.08, 1.1, 1.0), "matte", TRIM)
            m.box((HX + 0.05, y, 2.6), (0.06, 0.9, 0.8), "glass", 0x2a343a)
            if q == 2:
                m.box((HX + 0.07, y, 2.6), (0.05, 0.05, 0.8), "matte", TRIM)
                m.box((HX + 0.07, y, 2.6), (0.05, 0.9, 0.05), "matte", TRIM)
        for s in (1, -1):
            # A round-headed loft door in each gable with its beam and pulley.
            m.box((0, s * (HY + 0.03), 4.95), (1.5, 0.08, 1.6), "matte", TRIM)
            m.box((0, s * (HY + 0.05), 4.95), (1.26, 0.08, 1.38), "leaf", 0xa8a8a8)
            m.box((0, s * (HY + 0.35), 6.55), (0.12, 1.1, 0.14), "matte", 0x6a5238)
            for x in (1, -1):
                for y in (1, -1):
                    if s > 0:
                        m.box((x * HX, y * HY, (EAVE + 0.3) / 2), (0.16, 0.16, EAVE - 0.3), "matte", TRIM)
    return m


def half(m):
    """`leaf` takes the colour twice, and is dull like old timber, where `body` would shine."""
    return m.paint(lambda p, n, c, k: shade(c, 0.5) if k == "leaf" else c)


finish("yard_barn", lambda q: half(build(q)), near=215, far=30, shadow=0.45, foot=0.8, dust=0.4, patch=0.06)
