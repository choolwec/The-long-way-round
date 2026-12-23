"""Three floors of a round glass corner, 10.8 m high, to be stacked. The corner of the building is at (0, 0) and the walls run along -x and -y."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


C, R, F, N = -1.35, 2.25, 3.6, 3
A = math.asin(-C / R)          # where the round meets the wall
A0, A1 = -(math.pi / 2 - A), math.pi - A


def at(t, r, z):
    a = A0 + (A1 - A0) * t
    return (C + r * math.cos(a), C + r * math.sin(a), z)


def band(m, n, r0, z0, r1, z1, mat, col):
    for i in range(n):
        m.face([at(i / n, r0, z0), at((i + 1) / n, r0, z0), at((i + 1) / n, r1, z1), at(i / n, r1, z1)], mat, col(i) if callable(col) else col)


def build(n, fine):
    m = Kit()
    for k in range(N):
        z = k * F
        # Panel under the window, a slab edge that stands out, the glass.
        band(m, n, R + 0.02, z + 0.12, R + 0.02, z + 0.82, "body", 0xb8bcbe)
        band(m, n, R, z + 0.82, R, z + F - 0.12, "glass", lambda i: shade(0x24363f, 0.8 + 0.5 * ((i * 0.618 + k * 0.37) % 1)))
        if fine:
            band(m, n, R + 0.03, z - 0.12, R + 0.15, z - 0.10, "body", 0x9a9c9c)
            band(m, n, R + 0.15, z - 0.10, R + 0.15, z + 0.10, "body", 0xffffff)
            band(m, n, R + 0.15, z + 0.10, R + 0.02, z + 0.12, "body", 0xe2e4e4)
            band(m, n, R + 0.03, z + 0.82, R + 0.0, z + 0.9, "metal", 0xb9bec0)
        else:
            band(m, n, R + 0.0, z - 0.12, R + 0.13, z - 0.06, "body", 0x9a9c9c)
            band(m, n, R + 0.13, z - 0.06, R + 0.02, z + 0.12, "body", 0xffffff)
    for i in range(n + 1):
        if not fine and i % 2:
            continue
        a = A0 + (A1 - A0) * i / n
        m.box((C + (R + 0.03) * math.cos(a), C + (R + 0.03) * math.sin(a), N * F / 2), (0.12, 0.07, N * F - 0.2), "metal", 0xb4babc, turn=(0, 0, a))
    # Lid, for the topmost one.
    m.face([at(i / n, R + 0.13, N * F - 0.1) for i in range(n + 1)] + [(C, C, N * F - 0.1)], "body", 0xb0b2b2)
    return m


def light(n, bars):
    """Glass with a band at every floor. The ledge under each band only where it can be made out."""
    m = Kit()
    for k in range(N):
        z = k * F
        band(m, n, R, z + 0.8, R, z + F - 0.1, "glass", lambda i: shade(0x24363f, 0.8 + 0.5 * ((i * 0.618 + k * 0.37) % 1)))
        if bars:
            band(m, n, R + 0.03, z - 0.1, R + 0.13, z - 0.06, "body", 0x9a9c9c)
            band(m, n, R + 0.13, z - 0.06, R + 0.05, z + 0.82, "body", 0xdfe2e2)
        else:
            band(m, n, R + 0.08, z - 0.1, R + 0.05, z + 0.82, "body", 0xd4d7d7)
    for i in range(0, n + 1) if bars else ():
        a = A0 + (A1 - A0) * i / n
        c, s = math.cos(a), math.sin(a)
        p = (C + (R + 0.08) * c, C + (R + 0.08) * s)
        flat(m, (*p, 0.1), (*p, N * F - 0.1), 0.09, (c, s, 0), "metal", 0xb4babc)
    m.face([at(i / n, R + 0.13, N * F - 0.1) for i in range(n + 1)] + [(C, C, N * F - 0.1)], "body", 0xb0b2b2)
    return m


save("buildings", "centre_corner_glass", close=build(16, True), near=light(7, True), far=light(3, False))
