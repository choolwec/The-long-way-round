"""Plain four-door saloon of the late nineties, which is also the town's taxi. Replaces the built-in saloon."""
from cars import *


class Saloon(Car):
    roof, r = 1.44, (0.11, 0.09, 0.06)
    deck = curve((-2.2, 0.93), (-1.98, 0.975), (-1.4, 0.985), (-0.6, 0.95), (0.8, 0.92), (1.1, 0.905), (1.7, 0.845), (2.0, 0.79), (2.2, 0.73))
    nose = curve((0, 2.10), (0.3, 2.19), (0.52, 2.2), (0.62, 2.17), (1, 2.10))
    tail = curve((0, -2.06), (0.3, -2.18), (0.5, -2.2), (0.58, -2.17), (1, -2.09))
    side = curve((0, 0.80), (0.12, 0.845), (0.45, 0.875), (0.66, 0.885), (0.74, 0.872), (1, 0.845))
    round_front, round_back, taper_front, taper_back = 0.15, 0.10, 0.08, 0.06
    screen = curve((0, 1.20), (0.12, 1.06), (0.78, 0.42), (0.9, 0.26), (1, 0.02))
    rear = curve((0, -1.68), (0.12, -1.54), (0.76, -1.03), (0.9, -0.90), (1, -0.66))
    roof_line = curve((-1.0, -0.03), (-0.4, 0.0), (0.3, -0.02))
    cabin_side = curve((0, 0.80), (0.15, 0.785), (0.8, 0.655), (1, 0.60))
    windows = [[(0.76, 0.975), (-0.02, 0.975), (-0.02, 1.345), (0.23, 1.345)], [(-0.12, 0.975), (-0.92, 0.975), (-0.80, 1.335), (-0.12, 1.345)], [(-0.99, 0.985), (-1.24, 1.0), (-1.02, 1.25), (-0.89, 1.30)]]
    frame_black = False
    open_window = -1
    windscreen = [(-0.70, 0.955), (0.70, 0.955), (0.57, 1.365), (-0.57, 1.365)]
    windscreen_from, back_from = 0.05, -0.75
    back_window = [(-0.67, 1.02), (0.67, 1.02), (0.55, 1.345), (-0.55, 1.345)]
    doors = [[(1.05, 0.91), (1.03, 0.30), (-0.07, 0.30), (-0.07, 1.385), (0.21, 1.385), (0.88, 0.955), (1.05, 0.91)], [(-0.07, 0.30), (-0.86, 0.30), (-1.05, 0.60), (-1.03, 0.94), (-0.85, 1.38), (-0.07, 1.385)]]
    bonnet = [(1.12, 0.74), (1.65, 0.72), (2.0, 0.67), (2.07, 0.35), (2.08, 0), (2.07, -0.35), (2.0, -0.67), (1.65, -0.72), (1.12, -0.74)]
    boot = [(-0.70, 1.2), (-0.68, 0.66), (-0.55, 0.62), (0.55, 0.62), (0.68, 0.66), (0.70, 1.2)]
    boot_from = (-1.62,)
    flap = (-1.58, 0.72)
    head = [(0.40, 0.605), (0.95, 0.605), (0.95, 0.76), (0.42, 0.765)]
    glasses = [(0.60, 0.685, 0.062)]
    head_amber = [(0.735, 0.5), (1.0, 0.5), (1.0, 0.8), (0.735, 0.8)]
    lamp = [(0.38, 0.70), (0.99, 0.70), (0.99, 0.885), (0.40, 0.885)]
    lamp_amber = [(0.55, 0.80), (1.0, 0.80), (1.0, 0.9), (0.55, 0.9)]
    lamp_white = [(0.3, 0.6), (0.55, 0.6), (0.55, 0.80), (0.3, 0.80)]
    grille = [(-0.34, 0.625), (0.34, 0.625), (0.36, 0.755), (-0.36, 0.755)]
    bars = [(0.66, 0.33, "metal", STEEL), (0.69, 0.33, "metal", STEEL), (0.72, 0.33, "metal", CHROME)]
    badge = 0.69
    intake = [(-0.52, 0.29), (0.52, 0.29), (0.48, 0.38), (-0.48, 0.38)]
    skirt = 0.26
    plate_front, plate_back = 0.47, 0.60
    strip = (-1.0, 0.98, 0.555)
    handles = [(0.10, 0.80), (-0.86, 0.81)]
    handle_col = TRIM
    far_pillar = -0.07
    mirror = (0.80, 0.99)
    wheel_style = dict(style="cover", rim=0.66, spokes=9, col=0xb4b8bb)

    def more(self, k, q):
        nose, tail = self.skin.front(0, 0.5), self.skin.back(0, 0.5)
        if q != 2:
            for s in (1, -1):
                k.box((0, 0.882 * s, 0.555), (1.95, 0.01, 0.045), "matte", TRIM)
            return
        # Dark strips along both bumpers, and a chrome line under the windows.
        for get, ys in ((self.skin.front, (0.76, 0.6, 0.4)), (self.skin.front, (-0.4, -0.6, -0.76)), (self.skin.back, (0.78, 0.55, 0.3)), (self.skin.back, (-0.3, -0.55, -0.78))):
            k.sweep([get(y, 0.525, 0.002) for y in ys], 0.022, "matte", TRIM, sides=5)
        k.box(self.skin.back(0, 0.92, 0.004), (0.02, 0.5, 0.035), "metal", CHROME, bevel=0.006, steps=1)
        k.box(self.top.top(-1.36, 0, 0.0), (0.04, 0.3, 0.03), "taillamp", TAIL)
        k.tube((-2.19, 0.45, 0.27), (-2.02, 0.45, 0.27), 0.026, "metal", STEEL, sides=10)
        k.sweep([self.top.top(-0.55, 0.35), self.top.top(-0.55, 0.35) + Vector((-0.3, 0, 0.16))], [0.006, 0.003], "matte", BLACK, sides=4)
        # Rain gutters along the roof.
        for s in (1, -1):
            p = [self.top.top(x, 0.565 * s, 0.002) for x in (0.12, -0.2, -0.55, -0.85)]
            k.sweep(p, 0.008, "matte", TRIM, sides=4)


if __name__ == "__main__":
    Saloon().save("saloon")
