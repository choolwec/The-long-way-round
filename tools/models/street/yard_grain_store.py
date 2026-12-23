"""Steel grain store, 3.8 m across and 9.4 m high, with a ladder and a filling pipe."""
from yard_common import *

R, H = 1.9, 8.0


def build(q):
    m = Kit()
    n = (7, 12, 40)[q]
    if q:
        m.lathe([(R + 0.25, 0), (R + 0.25, 0.22), (R, 0.24)], "concrete", CONCRETE, sides=n)
    rows = (1, 2, 18)[q]
    prof = []
    for i in range(rows):
        z0 = 0.2 + (H - 0.2) * i / rows
        z1 = 0.2 + (H - 0.2) * (i + 1) / rows
        prof += [(R, z0), (R - (0.035 if q == 2 else 0.05), (z0 + z1) / 2)] if q == 2 else [(R, z0 if q else 0)]
    prof.append((R, H))
    part = Kit().lathe(prof, "metal", 0xc3c7c8, sides=n)
    # Sheets and their seams.
    def plate(p, nn, c, k):
        a = math.floor((math.atan2(p.y, p.x) / math.tau + 0.5) * 8)
        b = math.floor(p.z / 1.12)
        return shade(c, 0.88 + 0.2 * (((a * 5 + b * 3) % 7) / 6))
    if q:
        part.paint(plate)
    m.join(part)
    m.lathe([(R + 0.1, H - 0.02), (R + 0.08, H + 0.04), (0.42, H + 1.1), (0.42, H + 1.25), (0.5, H + 1.28), (0, H + 1.42)] if q == 2 else [(R + 0.1, H - 0.05), (R + 0.1, H + 0.03), (0.42, H + 1.12), (0.42, H + 1.32), (0, H + 1.42)] if q else [(R + 0.1, H), (0, H + 1.42)], "metal", 0xb4b8b9, sides=n)
    if q:
        for i in range(n // 2 if q == 2 else 0):
            a = i / (n // 2) * math.tau
            strip(m, ((R + 0.06) * math.cos(a), (R + 0.06) * math.sin(a), H + 0.09), (0.45 * math.cos(a), 0.45 * math.sin(a), H + 1.13), 0.05, "metal", 0x9da2a4, out=(math.cos(a) * 0.5, math.sin(a) * 0.5, 1))
        # Stiffeners.
        for i in range(8 if q == 2 else 0):
            a = (i + 0.5) / 8 * math.tau
            m.box(((R + 0.03) * math.cos(a), (R + 0.03) * math.sin(a), H / 2 + 0.1), (0.07, 0.09, H - 0.2), "metal", 0xa4a9ab, turn=(0, 0, a))
        # Ladder in front, with hoops.
        s = 5 if q == 2 else 3
        for y in (0.22, -0.22):
            m.tube((R + 0.18, y, 0.3), (R + 0.18, y, H + 0.3), 0.025, "metal", STEEL, sides=s, caps=False)
        for i in range(26 if q == 2 else 5):
            z = 0.6 + (H - 0.4) * i / (26 if q == 2 else 5)
            m.tube((R + 0.18, -0.22, z), (R + 0.18, 0.22, z), 0.016 if q == 2 else 0.025, "metal", STEEL, sides=3, caps=False)
        if q == 2:
            for i in range(7):
                z = 2.6 + i * 0.85
                m.sweep([(R + 0.18, 0.24, z), (R + 0.5, 0.36, z), (R + 0.78, 0.2, z), (R + 0.78, -0.2, z), (R + 0.5, -0.36, z), (R + 0.18, -0.24, z)], 0.014, "metal", STEEL, sides=4)
        # A hatch and the auger that fills it.
        slab(m, (R * math.cos(1.2), R * math.sin(1.2), 1.1), (0.14, 0.8, 1.1), "metal", 0x8f9597, q, 0.02, turn=(0, 0, 1.2))
    m.tube((-0.9, -R - 2.2, 0.5), (0.0, -0.1, H + 1.38), 0.13, "metal", 0xb0573a, sides=(3, 5, 12)[q], caps=q > 0)
    if q:
        m.lathe([(0.16, 0.05), (0.42, 0.62), (0.38, 0.62), (0.12, 0.1)], "metal", 0xb0573a, at=(-0.92, -R - 2.25, 0), sides=12 if q == 2 else 5)
        for s_ in (1, -1):
            m.tube((-0.75 + s_ * 0.5, -R - 1.6, 0), (-0.72, -R - 1.55, 2.6), 0.03, "metal", STEEL, sides=4, caps=False)
    return m


finish("yard_grain_store", build, near=400, far=36, shadow=0.4, dust=0.35, foot=0.5, rust=0.15, patch=0.03)
