"""A feather palm: a ringed, slightly leaning trunk under arching fronds, each cut into leaflets that hang from the rib.
The trunk is `leaf` too, painted brown, so that it sways in one piece with the crown it is only 0.3 m thick beside."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wood import *

TRUNK, GREEN, DEEP, LIGHT, DEAD, FRUIT = 0x9b8a74, 0x678b40, 0x3a5228, 0xa3bd5c, 0x9c8050, 0xb87a30


def bole(m, height, lean, foot, top, sides, rings, col=TRUNK):
    """Rings: at each old leaf scar the trunk steps in a little, with a dark line under the step."""
    def at(t):
        return Vector((lean * t ** 1.7, lean * 0.25 * math.sin(t * 2.6), height * t - 0.15 * (1 - t)))

    ps, rs, cs = [], [], []
    for i in range(rings + 1):
        t = i / rings
        r = top + (foot - top) * (1 - t) ** 1.5 + 0.09 * math.exp(-t * height / 0.25)
        c = shade(col, (0.75 + 0.25 * clamp(t * height / 1.0)) * (0.93 + 0.14 * (i * 7 % 5) / 4))
        if i and rings > 6:
            ps.append(at(t - 0.18 / rings)); rs.append(r * 1.07); cs.append(shade(c, 1.12))
            ps.append(at(t)); rs.append(r * 0.97); cs.append(shade(c, 0.6))
        else:
            ps.append(at(t)); rs.append(r); cs.append(c)
    n = len(ps) - 1
    m.limb(ps, rs, lambda p, t: cs[round(t * n)], sides=sides, mat="leaf", tip=False)
    return at(1)


def frond(m, root, a, rise, long, pairs, wide, colours, rnd, rib=True, droop=1.0, turn=0.0):
    """One arching feather. `pairs` of leaflets hang from both sides of the rib and lean towards its tip."""
    d = Vector((math.cos(a), math.sin(a), 0))
    s = Vector((-d.y, d.x, 0))
    up0 = math.radians(rise)

    def walk():
        p, out, n = root.copy(), [], 14
        for i in range(n + 1):
            t = i / n
            ang = up0 - droop * (0.35 * t + 1.35 * t * t)
            out.append((p.copy(), (d * math.cos(ang) + UP * math.sin(ang) + s * turn * t).normalized()))
            p += out[-1][1] * long / n
        return out

    line = walk()

    def on(t):
        x = clamp(t) * (len(line) - 1)
        i = min(int(x), len(line) - 2)
        return line[i][0].lerp(line[i + 1][0], x - i), line[i][1].lerp(line[i + 1][1], x - i).normalized()

    inner, outer, stalk = colours
    if rib:
        for i in range(0, len(line) - 1, 2):
            (p, u), (q, v) = line[i], line[i + 2]
            w0, w1 = 0.035 * (1 - i / 15), 0.035 * (1 - (i + 2) / 15)
            nn = s.cross(u) * -1
            for k in (1, -1):
                f = [p + nn * w0, p + s * k * w0, q + s * k * w1, q + nn * w1]
                m.poly(f if k < 0 else f[::-1], [stalk] * 4, nn.normalized())
    for i in range(pairs):
        t = 0.14 + 0.86 * (i + 0.5) / pairs
        p, u = on(t)
        nn = u.cross(s).normalized()
        nn = nn if nn.z > 0 or abs(nn.z) < 0.05 else -nn
        size = wide * (math.sin(math.pi * (0.16 + 0.76 * t)) ** 0.8) * rnd.uniform(0.9, 1.1)
        for k in (1, -1):
            hang = 0.42 + 0.35 * t + rnd.uniform(-0.12, 0.12)
            axis = (s * k * 0.85 + u * (0.45 + 0.5 * t) - UP * hang * 0.75).normalized()
            broad = long * 0.86 / pairs * 1.15
            side = (u - axis * u.dot(axis)).normalized()
            n = (nn * 0.6 + s * k * 0.25 + UP * 0.35).normalized()
            c = rnd.uniform(0.86, 1.12)
            m.leaflet(p, axis, side, size, broad, n, shade(inner, c), shade(outer, c), fold=0.18, bend=0.12, at=0.35, both=0.62)
    return on(1.0)[0]


def crown(rnd, count, high=74, low=-14):
    """Direction and rise of each frond: young ones stand up in the middle, old ones hang."""
    out = []
    for i in range(count):
        t = i / (count - 1)
        out.append((i * 2.399963 + rnd.uniform(-0.15, 0.15), high + (low - high) * t ** 0.8, t, rnd.uniform(-0.12, 0.12), rnd.uniform(0.92, 1.08)))
    return out


def tint(t):
    """Young fronds are fresh and light, the lowest are tired."""
    g = mix(GREEN, 0x8c8f45, 0.55 * clamp((t - 0.7) / 0.3))
    return shade(mix(DEEP, g, 0.55), 1.0 - 0.15 * t), mix(g, LIGHT, 0.5 * (1 - t)), mix(g, 0xb8b070, 0.5)


def palm(name, seed, height=6.9, lean=0.45, count=19, long=3.35):
    def level(fronds, pairs, wide, sides, rings, rib, fruit):
        rnd = random.Random(seed)
        m = Tree()
        top = bole(m, height, lean, 0.2, 0.125, sides, rings)
        # The green sheath the fronds grow from.
        m.limb([top - UP * 0.25, top + UP * 0.1, top + UP * 0.42], [0.13, 0.19, 0.07], lambda p, t: shade(mix(GREEN, 0xb09a60, 0.4), 0.7 + 0.3 * t), sides=sides, mat="leaf")
        for a, rise, t, turn, k in crown(random.Random(seed + 1), fronds):
            frond(m, top + UP * (0.32 - 0.25 * t), a, rise, long * k * (0.8 + 0.2 * math.sin(math.pi * min(1, t + 0.25))), pairs, wide, tint(t), rnd, rib=rib, turn=turn)
        # Two dead fronds against the trunk.
        for a in (0.9, 3.6)[: 2 if fruit else 1]:
            frond(m, top - UP * 0.02, a, -48, long * 0.62, max(4, pairs // 2), wide * 0.55, (shade(DEAD, 0.6), DEAD, DEAD), rnd, rib=rib, droop=0.5)
        if fruit:
            for i in range(3):
                a = i * 2.1 + 0.4
                c = top + Vector((math.cos(a) * 0.34, math.sin(a) * 0.34, -0.22))
                m.limb([top, top + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.06)), c], [0.025, 0.02, 0.015], mix(GREEN, FRUIT, 0.5), sides=3, mat="leaf", tip=False)
                for _ in range(9):
                    q = c + Vector((rnd.gauss(0, 0.07), rnd.gauss(0, 0.07), rnd.uniform(-0.3, 0.0)))
                    m.core(Clump(q, 0.055), 1.0, shade(FRUIT, rnd.uniform(0.8, 1.1)), 4, 2, rnd, 0.5, [])
        return m.occlude(0.4, reach=0.8, rays=20)

    close = level(count, 26, 0.72, 10, 26, True, True)
    near = level(12, 9, 0.78, 6, 5, False, False)
    # Far: fronds of two folded pieces each.
    far = Tree()
    top = bole(far, height, lean, 0.2, 0.125, 3, 2)
    for a, rise, t, turn, k in crown(random.Random(seed + 1), 8, high=58):
        d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        up = math.radians(rise)
        root = top + UP * 0.2
        mid = root + (d * math.cos(up - 0.25) + UP * math.sin(up - 0.25)) * long * 0.5
        end = mid + (d * math.cos(up - 1.05) + UP * math.sin(up - 1.05)) * long * 0.42
        inner, outer, _ = tint(t)
        w = 0.36
        n = (UP + d * 0.4).normalized()
        a1, b1 = mid + s * w - UP * 0.22, mid - s * w - UP * 0.22
        far.poly([root, a1, end], [inner, outer, outer], n, both=0.7)
        far.poly([root, end, b1], [inner, outer, outer], n, both=0.7)
    print("  leaf colour", leaf_mean(close), leaf_mean(near), leaf_mean(far))
    save("trees", name, close=close, near=near, far=far)


if __name__ == "__main__":
    palm("palm", 5)
