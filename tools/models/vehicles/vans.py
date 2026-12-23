"""Vans with a short bonnet from one description, for the delivery van, the ambulance and the second minibus."""
from shell import *


class Van:
    long, wide, z0, z1 = 2.75, 0.98, 0.28, 2.14
    front = curve((0.28, 2.62), (0.42, 2.71), (0.62, 2.75), (0.80, 2.71), (0.96, 2.50), (1.10, 2.12), (1.20, 1.93), (1.86, 1.20), (2.02, 0.97), (2.10, 0.72), (2.14, 0.45))
    back = curve((0.28, -2.68), (0.5, -2.74), (1.2, -2.74), (1.9, -2.68), (2.14, -2.60))
    side = curve((0.28, 0.92), (0.5, 0.965), (0.8, 0.98), (1.15, 0.97), (1.85, 0.905), (2.14, 0.86))
    roof = curve((-2.7, -0.03), (-1.6, 0.0), (0.2, 0.0), (1.0, -0.02), (2.7, -0.02))
    r = (0.12, 0.10, 0.09)
    round_front = 0.20
    wheels_at, tyre, tyre_half, arch = (-1.70, 1.72), 0.34, 0.11, 0.41
    wheel_style = dict(style="cover", rim=0.64, spokes=7, col=0xa9adb0)
    cab_window = [(1.58, 1.18), (0.62, 1.18), (0.62, 1.80), (1.02, 1.80)]
    quarter = [(1.75, 1.18), (1.66, 1.18), (1.30, 1.58)]
    windows = []  # more side windows: (side, outline), side 0 for both
    glass_z = (1.165, 1.90)
    screen_from = 0.7
    back_windows = [[(-0.80, 1.22), (-0.06, 1.22), (-0.06, 1.82), (-0.76, 1.82)], [(0.06, 1.22), (0.80, 1.22), (0.76, 1.82), (0.06, 1.82)]]
    open_window = True
    head = [(0.44, 0.64), (1.02, 0.70), (1.02, 0.94), (0.86, 0.925), (0.48, 0.78)]
    head_from = 2.24
    glasses = [(0.70, 0.775, 0.075), (0.565, 0.725, 0.045)]
    amber = [(0.835, 0.5), (1.2, 0.5), (1.2, 1.2), (0.875, 1.2)]
    lamp, lamp_from = [(0.83, 0.80), (1.1, 0.80), (1.1, 1.36), (0.83, 1.36)], -2.62
    lamp_amber = (1.06, 1.19)
    grille = [(-0.38, 0.66), (0.38, 0.66), (0.42, 0.76), (-0.42, 0.76)]
    door = [(1.30, 0.40), (0.55, 0.40), (0.55, 1.88), (0.98, 1.88), (1.72, 1.12), (1.98, 0.99), (2.02, 0.76)]
    slide = (0.50, -0.72, 1)  # sliding door: from, to, which side (0 both)
    bumper = 0.60
    belt = None
    shirt, driver_at, seat_col = 0x9cb0c0, (0.86, -0.44, 0.98), 0x33373c
    grid_close = ([-2.2, -1.7, -1.2, -0.2, 0.6, 1.0, 1.4, 1.72, 2.1, 2.4], 7, 11)
    grid_near = ([-1.0, 0.8, 1.6, 2.2], 3, [0.6, 0.95, 1.18, 1.85])
    dirt = 0.9
    near_body = 720  # triangles for the body of the near version, without wheels and small parts

    def shape(self, x, y, z):
        v, up = y / self.wide, (z - self.z0) / (self.z1 - self.z0)
        if x > -0.2:
            x = -0.2 + (x + 0.2) * (self.front(z) + 0.2) / (self.long + 0.2)
            x -= self.round_front * v * v * smooth(0.3, 2.4, x)
        else:
            x = -0.2 + (x + 0.2) * (self.back(z) + 0.2) / (0.2 - self.long)
            x += 0.05 * v * v * smooth(-1.8, -self.long, x)
        y = v * self.side(z) * (1 - 0.07 * smooth(1.7, self.long, x) - 0.012 * smooth(-1.8, -self.long, x))
        return x, y, z + (self.roof(x) + 0.05 * (1 - v * v)) * up**5

    # Hooks.
    def paint(self, k, s, q):
        return s

    def more(self, k, q):
        pass

    def body(self, q):
        hi, n = q == 2, 3 if q == 2 else 1
        g = self.grid_close if hi else self.grid_near
        s = hull(((-self.long, self.long), (-self.wide, self.wide), (self.z0, self.z1)), g, self.r, 3 if hi else 1, self.shape)
        self.skin, k = Skin(s), Kit()
        wall = ("matte", BLACK) if hi else None
        inn = (lambda x, y, z: (x, y * 0.986, z)) if hi else None
        z0, z1 = self.glass_z
        s = cut(s, arches(self.wheels_at, (self.arch, self.tyre + 0.01), self.wide - 0.42, 22 if hi else 9))

        def lines_in(s, *a, **o):
            s, strips = grooves(s, *a, **o)
            k.join(strips)
            return s
        if hi:
            s = lines_in(s, 0, self.door, deep=0.83)
            if self.slide:
                a, b, sd = self.slide
                s = lines_in(s, sd, [(a, 0.40), (b, 0.40), (b, z1 + 0.02), (a, z1 + 0.02), (a, 0.40)], deep=0.78)
                s = lines_in(s, sd, [(b - 0.04, 1.08), (-self.long + 0.45, 1.08)], deep=0.78, wide=0.035)
            s = lines_in(s, "front", [(-1.0, 0.965), (-0.6, 0.86), (-0.46, 0.80), (0.46, 0.80), (0.6, 0.86), (1.0, 0.965)], deep=1.95)
            s = lines_in(s, "back", [(-0.80, self.bumper), (-0.80, z1 + 0.04), (0.80, z1 + 0.04), (0.80, self.bumper)], [(0, self.bumper), (0, z1 + 0.04)], deep=-2.5)
            s = lines_in(s, -1, [(-2.0, 0.80), (-2.0, 0.96), (-2.18, 0.96), (-2.18, 0.80), (-2.0, 0.80)], deep=0.78, wide=0.008)
        s, g = inlay(s, prism(rounded(self.cab_window, 0.06, n), "y", -1.5, 1.5), "glass", GLASS, inn, wall)
        if not (hi and self.open_window):
            k.join(g)
        for sd, w in [(0, self.quarter)] * bool(self.quarter) + self.windows:
            a, b = (-1.5, 1.5) if sd == 0 else sorted((0.6 * sd, 1.5 * sd))
            s, g = inlay(s, prism(rounded(w, 0.05, n), "y", a, b), "glass", GLASS, inn, wall)
            k.join(g)
        y0, y1 = 0.81, 0.73
        s, g = inlay(s, prism(rounded([(-y0, z0), (y0, z0), (y1, z1), (-y1, z1)], 0.10, n), "x", self.screen_from, 3), "glass", GLASS, (lambda x, y, z: (x - 0.014, y, z)) if hi else None, wall)
        k.join(g)
        for w in self.back_windows:
            s, g = inlay(s, prism(rounded(w, 0.06, n), "x", -4, -2.3), "glass", GLASS, (lambda x, y, z: (x + 0.012, y, z)) if hi else None, wall)
            k.join(g)
        for sd in (1, -1):
            m = lambda pts: [(y * sd, z) for y, z in pts]
            ind = "indicatorleft" if sd > 0 else "indicatorright"
            s, g = inlay(s, prism(rounded(m(self.head), 0.03, n - 1), "x", self.head_from, 4), "headlamp", HEAD_DIM, (lambda x, y, z: (x - 0.012, y * 0.993, z)) if hi else None, wall)
            g, a = split(g, prism(m(self.amber), "x", 1, 4))
            k.join(g).join(tint(a, ind, AMBER))
            for y, z, r in self.glasses if hi else self.glasses[:1]:
                p = self.skin.front(y * sd, z, -0.004)
                if hi:
                    lens(k, p, (1, 0.25 * sd, 0.3), r, "headlamp", HEAD, 14, 0.25, ("metal", CHROME))
                else:
                    k.box(p, (0.02, 0.17, 0.12), "headlamp", HEAD, turn=(0, -0.35, 0.25 * sd))
            s, g = inlay(s, prism(rounded(m(self.lamp), 0.02, n - 1), "x", -4, self.lamp_from), "taillamp", TAIL, (lambda x, y, z: (x + 0.006, y * 0.996, z)) if hi else None, wall)
            a0, a1 = self.lamp_amber
            g, a = split(g, prism(m([(0.5, a0), (1.5, a0), (1.5, a1), (0.5, a1)]), "x", -4, -1))
            k.join(tint(a, ind, AMBER))
            if hi:
                b0 = self.lamp[0][1]
                g, a = split(g, prism(m([(0.5, 0), (1.5, 0), (1.5, b0 + 0.11), (0.5, b0 + 0.11)]), "x", -4, -1))
                k.join(tint(a, "matte", 0xdcd9d4))
            k.join(g)
        s, g = inlay(s, prism(rounded(self.grille, 0.03, n - 1), "x", 2.0, 4), "matte", BLACK, (lambda x, y, z: (x - 0.03, y, z)) if hi else None, wall)
        k.join(g)
        fx, bx = self.wheels_at[1] + 0.3, self.wheels_at[0] - 0.3
        for a, dx in (([(fx, 0.1), (fx, self.bumper - 0.02), (5, self.bumper), (5, 0.1)], 0.03), ([(bx, 0.1), (bx, self.bumper - 0.02), (-5, self.bumper), (-5, 0.1)], -0.05)):
            s, g = inlay(s, prism(a, "y", -1.5, 1.5), "matte", TRIM, None, wall)
            if hi:
                recolour(g, "matte", TRIM)
                bend(g, lambda x, y, z: (x + dx, y * 1.015, z))
            k.join(g)
            if dx > 0:
                self.nose = Skin(g)
            else:
                self.tail = Skin(g)
        s = self.paint(k, s, q)
        return k.join(s)

    def fittings(self, k, q):
        hi, skin = q == 2, self.skin
        W, (z0, z1) = self.wide, self.glass_z
        mx = self.cab_window[0][0] + 0.0
        for s in (1, -1):
            if hi:
                y = skin.side(mx - 0.02, 1.12, s).y
                k.box((mx + 0.02, y + 0.05 * s, 1.15), (0.10, 0.18, 0.05), "matte", BLACK, bevel=0.015, steps=1)
                k.join(hull(((-0.07, 0.07), (-0.115, 0.115), (-0.15, 0.15)), (1, 1, 1), 0.05, 2, lambda x, y, z: (x * (1 if x < 0 else 0.8), y, z), "matte", BLACK), at=(mx + 0.02, y + 0.20 * s, 1.31), turn=(0, 0, -0.12 * s))
                k.box((mx - 0.052, y + 0.205 * s, 1.31), (0.01, 0.17, 0.23), "metal", 0x8fa0aa, turn=(0, 0, -0.06 * s))
                k.box(skin.side(self.door[1][0] + 0.13, 1.02, s, 0.010), (0.16, 0.028, 0.035), "matte", TRIM, bevel=0.008, steps=1)
                a, b = self.wheels_at[0] + self.arch + 0.05, self.wheels_at[1] - self.arch - 0.05
                p, r = skin.side(a, 0.63, s, 0.004), skin.side(b, 0.63, s, 0.004)
                k.box((p + r) / 2, (b - a, 0.022, 0.10), "matte", TRIM, bevel=0.006, steps=1)
                lens(k, self.nose.front(0.66 * s, 0.44, -0.006), (1, 0.3 * s, 0), 0.05, "headlamp", 0xdfe3e4, 12, 0.2, ("matte", BLACK))
                k.box((self.wheels_at[0] - 0.46, (W - 0.12) * s, 0.30), (0.02, 0.2, 0.26), "matte", BLACK)
            else:
                k.box((mx + 0.02, (W + 0.10) * s, 1.30), (0.10, 0.22, 0.28), "matte", BLACK)
                a, b = self.wheels_at[0] + self.arch + 0.05, self.wheels_at[1] - self.arch - 0.05
                p, r = skin.side(a, 0.63, s, 0.012), skin.side(b, 0.63, s, 0.012)
                t = [p - Vector((0, 0, 0.05)), r - Vector((0, 0, 0.05)), r + Vector((0, 0, 0.05)), p + Vector((0, 0, 0.05))]
                k.face(t if s < 0 else t[::-1], "matte", TRIM)
        if hi:
            k.box(self.nose.front(0, 0.37, -0.006), (0.03, 0.8, 0.08), "matte", BLACK, bevel=0.01, steps=1)
            for i in (0, 1, 2):
                z = self.grille[0][1] + 0.02 + 0.03 * i
                k.sweep([skin.front(y, z, -0.010) for y in (-0.36, -0.18, 0, 0.18, 0.36)], 0.007, "matte", 0x6d7073, sides=4)
            k.lathe([(0.06, 0), (0.06, 0.012), (0.05, 0.02), (0, 0.022)], "metal", CHROME, at=skin.front(0, 0.80, 0.0), turn=(0, math.pi / 2 - 0.5, 0), sides=14)
            if self.slide:
                k.box(skin.side(self.slide[0] - 0.12, 1.02, self.slide[2] or 1, 0.010), (0.16, 0.028, 0.035), "matte", TRIM, bevel=0.008, steps=1)
            k.box(skin.back(-0.10, 0.98, 0.012), (0.03, 0.05, 0.18), "matte", TRIM, bevel=0.008, steps=1)
            k.box(skin.back(0, z1 + 0.11, 0.004), (0.04, 0.34, 0.035), "taillamp", TAIL)
            for s in (1, -1):
                for z in (0.78, 1.72):
                    k.box(skin.back(0.83 * s, z, 0.004), (0.035, 0.06, 0.07), "matte", TRIM)
            for y in (-0.52, 0.16):
                wiper(k, skin, (y, z0 - 0.02), (y + 0.24, z0 + 0.14), (0.26, 0.10))
            if self.open_window:
                x, y, z = self.driver_at
                steering(k, (x + 0.42, y, z + 0.24), tilt=-0.8)
                driver(k, self.driver_at, self.shirt, wheel_at=(x + 0.42, y, z + 0.24))
                for sy in (1, -1):
                    seat(k, (x - 0.02, y * sy, z), self.seat_col, high=0.55)
        plate(k, self.nose.front(0, 0.50, 0.012), False, q)
        plate(k, skin.back(-0.42, 0.72, 0.012), True, q)

    def build(self, q):
        main = self.body(q)
        if q == 1:
            main = lighten(finish(main, self.z0 + 0.14), self.near_body)
        wheels(main, self.wheels_at, wheel(self.tyre, self.tyre_half, q, **self.wheel_style), self.wide - self.tyre_half - 0.02, self.tyre)
        finish(main, self.z0 + 0.14).occlude(0.6, reach=0.9)
        k = Kit()
        self.fittings(k, q)
        self.more(k, q)
        return grime(main.join(finish(k).occlude(0.5, reach=0.3)), high=0.8, amount=self.dirt, seed=self.long)

    # The far version.
    far_glass = []  # side glass: [(mat, col, off, corners)]
    far_back = (0.80, 1.22, 1.82)  # back window: half its width, from, to
    far_grille = True
    far_top = ("body", 0xffffff)

    def far_paint(self, h, P):
        """The body between the windows and the lamps; P holds the places of the outline."""
        h.side(P[:3] + P[6:]).side(P[2:7])

    def far_more(self, h):
        pass

    def far(self):
        """60 to 90 triangles."""
        width = lambda x, z: self.side(z) * (1 - 0.05 * smooth(1.7, self.long, x))
        h = Shell(width, self.head[0][0] / 0.96)
        z0, z1 = self.glass_z
        f, top = self.front, self.z1
        b = self.round_front
        P = [(f(self.z0) + 0.02, self.z0 + 0.02, b), (f(0.80) + 0.02, 0.93, b), (f(z0) + 0.02, z0 - 0.02), (f(z1), z1 + 0.02), (f(top - 0.05) - 0.12, top + 0.02), (self.back(top - 0.1), top - 0.01), (self.back(1.2), 1.15), (self.back(self.z0), self.z0 + 0.02)]
        self.P = P
        h.across(*P[:3]).across(P[2], P[3], mat="glass", col=GLASS).across(*P[3:7], mat=self.far_top[0], col=self.far_top[1]).across(*P[6:])
        self.far_paint(h, P)
        c = self.cab_window
        front = self.quarter[0][0] if self.quarter else c[0][0]
        for corners in self.far_glass or [[(front, c[0][1]), c[1], c[2], c[3]]]:
            h.side(corners, "glass", GLASS, 0.014)
        y, a, e = self.far_back
        x0, x1 = self.back(1.2), self.back(top - 0.1)
        at = lambda z: x0 + (x1 - x0) * (z - 1.15) / (top - 1.16) - 0.014
        h.end([at(a), at(a), at(e), at(e)], [(-y, a), (y, a), (y * 0.95, e), (-y * 0.95, e)], "glass", GLASS)
        W, l = width(self.long, 0.8), self.lamp
        lo, hi = l[0][1], l[2][1]
        h.lamps(P[1][0], (self.head[0][0], W * 0.99, 0.66, 0.90), (self.amber[0][0], W * 0.99, 0.66, 0.90), x0, (l[0][0] - 0.03, self.wide * 0.98, lo, hi), (l[0][0] - 0.03, self.wide * 0.98, self.lamp_amber[0] - 0.05, self.lamp_amber[1] + 0.05), b)
        if self.far_grille:
            y0, z2, z3 = self.grille[2][0], self.grille[0][1], self.grille[2][1]
            h.end(P[1][0] + 0.012, [(-y0, z2 - 0.02), (y0, z2 - 0.02), (y0, z3 + 0.03), (-y0, z3 + 0.03)], "matte", BLACK)
        self.far_more(h)
        h.tyres(self.wheels_at, self.wide - 0.005, self.tyre, 0x7f8386)
        return h.done(0.9)

    def save(self, name):
        save("vehicles", name, close=self.build(2), near=self.build(1), far=self.far(), smooth=40)
