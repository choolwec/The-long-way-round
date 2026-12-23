"""Soft shapes for people and animals. A solid is a function that gives each point's distance to its surface;
`skin` covers it with triangles, thins them to a budget and adds them to a Kit.

    body = join(0.03, ball((0, 0, 1), (0.2, 0.1, 0.1)), limb([(0, 0, 1), (0.5, 0, 1)], [0.1, 0.05]))
    skin(kit, body, (-1, -1, 0), (1, 1, 2), 0.01, 400, "body", 0xffffff)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *


# --- solids: each returns a function of an (n, 3) array ---
def ball(c, r, turn=None):
    """A ball or an egg with a radius along each axis."""
    r = np.array([r] * 3 if isinstance(r, (int, float)) else r, np.float32)

    def f(p):
        q = p - np.array(c, np.float32)
        if turn is not None:
            q = q @ np.array(turn.to_3x3() if hasattr(turn, "to_3x3") else turn, np.float32)
        a = np.linalg.norm(q / r, axis=1)
        b = np.linalg.norm(q / (r * r), axis=1)
        return np.where(a < 1e-4, -r.min(), a * (a - 1) / np.maximum(b, 1e-6))
    return f


def cone(a, b, ra, rb):
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    d = b - a
    n = max(float(d @ d), 1e-9)

    def f(p):
        t = np.clip((p - a) @ d / n, 0, 1)
        return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
    return f


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def join(k, *fs):
    """Several solids as one, their seams filled over about `k` metres."""
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            d = smin(d, g(p), k)
        return d
    return f


def limb(pts, rs, k=0.02):
    return join(k, *[cone(a, b, ra, rb) for a, b, ra, rb in zip(pts, pts[1:], rs, rs[1:])])


def stack(rows, power=2.0, axis=2):
    """An upright body: rows of (height, middle x, middle y, half depth x, half width y), rounded between them.
    With axis 0 it lies along x, and rows are (x, middle y, middle z, half width y, half height z)."""
    rows = np.array(sorted(rows), np.float32)
    # Smooth curves through the rows.
    z = rows[:, 0]
    fine = np.linspace(z[0], z[-1], 160)
    cols = []
    for c in range(1, 5):
        y = rows[:, c]
        s = np.gradient(y, z)
        i = np.clip(np.searchsorted(z, fine, side="right") - 1, 0, len(z) - 2)
        h = z[i + 1] - z[i]
        t = (fine - z[i]) / h
        cols.append((2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h * s[i] + (-2 * t**3 + 3 * t**2) * y[i + 1] + (t**3 - t**2) * h * s[i + 1])

    def f(p):
        u = p[:, axis]
        v, w = (p[:, 0], p[:, 1]) if axis == 2 else (p[:, 1], p[:, 2])
        cv, cw, a, b = [np.interp(u, fine, c) for c in cols]
        a, b = np.maximum(a, 1e-3), np.maximum(b, 1e-3)
        k = (np.abs((v - cv) / a) ** power + np.abs((w - cw) / b) ** power) ** (1 / power)
        d = (k - 1) * np.minimum(a, b)
        out = np.maximum(z[0] - u, u - z[-1])
        return np.where(out > 0, np.maximum(d, out), np.maximum(d, out))
    return f


def slab(c, half, r=0.0, turn=None):
    """A box with rounded edges."""
    half = np.array(half, np.float32)

    def f(p):
        q = p - np.array(c, np.float32)
        if turn is not None:
            q = q @ np.array(turn, np.float32)
        q = np.abs(q) - half + r
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def beyond(at, way):
    """Everything on the far side of a plane, seen along `way`."""
    n = np.array(Vector(way).normalized(), np.float32)
    return lambda p: -(p - np.array(at, np.float32)) @ n


def common(*fs, k=0.0):
    return lambda p: -smin_all([-f(p) for f in fs], k)


def smin_all(ds, k):
    d = ds[0]
    for e in ds[1:]:
        d = smin(d, e, k)
    return d


def cut(f, *gs, k=0.0):
    """`f` without the others."""
    return common(f, *[(lambda p, g=g: -g(p)) for g in gs], k=k)


def grown(f, by):
    return lambda p: f(p) - by


def placed(f, at, turn=(0, 0, 0)):
    """A solid moved to `at` and turned, by angles or by a matrix whose columns are its axes."""
    m = turn if isinstance(turn, Matrix) else Euler(turn).to_matrix()
    m = np.array(m, np.float32)
    return lambda p: f((p - np.array(at, np.float32)) @ m)


def mirrored(f):
    """Both a solid on the left and its image on the right."""
    return lambda p: f(np.stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]], 1))


def frame(x, up):
    """Axes from a direction and a rough up, as a matrix for `placed`."""
    x = Vector(x).normalized()
    y = Vector(up).cross(x).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


# --- skin ---
def surface(f, lo, hi, step):
    """Surface nets: one corner in every small cube the surface passes through."""
    lo = np.array(lo, np.float32) - step * 2
    n = np.ceil((np.array(hi, np.float32) + step * 2 - lo) / step).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=np.float32) * step for i in range(3)]
    # A coarse look first: most of the space is nowhere near the surface.
    b = 5
    c = [lo[i] + (np.arange((n[i] + b - 1) // b, dtype=np.float32) * b + (b - 1) / 2) * step for i in range(3)]
    cg = np.stack(np.meshgrid(*c, indexing="ij"), -1).reshape(-1, 3)
    cd = f(cg).reshape([len(x) for x in c]).astype(np.float32)
    v = np.repeat(np.repeat(np.repeat(cd, b, 0), b, 1), b, 2)[: n[0], : n[1], : n[2]].copy()
    near = np.abs(v) < step * b * 1.6
    ix = np.argwhere(near)
    pts = np.stack([ax[i][ix[:, i]] for i in range(3)], 1)
    v[near] = np.concatenate([f(pts[i:i + 400000]) for i in range(0, len(pts), 400000)]) if len(pts) else 0
    s = v < 0
    corner = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    at = lambda a, o: a[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]
    k = sum(at(s, o).astype(np.int8) for o in corner)
    cells = np.argwhere((k > 0) & (k < 8))
    total, count = np.zeros((len(cells), 3), np.float32), np.zeros(len(cells), np.float32)
    for o in corner:
        for a in range(3):
            if o[a]:
                continue
            e = list(o); e[a] = 1
            i, j = cells + o, cells + e
            d0, d1 = v[i[:, 0], i[:, 1], i[:, 2]], v[j[:, 0], j[:, 1], j[:, 2]]
            hit = (d0 < 0) != (d1 < 0)
            t = np.where(hit, d0 / np.where(hit, d0 - d1, 1), 0)
            p = np.tile(np.array(o, np.float32), (len(cells), 1)); p[:, a] += t
            total += p * hit[:, None]; count += hit
    vert = lo + (cells + total / count[:, None]) * step
    name = np.full(n, -1, np.int32)
    name[cells[:, 0], cells[:, 1], cells[:, 2]] = np.arange(len(cells))
    quads = []
    for a in range(3):
        o = [0, 0, 0]; o[a] = 1
        d0, d1 = s[: n[0] - o[0], : n[1] - o[1], : n[2] - o[2]], s[o[0]:, o[1]:, o[2]:]
        for flip in (False, True):
            e = np.argwhere(~d0 & d1 if flip else d0 & ~d1)
            u, w = np.zeros(3, int), np.zeros(3, int)
            u[(a + 1) % 3] = 1; w[(a + 2) % 3] = 1
            g = lambda q: name[q[:, 0], q[:, 1], q[:, 2]]
            q = np.stack([g(e - u - w), g(e - w), g(e), g(e - u)], 1)
            quads.append(q[:, ::-1] if flip else q)
    quads = np.concatenate(quads)
    return vert, quads[(quads >= 0).all(1)]


def skin(kit, f, lo, hi, step, most, mat, col, hide=None, relax=0):
    """Covers `f` between two corners of a box with about `most` triangles. Parts inside `hide` are left out.
    `col` is a colour, or a function of place and normal."""
    v, q = surface(f, lo, hi, step)
    if hide is not None:
        inside = hide(v) < -max(0.004, step)
        q = q[~inside[q].all(1)]
    used, q = np.unique(q, return_inverse=True)
    v, q = v[used], q.reshape(-1, 4)
    me = bpy.data.meshes.new("s")
    me.from_pydata(v.tolist(), [], q.tolist())
    ob = bpy.data.objects.new("s", me)
    bpy.context.collection.objects.link(ob)
    if relax:
        m = ob.modifiers.new("r", "SMOOTH"); m.factor = 0.5; m.iterations = relax
    m = ob.modifiers.new("d", "DECIMATE"); m.ratio = min(1.0, most / max(1, len(q) * 2)); m.use_collapse_triangulate = True
    bm = bmesh.new()
    bm.from_object(ob, bpy.context.evaluated_depsgraph_get())
    # Thinning can leave two faces on the same corners.
    seen, twice = set(), []
    for g in bm.faces:
        k = frozenset(g.verts)
        twice += [g] if k in seen else []
        seen.add(k)
    bmesh.ops.delete(bm, geom=twice, context="FACES_ONLY")
    was = len(kit.bm.faces)
    kit._take(bm, mat, 0xffffff if callable(col) else col)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    if callable(col):
        tint(kit, was, col)
    return kit


def tint(kit, first, fn):
    """Paints the faces from number `first` on: fn(place, normal at the corner) gives a colour."""
    kit.bm.faces.ensure_lookup_table()
    kit.bm.normal_update()
    done = {}
    for f in list(kit.bm.faces)[first:]:
        for l in f.loops:
            if l.vert not in done:
                done[l.vert] = (*rgb(fn(l.vert.co, l.vert.normal)), 1.0)
            l[kit.col] = done[l.vert]
    return kit


def egg(kit, c, r, mat, col, turn=(0, 0, 0), sides=8, rings=4):
    """A small egg from few triangles, for eyes, buttons and bobbles."""
    if isinstance(r, (int, float)):
        r = (r, r, r)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=sides, v_segments=rings, radius=1.0)
    bm.transform(Matrix.Diagonal((*r, 1)))
    return kit._take(bm, mat, col, c, turn)


def mix(a, b, t):
    a, b, t = rgb(a), rgb(b), max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def grain(p, size=0.1, seed=0.0):
    """Smooth noise from 0 to 1."""
    from mathutils import noise
    return 0.5 + 0.5 * noise.noise(Vector(p) / size + Vector((seed, seed * 1.7, -seed)))


def scaled(kit, k):
    kit.bm.transform(Matrix.Diagonal((k, k, k, 1)) if isinstance(k, (int, float)) else Matrix.Diagonal((*k, 1)))
    return kit


# --- few triangles: near and far, which are drawn by the hundred ---
def oval(at, a, b, n=6, turn=0.0, axis=(0, 0, 1), side=(0, 1, 0)):
    """A ring of `n` points about `at`: `a` forwards and `b` sideways, a little wide so that it fills the round shape it stands for."""
    z = Vector(axis).normalized()
    y = (Vector(side) - z * Vector(side).dot(z)).normalized()
    x = y.cross(z)
    k = 1 / (0.5 + 0.5 * math.cos(math.pi / n))
    return [Vector(at) + x * a * k * math.cos(turn + i / n * math.tau) + y * b * k * math.sin(turn + i / n * math.tau) for i in range(n)]


def pipe(kit, rings, mat, cols, ends=(False, False)):
    """Skin over rings. `cols` is one colour, one for each stretch, or a function of the middle of a face. A ring of one point closes it."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = max(len(r) for r in rings)
    made = []
    for k, (a, b) in enumerate(zip(vs, vs[1:])):
        for i in range(n):
            j = (i + 1) % n
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            made.append((bm.faces.new(list(dict.fromkeys(q))), k))
    caps = []
    for r, keep in ((vs[0], ends[0]), (vs[-1], ends[1])):
        if len(r) > 2:
            caps.append((bm.faces.new(r), keep))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    shades = {f: (cols(f.calc_center_median()) if callable(cols) else cols[k] if isinstance(cols, list) else cols) for f, k in made}
    for f, keep in caps:
        shades[f] = cols(f.calc_center_median()) if callable(cols) else cols[-1] if isinstance(cols, list) else cols
    bmesh.ops.delete(bm, geom=[f for f, keep in caps if not keep], context="FACES_ONLY")
    paint = [shades[f] for f in bm.faces]
    was = len(kit.bm.faces)
    kit._take(bm, mat, 0xffffff)
    kit.bm.faces.ensure_lookup_table()
    for f, c in zip(list(kit.bm.faces)[was:], paint):
        for l in f.loops:
            l[kit.col] = (*rgb(c), 1.0)
    return kit


def rod(kit, pts, rs, mat, cols, n=3, turn=0.0, ends=(False, False)):
    """A thin limb through points, as few faces as it takes."""
    ps = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(ps):
        d = ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]
        side = (0, 1, 0) if abs(d.normalized().y) < 0.8 else (1, 0, 0)
        rings.append([p] if rs[i] == 0 else oval(p, rs[i], rs[i], n, turn, d, side))
    return pipe(kit, rings, mat, cols, ends)


def flat(kit, pts, mat, col):
    return kit.face(pts, mat, col, both=True)
