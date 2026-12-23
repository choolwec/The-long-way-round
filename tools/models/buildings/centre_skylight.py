"""A long skylight for a flat roof, 6 m along y and 2.6 m deep. Some of its panes are lit at night."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *

L, D, K, T = 3.0, 1.3, 0.42, 1.15


def panes(m, n, gap):
    for s in (-1, 1):
        for i in range(n):
            a, b = -L + 0.08 + i * (2 * L - 0.16) / n, -L + 0.08 + (i + 1) * (2 * L - 0.16) / n
            q = [(s * (D - 0.08), a + gap, K), (s * (D - 0.08), b - gap, K), (0, b - gap, T), (0, a + gap, T)]
            lit = (i * 2 + (s > 0)) % 5 in (1, 2)
            m.face(q if s > 0 else q[::-1], "lamp" if lit else "glass", 0x4c5450 if lit else shade(0x3a5058, 0.8 + 0.5 * ((i * 0.618 + s * 0.2) % 1)))


def build(fine):
    m = Kit()
    n = 8 if fine else 4
    for s in (-1, 1):
        slab(m, (s * D - 0.08, s * D + 0.08), (-L - 0.08, L + 0.08), (0, K + 0.03), "matte", 0xcfd0ca, "b")
        slab(m, (-D, D), (s * L - 0.08, s * L + 0.08), (0, K + 0.03), "matte", 0xcfd0ca, "bfk")
        q = [(D - 0.05, s * (L - 0.02), K), (0, s * (L - 0.02), T), (-(D - 0.05), s * (L - 0.02), K)]
        m.face(q if s > 0 else q[::-1], "glass", 0x3a5058)
        slab(m, (s * (D + 0.16) - 0.1, s * (D + 0.16) + 0.1), (-L - 0.1, L + 0.1), (0, 0.1), "matte", 0x5a5751, "b")
    panes(m, n, 0.0)
    for s in (-1, 1):
        for i in range(n + 1):
            y = -L + 0.08 + i * (2 * L - 0.16) / n
            if fine:
                m.tube((s * (D - 0.06), y, K + 0.03), (0, y, T + 0.02), 0.035, "metal", 0xd4d8d8, sides=4, caps=False)
            else:
                q = [(s * (D - 0.06), y - 0.04, K + 0.03), (s * (D - 0.06), y + 0.04, K + 0.03), (0, y + 0.04, T + 0.03), (0, y - 0.04, T + 0.03)]
                m.face(q if s > 0 else q[::-1], "metal", 0xd4d8d8)
    if fine:
        m.tube((0, -L, T + 0.02), (0, L, T + 0.02), 0.06, "metal", 0xd4d8d8, sides=6)
        # One pane stands open on a stay.
        m.face([(D - 0.02, 0.8, K + 0.42), (D - 0.02, 1.5, K + 0.42), (0.05, 1.5, T + 0.08), (0.05, 0.8, T + 0.08)], "glass", 0x4a6068, both=True)
        m.tube((D - 0.1, 1.15, K), (D - 0.05, 1.15, K + 0.42), 0.015, "metal", STEEL, sides=4)
    m.occlude(reach=0.8, strength=0.45)
    return grime(m, foot=0.2, high=0.4)


def light(n, bars):
    """A curb with a pitched glass roof of n panes a side, and bars between them."""
    m = Kit()
    slab(m, (-D - 0.1, D + 0.1), (-L - 0.1, L + 0.1), (0, K + 0.02), "matte", 0xcfd0ca, "bt")
    for s in (-1, 1):
        q = [(D, s * L, K), (0, s * L, T), (-D, s * L, K)]
        m.face(q if s > 0 else q[::-1], "glass", 0x3a5058)
        for i in range(n):
            a, b = -L + i * 2 * L / n, -L + (i + 1) * 2 * L / n
            q = [(s * (D + 0.1), a, K), (s * (D + 0.1), b, K), (0, b, T), (0, a, T)]
            lit = (i * 2 + (s > 0)) % 5 in (1, 2)
            m.face(q if s > 0 else q[::-1], "lamp" if lit else "glass", 0x4c5450 if lit else shade(0x3a5058, 0.8 + 0.5 * ((i * 0.618 + s * 0.2) % 1)))
            if bars and i:
                flat(m, (s * D, a, K + 0.05), (0, a, T + 0.03), 0.1, (s * 0.6, 0, 1), "metal", 0xd4d8d8)
    return m


save("buildings", "centre_skylight", close=build(True), near=light(4, True).occlude(reach=0.8, strength=0.3), far=light(2, False))
