"""Old upright expedition four-by-four with flat panels, a roof rack and a spare wheel on the back. A variant of the suv."""
from cars import *


class OldSuv(Car):
    wide, floor, base, roof = 0.90, 0.46, 1.12, 1.92
    r, r_cabin = (0.05, 0.05, 0.04), (0.05, 0.06, 0.05)
    deck = curve((-2.2, 1.16), (0.7, 1.16), (0.9, 1.15), (1.5, 1.135), (2.1, 1.11), (2.2, 1.105))
    nose = curve((0, 2.12), (0.5, 2.12), (1, 2.12))
    tail = curve((0, -2.04), (1, -2.04))
    side = curve((0, 0.87), (0.4, 0.885), (0.80, 0.90), (0.88, 0.885), (1, 0.865))
    round_front, round_back, taper_front, taper_back = 0.02, 0.0, 0.02, 0.0
    crown = 0.01
    screen = curve((0, 0.96), (0.14, 0.93), (0.86, 0.74), (0.94, 0.71), (1, 0.62))
    rear = curve((0, -2.02), (0.5, -1.995), (0.9, -1.96), (1, -1.92))
    roof_line = curve((-1.9, -0.01), (-0.6, 0.0), (0.7, -0.01))
    bow, cabin_round_back = 0.02, 0.0
    cabin_side = curve((0, 0.86), (0.5, 0.82), (0.9, 0.785), (1, 0.77))
    windows = [[(0.76, 1.20), (-0.10, 1.20), (-0.10, 1.74), (0.62, 1.74)], [(-0.22, 1.20), (-0.98, 1.20), (-0.98, 1.74), (-0.22, 1.74)], [(-1.10, 1.20), (-1.86, 1.20), (-1.84, 1.74), (-1.10, 1.74)]]
    frame_black = False
    open_window = 0
    shirt = 0xbfa878
    driver_at = (0.16, -0.40, 0.86)
    windscreen = [(-0.76, 1.22), (0.76, 1.22), (0.71, 1.76), (-0.71, 1.76)]
    windscreen_from, back_from = 0.55, -1.88
    back_window = [(-0.62, 1.26), (0.62, 1.26), (0.60, 1.70), (-0.60, 1.70)]
    doors = [[(0.86, 1.16), (0.84, 0.54), (-0.16, 0.54), (-0.16, 1.79), (0.64, 1.79), (0.84, 1.20), (0.86, 1.16)], [(-0.16, 0.54), (-0.84, 0.54), (-1.04, 0.90), (-1.04, 1.79), (-0.16, 1.79)]]
    bonnet = [(0.98, 0.70), (2.06, 0.69), (2.06, -0.69), (0.98, -0.70)]
    boot = [(-0.60, 0.56), (-0.60, 1.79), (0.60, 1.79), (0.60, 0.56)]
    boot_from = (-1.96, -1.90)
    flap = (-1.72, 0.92)
    wheels_at, tyre, tyre_half, arch = (-1.34, 1.40), 0.395, 0.115, 0.46
    cladding = 0.045
    wheel_style = dict(style="steel", rim=0.56, col=0xd8d4c6, dish=0.0)
    head, head_from = [(0.55, 0.80), (0.86, 0.80), (0.86, 1.00), (0.55, 1.00)], 2.04
    glasses = [(0.665, 0.90, 0.088)]
    head_amber = [(0.775, 0.5), (1.1, 0.5), (1.1, 1.1), (0.775, 1.1)]
    lamp, lamp_from = [(0.66, 0.70), (0.86, 0.70), (0.86, 1.06), (0.66, 1.06)], -1.99
    lamp_amber = [(0.5, 0.93), (1.1, 0.93), (1.1, 1.1), (0.5, 1.1)]
    lamp_white = [(0.5, 0.6), (1.1, 0.6), (1.1, 0.79), (0.5, 0.79)]
    grille = [(-0.46, 0.76), (0.46, 0.76), (0.46, 1.02), (-0.46, 1.02)]
    bars = [(0.80, 0.44, "matte", 0x8a8e90), (0.85, 0.44, "matte", 0x8a8e90), (0.90, 0.44, "matte", 0x8a8e90), (0.95, 0.44, "matte", 0x8a8e90), (1.0, 0.44, "matte", 0x8a8e90)]
    plate_front, plate_back, plate_back_y = 0.64, 0.62, 0.40
    handles = [(0.0, 1.06), (-0.92, 1.06)]
    handle_col = TRIM
    mirror = (0.80, 1.24)
    dirt = 1.5
    near_body = 660
    grid_close = ([-1.7, -1.34, -0.9, 0.0, 0.9, 1.40, 1.8], 4, 5)

    def rack(self, k, q):
        z = 2.05
        hi = q == 2
        if hi:
            for s in (1, -1):
                for h in (0, 0.13):
                    k.tube((-1.90, 0.70 * s, z + h), (0.55, 0.70 * s, z + h), 0.015, "matte", BLACK, sides=6)
                for x in (-1.90, -1.30, -0.68, -0.06, 0.55):
                    k.tube((x, 0.70 * s, 1.88), (x, 0.70 * s, z + 0.13), 0.013, "matte", BLACK, sides=5)
            for x in (-1.90, 0.55):
                for h in (0, 0.13):
                    k.tube((x, -0.70, z + h), (x, 0.70, z + h), 0.015, "matte", BLACK, sides=6)
            for i in range(9):
                x = -1.75 + 0.27 * i
                k.box((x, 0, z), (0.07, 1.40, 0.015), "matte", TRIM)
        else:
            k.box((-0.675, 0, z + 0.02), (2.45, 1.40, 0.04), "matte", TRIM)
            for s in (1, -1):
                k.box((-0.675, 0.70 * s, z + 0.12), (2.45, 0.025, 0.03), "matte", BLACK)
                for x in (-1.85, 0.50):
                    k.box((x, 0.70 * s, 1.98), (0.04, 0.03, 0.28), "matte", BLACK)
        # On it: a roll of bedding, two cans and a box.
        k.tube((-1.55, -0.48, z + 0.16), (-1.55, 0.48, z + 0.16), 0.15, "matte", 0x5f6a50, sides=14 if hi else 6)
        k.box((-0.85, 0.28, z + 0.15), (0.62, 0.62, 0.28), "matte", 0x8a6f4c, bevel=0.02 if hi else 0, steps=1)
        for i in range(2):
            k.box((-0.05 + 0.24 * i, -0.38, z + 0.20), (0.17, 0.34, 0.40), "matte", (0x4d5b3c, 0xb03a28)[i], bevel=0.03 if hi else 0, steps=1)
        if hi:
            for y in (-0.3, 0.3):
                k.tube((-1.55, y - 0.02, z + 0.16), (-1.55, y + 0.02, z + 0.16), 0.156, "matte", 0xc9b98c, sides=14)

    def more(self, k, q):
        hi = q == 2
        self.rack(k, q)
        # Spare wheel on the back door, bumpers of plain steel, wings with a step in them.
        w = wheel(0.38, 0.11, q, hide=9, **self.wheel_style)
        k.join(w, at=(-2.17, -0.10, 1.02), turn=(0, 0, math.pi / 2))
        k.box((2.20, 0, 0.62), (0.10, 1.74, 0.17), "matte", 0x33373a, bevel=0.02 if hi else 0, steps=1)
        for s in (1, -1):
            k.box((-2.08, 0.62 * s, 0.56), (0.10, 0.46, 0.15), "matte", 0x33373a, bevel=0.02 if hi else 0, steps=1)
        if not hi:
            k.tube((0.96, -0.90, 1.0), (0.80, -0.86, 1.95), 0.045, "matte", BLACK, sides=5)
            return
        # Air intake pipe up the right side.
        k.sweep([(1.45, -0.89, 1.05), (1.05, -0.92, 1.06), (0.94, -0.92, 1.12), (0.74, -0.86, 1.90), (0.74, -0.86, 2.02)], [0.05, 0.04, 0.036, 0.036, 0.036], "matte", BLACK, sides=8)
        k.box((0.78, -0.86, 2.06), (0.16, 0.09, 0.11), "matte", BLACK, bevel=0.02, steps=1)
        for s in (1, -1):
            k.sweep([(2.17, 0.44 * s, 0.55), (2.28, 0.44 * s, 0.70), (2.27, 0.44 * s, 1.02), (2.24, 0.36 * s, 1.09), (2.24, 0, 1.10)], 0.024, "matte", BLACK, sides=7)
            lens(k, (2.285, 0.24 * s, 1.0), (1, 0, 0), 0.075, "headlamp", 0xe9ecec, 14, 0.25, ("matte", BLACK))
            k.box((1.75, 0.72 * s, self.skin.top(1.75, 0.72 * s).z + 0.004), (0.45, 0.13, 0.012), "metal", 0x8d9194)
            k.box((0.0, 0.87 * s, 0.47), (1.55, 0.12, 0.035), "metal", 0x707477, bevel=0.012, steps=1)
            k.box((-1.90, 0.78 * s, 0.38), (0.02, 0.2, 0.30), "matte", BLACK)
        k.sweep([(2.28, -0.43, 0.82), (2.285, 0, 0.82), (2.28, 0.43, 0.82)], 0.02, "matte", BLACK, sides=6)
        k.tube((-2.12, 0.55, 0.42), (-1.90, 0.55, 0.42), 0.03, "metal", 0x6a5a4c, sides=9)

    def far_more(self, h):
        h.end([-2.20] * 6, [(-0.10 + 0.40 * math.cos(i / 6 * math.tau), 1.02 + 0.40 * math.sin(i / 6 * math.tau)) for i in range(6)], "matte", RUBBER)
        h.lid(-1.90, 0.55, 1.42, 1.98, 2.10, "matte", 0x2f3130)
        h.lid(-1.70, -0.55, 1.10, 2.10, 2.34, "matte", 0x756349, top=(0.9, 0.85))


if __name__ == "__main__":
    OldSuv().save("suv_2")
