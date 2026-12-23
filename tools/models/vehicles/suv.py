"""Large family four-by-four with a spare wheel on the back door and roof rails. Replaces the built-in suv."""
from cars import *


class Suv(Car):
    wide, floor, base, roof = 0.93, 0.40, 1.05, 1.80
    r, r_cabin = (0.11, 0.09, 0.07), (0.12, 0.11, 0.08)
    deck = curve((-2.2, 1.11), (-1.0, 1.125), (0.6, 1.12), (1.1, 1.10), (1.7, 1.055), (2.0, 1.00), (2.2, 0.93))
    nose = curve((0, 2.08), (0.25, 2.18), (0.45, 2.2), (0.58, 2.17), (1, 2.10))
    tail = curve((0, -1.98), (0.25, -2.06), (0.42, -2.07), (0.5, -2.04), (1, -2.02))
    side = curve((0, 0.86), (0.15, 0.905), (0.5, 0.925), (0.74, 0.935), (0.82, 0.92), (1, 0.895))
    round_front, round_back, taper_front, taper_back = 0.14, 0.06, 0.08, 0.03
    crown = 0.03
    screen = curve((0, 1.24), (0.10, 1.14), (0.80, 0.60), (0.91, 0.44), (1, 0.16))
    rear = curve((0, -2.01), (0.5, -1.97), (0.85, -1.90), (1, -1.76))
    roof_line = curve((-1.9, -0.04), (-1.0, 0.0), (0.0, 0.0), (0.5, -0.025))
    cabin_side = curve((0, 0.865), (0.12, 0.855), (0.8, 0.755), (1, 0.70))
    bow, cabin_round_back = 0.10, 0.05
    windows = [[(0.88, 1.18), (0.02, 1.18), (0.02, 1.66), (0.44, 1.66)], [(-0.10, 1.18), (-0.92, 1.18), (-0.92, 1.66), (-0.10, 1.66)], [(-1.03, 1.18), (-1.76, 1.19), (-1.70, 1.655), (-1.03, 1.66)]]
    frame = [(0.95, 1.155), (-1.82, 1.165), (-1.755, 1.68), (0.0, 1.685), (0.36, 1.675)]
    open_window = -1
    windscreen = [(-0.75, 1.17), (0.75, 1.17), (0.655, 1.695), (-0.655, 1.695)]
    windscreen_from, back_from = 0.25, -1.7
    back_window = [(-0.62, 1.22), (0.62, 1.22), (0.57, 1.62), (-0.57, 1.62)]
    doors = [[(0.98, 1.08), (0.96, 0.50), (-0.04, 0.50), (-0.04, 1.71), (0.40, 1.71), (0.99, 1.14), (0.98, 1.08)], [(-0.04, 0.50), (-0.82, 0.50), (-0.98, 0.80), (-0.98, 1.71), (-0.04, 1.71)]]
    bonnet = [(1.14, 0.80), (1.7, 0.77), (2.0, 0.72), (2.08, 0.4), (2.10, 0), (2.08, -0.4), (2.0, -0.72), (1.7, -0.77), (1.14, -0.80)]
    boot = [(-0.74, 1.12), (-0.74, 0.63), (0.74, 0.63), (0.74, 1.12), (0.66, 1.70), (-0.66, 1.70), (-0.74, 1.12)]
    boot_from = (-1.95, -1.75)
    flap = (-1.72, 0.86)
    wheels_at, tyre, tyre_half, arch = (-1.36, 1.36), 0.375, 0.12, 0.435
    cladding = 0.05
    skirt = 0.52
    wheel_style = dict(style="alloy", rim=0.64, spokes=6, col=0xb4b8bb)
    head, head_from = [(0.42, 0.79), (0.99, 0.79), (0.99, 0.965), (0.44, 0.955)], 1.90
    glasses = [(0.62, 0.875, 0.066), (0.49, 0.875, 0.045)]
    head_amber = [(0.765, 0.6), (1.1, 0.6), (1.1, 1.1), (0.765, 1.1)]
    lamp, lamp_from = [(0.77, 0.72), (0.99, 0.72), (0.99, 1.08), (0.77, 1.08)], -1.93
    lamp_amber = [(0.5, 0.93), (1.1, 0.93), (1.1, 1.01), (0.5, 1.01)]
    lamp_white = [(0.5, 0.6), (1.1, 0.6), (1.1, 0.80), (0.5, 0.80)]
    grille = [(-0.38, 0.78), (0.38, 0.78), (0.40, 0.955), (-0.40, 0.955)]
    bars = [(0.815, 0.37, "metal", 0x9ea2a5), (0.867, 0.37, "metal", 0x9ea2a5), (0.92, 0.37, "metal", 0x9ea2a5)]
    badge = 0.867
    intake = [(-0.50, 0.50), (0.50, 0.50), (0.54, 0.62), (-0.54, 0.62)]
    plate_front, plate_back = 0.70, 0.60
    plate_back_y = 0.5
    handles = [(0.10, 0.99), (-0.84, 0.99)]
    mirror = (0.90, 1.21)
    seat_col = 0x5a5046
    grid_close = ([-1.75, -1.36, -0.9, -0.1, 0.9, 1.36, 1.7, 1.95], 6, 6)
    dirt = 1.0

    def more(self, k, q):
        # The spare wheel in its hard cover.
        n = 24 if q == 2 else 10
        x = self.skin.back(0, 0.95).x
        turn, at = (0, -math.pi / 2, 0), (x, -0.12, 0.99)
        if q == 2:
            k.lathe([(0.30, -0.03), (0.345, 0.0), (0.36, 0.05), (0.36, 0.12), (0.335, 0.165), (0.28, 0.175)], "matte", TRIM, at=at, turn=turn, sides=n)
            k.lathe([(0.28, 0.175), (0.24, 0.185), (0, 0.19)], "body", 0xf2f2f2, at=at, turn=turn, sides=n)
        else:
            k.lathe([(0.36, 0.0), (0.35, 0.15), (0.28, 0.175)], "matte", TRIM, at=at, turn=turn, sides=n)
            k.lathe([(0.28, 0.175), (0, 0.18)], "body", 0xf2f2f2, at=at, turn=turn, sides=n)
        for s in (1, -1):
            pts = [self.top.top(x, 0.62 * s, 0.05) for x in (0.10, -0.5, -1.1, -1.62)]
            if q == 2:
                ends = [self.top.top(0.22, 0.62 * s, 0.0), *pts, self.top.top(-1.74, 0.62 * s, 0.0)]
                k.sweep(ends, 0.019, "metal", 0x8d9194, sides=6)
                for x in (-0.5, -1.1):
                    p = self.top.top(x, 0.62 * s, 0.02)
                    k.box(p, (0.07, 0.035, 0.06), "matte", BLACK)
                k.box((-0.0, 0.93 * s, 0.445), (1.75, 0.15, 0.04), "metal", 0x707477, bevel=0.014, steps=1)
                lens(k, self.skin.front(0.68 * s, 0.56, -0.002), (1, 0.4 * s, 0), 0.05, "headlamp", 0xdfe3e4, 12, 0.2, ("matte", BLACK))
                k.box((-1.86, 0.83 * s, 0.34), (0.02, 0.2, 0.26), "matte", BLACK)
            else:
                k.box((pts[0] + pts[-1]) / 2, (1.8, 0.035, 0.035), "metal", 0x8d9194)
        if q != 2:
            return
        for x in (-0.35, -1.25):  # Bars across the roof.
            a, b = self.top.top(x, 0.62, 0.05), self.top.top(x, -0.62, 0.05)
            k.sweep([a, (x, 0, a.z + 0.02), b], 0.015, "metal", 0x8d9194, sides=6)
        k.box(self.top.top(-1.80, 0, 0.0), (0.05, 0.42, 0.035), "taillamp", TAIL)
        k.box((-2.07, 0, 0.47), (0.1, 1.4, 0.09), "matte", TRIM, bevel=0.02, steps=1)
        k.tube((-2.12, -0.5, 0.40), (-1.95, -0.5, 0.40), 0.03, "metal", STEEL, sides=10)
        k.sweep([self.top.side(0.98, 1.12, 1, 0.0), (0.82, 0.90, 1.55), (0.70, 0.91, 1.95)], [0.008, 0.005, 0.003], "matte", BLACK, sides=4)

    far_pillar = -0.97

    def far_more(self, h):
        h.end([-2.16] * 6, [(-0.12 + 0.38 * math.cos(i / 6 * math.tau), 0.99 + 0.38 * math.sin(i / 6 * math.tau)) for i in range(6)], "matte", TRIM)


if __name__ == "__main__":
    Suv().save("suv")
