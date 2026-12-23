"""A washing line with the week's clothes: two posts 4.4 m apart along y, two lines between them."""
from yard_common import *

# Place along the line, width, height, colour, kind.
CLOTHES = [(-1.75, 0.95, 1.25, 0xe9e4d8, "sheet"), (-0.72, 0.62, 0.72, 0xc8452f, "shirt"), (0.02, 0.6, 0.7, 0x2f6fb0, "shirt"), (0.72, 0.55, 0.95, 0x34496a, "trousers"), (1.55, 0.9, 1.15, 0xe0a22e, "cloth")]
BACK = [(-1.4, 0.55, 0.65, 0x3f8f62, "shirt"), (-0.55, 0.85, 1.2, 0xb8487a, "cloth"), (0.45, 0.5, 0.9, 0x5a5f66, "trousers"), (1.2, 0.6, 0.7, 0xeceae2, "shirt"), (1.8, 0.35, 0.5, 0x7a4f9a, "shirt")]


def line(y, x):
    return 1.95 - 0.16 * (1 - (y / 2.2) ** 2)


def hang(m, q, x, y, w, h, col, kind, seed):
    """A piece of cloth over the line, moved a little by the wind."""
    if q < 2:
        a, b = y - w / 2, y + w / 2
        s = 0.12 * bump((seed, 0, 0), 0.7)
        ps = [(x + s, a, line(a, x) - h), (x + s * 1.6, b, line(b, x) - h * 0.96), (x, b, line(b, x)), (x, a, line(a, x))]
        return m.face(ps, "matte", col, both=True)
    nx, nz = 8, 8
    def fn(u, v):
        yy = y + (u - 0.5) * w
        hh = h * v
        if kind == "shirt":
            # Sleeves near the top, a narrower body below.
            wide = 1.0 if v < 0.38 else 0.62
            yy = y + (u - 0.5) * w * wide
        fold = 0.05 * math.sin(u * 11 + seed) * (0.3 + v) + 0.09 * v * v * bump((seed, u, 0), 0.7)
        return Vector((x + fold, yy, line(yy, x) + 0.015 - hh))
    tone = lambda p: shade(col, 0.92 + 0.16 * math.sin((p.y - y) / w * 11 + seed) + 0.1 * bump(p, 0.3))
    for flip in (0, 1):
        part = Kit()
        grid(part, (lambda u, v: fn(1 - u, v)) if flip else fn, nx, nz, "matte", tone)
        if kind == "trousers":
            gone = [f for f in part.bm.faces if abs(f.calc_center_median().y - y) < 0.05 * w + 0.02 and f.calc_center_median().z < line(y, x) - h * 0.35]
            bmesh.ops.delete(part.bm, geom=gone, context="FACES")
        if kind == "cloth":
            # A chitenge with a border and dots.
            part.paint(lambda p, n, c, k: mix(c, 0xf3e6c2, 0.75) if (p.z < line(y, x) - h * 0.86 or math.sin(p.y * 23) * math.sin(p.z * 21) > 0.55) else c)
        m.join(part)
    for u in (0.12, 0.88):
        yy = y + (u - 0.5) * w
        m.box((x, yy, line(yy, x) + 0.02), (0.03, 0.02, 0.08), "matte", 0xc9a877)


def build(q):
    m = Kit()
    for s in (1, -1):
        if q:
            rod(m, (0, s * 2.2, -0.1), (0, s * 2.2, 2.02), 0.05, "bark", 0x7d6248, q, sides=(3, 3, 8))
            m.box((0, s * 2.2, 1.97), (0.95, 0.07, 0.07), "bark", 0x7d6248)
        else:
            m.face([(0, s * 2.2 - 0.06, 0), (0, s * 2.2 + 0.06, 0), (0, s * 2.2 + 0.06, 2.0), (0, s * 2.2 - 0.06, 2.0)], "matte", 0x7d6248, both=True)
    if q == 2:
        for x in (-0.42, 0.42):
            ps = [(x, -2.2 + 4.4 * i / 10, line(-2.2 + 4.4 * i / 10, x)) for i in range(11)]
            m.sweep(ps, 0.008, "matte", 0xd8d4c8, sides=3)
        # A basin with pegs at the foot.
        m.lathe([(0.2, 0), (0.3, 0.2), (0.27, 0.2), (0.18, 0.04), (0, 0.04)], "body", 0x3f7fb8, at=(0.75, -1.2, 0), sides=16)
    rows = [(0.42, CLOTHES), (-0.42, BACK)]
    for x, row in rows:
        for i, (y, w, h, col, kind) in enumerate(row):
            if q == 0 and (x < 0 or i == 1):
                continue
            hang(m, q, x if q else 0, y, w, h, col, kind, i * 3.7 + x)
    return m


finish("yard_washing", build, near=52, far=20, shadow=0.35, foot=0.25, dust=0.5, patch=0.03)
