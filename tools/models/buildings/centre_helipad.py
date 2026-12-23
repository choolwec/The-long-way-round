"""A landing place for helicopters on a tower: a raised deck with eight sides, 15 m across, net, lamps and steps."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centre_kit import *


R, Z = 6.6, 1.5
DECK, LINE, GREEN = 0x5c6660, 0xf0efe8, 0x4c6156


def octa(r, z=0.0, n=8):
    return [Vector((r * math.cos((i + 0.5) / n * math.tau), r * math.sin((i + 0.5) / n * math.tau), z)) for i in range(n)]


def ring(m, r0, r1, z, mat, col, n):
    a, b = [[Vector((r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z)) for i in range(n)] for r in (r0, r1)]
    for i in range(n):
        j = (i + 1) % n
        m.face([a[i], b[i], b[j], a[j]], mat, col)


def marks(m, z, n):
    ring(m, 3.7, 4.15, z, "matte", LINE, n)
    for s in (-1, 1):
        m.face([(-1.5, s * 1.0 - 0.28, z), (1.5, s * 1.0 - 0.28, z), (1.5, s * 1.0 + 0.28, z), (-1.5, s * 1.0 + 0.28, z)], "matte", LINE)
    m.face([(-0.28, -0.72, z), (0.28, -0.72, z), (0.28, 0.72, z), (-0.28, 0.72, z)], "matte", LINE)


def build(fine):
    m = Kit()
    o, o2 = octa(R, Z), octa(R, Z - 0.35)
    q = octa(R - 0.35, Z)
    for i in range(8):
        j = (i + 1) % 8
        m.face([q[i], o[i], o[j], q[j]], "concrete", 0xa8a59c)
    m.face(octa(R - 0.35, Z), "matte", GREEN)
    ring(m, 4.15, 4.6, Z + 0.02, "matte", 0x566c5e, 24)
    marks(m, Z + 0.03, 40 if fine else 20)
    for i in range(8):
        j = (i + 1) % 8
        m.face([o2[i], o2[j], o[j], o[i]], "metal", 0xc9ccca)
        # Net leaning outwards on arms.
        a, b = o2[i], o2[j]
        ua, ub = octa(R + 1.0, Z - 0.05)[i], octa(R + 1.0, Z - 0.05)[j]
        n = 4 if fine else 2
        for k in range(n + 1):
            t = k / n
            m.tube(a.lerp(b, t), ua.lerp(ub, t), 0.035, "metal", 0xb0b5b7, sides=4 if fine else 3, caps=False)
        m.tube(ua, ub, 0.04, "metal", 0xc9a23a, sides=5 if fine else 3, caps=False)
        for t in ((0.33, 0.66) if fine else (0.5,)):
            m.tube(a.lerp(ua, t), b.lerp(ub, t), 0.014, "metal", 0x9aa0a3, sides=3, caps=False)
        # Legs and beams.
        q = octa(R - 1.0, 0)[i]
        m.tube(q, q + Vector((0, 0, Z - 0.3)), 0.13, "metal", 0x8d9396, sides=8 if fine else 4, caps=False)
        q2 = octa(R - 1.0, 0)[j]
        m.tube(q + Vector((0, 0, 0.1)), q2 + Vector((0, 0, Z - 0.35)), 0.04, "metal", 0x8d9396, sides=3, caps=False)
    m.face(o2[::-1], "metal", 0x6b7073)
    # Steps down on the -x side.
    a = math.pi
    for s in (-1, 1):
        m.tube((-6.0, 1.9 + s * 0.45, Z), (-8.0, 1.9 + s * 0.45, 0.0), 0.05, "metal", STEEL, sides=4)
        m.tube((-6.1, 1.9 + s * 0.45, Z + 0.95), (-8.0, 1.9 + s * 0.45, 0.95), 0.025, "metal", 0xc9a23a, sides=4)
        m.tube((-8.0, 1.9 + s * 0.45, 0), (-8.0, 1.9 + s * 0.45, 0.95), 0.025, "metal", 0xc9a23a, sides=4)
    for i in range(6 if fine else 3):
        t = (i + 0.7) / (6 if fine else 3)
        m.box((-6.1 - 1.9 * t, 1.9, Z * (1 - t) + 0.02), (0.28, 0.9, 0.04), "metal", 0xa8adaf)
    # Wind sock.
    m.tube((5.6, 5.2, 0), (5.6, 5.2, 4.2), 0.04, "metal", 0xd8d8d2, sides=5)
    for i, (x, r) in enumerate(((0, 0.26), (0.42, 0.22), (0.84, 0.18), (1.26, 0.14))):
        m.tube((5.6 + x, 5.2, 4.1 - i * 0.05), (6.02 + x, 5.2, 4.05 - i * 0.05), r, "matte", 0xd9622a if i % 2 == 0 else 0xe8e4da, sides=10 if fine else 5, r2=r - 0.04, caps=False)
    m.occlude(reach=1.5, strength=0.5)
    grime(m, foot=0, blot=0.22, size=2.4)
    for i in range(16 if fine else 8):
        t = (i + 0.5) / (16 if fine else 8) * math.tau
        p = (R - 0.35) * (0.96 if (i // 1) % 2 else 0.98)
        m.box((p * 0.955 * math.cos(t), p * 0.955 * math.sin(t), Z + 0.06), (0.2, 0.2, 0.1), "lamp", 0x9cf0a0, turn=(0, 0, t))
    return m


def middle():
    m = Kit()
    o, o2, u = octa(R, Z), octa(R, Z - 0.35), octa(R + 1.0, Z - 0.05)
    q = octa(R - 0.35, Z)
    m.face(q, "matte", GREEN)
    marks(m, Z + 0.03, 14)
    for i in range(8):
        j = (i + 1) % 8
        m.face([q[i], o[i], o[j], q[j]], "concrete", 0xa8a59c)
        m.face([o2[i], o2[j], o[j], o[i]], "metal", 0xc9ccca)
        strip(m, o2[i], u[i], 0.09, "metal", 0xb0b5b7)
        strip(m, u[i], u[j], 0.1, "metal", 0xc9a23a)
        p = octa(R - 1.0, 0)[i]
        m.tube(p, p + Vector((0, 0, Z - 0.3)), 0.17, "metal", 0x8d9396, sides=3, caps=False)
    m.face(o2[::-1], "metal", 0x6b7073)
    m.face([(-6.0, 1.45, Z), (-8.0, 1.45, 0), (-8.0, 2.35, 0), (-6.0, 2.35, Z)][::-1], "metal", STEEL, both=True)
    for s in (-1, 1):
        y = 1.9 + s * 0.45
        strip(m, (-6.1, y, Z + 0.95), (-8.0, y, 0.95), 0.07, "metal", 0xc9a23a)
        strip(m, (-8.0, y, 0), (-8.0, y, 0.95), 0.07, "metal", 0xc9a23a)
    m.tube((5.6, 5.2, 0), (5.6, 5.2, 4.2), 0.06, "metal", 0xd8d8d2, sides=3, caps=False)
    for x, r, c in ((0, 0.27, 0xd9622a), (0.84, 0.2, 0xe8e4da)):
        m.tube((5.6 + x, 5.2, 4.1 - x * 0.12), (6.44 + x, 5.2, 4.0 - x * 0.12), r, "matte", c, sides=5, r2=r - 0.06, caps=False)
    m.occlude(reach=1.1, strength=0.35)
    grime(m, foot=0, blot=0.22, size=2.4)
    for i in range(8):
        t = (i + 0.5) / 8 * math.tau
        m.lathe([(0.17, Z + 0.01), (0, Z + 0.17)], "lamp", 0x9cf0a0, at=((R - 0.7) * math.cos(t), (R - 0.7) * math.sin(t), 0), sides=3)
    return m


far = Kit()
o, b = octa(R, Z), octa(R, Z - 0.35)
far.face(o, "matte", 0x55695d)
far.lathe([(R - 1.5, 0), (R - 1.2, Z - 0.3)], "metal", 0x4a4f54, sides=3)
for i in range(8):
    j = (i + 1) % 8
    far.face([b[i], b[j], o[j], o[i]], "metal", 0xc9ccca)
    disc(far, octa(R - 0.7, Z + 0.05)[i], 0.24, "lamp", 0x9cf0a0, 3)
flat(far, (5.6, 5.2, 0), (5.6, 5.2, 4.2), 0.12, (0, -1, 0), "metal", 0xd8d8d2)
far.tube((5.6, 5.2, 4.1), (7.2, 5.2, 3.95), 0.24, "matte", 0xdd8a5a, sides=3, r2=0.14, caps=False)
far.face([(-6.0, 1.45, Z), (-8.0, 1.45, 0), (-8.0, 2.35, 0), (-6.0, 2.35, Z)][::-1], "metal", STEEL)
marks(far, Z + 0.04, 7)
save("buildings", "centre_helipad", close=build(True), near=middle(), far=far)
