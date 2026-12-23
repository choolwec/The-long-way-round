"""A steel silo on legs, 4.4 m across and 13 m high, with a ladder and a railed top."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


R, Z0, Z1 = 2.1, 3.2, 11.2
C = 0xc3c7c6


def streaks(p, n, c, k):
    if k != "metal" or abs(n.z) > 0.6:
        return c
    a = math.atan2(p.y, p.x)
    s = max(0.0, noise.noise(Vector((a * 4.0, 7.7, p.z * 0.12))))
    r = rgb(0x9a6a48)
    t = 0.55 * s * min(1, max(0, (p.z - 2) / 6))
    return tuple(x * (1 - t) + y * t for x, y in zip(c, r))


def build(fine):
    m = Kit()
    k = 28 if fine else 14
    m.lathe([(R + 0.3, 0), (R + 0.3, 0.25), (0, 0.25)], "concrete", 0xa39c91, sides=k)
    # Hopper, body in rings with a lap at each, roof.
    m.lathe([(0.35, 1.2), (0.4, 1.35), (R - 0.02, Z0)], "metal", 0xa9aeae, sides=k)
    n = 8 if fine else 4
    h = (Z1 - Z0) / n
    for i in range(n):
        z = Z0 + i * h
        m.lathe([(R + 0.05, z), (R + 0.05, z + 0.14), (R, z + 0.18), (R, z + h)] if fine else [(R + 0.05, z), (R + 0.05, z + 0.2), (R, z + 0.22), (R, z + h)], "metal", shade(C, 0.95 + 0.08 * ((i * 0.618) % 1)), sides=k)
    m.lathe([(R + 0.1, Z1), (R + 0.1, Z1 + 0.12), (0.5, Z1 + 1.0), (0.5, Z1 + 1.35), (0, Z1 + 1.4)], "metal", 0xb6bbbb, sides=k)
    if fine:
        for i in range(14):
            a = i / 14 * math.tau
            m.box(((R + 0.04) * math.cos(a), (R + 0.04) * math.sin(a), (Z0 + Z1) / 2), (0.07, 0.09, Z1 - Z0), "metal", 0xaeb3b2, turn=(0, 0, a))
    # Legs with braces, chute.
    L = 6
    for i in range(L):
        a, b = i / L * math.tau, (i + 1) / L * math.tau
        p, q = (R * 0.97 * math.cos(a), R * 0.97 * math.sin(a)), (R * 0.97 * math.cos(b), R * 0.97 * math.sin(b))
        m.box((p[0], p[1], Z0 / 2 + 0.2), (0.2, 0.2, Z0), "metal", 0x7a8184, turn=(0, 0, a))
        m.tube((*p, 0.4), (*q, 2.6), 0.04, "metal", 0x7a8184, sides=5 if fine else 3, caps=False)
        if fine:
            m.tube((*q, 0.4), (*p, 2.6), 0.04, "metal", 0x7a8184, sides=5, caps=False)
    m.tube((0, 0, 0.75), (0, 0, 1.3), 0.3, "matte", 0xb0842c, sides=k // 2)
    # Ladder on the front with a cage, rail round the top.
    if fine:
        ladder(m, (R + 0.16, 0, 0.3), Z1 + 0.8, (1, 0), w=0.44, step=0.34, col=0xc9992e)
        for i in range(8):
            z = 3.0 + i * 1.1
            pts = [(R + 0.16 + 0.72 * math.sin(t) * 1.0, 0.36 * math.cos(t) * 1.05, z) for t in [j / 6 * math.pi for j in range(7)]]
            m.sweep(pts, 0.02, "metal", 0xc9992e, sides=3)
        for t in (0.8, 1.57, 2.34):
            m.tube((R + 0.16 + 0.72 * math.sin(t), 0.36 * math.cos(t), 3.0), (R + 0.16 + 0.72 * math.sin(t), 0.36 * math.cos(t), 10.7), 0.018, "metal", 0xc9992e, sides=3, caps=False)
    else:
        for s in (-1, 1):
            m.tube((R + 0.2, s * 0.24, 0.3), (R + 0.2, s * 0.24, Z1 + 1.1), 0.035, "metal", 0xc9992e, sides=3)
        for i in range(9):
            m.box((R + 0.2, 0, 1 + i * 1.15), (0.04, 0.46, 0.05), "metal", 0xc9992e)
    n = 12 if fine else 8
    pts = [((R - 0.05) * math.cos(i / n * math.tau), (R - 0.05) * math.sin(i / n * math.tau), Z1 + 0.12) for i in range(n + 1)]
    rail(m, pts, 1.0, r=0.03, col=0xc9992e, sides=5 if fine else 3, mid=fine)
    # Filling pipe up the back.
    m.sweep([(-R - 0.25, 0.5, 0.9), (-R - 0.25, 0.5, Z1 + 0.9), (-R + 0.15, 0.42, Z1 + 1.5), (-0.55, 0.12, Z1 + 1.3)], 0.12, "metal", 0x9aa1a3, sides=8 if fine else 4)
    m.occlude(reach=2.0, strength=0.5)
    return grime(m, foot=0.2, high=1.0).paint(streaks)


def middle():
    m = Kit()
    k = 14
    m.lathe([(R + 0.3, 0), (R + 0.3, 0.25), (0, 0.25)], "concrete", 0xa39c91, sides=k)
    m.lathe([(0.4, 0.9), (R - 0.02, Z0)], "metal", 0xa9aeae, sides=k)
    n = 4
    h = (Z1 - Z0) / n
    for i in range(n):
        z = Z0 + i * h
        m.lathe([(R + 0.06, z), (R + 0.06, z + 0.22), (R, z + 0.23), (R, z + h)], "metal", shade(C, 0.95 + 0.08 * ((i * 0.618) % 1)), sides=k)
    m.lathe([(R + 0.1, Z1), (R + 0.1, Z1 + 0.12), (0.5, Z1 + 1.0), (0, Z1 + 1.4)], "metal", 0xb6bbbb, sides=k)
    for i in range(6):
        a = i / 6 * math.tau
        m.tube((R * 0.97 * math.cos(a), R * 0.97 * math.sin(a), 0.2), (R * 0.97 * math.cos(a), R * 0.97 * math.sin(a), Z0 + 0.1), 0.14, "metal", 0x7a8184, sides=4, caps=False)
    for s in (-1, 1):
        m.tube((R + 0.2, s * 0.24, 0.3), (R + 0.2, s * 0.24, Z1 + 1.1), 0.035, "metal", 0xc9992e, sides=3, caps=False)
    for i in range(9):
        m.face([(R + 0.2, -0.24, 1 + i * 1.15), (R + 0.2, 0.24, 1 + i * 1.15), (R + 0.2, 0.24, 1.07 + i * 1.15), (R + 0.2, -0.24, 1.07 + i * 1.15)], "metal", 0xc9992e, both=True)
    for i in range(8):
        a, b = i / 8 * math.tau, (i + 1) / 8 * math.tau
        p, q = (2.05 * math.cos(a), 2.05 * math.sin(a), Z1 + 0.1), (2.05 * math.cos(b), 2.05 * math.sin(b), Z1 + 1.1)
        m.tube((p[0], p[1], q[2]), q, 0.035, "metal", 0xc9992e, sides=3, caps=False)
        m.tube(p, (p[0], p[1], q[2]), 0.035, "metal", 0xc9992e, sides=3, caps=False)
    m.sweep([(-R - 0.25, 0.5, 0.9), (-R - 0.25, 0.5, Z1 + 0.9), (-R + 0.15, 0.42, Z1 + 1.5), (-0.55, 0.12, Z1 + 1.3)], 0.13, "metal", 0x9aa1a3, sides=4)
    m.occlude(reach=2.0, strength=0.5)
    return grime(m, foot=0.2, high=1.0).paint(streaks)


far = Kit()
far.lathe([(0.4, 1.0), (R, Z0), (R, Z1), (0.5, Z1 + 1.0), (0, Z1 + 1.3)], "metal", 0xb4b9b8, sides=7)
for z in (6.8,):
    far.lathe([(R + 0.06, z), (R + 0.06, z + 0.3)], "metal", 0xd0d4d3, sides=7)
for i in range(4):
    a = (i + 0.5) / 4 * math.tau
    far.box((R * 0.9 * math.cos(a), R * 0.9 * math.sin(a), Z0 / 2), (0.24, 0.24, Z0), "metal", 0x7a8184)
far.face([(R + 0.2, -0.12, 0.3), (R + 0.2, 0.12, 0.3), (R + 0.2, 0.12, Z1 + 1.1), (R + 0.2, -0.12, Z1 + 1.1)], "metal", 0xb89a50, both=True)
save("buildings", "centre_silo", close=build(True), near=middle(), far=far)
