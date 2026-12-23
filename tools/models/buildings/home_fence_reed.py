"""One bay of a reed fence round a small yard: bundles of reeds, not all of one length, tied to rails and posts.
4 m along y and about 1.45 m high, to be repeated and stretched a little."""
from home_parts import *

L, H = 4.0, 1.42
REED = (0x9c824e, 0x8f7644, 0xaa9058, 0x846c3e, 0xa0884f)


def reeds():
    m = Kit()
    r = random.Random(5)
    n = 88
    y = -L / 2
    for i in range(n):
        w = L / n * r.uniform(0.75, 1.25)
        x, top, lean = 0.03 * (i % 2) - 0.015, H + 0.09 * n3((0, y, 0), 1.4) + r.uniform(-0.1, 0.09), r.uniform(-0.02, 0.02)
        c = shade(REED[r.randrange(5)], r.uniform(0.85, 1.12))
        for s in (1, -1):
            q = [(x + 0.012 * s, y - 0.004, -0.3), (x + 0.012 * s, y + w + 0.008, -0.3), (x + 0.012 * s, y + w + 0.006 + lean, top - 0.03), (x + 0.012 * s, y + lean, top)]
            m.face(q if s > 0 else q[::-1], "matte", c)
        y += L / n
    # Split poles that hold the reeds, with ties, and the posts.
    for z in (0.42, 1.08):
        for s in (1, -1):
            m.sweep([(0.045 * s, -L / 2, z), (0.05 * s, -0.7, z + 0.03), (0.045 * s, 0.8, z - 0.02), (0.045 * s, L / 2, z)], 0.02, "matte", 0x7d6444, sides=5)
        for i in range(9):
            m.box((0, -L / 2 + 0.22 + i * 0.445, z), (0.15, 0.022, 0.05), "matte", 0x4f4030)
    for q in (-L / 2, -0.05):
        m.sweep([(0.06, q, -0.4), (0.07, q + 0.02, 0.7), (0.06, q, H + 0.12)], [0.045, 0.042, 0.036], "bark", 0x7a5f44, sides=7)
    return weather(m.occlude(0.35, 0.4), 0.5, 0.5, 0.08)


def plain(tops, post):
    """The outline: a sheet that is not level on top, and one post."""
    m = Kit()
    n = len(tops) - 1
    for i in range(n):
        a, b = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
        m.face([(0.02, a, -0.3), (0.02, b, -0.3), (0.02, b, tops[i + 1]), (0.02, a, tops[i])], "matte", shade(REED[i], 0.95), both=True)
    if post:
        strip(m, (0.05, -L / 2 - 0.04, -0.3), (0.05, -L / 2 - 0.04, H + 0.12), (0, 0.09, 0), "matte", 0x7a5f44)
    return weather(m, 0.5, 0.5, 0.05)


save("buildings", "home_fence_reed", close=reeds(), near=plain((H, H + 0.09, H + 0.02), True), far=plain((H + 0.03, H + 0.03), False))
