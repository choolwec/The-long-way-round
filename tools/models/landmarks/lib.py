"""What the landmarks share: a quicker Kit with walls that have real window openings, roofs, rails, plants, lettering and weather."""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *
from mathutils import noise

# Levels: FAR 0, NEAR 1, CLOSE 2.
FAR, NEAR, CLOSE = 0, 1, 2
NAVY, STEEL, DARK, WHITE = 0x2c3e50, 0x9aa0a4, 0x2a2c2e, 0xeceae2
# Dark enough by day to pass for curtains, and lit rooms at night.
LEAFGREEN = 0x1f8a4c
LIT = [0x6b5b42, 0x5f523c, 0x725f42, 0x586066]
# Letters that are pale by day and lit at night.
GLOW = 0xa89c78
GLASS = [0x1c262c, 0x222e34, 0x182024, 0x26343a]


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def lerp(a, b, t):
    return a + (b - a) * t


class M(Kit):
    """A Kit that knows its level and adds plain faces directly."""

    def __init__(self, lod=CLOSE, seed=1):
        super().__init__()
        self.lod = lod
        self.r = random.Random(seed)
        self.panes = []

    def jit(self, c, k=0.06):
        return shade(c, 1 + self.r.uniform(-k, k))

    def poly(self, pts, mat, col):
        """One face, or one colour for each corner when col is a list."""
        if mat == "leaf":
            col = shade(col, 1.35)
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index = MATS.index(mat)
        if isinstance(col, list):
            for l, c in zip(f.loops, col):
                l[self.col] = (*rgb(c), 1.0)
        else:
            c = (*rgb(col), 1.0)
            for l in f.loops:
                l[self.col] = c
        return self

    def strip(self, a, b, mat, col):
        """Quads between two lines of points that share their corners, so the surface is smooth. Faces the right of a when b is above it."""
        va, vb = [self.bm.verts.new(p) for p in a], [self.bm.verts.new(p) for p in b]
        k = MATS.index(mat)
        for i in range(len(a) - 1):
            f = self.bm.faces.new([va[i], va[i + 1], vb[i + 1], vb[i]])
            f.material_index = k
            c = (*rgb(col(i) if callable(col) else col), 1.0)
            for l in f.loops:
                l[self.col] = c
        return self

    def sheet(self, rows, mat, col):
        """A smooth surface over rows of points."""
        vs = [[self.bm.verts.new(p) for p in r] for r in rows]
        k = MATS.index(mat)
        for j in range(len(rows) - 1):
            for i in range(len(rows[0]) - 1):
                f = self.bm.faces.new([vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]])
                f.material_index = k
                c = (*rgb(col(i, j) if callable(col) else col), 1.0)
                for l in f.loops:
                    l[self.col] = c
        return self

    def blk(self, x0, y0, z0, x1, y1, z1, mat, col, sides="tfblr", top=None):
        """A block between two corners: t top, d underside, f front (+x), b back, l left (+y), r right."""
        t = col if top is None else top
        A, B, C, D = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
        def up(p, q):
            return [(*p, z0), (*q, z0), (*q, z1), (*p, z1)]
        for s in sides:
            if s == "t":
                self.poly([(*A, z1), (*B, z1), (*C, z1), (*D, z1)], mat, t)
            elif s == "d":
                self.poly([(*A, z0), (*D, z0), (*C, z0), (*B, z0)], mat, col)
            else:
                p, q = {"r": (A, B), "f": (B, C), "l": (C, D), "b": (D, A)}[s]
                # Tall faces are cut near their ends, so that the shade there does not spread over the whole height.
                cut = self.lod and z1 - z0 > 2.7
                thin = self.lod == NEAR and max(x1 - x0, y1 - y0) < 1.0
                zs = [z0, z1 - 0.8, z1] if cut and thin else [z0, z0 + 0.8, z1 - 0.8, z1] if cut and z1 - z0 > 3.5 else [z0, z1]
                if len(zs) == 2:
                    self.poly(up(p, q), mat, col)
                else:
                    self.sheet([[(*p, z), (*q, z)] for z in zs], mat, col)
        return self

    def bar(self, a, b, w, h, mat, col, ends=False, up=(0, 0, 1)):
        """A square bar from a to b, w across and h high. Thin ones have three sides at NEAR."""
        a, b, up = Vector(a), Vector(b), Vector(up)
        d = (b - a).normalized()
        s = d.cross(up)
        if s.length < 1e-3:
            s = d.cross(Vector((1, 0, 0)))
        s.normalize()
        u = s.cross(d)
        s, u = s * w / 2, u * h / 2
        q = [[p - s - u, p + s - u, p + u] if self.lod == NEAR and max(w, h) < 0.18 else [p - s - u, p + s - u, p + s + u, p - s + u] for p in (a, b)]
        k = len(q[0])
        for i in range(k):
            j = (i + 1) % k
            self.poly([q[0][i], q[0][j], q[1][j], q[1][i]][::-1], mat, col)
        if ends:
            self.poly(q[0], mat, col)
            self.poly(q[1][::-1], mat, col)
        return self

    def rod(self, a, b, r, mat, col, sides=None, r2=None, caps=False):
        return self.tube(a, b, r, mat, col, sides=sides or (3, 5 if r > 0.08 else 3, 8)[self.lod], r2=r2, caps=caps)

    def wall(self, o, u, length, z0, z1, ops, mat, col, depth=0.16, cuts=(), rows=()):
        """A wall with openings, from o along the direction u, seen from its right side.
        Openings: (from, to, bottom, top, kind, more...). Kinds: see _fill. At FAR they lie flat on the wall."""
        ux, uy = u
        nx, ny = uy, -ux
        def P(a, z, out=0.0):
            return (o[0] + ux * a + nx * out, o[1] + uy * a + ny * out, z)
        if self.lod == FAR:
            self.poly([P(0, z0), P(length, z0), P(length, z1), P(0, z1)], mat, col)
            for op in ops:
                self._flat(P, op)
            return self
        aa = sorted({0.0, float(length), *[round(float(c), 4) for c in cuts], *[round(float(v), 4) for op in ops for v in op[:2]]})
        zz = sorted({float(z0), float(z1), *[round(float(c), 4) for c in rows], *[round(float(v), 4) for op in ops for v in op[2:4]]})
        grid = [[self.bm.verts.new(P(a, z)) for a in aa] for z in zz]
        k, c = MATS.index(mat), (*rgb(col), 1.0)
        for j in range(len(zz) - 1):
            for i in range(len(aa) - 1):
                am, zm = (aa[i] + aa[i + 1]) / 2, (zz[j] + zz[j + 1]) / 2
                if any(op[0] < am < op[1] and op[2] < zm < op[3] for op in ops):
                    continue
                f = self.bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
                f.material_index = k
                for l in f.loops:
                    l[self.col] = c
        for op in ops:
            self._fill(P, op, mat, col, depth)
        return self

    def _pane(self, lit=0.33):
        """Material and colour of one pane."""
        return ("lamp", self.r.choice(LIT)) if self.r.random() < lit else ("glass", self.jit(self.r.choice(GLASS), 0.15))

    def _flat(self, P, op):
        a0, a1, b0, b1, kind = op[:5]
        e = 0.05
        if kind in ("win", "arch", "glaze"):
            m, c = self._pane(op[6] if len(op) > 6 else 0.33)
        elif kind in ("void", "hole", "archhole"):
            m, c = "matte", 0x201f1e
        else:
            m, c = "matte", op[5]
        if kind in ("arch", "archhole"):
            r = (a1 - a0) / 2
            self.poly([P(a0, b0, e), P(a1, b0, e), P(a1, b1 - r, e), P(a1 - r * 0.3, b1 - r * 0.3, e), P((a0 + a1) / 2, b1, e), P(a0 + r * 0.3, b1 - r * 0.3, e), P(a0, b1 - r, e)], m, c)
        else:
            self.poly([P(a0, b0, e), P(a1, b0, e), P(a1, b1, e), P(a0, b1, e)], m, c)

    def _fill(self, P, op, mat, col, depth):
        """win: window (frame colour, share lit, panes across, panes up). arch: the same with a round top. glaze: like win with thin bars.
        door: solid door (colour). roll: roller shutter (colour). louvre: slats (colour). void: a dark opening. hole, archhole: nothing behind."""
        a0, a1, b0, b1, kind = op[:5]
        frame = op[5] if len(op) > 5 and op[5] is not None else WHITE
        close = self.lod == CLOSE
        d = {"void": 1.2, "roll": 0.25}.get(kind, depth)
        side = shade(col, 0.93)
        if kind in ("arch", "archhole"):
            r, n = (a1 - a0) / 2, 12 if close else 6 if a1 - a0 > 1.6 else 4
            mid, spring = (a0 + a1) / 2, b1 - r
            arc = [(mid + r * math.cos(t / n * math.pi), spring + r * math.sin(t / n * math.pi)) for t in range(n + 1)]
            h = n // 2
            for part, corner in ((arc[:h + 1], (a1, b1)), (arc[h:], (a0, b1))):
                for p, q in zip(part, part[1:]):
                    self.poly([P(*corner), P(*q), P(*p)], mat, col)
            edge = [(a0, b0), (a1, b0)] + arc
        else:
            edge = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        n = len(edge)
        sill = kind not in ("glaze", "void", "door", "roll", "louvre", "hole", "archhole") and b1 - b0 < 3.0
        for i in range(1 if sill and not close else 0, n):
            p, q = edge[i], edge[(i + 1) % n]
            if abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1e-6:
                self.poly([P(*p), P(*p, -d), P(*q, -d), P(*q)], mat, side)
        if kind in ("hole", "archhole"):
            return
        back = [P(*p, -d) for p in edge]
        if kind == "void":
            self.poly(back, "matte", 0x1c1b1a)
            return
        if kind in ("door", "roll", "louvre"):
            c = op[5]
            if kind == "door":
                self.poly(back, "matte", c)
                w = a1 - a0
                leaves = 2 if w > 1.5 else 1
                if close or w > 1.2:
                    for i in range(leaves):
                        l0, l1 = a0 + w * i / leaves + 0.1, a0 + w * (i + 1) / leaves - 0.1
                        self.poly([P(l0, b0 + (b1 - b0) * 0.52, -d + 0.02), P(l1, b0 + (b1 - b0) * 0.52, -d + 0.02), P(l1, b1 - 0.15, -d + 0.02), P(l0, b1 - 0.15, -d + 0.02)], "glass", GLASS[0])
                        self.poly([P(l0, b0 + 0.15, -d + 0.02), P(l1, b0 + 0.15, -d + 0.02), P(l1, b0 + (b1 - b0) * 0.45, -d + 0.02), P(l0, b0 + (b1 - b0) * 0.45, -d + 0.02)], "matte", shade(c, 1.12))
            else:
                n = max(2, int((b1 - b0) / ((0.12 if close else 0.4) if kind == "roll" else (0.14 if close else 0.3))))
                for i in range(n):
                    p, q = lerp(b0, b1, i / n), lerp(b0, b1, (i + 1) / n)
                    lo, hi = (-d, -d + 0.06) if kind == "roll" else (-d + 0.1, -d)
                    self.poly([P(a0, p, lo), P(a1, p, lo), P(a1, q, hi), P(a0, q, hi)], "matte" if kind == "louvre" else "metal", shade(c, 1.06 if i % 2 else 0.94))
            return
        lit = op[6] if len(op) > 6 else 0.33
        across = op[7] if len(op) > 7 else max(1, round((a1 - a0) / 1.1))
        up = op[8] if len(op) > 8 else 1
        m, c = self._pane(lit)
        if m == "lamp" and a1 - a0 > 2.4:
            c = shade(c, 0.75)
        behind = kind == "win" and not close and a1 - a0 > 1.0 and across * up < 7
        if behind:
            # The frame lies behind, and the panes on it. Added at the end: the reveals would shade the whole frame.
            self.panes.append((back, "matte", shade(frame, 0.8)))
            across, up = min(across, max(1, round((a1 - a0) / 0.7))), min(up, max(1, round((b1 - b0) / 0.7)))
            w, h, t = (a1 - a0) / across, (b1 - b0) / up, 0.05
            for i in range(across):
                for j in range(up):
                    p0, p1, q0, q1 = a0 + i * w + t * (0.6 if i else 1), a0 + (i + 1) * w - t * (0.6 if i < across - 1 else 1), b0 + j * h + t * (0.6 if j else 1), b0 + (j + 1) * h - t * (0.6 if j < up - 1 else 1)
                    self.panes.append(([P(p0, q0, 0.04 - d), P(p1, q0, 0.04 - d), P(p1, q1, 0.04 - d), P(p0, q1, 0.04 - d)], m, c))
            across = up = 1
        else:
            self.poly(back, m, c)
        t = 0.035 if kind == "glaze" else 0.055
        front = -d + 0.05
        def flat(p0, p1, q0, q1):
            self.poly([P(p0, q0, front), P(p1, q0, front), P(p1, q1, front), P(p0, q1, front)], "matte", frame)
            if close:
                if p1 - p0 < q1 - q0:
                    self.poly([P(p0, q0, front), P(p0, q1, front), P(p0, q1, -d), P(p0, q0, -d)], "matte", frame)
                    self.poly([P(p1, q1, front), P(p1, q0, front), P(p1, q0, -d), P(p1, q1, -d)], "matte", frame)
                else:
                    self.poly([P(p0, q1, front), P(p1, q1, front), P(p1, q1, -d), P(p0, q1, -d)], "matte", frame)
        for i in range(1, across):
            a = lerp(a0, a1, i / across)
            top = b1 if kind != "arch" else b1 - (a1 - a0) / 2 + math.sqrt(max(0, ((a1 - a0) / 2) ** 2 - (a - (a0 + a1) / 2) ** 2))
            flat(a - t / 2, a + t / 2, b0, top)
        for i in range(1, up):
            b = lerp(b0, b1, i / up)
            if kind != "arch" or b < b1 - (a1 - a0) / 2:
                flat(a0, a1, b - t / 2, b + t / 2)
        if kind != "arch" and not behind:
            for q in ([(a0, a0 + t, b0, b1), (a1 - t, a1, b0, b1), (a0 + t, a1 - t, b0, b0 + t), (a0 + t, a1 - t, b1 - t, b1)] if close or kind == "win" and (a1 - a0) > 1.0 else []):
                flat(*q)
        if kind != "glaze" and b1 - b0 < 3.0:
            # The sill.
            s = 0.07
            y0, y1, z = a0 - 0.08, a1 + 0.08, b0
            c = mix(col, WHITE, 0.35)
            low = z if close else z - 0.08
            self.poly([P(y0, low, s), P(y1, low, s), P(y1, z, -d), P(y0, z, -d)], "concrete", c)
            if close:
                self.poly([P(y0, z - 0.09, s), P(y1, z - 0.09, s), P(y1, z, s), P(y0, z, s)], "concrete", c)

    def walls(self, x0, y0, x1, y1, z0, z1, fn, mat, col, depth=0.16, only="fblr", rows=()):
        """Four walls of a block. fn(side, length) gives the openings of the front, back, left and right."""
        for s, o, u, n in (("f", (x1, y0), (0, 1), y1 - y0), ("l", (x1, y1), (-1, 0), x1 - x0), ("b", (x0, y1), (0, -1), y1 - y0), ("r", (x0, y0), (1, 0), x1 - x0)):
            if s in only:
                self.wall(o, u, n, z0, z1, fn(s, n) if fn else [], mat, col, depth, rows=rows)
        return self

    def gable_end(self, a, b, z, rise, mat, col, n=5):
        """The three-cornered wall under a gable, from a to b seen from its right side, in level strips so that shade stays at the edges."""
        n = n if self.lod else 1
        a, b = Vector((*a, z)), Vector((*b, z))
        mid = (a + b) / 2 + Vector((0, 0, rise))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            p = [a.lerp(mid, t0), b.lerp(mid, t0), b.lerp(mid, t1), a.lerp(mid, t1)]
            if i == n - 1:
                p = p[:3]
            k = 4 if self.lod and i < n - 1 else 1
            for j in range(k):
                q = [p[0].lerp(p[1], j / k), p[0].lerp(p[1], (j + 1) / k), p[3].lerp(p[2], (j + 1) / k), p[3].lerp(p[2], j / k)] if k > 1 else p
                self.poly(q, mat, col)
        return self

    def flat_roof(self, x0, y0, x1, y1, z, col, edge=0.9, wide=0.25, wall=0xd8d4c8, coping=0xc4c0b6, floor=0x9a968e):
        """A flat roof behind a parapet. The outer walls should reach z + edge."""
        w = wide
        if self.lod == FAR:
            self.poly([(x0, y0, z + edge), (x1, y0, z + edge), (x1, y1, z + edge), (x0, y1, z + edge)], "concrete", coping)
            self.poly([(x0 + w, y0 + w, z + edge + 0.03), (x1 - w, y0 + w, z + edge + 0.03), (x1 - w, y1 - w, z + edge + 0.03), (x0 + w, y1 - w, z + edge + 0.03)], "concrete", shade(floor, 0.85))
            return self
        self.ground(x0 + w, y0 + w, x1 - w, y1 - w, z, "concrete", floor, step=2.5 if self.lod == NEAR else 1.5, vary=0.05)
        a, b = [(x0 + w, y0 + w), (x1 - w, y0 + w), (x1 - w, y1 - w), (x0 + w, y1 - w)], z + edge
        for i in range(4):
            p, q = a[i], a[(i + 1) % 4]
            self.poly([(*q, z), (*p, z), (*p, b), (*q, b)], "concrete", wall)
        e = 0.06
        for X0, Y0, X1, Y1 in ((x0 - e, y0 - e, x1 + e, y0 + w), (x0 - e, y1 - w, x1 + e, y1 + e), (x0 - e, y0 + w, x0 + w, y1 - w), (x1 - w, y0 + w, x1 + e, y1 - w)):
            self.blk(X0, Y0, b, X1, Y1, b + 0.1, "concrete", coping)
        return self

    def ground(self, x0, y0, x1, y1, z, mat, col, step=2.0, vary=0.0, up=True):
        """A level floor cut into squares, so that shade can fall on it."""
        step = 1e9 if self.lod == FAR else step * 1.4 if self.lod == NEAR else step
        nx, ny = max(1, math.ceil((x1 - x0) / step)), max(1, math.ceil((y1 - y0) / step))
        self.sheet([[(lerp(x0, x1, i / nx), lerp(y0, y1, j / ny), z) for i in range(nx + 1)] for j in range(ny + 1)], mat, (lambda i, j: self.jit(col, vary)) if vary else col)
        return self

    def slope(self, a, b, c, d, mat, col, across=1.0, along=1, vary=0.07, thick=0.0, rib=False):
        """A roof slope of sheets: eaves from a to b, ridge from d to c. Sheets run from eaves to ridge and vary a little. thick adds the eaves edge."""
        a, b, c, d = map(Vector, (a, b, c, d))
        n = max(1, round((b - a).length / across)) if self.lod else max(1, round((b - a).length / across / 4))
        up = (b - a).cross(d - a).normalized()
        along = max(1, along // 2) if self.lod == NEAR else along
        for i in range(n):
            col1 = self.jit(col, vary)
            for j in range(along if self.lod else 1):
                k = along if self.lod else 1
                def at(s, t):
                    return a.lerp(b, s).lerp(d.lerp(c, s), t)
                lift = up * 0.03 * (k - j if k > 1 else 0)
                p = [at(i / n, j / k) + lift, at((i + 1) / n, j / k) + lift, at((i + 1) / n, (j + 1) / k) + lift, at(i / n, (j + 1) / k) + lift]
                c1 = self.jit(col1, vary * 0.6)
                self.poly(p, "roof", c1)
                if rib and self.lod:
                    w = (b - a).normalized() * 0.05
                    m0, m1 = p[0], p[3]
                    self.poly([m0 - w, m0 + up * 0.07, m1 + up * 0.07, m1 - w], "roof", shade(c1, 1.05))
                    self.poly([m0 + up * 0.07, m0 + w, m1 + w, m1 + up * 0.07], "roof", shade(c1, 0.8))
        if thick:
            t = Vector((0, 0, -thick))
            self.poly([a + t, b + t, b, a], "roof", shade(col, 0.8))
            self.poly([b + t, c + t, c, b], "roof", shade(col, 0.75))
            self.poly([d + t, a + t, a, d], "roof", shade(col, 0.75))
            self.poly([a + t, d + t, c + t, b + t], "roof", shade(col, 0.55))
        return self

    def gable(self, x0, y0, x1, y1, z, rise, col, over=0.5, ridge="x", across=1.0, along=1, thick=0.12, wall=None, rib=False, wmat="concrete"):
        """A roof with two slopes on a block, its ridge along x or y, with the wall under each gable."""
        o = over
        if ridge == "x":
            m, k = (y0 + y1) / 2, rise / ((y1 - y0) / 2)
            e = z - o * k
            self.slope((x0 - o, y0 - o, e), (x1 + o, y0 - o, e), (x1 + o, m, z + rise), (x0 - o, m, z + rise), "roof", col, across, along, thick=thick, rib=rib)
            self.slope((x1 + o, y1 + o, e), (x0 - o, y1 + o, e), (x0 - o, m, z + rise), (x1 + o, m, z + rise), "roof", col, across, along, thick=thick, rib=rib)
            if wall is not None:
                self.gable_end((x1, y0), (x1, y1), z, rise, wmat, wall)
                self.gable_end((x0, y1), (x0, y0), z, rise, wmat, wall)
            if self.lod:
                self.bar((x0 - o, m, z + rise + 0.03), (x1 + o, m, z + rise + 0.03), 0.36, 0.1, "roof", shade(col, 0.88), True)
        else:
            m, k = (x0 + x1) / 2, rise / ((x1 - x0) / 2)
            e = z - o * k
            self.slope((x1 + o, y0 - o, e), (x1 + o, y1 + o, e), (m, y1 + o, z + rise), (m, y0 - o, z + rise), "roof", col, across, along, thick=thick, rib=rib)
            self.slope((x0 - o, y1 + o, e), (x0 - o, y0 - o, e), (m, y0 - o, z + rise), (m, y1 + o, z + rise), "roof", col, across, along, thick=thick, rib=rib)
            if wall is not None:
                self.gable_end((x1, y1), (x0, y1), z, rise, wmat, wall)
                self.gable_end((x0, y0), (x1, y0), z, rise, wmat, wall)
            if self.lod:
                self.bar((m, y0 - o, z + rise + 0.03), (m, y1 + o, z + rise + 0.03), 0.36, 0.1, "roof", shade(col, 0.88), True)
        return self

    def rail(self, pts, h=1.05, col=STEEL, every=1.5, bars=2, mat="metal", r=0.025):
        """A handrail along points on the floor. Nothing at FAR."""
        if self.lod == FAR:
            return self
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b)
            n = max(1, round((b - a).length / every))
            for i in range(n + 1):
                p = a.lerp(b, i / n)
                self.rod(p, p + Vector((0, 0, h)), r, mat, col, sides=6 if self.lod == CLOSE else 3)
            for k in range(bars if self.lod == CLOSE else 1):
                z = Vector((0, 0, h * (1 - k / max(bars, 1) * 0.9)))
                self.rod(a + z, b + z, r, mat, col, sides=6 if self.lod == CLOSE else 3)
        return self

    def text(self, words, at, size, col, mat="matte", turn=0.0, deep=0.08, wide=None, middle=True):
        """Raised letters on a wall, read from the front (+x) at turn 0. Bold enough to be read from afar. Middle of the words at at."""
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.size = words, size
        cu.resolution_u = 1 if self.lod == FAR or self.lod == NEAR and size < 0.6 else (1, 2, 4)[self.lod]
        cu.extrude = deep / 2 if self.lod == CLOSE else 0.0
        cu.font = bpy.data.fonts.get("Inter SemiBold") or bpy.data.fonts.load(os.path.join(ROOT, "crates/app/assets/fonts/Inter-SemiBold.otf"), check_existing=True)
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        ob = bpy.data.objects.new("t", cu)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.update()
        bm = bmesh.new()
        me = bpy.data.meshes.new_from_object(ob, depsgraph=bpy.context.evaluated_depsgraph_get())
        bm.from_mesh(me)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        if wide:
            w = max(v.co.x for v in bm.verts) - min(v.co.x for v in bm.verts)
            bm.transform(Matrix.Diagonal((wide / w, 1, 1, 1)))
        # Written along x and seen from above: stand it up to run along y and look to x.
        bm.transform(Matrix(((0, 0, 1, deep / 2), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        return self._take(bm, mat, col, at, (0, 0, turn))

    def leaves(self, at, r, col=0x4a632f, n=None, flat=0.8):
        """A clump of foliage: leaf cards over a ball."""
        at = Vector(at)
        if self.lod == FAR:
            # A lump with five sides.
            a = self.r.uniform(0, 1)
            ring = [at + Vector((r * math.cos(a + i / 5 * math.tau), r * math.sin(a + i / 5 * math.tau), 0)) * self.r.uniform(0.9, 1.15) for i in range(5)]
            for i in range(5):
                p, q = ring[i], ring[(i + 1) % 5]
                self.poly([p, q, at + Vector((0, 0, r * flat * 1.05))], "leaf", self.jit(col, 0.12))
                self.poly([q, p, at - Vector((0, 0, r * flat * 0.6))], "leaf", self.jit(shade(col, 0.62), 0.1))
            return self
        n = n or (0, 32 if r > 1 else 20, 120)[self.lod]
        s = r * (0, 0.86 if r > 1 else 1.05, 0.48)[self.lod]
        for i in range(n):
            z = 1 - (i + 0.5) / n * 1.7
            a = i * 2.399963 + self.r.uniform(-0.3, 0.3)
            q = math.sqrt(max(0, 1 - z * z))
            d = Vector((q * math.cos(a), q * math.sin(a), z * flat))
            p = at + d * r * self.r.uniform(0.75, 1.02)
            nrm = (d + Vector([self.r.uniform(-0.5, 0.5) for _ in range(3)])).normalized()
            t = nrm.orthogonal().normalized()
            t.rotate(__import__("mathutils").Quaternion(nrm, self.r.uniform(0, 6.3)))
            b = nrm.cross(t)
            c = shade(col, (0.6 + 0.45 * (z + 1) / 2) * self.r.uniform(0.85, 1.15))
            k = self.r.uniform(0.75, 1.2) * s / 2
            self.poly([p - t * k, p - b * k * 0.6, p + t * k, p + b * k * 0.6], "leaf", c)
            self.poly([p + b * k * 0.6, p + t * k, p - b * k * 0.6, p - t * k], "leaf", shade(c, 0.8))
        return self

    def tree(self, at, h=6.0, col=0x4a632f):
        x, y, z = at
        self.rod((x, y, z - 0.1), (x, y, z + h * 0.55), h * 0.028, "bark", 0x6e5a48, sides=(3, 5, 8)[self.lod], r2=h * 0.018)
        for i in range((2, 5, 6)[self.lod]):
            a = i * 2.4 + self.r.uniform(0, 1)
            q = h * (0.2 if i else 0.0)
            p = (x + q * math.cos(a), y + q * math.sin(a), z + h * (0.86 if i == 0 else self.r.uniform(0.6, 0.76)))
            if self.lod and i:
                self.rod((x, y, z + h * 0.42), p, h * 0.012, "bark", 0x6e5a48, sides=3)
            self.leaves(p, h * 0.24, col)
        return self

    def palm(self, at, h=7.0, fronds=None):
        x, y, z = at
        lean = self.r.uniform(-0.06, 0.06)
        pts = [(x + lean * h * (i / 4) ** 2, y + lean * h * 0.5 * (i / 4), z + h * i / 4) for i in range(5)]
        if self.lod == FAR:
            self.rod(pts[0], pts[-1], 0.16, "bark", 0x7d6b56, sides=3)
        else:
            self.sweep(pts, [0.24, 0.18, 0.16, 0.15, 0.17], "bark", 0x7d6b56, sides=(3, 5, 8)[self.lod])
        t = Vector(pts[-1])
        n = fronds or (5, 9, 16)[self.lod]
        for i in range(n):
            a = i / n * math.tau + self.r.uniform(-0.15, 0.15)
            long, up = h * self.r.uniform(0.3, 0.38), self.r.uniform(0.1, 0.9)
            k = (2, 3, 6)[self.lod]
            d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            mid = [t + d * long * (j / k) + Vector((0, 0, long * (up * (j / k) - 1.15 * (j / k) ** 2))) for j in range(k + 1)]
            c = shade(0x4a6630, self.r.uniform(0.8, 1.15))
            if self.lod == FAR:
                self.poly([mid[0], mid[1] - s * 0.4, mid[1] + s * 0.4], "leaf", c)
                self.poly([mid[1] - s * 0.4, mid[2], mid[1] + s * 0.4], "leaf", shade(c, 0.85))
                continue
            for j in range(k):
                w0, w1 = [0.42 * math.sin(math.pi * min(0.97, 0.12 + 0.88 * q / k)) for q in (j, j + 1)]
                drop = Vector((0, 0, -0.5))
                for g in (1, -1):
                    q = [mid[j], mid[j + 1], mid[j + 1] + s * g * w1 + drop * w1, mid[j] + s * g * w0 + drop * w0]
                    if self.lod:
                        self.poly(q if g < 0 else q[::-1], "leaf", shade(c, 0.7))
                    self.poly(q[::-1] if g < 0 else q, "leaf", c)
        return self

    def ac(self, at, turn=0.0):
        """An air conditioning unit."""
        x, y, z = at
        self.box((x, y, z + 0.45), (0.8, 1.1, 0.8), "metal", self.jit(0xc4c6c4), turn=(0, 0, turn))
        if self.lod:
            self.lathe([(0.32, 0), (0.32, 0.04), (0.05, 0.05), (0, 0.05)], "matte", 0x3a3c3e, at=(x, y, z + 0.85), sides=8 if self.lod == NEAR else 16)
        return self

    def tank(self, at, r=0.75, h=1.6, col=0x2f3a34, stand=0.0):
        """A plastic water tank, on a steel stand if it is high."""
        x, y, z = at
        n = (6, 10, 20)[self.lod]
        if stand:
            q = r * 0.75
            for sx in (-1, 1):
                for sy in (-1, 1):
                    self.bar((x + sx * q * 1.1, y + sy * q * 1.1, z), (x + sx * q, y + sy * q, z + stand), 0.12, 0.12, "metal", 0x6a7074)
            if self.lod:
                for i in range(4):
                    a, b = [(-1, -1), (1, -1), (1, 1), (-1, 1)][i], [(1, -1), (1, 1), (-1, 1), (-1, -1)][i]
                    for lo, hi in ((0.05, 0.5), (0.5, 0.95)):
                        self.bar((x + a[0] * q, y + a[1] * q, z + stand * lo), (x + b[0] * q, y + b[1] * q, z + stand * hi), 0.06, 0.06, "metal", 0x6a7074)
            self.box((x, y, z + stand + 0.06), (r * 2.2, r * 2.2, 0.12), "metal", 0x6a7074)
            z += stand + 0.12
        self.lathe([(r, 0), (r, h * 0.8), (r * 0.8, h * 0.95), (r * 0.25, h), (r * 0.25, h * 1.04), (0, h * 1.04)] if self.lod else [(r, 0), (r, h * 0.85), (0, h)], "matte", col, at=(x, y, z), sides=n)
        return self

    def panels(self, x0, y0, x1, y1, z, tilt=0.22, rows=None):
        """Solar panels on a roof in rows along y, looking north or wherever -x turns out to be."""
        n = rows or max(1, int((x1 - x0) / 2.1))
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            k = 1 if self.lod == FAR else max(1, round((y1 - y0) / 1.05))
            for j in range(k):
                a, b = lerp(y0, y1, j / k) + 0.02, lerp(y0, y1, (j + 1) / k) - 0.02
                p = [(x - 0.8, a, z + 0.25), (x + 0.8, a, z + 0.25 + 1.6 * tilt), (x + 0.8, b, z + 0.25 + 1.6 * tilt), (x - 0.8, b, z + 0.25)]
                self.poly(p, "glass", self.jit(0x1a2a44, 0.12))
                if self.lod == CLOSE:
                    self.poly(p[::-1], "metal", 0x8a8f92)
            if self.lod == NEAR:
                self.poly([(x + 0.8, y0, z + 0.24 + 1.6 * tilt), (x - 0.8, y0, z + 0.24), (x - 0.8, y1, z + 0.24), (x + 0.8, y1, z + 0.24 + 1.6 * tilt)], "metal", 0x8a8f92)
            if self.lod:
                self.bar((x - 0.8, y0, z + 0.23), (x - 0.8, y1, z + 0.23), 0.05, 0.05, "metal", 0xb4b8ba)
                self.bar((x + 0.8, y0, z + 0.23 + 1.6 * tilt), (x + 0.8, y1, z + 0.23 + 1.6 * tilt), 0.05, 0.05, "metal", 0xb4b8ba)
                for j in range(0, k + 1, 3 if self.lod == CLOSE else 6):
                    y = lerp(y0, y1, j / k)
                    self.bar((x + 0.8, y, z), (x + 0.8, y, z + 0.25 + 1.6 * tilt), 0.05, 0.05, "metal", 0xb4b8ba)
        return self

    def hedge(self, a, b, w=0.8, h=0.9, col=0x425a2b):
        """A clipped hedge between two points on the ground."""
        a, b = Vector((*a, 0)), Vector((*b, 0))
        n = max(1, round((b - a).length / (5, 1.5, 0.9)[self.lod]))
        s = (b - a).normalized().cross(Vector((0, 0, 1))) * w / 2
        def row(i, side, z):
            j = 0.0 if self.lod == FAR else 0.10
            return a.lerp(b, i / n) + s * side + Vector((self.r.uniform(-j, j), self.r.uniform(-j, j), z + self.r.uniform(-j, j)))
        lines = [(1.0, 0.0), (1.08, h * 0.55), (0.8, h), (-0.8, h), (-1.08, h * 0.55), (-1.0, 0.0)]
        self.sheet([[row(i, k, z) for i in range(n + 1)] for k, z in lines], "leaf", lambda i, j: shade(col, 1.35 * (0.62, 0.85, 1.05, 0.85, 0.62)[j] * self.r.uniform(0.82, 1.18)))
        for i, turn in ((0, 1), (n, -1)):
            p = [a.lerp(b, i / n) + s * k + Vector((0, 0, z)) for k, z in lines]
            self.poly(p[::turn], "leaf", shade(col, 0.8))
        return self

    def bench(self, at, turn=0.0, long=1.8, col=0x8a5f3c):
        x, y, z = at
        if self.lod == FAR:
            return self
        c, s = math.cos(turn), math.sin(turn)
        def T(a, b):
            return (x + a * c - b * s, y + a * s + b * c)
        if self.lod == NEAR:
            self.bar((*T(0, -long / 2), z + 0.44), (*T(0, long / 2), z + 0.44), 0.45, 0.07, "matte", self.jit(col), True)
            for e in (-1, 1):
                p = [(*T(q, e * long * 0.38), z + h) for q, h in ((-0.2, 0), (0.2, 0), (0.2, 0.42), (-0.2, 0.42))]
                self.poly(p, "metal", 0x4a4e50)
                self.poly(p[::-1], "metal", 0x4a4e50)
            return self
        for i in range(3 if self.lod == CLOSE else 1):
            q = -0.15 + i * 0.16 if self.lod == CLOSE else 0
            self.box((*T(q, 0), z + 0.45), (0.13 if self.lod == CLOSE else 0.45, long, 0.05), "matte", self.jit(col), turn=(0, 0, turn))
        for e in (-1, 1):
            self.box((*T(0, e * long * 0.38), z + 0.21), (0.4, 0.07, 0.42), "metal", 0x4a4e50, turn=(0, 0, turn))
        return self

    def vehicle(self, at, turn, kind, col, stripe=None, seed=0):
        """A parked vehicle, looking along x: ambulance, minibus, bus, lorry (cab and box) or fire."""
        L, W, H = {"ambulance": (5.8, 2.05, 2.6), "minibus": (4.9, 1.8, 2.05), "bus": (11.2, 2.5, 3.1), "lorry": (9.0, 2.45, 3.6), "fire": (7.6, 2.45, 3.2)}[kind]
        m = M(self.lod, seed)
        f, w = L / 2, W / 2
        flat = kind in ("bus", "fire")
        cab = 0 if flat else (1.5 if kind == "ambulance" else 1.1)
        if kind == "lorry":
            m.blk(-f, -w, 0.95, f - 2.2, w, H, "matte", col, "tdfblr")
            m.blk(-f, -0.45, 0.55, f - 0.3, 0.45, 0.95, "metal", 0x3a3d40, "fblr")
            side = [(f - 2.0, 0.5), (f, 0.5), (f, 1.5), (f - 0.25, 2.55), (f - 2.0, 2.65)]
            c = stripe or 0xd8d8d4
        elif flat:
            side = [(-f, 0.38), (f, 0.38), (f + 0.06, 1.3), (f - 0.12, H - 0.12), (f - 0.4, H), (-f + 0.2, H), (-f, H - 0.2)]
            c = col
        else:
            side = [(-f, 0.36), (f, 0.36), (f, 0.95), (f - cab * 0.55, 1.2), (f - cab, 1.95), (f - cab - 0.35, H), (-f + 0.1, H), (-f, H - 0.15)]
            c = col
        top = [0.05 if z < 0.6 else 0.0 if z < H * 0.7 else 0.16 if z > H - 0.05 else 0.05 for _, z in side]
        for s in (1, -1):
            p = [(x, s * (w - t), z) for (x, z), t in zip(side, top)]
            m.poly(p[::-1] if s > 0 else p, "matte", c)
        for i in range(len(side)):
            (x0, z0), (x1, z1) = side[i], side[(i + 1) % len(side)]
            t0, t1 = top[i], top[(i + 1) % len(side)]
            glass = z1 > z0 and z0 > 1.05 and x0 > 0 and z1 - z0 > 0.5 and z0 < 1.9
            m.poly([(x0, -w + t0, z0), (x0, w - t0, z0), (x1, w - t1, z1), (x1, -w + t1, z1)], "matte", c)
            if glass:
                e = 0.02
                u = [(lerp(x0, x1, q) + e, lerp(z0, z1, q) + e) for q in (0.12, 0.9)]
                m.poly([(u[0][0], -w + 0.15, u[0][1]), (u[0][0], w - 0.15, u[0][1]), (u[1][0], w - 0.2, u[1][1]), (u[1][0], -w + 0.2, u[1][1])], "glass", 0x1a2226)
        e = 0.015
        def pane(x0, x1, z0, z1, mat="glass", cc=0x1a2226, lift=e):
            for s in (1, -1):
                y = s * (w + lift - (0.03 if z1 > H * 0.7 else 0))
                p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
                m.poly(p[::-1] if s > 0 else p, mat, cc)
        if kind == "bus":
            for i in range(7):
                pane(-f + 0.4 + i * 1.5, -f + 1.8 + i * 1.5, 1.45, 2.5)
        elif kind == "minibus":
            for i in range(3):
                pane(-f + 0.3 + i * 1.15, -f + 1.35 + i * 1.15, 1.15, 1.72)
        elif kind == "ambulance":
            pane(f - cab - 0.45, f - cab + 0.32, 1.22, 1.85)
            pane(-f + 1.0, -f + 2.2, 1.6, 2.1)
        elif kind == "lorry":
            pane(f - 1.7, f - 0.45, 1.5, 2.3)
        else:
            pane(f - 1.3, f - 0.25, 1.5, 2.6)
            pane(f - 2.6, f - 1.45, 1.5, 2.6)
            for i in range(3):
                pane(-f + 0.4 + i * 1.45, -f + 1.7 + i * 1.45, 0.9, 2.5, "metal", 0x9aa0a4)
        if stripe is not None and kind != "lorry":
            pane(-f + 0.05, f - 0.1, 0.85, 1.12 if kind != "bus" else 1.25, "matte", stripe, 0.022)
        # Back window, lamps, bumpers.
        if kind != "lorry":
            m.poly([(-f - 0.02, w - 0.25, 1.35), (-f - 0.02, -w + 0.25, 1.35), (-f - 0.02, -w + 0.25, H - 0.6), (-f - 0.02, w - 0.25, H - 0.6)], "glass", 0x1a2226)
        for s in (1, -1):
            y0, y1 = sorted((s * (w - 0.1), s * (w - 0.5)))
            m.poly([(f + 0.03, y0, 0.68), (f + 0.03, y1, 0.68), (f + 0.03, y1, 0.92), (f + 0.03, y0, 0.92)], "matte", 0xe8e8e0)
            m.poly([(-f - 0.03, y1, 0.75), (-f - 0.03, y0, 0.75), (-f - 0.03, y0, 1.1), (-f - 0.03, y1, 1.1)], "matte", 0x9a2418)
        if kind in ("ambulance", "fire"):
            x = f - cab - 0.7 if kind == "ambulance" else f - 0.9
            for s, cc in ((1, 0x2a4ad0), (-1, 0xd02a20)):
                m.blk(x - 0.14, min(0, s * 0.7), H, x + 0.14, max(0, s * 0.7), H + 0.14, "matte", cc)
        if kind == "fire":
            for y in (-0.35, 0.35):
                m.bar((-f + 0.2, y, H + 0.25), (f - 1.4, y, H + 0.25), 0.07, 0.1, "metal", 0xc8ccd0, True)
            for i in range(14 if self.lod == CLOSE else 7):
                x = lerp(-f + 0.4, f - 1.6, i / (13 if self.lod == CLOSE else 6))
                m.bar((x, -0.35, H + 0.25), (x, 0.35, H + 0.25), 0.05, 0.05, "metal", 0xc8ccd0)
        r = {"bus": 0.5, "lorry": 0.5, "fire": 0.5}.get(kind, 0.36)
        if self.lod:
            # Bumpers, mirrors, and the gaps round the doors.
            m.blk(f - 0.1, -w + 0.06, 0.34, f + 0.11, w - 0.06, 0.62, "matte", 0x2a2c2e, "tfblr")
            m.blk(-f - 0.1, -w + 0.06, 0.34 if kind != "lorry" else 0.7, -f + 0.1, w - 0.06, 0.6 if kind != "lorry" else 0.95, "matte", 0x2a2c2e, "tfblr")
            zm = 1.95 if kind in ("bus", "fire", "lorry") else 1.3
            xm = f - 0.15 if kind in ("bus", "fire", "lorry") else f - cab * 0.75
            for s in (1, -1):
                m.blk(xm - 0.08, min(s * w, s * (w + 0.24)), zm, xm + 0.04, max(s * w, s * (w + 0.24)), zm + 0.34, "matte", 0x2a2c2e, "tfblr")
            if kind == "bus":
                m.blk(f - 0.3, -0.85, H - 0.52, f + 0.02, 0.85, H - 0.16, "lamp", 0x8a7440, "fblrt")
            lines = {"bus": (f - 1.35, f - 0.45), "minibus": (f - cab - 1.25, f - cab - 0.15), "ambulance": (f - cab - 0.5, f - cab + 0.45), "fire": (f - 1.38, f - 2.66), "lorry": (f - 1.75, f - 0.42)}[kind]
            for x in lines:
                pane(x - 0.012, x + 0.012, 0.5, min(H * 0.86, 2.5), "matte", shade(c, 0.45), 0.024)
            if kind == "ambulance":
                pane(-f + 2.75, -f + 3.35, 1.55, 1.75, "matte", stripe or LEAFGREEN, 0.024)
                pane(-f + 2.95, -f + 3.15, 1.35, 1.95, "matte", stripe or LEAFGREEN, 0.024)
        for x in ((-f * 0.62, f * 0.6) if kind != "lorry" else (-f * 0.75, -f * 0.48, f * 0.78)):
            for s in (1, -1):
                n = (6, 8, 18)[self.lod]
                if self.lod < CLOSE:
                    # Discs, with a tread only where a wheel stands free.
                    def disc(q, y, mat, cc, k=n):
                        p = [(x + q * math.cos(i / k * math.tau), s * y, r + q * math.sin(i / k * math.tau)) for i in range(k)]
                        m.poly(p if s < 0 else p[::-1], mat, cc)
                    if self.lod:
                        if kind == "lorry":
                            m.tube((x, s * (w - 0.28), r), (x, s * (w + 0.02), r), r, "matte", 0x1e1f20, sides=n, caps=False)
                        disc(r * 1.25, w + 0.012, "matte", 0x18191a)
                        disc(r * 0.55, w + 0.035, "metal", 0xa8acae, 6)
                    disc(r, w + 0.022, "matte", 0x1e1f20)
                    continue
                if self.lod:
                    # The dark of the wheel arch.
                    k = 7 if self.lod == NEAR else 12
                    p = [(x + r * 1.28 * math.cos(q / k * math.pi), s * (w + 0.012), max(0.4, r * 0.8) + (r * 1.28) * math.sin(q / k * math.pi)) for q in range(k + 1)]
                    m.poly(p if s < 0 else p[::-1], "matte", 0x18191a)
                m.tube((x, s * (w - 0.28), r), (x, s * (w + 0.02), r), r, "matte", 0x1e1f20, sides=n)
                if self.lod:
                    m.tube((x, s * (w - 0.2), r), (x, s * (w + 0.035), r), r * 0.55, "metal", 0xa8acae, sides=n)
        return self.join(m, at, (0, 0, turn))

    def weather(self, foot=0.9, dust=0x96694a, tone=0.10, streak=0.0, scale=5.0, skip=()):
        """Uneven colour over large surfaces, red dust near the ground, and streaks down walls."""
        still = ("lamp", "glass", "leaf", "siren", "signal") + tuple(skip)
        def fn(p, n, c, k):
            if k in still:
                return c
            v = noise.noise(Vector((p.x, p.y, p.z)) / scale) * 0.6 + noise.noise(Vector((p.x, p.y, p.z)) / (scale * 0.23)) * 0.4
            c = shade(c, 1 + v * tone * 2)
            if n.z > 0.9 and k in ("concrete", "roof") and p.z > 2:
                # Rain leaves marks on flat roofs.
                c = shade(c, 1 - 0.28 * max(0, noise.noise(Vector((p.x, p.y, 9.0)) / 4.0)) - 0.05)
            if streak and abs(n.z) < 0.4:
                s = noise.noise(Vector((p.x * 1.7, p.y * 1.7, 0.0)))
                c = shade(c, 1 - streak * max(0, s))
            if p.z < foot and n.z < 0.7:
                c = mix(c, dust, 0.42 * (1 - max(0, p.z) / foot) ** 1.5)
            return c
        return self.paint(fn)

    def shift(self, x, y):
        self.bm.transform(Matrix.Translation((x, y, 0)))
        self.panes = [([(p[0] + x, p[1] + y, p[2]) for p in pts], mat, col) for pts, mat, col in self.panes]

    def finish(self, strength=0.6, reach=2.6, rays=None):
        # Bent squares would shade themselves.
        self.bm.normal_update()
        bent = [f for f in self.bm.faces if len(f.verts) == 4 and any(abs((v.co - f.verts[0].co).dot(f.normal)) > 0.002 for v in f.verts)]
        bmesh.ops.triangulate(self.bm, faces=bent)
        self.occlude(strength, reach, rays or (12, 20, 28)[self.lod])
        for pts, mat, col in self.panes:
            self.poly(pts, mat, col)
        self.panes = []
        return self

    def join(self, other, at=(0, 0, 0), turn=(0, 0, 0), size=(1, 1, 1)):
        t = Matrix.Translation(at) @ Euler(turn).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        self.panes += [([t @ Vector(p) for p in pts], mat, col) for pts, mat, col in getattr(other, "panes", ())]
        return super().join(other, at, turn, size)


def grid(length, floors, w, h, sill, gap, z0=0.0, storey=3.3, edge=0.8, kind="win", frame=None, lit=0.33, skip=None, *more):
    """Windows in even rows: gap is the distance from one to the next."""
    n = max(1, int((length - 2 * edge + gap - w) / gap))
    a = (length - (n - 1) * gap) / 2
    return [(a + i * gap - w / 2, a + i * gap + w / 2, z0 + f * storey + sill, z0 + f * storey + sill + h, kind, frame, lit, *more) for f in range(floors) for i in range(n) if not (skip and skip(i, f, n))]


def write(name, levels, smooth=35):
    """Like save() in kit.py, but a third smaller: the folder may hold 40 MB. No texture places, which no material here uses."""
    blob, views, accs, nodes, meshes, used, counts = bytearray(), [], [], [], [], [], []

    def put(a, kind, comp, target, **more):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        blob.extend(a.tobytes())
        accs.append({"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": kind, **more})
        return len(accs) - 1

    for word, kit, most in zip(("close", "near", "far"), levels, LIMITS["landmarks"]):
        pos, no, col, _, mi = kit._arrays(smooth)
        counts.append(f"{word} {len(mi)}{' TOO MANY' if len(mi) > most else ''}")
        prims = []
        for m in np.unique(mi):
            if m not in used:
                used.append(m)
            pick = np.repeat(mi == m, 3)
            rows = np.hstack([pos[pick].round(3), no[pick].round(2), (col[pick] * 255).round()]).astype(np.float32)
            rows, ix = np.unique(rows, axis=0, return_inverse=True)
            c4 = np.hstack([rows[:, 6:9], np.full((len(rows), 1), 255, np.float32)])
            small = len(rows) < 65536
            prims.append({"material": used.index(m), "attributes": {
                "POSITION": put(rows[:, :3].copy(), "VEC3", 5126, 34962, min=rows[:, :3].min(0).tolist(), max=rows[:, :3].max(0).tolist()),
                "NORMAL": put(rows[:, 3:6].copy(), "VEC3", 5126, 34962),
                "COLOR_0": put(c4.astype(np.uint8), "VEC4", 5121, 34962, normalized=True)},
                "indices": put(ix.reshape(-1).astype(np.uint16 if small else np.uint32), "SCALAR", 5123 if small else 5125, 34963)})
        meshes.append({"name": word, "primitives": prims})
        nodes.append({"name": word, "mesh": len(meshes) - 1})
    while len(blob) % 4:
        blob.append(0)
    doc = {"asset": {"version": "2.0", "generator": "tools/models/landmarks/lib.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
           "materials": [{"name": MATS[m]} for m in used], "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    path = os.path.join(ROOT, "crates/render/assets/models/landmarks", name + ".glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(blob)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    print(f"{name}: {', '.join(counts)} triangles, {(28 + len(j) + len(blob)) // 1024} kB")


def make(name, build, **k):
    """Builds the three levels and writes the file. Names on the command line pick some of a script's models."""
    import time
    if sys.argv[1:] and name not in sys.argv[1:]:
        return
    t = time.time()
    ms = [build(l) for l in (CLOSE, NEAR, FAR)]
    write(name, ms, **k)
    for w, m in zip(("close", "near", "far"), ms):
        lo = [min(v.co[i] for v in m.bm.verts) for i in range(3)]
        hi = [max(v.co[i] for v in m.bm.verts) for i in range(3)]
        print(f"   {w:6}", " ".join(f"{a:.2f}..{b:.2f}" for a, b in zip(lo, hi)))
    print(f"   {time.time() - t:.0f} s")
