"""Long-nosed shared taxi with luggage on the roof, white over blue. A variant of the minibus."""
from vans import *

WHITE, YELLOW = 0xf1efe8, 0xe3b53a


class Taxi(Van):
    z1 = 2.20
    front = curve((0.28, 2.62), (0.42, 2.71), (0.62, 2.75), (0.80, 2.71), (0.98, 2.50), (1.12, 2.14), (1.22, 1.95), (1.90, 1.26), (2.06, 1.04), (2.15, 0.78), (2.20, 0.45))
    back = curve((0.28, -2.68), (0.5, -2.74), (1.2, -2.74), (1.95, -2.68), (2.20, -2.58))
    side = curve((0.28, 0.92), (0.5, 0.965), (0.8, 0.98), (1.15, 0.97), (1.90, 0.90), (2.20, 0.85))
    glass_z = (1.185, 1.94)
    cab_window = [(1.60, 1.20), (0.66, 1.20), (0.66, 1.84), (1.06, 1.84)]
    quarter = [(1.92, 1.15), (1.68, 1.18), (1.16, 1.80), (1.22, 1.80)]
    windows = [(0, [(0.48, 1.20), (-0.62, 1.20), (-0.62, 1.84), (0.48, 1.84)]), (0, [(-0.74, 1.20), (-1.62, 1.20), (-1.62, 1.84), (-0.74, 1.84)]), (0, [(-1.74, 1.20), (-2.46, 1.20), (-2.42, 1.82), (-1.74, 1.84)])]
    back_windows = [[(-0.78, 1.24), (0.78, 1.24), (0.73, 1.84), (-0.73, 1.84)]]
    door = [(1.30, 0.40), (0.58, 0.40), (0.58, 1.93), (1.02, 1.93), (1.74, 1.15), (1.98, 1.01), (2.02, 0.76)]
    slide = (0.54, -0.68, 1)
    wheel_style = dict(style="steel", rim=0.64, col=0xc4c7c9, dish=0.2)
    shirt, seat_col = 0xc24a3a, 0x5a3b3b
    dirt = 1.1
    grid_close = ([-2.1, -1.6, -0.8, 0.0, 0.7, 1.05, 1.4, 1.72, 2.1, 2.4], 6, 10)

    def paint(self, k, s, q):
        # White from the windows up, a yellow line, blue below.
        s, top = split(s, prism([(3, 1.13), (-3, 1.13), (-3, 3), (3, 3)], "y", -2, 2))
        k.join(tint(top, "matte", WHITE, only="body"))
        s, line = split(s, prism([(3, 1.04), (-3, 1.04), (-3, 1.09), (3, 1.09)], "y", -2, 2))
        k.join(tint(line, "matte", YELLOW, only="body"))
        return s

    def more(self, k, q):
        hi = q == 2
        top = self.skin.top
        z = 2.34
        if hi:
            for s in (1, -1):
                for h in (0, 0.12):
                    k.tube((-2.30, 0.68 * s, z + h), (0.30, 0.68 * s, z + h), 0.014, "metal", 0x8d9194, sides=5)
                for x in (-2.30, -1.40, -0.55, 0.30):
                    p = top(x, 0.68 * s)
                    k.tube((x, 0.68 * s, p.z), (x, 0.68 * s, z + 0.12), 0.013, "matte", BLACK, sides=5)
            for x in (-2.30, -1.65, -1.0, -0.35, 0.30):
                k.box((x, 0, z), (0.05, 1.36, 0.02), "metal", 0x8d9194)
            for h in (0.06, 0.12):
                k.tube((0.30, -0.68, z + h), (0.30, 0.68, z + h), 0.014, "metal", 0x8d9194, sides=5)
            riders(k, self.skin, [(0.20, 1, 1.24, 0xe6dcc0), (-0.28, 1, 1.27, 0x3f78a8), (-1.0, 1, 1.24, 0xc8553a), (-1.42, 1, 1.26, 0xd9a13a), (-2.1, 1, 1.25, 0x7a9a52), (0.15, -1, 1.25, 0xd9a13a), (-0.35, -1, 1.24, 0xf0f0ea), (-1.15, -1, 1.26, 0x7a9a52), (-2.0, -1, 1.24, 0x8a4a7a)], inset=0.986)
        else:
            for s in (1, -1):
                k.box((-1.0, 0.68 * s, z - 0.02), (2.6, 0.03, 0.24), "metal", 0x8d9194)
        # Bundles, a mattress rolled up, a case and a basket.
        def bundle(x, y, sx, sy, sz, col, a=0.0):
            if hi:
                b = hull(((-sx, sx), (-sy, sy), (0, sz)), (1, 1, 1), min(sx, sy, sz / 2) * 0.72, 2, lambda x, y, z: (x, y, z), "matte", col)
                k.join(b, at=(x, y, z + 0.01), turn=(0, 0, a))
            else:
                k.box((x, y, z + sz / 2), (2 * sx, 2 * sy, sz), "matte", col, turn=(0, 0, a), top=(0.8, 0.8))
        bundle(-2.0, 0.30, 0.24, 0.30, 0.36, 0x3b6ea0, 0.2)
        bundle(-2.0, -0.32, 0.25, 0.28, 0.30, 0xb8a27a, -0.1)
        bundle(-1.48, -0.30, 0.22, 0.32, 0.34, 0xa8432f, 0.1)
        bundle(-0.50, 0.38, 0.38, 0.24, 0.20, 0x4a3a2e, 0.05)
        k.tube((-1.48, 0.02, z + 0.19), (-1.48, 0.64, z + 0.19), 0.19, "matte", 0xd9c2a0, sides=14 if hi else 6)
        if hi:
            k.box((-0.50, -0.25, z + 0.13), (0.62, 0.62, 0.26), "matte", 0xc9b27c, bevel=0.03, steps=1)
            for y in (0.16, 0.50):
                k.tube((-1.48, y - 0.02, z + 0.19), (-1.48, y + 0.02, z + 0.19), 0.196, "matte", 0x5a4a3a, sides=14)
            for i in range(3):
                k.sweep([(-2.0 + 0.62 * i, -0.68, z + 0.12), (-2.0 + 0.62 * i, -0.30, z + 0.40 - 0.05 * i), (-2.0 + 0.62 * i, 0.34, z + 0.42 - 0.05 * i), (-2.0 + 0.62 * i, 0.68, z + 0.12)], 0.009, "matte", 0xe8e0c8, sides=3)
        else:
            k.box((-0.50, -0.25, z + 0.13), (0.62, 0.62, 0.26), "matte", 0xc9b27c)

    far_grid = ([1.0, 1.95, 2.35], 1, [1.13, 1.2, 1.86])

    def far_look(self, c, n):
        if 1.2 < c.z < 1.86 and (abs(n.y) > 0.8 and c.x < 1.9 or n.x < -0.8) or n.x > 0.4 and 1.1 < c.z < 1.95 and c.x < 2.1:
            return "glass", GLASS
        return ("matte", WHITE) if c.z > 1.13 else ("body", 0xffffff)

    def far_more(self, k, skin):
        k.box((-1.95, 0, 2.42), (0.55, 1.15, 0.36), "matte", 0x7a7a72, top=(0.8, 0.8))
        k.box((-1.0, 0, 2.38), (1.35, 1.2, 0.26), "matte", 0xa8785a, top=(0.8, 0.8))


if __name__ == "__main__":
    Taxi().save("minibus_2")
