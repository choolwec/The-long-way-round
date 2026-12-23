"""The end of a gable roof: plaster in the colour of the house, white boards along the slopes and a louvred vent.
Faces +x and spans 10.6 m of y, 2.6 m high, to be stretched. It covers the end of the roof, at x = 0."""
from home_parts import *

HY, HZ = 5.3, 2.6


def end(lod):
    m = Kit()
    m.face([(0.02, -HY, 0), (0.02, HY, 0), (0.02, 0, HZ)], "body", 0xf4f4f4)
    # Boards along both slopes, with a cut end at the eaves.
    t, w = 0.09, 0.24
    for s in (1, -1):
        a, b = Vector((0, s * (HY + 0.03), 0.02)), Vector((0, 0, HZ + 0.06))
        k = Vector((0, 0, -w))
        o = Vector((t, 0, 0))
        for q in ([a + k + o, a + o, b + o, b + k + o], [a, b, b + o, a + o], [a + k, a + k + o, b + k + o, b + k]):
            m.face(q[::-1] if s > 0 else q, "matte", WHITE)
        m.face([a, a + o, a + o + k, a + k][:: 1 if s < 0 else -1], "matte", WHITE)
    if lod == 0:
        m.box((0.05, 0, HZ - 0.2), (0.14, 0.14, 0.5), "matte", 0xdcd4c2, bevel=0.02, steps=1)
        for i in range(7):
            m.box((0.05, 0, HZ * 0.42 + i * 0.07), (0.05, 0.62, 0.05), "matte", 0x7a6c58, turn=(0, 0.6, 0))
        for s in (1, -1):
            m.box((0.05, s * 0.34, HZ * 0.42 + 0.21), (0.08, 0.06, 0.6), "matte", WHITE)
            m.box((0.05, 0, HZ * 0.42 + 0.21 + s * 0.28), (0.1, 0.74, 0.06), "matte", WHITE)
    elif lod == 1:
        z = HZ * 0.42 - 0.07
        slab(m, (0, -0.37, z), (0.07, 0.37, z + 0.58), "matte", WHITE, "bu")
        for i in range(3):
            m.face([(0.075, -0.3, z + 0.08 + i * 0.15), (0.075, 0.3, z + 0.08 + i * 0.15), (0.075, 0.3, z + 0.18 + i * 0.15), (0.075, -0.3, z + 0.18 + i * 0.15)], "matte", 0x7a6c58)
    # Streaks of dirt below the boards.
    return m


def near():
    m = flat()
    z = HZ * 0.42 - 0.07
    plate(m, 0.05, -0.37, 0.37, z, z + 0.58, "matte", WHITE)
    for i in range(2):
        plate(m, 0.08, -0.3, 0.3, z + 0.1 + i * 0.22, z + 0.24 + i * 0.22, "matte", 0x7a6c58)
    return m


def flat():
    m = Kit()
    m.face([(0.02, -HY, 0), (0.02, HY, 0), (0.02, 0, HZ)], "body", 0xf0f0f0)
    for s in (1, -1):
        q = [(0.09, s * HY, -0.2), (0.09, s * HY, 0.03), (0.09, 0, HZ + 0.06), (0.09, 0, HZ - 0.2)]
        m.face(q[::-1] if s > 0 else q, "matte", WHITE)
    return m


save("buildings", "home_gable_end", close=end(0).occlude(0.5, 0.6, ground=False), near=near(), far=flat())
