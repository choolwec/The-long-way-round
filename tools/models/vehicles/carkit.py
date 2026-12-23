"""Shared parts for the vehicles: rounded hulls, cutting, wheels, lamps, dust.

A body starts as a smooth closed skin (hull). Windows, lamps, grilles, wheel arches and shut lines are then cut out of it,
so that every edge follows the curve of the panel. Side is +y (left) or -y (right, where the driver sits).
"""
import heapq, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from mathutils import noise

RUBBER, BLACK, TRIM, GLASS = 0x232325, 0x101112, 0x2a2b2d, 0x1a2329
CHROME, STEEL, ALLOY = 0xcfd3d6, 0x9a9ea2, 0xb9bdc1
HEAD, HEAD_DIM, TAIL, TAIL_DIM, AMBER = 0xfffaf0, 0x9da5ab, 0xb81412, 0x7a0d0c, 0xe8861a
PLATE_FRONT, PLATE_BACK = 0xe9e7df, 0xe8c53a
DUST = 0xa07a5a
LAMPS = ("lamp", "headlamp", "taillamp", "signal", "siren", "indicatorleft", "indicatorright")
SEAM = 7.0  # colour that marks a hidden wall between two pieces, taken away at the end


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def curve(*pts):
    """A smooth line through (place, value) points that never overshoots."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]

    def at(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(j for j in range(n - 1) if xs[j] <= x)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return (2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (3 * t**2 - 2 * t**3) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1]
    return staticmethod(at)


def lines(lo, hi, r, steps, inner):
    """Grid lines from lo to hi with a rounded band of width r at both ends. inner: how many equal parts, or the lines themselves."""
    band = [r * (1 - math.tan(math.pi / 4 * (1 - i / steps))) for i in range(steps)] if steps else []
    band = [r * (1 - math.tan(math.pi / 4 * (1 - i / steps))) for i in range(steps + 1)] if steps else [0.0]
    a, b = lo + band[-1], hi - band[-1]
    mid = [a + (b - a) * i / inner for i in range(1, inner)] if isinstance(inner, int) else [x for x in inner if a + 1e-4 < x < b - 1e-4]
    return [lo + t for t in band] + mid + [hi - t for t in reversed(band)]


def hull(size, parts, r, steps, fn, mat="body", col=0xffffff):
    """A rounded box ((x0, x1), (y0, y1), (z0, z1)) on a grid, then bent by fn(x, y, z). parts: see lines(), one for each axis."""
    g = [lines(size[a][0], size[a][1], r if isinstance(r, (int, float)) else r[a], steps, parts[a]) for a in range(3)]
    rr = [r] * 3 if isinstance(r, (int, float)) else r
    n = [len(x) for x in g]
    bm = bmesh.new()
    made = {}

    def v(i, j, k):
        key = (i, j, k)
        if key not in made:
            p = [g[0][i], g[1][j], g[2][k]]
            if steps:
                q = [min(size[a][1] - rr[a], max(size[a][0] + rr[a], p[a])) for a in range(3)]
                d = [(p[a] - q[a]) / rr[a] for a in range(3)]
                ln = math.sqrt(sum(x * x for x in d)) or 1.0
                big = max(abs(x) for x in d) or 1.0
                p = [q[a] + d[a] / ln * big * rr[a] for a in range(3)] if big > 0.999 else p
            made[key] = bm.verts.new(fn(*p))
        return made[key]
    X, Y, Z = n[0] - 1, n[1] - 1, n[2] - 1
    for i in range(X):
        for j in range(Y):
            bm.faces.new([v(i, j, 0), v(i, j + 1, 0), v(i + 1, j + 1, 0), v(i + 1, j, 0)])
            bm.faces.new([v(i, j, Z), v(i + 1, j, Z), v(i + 1, j + 1, Z), v(i, j + 1, Z)])
    for i in range(X):
        for k in range(Z):
            bm.faces.new([v(i, 0, k), v(i + 1, 0, k), v(i + 1, 0, k + 1), v(i, 0, k + 1)])
            bm.faces.new([v(i, Y, k), v(i, Y, k + 1), v(i + 1, Y, k + 1), v(i + 1, Y, k)])
    for j in range(Y):
        for k in range(Z):
            bm.faces.new([v(0, j, k), v(0, j, k + 1), v(0, j + 1, k + 1), v(0, j + 1, k)])
            bm.faces.new([v(X, j, k), v(X, j + 1, k), v(X, j + 1, k + 1), v(X, j, k + 1)])
    return Kit()._take(bm, mat, col)


# --- cutting ---
def _object(k):
    ob = bpy.data.objects.new("cut", k._mesh())
    bpy.context.collection.objects.link(ob)
    return ob


def _kit(bm):
    """A Kit from a bmesh that has colours of its own."""
    out = Kit()
    col = bm.loops.layers.float_color["col"]
    new = {v: out.bm.verts.new(v.co) for v in bm.verts}
    for f in bm.faces:
        try:
            g = out.bm.faces.new([new[v] for v in f.verts])
        except ValueError:
            continue
        g.material_index = f.material_index
        for a, b in zip(g.loops, f.loops):
            a[out.col] = b[col]
    bm.free()
    return out


def boolean(a, b, op):
    if not a.bm.faces or not b.bm.faces:
        return a
    oa, ob = _object(a), _object(b)
    m = oa.modifiers.new("b", "BOOLEAN")
    m.object, m.operation, m.solver, m.material_mode = ob, op, "MANIFOLD", "INDEX"
    bm = bmesh.new()
    bm.from_object(oa, bpy.context.evaluated_depsgraph_get())
    if op == "DIFFERENCE" and len(bm.faces) == len(a.bm.faces) and abs(bm.calc_volume() - a.bm.calc_volume()) < 1e-7:
        print("  a cut changed nothing")
    for o in (oa, ob):
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return _kit(bm)


def split(solid, cutter):
    """(rest, piece): both stay closed; the walls between them are marked and go away in finish()."""
    recolour(cutter, "matte", (SEAM, SEAM, SEAM))
    return boolean(solid, cutter, "DIFFERENCE"), boolean(solid, cutter, "INTERSECT")


def cut(solid, cutter):
    """Takes the cutter away. Its material and colour are seen on the new walls."""
    return boolean(solid, cutter, "DIFFERENCE")


def inlay(solid, cutter, mat, col, move=None, wall=("matte", BLACK)):
    """Cuts a piece out and gives it back in another material, moved a little by move(x, y, z). Returns (rest, piece)."""
    rest, piece = split(solid, cutter)
    tint(piece, mat, col)
    if move:
        bend(piece, move)
    if wall:
        rest = cut(solid, recolour(cutter, *wall))
    return rest, piece


def recolour(k, mat, col, where=None):
    c = (*rgb(col), 1.0)
    for f in k.bm.faces:
        if where and not where(f.calc_center_median()):
            continue
        f.material_index = MATS.index(mat)
        for l in f.loops:
            l[k.col] = c
    return k


def tint(k, mat, col, where=None, only=None):
    """As recolour, but leaves the marked walls alone. only: the material to change."""
    c = (*rgb(col), 1.0)
    for f in k.bm.faces:
        if any(l[k.col][0] > 2 for l in f.loops) or where and not where(f.calc_center_median()) or only and MATS[f.material_index] != only:
            continue
        f.material_index = MATS.index(mat)
        for l in f.loops:
            l[k.col] = c
    return k


def bend(k, fn):
    for v in k.bm.verts:
        v.co = Vector(fn(*v.co))
    return k


def finish(k, below=None):
    """Takes away the marked walls, and what faces down under the height below."""
    k.bm.normal_update()
    dead = [f for f in k.bm.faces if any(l[k.col][0] > 2 for l in f.loops) or below is not None and f.normal.z < -0.7 and f.calc_center_median().z < below]
    bmesh.ops.delete(k.bm, geom=dead, context="FACES")
    bmesh.ops.dissolve_degenerate(k.bm, dist=2e-4, edges=k.bm.edges)
    return k


def unseen(k, solid, deep=0.004):
    """Takes away the faces of k that lie wholly inside the closed kit solid."""
    tree = BVHTree.FromBMesh(solid.bm)

    def inside(p):
        up, n = Vector((0.013, 0.007, 1)).normalized(), 0
        p = p.copy()
        for _ in range(60):
            hit = tree.ray_cast(p, up)
            if hit[0] is None:
                break
            n += 1
            p = hit[0] + up * 1e-4
        near = tree.find_nearest(p)
        return n % 2 == 1
    known = {}
    for v in k.bm.verts:
        near = tree.find_nearest(v.co)
        known[v] = near[3] is not None and near[3] > deep and inside(v.co)
    dead = [f for f in k.bm.faces if all(known[v] for v in f.verts) and inside(f.calc_center_median())]
    bmesh.ops.delete(k.bm, geom=dead, context="FACES")
    return k


def lighten(k, most, slack=1.0):
    """The same body with at most this many triangles, for the near version. Joins corners where the surface is flattest.
    Outlines of windows, lamps, stripes and openings stay where they are: their corners only ever slide along them."""
    bm = k.bm.copy()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=3e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    layer = bm.loops.layers.float_color["col"]
    P = [np.array(v.co, float) for v in bm.verts]
    F, look = {}, {}
    for i, f in enumerate(bm.faces):
        F[i] = [v.index for v in f.verts]
        look[i] = (f.material_index, tuple(round(x, 2) for x in f.loops[0][layer][:3]))
    bm.free()
    at = [set() for _ in P]
    for i, f in F.items():
        for v in f:
            at[v].add(i)
    edges = {}
    for i, f in F.items():
        for a, b in ((0, 1), (1, 2), (2, 0)):
            edges.setdefault(tuple(sorted((f[a], f[b]))), []).append(i)

    def normal(f, u=None, to=None):
        a, b, c = [P[to] if v == u else P[v] for v in f]
        return np.cross(b - a, c - a)
    Q = [np.zeros((4, 4)) for _ in P]

    def plane(n, p, w, vs):
        q = np.append(n, -n @ p)
        for v in vs:
            Q[v] += np.outer(q, q) * w
    for i, f in F.items():
        n = normal(f)
        a = np.linalg.norm(n)
        if a > 1e-10:
            plane(n / a, P[f[0]], a / 2 + 0.002, f)
    line = lambda u, v: len(fs := [i for i in at[u] if v in F[i]]) != 2 or look[fs[0]] != look[fs[1]]
    for (u, v), fs in edges.items():
        if len(fs) != 2 or look[fs[0]] != look[fs[1]]:
            d = P[v] - P[u]
            for i in fs:
                n = np.cross(d, normal(F[i]))
                a = np.linalg.norm(n)
                if a > 1e-10:
                    plane(n / a, P[u], 0.15 * np.linalg.norm(d) + 0.002, (u, v))
    near = lambda u: {v for i in at[u] for v in F[i]} - {u}

    def cost(u, v):
        p = np.append(P[v], 1.0)
        return float(p @ (Q[u] + Q[v]) @ p) + 1e-7 * float(np.sum((P[u] - P[v]) ** 2))
    heap = [(cost(a, b), a, b) for e in edges for a, b in (e, e[::-1])]
    heapq.heapify(heap)
    while len(F) > most and heap:
        c, u, v = heapq.heappop(heap)
        if not at[u] or not at[v] or v not in near(u):
            continue
        now = cost(u, v)
        if now > c * 1.0001 + 1e-12:
            heapq.heappush(heap, (now, u, v))
            continue
        if now > 0.004 * slack:
            break
        marked = [w for w in near(u) if line(u, w)]
        if marked and (len(marked) != 2 or v not in marked):
            continue
        shared = [i for i in at[u] if v in F[i]]
        if len(near(u) & near(v)) != len(shared):
            continue
        ok = True
        for i in at[u]:
            if i in shared:
                continue
            a, b = normal(F[i]), normal(F[i], u, v)
            la, lb = np.linalg.norm(a), np.linalg.norm(b)
            if lb < 1e-7 or la > 1e-7 and a @ b < 0.6 * la * lb:
                ok = False
                break
        if not ok:
            continue
        for i in shared:
            for w in F.pop(i):
                at[w].discard(i)
        for i in at[u]:
            F[i] = [v if w == u else w for w in F[i]]
            at[v].add(i)
        at[u] = set()
        Q[v] += Q[u]
        for w in near(v):
            heapq.heappush(heap, (cost(v, w), v, w))
            heapq.heappush(heap, (cost(w, v), w, v))
    out, new = Kit(), {}
    for i, f in F.items():
        vs = [new.get(v) or new.setdefault(v, out.bm.verts.new(P[v])) for v in f]
        g = out.bm.faces.new(vs)
        g.material_index = look[i][0]
        for l in g.loops:
            l[out.col] = (*look[i][1], 1.0)
    return out


_save = save


def seen(k):
    """Without the triangles that nobody can see: from every side and from above, but not from below."""
    bmesh.ops.triangulate(k.bm, faces=k.bm.faces)
    k.bm.normal_update()
    tree = BVHTree.FromBMesh(k.bm, epsilon=0.0)
    dirs = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e, n in ((-0.03, 24), (0.12, 24), (0.4, 16), (0.75, 12), (1.15, 6)) for a in [(i + e) / n * math.tau for i in range(n)]] + [Vector((0, 0, 1))]
    dead = []
    for f in k.bm.faces:
        a, b, c = [v.co for v in f.verts]
        spots = [a * x + b * y + c * (1 - x - y) + f.normal * 0.002 for x, y in ((1 / 3, 1 / 3), (0.9, 0.05), (0.05, 0.9), (0.05, 0.05), (0.48, 0.48), (0.48, 0.04), (0.04, 0.48))]
        if not any(d.dot(f.normal) > 0.01 and tree.ray_cast(p, d)[0] is None for d in dirs for p in spots):
            dead.append(f)
    bmesh.ops.delete(k.bm, geom=dead, context="FACES")
    return k


def save(group, name, close, near, far, smooth):
    _save(group, name, close=close, near=seen(near), far=seen(far), smooth=smooth)


# --- outlines and cutters ---
def rounded(pts, r, n=3):
    """Rounds the corners of a flat outline. r: one radius or one for each corner."""
    out = []
    rs = [r] * len(pts) if isinstance(r, (int, float)) else r
    for i, p in enumerate(pts):
        a, b, c = Vector(pts[i - 1]), Vector(p), Vector(pts[(i + 1) % len(pts)])
        u, w = (a - b), (c - b)
        ang = u.angle(w)
        if rs[i] <= 0 or n < 1 or ang > 3.05:
            out.append(tuple(b))
            continue
        t = min(rs[i] / math.tan(ang / 2), u.length * 0.48, w.length * 0.48)
        s, e = b + u.normalized() * t, b + w.normalized() * t
        if n == 1:
            out += [tuple(s), tuple(e)]
            continue
        for j in range(n + 1):
            k = j / n
            q = s * (1 - k) ** 2 + b * 2 * k * (1 - k) + e * k * k
            out.append(tuple(q))
    return out


def _put(axis, a, b, c):
    return {"y": (a, c, b), "x": (c, a, b), "z": (a, b, c)}[axis]


def prism(pts, axis, lo, hi, mat="matte", col=BLACK):
    """A flat outline pushed along an axis. Outline in (x, z) for axis y, (y, z) for x and (x, y) for z."""
    bm = bmesh.new()
    a = [bm.verts.new(_put(axis, *p, lo)) for p in pts]
    b = [bm.verts.new(_put(axis, *p, hi)) for p in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Kit()._take(bm, mat, col)


def slot(pts, axis, lo, hi, wide=0.012, closed=False, mat="matte", col=BLACK):
    """A thin groove along a line, for shut lines."""
    n = len(pts)
    ps = [Vector(p) for p in pts]
    L, R = [], []
    for i in range(n):
        a = ps[i - 1] if closed or i else None
        c = ps[(i + 1) % n] if closed or i < n - 1 else None
        d1 = (ps[i] - a).normalized() if a is not None else (c - ps[i]).normalized()
        d2 = (c - ps[i]).normalized() if c is not None else d1
        t = (d1 + d2).normalized()
        nrm = Vector((-t.y, t.x)) * (wide / 2 / max(0.4, t.dot(d1)))
        L.append(ps[i] + nrm)
        R.append(ps[i] - nrm)
    bm = bmesh.new()
    v = [[bm.verts.new(_put(axis, p.x, p.y, h)) for p in side] for side in (L, R) for h in (lo, hi)]
    ll, lh, rl, rh = v
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        bm.faces.new([ll[i], ll[j], lh[j], lh[i]])
        bm.faces.new([rl[i], rh[i], rh[j], rl[j]])
        bm.faces.new([lh[i], lh[j], rh[j], rh[i]])
        bm.faces.new([ll[i], rl[i], rl[j], ll[j]])
    if not closed:
        bm.faces.new([ll[0], lh[0], rh[0], rl[0]])
        bm.faces.new([ll[-1], rl[-1], rh[-1], lh[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Kit()._take(bm, mat, col)


def both(k):
    """With its mirror image on the other side."""
    return k.copy().join(k, size=(1, -1, 1))


def many(*ks):
    out = Kit()
    for k in ks:
        out.join(k)
    return out


class Skin:
    """Finds places on a surface, to put handles, lamps and wipers on it."""

    def __init__(self, k):
        k.bm.normal_update()
        self.tree = BVHTree.FromBMesh(k.bm)

    def hit(self, o, d, off=0.0):
        h = self.tree.ray_cast(Vector(o), Vector(d))
        assert h[0] is not None, f"nothing at {o}"
        return h[0] + h[1] * off

    def side(self, x, z, s=1, off=0.0):
        return self.hit((x, 9 * s, z), (0, -s, 0), off)

    def top(self, x, y, off=0.0):
        return self.hit((x, y, 9), (0, 0, -1), off)

    def front(self, y, z, off=0.0):
        return self.hit((9, y, z), (-1, 0, 0), off)

    def back(self, y, z, off=0.0):
        return self.hit((-9, y, z), (1, 0, 0), off)


def seam(k, skin, pts, view, wide=0.014, step=0.1, lift=0.005, mat="matte", col=0x15171a):
    """A dark line on the skin, for shut lines. view: 1 left side, -1 right side, "top", "front" or "back"."""
    get = {1: lambda a, b: skin.side(a, b, 1, lift), -1: lambda a, b: skin.side(a, b, -1, lift), "top": lambda a, b: skin.top(a, b, lift), "front": lambda a, b: skin.front(a, b, lift), "back": lambda a, b: skin.back(a, b, lift)}[view]
    path = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b) / (step if abs(b[1] - a[1]) > 0.02 or view not in (1, -1) else step * 3)))
        path += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    path.append(pts[-1])
    L, R = [], []
    for i, p in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized() * wide / 2
        L.append(get(p[0] - d.y, p[1] + d.x))
        R.append(get(p[0] + d.y, p[1] - d.x))
    flip = view in (1, "back")
    for i in range(len(path) - 1):
        q = [R[i], R[i + 1], L[i + 1], L[i]]
        k.face(q[::-1] if flip else q, mat, col)
    return k


def grooves(solid, view, *outlines, wide=0.012, deep=None, col=0x0c0d0e):
    """Shut lines, as thin dark strips let into the panels. Returns (solid, strips). view: 1 left, -1 right, 0 both sides, "top", "front" or "back". deep: from where to cut."""
    axis, out = {"top": "z", "front": "x", "back": "x"}.get(view, "y"), Kit()
    for pts in outlines:
        closed = pts[0] == pts[-1]
        ps = pts[:-1] if closed else pts
        for s in (1, -1) if view == 0 else (view,) if axis == "y" else (-1 if view == "back" else 1,):
            a, b = deep if view == "back" else deep * s, 9 * s
            solid, strip = split(solid, slot(ps, axis, min(a, b), max(a, b), wide, closed))
            out.join(tint(strip, "matte", col))
    return solid, finish(out)


# --- parts ---
def wheel(r, half, q, style="steel", rim=0.62, col=ALLOY, spokes=5, dish=0.25, sides=24, hide=0.5):
    """A wheel about the origin with its outer face to +y. q: 0 far, 1 near, 2 close. half: half the width of the tyre."""
    k = Kit()
    turn = (-math.pi / 2, 0, 0)
    dirty = 0x2b2927
    if q == 0:
        k.lathe([(r, -half), (r, half), (0, half)], "matte", 0x2d2c2b, turn=turn, sides=6)
        return k
    n = sides if q == 2 else 12
    R = r * rim
    if q == 1:
        # The tyre runs on the ground only below: what the arch hides is left out, so these wheels are not turned.
        k.lathe([(r, -half), (r, half * 0.85)], "matte", RUBBER, turn=turn, sides=n)
        bmesh.ops.delete(k.bm, geom=[f for f in k.bm.faces if f.calc_center_median().z > r * hide], context="FACES")
        k.lathe([(r, half * 0.85), (R, half * 0.95)], "matte", RUBBER, turn=turn, sides=n)
        if style == "alloy":
            k.lathe([(R, half * 0.95), (0, half * 0.5)], "matte", BLACK, turn=turn, sides=6)
            for i in range(spokes):
                a = i / spokes * math.tau + 0.3
                c, s = math.cos(a), math.sin(a)
                w, u = R * (1.3 if spokes < 7 else 1.0) / spokes, R * 0.97
                k.face([(c * u - s * w, half * 0.97, s * u + c * w), (c * u + s * w, half * 0.97, s * u - c * w), (s * w * 0.6, half * 0.9, -c * w * 0.6), (-s * w * 0.6, half * 0.9, c * w * 0.6)], "metal", col)
        else:
            disc = Kit().lathe([(R, half * min(0.9, 0.9 + dish)), (0, half * max(-0.4, 0.5 + dish))], "metal", col, turn=turn, sides=n)
            for f in disc.bm.faces:
                for l in f.loops:  # Darker towards the edge, where the dish is deepest.
                    l[disc.col] = (*shade(col, 1.0 if l.vert.co.length < R * 0.7 else 0.55), 1.0)
            k.join(disc)
        k.still = True
        return k
    tread = [(r * 0.9, -half), (r, -half * 0.8), (r, half * 0.72), (r * 0.965, half * 0.93), (r * 0.87, half), (R * 1.02, half * 0.86)]
    k.lathe(tread, "matte", RUBBER, turn=turn, sides=n)
    k.lathe([(R * 1.02, half * 0.86), (R * 0.99, half * 0.9), (R * 0.93, half * 0.84), (R * 0.88, half * 0.3)], "metal", col, turn=turn, sides=n)
    if style == "alloy":
        k.lathe([(R * 0.88, half * 0.3), (0, half * 0.25)], "matte", BLACK, turn=turn, sides=12)
        k.lathe([(R * 0.55, half * 0.32), (R * 0.55, half * 0.36), (0, half * 0.37)], "metal", 0x6d7073, turn=turn, sides=16)
        for i in range(spokes):
            a = i / spokes * math.tau + 0.3
            c, s = math.cos(a), math.sin(a)
            p = lambda u, v, w: (c * u - s * v, w, s * u + c * v)
            o, i0 = R * 0.95, R * 0.12
            w0, w1 = R * 0.17, R * 0.12
            f0, f1 = half * 0.80, half * 0.72
            for quad in ([p(o, -w0, f0), p(i0, -w1, f1), p(i0, w1, f1), p(o, w0, f0)], [p(o, w0, f0), p(i0, w1, f1), p(i0, w1, f1 - 0.03), p(o, w0, f0 - 0.04)], [p(i0, -w1, f1), p(o, -w0, f0), p(o, -w0, f0 - 0.04), p(i0, -w1, f1 - 0.03)]):
                k.face(quad, "metal", col)
        k.lathe([(R * 0.26, half * 0.7), (R * 0.24, half * 0.78), (R * 0.15, half * 0.82), (0, half * 0.84)], "metal", shade(col, 0.95), turn=turn, sides=12)
    elif style == "cover":
        k.lathe([(R * 0.88, half * 0.62), (R * 0.5, half * 0.86), (R * 0.2, half * 0.94), (0, half * 0.95)], "metal", col, turn=turn, sides=16)
        for i in range(spokes):
            a = i / spokes * math.tau
            c, s = math.cos(a), math.sin(a)
            p = lambda u, v, w: (c * u - s * v, w, s * u + c * v)
            k.face([p(R * 0.86, -R * 0.09, half * 0.66), p(R * 0.45, -R * 0.045, half * 0.91), p(R * 0.45, R * 0.045, half * 0.91), p(R * 0.86, R * 0.09, half * 0.66)], "matte", BLACK)
    else:
        k.lathe([(R * 0.88, half * 0.3), (R * 0.78, half * 0.28), (R * 0.62, half * (0.3 + dish)), (R * 0.36, half * (0.22 + dish)), (R * 0.30, half * (0.5 + dish)), (0, half * (0.55 + dish))], "metal", col, turn=turn, sides=20)
        for i in range(8):
            a = i / 8 * math.tau
            c, s = math.cos(a), math.sin(a)
            p = lambda u, v, w: (c * u - s * v, w, s * u + c * v)
            u0, u1, y0, y1 = R * 0.66, R * 0.77, half * (0.29 + dish * 0.8), half * 0.33
            k.face([p(u1, -R * 0.09, y1), p(u0, -R * 0.07, y0), p(u0, R * 0.07, y0), p(u1, R * 0.09, y1)], "matte", BLACK)
        for i in range(5):
            a = i / 5 * math.tau + 0.2
            k.tube((math.cos(a) * R * 0.44, half * (0.2 + dish), math.sin(a) * R * 0.44), (math.cos(a) * R * 0.44, half * (0.33 + dish), math.sin(a) * R * 0.44), R * 0.04, "metal", 0x6d7073, sides=3)
    return k


def wheels(k, places, w, y, r):
    """Puts copies of a wheel at each x on both sides, its middle at y."""
    for i, x in enumerate(places):
        spin = 0 if hasattr(w, "still") else i * 0.4
        a = Kit().join(w, turn=(0, spin, 0))
        k.join(a, at=(x, y, r))
        k.join(a, at=(x, -y, r), size=(1, -1, 1))
    return k


def arches(places, r, inner, sides, outer=1.6):
    """Cutters for wheel arches."""
    k = Kit()
    for x in places:
        for s in (1, -1):
            k.tube((x, inner * s, r[1]), (x, outer * s, r[1]), r[0], "matte", BLACK, sides=sides)
    return k


def lip(k, skin, x, z, r, thick, mat, col, floor, n=14, sides=5, flat=0.6):
    """The raised edge round a wheel arch, following the skin."""
    for s in (1, -1):
        a0 = math.asin(max(-1, min(1, (floor - z) / r)))
        path = []
        for i in range(n + 1):
            a = a0 + (math.pi - 2 * a0) * i / n
            px, pz = x + r * math.cos(a), z + r * math.sin(a)
            p = skin.side(px, pz, s, 0.0)
            path.append((px, p.y, pz))
        t = Kit().sweep(path, thick, mat, col, sides=sides)
        k.join(t)
    return k


def lens(k, at, normal, r, mat, col, sides=14, bulge=0.25, ring=None):
    """A round lamp glass on a surface."""
    turn = tuple(Vector(normal).to_track_quat("Z", "Y").to_euler())
    if ring:
        k.lathe([(r * 1.18, -0.02), (r * 1.18, 0.006), (r, 0.012)], *ring, at=at, turn=turn, sides=sides)
    k.lathe([(r, -0.01), (r, 0.008), (r * 0.7, r * bulge * 0.6), (0, r * bulge)], mat, col, at=at, turn=turn, sides=sides)
    return k


def patch(k, skin, view, pts, mat, col, off=0.012):
    """A flat piece laid on the skin, for the far version. view and places as in grooves()."""
    get = {1: lambda a, b: skin.side(a, b, 1), -1: lambda a, b: skin.side(a, b, -1), "front": skin.front, "back": skin.back, "top": skin.top}[view]
    out = {1: (0, off, 0), -1: (0, -off, 0), "front": (off, 0, 0), "back": (-off, 0, 0), "top": (0, 0, off)}[view]
    p = [get(*q) + Vector(out) for q in pts]
    n = (p[1] - p[0]).cross(p[2] - p[1])
    return k.face(p if n.dot(Vector(out)) > 0 else p[::-1], mat, col)


def lamps_far(k, skin, head, amber, tail, amber_back):
    """Square lamps for the far version, each as (y0, y1, z0, z1) on the left side."""
    for s in (1, -1):
        ind = "indicatorleft" if s > 0 else "indicatorright"
        for view, b, mat, col, off in (("front", head, "headlamp", HEAD, 0.015), ("front", amber, ind, AMBER, 0.02), ("back", tail, "taillamp", TAIL, 0.015), ("back", amber_back, ind, AMBER, 0.02)):
            y0, y1, z0, z1 = b
            patch(k, skin, view, [(y0 * s, z0), (y1 * s, z0), (y1 * s, z1), (y0 * s, z1)], mat, col, off)
    return k


def zones(k, fn):
    """Gives each face the material and colour that fn(middle, normal) names, for coarse hulls."""
    k.bm.normal_update()
    for f in k.bm.faces:
        mat, col = fn(f.calc_center_median(), f.normal)
        f.material_index = MATS.index(mat)
        for l in f.loops:
            l[k.col] = (*rgb(col), 1.0)
    return k


def plate(k, at, back, q, wide=0.52, high=0.115, tilt=0.0):
    """A number plate without words, on a dark holder."""
    s = -1 if back else 1
    c = PLATE_BACK if back else PLATE_FRONT
    x, y, z = at
    if q == 2:
        k.box((x, y, z), (0.024, wide + 0.03, high + 0.03), "matte", BLACK, turn=(0, tilt, 0))
        k.box((x + s * 0.009, y, z), (0.016, wide, high), "matte", c, turn=(0, tilt, 0), bevel=0.004, steps=1)
        for i in range(6):  # Marks where letters would be, worn past reading.
            k.box((x + s * 0.018, y - wide * 0.36 + wide * 0.144 * i + (0.012 if i > 2 else -0.012), z), (0.003, wide * 0.07, high * 0.5), "matte", shade(c, 0.55), turn=(0, tilt, 0))
    else:
        e = 0.012 * s
        f = [(x + e, y - wide / 2 * s, z - high / 2), (x + e, y + wide / 2 * s, z - high / 2), (x + e, y + wide / 2 * s, z + high / 2), (x + e, y - wide / 2 * s, z + high / 2)]
        k.face(f, "matte", c)
    return k


def wiper(k, skin, a, b, reach, col=BLACK, off=0.012):
    """A wiper from its foot a to the ends of the blade, places as (y, z) on the windscreen."""
    p = skin.front(*a, 0.005)
    mid = skin.front(b[0], b[1], off + 0.012)
    k.sweep([p, mid], 0.009, "matte", col, sides=4)
    e = [skin.front(b[0] + reach[0] * t, b[1] + reach[1] * t, off) for t in (-1, 0, 1)]
    k.sweep(e, 0.008, "matte", col, sides=4)
    return k


def seat(k, at, col, wide=0.5, high=0.62):
    x, y, z = at
    k.box((x, y, z), (0.5, wide, 0.14), "matte", col, bevel=0.04, steps=1)
    k.box((x - 0.24, y, z + high / 2), (0.12, wide, high), "matte", col, turn=(0, -0.18, 0), bevel=0.04, steps=1)
    k.box((x - 0.33, y, z + high + 0.1), (0.09, wide * 0.5, 0.17), "matte", shade(col, 0.9), turn=(0, -0.18, 0), bevel=0.03, steps=1)
    return k


def driver(k, at, shirt, skin=0x5a3a28, wheel_at=None, hair=0x15110f):
    """Someone at the wheel, seen from the waist up through an open window."""
    x, y, z = at
    k.loft([[(x + dx * sx + ox, y + dy * sy, z + h) for dx, dy in ((1, 0), (0.7, 0.8), (0, 1), (-0.7, 0.8), (-1, 0), (-0.7, -0.8), (0, -1), (0.7, -0.8))]
            for h, sx, sy, ox in ((0.05, 0.13, 0.19, 0.0), (0.3, 0.13, 0.20, -0.03), (0.48, 0.11, 0.22, -0.06), (0.56, 0.06, 0.10, -0.06))], "matte", shirt)
    k.lathe([(0.05, 0.52), (0.055, 0.62), (0.085, 0.66), (0.098, 0.74), (0.09, 0.81), (0, 0.84)], "matte", skin, at=(x - 0.04, y, z), sides=10)
    k.lathe([(0.102, 0.75), (0.097, 0.815), (0.05, 0.85), (0, 0.855)], "matte", hair, at=(x - 0.05, y, z), sides=10)
    if wheel_at:
        for s in (1, -1):
            h = (wheel_at[0] - 0.03, wheel_at[1] + 0.15 * s, wheel_at[2] + 0.06)
            k.sweep([(x - 0.06, y + 0.2 * s, z + 0.46), (x + 0.12, y + 0.25 * s, z + 0.24), h], [0.055, 0.045, 0.035], "matte", skin, sides=6)
    return k


def steering(k, at, r=0.19, tilt=-0.5):
    n = 14
    q = Euler((0, tilt, 0)).to_matrix()
    ring = [Vector(at) + q @ Vector((0, r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau))) for i in range(n + 1)]
    k.sweep(ring, 0.014, "matte", BLACK, sides=5)
    k.box(at, (0.03, r * 1.8, 0.05), "matte", TRIM, turn=(0, tilt, 0))
    return k


def riders(k, skin, places, inset=0.99, off=0.004):
    """People behind the glass, as faint shapes on it: (x, side, height of the shoulders, shirt)."""
    for x, s, h, shirt in places:
        body = [(-0.17, 0), (0.17, 0), (0.17, 0.10), (0.08, 0.17), (-0.08, 0.17), (-0.17, 0.10)]
        head = [(0.085 * math.cos(i / 7 * math.tau), 0.275 + 0.105 * math.sin(i / 7 * math.tau)) for i in range(7)]
        for pts, col in ((body, mix(GLASS, shirt, 0.32)), (head, mix(GLASS, 0x54382a, 0.7))):
            p = [skin.side(x + a, h + b, s) for a, b in pts]
            p = [Vector((q.x, q.y * inset + off * s, q.z)) for q in p]
            k.face(p if s < 0 else p[::-1], "glass", col)
    return k


def grime(k, high=0.75, amount=0.8, seed=0.0, low=0.15, top=0.05):
    """Reddish dust along the bottom, a thin film on top, and slightly uneven colour."""
    body = (0.80, 0.66, 0.53)

    def f(p, n, c, m):
        if m in LAMPS:
            return c
        a = noise.noise(Vector((p.x * 1.7 + seed, p.y * 1.7, p.z * 2.5)))
        b = noise.noise(Vector((p.x * 7 + seed, p.y * 7, p.z * 9)))
        t = 1 - smooth(low, high * (1 + 0.35 * a), p.z)
        d = min(0.9, amount * t * (0.85 + 0.6 * b))
        if n.z > 0.6:
            d = max(d, top * (1 + a))
        c = shade(c, 1 + 0.03 * a)
        if m == "body":
            return tuple(x * (1 + (y - 1) * d) for x, y in zip(c, body))
        if m == "glass":
            d *= 0.4
        return mix(c, DUST, d * 0.75)
    return k.paint(f)
