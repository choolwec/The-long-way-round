"""Bougainvillea spilling over a garden wall 1.4 m high. The wall runs along y through the origin."""
from home_parts import *

PINK = (0xc02a72, 0xd64388, 0xa82468, 0xe0649c)
LUMPS = [((-0.05, 0.0, 1.62), (0.62, 1.15, 0.42)), ((0.28, -0.75, 1.3), (0.42, 0.62, 0.5)), ((0.3, 0.6, 1.2), (0.42, 0.75, 0.62)), ((-0.35, 0.2, 1.3), (0.4, 0.9, 0.5)), ((0.34, 0.05, 0.85), (0.3, 0.45, 0.45))]


def spray(lod):
    m = Kit()
    r = random.Random(12)
    if lod == 0:
        for i in range(3):
            y = -0.1 + 0.1 * i
            m.sweep([(-0.42, y, 0), (-0.36, y + 0.05, 0.5), (-0.28, y - 0.05, 1.0), (-0.1, y, 1.5)], [0.035, 0.03, 0.026, 0.015], "bark", 0x6e5a48, sides=6)
    count = 215 if lod == 0 else 20
    size = 0.13 if lod == 0 else 0.34
    for c, e in LUMPS:
        if lod:
            # A dark green heart, so that few leaves look like many.
            k = Kit()
            bush(k, [-x * 0.72 for x in e], [x * 0.72 for x in e], 9, 0.1, 5, "leaf", 0x3f5e2e, under=True)
            m.join(k, at=c)
        else:
            k = Kit()
            bush(k, [-x * 0.66 for x in e], [x * 0.66 for x in e], 0.35, 0.12, 5, "leaf", 0x38552a, under=True)
            m.join(k, at=c)
        for i in range(count):
            z, a = r.uniform(-0.75, 1), r.uniform(0, math.tau)
            q = math.sqrt(1 - z * z)
            d = Vector((q * math.cos(a), q * math.sin(a), z))
            p = Vector(c) + Vector((d.x * e[0], d.y * e[1], d.z * e[2])) * r.uniform(0.78, 1.08)
            if p.z < 0.1:
                continue
            t = d.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized()
            f = d.cross(t).normalized()
            s = size * r.uniform(0.7, 1.3)
            tip = d * s * r.uniform(-0.1, 0.5)
            pink = r.random() < 0.72
            col = shade(PINK[r.randrange(4)], r.uniform(0.85, 1.15)) if pink else shade(0x5d8038, r.uniform(0.8, 1.2))
            m.face([p - t * s * 0.5, p + f * s * 0.5 + tip, p + t * s * 0.5, p - f * s * 0.5 + tip], "matte" if pink else "leaf", col, both=True)
    m.occlude(0.45, 0.6)
    return m


far = Kit()
for k, (c, e) in enumerate(LUMPS[:4]):
    q = Kit()
    q.lathe([(1.0, -0.5), (0.8, 0.6), (0, 1.0)], "matte", shade(PINK[k], 0.72), sides=4)
    far.join(q, at=c, size=e, turn=(0, 0, 0))
save("buildings", "home_bougainvillea", close=spray(0), near=spray(1), far=far)
