"""Chapel with a tiled roof, tall windows and a tower with a spire over its door, which faces forward; 21 m long. The walls take the colour given by the game."""
from yard_common import *

X0, X1, HY, EAVE, RIDGE = -10.5, 6.3, 4.5, 5.0, 9.0
TX, TW, TH = 7.9, 1.9, 9.6  # tower: middle, half-width, height
TILE, STONE, PANE = 0x8e4a35, 0xb5a78e, 0x2c3a44


def pane(m, q, at, side, wide, high, frame_too=True):
    """A window with a pointed head in a stone frame. `side` is the way it looks."""
    n = Vector(side)
    s = Vector((-n.y, n.x, 0))
    o = Vector(at)
    k = 4 if q == 2 else 2
    def ring(w, h, lift):
        ps = [o + s * -w / 2, o + s * w / 2]
        top = h - w * 0.62
        ps[0] = ps[0] + Vector((0, 0, 0)) + n * lift
        ps[1] = ps[1] + n * lift
        arc = []
        for i in range(k + 1):
            t = i / k
            arc.append(o + s * (w / 2) * (1 - t ** 1.6) + Vector((0, 0, top + (h - top) * math.sin(t * math.pi / 2))) + n * lift)
        for i in range(k - 1, -1, -1):
            t = i / k
            arc.append(o - s * (w / 2) * (1 - t ** 1.6) + Vector((0, 0, top + (h - top) * math.sin(t * math.pi / 2))) + n * lift)
        return ps + arc
    frame = ring(wide + 0.3, high + 0.18, 0.05)
    frame[0] -= Vector((0, 0, 0.12))
    frame[1] -= Vector((0, 0, 0.12))
    if frame_too:
        m.face(frame, "matte", 0xe8e2d2)
    else:
        # Further off, a pale sill and the dark glass say enough.
        m.box(o + Vector((0, 0, -0.08)) + n * 0.04, (0.1 + abs(s.x) * (wide + 0.4), 0.1 + abs(s.y) * (wide + 0.4), 0.16), "matte", 0xe8e2d2)
    if q == 2:
        low = [p - n * 0.05 for p in frame]
        for i in range(len(frame)):
            j = (i + 1) % len(frame)
            m.face([low[i], low[j], frame[j], frame[i]], "matte", 0xd8d0be)
    m.face(ring(wide, high, 0.065), "glass", PANE)
    if q == 2:
        # Leading, and a few panes of colour.
        for i in range(1, 6):
            z = high * i / 6.5
            m.box(o + n * 0.07 + Vector((0, 0, z)), (0.02 + abs(s.x) * wide, 0.02 + abs(s.y) * wide, 0.03), "matte", 0x4a4a48)
        m.box(o + n * 0.07 + Vector((0, 0, high * 0.46)), (0.03 + 0.0 * abs(n.x), 0.03, high * 0.92), "matte", 0x4a4a48)
        for i, c in enumerate((0xb8402c, 0x2f6aa0, 0xe0a82e, 0x3f8a5a)):
            z = high * (0.2 + 0.15 * i)
            d = s * wide * (0.25 if i % 2 else -0.25)
            m.box(o + d + n * 0.066 + Vector((0, 0, z)), (0.012 + abs(s.x) * wide * 0.36, 0.012 + abs(s.y) * wide * 0.36, 0.3), "glass", c)


def build(q):
    m = Kit()
    cx, hx = (X0 + X1) / 2, (X1 - X0) / 2
    m.box((cx, 0, 0.2), (hx * 2 + 0.24, HY * 2 + 0.24, 0.4), "concrete", STONE)
    # Walls with gable ends in one outline.
    n = (1, 4, 12)[q]
    out = [(-HY, 0.3), (HY, 0.3), (HY, EAVE), (0, RIDGE - 0.12), (-HY, EAVE)]
    m.face([(X1, y, z) for y, z in out], "body", 0xffffff)
    m.face([(X0, y, z) for y, z in out[::-1]], "body", 0xffffff)
    for s in (1, -1):
        for i in range(n):
            x0, x1 = X0 + 2 * hx * i / n, X0 + 2 * hx * (i + 1) / n
            for z0, z1 in ((0.3, 1.2), (1.2, EAVE)) if q else ((0.3, EAVE),):
                ps = [(x0, s * HY, z0), (x1, s * HY, z0), (x1, s * HY, z1), (x0, s * HY, z1)]
                m.face(ps if s < 0 else ps[::-1], "body", 0xffffff)
    # Roof in courses.
    ey = HY + 0.4
    ez = EAVE - (RIDGE - EAVE) * 0.4 / HY
    rows = (1, 3, 11)[q]
    for s in (1, -1):
        for j in range(rows):
            t0, t1 = j / rows, (j + 1) / rows
            y0, z0 = s * ey * (1 - t0), ez + (RIDGE - ez) * t0
            y1, z1 = s * ey * (1 - t1), ez + (RIDGE - ez) * t1
            up = 0.05 if q == 2 else 0
            k = 6 if q == 2 else 3 if q else 1
            for i in range(k):
                x0, x1 = X0 - 0.35 + (2 * hx + 0.45) * i / k, X0 - 0.35 + (2 * hx + 0.45) * (i + 1) / k
                c = shade(TILE, 0.96 + (0.2 if q == 2 else 0.08) * ((((i * 5 + j * 3 + (s > 0)) % 6) / 5) - 0.5)) if q else TILE
                ps = [(x0, y0, z0 + up), (x1, y0, z0 + up), (x1, y1, z1), (x0, y1, z1)]
                m.face(ps if s < 0 else ps[::-1], "roof", c)
                if up:
                    ps = [(x0, y0, z0 - 0.02), (x1, y0, z0 - 0.02), (x1, y0, z0 + up), (x0, y0, z0 + up)]
                    m.face(ps if s < 0 else ps[::-1], "roof", shade(TILE, 0.55))
        ps = [(X0 - 0.35, s * ey, ez - 0.03), (X1 + 0.1, s * ey, ez - 0.03), (X1 + 0.1, 0, RIDGE - 0.05), (X0 - 0.35, 0, RIDGE - 0.05)]
        m.face(ps[::-1] if s < 0 else ps, "matte", 0x5a4636)
        if q:
            m.box((cx, s * (ey + 0.02), ez - 0.02), (2 * hx + 0.45, 0.12, 0.12), "matte", 0xe8e2d2)
    if q:
        m.box((cx - 0.1, 0, RIDGE + 0.02), (2 * hx + 0.45, 0.3, 0.12), "roof", shade(TILE, 0.8))
        # Buttresses and windows.
        for s in (1, -1):
            for i in range(5):
                x = X0 + 0.35 + (2 * hx - 0.9) * i / 4
                m.box((x, s * (HY + 0.28), 1.7), (0.5, 0.6, 3.4), "body", 0xf2f2f2, top=(1, 0.35))
            for i in range(4):
                x = X0 + 0.35 + (2 * hx - 0.9) * (i + 0.5) / 4
                pane(m, q, (x, s * HY, 1.5), (0, s, 0), 1.0, 2.7, q == 2)
        n = 20 if q == 2 else 8
        m.lathe([(0.8, 0), (0.8, 0.06), (0.58, 0.06)], "matte", 0xe8e2d2, at=(X0, 0, 7.15), turn=(0, -math.pi / 2, 0), sides=n)
        m.lathe([(0.6, 0.03), (0, 0.03)], "glass", PANE, at=(X0, 0, 7.15), turn=(0, -math.pi / 2, 0), sides=n)
        if q == 2:
            for i in range(3):
                m.box((X0 - 0.05, 0, 7.15), (0.05, 1.2, 0.05), "matte", 0x4a4a48, turn=(i * math.pi / 3, 0, 0))
    else:
        for s in (1, -1):
            for i in range(4):
                x = X0 + 0.35 + (2 * hx - 0.9) * (i + 0.5) / 4
                ps = [(x - 0.5, s * (HY + 0.05), 1.5), (x + 0.5, s * (HY + 0.05), 1.5), (x, s * (HY + 0.05), 4.2)]
                m.face(ps if s < 0 else ps[::-1], "glass", PANE)
    # The end behind the altar: a round chancel with its own roof, tall windows beside it and a cross on the gable.
    k, r, top = (3, 5, 5)[q], 2.45, 4.3
    ring = [Vector((X0 - r * math.sin((i + 0.0) / k * math.pi), -r * math.cos(i / k * math.pi), 0)) for i in range(k + 1)][::-1]
    peak = Vector((X0, 0, 6.15))
    for i in range(k):
        a, b = ring[i], ring[i + 1]
        n = Vector((b.y - a.y, a.x - b.x, 0)).normalized()
        n = n if n.dot((a + b) / 2 - Vector((X0, 0, 0))) > 0 else -n
        up = lambda p, z, out=0.0: p + (p - Vector((X0, 0, 0))) * out + Vector((0, 0, z))
        for z0, z1 in ((0.3, 1.2), (1.2, top)) if q else ((0.0, top),):
            m.face([up(a, z0), up(b, z0), up(b, z1), up(a, z1)][:: 1 if (b - a).cross(Vector((0, 0, 1))).dot(n) > 0 else -1], "body", 0xffffff)
        rows = (1, 2, 6)[q]
        for j in range(rows):
            e = [up(p, top - 0.1, 0.15).lerp(peak, (j + t) / rows) for t, p in ((0, a), (0, b), (1, b), (1, a))]
            if j == rows - 1:
                e = e[:3]
            m.face(e if (e[1] - e[0]).cross(e[2] - e[0]).z > 0 else e[::-1], "roof", shade(TILE, 0.92 + 0.12 * ((i + j) % 2)))
        mid = (a + b) / 2
        if q:
            m.face([up(a, 0, 0.05), up(b, 0, 0.05), up(b, 0.42, 0.05), up(a, 0.42, 0.05)][:: 1 if (b - a).cross(Vector((0, 0, 1))).dot(n) > 0 else -1], "concrete", STONE)
            if 0 < i < k - 1:
                pane(m, q, (mid.x, mid.y, 1.5), n, 0.75, 2.2, q == 2)
        elif i == 1:
            m.face([(mid.x - 0.05, 0.45, 1.5), (mid.x - 0.05, -0.45, 1.5), (mid.x - 0.05, 0, 3.7)], "glass", PANE)
    for s in (1, -1):
        if q:
            pane(m, q, (X0, s * 3.45, 1.5), (-1, 0, 0), 0.8, 2.5, q == 2)
            m.box((X0 - 0.28, s * (HY - 0.3), 1.7), (0.6, 0.5, 3.4), "body", 0xf2f2f2, top=(0.35, 1))
        else:
            m.face([(X0 - 0.05, s * 3.45 + 0.42, 1.5), (X0 - 0.05, s * 3.45 - 0.42, 1.5), (X0 - 0.05, s * 3.45, 4.0)], "glass", PANE)
    if q:
        m.box((X0 - 0.2, 0, RIDGE + 0.55), (0.12, 0.12, 1.1), "matte", 0xe8e2d2)
        m.box((X0 - 0.2, 0, RIDGE + 0.75), (0.12, 0.62, 0.12), "matte", 0xe8e2d2)
    # Tower.
    m.box((TX, 0, TH / 2), (TW * 2, TW * 2, TH), "body", 0xffffff)
    if q:
        m.box((TX, 0, 0.25), (TW * 2 + 0.24, TW * 2 + 0.24, 0.5), "concrete", STONE)
        for z in (5.6, TH - 0.06):
            slab(m, (TX, 0, z), (TW * 2 + 0.28, TW * 2 + 0.28, 0.2), "matte", 0xe8e2d2, q, 0.03)
        # Louvred openings for the bell on every side.
        for d in ((1, 0, 0), (0, 1, 0), (0, -1, 0), (-1, 0, 0)):
            pane(m, 1, (TX + d[0] * TW, d[1] * TW, 6.6), d, 1.1, 2.3, q == 2)
            if q == 2:
                for i in range(6):
                    m.box((TX + d[0] * (TW + 0.08), d[1] * (TW + 0.08), 6.8 + i * 0.26), (0.05 + abs(d[1]) * 0.95, 0.05 + abs(d[0]) * 0.95, 0.05), "matte", 0x8d8474, turn=(0.5 * d[1], 0.5 * -d[0], 0))
    # Spire.
    r = (TW + 0.22) * math.sqrt(2)
    prof = [(r, TH), (r * 0.62, TH + 1.35), (0, TH + 4.6)] if q else [(r, TH), (0, TH + 4.6)]
    m.lathe(prof, "roof", TILE, at=(TX, 0, 0), turn=(0, 0, math.pi / 4), sides=4)
    m.box((TX, 0, TH + 5.0), (0.1, 0.1, 1.5), "metal", 0xe8d9a0)
    m.box((TX, 0, TH + 5.3), (0.1, 0.7, 0.1), "metal", 0xe8d9a0)
    # Door under a small gable, steps and a round window.
    x = TX + TW
    if q:
        pane(m, 1, (x + 0.0, 0, 0.55), (1, 0, 0), 1.7, 3.0, q == 2)
        door = 0x6a3f28
        for s in (1, -1):
            slab(m, (x + 0.09, s * 0.41, 1.55), (0.06, 0.8, 2.0), "matte", door, q, 0.015)
            if q == 2:
                for z in (1.0, 2.0):
                    m.box((x + 0.13, s * 0.45, z), (0.02, 0.6, 0.07), "metal", 0x33363a)
                m.box((x + 0.135, s * 0.08, 1.5), (0.04, 0.04, 0.16), "metal", 0x33363a)
        for i in range(3):
            slab(m, (x + 0.35 + 0.3 * (2 - i), 0, 0.09 + 0.18 * i), (0.35, 3.0 - 0.3 * i, 0.18), "concrete", STONE, q, 0.015)
        n = 20 if q == 2 else 10
        m.lathe([(0.5, 0), (0.5, 0.06), (0.36, 0.06)], "matte", 0xe8e2d2, at=(x, 0, 4.6), turn=(0, math.pi / 2, 0), sides=n)
        m.lathe([(0.38, 0.04), (0, 0.04)], "glass", PANE, at=(x, 0, 4.6), turn=(0, math.pi / 2, 0), sides=n)
    else:
        m.face([(x + 0.05, -0.8, 0.3), (x + 0.05, 0.8, 0.3), (x + 0.05, 0.6, 3.2), (x + 0.05, -0.6, 3.2)], "matte", 0x5a3a28)
        m.box((x + 0.45, 0, 0.2), (0.9, 2.8, 0.4), "concrete", STONE)
    return m


finish("yard_chapel", build, near=400, far=64, shadow=0.45, foot=1.2, dust=0.4, patch=0.05, size=1.5)
