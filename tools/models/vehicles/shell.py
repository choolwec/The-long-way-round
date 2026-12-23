"""The far versions: a handful of faces drawn from the outline that each vehicle has seen from the side.

Thousands of these are in view at once, so every triangle has to be seen: no undersides, no hidden walls, flat wheels.
Points of the outline are (x, z) or (x, z, bow); bow is how far the corners of the nose turn back there (below 0 at the tail).
"""
from carkit import *


class Shell:
    def __init__(self, width, corner=0.55):
        """width(x, z): half the width of the body. corner: where the turned-back corners begin, as a part of it."""
        self.width, self.corner, self.k = width, corner, Kit()

    def edge(self, p):
        x, z, b = (*p, 0)[:3]
        w = self.width(x, z)
        c = w * self.corner
        return [(x - b, w, z), (x, c, z), (x, -c, z), (x - b, -w, z)] if b else [(x, w, z), (x, -w, z)]

    def across(self, *pts, mat="body", col=0xffffff):
        """Faces from side to side along the outline, which runs from the front over the top to the back."""
        for p, q in zip(pts, pts[1:]):
            a, b = self.edge(p), self.edge(q)
            if len(a) == len(b):
                for i in range(len(a) - 1):
                    self.k.face([a[i], b[i], b[i + 1], a[i + 1]], mat, col)
            elif len(a) > len(b):
                for f in ([a[0], b[0], a[1]], [a[1], b[0], b[1], a[2]], [a[2], b[1], a[3]]):
                    self.k.face(f, mat, col)
            else:
                for f in ([a[0], b[0], b[1]], [a[0], b[1], b[2], a[1]], [a[1], b[2], b[3]]):
                    self.k.face(f, mat, col)
        return self

    def side(self, pts, mat="body", col=0xffffff, off=0.0, sides=(1, -1)):
        """A flat outline on the sides. off: how far it stands out, for windows and stripes."""
        for s in sides:
            f = [Vector((p[0] - (p[2] if len(p) > 2 else 0), (self.width(p[0], p[1]) + off) * s, p[1])) for p in pts]
            n = sum(((a - f[0]).cross(b - f[0]) for a, b in zip(f[1:], f[2:])), Vector())
            self.k.face(f if n.y * s > 0 else f[::-1], mat, col)
        return self

    def end(self, x, pts, mat, col, both=False):
        """A flat piece facing forward (or back where x is below 0), as (y, z) places. x: one place, or one for each point."""
        xs = x if isinstance(x, (list, tuple)) else [x] * len(pts)
        for s in (1, -1) if both else (1,):
            f = [Vector((a, y * s, z)) for a, (y, z) in zip(xs, pts)]
            n = sum(((a - f[0]).cross(b - f[0]) for a, b in zip(f[1:], f[2:])), Vector())
            self.k.face(f if n.x * xs[0] > 0 else f[::-1], mat, col)
        return self

    def lamps(self, x, head, amber, back, tail, amber_back, bow=0.0, tilt=0.0):
        """Lamps as (y0, y1, z0, z1) on the left, repeated on the right. The indicators are single triangles in the outer corner.
        bow: how far the outer edge of the headlamps lies back. tilt: how far their upper edge lies back."""
        for s in (1, -1):
            ind = "indicatorleft" if s > 0 else "indicatorright"
            for x0, lamp, am, mat, col, b, t in ((x, head, amber, "headlamp", HEAD, bow, tilt), (back, tail, amber_back, "taillamp", TAIL, 0.0, 0.0)):
                if x0 is None:
                    continue
                y0, y1, z0, z1 = lamp
                d = 0.012 if x0 > 0 else -0.012
                at = lambda y, z: (x0 + d - b * (y - y0) / (y1 - y0) - t * (z - z0) / (z1 - z0), y * s, z)
                quad = [at(y0, z0), at(y1, z0), at(y1, z1), at(y0, z1)]
                self.k.face(quad if s * x0 > 0 else quad[::-1], mat, col)
                (a0, a1, c0, c1), e = am, Vector((d * 1.2, 0, 0))
                tri = [Vector(at(*p)) + e for p in (((a0, c0), (a1, c0), (a1, c1)) if x0 < 0 else ((a1, c0), (a1, c1), (a0, c1)))]
                self.k.face(tri if s * x0 > 0 else tri[::-1], ind, AMBER)
        return self

    def tyres(self, places, y, r, hub=None, n=6):
        """Wheels as flat dark plates with a light middle: only their lower half and their faces are ever seen."""
        for x in places:
            for s in (1, -1):
                R = r / math.cos(math.pi / n)
                p = [(x + R * math.sin((i + 0.5) / n * math.tau), y * s, r + 0.004 - R * math.cos((i + 0.5) / n * math.tau)) for i in range(n)]
                self.k.face(p[::-1] if s > 0 else p, "matte", 0x222223)
                if hub and (len(places) < 3 or x != places[1]):
                    h = r * 0.62  # One triangle is enough for the light middle.
                    p = [(x + h * math.sin(a), (y + 0.015) * s, r - h * math.cos(a)) for a in (math.pi, math.tau * 5 / 6, math.tau / 6)]
                    self.k.face(p if s < 0 else p[::-1], "metal", hub)
        return self

    def lid(self, x0, x1, wide, z0, z1, mat, col, top=(1, 1), y=0.0, open=()):
        """A box without its underside, for what lies on a roof or a deck. open: more sides to leave out, as (x, y) directions."""
        k = Kit().box(((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, wide, z1 - z0), mat, col, top=top)
        k.bm.normal_update()
        dead = [f for f in k.bm.faces if f.normal.z < -0.9 or any(f.normal.x * x + f.normal.y * y > 0.7 for x, y in open)]
        bmesh.ops.delete(k.bm, geom=dead, context="FACES")
        self.k.join(k)
        return self

    def done(self, reach, below=None):
        return self.k.occlude(0.4, reach=reach)
