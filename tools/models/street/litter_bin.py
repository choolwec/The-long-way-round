"""Litter bin with a slatted drum. A new prop: nothing in the game places it until some code asks for `litter_bin`."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *

GREEN, STEEL, DARK = 0x52795c, 0x8d9296, 0x26282a


def bin(slats, sides):
    m = Kit()
    m.lathe([(0.0, 0.06), (0.20, 0.06), (0.21, 0.80), (0.18, 0.80), (0.17, 0.45), (0, 0.45)], "matte", DARK, sides=sides)
    for i in range(slats):
        a = i / slats * math.tau
        m.box((0.245 * math.cos(a), 0.245 * math.sin(a), 0.45), (0.022, 0.5 / slats * 2.6, 0.72), "matte", GREEN, turn=(0, 0, a), bevel=0.004 if slats > 12 else 0, steps=1)
    for z in (0.13, 0.78):
        m.lathe([(0.23, z), (0.275, z), (0.275, z + 0.035), (0.23, z + 0.035)], "metal", STEEL, sides=sides)
    for i in range(3):
        a = i / 3 * math.tau + 0.5
        m.tube((0.19 * math.cos(a), 0.19 * math.sin(a), 0), (0.19 * math.cos(a), 0.19 * math.sin(a), 0.1), 0.018, "metal", STEEL, sides=6)
        m.tube((0.225 * math.cos(a), 0.225 * math.sin(a), 0.8), (0.225 * math.cos(a), 0.225 * math.sin(a), 1.0), 0.012, "metal", STEEL, sides=6)
    m.lathe([(0.29, 0.99), (0.29, 1.01), (0.2, 1.07), (0, 1.09)], "matte", GREEN, sides=sides)
    m.lathe([(0, 0.985), (0.29, 0.99)], "matte", DARK, sides=sides)
    # Rust and splashes near the ground.
    return m.occlude().paint(lambda p, n, c, k: shade(c, 0.78 + 0.22 * min(1, p.z / 0.3)))


def near():
    m = Kit()
    m.lathe([(0.25, 0.07), (0.255, 0.75)], "matte", shade(GREEN, 0.72), sides=7)
    m.lathe([(0.272, 0.75), (0.272, 0.815)], "metal", STEEL, sides=7)
    m.lathe([(0.272, 0.815), (0, 0.77)], "matte", DARK, sides=7)
    for i in range(3):
        a = i / 3 * math.tau + 0.5
        m.tube((0.225 * math.cos(a), 0.225 * math.sin(a), 0.8), (0.225 * math.cos(a), 0.225 * math.sin(a), 1.0), 0.016, "metal", STEEL, sides=3, caps=False)
    m.lathe([(0.29, 0.99), (0.2, 1.07), (0, 1.09)], "matte", GREEN, sides=7)
    return m.occlude(0.5).paint(lambda p, n, c, k: shade(c, 0.85 + 0.15 * min(1, p.z / 0.3)))


far = Kit().lathe([(0.25, 0.05), (0.26, 0.82)], "matte", shade(GREEN, 0.7), sides=5).lathe([(0.28, 0.98), (0, 1.09)], "matte", GREEN, sides=5)
save("street", "litter_bin", close=bin(24, 24), near=near(), far=far)
