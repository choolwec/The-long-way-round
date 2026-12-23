"""Climbing dome of coloured bars. The lower ring takes the colour given by the game."""
from yard_common import *

R = 1.85


def dome():
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=R)
    # Stand it on a ring: points below the middle go away.
    pts = {v.index: v.co.copy() for v in bm.verts}
    edges = [(e.verts[0].index, e.verts[1].index) for e in bm.edges if e.verts[0].co.z > -0.01 and e.verts[1].co.z > -0.01]
    bm.free()
    keep = sorted({i for e in edges for i in e})
    return {i: pts[i] for i in keep}, edges


def simple():
    m = Kit()
    ring = lambda e, k: Vector((R * math.cos(e) * math.cos(k * math.tau / 6), R * math.cos(e) * math.sin(k * math.tau / 6), R * math.sin(e) + 0.06))
    def bar(u, v, mat, c):
        s = (v - u).cross(u + v).normalized() * 0.05
        ps = [u - s, v - s, v + s, u + s]
        n = (ps[1] - ps[0]).cross(ps[2] - ps[1])
        m.face(ps if n.dot(u + v) > 0 else ps[::-1], mat, c)
    for k in range(6):
        bar(ring(0, k), ring(0.75, k), "body", 0xffffff)
        bar(ring(0.75, k), ring(1.571, k), "matte", 0xe2b12e)
        bar(ring(0.75, k), ring(0.75, k + 1), "matte", 0x2f6fae)
    return m


def build(q):
    if q == 0:
        return simple()
    m = Kit()
    lift = 0.06
    r = (0.045, 0.036, 0.026)[q]
    if q == 0:
        ring = lambda e, k: Vector((R * math.cos(e) * math.cos(k * math.tau / 8), R * math.cos(e) * math.sin(k * math.tau / 8), R * math.sin(e) + lift))
        for k in range(8):
            for u, v, mat, c in ((ring(0, k), ring(0, k + 1), "body", 0xffffff), (ring(0, k), ring(0.62, k + 0.5), "body", 0xffffff), (ring(0.62, k + 0.5), ring(1.571, 0), "matte", 0xc89a3a)):
                strip(m, u, v, 0.08, mat, c, out=u + v)
        return m
    pts, edges = dome()
    for p in pts.values():
        p.z = max(p.z, 0.0) * 0.98 + lift
    for a, b in edges:
        a, b = pts[a], pts[b]
        h = (a.z + b.z) / 2
        col, mat = ((0xffffff, "body") if h < 0.45 else (0xe2b12e, "matte") if h < 1.35 else (0x2f6fae, "matte"))
        rod(m, a, b, r, mat, col, q, sides=(3, 4, 7))
    for p in pts.values():
        if q == 2:
            m.lathe([(0, -0.045), (0.035, -0.03), (0.047, 0), (0.035, 0.03), (0, 0.045)], "metal", 0x9ba0a3, at=p, turn=(math.acos(max(-1, min(1, p.z / R))) * -p.normalized().y, math.acos(max(-1, min(1, p.z / R))) * p.normalized().x, 0), sides=8)
        if q and p.z < 0.1:
            m.box((p.x, p.y, 0.03), (0.2, 0.2, 0.06), "concrete", CONCRETE, turn=(0, 0, math.atan2(p.y, p.x)))
    if q:
        disc(m, (0, 0, 0.014), 1.45, 1.45, "dirt", 0xa58a5e, 16, 0.35)
    return m


finish("yard_climbing_frame", build, near=340, dust=0.3)
