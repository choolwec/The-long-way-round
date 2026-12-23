"""A second sign on the frame of centre_sign: a round badge with a rising sun, and the word BANK. 16 m wide."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_sign import *


def badge(m, y, z, r, level):
    n = (24, 12, 8)[level]
    ring = lambda k, x, a=0.0, b=math.tau: [(x, y + k * r * math.cos(a + (b - a) * i / n), z + k * r * math.sin(a + (b - a) * i / n)) for i in range(n + (b - a < 6))]
    if level == 0:
        m.loft([ring(1.0, -0.06), ring(1.0, 0.3)], "metal", 0xe4e6e4)
    m.face(ring(1.0, 0.31), "lamp", 0x2f7a5c)
    m.face(ring(1.0, 0.12)[::-1], "metal", 0x8a8f92)
    m.face(ring(0.52, 0.33, 0, math.pi), "lamp", 0xf0c050)
    for i in range(5 if level < 2 else 0):
        a = math.pi * (i + 0.5) / 5
        c, s = math.cos(a), math.sin(a)
        p = lambda k, t: (0.33, y + r * (k * c - t * s), z + r * (k * s + t * c))
        m.face([p(0.6, -0.05), p(0.85, -0.07), p(0.85, 0.07), p(0.6, 0.05)], "lamp", 0xf0c050)
    m.face([(0.34, y - 0.8 * r, z - 0.16 * r), (0.34, y + 0.8 * r, z - 0.16 * r), (0.34, y + 0.8 * r, z), (0.34, y - 0.8 * r, z)], "lamp", 0xf4ecd8)


def build(level):
    m = Kit()
    frame(m, 7.9, level)
    badge(m, -5.6, 3.0, 2.1, level)
    word(m, "BANK", -2.6, 1.9, 0.95, level, 0xf4ecd8)
    return m


save("buildings", "centre_sign_2", close=build(0), near=build(1), far=build(2))
