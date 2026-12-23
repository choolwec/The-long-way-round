"""landmark_offices: the civic centre. Four floors of pale stone, a portico of eight columns, and a ribbed copper dome on a ring of pillars.
Made for a plot 34 m deep and 48 m wide."""
from lib import *

STONE, PALE, COPPER, SLATE = 0xcdc0a4, 0xe8dec8, 0x558f7e, 0x7c7870


def column(m, x, y, z0, z1, r, flutes=True, n=None):
    """A round column with base and capital, a little slimmer at the top."""
    n = n or (5, 8, 16)[m.lod]
    if m.lod == FAR:
        m.rod((x, y, z0), (x, y, z1), r, "concrete", PALE, sides=5)
        return
    h = z1 - z0
    m.blk(x - r * 1.45, y - r * 1.45, z0, x + r * 1.45, y + r * 1.45, z0 + r * 0.55, "concrete", PALE, "tfblr")
    prof = [(r * 1.3, r * 0.55), (r * 1.3, r * 0.85), (r * 1.02, r * 1.1), (r, h * 0.35), (r * 0.86, h - r * 1.5), (r * 1.0, h - r * 1.3), (r * 1.3, h - r * 0.6)]
    m.lathe(prof if m.lod == CLOSE else [(r * 1.3, r * 0.55), (r * 1.02, r * 1.1), (r * 0.87, h - r * 1.5), (r * 1.3, h - r * 0.6)], "concrete", PALE, at=(x, y, z0), sides=n)
    m.blk(x - r * 1.5, y - r * 1.5, z1 - r * 0.62, x + r * 1.5, y + r * 1.5, z1, "concrete", PALE, "dfblr")
    if flutes and m.lod == CLOSE:
        for i in range(12):
            a = (i + 0.5) / 12 * math.tau
            m.bar((x + r * 1.0 * math.cos(a), y + r * 1.0 * math.sin(a), z0 + r * 1.4), (x + r * 0.86 * math.cos(a), y + r * 0.86 * math.sin(a), z1 - r * 1.8), r * 0.14, r * 0.06, "concrete", shade(PALE, 1.04))


def balustrade(m, a, b, z, h=0.95):
    """Little pillars between two rails."""
    a, b = Vector((*a, z)), Vector((*b, z))
    if m.lod == FAR:
        m.bar(a + Vector((0, 0, h / 2)), b + Vector((0, 0, h / 2)), 0.25, h, "concrete", PALE)
        return
    m.bar(a + Vector((0, 0, 0.09)), b + Vector((0, 0, 0.09)), 0.32, 0.18, "concrete", PALE)
    m.bar(a + Vector((0, 0, h - 0.08)), b + Vector((0, 0, h - 0.08)), 0.34, 0.16, "concrete", PALE)
    long = (b - a).length
    n = max(2, round(long / (0.95 if m.lod == NEAR else 0.5)))
    for i in range(n):
        p = a.lerp(b, (i + 0.5) / n)
        if m.lod == CLOSE:
            m.lathe([(0.1, 0.18), (0.13, 0.4), (0.07, h - 0.16)], "concrete", PALE, at=p, sides=5)
        else:
            m.bar(p + Vector((0, 0, 0.18)), p + Vector((0, 0, h - 0.16)), 0.175, 0.175, "concrete", PALE)
    for i in range(round(long / 5.4) + 1):
        p = a.lerp(b, i / round(long / 5.4)) if long > 3 else a
        m.blk(p.x - 0.28, p.y - 0.28, z, p.x + 0.28, p.y + 0.28, z + h + 0.12, "concrete", PALE, "tfblr")


def build(lod):
    m = M(lod, 81)
    # Two storeys of offices stand on a rough base; the great order runs over the upper two.
    x0, x1, w = -16.4, 3.6, 23.2
    base, top = 4.0, 15.4
    gap = 3.1
    def ops(s, n):
        k = int((n - 1.6) / gap)
        a = (n - k * gap) / 2
        out = []
        for i in range(k):
            c = a + (i + 0.5) * gap
            if s == "f" and abs(c - n / 2) < 8.2:
                continue
            out.append((c - 0.7, c + 0.7, 0.9, 3.0, "arch", PALE, 0.35, 2, 2))
            out.append((c - 0.75, c + 0.75, 5.0, 7.9, "win", PALE, 0.55, 2, 3))
            out.append((c - 0.75, c + 0.75, 9.2, 11.3, "win", PALE, 0.35, 2, 2))
            out.append((c - 0.6, c + 0.6, 12.4, 13.5, "win", PALE, 0.25, 2, 1))
        return out
    m.walls(x0, -w, x1, w, 0, top + 0.2, ops, "concrete", STONE, 0.28)
    # Rusticated base: courses standing proud.
    if lod:
        for f in range(4):
            z = 0.12 + f * 0.95
            for s, (a, b, c, d) in (("f", (x1, 8.6, x1 + 0.1, w + 0.1)), ("f", (x1, -w - 0.1, x1 + 0.1, -8.6))):
                m.blk(a, b, z, c, d, z + 0.12, "concrete", shade(STONE, 0.88), "tdf") if f in (0, 3) else None
    for z, h, o, c in ((base - 0.1, 0.4, 0.22, PALE), (8.5, 0.18, 0.1, PALE), (11.8, 0.22, 0.14, PALE), (top - 1.1, 0.35, 0.3, PALE), (top - 0.75, 0.35, 0.75, PALE), (top - 0.4, 0.4, 0.95, PALE)):
        m.blk(x0 - o, -w - o, z, x1 + o, w + o, z + h, "concrete", c, "tdfblr" if z < 14 else "dfblr")
    # Hidden lamps wash the cornice and the drum: a pale line by day, a warm one at night.
    g = 0.09 if lod else 0.16
    m.blk(x0 - 0.33, -w - 0.33, top - 1.1 - g, x1 + 0.33, w + 0.33, top - 1.1, "lamp", 0x9a8c6c, "fblr")
    # Teeth under the cornice.
    if lod:
        n = 74 if lod == CLOSE else 36
        for i in range(n):
            y = lerp(-w - 0.2, w + 0.2, (i + 0.5) / n)
            for x, s in ((x1 + 0.3, 1), (x0 - 0.3, -1)):
                m.blk(min(x, x + s * 0.35), y - 0.16, top - 1.0, max(x, x + s * 0.35), y + 0.16, top - 0.75, "concrete", PALE, "fblr" if lod == CLOSE else ("fl" if s > 0 else "br"))
    # Pilasters between the windows.
    k = int((2 * w - 1.6) / gap)
    a = (2 * w - k * gap) / 2
    for i in range(k + 1):
        y = -w + a + i * gap
        for x, s in ((x1, 1), (x0, -1)):
            if s > 0 and abs(y) < 8.8 or lod == FAR and i % 2:
                continue
            m.blk(min(x, x + s * 0.24), y - 0.36, base + 0.3, max(x, x + s * 0.24), y + 0.36, top - 1.1, "concrete", PALE, ("f" if s > 0 else "b") + "lr")
            if lod:
                m.blk(min(x, x + s * 0.34), y - 0.46, top - 1.7, max(x, x + s * 0.34), y + 0.46, top - 1.1, "concrete", PALE, ("f" if s > 0 else "b") + "dlr")
                m.blk(min(x, x + s * 0.34), y - 0.46, base + 0.3, max(x, x + s * 0.34), y + 0.46, base + 0.75, "concrete", PALE, ("f" if s > 0 else "b") + "tlr")
    k = int((x1 - x0 - 1.6) / gap)
    a = (x1 - x0 - k * gap) / 2
    for i in range(k + 1):
        x = x0 + a + i * gap
        for s in (1, -1):
            if lod or i % 2 == 0:
                m.blk(x - 0.36, min(s * w, s * (w + 0.24)), base + 0.3, x + 0.36, max(s * w, s * (w + 0.24)), top - 1.1, "concrete", PALE, "fb" + ("l" if s > 0 else "r"))
    # Roof: a walk behind a balustrade, then a low hipped slate roof round the dome.
    m.ground(x0 - 0.6, -w - 0.6, x1 + 0.6, w + 0.6, top + 0.02, "concrete", 0xb0a898, 2.6 if lod == CLOSE else 1.8, 0.04)
    e = 0.45
    for p, q in (((x1 + e, -w - e), (x1 + e, w + e)), ((x0 - e, w + e), (x0 - e, -w - e)), ((x1 + e, w + e), (x0 - e, w + e)), ((x0 - e, -w - e), (x1 + e, -w - e))):
        balustrade(m, p, q, top)
    rx0, rx1, rw, rz = x0 + 2.2, x1 - 2.2, w - 2.2, top + 2.6
    A, B, C, D = (rx0, -rw, top), (rx1, -rw, top), (rx1, rw, top), (rx0, rw, top)
    k0, k1 = ((rx0 + rx1) / 2, -rw + 6.5, rz + 0.9), ((rx0 + rx1) / 2, rw - 6.5, rz + 0.9)
    m.slope(B, C, k1, k0, "roof", SLATE, 0.8, 1, 0.1, rib=lod == CLOSE)
    m.slope(D, A, k0, k1, "roof", SLATE, 0.8, 1, 0.1, rib=lod == CLOSE)
    m.slope(A, B, k0, k0, "roof", SLATE, 0.8, 1, 0.1)
    m.slope(C, D, k1, k1, "roof", SLATE, 0.8, 1, 0.1)
    if lod:
        for y in (-17.6, 17.6):
            for x in (-13.6, 0.8):
                m.ac((x, y, top))
        m.tank((-15.0, 20.4, top), 0.7, 1.3); m.tank((-15.0, -20.4, top), 0.7, 1.3)
    # --- the drum and the dome ---
    cx, n = (x0 + x1) / 2, (12, 24, 48)[lod]
    dz = top + 1.0
    m.lathe([(7.6, -1.0), (7.6, 1.5), (7.9, 1.55), (7.9, 1.9), (6.0, 1.9)], "concrete", PALE, at=(cx, 0, dz), sides=n)
    z0, z1 = dz + 1.9, dz + 6.3
    cols = 16 if lod else 10
    m.lathe([(5.7, 1.9), (5.7, 6.3)], "concrete", STONE, at=(cx, 0, dz), sides=n)
    for i in range(cols):
        t = (i + 0.5) / cols * math.tau
        column(m, cx + 6.75 * math.cos(t), 6.75 * math.sin(t), z0, z1, 0.3 if lod else 0.34, False, (4, 6, 14)[lod])
        # Tall windows in the drum, lit from inside.
        t = i / cols * math.tau
        c, s = math.cos(t), math.sin(t)
        r = 5.74
        def F(u, z, d=0.0):
            return (cx + (r + d) * c - u * s, (r + d) * s + u * c, z)
        arch = [F(-0.55, z0 + 0.5), F(0.55, z0 + 0.5)] + [F(0.55 * math.cos(q / 6 * math.pi), z1 - 1.3 + 0.55 * math.sin(q / 6 * math.pi)) for q in range(7)][::1 if lod else 2]
        m.poly(arch, "lamp", 0x74634a)
        if lod:
            m.bar(F(0, z0 + 0.5, 0.03), F(0, z1 - 0.75, 0.03), 0.07, 0.07, "matte", PALE)
            for z in (z0 + 1.4, z0 + 2.3):
                m.bar(F(-0.55, z, 0.03), F(0.55, z, 0.03), 0.07, 0.07, "matte", PALE)
    m.lathe([(5.7, 6.3), (7.25, 6.3), (7.25, 6.75), (7.7, 6.8), (7.7, 7.15), (6.5, 7.15), (6.5, 8.0), (6.35, 8.05)] if lod else [(7.25, 6.3), (7.7, 7.1), (6.45, 7.15), (6.4, 8.0)], "concrete", PALE, at=(cx, 0, dz), sides=n)
    if lod:
        m.lathe([(7.3, 6.75 - g), (7.3, 6.75)], "lamp", 0x9a8c6c, at=(cx, 0, dz), sides=n)
    # Copper sheets between ribs, greener where the rain runs.
    R, zb = 6.35, dz + 8.0
    tall = 7.0
    ribs = 16
    rows = (4, 7, 14)[lod]
    seg = (12, 32, 64)[lod]
    def dome(t, q, out=0.0):
        a = q * math.pi / 2 * 0.93
        rad = (R + out) * math.cos(a) ** 0.92
        return (cx + rad * math.cos(t), rad * math.sin(t), zb + (tall + out) * math.sin(a))
    bm = [[dome(i / seg * math.tau, j / rows) for i in range(seg + 1)] for j in range(rows + 1)]
    def patina(i, j):
        q = j / rows
        c = mix(0x639c89, 0x8fc4ae, 0.35 * m.r.random() + 0.25 * (1 - q))
        if lod == FAR:
            c = shade(c, 0.85)
        return mix(c, 0x7a5a3c, max(0.0, 0.3 * noise.noise(Vector((i * 0.9, j * 0.5, 3.0)))))
    m.sheet(bm, "roof", patina)
    for i in range(ribs):
        t = i / ribs * math.tau
        if lod == FAR and i % 4:
            continue
        pts = [dome(t, j / rows, 0.05) for j in range(rows + 1)]
        if lod < CLOSE:
            # Two slopes, for the ribs are seen only against the sky.
            c, s = 0.15 * math.cos(t), 0.15 * math.sin(t)
            low, high = [dome(t, j / rows, -0.02) for j in range(rows + 1)], [dome(t, j / rows, 0.16) for j in range(rows + 1)]
            m.strip([(x - s, y + c, z) for x, y, z in low][::-1], high[::-1], "roof", shade(COPPER, 0.8))
            m.strip([(x + s, y - c, z) for x, y, z in low], high, "roof", shade(COPPER, 0.8))
            continue
        for p, q in zip(pts, pts[1:]):
            m.bar(p, q, 0.26, 0.2, "roof", shade(COPPER, 0.8), up=(math.cos(t), math.sin(t), 0.2))
    if lod:
        # Round windows low in the dome.
        for i in range(8):
            t = (i + 0.5) / 8 * math.tau
            p0 = Vector(dome(t, 0.24, 0.02))
            c, s = math.cos(t), math.sin(t)
            for rad, d, mat, col in ((0.62, 0.22, "concrete", PALE), (0.42, 0.27, "lamp", 0x74634a)):
                m.poly([p0 + Vector((c * d, s * d, 0)) + Vector((-s * rad * math.cos(q / 10 * math.tau), c * rad * math.cos(q / 10 * math.tau), rad * math.sin(q / 10 * math.tau))) for q in range(10)], mat, col)
    lz = zb + tall * 0.97
    m.lathe([(1.5, 0), (1.55, 0.35), (1.25, 0.4), (1.25, 0.6)], "concrete", PALE, at=(cx, 0, lz), sides=8 if lod < CLOSE else 16)
    for i in range(6):
        t = i / 6 * math.tau
        m.rod((cx + 0.95 * math.cos(t), 0.95 * math.sin(t), lz + 0.5), (cx + 0.95 * math.cos(t), 0.95 * math.sin(t), lz + 2.2), 0.13, "concrete", PALE)
    m.rod((cx, 0, lz + 0.5), (cx, 0, lz + 2.2), 0.55, "lamp", 0x9a8458, sides=6)
    m.lathe([(1.25, 2.2), (1.3, 2.45), (1.05, 2.5), (0.85, 3.1), (0.3, 3.6), (0.12, 3.8), (0.25, 4.05), (0.1, 4.3), (0.05, 5.6), (0, 5.6)], "metal", 0xc09a48, at=(cx, 0, lz), sides=8 if lod < CLOSE else 16)
    # --- the portico ---
    pw, px0, px1 = 8.4, x1, 9.4
    fz = 1.8
    m.blk(px0, -pw, 0, px1, pw, fz, "concrete", shade(STONE, 0.95), "lr")
    m.ground(px0, -pw, px1, pw, fz, "paving", 0xd2c6ac, 2.2, 0.03)
    # Steps across the whole front.
    st = 10 if lod else 4
    for i in range(st):
        x = px1 + i * 0.42 * 10 / st
        m.blk(px0, -pw + 0.9, 0, x + 0.42 * 10 / st, pw - 0.9, fz * (1 - (i + 1) / (st + 1)) , "concrete", m.jit(0xd6cbb2, 0.02), "tf")
    m.blk(px1, -pw + 0.9, 0, px1 + 0.01, pw - 0.9, fz, "concrete", 0xd6cbb2, "f")
    for s in (1, -1):
        a, b = sorted((s * (pw - 0.9), s * (pw + 0.6)))
        m.blk(px1 - 0.1, a, 0, px1 + 4.4, b, 1.35, "concrete", PALE, "tfblr")
        m.lathe([(0.35, 0), (0.45, 0.2), (0.95, 0.75), (0.85, 0.8), (0, 0.65)], "concrete", 0xb0a488, at=(px1 + 3.5, (a + b) / 2, 1.35), sides=(6, 10, 20)[lod])
        m.leaves((px1 + 3.5, (a + b) / 2, 2.3), 0.75, 0x4a632f)
    ch = 11.4
    for i in range(8):
        y = lerp(-pw + 0.95, pw - 0.95, i / 7)
        column(m, px1 - 0.9, y, fz, ch, 0.52)
        if i in (0, 7):
            column(m, px0 + 1.0, y, fz, ch, 0.5)
    # The wall behind: three tall doors, windows over them.
    d = [(pw + s * 4.2 - 1.1, pw + s * 4.2 + 1.1, fz + 0.05, fz + 4.4, "door", 0x5a3c2a) for s in (-1, 0, 1)] + [(pw + s * 4.2 - 1.0, pw + s * 4.2 + 1.0, 7.5, 10.4, "arch", PALE, 1.0, 2, 3) for s in (-1, 0, 1)]
    m.wall((px0 + 0.02, -pw), (0, 1), 2 * pw, 0, top - 0.6, d, "concrete", PALE, 0.3)
    # Beam, letters, pediment.
    m.blk(px0, -pw - 0.1, ch, px1, pw + 0.1, ch + 1.7, "concrete", PALE, "dflr")
    m.blk(px0, -pw - 0.4, ch + 1.7, px1 + 0.35, pw + 0.4, ch + 2.1, "concrete", PALE, "tdflr")
    m.text("CIVIC CENTRE", (px1 + 0.05, 0, ch + 0.86), 1.05, 0x5a4028, "matte", wide=11.5, deep=0.1)
    if lod:
        for i in range(24 if lod == NEAR else 40):
            y = lerp(-pw, pw, (i + 0.5) / (24 if lod == NEAR else 40))
            m.blk(px1, y - 0.13, ch + 1.42, px1 + 0.28, y + 0.13, ch + 1.7, "concrete", PALE, "dflr")
    rise = 3.0
    z = ch + 2.1
    m.gable_end((px1 - 0.25, -pw), (px1 - 0.25, pw), z, rise, "concrete", shade(PALE, 1.1), 4)
    m.gable(px0 - 5.5, -pw - 0.2, px1 - 0.1, pw + 0.2, z, rise + 0.1, COPPER, 0.3, "x", 0.8, 1, 0.12)
    for s in (1, -1):
        m.bar((px1 + 0.12, s * (pw + 0.45), z + 0.12), (px1 + 0.12, 0, z + rise + 0.32), 0.65, 0.34, "concrete", PALE)
    if lod:
        # A sun over water in the pediment.
        k = 14
        q = px1 - 0.2
        m.poly([(q, 0.85 * math.cos(i / k * math.pi), z + 0.75 + 0.85 * math.sin(i / k * math.pi)) for i in range(k + 1)], "metal", 0xc09a48)
        for i in range(7):
            t = (i + 0.5) / 7 * math.pi
            c, s = math.cos(t), math.sin(t)
            m.poly([(q, 1.05 * c + 0.1 * s, z + 0.75 + 1.05 * s - 0.1 * c), (q, 1.5 * c, z + 0.75 + 1.5 * s), (q, 1.05 * c - 0.1 * s, z + 0.75 + 1.05 * s + 0.1 * c)], "metal", 0xc09a48)
        for i in range(3):
            zz, wide = z + 0.6 - i * 0.2, 1.6 + i * 1.1
            m.blk(q - 0.02, -wide, zz - 0.045, q + 0.06, wide, zz + 0.045, "metal", 0x4f8f7c, "tdflr")
        for y in (-4.5, 0, 4.5):
            m.lathe([(0.1, 0), (0.32, -0.3), (0.26, -0.75), (0, -0.85)][::-1], "lamp", 0xb8a478, at=(px1 - 2.6, y, ch - 0.9), sides=6)
            m.bar((px1 - 2.6, y, ch - 0.9), (px1 - 2.6, y, ch), 0.05, 0.05, "metal", 0x6a5a3a)
    # --- the forecourt ---
    z = 0.03 if lod else 0.08
    m.ground(x1 + 0.2, -25.4, 19.4, 25.4, z, "paving", 0xc6b899, 2.6, 0.03)
    for s in (1, -1):
        a, b = sorted((s * 11.2, s * 23.4))
        if lod:
            m.ground(6.4, a, 17.6, b, z + 0.05, "grass", 0x55743a, 1.9, 0.06)
            for p, q in (((6.4, a), (17.6, a)), ((17.6, a), (17.6, b)), ((17.6, b), (6.4, b)), ((6.4, b), (6.4, a))):
                m.bar((*p, z + 0.05), (*q, z + 0.05), 0.22, 0.26, "concrete", PALE)
        else:
            m.poly([(6.4, a, z + 0.05), (17.6, a, z + 0.05), (17.6, b, z + 0.05), (6.4, b, z + 0.05)], "grass", 0x55743a)
        # A round pool in each lawn.
        n = (8, 16, 32)[lod]
        c = (12.0, s * 17.3)
        m.lathe([(2.5, 0), (2.5, 0.5), (2.15, 0.55), (2.15, 0.3)], "concrete", PALE, at=(*c, z), sides=n)
        m.poly([(c[0] + 2.2 * math.cos(i / n * math.tau), c[1] + 2.2 * math.sin(i / n * math.tau), z + 0.4) for i in range(n)], "glass", 0x3f7f8a)
        if lod:
            m.lathe([(0.3, 0.2), (0.2, 1.0), (0.75, 1.3), (0.68, 1.36), (0, 1.2)], "concrete", PALE, at=(*c, z), sides=10 if lod == NEAR else 20)
            for i in range(6):
                t = i / 6 * math.tau
                m.sweep([(c[0] + d * math.cos(t), c[1] + d * math.sin(t), z + h) for d, h in ((0.1, 1.3), (0.35, 1.95), (0.8, 1.75), (1.15, 0.42))], 0.03, "glass", 0xbfd8dc, sides=3)
        for x, y in ((8.0, 12.8), (16.2, 12.8), (8.0, 21.8), (16.2, 21.8)):
            m.palm((x, s * y, z), 8.0 if x > 10 else 7.0)
        for y in (13.2, 15.9, 18.6, 21.3) if lod else ():
            m.leaves((5.2, s * y, 0.5), 0.6, 0x425a2b)
        m.hedge((18.2, a), (18.2, b), 0.7, 0.8)
        for x in (14.8, 18.6):
            m.rod((x, s * 9.9, z), (x, s * 9.9, 4.4), 0.07, "metal", 0x35423e)
            m.lathe([(0.1, 0), (0.28, 0.3), (0.28, 0.45), (0.1, 0.75), (0, 0.8)], "lamp", 0xb8ad8c, at=(x, s * 9.9, 4.4), sides=(4, 6, 12)[lod])
    # Bare masts on the front, one tall and two shorter.
    if lod:
        for y, h in ((-1.6, 9.5), (0, 11.0), (1.6, 9.5)):
            m.lathe([(0.35, 0), (0.35, 0.3), (0, 0.3)], "concrete", PALE, at=(18.2, y, z), sides=8)
            m.rod((18.2, y, 0.3), (18.2, y, h), 0.06, "metal", 0xe4e4e0, r2=0.035)
            m.lathe([(0, -0.12), (0.12, 0), (0, 0.12)], "metal", 0xd0a040, at=(18.2, y, h + 0.1), sides=6)
    return m.weather(0.8, streak=0.2, tone=0.10).finish(0.58, 2.8)


if __name__ == "__main__":
    make("landmark_offices", build)
