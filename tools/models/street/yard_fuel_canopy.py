"""Flat roof over the pumps, 9.2 by 16 m on two columns, with lights beneath. The edge takes the colour given by the game."""
from yard_common import *

HX, HY, LOW, TOP = 4.6, 8.0, 4.75, 5.7


def build(q):
    m = Kit()
    if q:
        # The edge: a band of colour between two white ones, with rounded corners close by.
        n = 5 if q == 2 else 2
        r = 0.35
        ring = []
        for cx, cy, a0 in ((HX - r, HY - r, 0), (-HX + r, HY - r, math.pi / 2), (-HX + r, -HY + r, math.pi), (HX - r, -HY + r, math.pi * 1.5)):
            for i in range(n + 1):
                a = a0 + math.pi / 2 * i / n
                ring.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        band = lambda k, z: [(x * k, y * k, z) for x, y in ring]
        m.loft([band(1.0, LOW), band(1.004, LOW + 0.16)], "lamp", 0xd8d4c8, caps=False)
        m.loft([band(1.004, LOW + 0.16), band(1.004, TOP - 0.16)], "body", 0xffffff, caps=False)
        m.loft([band(1.004, TOP - 0.16), band(1.0, TOP)], "matte", 0xeeece4, caps=False)
        m.loft([band(1.0, TOP), band(0.96, TOP), band(0.955, TOP - 0.25)], "matte", 0xc9c9c2, caps=False)
        m.face(band(0.957, TOP - 0.25), "roof", 0xa9aaa4)
        m.face(band(1.0, LOW)[::-1], "matte", 0xdfe0da)
        # Seams and drains on the roof.
        for i in range(7):
            m.box((0, -6.6 + i * 2.2, TOP - 0.235), (HX * 1.9, 0.07, 0.04), "roof", 0x8f918c)
        for y in (-4.4, 4.4):
            m.box((0, y, TOP - 0.15), (0.9, 1.1, 0.26), "metal", 0xb9bcbc, bevel=0.03 if q == 2 else 0)
    else:
        m.box((0, 0, LOW + 0.08), (HX * 2 + 0.03, HY * 2 + 0.03, 0.16), "lamp", 0xd8d4c8)
        m.box((0, 0, (LOW + TOP) / 2), (HX * 2 + 0.03, HY * 2 + 0.03, TOP - LOW - 0.32), "body", 0xffffff)
        m.box((0, 0, TOP - 0.08), (HX * 2, HY * 2, 0.16), "matte", 0xeeece4)
        m.face([(-HX + 0.2, -HY + 0.2, TOP + 0.01), (HX - 0.2, -HY + 0.2, TOP + 0.01), (HX - 0.2, HY - 0.2, TOP + 0.01), (-HX + 0.2, HY - 0.2, TOP + 0.01)], "roof", 0xa9aaa4)
    # Lights beneath.
    for x in (-2.4, 2.4):
        for y in (-6, -2, 2, 6) if q else (0,):
            if q:
                m.box((x, y, LOW - 0.02), (0.75, 0.75, 0.06), "matte", 0xc9ccc9)
                m.face([(x - 0.3, y - 0.3, LOW - 0.055), (x - 0.3, y + 0.3, LOW - 0.055), (x + 0.3, y + 0.3, LOW - 0.055), (x + 0.3, y - 0.3, LOW - 0.055)], "lamp", 0xfff4d8)
            else:
                m.face([(x - 0.3, y - 6, LOW - 0.02), (x - 0.3, y + 6, LOW - 0.02), (x + 0.3, y + 6, LOW - 0.02), (x + 0.3, y - 6, LOW - 0.02)], "lamp", 0xfff4d8)
    # Columns clad in colour to the height of a car.
    for y in (-4, 4):
        slab(m, (0, y, LOW / 2), (0.42, 0.42, LOW), "matte", 0xe6e5de, q, 0.03)
        if q:
            slab(m, (0, y, 1.35), (0.5, 0.5, 0.9), "body", 0xffffff, q, 0.03)
            m.box((0, y, LOW - 0.12), (0.8, 0.8, 0.24), "matte", 0xd5d5ce, top=(1.4, 1.4))
    return m


finish("yard_fuel_canopy", build, near=250, far=60, shadow=0.45, dust=0.3, patch=0.05, size=2.5)
