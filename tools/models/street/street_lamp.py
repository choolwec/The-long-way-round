"""Street lamp for ordinary streets, 7 m: a tapered steel pole, a swept arm and a rounded head. The arm reaches along +x.
The head stays at 1.5 m out and 7 m up, because the pool of light on the ground is there."""
from street_common import *

H = 7.0


def head(m, sides, n, rim):
    """A rounded housing over a glowing bowl. The bowl is a little wider than the housing, so that it is seen from above at night."""
    st = [(1.10, 0.045, 0.045), (1.17, 0.08, 0.065), (1.3, 0.125, 0.09), (1.5, 0.15, 0.10), (1.7, 0.135, 0.085), (1.82, 0.09, 0.055), (1.86, 0.04, 0.03)]
    if n < len(st):
        st = [st[0], st[2], st[4], st[6]]
    rings = []
    for x, w, h in st:
        r = []
        for i in range(sides):
            a = i / sides * math.tau
            z = math.sin(a)
            r.append((x, w * math.cos(a), H - 0.03 + (h if z > 0 else 0.025) * z))
        rings.append(r)
    m.loft(rings, "metal", 0xb2aca0)
    bowl = lambda k, z: [(1.52 + 0.25 * k * math.cos(i / sides * math.tau), 0.155 * k * math.sin(i / sides * math.tau), z) for i in range(sides)]
    m.loft([bowl(0.45, H - 0.165), bowl(0.9, H - 0.13), bowl(rim, H - 0.06), bowl(rim * 0.98, H - 0.035), bowl(0.7, H - 0.02)], "lamp", 0xffd696)


def lamp(close):
    m = Kit()
    s = 8 if close else 5
    if close:
        base_plate(m, 0.34, ribs=0.2, r=0.09)
        m.box((-0.083, 0, 0.95), (0.02, 0.09, 0.32), "metal", shade(STEEL, 0.82), bevel=0.006, steps=1)
        m.lathe([(0.0885, 1.75), (0.0895, 1.75), (0.0895, 1.93), (0.0875, 1.93)], "matte", 0xd9b23c, sides=8, turn=(0, 0, math.pi / 8))
    post(m, 6.1, 0.095, 0.058, sides=s, cap=False)
    path = [(0, 0, 6.1), (0.02, 0, 6.45), (0.13, 0, 6.72), (0.36, 0, 6.88), (0.7, 0, 6.95), (1.14, 0, 6.97)]
    if not close:
        path = [path[0], path[2], path[3], path[5]]
    m.sweep(path, [0.058, 0.05, 0.045, 0.041, 0.038, 0.036][:len(path)], "metal", STEEL, sides=s if close else 4)
    if close:
        m.lathe([(0.062, 6.06), (0.07, 6.08), (0.07, 6.16), (0.058, 6.18)], "metal", shade(STEEL, 0.8), sides=12)
        m.lathe([(0.03, 7.05), (0.03, 7.12), (0.02, 7.14), (0, 7.14)], "matte", 0x35506a, at=(1.4, 0, 0), sides=8)
    # Wider in the lighter copy, which is seen from far away, where the rim would be lost.
    head(m, 14 if close else 8, 7 if close else 4, 1.2 if close else 1.42)
    return finish(m)


far = Kit().tube((0, 0, 0), (0, 0, 6.6), 0.085, "metal", STEEL, sides=3, r2=0.055, caps=False)
far.tube((0, 0, 6.6), (1.2, 0, 6.97), 0.04, "metal", STEEL, sides=3, caps=False)
far.box((1.5, 0, 6.95), (0.72, 0.3, 0.13), "lamp", 0xffd696)
save("street", "street_lamp", close=lamp(True), near=lamp(False), far=far)
