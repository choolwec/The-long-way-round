"""The top of a tower: a tall screen of upright blades round the roof, lit from below. 20 m square, to be stretched."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


S, H = 10.0, 5.5


def build(fine):
    m = Kit()
    n = 16 if fine else 10
    side = Kit()
    # One side, along y at x = S; turned round four times.
    slab(side, (S - 0.35, S + 0.1), (-S - 0.1, S + 0.1), (0, 0.75), "body", 0xe8e6e0, "btlr")
    side.face([(S - 0.35, -S + 0.35, 0.75), (S + 0.1, -S - 0.1, 0.75), (S + 0.1, S + 0.1, 0.75), (S - 0.35, S - 0.35, 0.75)], "body", 0xc8c6c0)
    side.face([(S - 0.12, -S + 0.2, 0.77), (S + 0.0, -S + 0.2, 0.77), (S + 0.0, S - 0.2, 0.77), (S - 0.12, S - 0.2, 0.77)], "lamp", 0xffd08a)
    side.face([(S - 0.3, -S, 0.80), (S - 0.3, S, 0.80), (S - 0.3, S, 1.5), (S - 0.3, -S, 1.5)], "lamp", 0x5f584a)
    for i in range(n):
        y = -S + (i + 0.5) * 2 * S / n
        if fine:
            side.box((S - 0.02, y, 3.0), (0.62, 0.13, 4.5), "body", 0xf4f3ef, bevel=0.02, steps=1)
        else:
            slab(side, (S - 0.33, S + 0.29), (y - 0.08, y + 0.08), (0.75, 5.2), "body", 0xf4f3ef, "tb")
    # Rings: one low, one at the top with a lip.
    for z, h, out in ((2.9, 0.16, 0.1), (5.2, 0.34, 0.36)):
        slab(side, (S - 0.4, S + out), (-S - out, S + out), (z, z + h), "body", 0xffffff, "lr", {"b": 0xa09d97, "t": 0xe6e4de})
    # Struts behind.
    for y in ((-7.5, -2.5, 2.5, 7.5) if fine else (-5, 5)):
        side.tube((S - 0.4, y, 5.2), (S - 2.2, y, 0.05), 0.07, "metal", STEEL, sides=6 if fine else 3, caps=False)
    if fine:
        side.box((S - 1.0, 0, 2.86), (1.0, 2 * S - 2, 0.05), "metal", 0x868c90)
    for i in range(4):
        m.join(side, turn=(0, 0, i * math.pi / 2))
    for x in (-1, 1):
        for y in (-1, 1):
            m.box((x * S, y * S, H / 2 + 0.05), (0.62, 0.62, H + 0.1), "body", 0xf4f3ef, bevel=0.05 if fine else 0)
    return m


def light(n, inside):
    """The same screen with n blades a side; `inside` for the parts that are only seen from near."""
    m = Kit()
    s = Kit()
    slab(s, (S - 0.35, S + 0.1), (-S - 0.1, S + 0.1), (0, 0.75), "body", 0xe0deda, "blr" if inside else "blrk", {"t": 0xc8c6c0})
    s.face([(S - 0.3, -S, 0.80), (S - 0.3, S, 0.80), (S - 0.3, S, 1.5), (S - 0.3, -S, 1.5)], "lamp", 0x5f584a, both=inside)
    if inside:
        s.face([(S - 0.12, -S + 0.2, 0.77), (S + 0.0, -S + 0.2, 0.77), (S + 0.0, S - 0.2, 0.77), (S - 0.12, S - 0.2, 0.77)], "lamp", 0xffd08a)
        strip(s, (S + 0.05, -S, 2.98), (S + 0.05, S, 2.98), 0.2, "body", 0xffffff)
    for i in range(n):
        y = -S + (i + 0.5) * 2 * S / n
        if inside:
            slab(s, (S - 0.33, S + 0.29), (y - 0.09, y + 0.09), (0.75, 5.2), "body", 0xf4f3ef, "tbk")
        else:
            flat(s, (S + 0.2, y, 0.75), (S + 0.2, y, 5.2), 0.34, (1, 0, 0), "body", 0xf0eeea)
    slab(s, (S - 0.4, S + 0.36), (-S - 0.36, S + 0.36), (5.2, 5.54), "body", 0xffffff, "lr" if inside else "blr", {"b": 0xa09d97, "t": 0xe6e4de})
    for i in range(4):
        m.join(s, turn=(0, 0, i * math.pi / 2))
    for x in (-1, 1) if inside else ():
        for y in (-1, 1):
            slab(m, (x * S - 0.31, x * S + 0.31), (y * S - 0.31, y * S + 0.31), (0, H + 0.1), "body", 0xf4f3ef, "b")
    return m


save("buildings", "centre_crown", close=build(True), near=light(7, True), far=light(4, False))
