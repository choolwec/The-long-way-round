"""Ambulance: a tall white van with a chequered red band, and red and blue lights. Replaces the built-in ambulance."""
from vans import *

RED, YELLOW = 0xc8322b, 0xe6d23c


class Ambulance(Van):
    long, wide, z1 = 3.0, 1.03, 2.42
    front = curve((0.28, 2.86), (0.42, 2.96), (0.62, 3.0), (0.80, 2.96), (0.96, 2.75), (1.10, 2.37), (1.20, 2.18), (1.90, 1.42), (2.10, 1.14), (2.30, 0.72), (2.42, 0.30))
    back = curve((0.28, -2.92), (0.5, -2.98), (1.2, -3.0), (2.1, -2.94), (2.42, -2.84))
    side = curve((0.28, 0.97), (0.5, 1.01), (0.8, 1.03), (1.15, 1.02), (1.95, 0.955), (2.42, 0.89))
    wheels_at, tyre, arch = (-1.90, 1.95), 0.35, 0.42
    wheel_style = dict(style="steel", rim=0.62, col=0xc4c7c9, dish=0.2)
    cab_window = [(1.84, 1.20), (0.92, 1.20), (0.92, 1.84), (1.30, 1.84)]
    quarter = [(2.16, 1.15), (1.92, 1.18), (1.40, 1.80), (1.46, 1.80)]
    windows = [(0, [(0.58, 1.30), (-0.30, 1.30), (-0.30, 1.84), (0.58, 1.84)])]
    glass_z = (1.185, 1.96)
    screen_from = 0.95
    back_windows = [[(-0.82, 1.30), (-0.07, 1.30), (-0.07, 1.92), (-0.78, 1.92)], [(0.07, 1.30), (0.82, 1.30), (0.78, 1.92), (0.07, 1.92)]]
    head_from = 2.48
    head = [(0.46, 0.64), (1.08, 0.70), (1.08, 0.95), (0.90, 0.93), (0.50, 0.78)]
    glasses = [(0.73, 0.775, 0.078), (0.59, 0.725, 0.045)]
    amber = [(0.88, 0.5), (1.3, 0.5), (1.3, 1.2), (0.92, 1.2)]
    lamp, lamp_from = [(0.88, 0.80), (1.15, 0.80), (1.15, 1.40), (0.88, 1.40)], -2.88
    door = [(1.52, 0.40), (0.84, 0.40), (0.84, 1.93), (1.26, 1.93), (1.98, 1.14), (2.24, 1.0), (2.27, 0.76)]
    slide = (0.76, -0.50, 1)
    driver_at, shirt = (1.12, -0.46, 1.02), 0x2f6b4a
    grid_close = ([-2.4, -1.9, -1.3, -0.2, 0.8, 1.2, 1.6, 1.95, 2.35, 2.65], 7, 11)
    grid_near = ([-1.0, 1.0, 1.8, 2.45], 3, [0.6, 0.95, 1.18, 1.95])
    dirt = 0.6

    def paint(self, k, s, q):
        hi = q == 2
        # The band along the sides and round the back: red over a chequered row.
        front = 2.05
        s, band = split(s, prism([(front, 0.80), (front - 0.12, 1.14), (-4, 1.14), (-4, 0.80)], "y", -2, 2))
        band, low = split(band, prism([(4, 0.7), (4, 0.94), (-4, 0.94), (-4, 0.7)], "y", -2, 2))
        k.join(tint(band, "matte", RED, only="body"))
        n = 20 if hi else 8
        w = (front + 3.1) / n
        for i in range(0, n, 2):
            x = -3.05 + w * i
            low, sq = split(low, prism([(x, 0.6), (x + w, 0.6), (x + w, 1.0), (x, 1.0)], "y", -2, 2))
            k.join(tint(sq, "matte", RED, only="body"))
        k.join(tint(low, "matte", YELLOW, only="body"))
        s, line = split(s, prism([(1.0, 2.06), (1.0, 2.13), (-4, 2.13), (-4, 2.06)], "y", -2, 2))
        k.join(tint(line, "matte", RED, only="body"))
        # Slanted stripes on the bonnet.
        s, hood = split(s, prism([(-0.30, 0.84), (0.30, 0.84), (0.36, 1.06), (-0.36, 1.06)], "x", 2.0, 4))
        k.join(tint(hood, "matte", RED, only="body"))
        return s

    def more(self, k, q):
        hi = q == 2
        top = self.skin.top
        x = 0.62
        z = top(x, 0).z
        if hi:
            k.box((x, 0, z + 0.02), (0.30, 1.52, 0.07), "matte", 0x2a2c2e, bevel=0.015, steps=1)
            for s, col in ((1, 0xd81f1f), (-1, 0x1f46dc)):
                k.join(hull(((-0.15, 0.15), (-0.30, 0.30), (0, 0.17)), (2, 3, 1), 0.055, 2, lambda x, y, z: (x, y, z), "siren", col), at=(x, 0.47 * s, z + 0.05))
                # Repeaters at the back corners and in the grille.
                k.box(self.skin.back(0.72 * s, 2.16, 0.02), (0.07, 0.30, 0.11), "siren", col, bevel=0.02, steps=1)
                k.box(self.skin.front(0.20 * s, 0.71, 0.0), (0.03, 0.12, 0.05), "siren", col, bevel=0.01, steps=1)
                k.box(self.skin.side(-2.30, 1.98, s, 0.010), (0.26, 0.05, 0.10), "siren", col, bevel=0.015, steps=1)
                k.box(self.skin.side(-0.95, 2.20, s, 0.012), (0.24, 0.05, 0.12), "matte", BLACK, bevel=0.015, steps=1)
                k.box(self.skin.side(-0.95, 2.20, s, 0.036), (0.20, 0.03, 0.08), "lamp", 0xe8e4d4)
            k.box((x, 0, z + 0.12), (0.24, 0.32, 0.14), "matte", 0xe4e2dc, bevel=0.02, steps=1)
            k.lathe([(0.26, 0.0), (0.24, 0.07), (0.17, 0.10), (0, 0.11)], "matte", 0xdcdad4, at=(-1.0, 0, top(-1.0, 0).z), sides=18)
            k.box(top(-2.0, 0, 0.03), (0.72, 0.9, 0.08), "matte", 0xd4d2cc, bevel=0.03, steps=2)
            k.box(top(-2.0, 0, 0.078), (0.5, 0.66, 0.012), "matte", 0x8d9194)
            k.sweep([top(-0.2, 0.5), top(-0.2, 0.5) + Vector((-0.1, 0, 0.35)), top(-0.2, 0.5) + Vector((-0.28, 0, 0.7))], [0.009, 0.006, 0.003], "matte", BLACK, sides=4)
        else:
            k.box((x, 0, z + 0.02), (0.30, 1.52, 0.07), "matte", 0x2a2c2e)
            for s, col in ((1, 0xd81f1f), (-1, 0x1f46dc)):
                k.box((x, 0.47 * s, z + 0.13), (0.28, 0.60, 0.17), "siren", col)
                k.box(self.skin.back(0.72 * s, 2.16, 0.02), (0.07, 0.30, 0.11), "siren", col)
            k.box(top(-2.0, 0, 0.03), (0.72, 0.9, 0.09), "matte", 0xd4d2cc)

    far_lamp = (0.56, 0.78)
    far_grid = ([1.2, 2.2, 2.6], 1, [0.80, 1.14, 1.95])

    def far_look(self, c, n):
        if n.x > 0.4 and 1.1 < c.z < 1.96 and c.x < 2.3 or abs(n.y) > 0.8 and 1.15 < c.z < 1.9 and c.x > 0.6:
            return "glass", GLASS
        return ("matte", 0xd4523a) if 0.80 < c.z < 1.14 and n.x < 0.4 else ("body", 0xffffff)

    def far_more(self, k, skin):
        z = skin.top(0.62, 0).z
        for s, col in ((1, 0xd81f1f), (-1, 0x1f46dc)):
            k.box((0.62, 0.40 * s, z + 0.12), (0.30, 0.74, 0.22), "siren", col)
        patch(k, skin, "back", [(-0.8, 1.3), (0.8, 1.3), (0.76, 1.9), (-0.76, 1.9)], "glass", GLASS, 0.02)


if __name__ == "__main__":
    Ambulance().save("ambulance")
