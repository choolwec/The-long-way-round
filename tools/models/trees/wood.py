"""What the trees and plants share: a kit whose leaves carry their own normals, branches that grow to a set of clumps, and the far crown."""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *
from mathutils.kdtree import KDTree

UP = Vector((0, 0, 1))
LEAF = MATS.index("leaf")
FLAT = Vector((0, 0, 0))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ball(n, rnd=None, jitter=0.0):
    """About even directions over a sphere."""
    out = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.399963 + (rnd.uniform(-1, 1) * jitter if rnd else 0)
        z = clamp(z + (rnd.uniform(-1, 1) * jitter * 1.6 / math.sqrt(n) if rnd else 0), -1, 1)
        r = math.sqrt(1 - z * z)
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return out


class Clump:
    """One lumpy mass of leaves in a crown."""

    def __init__(self, at, r):
        self.c = Vector(at)
        self.r = Vector(r if hasattr(r, "__len__") else (r, r, r * 0.85))

    def on(self, d, k=1.0):
        return self.c + Vector((d.x * self.r.x, d.y * self.r.y, d.z * self.r.z)) * k

    def depth(self, p):
        """0 in the middle, 1 at the skin."""
        q = p - self.c
        return Vector((q.x / self.r.x, q.y / self.r.y, q.z / self.r.z)).length

    def out(self, d):
        return Vector((d.x / self.r.x, d.y / self.r.y, d.z / self.r.z)).normalized()


class Tree(Kit):
    def __init__(self):
        super().__init__()
        self.nrm = self.bm.loops.layers.float_vector.new("nrm")
        self.of = self.bm.faces.layers.int.new("clump")
        self.now = 0  # the clump being made

    def poly(self, pts, cols, nrm=None, mat="leaf", both=0.0):
        """One face with a colour, and perhaps a normal, for each corner. `both`: also the back, in this much of the colour."""
        for side in (1, -1) if both else (1,):
            ps, cs, k = (pts, cols, 1.0) if side == 1 else (pts[::-1], cols[::-1], both)
            f = self.bm.faces.new([self.bm.verts.new(p) for p in ps])
            f.material_index = MATS.index(mat)
            f[self.of] = self.now
            ns = nrm if isinstance(nrm, list) else [nrm or FLAT] * len(ps)
            ns = ns if side == 1 else ns[::-1]
            for l, c, n in zip(f.loops, cs, ns):
                l[self.col] = (*shade(c, k), 1.0)
                l[self.nrm] = n
        return self

    def limb(self, path, rs, col, sides=6, mat="bark", rough=0.0, rnd=None, tip=True):
        """A branch without a lid at its foot. `col` is one colour or a function of (point, place along)."""
        ps = [Vector(p) for p in path]
        d = (ps[1] - ps[0]).normalized()
        s = (Vector((0, 1, 0)) if abs(d.y) < 0.8 else Vector((1, 0, 0))).cross(d).normalized()
        rings, lines = [], [1 + (rnd.uniform(-rough, rough) if rnd else 0) for _ in range(sides)]
        for i, p in enumerate(ps):
            d = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
            s = (s - d * s.dot(d)).normalized()
            t = d.cross(s)
            ring = []
            for k in range(sides):
                a = k / sides * math.tau
                n = s * math.cos(a) + t * math.sin(a)
                ring.append((self.bm.verts.new(p + n * rs[i] * lines[k]), n))
            rings.append(ring)
        c = [rgb(col(p, i / (len(ps) - 1))) if callable(col) else rgb(col) for i, p in enumerate(ps)]
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            for k in range(sides):
                j = (k + 1) % sides
                q = [(a[k], c[i], k, i), (a[j], c[i], j, i), (b[j], c[i + 1], j, i + 1), (b[k], c[i + 1], k, i + 1)]
                f = self.bm.faces.new([x[0][0] for x in q])
                f.material_index = MATS.index(mat)
                for l, x in zip(f.loops, q):
                    l[self.col] = (*shade(x[1], (0.82 + 0.3 * (x[2] * 7 % 5) / 5) * (0.88 + 0.24 * ((x[3] * 3 + x[2] * 5) % 7) / 6) if rough else 1.0), 1.0)
                    l[self.nrm] = x[0][1]
        if tip:
            f = self.bm.faces.new([v[0] for v in rings[-1]])
            f.material_index = MATS.index(mat)
            for l in f.loops:
                l[self.col] = (*c[-1], 1.0)
                l[self.nrm] = d
        return self

    def leaflet(self, base, axis, side, long, wide, n, inner, outer, fold=0.25, bend=0.0, at=0.45, both=0.0):
        """A pointed leaf of two triangles, folded along its rib."""
        nn = side.cross(axis).normalized()
        if nn.dot(n) < 0:
            side, nn = -side, -nn
        mid = base + axis * long * at - nn * fold * wide
        a, b, tip = mid + side * wide * 0.5, mid - side * wide * 0.5, base + axis * long - nn * bend * long
        m = mix(inner, outer, 0.55)
        rib = (nn * 0.35 + n).normalized()
        # Counter-clockwise from outside: base, right, tip, left.
        return self.poly([base, a, tip], [inner, m, outer], [rib, (rib + side * 0.35).normalized(), rib], both=both).poly([base, tip, b], [inner, outer, m], [rib, rib, (rib - side * 0.35).normalized()], both=both)

    def cores(self, clumps, k, col, sides=7, rings=4, rnd=None, low=0.6, lumps=1.0):
        """The dark inside of each clump, so that no daylight shows through it."""
        for self.now, c in enumerate(clumps):
            self.core(c, k, col, sides, rings, rnd, low, lumps, [o for o in clumps if o is not c])
        return self

    def core(self, c, k, col, sides, rings, rnd, low, lumps, others):
        tone = [[1 + (rnd.uniform(-0.16, 0.16) * lumps if rnd else 0) for _ in range(sides)] for _ in range(rings + 1)]
        grid = []
        for i in range(rings + 1):
            t = i / rings * math.pi
            grid.append([Vector((math.sin(t) * math.cos(j / sides * math.tau + i * 0.4), math.sin(t) * math.sin(j / sides * math.tau + i * 0.4), math.cos(t))) for j in range(sides)])
        bump = [[k * (1 + (rnd.uniform(-0.12, 0.12) * lumps if rnd and 0 < i < rings else 0)) for _ in range(sides)] for i in range(rings + 1)]
        put = lambda i, j: (c.on(grid[i][j], bump[i][j]), shade(col, tone[i][j] * (low + (1 - low) * (grid[i][j].z * 0.5 + 0.5))), c.out(grid[i][j]))
        for i in range(rings):
            for j in range(sides):
                q = [put(i, j), put(i + 1, j), put(i + 1, (j + 1) % sides), put(i, (j + 1) % sides)]
                q = q[:3] if i == 0 else q[:2] + q[3:] if i == rings - 1 else q
                if not any(all(o.depth(x[0]) < k * 0.86 for x in q) for o in others):
                    self.poly([x[0] for x in q], [x[1] for x in q], [x[2] for x in q])
        return self

    def dress(self, clumps, count, long, wide, col, rnd, fan=3, spread=0.75, lift=0.35, droop=0.15, fold=0.25, bend=0.1, both=0.0, under=0.35, bury=0.82, up=0.35, middle=None, plain=0.0):
        """Covers clumps with sprays of leaves. `col(place, out, rnd)` gives the inner and outer colour of a spray.
        `under`: how much of the underside gets leaves. `up`: how far the light treats the crown as one soft mass.
        `plain`: one face for each leaf, which starts in the colour of the core beside it and ends this much of the way to `col`."""
        middle = middle or sum((c.c for c in clumps), Vector()) / len(clumps)
        size = [(c.r.x * c.r.y) ** 0.8 + (c.r.x * c.r.z) ** 0.8 * 2 for c in clumps]

        if plain:
            near = [(l.vert.co.copy(), tuple(l[self.col])[:3]) for f in self.bm.faces if f.material_index == LEAF for l in f.loops]
            skin = KDTree(len(near))
            for i, x in enumerate(near):
                skin.insert(x[0], i)
            skin.balance()

        def places(count):
            for i, (c, s) in enumerate(zip(clumps, size)):
                for d in ball(max(6, round(count * s / sum(size))), rnd, 0.5):
                    p = c.on(d, rnd.uniform(0.8, 1.02))
                    if (d.z > -0.25 or rnd.random() < under) and not any(o is not c and o.depth(p) < bury for o in clumps):
                        yield i, c, d, p

        # Many places are inside a neighbour, so try as many as it takes to be left with about `count`.
        tries = count * count / max(1, sum(1 for _ in places(count)))
        for self.now, c, d, p in places(tries):
            n = c.out(d)
            t = n.orthogonal().normalized()
            t = Matrix.Rotation(rnd.uniform(0, math.tau), 3, n) @ t
            axis = (t + n * rnd.uniform(0.2, 1.0) * lift * 2 - UP * droop * rnd.uniform(0.4, 1.6)).normalized()
            side = axis.cross(n).normalized()
            side = (side + n * rnd.uniform(-0.45, 0.45)).normalized()
            away = p - middle
            soft = (n * 0.55 + (away.normalized() if away.length > 0.1 else UP) * 0.35 + UP * up).normalized()
            k = rnd.uniform(0.8, 1.2)
            inner, outer = col(p, n, rnd)
            for i in range(fan):
                a = (i - (fan - 1) / 2) * spread + rnd.uniform(-0.12, 0.12)
                ax = (axis * math.cos(a) + side * math.sin(a)).normalized()
                sd = (side * math.cos(a) - axis * math.sin(a)).normalized()
                m = k * rnd.uniform(0.82, 1.1) * (1 - 0.12 * abs(i - (fan - 1) / 2))
                if plain:
                    here = [near[i][1] for _, i, _ in skin.find_n(p, 4)]
                    here = shade([sum(x) / 4 for x in zip(*here)], rnd.uniform(0.8, 1.2))
                    a, b = p - ax * long * m * 0.4, p + ax * long * m * 0.6
                    self.poly([a + sd * wide * m * 0.5, b, a - sd * wide * m * 0.5][:: 1 if sd.cross(ax).dot(n) > 0 else -1], [shade(here, 1.06), mix(here, outer, plain), here], soft, both=both)
                    continue
                self.leaflet(p - axis * long * k * 0.4, ax, sd, long * m, wide * m, soft, inner, outer, fold=fold, bend=bend * rnd.uniform(0, 1.6), both=both)
        return self

    def _arrays(self, smooth):
        pos, no, lin, uv, mi = super()._arrays(smooth)
        bm = self.bm.copy()
        bmesh.ops.triangulate(bm, faces=bm.faces)
        me = bpy.data.meshes.new("n")
        bm.to_mesh(me)
        bm.free()
        own = np.empty(len(me.loops) * 3, np.float32)
        me.attributes["nrm"].data.foreach_get("vector", own)
        bpy.data.meshes.remove(me)
        own = own.reshape(-1, 3)
        no = np.where((np.linalg.norm(own, axis=1) > 0.5)[:, None], own, no)
        # Leaves have no use for texture places, and without them corners can be shared.
        return pos, no, lin, np.where(np.repeat(mi == LEAF, 3)[:, None], 0.0, uv), mi


def curve(a, b, start, sag, steps, rnd, wander=0.0):
    """From a to b, leaving along `start` and arriving rather upwards."""
    a, b = Vector(a), Vector(b)
    n = (b - a).length
    p1 = a + start.normalized() * n * 0.38
    p2 = b - (Vector((b.x - a.x, b.y - a.y, 0)) * sag + UP * (1 - sag) * n * 0.6).normalized() * n * 0.33
    out = []
    for i in range(steps + 1):
        t = i / steps
        p = a * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + b * t ** 3
        if 0 < i < steps:
            p += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * wander * n
        out.append(p)
    return out


def grow(trunk, ends, rnd, foot, twig=0.035, sag=0.4, steps=5, wander=0.02, forks_from=0.6, power=0.5, follow=0.7, split=0.15):
    """A skeleton: the trunk, and a branch to every end, each leaving the nearest suitable place on what has grown already.
    Gives (path, radii) for every limb, thicker the more it carries.
    `split`: how much longer a branch may be, in metres, to leave the trunk and not another branch."""
    limbs = [{"path": [Vector(p) for p in trunk], "from": None, "load": [0.0] * len(trunk)}]
    mid = Vector(trunk[-1])
    for e in sorted(ends, key=lambda e: (Vector(e) - mid).length):
        e = Vector(e)
        best = None
        for li, l in enumerate(limbs):
            for i, p in enumerate(l["path"]):
                if li == 0 and i < len(trunk) * forks_from or li and i in (0, len(l["path"]) - 1):
                    continue
                d = e - p
                rise = d.z / max(d.length, 0.01)
                cost = d.length * (1 + 1.2 * max(0, 0.35 - rise)) + 0.12 * i / len(l["path"]) + (0.0 if li == 0 else split)
                if best is None or cost < best[0]:
                    best = (cost, li, i)
        _, li, i = best
        l = limbs[li]
        along = (l["path"][min(i + 1, len(l["path"]) - 1)] - l["path"][max(i - 1, 0)]).normalized()
        start = along * follow + (e - l["path"][i]).normalized() * 0.6
        limbs.append({"path": curve(l["path"][i], e, start, sag, steps, rnd, wander), "from": (li, i), "load": [1.0] * (steps + 1)})
        while li is not None:
            for k in range(i + 1):
                limbs[li]["load"][k] += 1.0
            f = limbs[li]["from"]
            li, i = f if f else (None, 0)
    whole = limbs[0]["load"][0]
    out = []
    for n, l in enumerate(limbs):
        rs = []
        for k, w in enumerate(l["load"]):
            t = k / (len(l["load"]) - 1)
            r = twig + (foot - twig) * (max(w, 0.3) / whole) ** power
            rs.append(r * (1 - 0.5 * t) if w <= 1 else r)
        for k in range(1, len(rs)):
            rs[k] = min(rs[k], rs[k - 1])
        out.append((l["path"], rs))
    # The first branch that leaves the top of the trunk is the trunk going on.
    for n, l in enumerate(limbs[1:], 1):
        if l["from"] == (0, len(trunk) - 1):
            (a, ra), (b, rb) = out[0], out.pop(n)
            out[0] = (a + b[1:], ra[:-1] + [max(ra[-1], rb[0])] + rb[1:])
            break
    return out


def coarse(path, rs, skip, keep=0):
    """Fewer places along a branch, but always both of its ends."""
    at = sorted({*range(min(keep, len(path))), *range(keep, len(path), skip), len(path) - 1})
    return [path[i] for i in at], [rs[i] for i in at]


def towards(clumps, high):
    """The way to the clump that the trunk will go on to, so that it does not lean one way and turn back."""
    c = min(clumps, key=lambda c: (c.c - UP * high).length).c
    return math.atan2(c.y, c.x)


def groups(clumps, n, seed=1):
    """Sorts clumps into n neighbourhoods, for the far crown."""
    rnd = random.Random(seed)
    best = None
    for _ in range(60):
        mids = [c.c.copy() for c in rnd.sample(clumps, n)]
        for _ in range(8):
            own = [min(range(n), key=lambda k: (c.c - mids[k]).length) for c in clumps]
            for k in range(n):
                mine = [c for c, o in zip(clumps, own) if o == k]
                if mine:
                    mids[k] = sum((c.c for c in mine), Vector()) / len(mine)
        cost = sum((c.c - mids[o]).length ** 2 for c, o in zip(clumps, own))
        if len(set(own)) == n and (best is None or cost < best[0]):
            best = (cost, own)
    return [[i for i, o in enumerate(best[1]) if o == k] for k in range(n)]


def shell(out, near, clumps, which, sides, angles, col=1.0, seed=3, spread=0.2, fit=0.7, soft=0.3, rough=0.0, size=1.0):
    """Part of the far crown: a skin of few faces drawn over some of the near one's clumps, in the colours found there.
    `angles`: degrees from the top for each ring of corners between the two ends. `fit`: 0 clings to the deepest gaps, 1 to the furthest tips."""
    bm, look = bmesh.new(), []
    pts = []
    for f in near.bm.faces:
        if f.material_index == LEAF and f[near.of] in which:
            bm.faces.new([bm.verts.new(v.co) for v in f.verts])
            pts += [v.co for v in f.verts]
            cs = [l[near.col] for l in f.loops]
            look.append(tuple(sum(x[i] for x in cs) / len(cs) for i in range(3)))
    tree = BVHTree.FromBMesh(bm)
    lo, hi = [Vector([g(p[i] for p in pts) for i in range(3)]) for g in (min, max)]
    hull, middle = Clump((lo + hi) / 2, (hi - lo) / 2), sum((c.c for c in clumps), Vector()) / len(clumps)
    rnd = random.Random(seed)

    def touch(d):
        ks, cs = [], []
        for _ in range(60):
            q = (d + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * spread).normalized()
            a, b = hull.on(q, 2.0), hull.c
            hit = tree.ray_cast(a, (b - a).normalized(), (b - a).length)
            if hit[0] is not None:
                ks.append(hull.depth(hit[0]))
                cs.append(look[hit[2]])
        if not ks:
            return 0.5, (0.2, 0.25, 0.12)
        ks.sort()
        return ks[int((len(ks) - 1) * (fit - rnd.uniform(0, rough)))], tuple(sum(x[i] for x in cs) / len(cs) * col for i in range(3))

    grid = []
    for i, t in enumerate([0, *angles, 180]):
        row = []
        for j in range(1 if t in (0, 180) else sides):
            a, t1 = (j + 0.5 * (i % 2)) / sides * math.tau, math.radians(t)
            d = Vector((math.sin(t1) * math.cos(a), math.sin(t1) * math.sin(a), math.cos(t1)))
            k, c = touch(d)
            k *= size if 0 < i <= len(angles) else 1.0
            p = hull.on(d, k)
            c = shade(c, 1 + rnd.uniform(-0.5, 0.5) * rough)
            row.append((p, c, (hull.out(d) * 0.7 + (p - middle).normalized() * 0.35 + UP * soft).normalized()))
        grid.append(row)
    for i, (a, b) in enumerate(zip(grid, grid[1:])):
        for j in range(sides):
            n = (j + 1) % sides
            if len(a) == 1:
                fs = [[a[0], b[j], b[n]]]
            elif len(b) == 1:
                fs = [[a[j], b[0], a[n]]]
            elif i % 2:
                fs = [[a[j], b[n], a[n]], [a[j], b[j], b[n]]]
            else:
                fs = [[a[j], b[j], a[n]], [a[n], b[j], b[n]]]
            for f in fs:
                out.poly([x[0] for x in f], [x[1] for x in f], [x[2] for x in f])
    bm.free()
    return out


def fringe(out, count, long, wide, col, rnd, droop=0.15, level=0.0):
    """Loose sprays on the outline of a far crown, so that it does not look cut out. `level` spreads them up and down."""
    skin = [v.co.copy() for f in out.bm.faces if f.material_index == LEAF for v in f.verts]
    middle = sum(skin, Vector()) / len(skin)
    for i in range(count):
        a = (i + rnd.uniform(-0.3, 0.3)) / count * math.tau
        d = Vector((math.cos(a), math.sin(a), rnd.uniform(-0.4, 1.0) * level)).normalized()
        p = max(skin, key=lambda p: (p - middle).dot(d))
        n = (UP * (1.2 - level) + d * (0.3 + level) + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0))).normalized()
        axis = (d + Vector((-d.y, d.x, 0)) * rnd.uniform(-0.9, 0.9) - UP * droop).normalized()
        side = axis.cross(n).normalized()
        k = rnd.uniform(0.8, 1.2)
        inner, outer = col(p, n, rnd)
        out.leaflet(p + UP * 0.03 - axis * long * 0.6 * k, axis, side, long * k, wide * k, n, inner, outer, fold=0.1)


def leaf_mean(kit):
    s, t = [0, 0, 0], 0
    for f in kit.bm.faces:
        if f.material_index == LEAF:
            a = f.calc_area()
            t += a
            for l in f.loops:
                for i in range(3):
                    s[i] += l[kit.col][i] * a / len(f.loops)
    return [round(x / max(t, 1e-6), 3) for x in s]
