"""The end of a gable roof: plaster in the colour of the house, white boards along the slopes and a louvred vent.
Faces +x and spans 10.6 m of y, 2.6 m high, to be stretched. It covers the end of the roof, at x = 0."""
from home_parts import *

HY, HZ = 5.3, 2.6


def end():
    m = Kit()
    m.face([(0.02, -HY, 0), (0.02, HY, 0), (0.02, 0, HZ)], "body", 0xf4f4f4)
    # Boards along both slopes, with a cut end at the eaves.
    t, w = 0.09, 0.24
    for s in (1, -1):
        a, b = Vector((0, s * (HY + 0.03), 0.02)), Vector((0, 0, HZ + 0.06))
        k = Vector((0, 0, -w))
        o = Vector((t, 0, 0))
        for q in ([a + k + o, a + o, b + o, b + k + o], [a, b, b + o, a + o], [a + k, a + k + o, b + k + o, b + k]):
            m.face(q if s > 0 else q[::-1], "matte", WHITE)
        m.face([a, a + o, a + o + k, a + k][:: 1 if s > 0 else -1], "matte", WHITE)
    m.box((0.05, 0, HZ - 0.2), (0.14, 0.14, 0.5), "matte", 0xdcd4c2, bevel=0.02, steps=1)
    for i in range(7):
        m.box((0.05, 0, HZ * 0.42 + i * 0.07), (0.05, 0.62, 0.05), "matte", 0x7a6c58, turn=(0, 0.6, 0))
    for s in (1, -1):
        m.box((0.05, s * 0.34, HZ * 0.42 + 0.21), (0.08, 0.06, 0.6), "matte", WHITE)
        m.box((0.05, 0, HZ * 0.42 + 0.21 + s * 0.28), (0.1, 0.74, 0.06), "matte", WHITE)
    # Streaks of dirt below the boards.
    return m


def flat():
    m = Kit()
    m.face([(0.02, -HY, 0), (0.02, HY, 0), (0.02, 0, HZ)], "body", 0xf0f0f0)
    for s in (1, -1):
        q = [(0.09, s * HY, -0.2), (0.09, s * HY, 0.03), (0.09, 0, HZ + 0.06), (0.09, 0, HZ - 0.2)]
        m.face(q if s > 0 else q[::-1], "matte", WHITE)
    return m


# The plaster has only three corners, all of them under the boards: it keeps its own colour.
close = end().occlude(0.5, 0.6, ground=False).paint(lambda p, n, c, k: 0xf2f2f2 if k == "body" else c)
near = plate(flat(), 0.05, -0.34, 0.34, HZ * 0.42 - 0.04, HZ * 0.42 + 0.46, "matte", 0xa0937e)
save("buildings", "home_gable_end", close=close, near=near, far=flat())
