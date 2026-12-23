"""A two-wheeled handcart such as market porters push, standing on its prop with a load of sacks. Its boards have the colour the game
gives them, faded and scuffed. The handles point along +x. A prop."""
from people import *

WOOD, STEEL, TYRE, SACK, GREENS = 0x8f6f4a, 0x7d8286, 0x232325, 0xe2dac4, 0x6f8f45
BED = 0.60


def cart(full):
    m = Kit()
    b = lambda r: r if full else 0
    scuffed = lambda p, n: mix(shade(0xffffff, 0.86 + 0.2 * grain((p.x * 0.4, p.y, p.z), 0.05)), 0x9a7a58, 0.6 * max(0, grain((p.x * 0.7, p.y, p.z * 1.5), 0.09, 6) - 0.55) / 0.2)
    # Floor boards, long beams that run on as handles, and cross pieces.
    n = 7 if full else 1
    for i in range(n):
        w = 0.92 / n
        m.box((-0.12, -0.46 + w * (i + 0.5), BED), (1.62, w - (0.012 if full else 0), 0.026), "matte", shade(WOOD, 0.85 + 0.3 * ((i * 5) % 7) / 7))
    for s in (1, -1):
        m.box((0.10, s * 0.36, BED - 0.05), (2.10, 0.050, 0.075), "matte", shade(WOOD, 0.8), bevel=b(0.008), steps=1)
        m.tube((1.12, s * 0.36, BED - 0.045), (1.32, s * 0.36, BED - 0.045), 0.022, "matte", 0x5e452c, sides=8 if full else 4)
        # Side boards on short posts.
        was = len(m.bm.faces)
        if full:
            for z in (0.075, 0.185):
                m.box((-0.12, s * 0.472, BED + z), (1.62, 0.022, 0.090), "body", 0xffffff, bevel=0.004, steps=1)
            for x in (-0.86, -0.36, 0.14, 0.62):
                m.box((x, s * 0.450, BED + 0.10), (0.040, 0.026, 0.27), "matte", shade(WOOD, 0.7))
        else:
            m.box((-0.12, s * 0.472, BED + 0.130), (1.62, 0.024, 0.200), "body", 0xf4f4f4)
        tint_body(m, was, scuffed)
    was = len(m.bm.faces)
    m.box((-0.925, 0, BED + 0.130), (0.024, 0.92, 0.200), "body", 0xffffff, bevel=b(0.004), steps=1)
    tint_body(m, was, scuffed)
    if full:
        for x in (-0.80, -0.12, 0.55):
            m.box((x, 0, BED - 0.05), (0.06, 0.70, 0.06), "matte", shade(WOOD, 0.65))
    m.tube((1.23, -0.36, BED - 0.045), (1.23, 0.36, BED - 0.045), 0.017, "metal", STEEL, sides=6 if full else 3)
    # Axle, car wheels and the prop at the handles.
    k = 20 if full else 9
    m.tube((-0.16, -0.60, 0.32), (-0.16, 0.60, 0.32), 0.022, "metal", STEEL, sides=6 if full else 3)
    for s in (1, -1):
        prof = [(0.0, 0.035), (0.08, 0.045), (0.175, 0.030), (0.195, 0.062), (0.285, 0.072), (0.318, 0.045), (0.318, -0.045), (0.285, -0.072), (0.195, -0.062), (0.0, -0.05)] if full else [(0.0, 0.03), (0.176, 0.042), (0.184, 0.045), (0.318, 0.060), (0.318, -0.060), (0.0, -0.05)]
        was = len(m.bm.faces)
        m.lathe(prof[::-1], "matte", TYRE, at=(-0.16, s * 0.575, 0.32), turn=(-s * math.pi / 2, 0, 0), sides=k)
        c = Vector((-0.16, 0, 0.32))
        tint(m, was, lambda p, nn: 0xb9b4a8 if Vector((p.x, 0, p.z)) - c == Vector() or (Vector((p.x, 0, p.z)) - c).length < 0.18 else mix(TYRE, 0x8a7458, 0.35 * grain(p, 0.08)))
        m.tube((-0.16, s * 0.36, BED - 0.08), (-0.16, s * 0.36, 0.32), 0.028, "metal", STEEL, sides=6 if full else 3, caps=False)
        m.tube((0.66, s * 0.36, BED - 0.06), (0.74, s * 0.33, 0.0), 0.020, "metal", STEEL, sides=6 if full else 3)
    # The load: sacks tied at the neck, a tray of greens and a jerrycan.
    for i, (x, y, z, t, l) in enumerate([(-0.56, 0.20, 0.115, 0.08, 0.34), (-0.54, -0.21, 0.115, -0.10, 0.33), (0.10, -0.19, 0.115, 0.05, 0.33), (-0.36, 0.02, 0.300, 0.18, 0.34)]):
        s = join(0.05, slab((0, 0, 0), (l, 0.185, 0.115), 0.105), cone((l - 0.04, 0, 0), (l + 0.050, 0, 0.012), 0.075, 0.030), ball((l + 0.075, 0, 0.015), (0.030, 0.055, 0.045)))
        if full:
            s = rumple(s, 0.075, 0.013, i * 2)
        s = placed(s, (x, y, BED + z), (0, 0, t))
        skin(m, s, (x - 0.50, y - 0.34, BED + z - 0.16), (x + 0.52, y + 0.34, BED + z + 0.16), 0.014 if full else 0.026, 330 if full else 62, "matte", lambda p, nn: mix(shade(SACK, 0.80 + 0.28 * grain(p, 0.07)), 0x4f7a4a, 0.75 if full and abs(((p - Vector((x, y, 0))) @ Euler((0, 0, t)).to_matrix()).x + 0.08) < 0.030 else 0))
    m.box((0.30, 0.22, BED + 0.095), (0.62, 0.40, 0.15), "matte", 0xb08d5c, top=(1.06, 1.06), bevel=b(0.008), steps=1)
    import random
    r = random.Random(3)
    for i in range(14 if full else 5):
        c = (0.06 + 0.12 * (i % 5) + r.uniform(-0.02, 0.02), 0.10 + 0.12 * (i // 5) + r.uniform(-0.02, 0.02), BED + 0.185) if full else (0.10 + 0.20 * (i % 3), 0.13 + 0.18 * (i // 3), BED + 0.17)
        egg(m, c, 0.072 if full else 0.105, "matte", shade(GREENS, 0.8 + 0.4 * r.random()), turn=(r.random(), r.random(), 0), sides=8 if full else 5, rings=5 if full else 3)
    if full:
        m.box((0.545, -0.20, BED + 0.175), (0.17, 0.26, 0.32), "matte", 0xe0b02c, bevel=0.035, steps=2)
        m.tube((0.545, -0.27, BED + 0.33), (0.545, -0.27, BED + 0.375), 0.022, "matte", 0x2b2b2d, sides=8)
        m.sweep([(0.545, -0.21, BED + 0.33), (0.545, -0.19, BED + 0.372), (0.545, -0.11, BED + 0.372), (0.545, -0.09, BED + 0.33)], 0.012, "matte", 0xe0b02c, sides=5)
        # A rope over the load.
        m.sweep([(-0.10, -0.485, BED + 0.10), (-0.18, -0.40, BED + 0.235), (-0.24, -0.16, BED + 0.405), (-0.26, 0.03, BED + 0.430), (-0.26, 0.20, BED + 0.405), (-0.22, 0.40, BED + 0.235), (-0.16, 0.485, BED + 0.10)], 0.008, "matte", 0x4a7f9a, sides=4)
    else:
        m.box((0.545, -0.20, BED + 0.175), (0.17, 0.26, 0.32), "matte", 0xe0b02c)
    return m


def tint_body(m, was, fn):
    m.bm.faces.ensure_lookup_table()
    for f in list(m.bm.faces)[was:]:
        if MATS[f.material_index] == "body":
            for l in f.loops:
                l[m.col] = (*rgb(fn(l.vert.co, None)), 1.0)


far = Kit()
far.box((-0.12, 0, BED + 0.10), (1.64, 0.96, 0.26), "body", 0xe0dcd6)
far.box((-0.40, 0, BED + 0.28), (0.95, 0.75, 0.24), "matte", shade(SACK, 0.9), top=(0.7, 0.7))
far.box((0.35, 0.1, BED + 0.24), (0.60, 0.55, 0.12), "matte", GREENS)
for s in (1, -1):
    far.box((0.98, s * 0.36, BED - 0.045), (0.70, 0.05, 0.06), "matte", WOOD)
    far.lathe([(0.318, -0.06), (0.318, 0.06), (0.0, 0.05)] if s < 0 else [(0.0, -0.05), (0.318, -0.06), (0.318, 0.06)], "matte", TYRE, at=(-0.16, s * 0.575, 0.32), turn=(math.pi / 2, 0, 0), sides=6)
save("life", "life_handcart", close=cart(True).occlude(0.45, reach=0.35), near=cart(False).occlude(0.42, reach=0.35), far=far, smooth=45)
