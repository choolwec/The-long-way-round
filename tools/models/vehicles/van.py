"""Delivery van with closed sides, and a ladder and a pipe carrier on the roof. Replaces the built-in van."""
from vans import *


class Delivery(Van):
    def paint(self, k, s, q):
        # Pressed panels where windows could be.
        if q == 2:
            for a, b, sd in ((0.38, -0.60, 0), (-0.86, -2.36, 0)):
                for side in (1, -1):
                    s, strips = grooves(s, side, [*rounded([(a, 1.22), (b, 1.22), (b, 1.80), (a, 1.80)], 0.08, 3), rounded([(a, 1.22), (b, 1.22), (b, 1.80), (a, 1.80)], 0.08, 3)[0]], deep=0.75, wide=0.022)
                    k.join(tint(strips, "body", 0xb4b4b4))
        return s

    def more(self, k, q):
        top = self.skin.top
        hi = q == 2
        bars = (0.30, -0.80, -1.90)
        for x in bars:
            z = top(x, 0).z + 0.12
            if hi:
                k.box((x, 0, z), (0.05, 1.62, 0.04), "metal", 0x8d9194, bevel=0.01, steps=1)
                for s in (1, -1):
                    p = top(x, 0.80 * s)
                    k.box((x, 0.80 * s, (p.z + z) / 2 - 0.01), (0.07, 0.05, z - p.z + 0.03), "matte", BLACK)
            else:
                k.box((x, 0, z - 0.03), (0.05, 1.62, 0.09), "metal", 0x8d9194)
        z = top(-0.8, 0).z + 0.17
        rail = 0xc8a23c
        for y in (0.18, 0.56):  # A ladder.
            k.box((-0.72, y, z + 0.01), (3.1, 0.035, 0.07), "metal", rail)
        for i in range(10 if hi else 4):
            x = -2.15 + (0.31 if hi else 0.95) * i
            if hi:
                k.tube((x, 0.18, z + 0.01), (x, 0.56, z + 0.01), 0.014, "metal", rail, sides=5)
            else:
                k.box((x, 0.37, z + 0.02), (0.04, 0.36, 0.02), "metal", rail)
        k.tube((-2.1, -0.45, z + 0.06), (0.55, -0.45, z + 0.06), 0.085, "matte", 0xa9adb0, sides=14 if hi else 6)
        if hi:
            for x in (-2.12, 0.57):
                k.tube((x - 0.03, -0.45, z + 0.06), (x + 0.03, -0.45, z + 0.06), 0.095, "matte", 0xb8432e, sides=14)

    def far_more(self, h):
        for y, wide, col in ((0.37, 0.20, 0xb59a50), (-0.45, 0.15, 0x9a9ea1)):  # The ladder and the pipe.
            h.lid(-2.20, 0.70, wide, 2.22, 2.34, "metal", col, y=y, open=((1, 0), (-1, 0)))


if __name__ == "__main__":
    Delivery().save("van")
