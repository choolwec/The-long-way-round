"""Square three-door hatchback from the eighties, still going. A variant of the hatch."""
from cars import *


class OldHatch(Car):
    wide, floor, base, roof = 0.86, 0.20, 0.82, 1.43
    r, r_cabin = (0.07, 0.06, 0.05), (0.07, 0.07, 0.06)
    deck = curve((-2.2, 0.86), (-1.8, 0.895), (0.8, 0.885), (1.2, 0.87), (1.9, 0.81), (2.2, 0.775))
    nose = curve((0, 2.10), (0.35, 2.18), (0.55, 2.20), (0.7, 2.19), (1, 2.14))
    tail = curve((0, -2.08), (0.35, -2.18), (0.55, -2.2), (1, -2.13))
    side = curve((0, 0.80), (0.15, 0.835), (0.5, 0.855), (0.72, 0.865), (0.80, 0.85), (1, 0.825))
    round_front, round_back, taper_front, taper_back = 0.07, 0.05, 0.045, 0.045
    crown = 0.012
    screen = curve((0, 1.17), (0.12, 1.07), (0.80, 0.50), (0.92, 0.37), (1, 0.16))
    rear = curve((0, -2.05), (0.15, -2.00), (0.80, -1.60), (0.92, -1.50), (1, -1.30))
    roof_line = curve((-1.6, -0.03), (-0.6, 0.0), (0.4, -0.01))
    bow, cabin_round_back = 0.05, 0.03
    cabin_side = curve((0, 0.80), (0.15, 0.785), (0.8, 0.68), (1, 0.64))
    windows = [[(0.82, 0.945), (-0.36, 0.945), (-0.36, 1.345), (0.29, 1.345)], [(-0.46, 0.945), (-1.58, 0.955), (-1.34, 1.33), (-0.46, 1.345)]]
    frame_black = False
    open_window = 0
    windscreen = [(-0.70, 0.93), (0.70, 0.93), (0.615, 1.355), (-0.615, 1.355)]
    windscreen_from, back_from = 0.2, -1.3
    back_window = [(-0.66, 1.0), (0.66, 1.0), (0.59, 1.32), (-0.59, 1.32)]
    doors = [[(1.02, 0.87), (1.00, 0.30), (-0.41, 0.30), (-0.41, 1.385), (0.30, 1.385), (0.94, 0.92), (1.02, 0.87)]]
    bonnet = [(1.10, 0.72), (2.06, 0.70), (2.09, 0.35), (2.10, 0), (2.09, -0.35), (2.06, -0.70), (1.10, -0.72)]
    boot = [(-0.70, 0.90), (-0.70, 0.56), (0.70, 0.56), (0.70, 0.90), (0.62, 1.37), (-0.62, 1.37), (-0.70, 0.90)]
    flap = (-1.70, 0.66)
    wheels_at, tyre, tyre_half, arch = (-1.36, 1.40), 0.295, 0.085, 0.345
    wheel_style = dict(style="steel", rim=0.62, col=0xb4b7b9, dish=0.1)
    head, head_from = [(0.46, 0.575), (0.95, 0.575), (0.95, 0.735), (0.46, 0.735)], 1.96
    glasses = [(0.585, 0.655, 0.068)]
    head_amber = [(0.70, 0.5), (1.0, 0.5), (1.0, 0.8), (0.70, 0.8)]
    lamp, lamp_from = [(0.58, 0.60), (0.95, 0.60), (0.95, 0.80), (0.58, 0.80)], -2.08
    lamp_amber = [(0.5, 0.735), (1.0, 0.735), (1.0, 0.9), (0.5, 0.9)]
    lamp_white = [(0.5, 0.5), (0.65, 0.5), (0.65, 0.735), (0.5, 0.735)]
    grille = [(-0.44, 0.575), (0.44, 0.575), (0.44, 0.735), (-0.44, 0.735)]
    bars = [(0.605, 0.43, "matte", 0x5a5e61), (0.64, 0.43, "matte", 0x5a5e61), (0.675, 0.43, "matte", 0x5a5e61), (0.71, 0.43, "matte", 0x5a5e61)]
    badge = 0.655
    bumper = 0.50
    plate_front, plate_back = 0.42, 0.68
    strip = (-0.98, 0.98, 0.56)
    handles = [(-0.26, 0.78)]
    handle_col = TRIM
    mirror = (0.86, 0.96)
    shirt = 0xb5543c
    driver_at = (0.14, -0.36, 0.48)
    dirt = 1.2
    far_pillar = -0.41

    def more(self, k, q):
        if q != 2:
            for s in (1, -1):
                p, r = self.skin.side(-0.95, 0.56, s, 0.01), self.skin.side(0.95, 0.56, s, 0.01)
                k.box((p + r) / 2, (1.9, 0.012, 0.045), "matte", TRIM)
            return
        k.tube((-2.24, 0.42, 0.25), (-2.02, 0.42, 0.25), 0.024, "metal", 0x6a5a4c, sides=10)
        k.sweep([self.skin.top(1.05, -0.70), self.skin.top(1.05, -0.70) + Vector((-0.10, 0, 0.35)), self.skin.top(1.05, -0.70) + Vector((-0.22, 0, 0.72))], [0.007, 0.005, 0.003], "metal", CHROME, sides=4)
        k.sweep([self.top.back(0.0, 1.02, 0.008), self.top.back(0.22, 1.03, 0.014), self.top.back(0.42, 1.08, 0.012)], 0.009, "matte", BLACK, sides=4)
        k.box(self.skin.back(0, 0.83, 0.006), (0.025, 0.22, 0.04), "matte", BLACK, bevel=0.008, steps=1)
        for s in (1, -1):
            p = [self.top.top(x, 0.61 * s, 0.003) for x in (0.18, -0.4, -1.0, -1.30)]
            k.sweep(p, 0.008, "matte", TRIM, sides=4)


if __name__ == "__main__":
    OldHatch().save("hatch_2")
