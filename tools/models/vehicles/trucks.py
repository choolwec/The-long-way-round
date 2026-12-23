"""Cab and chassis for the heavy vehicles: lorry, tanker, recovery truck and their variants."""
from shell import *

FRAME = 0x2c2e30


class Cab:
    """A flat-fronted cab. Its nose is at x = 0 and it reaches back to -deep; the maker moves it into place."""
    deep, wide, z0, z1 = 2.02, 1.22, 0.56, 2.92
    front = curve((0.56, -0.06), (0.9, 0.0), (1.55, -0.015), (1.75, -0.04), (2.55, -0.27), (2.75, -0.38), (2.92, -0.62))
    side = curve((0.56, 1.17), (0.9, 1.21), (1.6, 1.22), (2.6, 1.13), (2.92, 1.08))
    r = (0.12, 0.12, 0.13)
    axle, tyre, arch = -1.12, 0.50, 0.60
    glass_low, glass_high = 1.72, 2.58
    open_window = True
    shirt = 0xd98a3a
    grille = [(-0.66, 1.16), (0.66, 1.16), (0.60, 1.56), (-0.60, 1.56)]
    lamp_z = (0.80, 1.02)
    visor = True
    corner = 0.16

    def shape(self, x, y, z):
        v = y / self.wide
        u = (x + self.deep) / self.deep
        f = self.front(z)
        x = -self.deep + u * (f + self.deep)
        x -= self.corner * v * v * v * v * smooth(0.55, 1, u) + 0.05 * v * v * smooth(0.55, 1, u)
        up = (z - self.z0) / (self.z1 - self.z0)
        return x, v * self.side(z) * (1 - 0.03 * smooth(0.6, 1, u)), z + 0.05 * (1 - v * v) * up**6

    def build(self, q):
        """(panels, small parts, skin)"""
        hi = q == 2
        n = 3 if hi else 0
        D, W, lo, up = self.deep, self.wide, self.glass_low, self.glass_high
        ax = self.axle
        parts = ([-1.4, -0.9, -0.45], 5, [0.85, 1.15, 1.5, 1.8, 2.2, 2.5]) if hi else ([-0.6], 2, [1.1, 1.7])
        s = hull(((-D, 0), (-W, W), (self.z0, self.z1)), parts, self.r, 2 if hi else 1, self.shape)
        self.skin = skin = Skin(s)
        k = Kit()
        wall = ("matte", BLACK) if hi else None
        for sd in (1, -1):
            s = cut(s, Kit().tube((ax, 0.55 * sd, self.tyre + 0.02), (ax, 2 * sd, self.tyre + 0.02), self.arch, "matte", BLACK, sides=22 if hi else 9))
        fx = lambda z: self.front(z) - 0.30
        b0, b1 = -1.52 if D > 1.9 else -D + 0.42, 0.0
        if hi:
            s, g = grooves(s, 0, [(ax + 0.45, 0.98), (b0 - 0.07, 1.12), (b0 - 0.07, up + 0.07), (fx(up) - 0.02, up + 0.07), (fx(lo) + 0.10, lo - 0.02), (fx(lo) + 0.09, 0.95)], deep=W - 0.25)
            k.join(g)
            s, g = grooves(s, "front", [(-1.4, 1.62), (1.4, 1.62)], deep=-0.4)
            k.join(g)
        # Glass.
        w = [(fx(lo) + 0.02, lo), (b0, lo), (b0, up), (fx(up) - 0.08, up)]
        s, g = inlay(s, prism(rounded(w, 0.07, n), "y", -2, 2), "glass", GLASS, (lambda x, y, z: (x, y * 0.985, z)) if hi else None, wall)
        if not (hi and self.open_window):
            k.join(g)
        y0, y1 = W - 0.13, W - 0.19
        s, g = inlay(s, prism(rounded([(-y0, lo + 0.0), (y0, lo + 0.0), (y1, up + 0.04), (-y1, up + 0.04)], 0.10, n), "x", -0.75, 1), "glass", GLASS, (lambda x, y, z: (x - 0.014, y, z)) if hi else None, wall)
        k.join(g)
        # Grille, bumper with the lamps in it.
        s, g = inlay(s, prism(rounded(self.grille, 0.05, n), "x", -0.35, 1), "matte", BLACK, (lambda x, y, z: (x - 0.03, y, z)) if hi else None, wall)
        k.join(g)
        l0, l1 = self.lamp_z
        for sd in (1, -1):
            m = lambda pts: [(y * sd, z) for y, z in pts]
            s, g = inlay(s, prism(rounded(m([(0.62, l0), (1.4, l0), (1.4, l1), (0.62, l1)]), 0.03, n - 1), "x", -0.42, 1), "headlamp", HEAD_DIM, (lambda x, y, z: (x + 0.02, y, z)) if hi else None, wall)
            g, a = split(g, prism(m([(1.02, 0), (1.5, 0), (1.5, 2), (1.02, 2)]), "x", -1, 1))
            k.join(g).join(tint(a, "indicatorleft" if sd > 0 else "indicatorright", AMBER))
        s, g = inlay(s, prism([(-0.48, 0.3), (-0.48, 1.10), (1, 1.10), (1, 0.3)], "y", -2, 2), "matte", 0x3a3d40, None, wall)
        if hi:
            recolour(g, "matte", 0x3a3d40)
            bend(g, lambda x, y, z: (x + 0.045, y * 1.012, z))
        k.join(g).join(s)
        small = Kit()
        self.more(small, q)
        return k, small, skin

    def more(self, k, q):
        hi = q == 2
        skin, W, lo, up = self.skin, self.wide, self.glass_low, self.glass_high
        g0, g1, gw = self.grille[0][1], self.grille[2][1], self.grille[2][0]
        if hi:
            for i in range(5):
                z = g0 + (g1 - g0) * (i + 0.5) / 5
                k.sweep([skin.front(y * gw, z, -0.004) for y in (-1, -0.75, -0.4, 0, 0.4, 0.75, 1)], 0.014, "metal", 0x85898c, sides=4)
            k.lathe([(0.10, 0), (0.10, 0.02), (0.08, 0.03), (0, 0.033)], "metal", CHROME, at=skin.front(0, (g0 + g1) / 2, -0.01), turn=(0, math.pi / 2, 0), sides=16)
        else:
            z = (g0 + g1) / 2
            k.box(skin.front(0, z, -0.01), (0.03, gw * 1.9, 0.08), "metal", 0x7a7e81)
        l0, l1 = self.lamp_z
        for sd in (1, -1):
            if hi:
                for y in (0.74, 0.92):
                    lens(k, skin.front(y * sd, (l0 + l1) / 2, 0.008), (1, 0.1 * sd, 0), 0.085, "headlamp", HEAD, 16, 0.25, ("metal", CHROME))
                # Two mirrors on a tall bracket, handle, steps.
                k.sweep([skin.side(-0.42, up - 0.02, sd, -0.02), (-0.20, (W + 0.16) * sd, up + 0.02), (-0.17, (W + 0.20) * sd, up - 0.10), (-0.17, (W + 0.20) * sd, lo + 0.05), (-0.24, (W + 0.12) * sd, lo - 0.05), skin.side(-0.36, lo - 0.08, sd, -0.02)], 0.018, "matte", BLACK, sides=5)
                k.box((-0.17, (W + 0.20) * sd, up - 0.30), (0.10, 0.22, 0.42), "matte", BLACK, bevel=0.03, steps=2)
                k.box((-0.224, (W + 0.20) * sd, up - 0.30), (0.01, 0.18, 0.37), "metal", 0x8fa0aa)
                k.box((-0.17, (W + 0.20) * sd, lo + 0.12), (0.10, 0.22, 0.20), "matte", BLACK, bevel=0.03, steps=1)
                k.box(skin.side(-1.30, lo - 0.14, sd, 0.012), (0.20, 0.03, 0.045), "matte", BLACK, bevel=0.01, steps=1)
                for x, z in ((-0.42, 0.52), (-0.44, 0.30)):
                    k.box((x, (W - 0.12) * sd, z), (0.34, 0.24, 0.05), "metal", 0x6a6e71, bevel=0.012, steps=1)
                k.box((-0.42, (W - 0.22) * sd, 0.42), (0.30, 0.04, 0.34), "matte", BLACK)
                k.tube((-0.66 + 0.0, (W + 0.015) * sd, lo + 0.05), (-0.60, (W - 0.03) * sd, up - 0.06), 0.012, "matte", BLACK, sides=5)
            else:
                k.box((-0.17, (W + 0.17) * sd, up - 0.32), (0.10, 0.22, 0.62), "matte", BLACK)
                k.box((-0.26, (W + 0.02) * sd, up - 0.02), (0.05, 0.36, 0.04), "matte", BLACK)
        if self.visor:
            z = up + 0.115
            p = [skin.front(y, z) for y in (-W + 0.16, -W / 2, 0, W / 2, W - 0.16)]
            if hi:
                rows = [[q + Vector((dx, 0, dz)) for dx, dz in ((-0.05, 0.03), (0.16, -0.05), (0.15, -0.09), (-0.05, -0.02))] for q in p]
                k.loft(rows, "matte", 0x24272a)
                for y in (-0.80, -0.27, 0.27, 0.80):
                    k.box(skin.front(y, z + 0.09, 0.012), (0.05, 0.12, 0.05), "lamp", 0xe8a03a, bevel=0.012, steps=1)
            else:
                k.box((p[2].x * 0.5 + p[0].x * 0.5 + 0.09, 0, z - 0.02), (0.2, 2 * W - 0.36, 0.05), "matte", 0x24272a)
        if hi:
            for y in (-0.62, 0.02, 0.62):
                wiper(k, skin, (y, lo - 0.02), (y + 0.18, lo + 0.17), (0.22, 0.14))
            if self.open_window:
                seat(k, (-1.18, -0.60, lo - 0.32), 0x3a3f46, high=0.75)
                seat(k, (-1.18, 0.60, lo - 0.32), 0x3a3f46, high=0.75)
                steering(k, (-0.62, -0.60, lo + 0.10), r=0.24, tilt=-0.95)
                driver(k, (-1.08, -0.60, lo - 0.28), self.shirt, wheel_at=(-0.62, -0.60, lo + 0.10))
        plate(k, skin.front(0, 0.66, 0.055 if hi else 0.02), False, q)


def place(cab, q, at, size=1.0):
    """Cab and its small parts at a place."""
    k, small, skin = cab.build(q)
    if q == 1:
        k = lighten(finish(k), 300)
    s = (size, size, size)
    return Kit().join(finish(k), at=at, size=s), Kit().join(small, at=at, size=s)


def far_cab(cab, k, x, size=1.0, back=True):
    """The cab for the far version, 34 triangles or so. back: its back wall is seen."""
    lo, up, f = cab.glass_low, cab.glass_high, cab.front
    D, (l0, l1) = -cab.deep, cab.lamp_z
    h = Shell(lambda x, z: cab.side(z), 0.55)
    b = cab.corner * 1.2
    P = [(f(cab.z0) + 0.02, cab.z0, b), (0.0, lo, b), (f(up) - b * 0.3, up + 0.05), (f(cab.z1 - 0.05), cab.z1 + 0.02), (D, cab.z1 + 0.02), (D, cab.z0)]
    h.across(*P[:2]).across(P[1], P[2], mat="glass", col=GLASS).across(*P[2:6 if back else 5])
    h.side(P)
    h.side([(-0.20, lo), (-1.52 if cab.deep > 1.96 else D + 0.42, lo), (-1.52 if cab.deep > 1.96 else D + 0.42, up), (f(up) - 0.22, up)], "glass", GLASS, 0.014)
    (y0, z0), (y1, z1) = cab.grille[0], cab.grille[2]
    h.end(0.014, [(y0, z0), (-y0, z0), (y1, z1), (-y1, z1)], "matte", 0x1c1e20)
    h.lamps(0.008, (0.62, 1.16, l0, l1), (0.96, 1.16, l0, l1), None, None, None, b)
    return k.join(h.k, at=(x, 0, 0), size=(size,) * 3)


def frame(k, x0, x1, z, q, wide=0.42):
    """Two steel rails with cross members, in close only."""
    if q == 2:
        for s in (1, -1):
            k.box(((x0 + x1) / 2, wide * s, z), (x1 - x0, 0.08, 0.24), "matte", FRAME)
        for i in range(6):
            k.box((x0 + 0.3 + (x1 - x0 - 0.6) * i / 5, 0, z), (0.08, wide * 2, 0.16), "matte", FRAME)
    else:
        k.box(((x0 + x1) / 2, 0, z), (x1 - x0, wide * 2, 0.24), "matte", FRAME)


def back_lamps(k, x, y, z, q, white=True):
    """A lamp cluster on both sides of the back, on a bar."""
    for s in (1, -1):
        ind = "indicatorleft" if s > 0 else "indicatorright"
        if q == 2:
            k.box((x + 0.02, y * s, z), (0.05, 0.56, 0.20), "matte", BLACK, bevel=0.012, steps=1)
            for dy, w, mat, col in ((0.13, 0.24, "taillamp", TAIL), (-0.07, 0.13, "matte", 0xdcd9d4), (-0.20, 0.10, "taillamp", TAIL_DIM)):
                k.box((x - 0.012, (y + dy - 0.0) * s if mat != "taillamp" or dy < 0 else (y + 0.02) * s, z), (0.035, w, 0.14), mat, col, bevel=0.01, steps=1)
            k.box((x - 0.014, (y + 0.21) * s, z), (0.04, 0.12, 0.14), ind, AMBER, bevel=0.01, steps=1)
        else:
            f = lambda a, b, mat, col: k.face([(x, max(a * s, b * s), z - 0.1), (x, min(a * s, b * s), z - 0.1), (x, min(a * s, b * s), z + 0.1), (x, max(a * s, b * s), z + 0.1)], mat, col)
            f(y - 0.27, y + 0.13, "taillamp", TAIL)
            f(y + 0.13, y + 0.28, ind, AMBER)


def drum(k, a, b, r, q, col=0x9a9ea1, bands=2):
    """A fuel or air tank lying along x."""
    k.tube(a, b, r, "metal", col, sides=16 if q == 2 else 7)
    if q == 2:
        for i in range(bands):
            t = (i + 0.5) / bands
            p = Vector(a).lerp(Vector(b), t)
            k.tube(p - Vector((0.03, 0, 0)), p + Vector((0.03, 0, 0)), r + 0.012, "matte", BLACK, sides=16)


def mudguard(k, x, y, r, half, q, z):
    """An arched guard over a wheel on both sides."""
    n = 8 if q == 2 else 4
    for s in (1, -1):
        a = [(x + r * math.cos(t), z + r * math.sin(t)) for t in (math.pi * (0.06 + 0.88 * i / n) for i in range(n + 1))]
        if q != 2:  # Only its top and its outer edge.
            for (x0, z0), (x1, z1) in zip(a, a[1:]):
                for (y0, h0), (y1, h1) in (((y - half, 0), (y + half, 0)), ((y + half, 0), (y + half, -0.05))):
                    p = [(x0, y0 * s, z0 + h0), (x0, y1 * s, z0 + h1), (x1, y1 * s, z1 + h1), (x1, y0 * s, z1 + h0)]
                    k.face(p if s > 0 else p[::-1], "matte", BLACK)
            continue
        rows = [[(px, (y - half) * s, pz), (px, (y + half) * s, pz), (px, (y + half) * s, pz - 0.03), (px, (y - half) * s, pz - 0.03)] for px, pz in a]
        k.loft(rows, "matte", BLACK)


TRUCK_WHEEL = dict(sides=20, style="steel", rim=0.58, col=0xc4c7c9, dish=-0.25)
DUAL = dict(sides=18, style="steel", rim=0.58, col=0xb9bcbf, dish=-0.9)
