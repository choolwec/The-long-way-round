"""A toll plaza, in parts. Traffic runs along +x, with the lane on the left (+y) of each booth.
street_toll_booth   a kerbed island 10 m long with posts for the roof and a booth, for the right-hand edge of a lane
street_toll_island  the same island without a booth, for the outer edge
street_toll_canopy  the roof: 9 m along x and 8 m along y, to be stretched along y; stands on z = 0, placed at 5 m
street_toll_reader  camera and lamp that hang over a lane where there are no booths; placed at 5.5 m"""
from street_common import *

CREAM, TEAL, YELLOW = 0xe6dfcd, 0x2c6a85, 0xe0ae2c


def island(m, close):
    # Kerb with rounded, striped noses.
    n = 6 if close else 2
    half = arc(4.7, 0, 0.3, 0.28, -90, 90, 2 * n) + arc(-4.7, 0, 0.3, 0.28, 90, 270, 2 * n)
    m.loft([[(x, y, 0) for x, y in half], [(x * 0.998, y * 0.95, 0.2) for x, y in half]], "concrete", 0xb9b2a5)
    for s in (1, -1):
        # A crash cushion at each end, black and yellow.
        for i in range(4):
            c = YELLOW if i % 2 == 0 else DARK
            m.lathe([(0.2, 0.2 + i * 0.16), (0.2, 0.36 + i * 0.16)], "matte", c, at=(4.55 * s, 0, 0), sides=14 if close else 6)
        m.lathe([(0.2, 0.84), (0.16, 0.9), (0, 0.91)] if close else [(0.2, 0.84), (0, 0.88)], "matte", DARK, at=(4.55 * s, 0, 0), sides=14 if close else 6)
        m.lathe([(0.11, 0.2), (0.11, 0.7), (0.105, 5.02)], "metal", 0xc9c3b7, at=(2.6 * s, 0, 0), sides=14 if close else 6)
        if close:
            m.lathe([(0.2, 0.2), (0.19, 0.25), (0.12, 0.27)], "metal", 0x9d978c, at=(2.6 * s, 0, 0), sides=14)
            for y in (0.29, -0.29):
                m.box((3.45 * s, y * 0.6, 0.5), (0.05, 0.05, 0.62), "metal", YELLOW)
            m.box((3.45 * s, 0, 0.79), (0.05, 0.4, 0.05), "metal", YELLOW)


def booth(close):
    m = Kit()
    island(m, close)
    b = 0.018 if close else 0
    # Cabin, 2.2 m long and 0.84 m wide.
    m.box((0, 0, 0.72), (2.2, 0.84, 1.04), "matte", CREAM, bevel=b)
    m.box((0, 0, 0.46), (2.21, 0.85, 0.2), "matte", TEAL)
    m.box((0, 0, 1.6), (2.06, 0.7, 0.74), "glass", 0x22303a)
    for sx in (1, -1):
        for sy in (1, -1):
            m.box((1.05 * sx, 0.37 * sy, 1.6), (0.1, 0.1, 0.76), "matte", CREAM)
    m.box((0, 0, 2.05), (2.2, 0.84, 0.17), "matte", CREAM, bevel=b)
    m.box((0, 0, 2.17), (2.44, 1.02, 0.08), "matte", TEAL, bevel=b)
    if close:
        for x in (-0.36, 0.3):
            for sy in (1, -1):
                m.box((x, 0.365 * sy, 1.6), (0.05, 0.05, 0.74), "metal", 0xb2aca0)
        # Serving hatch with a ledge, on the side of the lane.
        m.box((-0.03, 0.46, 1.24), (0.62, 0.16, 0.035), "metal", 0xb2aca0, bevel=0.006, steps=1)
        m.box((-0.03, 0.372, 1.6), (0.58, 0.02, 0.66), "glass", 0x0f161b)
        # Door at the back, cooler on the roof.
        m.box((0.74, -0.425, 1.15), (0.56, 0.02, 1.7), "matte", shade(CREAM, 0.85))
        m.box((0.54, -0.44, 1.15), (0.03, 0.03, 0.14), "metal", 0x6d6a64)
        m.box((-0.55, 0, 2.35), (0.62, 0.56, 0.3), "metal", 0xc6c1b6, bevel=0.02)
        m.lathe([(0.2, 2.5), (0.2, 2.52), (0, 2.52)], "matte", DARK, at=(-0.55, 0, 0), sides=14)
        m.box((0, 0, 1.93), (1.2, 0.1, 0.03), "lamp", 0xfff0d0)
        m.box((-1.13, 0, 0.75), (0.05, 0.4, 0.26), "matte", 0x33363a)
    # A lane light on the front of the roof: green, open.
    m.box((-1.18, 0.22, 2.36), (0.1, 0.34, 0.3), "matte", DARK)
    m.box((-1.235, 0.22, 2.36), (0.02, 0.2, 0.18), "lamp", 0x3fd070)
    return finish(m, reach=1.2)


def outer(close):
    m = Kit()
    island(m, close)
    m.box((-0.4, 0, 0.75), (0.36, 0.34, 1.1), "matte", TEAL, bevel=0.03 if close else 0)
    if close:
        m.box((-0.4, -0.175, 1.08), (0.24, 0.02, 0.2), "glass", 0x10171c)
        m.box((-0.4, -0.18, 0.82), (0.16, 0.02, 0.05), "matte", DARK)
    return finish(m, reach=1.2)


def canopy(close):
    m = Kit()
    m.box((0, 0, 0.3), (9.0, 8.0, 0.42), "roof", 0xb9b4a8)
    # A coloured band round the edge, with a light strip under it.
    for s in (1, -1):
        m.box((4.5 * s, 0, 0.28), (0.12, 8.0, 0.56), "matte", TEAL)
        m.box((4.57 * s, 0, 0.13), (0.03, 8.0, 0.07), "lamp", 0xffe6b8)
        m.box((0, 3.95 * s, 0.28), (8.9, 0.1, 0.55), "matte", TEAL)
    if close:
        for i in range(8):
            m.box((0, -3.5 + i, 0.535), (8.8, 0.07, 0.05), "roof", 0xa8a397)
        for x in (-2.6, 2.6):
            m.box((x, 0, 0.05), (0.22, 8.0, 0.1), "metal", 0xb2aca0)
        for x in (-1.2, 1.2):
            for y in (-2, 2):
                m.box((x, y, 0.07), (0.5, 0.9, 0.05), "lamp", 0xfff0d0)
        m.box((1.6, 1.2, 0.72), (1.2, 0.9, 0.4), "metal", 0xb5afa3, bevel=0.03)
    return finish(m, high=0, strength=0.4)


def reader(close):
    m = Kit()
    m.box((0, 0, 0.44), (0.5, 0.2, 0.36), "metal", 0xa39d92)
    m.box((0, 0, 0.16), (0.62, 0.42, 0.24), "matte", 0xdad4c6, bevel=0.03 if close else 0)
    m.box((0, 0, 0.03), (0.42, 0.26, 0.05), "lamp", 0x5ac8ff)
    if close:
        for y in (-0.32, 0.32):
            m.tube((-0.28, y, 0.2), (0.16, y, 0.3), 0.055, "matte", 0xdad4c6, sides=12)
            m.tube((-0.31, y, 0.194), (-0.27, y, 0.202), 0.045, "glass", 0x10151a, sides=12)
        m.tube((0, -0.32, 0.3), (0, 0.32, 0.3), 0.02, "metal", 0xa39d92, sides=8)
    return finish(m, high=0)


def far_island(cabin):
    m = Kit().box((0, 0, 0.1), (10, 0.56, 0.2), "concrete", 0xb0a99d)
    for s in (1, -1):
        m.box((4.55 * s, 0, 0.55), (0.34, 0.34, 0.7), "matte", 0xa8872f)
        m.tube((2.6 * s, 0, 0.2), (2.6 * s, 0, 5.02), 0.11, "metal", 0xc0baae, sides=3, caps=False)
    if cabin:
        m.box((0, 0, 0.72), (2.2, 0.84, 1.04), "matte", CREAM).box((0, 0, 1.6), (2.1, 0.76, 0.74), "glass", 0x22303a).box((0, 0, 2.1), (2.4, 1.0, 0.24), "matte", TEAL)
    return m


save("street", "street_toll_booth", close=booth(True), near=booth(False), far=far_island(True))
save("street", "street_toll_island", close=outer(True), near=outer(False), far=far_island(False))
save("street", "street_toll_canopy", close=canopy(True), near=canopy(False), far=Kit().box((0, 0, 0.29), (9.1, 8.0, 0.56), "roof", 0xaaa598))
save("street", "street_toll_reader", close=reader(True), near=reader(False), far=Kit().box((0, 0, 0.3), (0.5, 0.36, 0.6), "matte", 0xc0baae).box((0, 0, 0.02), (0.44, 0.3, 0.04), "lamp", 0x5ac8ff))
