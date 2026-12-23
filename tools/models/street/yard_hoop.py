"""Basketball hoop on a crane-necked post. The post is at the edge and the ring reaches forward."""
from yard_common import *


def build(q):
    m = Kit()
    n = (4, 6, 14)[q]
    path = [(-1.0, 0, 0), (-1.0, 0, 2.2), (-0.8, 0, 2.85), (-0.35, 0, 3.15), (0.0, 0, 3.2)] if q == 2 else [(-1.0, 0, 0), (-1.0, 0, 2.4), (-0.7, 0, 3.0), (0.0, 0, 3.2)] if q else [(-1.0, 0, 0), (-1.0, 0, 2.7), (0, 0, 3.2)]
    if q == 2:
        m.sweep(path, 0.075, "matte", 0x2f5f94, sides=n)
        m.lathe([(0.26, 0), (0.26, 0.03), (0.1, 0.05), (0.08, 0.2)], "metal", GALV, at=(-1.0, 0, 0), sides=n)
        m.sweep([(-0.98, 0, 1.9), (-0.45, 0, 2.55), (0.0, 0, 2.95)], 0.035, "matte", 0x2f5f94, sides=8)
    else:
        for a, b in zip(path, path[1:]):
            m.tube(a, b, 0.08, "matte", 0x2f5f94, sides=n, caps=False)
    # Padding round the foot of the post.
    if q:
        slab(m, (-1.0, 0, 0.95), (0.3, 0.3, 1.7), "body", 0xffffff, q, 0.05)
    # Board with a painted border and target.
    slab(m, (0.03, 0, 3.43), (0.045, 1.8, 1.05), "matte", 0xf0efe8, q, 0.01)
    f = 0.055
    if q:
        for y0, y1, z0, z1 in ((-0.9, 0.9, 2.905, 2.97), (-0.9, 0.9, 3.89, 3.955), (-0.9, -0.835, 2.97, 3.89), (0.835, 0.9, 2.97, 3.89), (-0.3, 0.3, 3.1, 3.15), (-0.3, 0.3, 3.5, 3.55), (-0.3, -0.25, 3.15, 3.5), (0.25, 0.3, 3.15, 3.5)):
            m.face([(f, y0, z0), (f, y1, z0), (f, y1, z1), (f, y0, z1)], "matte", 0xc8322b)
    # Ring and net.
    k = (6, 10, 20)[q]
    R, cx, z = 0.23, 0.42, 3.05
    pts = [(cx + R * math.cos(i / k * math.tau), R * math.sin(i / k * math.tau), z) for i in range(k)]
    for i in range(k):
        m.tube(pts[i], pts[(i + 1) % k], (0.02, 0.016, 0.012)[q], "matte", 0xe0602a, sides=(3, 3, 6)[q], caps=False)
    m.box((0.12, 0, z), (0.16, 0.14, 0.05), "matte", 0xe0602a)
    if q:
        rings = [(0.225, z), (0.17, z - 0.17), (0.13, z - 0.32), (0.14, z - 0.44)] if q == 2 else [(0.225, z), (0.13, z - 0.42)]
        for i in range(k):
            for d in (1, -1):
                for j, ((r0, z0), (r1, z1)) in enumerate(zip(rings, rings[1:])):
                    a0, a1 = (i + d * j * 0.5) / k * math.tau, (i + d * (j + 1) * 0.5) / k * math.tau
                    p0, p1 = Vector((cx + r0 * math.cos(a0), r0 * math.sin(a0), z0)), Vector((cx + r1 * math.cos(a1), r1 * math.sin(a1), z1))
                    strip(m, p0, p1, 0.008 if q == 2 else 0.015, "matte", 0xf2f2ec, out=p0 - Vector((cx, 0, z0)))
    return m


finish("yard_hoop", build, near=115, far=50, shadow=0.4, dust=0.3)
