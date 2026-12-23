"""Recent double-cab pickup with a hard canopy over the bed. A variant of the pickup."""
from cars import *


class DoubleCab(Car):
    wide, floor, base, roof = 0.94, 0.42, 1.03, 1.78
    r, r_cabin = (0.12, 0.10, 0.08), (0.10, 0.12, 0.09)
    deck = curve((-2.2, 1.12), (-1.0, 1.13), (0.6, 1.10), (1.1, 1.085), (1.7, 1.04), (2.0, 0.99), (2.2, 0.92))
    nose = curve((0, 2.06), (0.25, 2.17), (0.45, 2.20), (0.65, 2.18), (1, 2.10))
    tail = curve((0, -2.12), (0.4, -2.16), (0.9, -2.14), (1, -2.12))
    side = curve((0, 0.86), (0.15, 0.91), (0.45, 0.925), (0.74, 0.945), (0.82, 0.93), (1, 0.90))
    round_front, round_back, taper_front, taper_back = 0.17, 0.03, 0.08, 0.03
    screen = curve((0, 1.32), (0.12, 1.19), (0.80, 0.66), (0.91, 0.50), (1, 0.22))
    rear = curve((0, -1.00), (0.5, -0.97), (0.85, -0.92), (1, -0.78))
    roof_line = curve((-0.9, -0.03), (-0.2, 0.0), (0.5, -0.02))
    cabin_side = curve((0, 0.865), (0.15, 0.85), (0.8, 0.735), (1, 0.68))
    bow, cabin_round_back = 0.11, 0.02
    windows = [[(0.92, 1.155), (0.10, 1.155), (0.10, 1.645), (0.47, 1.645)], [(-0.01, 1.155), (-0.78, 1.165), (-0.74, 1.63), (-0.01, 1.645)]]
    frame = [(1.0, 1.13), (-0.85, 1.14), (-0.80, 1.655), (0.05, 1.67), (0.40, 1.66)]
    open_window = -1
    windscreen = [(-0.75, 1.15), (0.75, 1.15), (0.64, 1.685), (-0.64, 1.685)]
    windscreen_from, back_from = 0.25, -0.75
    back_window = []
    doors = [[(1.02, 1.08), (1.0, 0.52), (0.045, 0.52), (0.045, 1.70), (0.44, 1.70), (1.04, 1.12), (1.02, 1.08)], [(0.045, 0.52), (-0.78, 0.52), (-0.88, 0.66), (-0.88, 1.68), (0.045, 1.70)]]
    bonnet = [(1.20, 0.80), (1.7, 0.77), (2.0, 0.70), (2.07, 0.4), (2.09, 0), (2.07, -0.4), (2.0, -0.70), (1.7, -0.77), (1.20, -0.80)]
    boot = [(-0.79, 1.3), (-0.79, 0.68), (0.79, 0.68), (0.79, 1.3)]
    boot_from = (-2.05,)
    flap = (-1.86, 0.88)
    wheels_at, tyre, tyre_half, arch = (-1.38, 1.38), 0.39, 0.125, 0.45
    cladding = 0.05
    skirt = 0.53
    wheel_style = dict(style="alloy", rim=0.66, spokes=6, col=0xa4a8ac)
    head, head_from = [(0.45, 0.82), (0.99, 0.84), (0.99, 1.0), (0.80, 0.985), (0.47, 0.93)], 1.84
    glasses = [(0.66, 0.90, 0.056), (0.54, 0.88, 0.036)]
    head_amber = [(0.785, 0.6), (1.1, 0.6), (1.1, 1.1), (0.80, 1.1)]
    lamp, lamp_from = [(0.80, 0.72), (0.99, 0.72), (0.99, 1.06), (0.80, 1.06)], -2.05
    lamp_amber = [(0.5, 0.86), (1.1, 0.86), (1.1, 0.95), (0.5, 0.95)]
    lamp_white = [(0.5, 0.6), (1.1, 0.6), (1.1, 0.80), (0.5, 0.80)]
    grille = [(-0.38, 0.70), (0.38, 0.70), (0.42, 0.82), (0.40, 0.95), (-0.40, 0.95), (-0.42, 0.82)]
    bars = [(0.77, 0.36, "matte", 0x5a5e61), (0.84, 0.40, "metal", CHROME), (0.90, 0.38, "metal", CHROME)]
    badge = 0.87
    intake = [(-0.55, 0.50), (0.55, 0.50), (0.50, 0.62), (-0.50, 0.62)]
    plate_front, plate_back = 0.64, 0.585
    handles = [(0.16, 0.99), (-0.76, 1.0)]
    mirror = (0.96, 1.20)
    dirt = 0.8
    grid_close = ([-1.38, -0.9, 0.0, 0.95, 1.38, 1.7, 1.95], 6, 6)

    def early(self, k, low, high, q):
        low = cut(low, Kit().box((-1.04, 0, 1.5), (0.03, 3, 1.75), "matte", BLACK))
        # The canopy, with glass on three sides.
        hi, n = q == 2, 3 if q == 2 else 0

        def bend_(x, y, z):
            t = (z - 1.06) / 0.72
            w = 0.90 - 0.15 * t * t - 0.02 * t
            return x + 0.07 * t * (x < -1.6), y / 0.9 * w, z + (0.03 * (1 - (y / 0.9) ** 2)) * t
        c = hull(((-2.13, -1.06), (-0.9, 0.9), (1.06, 1.78)), (2, 6, 4) if hi else (1, 2, 1), (0.05, 0.10, 0.08), 3 if hi else 1, bend_)
        self.canopy = Skin(c)
        wall = ("matte", BLACK) if hi else None
        c, g = inlay(c, prism(rounded([(-1.98, 1.20), (-1.18, 1.20), (-1.18, 1.60), (-1.94, 1.60)], 0.06, n), "y", -2, 2), "glass", GLASS, (lambda x, y, z: (x, y * 0.985, z)) if hi else None, wall)
        k.join(g)
        c, g = inlay(c, prism(rounded([(-0.70, 1.18), (0.70, 1.18), (0.62, 1.60), (-0.62, 1.60)], 0.08, n), "x", -4, -1.9), "glass", GLASS, (lambda x, y, z: (x + 0.012, y, z)) if hi else None, wall)
        k.join(g).join(c)
        return low, high

    def more(self, k, q):
        hi = q == 2
        for s in (1, -1):
            if hi:
                k.sweep([self.canopy.top(x, 0.60 * s, h) for x, h in ((-2.0, 0.0), (-1.93, 0.05), (-1.25, 0.05), (-1.18, 0.0))], 0.016, "metal", 0x8d9194, sides=6)
                k.sweep([(0.98, 0.955 * s, 0.50), (0.90, 1.0 * s, 0.47), (-0.80, 1.0 * s, 0.47), (-0.88, 0.955 * s, 0.50)], 0.035, "metal", 0x9a9ea1, sides=8)
                lens(k, self.skin.front(0.70 * s, 0.60, -0.002), (1, 0.4 * s, 0), 0.052, "headlamp", 0xdfe3e4, 12, 0.2, ("matte", BLACK))
                k.box((-1.88, 0.83 * s, 0.36), (0.02, 0.2, 0.28), "matte", BLACK)
            else:
                k.box((0.05, 0.98 * s, 0.48), (1.8, 0.07, 0.06), "metal", 0x9a9ea1)
        k.box((-2.17, 0, 0.55), (0.12, 1.62, 0.13), "matte", TRIM, bevel=0.02 if hi else 0, steps=1)
        if hi:
            k.box((-2.235, 0, 0.60), (0.02, 0.5, 0.02), "metal", CHROME)
            k.box(self.skin.back(0, 1.02, 0.008), (0.03, 0.30, 0.05), "matte", BLACK, bevel=0.008, steps=1)
            k.box((-2.11, 0, 1.70), (0.04, 0.34, 0.03), "taillamp", TAIL)
            k.box(self.canopy.back(0, 1.16, 0.01), (0.03, 0.10, 0.05), "metal", CHROME, bevel=0.008, steps=1)
            p = self.top.top(-0.55, 0)
            k.sweep([p, p + Vector((-0.20, 0, 0.18))], [0.007, 0.003], "matte", BLACK, sides=4)
    far_grid = ([0.95], 2, 1)

    def far_more(self, k):
        k.box((-1.60, 0, 1.42), (1.05, 1.62, 0.72), "body", 0xffffff, top=(0.92, 0.86))
        for s in (1, -1):
            p = [(-2.0, 0.80 * s, 1.24), (-1.2, 0.80 * s, 1.24), (-1.2, 0.755 * s, 1.60), (-1.95, 0.755 * s, 1.60)]
            k.face(p if s < 0 else p[::-1], "glass", GLASS)
        k.face([(-2.13, 0.68, 1.24), (-2.13, -0.68, 1.24), (-2.10, -0.60, 1.60), (-2.10, 0.60, 1.60)], "glass", GLASS)


if __name__ == "__main__":
    DoubleCab().save("pickup_2")
