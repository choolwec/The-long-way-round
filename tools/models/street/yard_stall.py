"""Fruit and vegetable stall: crates on a slope under a striped cloth, which takes the colour given by the game."""
from yard_common import *

CLOTH = ("body", 0xffffff)


def awning(m, q, hx=1.0, hy=1.8, front=2.15, back=2.5, rear=-1.5):
    """Striped cloth over a timber frame, lower in front, with a hanging edge."""
    n = 6 if q else 3
    for i in range(n):
        y0, y1 = (i / n * 2 - 1) * hy, ((i + 1) / n * 2 - 1) * hy
        mat, c = ("body", 0xffffff) if i % 2 == 0 else ("matte", 0xe9e2d0)
        rows = (1, 1, 6)[q]
        pts = []
        for j in range(rows + 1):
            t = j / rows
            sag = 0.12 * math.sin(math.pi * t) if q == 2 else 0
            pts.append((hx - (hx - rear) * t, front + (back - front) * t - sag))
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            m.face([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], mat, c)
            if q == 2:
                m.face([(xb, y0, zb - 0.01), (xb, y1, zb - 0.01), (xa, y1, za - 0.01), (xa, y0, za - 0.01)], mat, shade(c, 0.7))
        if q == 2:
            k = 3
            for j in range(k):
                a, b = y0 + (y1 - y0) * j / k, y0 + (y1 - y0) * (j + 1) / k
                m.face([(hx, a, front - 0.16), (hx, (a + b) / 2, front - 0.25), (hx, b, front - 0.16), (hx, b, front), (hx, a, front)], mat, shade(c, 0.95), both=True)
        elif q:
            m.face([(hx, y0, front - 0.2), (hx, y1, front - 0.2), (hx, y1, front), (hx, y0, front)], mat, shade(c, 0.95), both=True)
    r = (0.05, 0.04, 0.035)[q]
    for x, z in ((hx - 0.08, front), (rear + 0.08, back)):
        for y in (hy - 0.08, -hy + 0.08):
            if q:
                m.tube((x, y, 0), (x, y, z - 0.02), r, "matte", 0x7d6142, sides=(3, 3, 7)[q], caps=False)
            elif x > 0:
                strip(m, (x, y, 0), (x, y, z), 0.09, "matte", 0x7d6142, out=(1, 0.4, 0))
        if q == 2:
            m.tube((x, -hy + 0.02, z - 0.05), (x, hy - 0.02, z - 0.05), r * 0.8, "matte", 0x7d6142, sides=(3, 4, 7)[q], caps=q == 2)
    if q == 2:
        for y in (hy - 0.08, -hy + 0.08):
            m.tube((hx - 0.08, y, front - 0.05), (rear + 0.08, y, back - 0.05), r * 0.8, "matte", 0x7d6142, sides=7)


def crate(m, q, x, y, z, lx, ly, tilt, goods, seed):
    """An open box of thin boards with a heap of one kind in it."""
    part = Kit()
    w = 0xb08d5c
    h = 0.16
    if q == 2:
        for s in (1, -1):
            for k in range(2):
                part.box((s * lx / 2, 0, 0.045 + k * 0.08), (0.012, ly, 0.065), "matte", shade(w, 0.9 + 0.1 * k))
                part.box((0, s * ly / 2, 0.045 + k * 0.08), (lx, 0.012, 0.065), "matte", shade(w, 0.95 + 0.08 * k))
    else:
        for s in (1, -1):
            part.face([(s * lx / 2, -s * ly / 2, 0), (s * lx / 2, s * ly / 2, 0), (s * lx / 2, s * ly / 2, h), (s * lx / 2, -s * ly / 2, h)], "matte", w)
            part.face([(s * lx / 2, s * ly / 2, 0), (-s * lx / 2, s * ly / 2, 0), (-s * lx / 2, s * ly / 2, h), (s * lx / 2, s * ly / 2, h)], "matte", w)
    part.box((0, 0, 0.05), (lx - 0.02, ly - 0.02, 0.09), "matte", shade(goods[0], 0.55))
    if goods[1] == "round":
        heap(part, (0, 0, 0.09), lx * 0.5, ly * 0.5, 0.17, q, "matte", goods[0], seed, 0.062, (0, 0, 16))
    elif goods[1] == "leaf":
        for i in range((0, 4, 26)[q]):
            a = i * 2.4
            r = 0.42 * math.sqrt((i + 0.5) / (0, 4, 26)[q])
            c = Vector((r * lx * math.cos(a), r * ly * math.sin(a), 0.15))
            d = Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, 1)).normalized() * (0.17 if q == 2 else 0.24)
            s = Vector((-math.sin(a), math.cos(a), 0)) * (0.06 if q == 2 else 0.12)
            part.face([c - s, c + s, c + d + s * 0.6, c + d - s * 0.6], "matte", shade(goods[0], 0.85 + 0.4 * abs(bump((i, seed, 0), 0.7))), both=True)
    else:
        # Bananas: hands of curved fingers.
        for i in range((0, 4, 6)[q]):
            u = ((i % 2) - 0.5) * 0.5 * lx
            v = ((i // 2) - 1) * 0.3 * ly if q == 2 else ((i // 2) - 0.5) * 0.5 * ly
            if q == 1:
                part.box((u, v, 0.18), (0.17, 0.2, 0.1), "matte", shade(goods[0], 0.9 + 0.06 * i), turn=(0.2, 0.1 * i, i), top=(0.6, 0.6))
            else:
                for f in range(4):
                    y = v + (f - 1.5) * 0.035
                    part.sweep([(u - 0.1, y, 0.13), (u - 0.03, y, 0.2), (u + 0.05, y, 0.2), (u + 0.1, y, 0.14)], [0.012, 0.022, 0.022, 0.01], "matte", shade(goods[0], 0.85 + 0.07 * f), sides=4)
    return m.join(part, at=(x, y, z), turn=(0, tilt, 0))


GOODS = [(0xd23a26, "round"), (0xe89a2c, "round"), (0x5f9a36, "leaf"), (0xe6c63a, "hand"), (0x7da63a, "round"), (0xb23a50, "round"), (0xc99a5a, "round"), (0x3f7a34, "leaf"), (0xe07a28, "round")]


def build(q):
    m = Kit()
    awning(m, q)
    # The display: two sloping shelves of crates, and a skirt of boards.
    tilt = 0.28
    if q == 0:
        m.box((0.75, 0, 0.42), (1.25, 2.9, 0.84), "matte", 0x8a6c48)
        cols = [0xd23a26, 0x5f9a36, 0xe6c63a, 0xe89a2c]
        for i in range(4):
            y = (i - 1.5) * 0.72
            m.face([(1.37, y - 0.35, 0.86), (1.37, y + 0.35, 0.86), (0.13, y + 0.35, 1.0), (0.13, y - 0.35, 1.0)], "matte", cols[i])
        return m
    n = 9 if q == 2 else 3
    for i in range(n):
        y = ((i + 0.5) / n - 0.5) * 2.9
        m.box((1.38, y, 0.36), (0.03, 2.9 / n * 0.94, 0.62), "matte", shade(0x937250, 0.86 + 0.2 * ((i * 5) % 4) / 3))
    for y in (1.42, -1.42):
        m.box((0.78, y, 0.42), (1.2, 0.05, 0.8), "matte", 0x7d6142)
    m.box((1.06, 0, 0.62), (0.68, 2.86, 0.04), "matte", 0x8a6c48, turn=(0, tilt, 0))
    m.box((0.44, 0, 0.88), (0.64, 2.86, 0.04), "matte", 0x8a6c48, turn=(0, tilt, 0))
    k = 0
    for x, z in ((1.06, 0.64), (0.44, 0.9)):
        for i in range(4):
            crate(m, q, x, (i - 1.5) * 0.71, z, 0.56, 0.64, tilt, GOODS[k % 9], k * 1.7)
            k += 1
    # Behind: a stool, sacks of maize meal and a scale that hangs from the frame.
    for x, y, h in ((-0.85, 1.05, 0.62), (-0.85, 0.5, 0.5)):
        prof = [(0.17, 0), (0.24, 0.12), (0.24, h * 0.7), (0.17, h * 0.9), (0.2, h), (0.15, h - 0.03), (0, h - 0.06)] if q == 2 else [(0.2, 0), (0.24, h * 0.7), (0.17, h), (0, h - 0.04)]
        m.lathe(prof, "matte", 0xdcd2b8, at=(x, y, 0), sides=14 if q == 2 else 6)
    m.lathe([(0.17, 0), (0.15, 0.42), (0, 0.42)], "body", 0xe0e0e0, at=(-0.6, -0.6, 0), sides=12 if q == 2 else 6)
    if q == 2:
        m.tube((0.95, -1.2, 2.1), (0.95, -1.2, 1.75), 0.006, "metal", STEEL, sides=4)
        m.tube((0.92, -1.2, 1.68), (0.98, -1.2, 1.68), 0.09, "metal", 0xc9ccce, sides=16)
        m.lathe([(0.0, 1.38), (0.1, 1.4), (0.15, 1.46), (0.14, 1.46), (0.0, 1.41)], "metal", 0xb9bcbe, at=(0.95, -1.2, 0), sides=14)
        for i in range(3):
            a = i * 2.094
            m.tube((0.95, -1.2, 1.6), (0.95 + 0.145 * math.cos(a), -1.2 + 0.145 * math.sin(a), 1.46), 0.004, "metal", STEEL, sides=3, caps=False)
    return m


if __name__ == "__main__":
    finish("yard_stall", build, near=345, far=36, shadow=0.5, foot=0.25, dust=0.4)
