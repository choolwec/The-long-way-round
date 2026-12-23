"""High single-cab pickup with an open bed, a rack behind the cab and sacks in the back. Replaces the built-in pickup."""
from cars import *


class Pickup(Car):
    wide, floor, base, roof = 0.93, 0.40, 1.00, 1.72
    r, r_cabin = (0.09, 0.07, 0.06), (0.09, 0.11, 0.08)
    deck = curve((-2.2, 1.075), (-0.8, 1.085), (0.6, 1.085), (1.1, 1.07), (1.7, 1.03), (2.0, 0.985), (2.2, 0.94))
    nose = curve((0, 2.12), (0.25, 2.19), (0.45, 2.2), (0.55, 2.16), (1, 2.12))
    tail = curve((0, -2.17), (0.5, -2.2), (1, -2.19))
    side = curve((0, 0.86), (0.15, 0.90), (0.5, 0.925), (0.76, 0.93), (0.84, 0.92), (1, 0.90))
    round_front, round_back, taper_front, taper_back = 0.10, 0.01, 0.06, 0.02
    crown = 0.02
    screen = curve((0, 1.26), (0.12, 1.13), (0.80, 0.63), (0.91, 0.48), (1, 0.22))
    rear = curve((0, -0.76), (0.5, -0.745), (0.85, -0.70), (1, -0.58))
    roof_line = curve((-0.7, -0.02), (-0.1, 0.0), (0.5, -0.02))
    cabin_side = curve((0, 0.86), (0.15, 0.85), (0.8, 0.735), (1, 0.68))
    bow, cabin_round_back = 0.08, 0.02
    windows = [[(0.88, 1.135), (-0.22, 1.135), (-0.22, 1.60), (0.44, 1.60)], [(-0.32, 1.135), (-0.62, 1.135), (-0.60, 1.60), (-0.32, 1.60)]]
    frame_black = False
    open_window = 0
    driver_at = (0.02, -0.38, 0.66)
    shirt, seat_col = 0x6f8a5c, 0x4a4038
    windscreen = [(-0.75, 1.125), (0.75, 1.125), (0.64, 1.63), (-0.64, 1.63)]
    windscreen_from, back_from = 0.25, -0.5
    back_window = [(-0.60, 1.18), (0.60, 1.18), (0.56, 1.58), (-0.56, 1.58)]
    doors = [[(0.98, 1.05), (0.96, 0.50), (-0.27, 0.50), (-0.27, 1.65), (0.42, 1.65), (0.99, 1.10), (0.98, 1.05)]]
    bonnet = [(1.14, 0.80), (1.7, 0.78), (2.05, 0.74), (2.10, 0.4), (2.105, 0), (2.10, -0.4), (2.05, -0.74), (1.7, -0.78), (1.14, -0.80)]
    boot = [(-0.79, 1.2), (-0.79, 0.62), (0.79, 0.62), (0.79, 1.2)]
    boot_from = (-2.12,)
    flap = (-1.86, 0.80)
    wheels_at, tyre, tyre_half, arch = (-1.36, 1.36), 0.375, 0.12, 0.44
    cladding = 0.055
    wheel_style = dict(style="steel", rim=0.58, col=0xc2c5c7, dish=0.1)
    head, head_from = [(0.44, 0.765), (0.99, 0.765), (0.99, 0.935), (0.46, 0.935)], 1.93
    glasses = [(0.61, 0.85, 0.068)]
    head_amber = [(0.76, 0.6), (1.1, 0.6), (1.1, 1.0), (0.76, 1.0)]
    lamp, lamp_from = [(0.80, 0.66), (0.99, 0.66), (0.99, 0.97), (0.80, 0.97)], -2.12
    lamp_amber = [(0.5, 0.86), (1.1, 0.86), (1.1, 1.0), (0.5, 1.0)]
    lamp_white = [(0.5, 0.6), (1.1, 0.6), (1.1, 0.735), (0.5, 0.735)]
    grille = [(-0.40, 0.77), (0.40, 0.77), (0.41, 0.93), (-0.41, 0.93)]
    bars = [(0.80, 0.39, "matte", 0x6d7073), (0.85, 0.39, "metal", CHROME), (0.90, 0.39, "matte", 0x6d7073)]
    badge = 0.85
    bumper = 0.68
    plate_front, plate_back = 0.60, 0.555
    handles = [(-0.10, 0.96)]
    handle_col = TRIM
    mirror = (0.90, 1.16)
    dirt = 1.1
    grid_close = ([-1.36, -0.9, 0.0, 0.95, 1.36, 1.8], 6, 6)
    grid_near = ([-0.8, 0.9, 1.8], 2, 2)
    BED = (-2.10, -0.88, 0.74, 0.73)  # from, to, half width, floor

    def early(self, k, low, high, q):
        a, b, w, z = self.BED
        low = cut(low, Kit().box(((a + b) / 2, 0, z + 1), (b - a, w * 2, 2), "matte", 0x55585b))
        # The gap between the cab and the bed.
        gap = Kit().box((-0.80, 0, 1.3), (0.03, 3, 1.4), "matte", BLACK) if q == 2 else both(Kit().box((-0.80, 1.0, 1.3), (0.03, 0.26, 1.4), "matte", BLACK))
        low = cut(low, gap)
        return low, high

    def load(self, k, q):
        cloth = (0xd8cfb4, 0xe0dcd0, 0xcdbf9a, 0xd8d4c6)
        spots = [(-1.88, 0.40, 0.0, 0.1), (-1.88, -0.32, 0.0, -0.08), (-1.45, 0.38, 0.0, 0.05), (-1.45, -0.36, 0.0, 0.12), (-1.70, 0.05, 0.17, 0.2), (-1.32, -0.1, 0.17, -0.1)]
        for i, (x, y, h, a) in enumerate(spots):
            c = shade(cloth[i % 4], 1.0)
            if q == 2:
                s = hull(((-0.20, 0.20), (-0.33, 0.33), (0, 0.18)), (1, 3, 1), (0.08, 0.08, 0.08), 2, lambda x, y, z: (x * (1 - 0.12 * (abs(y) / 0.33) ** 3), y, z * (1 - 0.35 * (abs(y) / 0.33) ** 4)), "matte", c)
                k.join(s, at=(x, y, self.BED[3] + h), turn=(0, 0, a))
            elif i in (0, 3, 4, 5):
                k.box((x, y, self.BED[3] + h + 0.09), (0.38, 0.62, 0.18), "matte", c, turn=(0, 0, a), top=(0.8, 0.85))

    def rack(self, k, q):
        n = 8 if q == 2 else 4
        r = 0.024
        x = -0.90
        if q == 2:
            k.sweep([(x, -0.70, 1.08), (x, -0.70, 1.62), (x, -0.66, 1.70), (x, -0.58, 1.74), (x, 0.58, 1.74), (x, 0.66, 1.70), (x, 0.70, 1.62), (x, 0.70, 1.08)], r, "matte", BLACK, sides=n)
            for y in (-0.36, 0.0, 0.36):
                k.tube((x, y, 1.12), (x, y, 1.74), 0.014, "matte", BLACK, sides=6)
            k.tube((x, -0.7, 1.12), (x, 0.7, 1.12), 0.018, "matte", BLACK, sides=6)
            for s in (1, -1):
                k.tube((x, 0.70 * s, 1.58), (-1.40, 0.72 * s, 1.09), 0.018, "matte", BLACK, sides=6)
        else:
            k.box((x, 0, 1.73), (0.045, 1.4, 0.045), "matte", BLACK)
            for s in (1, -1):
                k.box((x, 0.69 * s, 1.40), (0.045, 0.045, 0.64), "matte", BLACK)

    def more(self, k, q):
        self.load(k, q)
        self.rack(k, q)
        if q != 2:
            k.box((2.235, 0, 0.74), (0.04, 0.9, 0.05), "matte", BLACK)
            return
        # Bull bar.
        for s in (1, -1):
            k.sweep([(2.17, 0.42 * s, 0.50), (2.27, 0.42 * s, 0.62), (2.26, 0.40 * s, 0.90), (2.22, 0.34 * s, 0.98), (2.21, 0, 0.99)], 0.026, "matte", BLACK, sides=7)
            k.box((-1.86, 0.80 * s, 0.33), (0.02, 0.22, 0.30), "matte", BLACK)  # Mud flaps.
            k.box((0.32, 0.90 * s, 0.42), (1.25, 0.16, 0.035), "metal", 0x55595c, bevel=0.012, steps=1)  # Steps.
        k.sweep([(2.265, -0.41, 0.74), (2.275, 0, 0.74), (2.265, 0.41, 0.74)], 0.022, "matte", BLACK, sides=6)
        k.box(self.skin.back(0, 0.95, 0.008), (0.03, 0.26, 0.05), "matte", BLACK, bevel=0.008, steps=1)
        # Ribs on the floor and the tops of the bed walls.
        a, b, w, z = self.BED
        for i in range(5):
            k.box(((a + b) / 2, -0.56 + 0.28 * i, z + 0.006), (b - a - 0.04, 0.09, 0.014), "matte", 0x5c5f62)
        for s in (1, -1):
            k.box((-1.49, 0.80 * s, 1.105), (1.28, 0.07, 0.02), "matte", TRIM, bevel=0.007, steps=1)
        k.box((-2.13, 0, 1.10), (0.06, 1.5, 0.02), "matte", TRIM, bevel=0.007, steps=1)
        k.sweep([self.top.side(0.98, 1.06, -1, 0.0), (0.88, -0.86, 1.5), (0.78, -0.88, 1.9)], [0.008, 0.005, 0.003], "matte", BLACK, sides=4)

    def far_more(self, h):
        a, b, w, z = self.BED
        h.k.face([(a, -w, 1.10), (b, -w, 1.10), (b, w, 1.10), (a, w, 1.10)], "matte", 0x4a4743)
        h.lid(-1.98, -1.22, 1.15, 1.06, 1.22, "matte", 0xc4bb9f, top=(0.8, 0.8))


if __name__ == "__main__":
    Pickup().save("pickup")
