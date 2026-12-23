"""Yard crane for containers: 21.6 m wide along x and 14.4 m high, with its cabin and a spreader on ropes."""
from yard_common import *

Y, HX, HB = 0xe0a21f, 10.8, 12.8


def build(q):
    m = Kit()
    dk = shade(Y, 0.82)
    for s in (1, -1):
        # A-shaped legs on a travelling beam with wheels.
        for t in (1, -1):
            if t > 0 and q:
                slab(m, (s * HX, 0, 1.0), (0.55, 5.2, 0.5), "matte", dk, q, 0.03)
            a, b = Vector((s * HX, t * 2.2, 1.2)), Vector((s * (HX - 0.1), t * 0.75, HB))
            d = 0.27
            w = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
            if q == 0:
                m.tube(a, b, 0.38, "matte", Y, sides=3, r2=0.3, caps=False)
                continue
            m.loft([[a + Vector((x * d, y * d, 0)) for x, y in w][::-1], [b + Vector((x * d * 0.8, y * d * 0.8, 0)) for x, y in w][::-1]], "matte", Y)
        if q:
            m.box((s * (HX - 0.05), 0, 7.0), (0.3, 2.9, 0.3), "matte", dk)
            for t in (1, -1):
                for u in (0.35, -0.35):
                    m.tube((s * HX - 0.16, t * 2.1 + u, 0.36), (s * HX + 0.16, t * 2.1 + u, 0.36), 0.36, "matte", 0x2a2b2d, sides=16 if q == 2 else 6)
                m.box((s * HX, t * 2.1, 0.68), (0.45, 1.3, 0.25), "matte", 0x33363a)
        else:
            m.box((s * HX, 0, 0.45), (0.35, 5.0, 0.9), "matte", 0x33363a)
    # Twin beams with stiffeners and a walkway.
    for t in (1, -1):
        slab(m, (0, t * 0.8, HB + 0.55), (2 * HX + 1.4, 0.42, 1.1), "matte", Y, q, 0.02)
        if q:
            k = 18 if q == 2 else 9
            for i in range(k):
                x = -HX + 2 * HX * (i + 0.5) / k
                m.box((x, t * 1.02, HB + 0.55), (0.07, 0.04, 1.06), "matte", dk)
            m.box((0, t * 0.8, HB + 1.13), (2 * HX + 1.3, 0.09, 0.07), "metal", 0x6a6d70)
    if q:
        for s in (1, -1):
            m.box((s * (HX + 0.55), 0, HB + 0.55), (0.3, 1.9, 0.9), "matte", dk)
        y = 1.45
        m.box((0, y, HB + 0.12), (2 * HX, 0.65, 0.05), "metal", 0x8d9294)
        k = 16 if q == 2 else 8
        for i in range(k + 1):
            x = -HX + 2 * HX * i / k
            m.tube((x, y + 0.3, HB + 0.12), (x, y + 0.3, HB + 1.15), 0.022 if q == 2 else 0.035, "matte", dk, sides=3, caps=False)
        for z in (0.65, 1.15) if q == 2 else (1.15,):
            m.tube((-HX, y + 0.3, HB + z), (HX, y + 0.3, HB + z), 0.022 if q == 2 else 0.035, "matte", dk, sides=3, caps=False)
    # Trolley, cabin, ropes and spreader.
    x = 3.0
    slab(m, (x, 0, HB + 1.45), (2.6, 2.1, 0.6), "matte", 0x4a5560, q, 0.04)
    slab(m, (x + 1.9, 0, HB - 0.9), (1.4, 1.3, 1.6), "glass", 0x2a3a42, q, 0.04)
    if q:
        slab(m, (x + 1.9, 0, HB - 0.05), (1.55, 1.45, 0.12), "matte", 0xe8e6dd, q, 0.02)
    low = 9.6
    if q:
        m.box((x + 1.9, 0, HB - 1.72), (1.5, 1.4, 0.12), "matte", 0xe8e6dd)
        m.tube((x - 0.6, 0, HB + 1.9), (x + 0.6, 0, HB + 1.9), 0.3, "matte", 0x33363a, sides=12 if q == 2 else 6)
        for s in (1, -1):
            for t in (1, -1):
                m.tube((x + s * 0.7, t * 0.45, low + 0.2), (x + s * 0.5, t * 0.35, HB + 1.2), 0.022 if q == 2 else 0.03, "matte", 0x2a2b2d, sides=3, caps=False)
    slab(m, (x, 0, low), (5.6, 0.5, 0.3), "matte", 0xc8452f, q, 0.02)
    if q:
        for s in (1, -1):
            slab(m, (x + s * 2.75, 0, low - 0.05), (0.3, 2.2, 0.25), "matte", 0xc8452f, q, 0.02)
        for s in (1, -1):
            m.box((s * (HX - 1.0), -1.05, HB - 0.08), (0.7, 0.4, 0.1), "matte", 0x33363a)
            m.face([(s * (HX - 1.0) - 0.3, -1.22, HB - 0.14), (s * (HX - 1.0) - 0.3, -0.88, HB - 0.14), (s * (HX - 1.0) + 0.3, -0.88, HB - 0.14), (s * (HX - 1.0) + 0.3, -1.22, HB - 0.14)], "lamp", 0xfff2d0)
        # Ladder up one leg.
        for y in (0.0, 0.35):
            m.tube((-HX - 0.35, 1.9 + y - 0.9, 1.2), (-HX - 0.3, 0.7 + y - 0.2, HB + 0.1), 0.025 if q == 2 else 0.035, "metal", STEEL, sides=3, caps=False)
        for i in range(24 if q == 2 else 7):
            t = (i + 0.5) / (24 if q == 2 else 7)
            y = 1.0 + (0.5 - 1.0) * t
            m.tube((-HX - 0.34, y, 1.2 + (HB - 1.1) * t), (-HX - 0.34, y + 0.35, 1.2 + (HB - 1.1) * t), 0.016 if q == 2 else 0.028, "metal", STEEL, sides=3, caps=False)
    return m


finish("yard_gantry", build, near=430, far=70, shadow=0.35, dust=0.3, patch=0.05, size=1.5)
