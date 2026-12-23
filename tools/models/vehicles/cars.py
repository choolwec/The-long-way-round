"""Cars from one description: a rounded lower body, a cabin on it, and everything that is cut out of the two or put on them.
Used by hatch, saloon, pickup, suv and their variants. Places in outlines are metres: (x, z) from the side, (y, z) from the ends, (x, y) from above."""
from shell import *


class Car:
    # Lower body. Heights as parts of the way up (0 floor, 1 deck).
    length, wide, floor = 2.2, 0.88, 0.19
    deck = curve((-2.2, 0.9), (2.2, 0.7))
    nose = tail = side = None
    round_front, round_back, taper_front, taper_back = 0.2, 0.12, 0.12, 0.07
    crown = 0.03
    r = (0.12, 0.09, 0.07)
    # Cabin.
    base, roof = 0.86, 1.46
    screen = rear = cabin_side = None
    roof_line = curve((-1.7, -0.07), (-0.6, 0.0), (0.3, -0.01))
    bow = 0.10  # how far the windscreen curves in plan
    cabin_round_back = 0.06
    # Cut out.
    windows, frame = [], None
    frame_black = True
    open_window = 0  # this side window is wound down, on both sides
    windscreen, back_window = [], []
    windscreen_from, back_from = 0.0, -1.45
    doors, bonnet, boot, flap = [], None, None, None
    boot_from = (-1.9, -1.35)  # the boot's lines go in to here, on the body and on the cabin
    wheels_at, tyre, tyre_half, arch = (-1.32, 1.36), 0.31, 0.10, 0.37
    wheel_style = dict(style="alloy", rim=0.66, spokes=5, col=ALLOY)
    # Lamps: outline, from which x, round glasses (y, z, r), amber part.
    head, head_from, glasses, head_amber = [], 1.86, [], []
    lamp, lamp_from, lamp_amber, lamp_white = [], -1.92, [], []
    grille, bars, intake, badge = [], [], [], None
    skirt = None  # height under which bumpers and sills are black plastic, or None
    bumper = 0.0  # black bumpers up to this height
    cladding = 0.0  # width of black plastic round the arches
    strip = None  # rubbing strip along the doors: (x0, x1, z)
    plate_front, plate_back = 0.36, 0.62
    plate_back_y = 0.0
    handles, mirror = [], (0.72, 0.98)
    handle_col = "body"
    seat_col, shirt = 0x3d4046, 0xb9c4d0
    driver_at = (0.12, -0.36, 0.52)
    dirt = 0.8
    grid_close = ([-1.95, -1.7, -1.32, -0.9, -0.3, 0.4, 0.95, 1.36, 1.7, 1.95], 6, 6)
    grid_near = ([-1.75, -0.9, 0.9, 1.75], 2, 2)
    cabin_close, cabin_near = (8, 6, 5), (3, 2, 2)
    near_body = 760  # triangles for the body of the near version, without wheels and small parts

    def low(self, x, y, z):
        v, t = y / self.wide, (z - self.floor) / (1 - self.floor)
        if x > 0:
            x *= self.nose(t) / self.length
        else:
            x *= -self.tail(t) / self.length
        f, b = smooth(0.9, self.length, x), smooth(-1.0, -self.length, x)
        w = self.side(t) * (1 - self.taper_front * f - self.taper_back * b)
        x -= self.round_front * f * v * v - self.round_back * b * v * v
        top = self.deck(x) + self.crown * (1 - v * v)
        return x, v * w, self.floor + t * (top - self.floor)

    def high(self, x, y, z):
        v, u, t = y / self.wide, (x + 1) / 2, (z - self.base) / (self.roof - self.base)
        a, b = self.rear(t), self.screen(t)
        x = a + (b - a) * u
        x -= self.bow * v * v * smooth(0.45, 1, u) - self.cabin_round_back * v * v * smooth(0.55, 0, u)
        return x, v * self.cabin_side(t), z + (self.roof_line(x) + 0.03 * (1 - v * v)) * smooth(0.35, 1, t)

    def hulls(self, q):
        steps = {2: 3, 1: 1, 0: 0}[q]
        g, c = (self.grid_close, self.cabin_close) if q == 2 else (self.grid_near, self.cabin_near)
        low = hull(((-self.length, self.length), (-self.wide, self.wide), (self.floor, 1.0)), g, (self.r[0], self.r[1], self.r[2]), steps, self.low)
        # The cabin's box is 2 long in its own measure, so its rounding is too.
        ln = (self.screen(0.5) - self.rear(0.5)) / 2
        high = hull(((-1, 1), (-self.wide, self.wide), (self.base, self.roof)), c, (self.r_cabin[0] / ln, self.r_cabin[1], self.r_cabin[2]), steps, self.high)
        return low, high
    r_cabin = (0.10, 0.12, 0.08)

    # Hooks for what only one car has.
    def early(self, k, low, high, q):
        return low, high

    def more(self, k, q):
        pass

    def lines(self, k, solid, *a, **o):
        solid, strips = grooves(solid, *a, **o)
        k.join(strips)
        return solid

    def body(self, q):
        wall = ("matte", BLACK) if q == 2 else None
        hi, n, k = q == 2, 3 if q == 2 else 1, Kit()
        low, high = self.hulls(q)
        self.skin, self.top = Skin(low), Skin(high)
        lw, hw = low.copy(), high.copy()
        low = cut(low, arches(self.wheels_at, (self.arch, self.tyre + 0.01), self.wide - 0.36, 20 if hi else 9))
        if hi:
            for d in self.doors:
                low = self.lines(k, low, 0, d, deep=self.wide - 0.11)
                high = self.lines(k, high, 0, d, deep=self.wide - 0.30)
            if self.bonnet:
                low = self.lines(k, low, "top", self.bonnet, deep=0.55)
            if self.boot:
                low = self.lines(k, low, "back", self.boot, deep=self.boot_from[0])
                if len(self.boot_from) > 1:
                    high = self.lines(k, high, "back", self.boot, deep=self.boot_from[1])
            if self.flap:
                x, z = self.flap
                low = self.lines(k, low, 1, [(x, z), (x, z + 0.15), (x - 0.16, z + 0.15), (x - 0.16, z), (x, z)], deep=0.7, wide=0.008)
        low, high = self.early(k, low, high, q)
        # Glass, a little behind the paint.
        for i, w in enumerate(self.windows):
            high, g = inlay(high, prism(rounded(w, 0.045, n), "y", -1.5, 1.5), "glass", GLASS, (lambda x, y, z: (x, y * 0.985, z)) if hi else None, wall)
            if not (hi and i == self.open_window):
                k.join(g)
        high, g = inlay(high, prism(rounded(self.windscreen, 0.07, n), "x", self.windscreen_from, 3), "glass", GLASS, (lambda x, y, z: (x - 0.012, y, z)) if hi else None, wall)
        k.join(g)
        if self.back_window:
            high, g = inlay(high, prism(rounded(self.back_window, 0.06, n), "x", -3, self.back_from), "glass", GLASS, (lambda x, y, z: (x + 0.012, y, z)) if hi else None, wall)
            k.join(g)
        if self.frame and self.frame_black:
            high, g = split(high, both(prism(self.frame, "y", self.wide - 0.30, 1.5)))
            k.join(tint(g, "matte", BLACK, only="body"))
        # Lamps.
        for s in (1, -1):
            m = lambda pts: [(y * s, z) for y, z in pts]
            ind = "indicatorleft" if s > 0 else "indicatorright"
            low, g = inlay(low, prism(rounded(m(self.head), 0.025, n - 1), "x", self.head_from, 3), "headlamp", HEAD_DIM, (lambda x, y, z: (x - 0.010, y * 0.992, z)) if hi else None, wall)
            g, a = split(g, prism(m(self.head_amber), "x", 1, 3))
            k.join(g).join(tint(a, ind, AMBER))
            for y, z, r in self.glasses:
                p = self.skin.front(y * s, z, -0.012)
                if hi:
                    lens(k, p, (1, 0.25 * s, 0.25), r, "headlamp", HEAD, 14, 0.25, ("metal", CHROME))
                elif r > 0.06:
                    k.box(p, (0.02, r * 1.9, r * 1.7), "headlamp", HEAD, turn=(0, -0.2, 0.25 * s))
            low, g = inlay(low, prism(rounded(m(self.lamp), 0.025, n - 1), "x", -3, self.lamp_from), "taillamp", TAIL, (lambda x, y, z: (x + 0.004, y * 0.995, z)) if hi else None, wall)
            g, a = split(g, prism(m(self.lamp_amber), "x", -3, -1))
            k.join(tint(a, ind, AMBER))
            if hi and self.lamp_white:
                g, a = split(g, prism(m(self.lamp_white), "x", -3, -1))
                k.join(tint(a, "matte", 0xdcd9d4))
            k.join(g)
        # Grille, air intake, plastic.
        for pts, deep in ((self.grille, 0.03), (self.intake, 0.05)):
            if pts:
                low, g = inlay(low, prism(rounded(pts, 0.03, n - 1), "x", 1.6, 3), "matte", BLACK, lambda x, y, z: (x - deep, y, z))
                k.join(g)
        if self.bumper:
            for a, d in (([(self.wheels_at[1] + 0.2, 0), (self.wheels_at[1] + 0.2, self.bumper), (3, self.bumper), (3, 0)], 1), ([(self.wheels_at[0] - 0.2, 0), (self.wheels_at[0] - 0.2, self.bumper + 0.03), (-3, self.bumper + 0.03), (-3, 0)], -1)):
                low, g = inlay(low, prism(a, "y", -2, 2), "matte", TRIM)
                recolour(g, "matte", TRIM)
                k.join(bend(g, lambda x, y, z: (x + 0.03 * d, y * 1.02, z)))
        if self.cladding:
            for x in self.wheels_at:
                z = self.tyre + 0.01
                R = self.arch + self.cladding
                m = 11 if hi else 7
                a0 = -0.5
                ring = [(x + R * math.cos(a0 + (math.pi - 2 * a0) * i / m), z + R * math.sin(a0 + (math.pi - 2 * a0) * i / m)) for i in range(m + 1)]
                low, g = split(low, prism(ring, "y", -2, 2))
                k.join(bend(tint(g, "matte", TRIM), lambda x, y, z: (x, y * 1.012, z)))
        if self.skirt:
            low, g = split(low, prism([(-3, 0), (3, 0), (3, self.skirt), (-3, self.skirt)], "y", -2, 2))
            k.join(tint(g, "matte", TRIM, only="body"))
        k.join(low).join(unseen(high, lw))
        self.lower, self.upper = lw, hw
        return k

    def build(self, q):
        hi = q == 2
        body = self.body(q)
        skin, top = self.skin, self.top
        if not hi:
            body = lighten(finish(body, self.floor + 0.12), self.near_body)
        wheels(body, self.wheels_at, wheel(self.tyre, self.tyre_half, q, **self.wheel_style), self.wide - self.tyre_half - 0.02, self.tyre)
        finish(body, self.floor + 0.12).occlude(0.62, reach=0.7)
        k = Kit()  # Small parts are shaded by themselves, or they would leave smears on the large panels.
        for z, wd, mat, col in self.bars:
            if hi:
                k.sweep([skin.front(y * wd, z, -0.008) for y in (-1, -0.5, 0, 0.5, 1)], 0.009, mat, col, sides=4)
            else:
                k.box(skin.front(0, z, -0.02), (0.02, wd * 1.5, 0.02), mat, col)
        if self.badge and hi:
            k.lathe([(0.05, 0), (0.05, 0.01), (0.04, 0.016), (0, 0.018)], "metal", CHROME, at=skin.front(0, self.badge, -0.004), turn=(0, math.pi / 2, 0), sides=12)
        mx, mz = self.mirror
        for s in (1, -1):
            y = top.side(mx - 0.05, mz + 0.04, s).y
            if hi:
                m = hull(((-0.09, 0.09), (-0.11, 0.11), (-0.065, 0.065)), (1, 1, 1), 0.05, 2, lambda x, y, z: (x * (1 - 0.3 * (y * s > 0)), y, z), "body", 0xffffff)
                k.join(m, at=(mx, y + 0.16 * s, mz + 0.03), turn=(0, 0, -0.2 * s))
                k.box((mx - 0.093, y + 0.165 * s, mz + 0.03), (0.012, 0.17, 0.095), "metal", 0x8fa0aa, turn=(0, 0, -0.1 * s))
                k.box((mx + 0.01, y + 0.03 * s, mz - 0.01), (0.09, 0.1, 0.05), "matte", BLACK)
            else:
                k.box((mx, y + 0.14 * s, mz + 0.03), (0.13, 0.22, 0.13), "body", 0xf4f4f4, top=(0.8, 0.9))
            if hi:
                for hx, hz in self.handles:
                    p = skin.side(hx, hz, s, 0.012)
                    k.box(p - Vector((0, 0.009 * s, 0)), (0.17, 0.012, 0.055), "matte", BLACK)
                    k.box(p + Vector((0, 0.008 * s, 0.006)), (0.15, 0.022, 0.028), "body" if self.handle_col == "body" else "matte", 0xffffff if self.handle_col == "body" else self.handle_col, bevel=0.008, steps=1)
            if self.strip and hi:
                x0, x1, z = self.strip
                m = 6
                pts = [skin.side(x0 + (x1 - x0) * i / m, z, s, 0.004) for i in range(m + 1)]
                for a, b in zip(pts, pts[1:]):
                    k.box((a + b) / 2, ((b - a).length + 0.004, 0.022, 0.045), "matte", TRIM, turn=(0, 0, math.atan2((b - a).y, (b - a).x)))
        if hi:
            if self.open_window is not None and self.open_window >= 0:
                x, y, z = self.driver_at
                steering(k, (x + 0.42, y, z + 0.52), tilt=-0.45)
                driver(k, self.driver_at, self.shirt, wheel_at=(x + 0.42, y, z + 0.52))
                for sy in (1, -1):
                    seat(k, (x - 0.02, y * sy, z), self.seat_col, high=0.55)
            z0 = self.windscreen[0][1]
            for y in (-0.5, 0.08):
                wiper(k, top, (y, z0 + 0.012), (y + 0.24, z0 + 0.085), (0.23, 0.045))
        plate(k, skin.front(0, self.plate_front, 0.012), False, q)
        plate(k, skin.back(self.plate_back_y, self.plate_back, 0.012), True, q)
        self.more(k, q)
        body.join(finish(k).occlude(0.5, reach=0.25))
        return grime(body, high=0.62, amount=self.dirt, seed=sum(map(ord, type(self).__name__)))

    # The far version.
    far_glass = None  # side glass (x, z) from the outlines of the windows, or its four corners
    far_pillar = None  # a pillar between the side windows, at this x
    far_hub = 0x7f8386
    far_rear = None  # where the back of the cabin stands, at its foot and at the roof, if not where rear() says

    def far(self):
        """60 to 90 triangles, along the same lines as the others."""
        deck, base, roof = self.deck, self.base, self.roof
        low = lambda x, t: self.side(t) * (1 - self.taper_front * smooth(0.9, self.length, x) - self.taper_back * smooth(-1.0, -self.length, x))
        zt = base + 0.95 * (roof - base)

        def width(x, z):
            if z <= deck(x) + 0.02:
                return low(x, max(0.35, (z - self.floor) / (deck(x) - self.floor) * 0.92))
            a = low(x, 0.92)
            return a + (self.cabin_side(0.92) - a) * min(1.0, (z - deck(x)) / (zt - deck(x)))
        bow = self.round_front * 1.1 if self.round_front > 0.06 else 0.0
        head, amber, lamp, amber_back = [(min(y for y, z in o), max(y for y, z in o), min(z for y, z in o), max(z for y, z in o)) for o in (self.head, self.head_amber, self.lamp, self.lamp_amber)]
        w = low(2.1, 0.7)
        h = Shell(width, head[0] / w if bow else 0.55)
        self.shell = h
        nose, tail = max(self.nose(0.3), self.nose(0.7)), min(self.tail(0.3), self.tail(0.7))
        F0, F1 = (self.nose(0.12), self.floor, bow), (nose, max(deck(nose - 0.1), head[3] + 0.02), bow)
        rear = self.far_rear or (self.rear(0.04), self.rear(0.93))
        S = (self.screen(0.04), deck(self.screen(0.04)))
        T, U = (self.screen(0.93), zt + self.roof_line(self.screen(0.93)) + 0.02), (rear[1], zt + self.roof_line(rear[1]) + 0.02)
        B1, B0 = (tail, deck(tail + 0.1)), (self.tail(0.12), self.floor)
        R = (rear[0], deck(rear[0]))
        boot = R[0] - B1[0] > 0.25
        if not boot:
            R = B1
        h.across(F0, F1, S)
        h.across(T, U)
        h.across(*([R] if boot else []), B1, B0)
        h.across(S, T, mat="glass", col=GLASS)
        g = self.back_window
        if g and not boot and g[0][1] - R[1] > 0.12:  # Painted under the back window.
            t = (g[0][1] - R[1]) / (U[1] - R[1])
            M = (U[0] + (R[0] - U[0]) * (1 - t), g[0][1])
            h.across(U, M, mat="glass", col=GLASS).across(M, R)
        else:
            h.across(U, R, mat="glass" if g else "body", col=GLASS if g else 0xffffff)
        h.side([F0, F1, S, *([R] if boot else []), B1, B0]).side([S, T, U, R])
        o = [p for win in self.windows for p in win]
        z0, z1 = min(z for x, z in o), max(z for x, z in o)
        lo, hi = [x for x, z in o if z < z0 + 0.12], [x for x, z in o if z > z1 - 0.12]
        glass = self.far_glass or [(max(lo), z0), (min(lo), z0), (min(hi), z1), (max(hi), z1)]
        h.side(glass, "glass", GLASS, 0.012)
        if self.far_pillar is not None:
            x = self.far_pillar
            h.side([(x + 0.05, z0), (x - 0.05, z0), (x - 0.05, z1), (x + 0.05, z1)], off=0.024)
        h.lamps(nose, (head[0], w * 0.99, head[2], head[3]), (max(amber[0], head[0] + 0.12), w * 0.99, head[2], head[3]), tail, (min(lamp[0], w - 0.24), w * 0.97, lamp[2], min(lamp[3], B1[1] - 0.01)), (max(lamp[0], w * 0.6), w * 0.97, max(lamp[2], amber_back[2]), min(lamp[3], amber_back[3], B1[1] - 0.01)), bow)
        if self.grille:
            (y0, z0), (y1, z1) = map(min, zip(*self.grille)), map(max, zip(*self.grille))
            h.end(nose + 0.012, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], "matte", BLACK)
        self.far_more(h)
        h.tyres(self.wheels_at, self.wide - 0.005, self.tyre, self.far_hub)
        return h.done(0.7)

    def far_more(self, h):
        pass

    def save(self, name):
        save("vehicles", name, close=self.build(2), near=self.build(1), far=self.far(), smooth=40)
