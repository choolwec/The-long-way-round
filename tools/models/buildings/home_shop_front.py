"""Shop window and door for one front: 4.1 m along y, 2.45 m high. A tiled foot, bars between the panes, a door that stands ajar
with a mat, goods on a shelf, and a rolled-up shutter over it. The panes themselves are left to the wall behind, so that they light up at night."""
from home_parts import *

L, H = 4.1, 2.5


def near():
    m = Kit()
    h = L / 2
    alu = 0xc4c8c8
    d0, d1 = 0.35, 1.5
    for y in (-h, -0.03, d0 - 0.06, d1, h - 0.07):
        plate(m, 0.08, y, y + 0.08, 0, H - 0.2, "metal", alu)
    plate(m, 0.075, -h, h, 2.04, 2.12, "metal", alu)
    for a, c in ((-h, d0 - 0.05), (d1 + 0.07, h)):
        plate(m, 0.1, a, c, -0.3, 0.44, "matte", 0x7f9088)
        plate(m, 0.105, a, c, 0.12, 0.32, "matte", 0xb8c0ae)
    m.face([(0.02, d0, 0), (0.02, d1, 0), (0.02, d1, 2.04), (0.02, d0, 2.04)], "matte", 0x35302b)
    # The open door, its frame drawn as a paler sheet behind the glass.
    e = Vector((0.07 + 1.09 * math.sin(0.95), d0 + 0.03 + 1.09 * math.cos(0.95), 0))
    o = Vector((0.07, d0 + 0.03, 0))
    for a, b, z0, z1, k, mat, c in ((0, 1, 0.03, 2.02, 0, "metal", alu), (0.09, 0.91, 0.24, 1.92, 0.006, "glass", 0x2c3a40)):
        p, q = o.lerp(e, a), o.lerp(e, b)
        for s in (1, -1):
            n = Vector((e.y - o.y, o.x - e.x, 0)).normalized() * k * s
            f = [p + n + Vector((0, 0, z0)), q + n + Vector((0, 0, z0)), q + n + Vector((0, 0, z1)), p + n + Vector((0, 0, z1))]
            m.face(f if s > 0 else f[::-1], mat, c)
    cols = (0xd0452f, 0xe8b83a, 0x3f8a5a, 0x3a6fa8, 0xe8e0cc, 0xd87a3a, 0x8a4a8a)
    for j, z in enumerate((0.5, 0.98, 1.46)):
        for i in range(4):
            y0 = -h + 0.15 + i * 0.45
            plate(m, 0.03, y0, y0 + 0.38, z, z + 0.16 + 0.05 * ((i * 2 + j) % 4), "matte", cols[(i * 3 + j * 2) % 7])
    plate(m, 0.02, 1.66, 1.96, 0.75, 1.2, "matte", 0xe8c25a)
    slab(m, (0, -h - 0.05, H - 0.22), (0.3, h + 0.05, H + 0.1), "body", 0xd6d6d6, "b")
    m.occlude(0.35, 0.5)
    return weather(m, 0.4, 0.4, 0.05)


def front(lod):
    m = Kit()
    h = L / 2
    b = 0.012 if lod == 0 else 0
    alu = 0xc4c8c8
    # Door in the right half, window in the left.
    d0, d1 = 0.35, 1.5
    for y in (-h, -0.03, d0 - 0.05, d1, h - 0.07):
        bar(m, (0, y, 0.0), (0.09, y + 0.07, H - 0.2), "metal", alu, b * 0.6, "bu")
    bar(m, (0, -h, 2.05), (0.08, h, 2.11), "metal", alu, b * 0.6, "blr")
    # Tiled foot below the panes.
    for a, c in ((-h, d0 - 0.05), (d1 + 0.07, h)):
        slab(m, (0, a, -0.3), (0.1, c, 0.42), "matte", 0x8a8f86, "bu")
        bar(m, (0, a, 0.42), (0.17, c, 0.47), "concrete", 0xc9c0ae, b, "b")
        if lod == 0:
            n = round((c - a) / 0.2)
            for i in range(n):
                for j in range(2):
                    q = 0.008
                    y0, y1, z0, z1 = a + (c - a) * i / n + q, a + (c - a) * (i + 1) / n - q, 0.02 + j * 0.2 + q, 0.22 + j * 0.2 - q
                    m.face([(0.104, y0, z0), (0.104, y1, z0), (0.104, y1, z1), (0.104, y0, z1)], "matte", 0x4f8078 if (i + j) % 2 else 0xd8d2c0)
        else:
            m.face([(0.105, a, 0.12), (0.105, c, 0.12), (0.105, c, 0.32), (0.105, a, 0.32)], "matte", 0x7f9c92)
    # The door, open outwards.
    k = Kit()
    w = d1 - d0 - 0.06
    for y in (0, w - 0.08):
        k.box((0, y + 0.04, 1.03), (0.045, 0.08, 1.98), "metal", alu, bevel=b * 0.6, steps=1)
    for z, t in ((0.12, 0.2), (1.98, 0.08), (0.98, 0.05)):
        k.box((0, w / 2, z), (0.04, w - 0.1, t), "metal", alu)
    k.box((0, w / 2, 1.1), (0.012, w - 0.12, 1.8), "glass", 0x2c3a40)
    if lod == 0:
        k.tube((0.05, w - 0.12, 0.8), (0.05, w - 0.12, 1.25), 0.015, "metal", STEEL, sides=8)
        k.box((0.02, w * 0.45, 1.45), (0.01, 0.34, 0.24), "matte", 0xf0e4c0)
        k.box((0.027, w * 0.45, 1.45), (0.004, 0.28, 0.16), "matte", 0x3f8a5a)
    m.join(k, at=(0.07, d0 + 0.03, 0), turn=(0, 0, -0.95))
    # Dark doorway behind it.
    m.face([(0.02, d0, 0), (0.02, d1, 0), (0.02, d1, 2.04), (0.02, d0, 2.04)], "matte", 0x35302b)
    slab(m, (0, d0, -0.3), (0.55, d1, 0.02), "matte", 0x5a5148, "bu")
    # Goods on two shelves behind the pane: tins, packets and bottles.
    r = random.Random(9)
    cols = (0xd0452f, 0xe8b83a, 0x3f8a5a, 0x3a6fa8, 0xe8e0cc, 0xd87a3a, 0x8a4a8a)
    if lod == 0:
        for z in (0.5, 0.98, 1.46):
            slab(m, (0.0, -h + 0.1, z - 0.03), (0.05, -0.05, z), "matte", 0xb99a70, "b")
            y = -h + 0.16
            while y < -0.2:
                wd, ht = r.uniform(0.07, 0.16), r.uniform(0.14, 0.34)
                if r.random() < 0.82:
                    slab(m, (0.0, y, z), (0.045, y + wd, z + ht), "matte", cols[r.randrange(7)], "bu")
                y += wd + r.uniform(0.01, 0.06)
    else:
        for z in (0.5, 0.98, 1.46):
            for i in range(4):
                y0 = -h + 0.15 + i * 0.45
                m.face([(0.03, y0, z), (0.03, y0 + 0.38, z), (0.03, y0 + 0.38, z + 0.26), (0.03, y0, z + 0.26)], "matte", cols[(i * 3 + int(z * 10)) % 7])
    # A poster on the other pane, and the shutter rolled up.
    m.face([(0.02, 1.66, 0.75), (0.02, 1.96, 0.75), (0.02, 1.96, 1.2), (0.02, 1.66, 1.2)], "matte", 0xe8c25a)
    m.face([(0.025, 1.7, 0.86), (0.025, 1.92, 0.86), (0.025, 1.92, 1.02), (0.025, 1.7, 1.02)], "matte", 0xc0432f)
    bar(m, (0, -h - 0.05, H - 0.22), (0.3, h + 0.05, H + 0.1), "body", 0xd6d6d6, 0.04 if lod == 0 else 0, "b")
    m.occlude(0.5, 0.6)
    return weather(m, 0.4, 0.4, 0.05)


far = Kit()
h = L / 2
slab(far, (0, -h, 0), (0.12, 0.3, 0.45), "matte", 0x8d9c92, "bulr")
slab(far, (0, 1.55, 0), (0.12, h, 0.45), "matte", 0x8d9c92, "bulr")
far.face([(0.05, 0.35, 0), (0.05, 1.5, 0), (0.05, 1.5, 2.05), (0.05, 0.35, 2.05)], "matte", 0x3a352f)
far.face([(0.05, -h + 0.1, 0.5), (0.05, -0.1, 0.5), (0.05, -0.1, 1.2), (0.05, -h + 0.1, 1.2)], "matte", 0xa08858)
slab(far, (0, -h - 0.05, H - 0.22), (0.3, h + 0.05, H + 0.1), "body", 0xc8c8c8, "b")
far.face([(0.07, 0.4, 0.05), (0.85, 0.95, 0.05), (0.85, 0.95, 2.0), (0.07, 0.4, 2.0)], "glass", 0x4a565a, both=True)
save("buildings", "home_shop_front", close=front(0), near=near(), far=far)
