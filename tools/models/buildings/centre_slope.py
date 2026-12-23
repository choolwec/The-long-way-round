"""A sloping top for a glass tower: 20 m square and 10 m high at the back, to be stretched. The slope looks to +x; the walls take the colour they are given."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


S, H, LIP = 10.0, 10.0, 0.6
PANE, BAR = 0x2c444c, 0xdfe5e3


def top(x):
    return LIP + (H - LIP) * (S - x) / (2 * S)


def build(n, fine):
    """n panes across and up the slope."""
    m = Kit()
    for s in (-1, 1):
        q = [(s * S, y, z) for y, z in ((-s * S, 0), (s * S, 0), (s * S, top(s * S)), (-s * S, top(s * S)))]
        m.face(q, "body", 0xe8e8e4)
        q = [(-S, s * S, 0), (S, s * S, 0), (S, s * S, LIP), (-S, s * S, H)]
        m.face(q if s < 0 else q[::-1], "body", 0xdcdcd8)
    w, u = Vector((-2 * S, 0, H - LIP)), Vector((H - LIP, 0, 2 * S)).normalized()
    for i in range(n):
        for k in range(n if fine else 1):
            a, b = Vector((S, -S + 2 * S * i / n, LIP)), Vector((0, 2 * S / n, 0))
            c, e = (k / n, (k + 1) / n) if fine else (0, 1)
            m.face([a + w * c, a + b + w * c, a + b + w * e, a + w * e], "glass", shade(PANE, 0.8 + 0.5 * ((i * 0.618 + k * 0.37) % 1)))
    if fine:
        for i in range(n + 1):
            y = -S + 2 * S * i / n
            m.box((0, y, (H + LIP) / 2 + 0.08), (w.length, 0.16, 0.22), "metal", BAR, turn=(0, math.atan2(H - LIP, 2 * S), 0))
            p = Vector((S, 0, LIP)) + w * (i / n) + u * 0.08
            m.box(p, (0.16, 2 * S, 0.2), "metal", BAR, turn=(0, math.atan2(H - LIP, 2 * S), 0))
    else:
        for i in range(1, n):
            y = -S + 2 * S * i / n
            flat(m, Vector((S, y, LIP)) + u * 0.06, Vector((-S, y, H)) + u * 0.06, 0.24, u, "metal", BAR)
    # A pale edge all round the slope: it is what shows against the sky.
    for s in (-1, 1):
        lean(m, (S, s * (S + 0.05), LIP), (-S, s * (S + 0.05), H), 0.5, 0.5, "body", 0xffffff)
    slab(m, (-S - 0.3, -S + 0.3), (-S - 0.3, S + 0.3), (H - 0.35, H + 0.25), "body", 0xffffff, "" if fine else "blr")
    return m


save("buildings", "centre_slope", close=build(8, True), near=build(6, False), far=build(1, False))
