"""Shared by the scripts for parks and yards: wear and dirt, and saving three levels made by one function."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *
from mathutils import noise

DUST, RUST, STEEL, GALV, WOOD, CONCRETE = 0xb39a72, 0x7a4428, 0x7d8388, 0xa3a8aa, 0x8a6a48, 0xb4ada0


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def bump(p, size, seed=0.0):
    """Smooth noise from -1 to 1, with patches of about `size` metres."""
    return noise.noise(Vector((p[0] / size + seed, p[1] / size - seed, p[2] / size + seed * 0.7)))


def worn(m, foot=0.3, dust=0.45, patch=0.07, rust=0.0, fade=0.05, colour=DUST, size=0.7):
    """Dust near the ground, uneven colour, paler tops and, on steel, rust in patches."""
    def fn(p, n, c, k):
        if k in ("lamp", "glass", "signal", "siren"):
            return c
        c = shade(c, 1 + patch * bump(p, size) + fade * max(0.0, n.z))
        if k == "body":
            return shade(c, 0.88 + 0.12 * min(1, p.z / max(foot, 0.01)))
        if rust and k in ("metal", "matte"):
            r = bump(p, 0.35, 7.3) + 0.35 * max(0.0, 1 - p.z / 0.6)
            c = mix(c, RUST, rust * max(0.0, min(1.0, (r - 0.15) * 2.5)))
        return mix(c, colour, dust * max(0.0, 1 - p.z / foot) ** 1.5) if foot else c
    return m.paint(fn)


def finish(name, build, shadow=0.6, smooth=35, near=None, far=None, **wear):
    """`build(q)` gives a Kit for q = 2 (close), 1 (near) and 0 (far). `near` and `far`: the most triangles for those levels."""
    out = []
    for q in (2, 1, 0):
        m = build(q).occlude(shadow, rays=48 if q else 24)
        out.append(lean(worn(m, **wear), (far, near, None)[q]) if q < 2 else worn(m, **wear))
    save("street", name, close=out[0], near=out[1], far=out[2], smooth=smooth)


VIEWS = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e, n in ((0.03, 12), (0.3, 12), (0.65, 10), (1.05, 6), (1.5, 1)) for a in [(i + e) / n * math.tau for i in range(n)]]


def lean(m, most=None):
    """Takes away what a camera above the ground cannot see and then, down to `most` triangles, the pieces that show least for
    what they cost. The outline stays."""
    bmesh.ops.triangulate(m.bm, faces=m.bm.faces)
    m.bm.normal_update()
    tree = BVHTree.FromBMesh(m.bm, epsilon=0.0)
    seen = {}
    for f in m.bm.faces:
        mid = f.calc_center_median()
        spots = [mid + f.normal * 0.002] + [l.vert.co.lerp(mid, 0.15) + f.normal * 0.002 for l in f.loops]
        best = 0.0
        for d in VIEWS + ([Vector((v.x, v.y, -0.12)).normalized() for v in VIEWS[:12]] if mid.z > 4 else []):
            c = f.normal.dot(d)
            if c > 0.02 and any(tree.ray_cast(p, d)[0] is None for p in spots):
                best += c
        seen[f] = best
    # Pieces that hang together.
    left, parts = set(m.bm.faces), []
    while left:
        part, todo = [], [left.pop()]
        while todo:
            f = todo.pop()
            part.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.remove(g)
                        todo.append(g)
        parts.append(part)
    gone = [f for f in m.bm.faces if not seen[f]]
    rows = []
    ends = lambda ps: [min(p[i] for p in ps) for i in range(3)] + [-max(p[i] for p in ps) for i in range(3)]
    whole = ends([v.co for v in m.bm.verts])
    size = max(-a - b for a, b in zip(whole, whole[3:]))
    for part in parts:
        fs = [f for f in part if seen[f]]
        if fs:
            ps = [v.co for f in fs for v in f.verts]
            long = max((max(p[i] for p in ps) - min(p[i] for p in ps)) for i in range(3))
            cost = sum(len(f.verts) - 2 for f in fs)
            # What reaches the ends of the model makes its outline.
            edge = sum(a - b < 0.02 * size for a, b in zip(ends(ps), whole))
            rows.append(((sum(f.calc_area() * min(1.0, seen[f] / 8) for f in fs) + 0.06 * long) * (1 + edge) / cost ** 0.35, cost, fs))
    total = sum(r[1] for r in rows)
    out = []
    for value, cost, fs in sorted(rows, key=lambda r: r[0]):
        if not most or total <= most:
            break
        out.append((cost, fs))
        total -= cost
    # Taking away a big piece may leave room for smaller ones, the best first.
    for cost, fs in reversed(out):
        if total + cost <= most:
            total += cost
        else:
            gone += fs
    bmesh.ops.delete(m.bm, geom=gone, context="FACES")
    return m


def rod(m, a, b, r, mat, col, q, sides=(3, 5, 10), caps=False, r2=None):
    return m.tube(a, b, r, mat, col, sides=sides[q], caps=caps, r2=r2)


def slab(m, at, size, mat, col, q, bevel=0.02, **k):
    """A box with rounded edges close by and sharp ones further away."""
    return m.box(at, size, mat, col, bevel=bevel if q == 2 else 0, steps=2 if q == 2 else 1, **k)


def strip(m, a, b, w, mat, col, out=(0, 0, 1)):
    """A flat bar seen from both sides, for far levels: 4 triangles."""
    a, b = Vector(a), Vector(b)
    s = (b - a).cross(Vector(out)).normalized() * w / 2
    return m.face([a - s, b - s, b + s, a + s], mat, col, both=True)


def rail(m, y0, y1, z, w, mat, col):
    """A bar along y for far levels, seen only from above: 2 triangles."""
    return m.face([(w / 2, y0, z), (w / 2, y1, z), (-w / 2, y1, z), (-w / 2, y0, z)], mat, col)


def thicket(m, x, long, low, high, wide, n, col, seed=0.0):
    """The dense inside of a row of plants along y, for near levels: two leaning sides with a ragged top; single leaves go on top of it."""
    row = [(-long / 2 + long * i / n, high * (0.86 + 0.28 * bump((x, i * 1.7, seed), 0.7))) for i in range(n + 1)]
    for (y0, z0), (y1, z1) in zip(row, row[1:]):
        for s in (1, -1):
            ps = [(x + s * wide, y0, low), (x + s * wide, y1, low), (x, y1, z1), (x, y0, z0)]
            m.face(ps if s > 0 else ps[::-1], "leaf", col)
    return m


def disc(m, at, rx, ry, mat, col, sides=12, wob=0.0, seed=0.0):
    """A flat patch on the ground, with an uneven edge if `wob` is set."""
    ps = []
    for i in range(sides):
        a = i / sides * math.tau
        k = 1 + wob * bump((math.cos(a), math.sin(a), seed), 0.6)
        ps.append((at[0] + rx * k * math.cos(a), at[1] + ry * k * math.sin(a), at[2]))
    return m.face(ps, mat, col)


def bush(m, at, r, q, col=0x55702f, squash=0.85, seed=0.0, leaves=(0, 14, 420), rough=0.25, leaf=0.16):
    """A rounded shrub: a lumpy body with loose leaves that break its outline, lighter where the sun reaches it."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=(1, 2, 3)[q], radius=1)
    tone = lambda p: shade(col, 0.55 + 0.42 * p.z / (r * squash) + 0.3 * bump(p, r * 0.3, seed + 9))
    def swell(d):
        k = (1 + rough * bump(d, 0.55, seed)) * r
        return Vector((d.x * k, d.y * k, max(-0.35, d.z) * k * squash + r * squash * 0.35))
    for v in bm.verts:
        v.co = swell(v.co.normalized())
    n = len(m.bm.faces)
    m._take(bm, "matte", col, at)
    m.bm.faces.ensure_lookup_table()
    for f in list(m.bm.faces)[n:]:
        for l in f.loops:
            l[m.col] = (*rgb(tone(l.vert.co - Vector(at))), 1.0)
    k = leaves[q]
    for i in range(k):
        z = 1 - 1.25 * (i + 0.5) / k
        a = i * 2.399963 + seed
        d = Vector((math.sqrt(max(0, 1 - z * z)) * math.cos(a), math.sqrt(max(0, 1 - z * z)) * math.sin(a), z))
        p = swell(d)
        s = d.cross(Vector((0.3, 0.2, 1))).normalized()
        u = d.cross(s)
        b = i * 1.7
        side, up = s * math.cos(b) + u * math.sin(b), (u * math.cos(b) - s * math.sin(b)) * 0.8 + d * 0.75
        e = r * leaf * (0.75 + 0.5 * bump((i, seed, 0), 0.7)) * (2.1 if q == 1 else 1)
        c = shade(tone(p), 1.12 + 0.25 * bump((i, 1, seed), 0.7))
        o = Vector(at) + p - d * e * 0.25
        m.face([o - side * e * 0.5, o + side * e * 0.5, o + up * e], "matte", c, both=True)
    return m


def flower(m, at, r, q, mat, col, turn=0.0):
    """A bloom: petals with a yellow heart close by, a small pyramid further away."""
    x, y, z = at
    if q == 2:
        ps = []
        for i in range(10):
            a = turn + i / 10 * math.tau
            k = r if i % 2 else r * 0.62
            ps.append((x + k * math.cos(a), y + k * math.sin(a), z + (0.02 if i % 2 else 0)))
        for i in range(10):
            m.face([(x, y, z - 0.012), ps[i], ps[(i + 1) % 10]], mat, col, both=False)
        m.box((x, y, z), (r * 0.35, r * 0.35, 0.02), "matte", 0xe8c040)
    else:
        a = [(x + r * math.cos(turn + i / 3 * math.tau), y + r * math.sin(turn + i / 3 * math.tau), z - r * 0.3) for i in range(3)]
        for i in range(3):
            m.face([a[i], a[(i + 1) % 3], (x, y, z + r * 0.35)], mat, col)
    return m


def heap(m, at, rx, ry, h, q, mat, col, seed=0.0, size=0.045, n=(0, 0, 60)):
    """A pile of round goods: single ones close by, a lumpy mound further away."""
    s = (4, 5, 10)[q]
    rows = (1, 1, 3)[q]
    rings = [[(at[0] + rx * (1 - j / rows * 0.8) * math.cos(i / s * math.tau) * (1 + 0.1 * bump((i, j, seed), 0.7)), at[1] + ry * (1 - j / rows * 0.8) * math.sin(i / s * math.tau), at[2] + h * (j / rows) ** 0.8) for i in range(s)] for j in range(rows + 1)]
    part = Kit().loft(rings, mat, shade(col, 0.6 if q == 2 else 0.9))
    if q == 2:
        k = n[2]
        for i in range(k):
            t = 1 - (i + 0.5) / k
            a = i * 2.399963 + seed
            rr = math.sqrt(t) * 0.98
            z = at[2] + h * (1 - rr) ** 0.9 * 1.02 + size * 0.4
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size * (0.9 + 0.2 * bump((i, seed, 0), 0.37)))
            part._take(bm, mat, shade(col, 0.88 + 0.35 * bump((i * 3, seed, 1), 0.71)), (at[0] + rx * rr * math.cos(a), at[1] + ry * rr * math.sin(a), z), (i, i * 2, 0))
    elif q == 1:
        part.paint(lambda p, n_, c, kk: shade(c, 1 + 0.3 * bump(p, 0.08, seed)))
    return m.join(part)


def grid(m, fn, nx, ny, mat, col):
    """A sheet of (nx) by (ny) squares: fn(u, v) gives the place for u and v from 0 to 1. `col` may be a function of the place."""
    bm = bmesh.new()
    vs = [[bm.verts.new(fn(i / nx, j / ny)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            bm.faces.new([vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]])
    n = len(m.bm.faces)
    m._take(bm, mat, 0xffffff if callable(col) else col)
    if callable(col):
        m.bm.faces.ensure_lookup_table()
        for f in list(m.bm.faces)[n:]:
            for l in f.loops:
                l[m.col] = (*rgb(col(l.vert.co)), 1.0)
    return m
