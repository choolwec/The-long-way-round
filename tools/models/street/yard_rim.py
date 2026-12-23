"""The edge of a level yard, where it meets the land: a grassy bank round a plot of 20 by 20 m, stretched by the game to the size of
the plot. Its height is the drop from the yard to the land. The turf laps over the yard in an uneven line, and it takes the colour
of the land, so that no straight edge is left. `yard_rim` keeps close to the edge, for pitches and hard ground."""
from yard_common import *


def rim(lip, corner, wave, n, seed, blades, pull=0.0, tint=0x808080):
    """`lip`: how far the turf reaches in, as a share of half the plot; `corner`: how far it does in the corners;
    `pull`: how much the corners are rounded, for which the ground inside must be that much smaller."""
    def build(q):
        m = Kit()
        k = n[q]
        rings = []
        for i in range(4 * k):
            side, s = i // k, (i % k) / k * 2 - 1
            p = Vector((10, 10 * s, 0))
            t = abs(s) ** 6
            inn = lip * (1 + 0.9 * bump((s * 10, side * 7, seed), wave) + 0.35 * bump((s * 10, side * 7, seed + 3), wave * 0.4)) * (1 - t) + corner * t
            out = 0.2 + 0.05 * bump((s * 10, side * 5, seed + 8), 2.0) - (0.07 + 1.4 * pull) * t
            turn = Matrix.Rotation(side * math.pi / 2, 3, "Z")
            top = 1.012 + 0.012 * t - pull * abs(s) ** 4
            row = [(p * (1 - max(0.006, inn)), -0.03), (p * (1 - max(0.004, inn) * 0.55), 0.05), (p * top, 0.02), (p * (top + out * 0.2), -0.17), (p * (top + out * 0.52), -0.52), (p * (1 + out), -1.12)]
            if q == 0:
                row = [row[0], (p * (top + 0.01), 0.04), row[5]]
            elif q == 1:
                row = [row[0], (p * (1 - max(0.004, inn) * 0.4), 0.05), (p * (top + 0.006), 0.035), row[5]]
            rings.append([turn @ Vector((v.x, v.y, z)) for v, z in row])
        tone = lambda p: shade(tint, 0.98 + 0.12 * bump(p, 2.3, seed) + 0.06 * bump(p, 0.8, seed))
        for i in range(4 * k):
            a, b = rings[i], rings[(i + 1) % (4 * k)]
            for j in range(len(a) - 1):
                m.face([a[j], a[j + 1], b[j + 1], b[j]], "leaf", tint)
        m.paint(lambda p, nn, c, kk: mix(tone(p), 0x7e7466, 0.6 * max(0.0, 1 - (max(abs(p.x), abs(p.y)) / 10 - 0.86) * 9) if p.z < 0 and max(abs(p.x), abs(p.y)) < 9.95 else 0.0))
        # Blades of grass that break the line.
        for i in range(blades[q]):
            side, s = i % 4, 2 * ((i * 0.618034) % 1) - 1
            d = (1.0 - lip * (0.1 + 1.1 * ((i * 0.7548) % 1))) if i % 3 else 1.03
            o = Matrix.Rotation(side * math.pi / 2, 3, "Z") @ Vector((10 * d, 10 * s, 0.03 if i % 3 else -0.03))
            a = i * 2.4
            w, h = (0.05, 0.16) if q == 2 else (0.22, 0.2)
            h *= 1 + 0.5 * bump((i, 0, seed), 0.7)
            for e in range(3 if q == 2 else 1):
                g = a + e * 2.1
                v = Vector((math.cos(g), math.sin(g), 0))
                m.face([o - v * w, o + v * w, o + v * w * 0.3 + Vector((0.06 * math.cos(g + 1), 0.06 * math.sin(g + 1), h))], "leaf", shade((0x868c6e, 0x7c8468, 0x949070)[i % 3], 0.95 + 0.2 * bump((i, e, seed), 0.7)), both=True)
        return m
    return build


def write(name, build):
    save("street", name, close=build(2), near=build(1), far=build(0), smooth=80)


if __name__ == "__main__":
    write("yard_rim", rim(0.04, 0.07, 1.7, (3, 6, 24), 3.0, (0, 0, 420)))
