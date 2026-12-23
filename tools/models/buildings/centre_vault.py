"""A rounded roof for the top of a tower: half a barrel along y, 20 m square and 6 m high, to be stretched. The ends are glass; the shell takes the colour it is given."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


S, H = 10.0, 6.0


def ring(n, y, k=1.0):
    return [Vector((S * k * math.cos(math.pi * i / n), y, H * k * math.sin(math.pi * i / n))) for i in range(n + 1)]


def build(n, ribs, fine):
    m = Kit()
    a, b = ring(n, S), ring(n, -S)
    for i in range(n):
        m.face([a[i], a[i + 1], b[i + 1], b[i]], "body", shade(0xecece8, 0.97 + 0.05 * (i % 2)))
    for s in (-1, 1):
        e = ring(n, s * (S - 0.4), 0.95)
        m.face(e if s < 0 else e[::-1], "glass", 0x2c434c)
        # The shell stands out a little over the glass.
        o, e = ring(n, s * S), ring(n, s * S, 0.93)
        for i in range(n):
            q = [o[i], e[i], e[i + 1], o[i + 1]]
            m.face(q if s < 0 else q[::-1], "body", 0xffffff)
        if fine:
            for i in range(-3, 4):
                x = i * 2.4
                z = H * 0.93 * math.sqrt(1 - (x / S / 0.93) ** 2)
                m.box((x, s * (S - 0.36), z / 2), (0.16, 0.2, z), "metal", 0xd4dad8)
            m.box((0, s * (S - 0.36), 2.6), (16, 0.22, 0.2), "metal", 0xd4dad8)
    for k in range(ribs):
        y = -S + 2 * S * k / (ribs - 1)
        if fine:
            m.sweep([Vector((p.x * 1.005, y, p.z * 1.01)) for p in ring(n, 0)], 0.14, "metal", 0xc4cac8, sides=4)
        else:
            c, e = ring(n, y - 0.12, 1.008), ring(n, y + 0.12, 1.008)
            for i in range(n):
                m.face([e[i], e[i + 1], c[i + 1], c[i]], "metal", 0xb8bebc)
    return m


save("buildings", "centre_vault", close=build(20, 9, True), near=build(10, 5, False), far=build(5, 0, False))
