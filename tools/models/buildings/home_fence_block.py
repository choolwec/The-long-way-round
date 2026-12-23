"""One bay of a low wall of bare concrete blocks, still being built: the top steps down where blocks are missing.
4 m along y and about 1.2 m high, to be repeated and stretched a little.
The blocks take the colour the game gives them."""
from home_parts import *

L, T = 4.0, 0.14
ROWS = 7
BW, BH = 0.4, 0.2
# Blocks in each row that are laid, from one end.
LAID = (10, 10, 10, 10, 10, 10, 4)


def blocks():
    m = Kit()
    r = random.Random(4)
    for j in range(ROWS):
        z = -0.2 + BH * j
        for i in range(LAID[j] + (j % 2)):
            y0 = -L / 2 + BW * (i - 0.5 * (j % 2))
            y1 = min(L / 2, y0 + BW)
            y0 = max(-L / 2, y0)
            if y1 - y0 < 0.05:
                continue
            c = shade(0xeeeeee, r.uniform(0.84, 1.06))
            m.box((r.uniform(-0.004, 0.004), (y0 + y1) / 2, z + BH / 2), (T, y1 - y0 - 0.014, BH - 0.014), "body", c)
    # Mortar between the blocks, a little behind their faces.
    top = -0.2 + BH * (ROWS - 1)
    slab(m, (-T / 2 + 0.012, -L / 2, -0.4), (T / 2 - 0.012, L / 2, top - 0.02), "body", 0xc8c8c8, "ulr")
    slab(m, (-T / 2 + 0.012, -L / 2, top - 0.02), (T / 2 - 0.012, -L / 2 + BW * 4 - 0.01, top + BH - 0.02), "body", 0xc8c8c8, "u")
    # Two openings with a cross, and a few blocks waiting on top.
    for y in (0.6, 1.4):
        for s in (1, -1):
            plate(m, s * (T / 2 + 0.006), y - 0.18, y + 0.18, 0.61, 0.79, "matte", 0x4d463c, both=True)
            for a in (0.46, -0.46):
                m.box((s * (T / 2 + 0.008), y, 0.7), (0.012, 0.36, 0.03), "body", 0xffffff, turn=(a, 0, 0))
    m.box((0.01, 1.1, top + 0.1), (0.14, 0.38, 0.19), "body", 0xf0f0f0, turn=(0, 0, 0.2), bevel=0.008, steps=1)
    return weather(m.occlude(0.45, 0.4), 0.6, 0.55, 0.1)


def plain(near):
    m = Kit()
    top = -0.2 + BH * (ROWS - 1)
    slab(m, (-T / 2, -L / 2, -0.4), (T / 2, L / 2, top + (0 if near else 0.07)), "body", 0xe4e4e4, "ulr")
    if near:
        slab(m, (-T / 2, -L / 2, top), (T / 2, -L / 2 + 1.6, top + BH), "body", 0xeeeeee, "ul")
    return weather(m.occlude(0.3, 0.4), 0.6, 0.55, 0.05)


save("buildings", "home_fence_block", close=blocks(), near=plain(True), far=plain(False))
