"""Pieces shared by the models of the centre and the works."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from mathutils import noise

WHITE, PALE, STEEL, DARK, BLACK = 0xffffff, 0xd4d6d4, 0x9aa0a4, 0x4a4f54, 0x353a3d
GLASS, YELLOW, RED = 0x1c2a33, 0xd9a02a, 0xb03a2c


def _box(self, at, size, mat, col, turn=(0, 0, 0), bevel=0.0, steps=1, top=(1, 1), _old=Kit.box):
    """As in the kit, but edges are cut off flat: two steps are shaded as one curve, and make flat things look puffed up."""
    return _old(self, at, size, mat, col, turn, bevel, steps, top)


Kit.box = _box


def grime(m, foot=0.25, high=0.6, blot=0.14, size=1.3):
    """Splashes at the foot, and large soft blotches, so that no surface is one flat colour."""
    def f(p, n, c, k):
        if k in ("lamp", "glass", "siren", "headlamp"):
            return c
        s = 1 + blot * noise.noise(Vector((p.x / size + 3.1, p.y / size, p.z / size * 0.6)))
        if foot and abs(n.z) < 0.6:
            s *= 1 - foot + foot * min(1.0, max(0.0, p.z) / high)
        return shade(c, s)
    return m.paint(f)


def fan(m, at, r, sides=20, blades=5, ring=STEEL, h=0.16):
    """A fan lying flat, seen from above: ring, dark well, blades and hub."""
    x, y, z = at
    m.lathe([(r * 1.1, z), (r * 1.06, z + h), (r, z + h), (r * 0.97, z + 0.02), (0, z + 0.02)], "metal", ring, at=(x, y, 0), sides=sides)
    m.lathe([(r * 0.96, z + 0.025), (0, z + 0.026)], "matte", BLACK, at=(x, y, 0), sides=sides)
    for i in range(blades):
        a = i / blades * math.tau
        c, s = math.cos(a), math.sin(a)
        c2, s2 = math.cos(a + 0.62), math.sin(a + 0.62)
        m.face([(x + c * r * 0.2, y + s * r * 0.2, z + h * 0.45), (x + c * r * 0.93, y + s * r * 0.93, z + h * 0.45), (x + c2 * r * 0.93, y + s2 * r * 0.93, z + h * 0.8), (x + c2 * r * 0.2, y + s2 * r * 0.2, z + h * 0.8)], "metal", 0x7d8488)
    if blades:
        m.lathe([(r * 0.2, z + h * 0.3), (r * 0.2, z + h * 0.95), (0, z + h * 1.05)], "metal", DARK, at=(x, y, 0), sides=8)


def light_fan(m, at, r, sides=8, ring=STEEL, h=0.16):
    """The same fan for the middle distance: a ring, a dark well and three blades."""
    x, y, z = at
    m.lathe([(r * 1.1, z), (r * 1.04, z + h)], "metal", ring, at=(x, y, 0), sides=sides)
    disc(m, (x, y, z + h * 0.8), r * 1.04, "matte", BLACK, sides)
    for i in range(3):
        a = i / 3 * math.tau
        c, s, c2, s2 = math.cos(a), math.sin(a), math.cos(a + 0.6), math.sin(a + 0.6)
        m.face([(x, y, z + h), (x + c * r * 0.9, y + s * r * 0.9, z + h), (x + c2 * r * 0.9, y + s2 * r * 0.9, z + h * 1.15)], "metal", 0x7d8488)


def disc(m, at, r, mat, col, sides=8):
    m.face([(at[0] + r * math.cos(i / sides * math.tau), at[1] + r * math.sin(i / sides * math.tau), at[2]) for i in range(sides)], mat, col)


def slats(m, at, size, n, mat, col, side="x", tilt=0.5, thick=0.02):
    """Louvre blades over an opening. `side` is the way it faces; size is (width, height)."""
    for i in range(n):
        z = at[2] - size[1] / 2 + (i + 0.5) * size[1] / n
        blade = size[1] / n * 1.05
        if side in ("x", "-x"):
            s = 1 if side == "x" else -1
            m.box((at[0], at[1], z), (blade * 0.7, size[0], thick), mat, col, turn=(0, tilt * s, 0))
        else:
            s = 1 if side == "y" else -1
            m.box((at[0], at[1], z), (size[0], blade * 0.7, thick), mat, col, turn=(-tilt * s, 0, 0))


def slab(m, x, y, z, mat, col, skip="b", cols=None):
    """A box from its ends, without the faces named in `skip`: f front, k back, l left, r right, t top, b bottom."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    q = {
        "f": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
        "k": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
        "l": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
        "r": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        "t": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        "b": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
    }
    for k, p in q.items():
        if k not in skip:
            m.face(p, mat, (cols or {}).get(k, col))
    return m


def bush(m, at, r, seed, rings=4, sides=7, col=0x46602a):
    """A rounded, uneven shrub. Not `leaf`, which would take the colour of the wall that the prop is given."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=sides, v_segments=rings, radius=1.0)
    for v in bm.verts:
        k = 0.86 + 0.3 * noise.noise(v.co * 1.7 + Vector((seed * 3.7, seed, 0)))
        v.co = Vector((v.co.x * r[0] * k, v.co.y * r[1] * k, v.co.z * r[2] * k))
    return m._take(bm, "roof", shade(col, 0.85 + 0.3 * ((seed * 0.37) % 1)), at)


def shrub(m, at, r, seed, sides, col):
    """The lightest shrub: a point above, a point below and an uneven waist nearer the ground. Two triangles for each side."""
    k = [0.85 + 0.3 * ((seed * 0.37 + i * 0.618) % 1) for i in range(sides)]
    p = [(at[0] + r[0] * k[i] * math.cos(i / sides * math.tau), at[1] + r[1] * k[i] * math.sin(i / sides * math.tau), at[2] + r[2] * 0.3 * k[i]) for i in range(sides)]
    for i in range(sides):
        j = (i + 1) % sides
        m.face([p[i], p[j], (at[0], at[1], at[2] + r[2])], "roof", shade(col, 0.8 + 0.2 * k[i]))
        m.face([p[j], p[i], (at[0], at[1], at[2] - r[2] * 0.4)], "roof", shade(col, 0.7))
    return m


def lean(m, a, b, w, t, mat, col):
    """A flat bar between two points, lying as flat as it can: `w` across, `t` thick."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = Vector((0, 0, 1)).cross(d)
    s = s.normalized() if s.length > 0.01 else Vector((0, 1, 0))
    u = d.cross(s)
    ring = lambda p: [p + s * w / 2 + u * t / 2, p - s * w / 2 + u * t / 2, p - s * w / 2 - u * t / 2, p + s * w / 2 - u * t / 2]
    return m.loft([ring(a), ring(b)], mat, col)


def strip(m, a, b, w, mat, col):
    """The cheapest bar there is, for the middle distance: one flat strip that can be seen from both sides."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = Vector((0, 0, 1)).cross(d)
    s = (s if s.length > 0.05 else Vector((-0.7, 0.7, 0))).normalized() * w / 2
    if abs(d.z) < 0.5:
        s = d.cross(s)
    return m.face([a - s, a + s, b + s, b - s], mat, col, both=True)


def flat(m, a, b, w, out, mat, col):
    """A bar for the middle distance that is only ever seen from the side `out`: two triangles."""
    a, b, out = Vector(a), Vector(b), Vector(out)
    s = out.cross(b - a).normalized() * w / 2
    return m.face([a - s, b - s, b + s, a + s], mat, col)


def rail(m, pts, h=1.0, r=0.022, mat="metal", col=STEEL, sides=6, mid=True, posts=True):
    """A handrail along points on the floor."""
    up = [(p[0], p[1], p[2] + h) for p in pts]
    for a, b in zip(up, up[1:]):
        m.tube(a, b, r, mat, col, sides=sides)
        if mid:
            m.tube((a[0], a[1], a[2] - h * 0.5), (b[0], b[1], b[2] - h * 0.5), r * 0.7, mat, col, sides=max(3, sides - 2), caps=False)
    if posts:
        for p, q in zip(pts, up):
            m.tube(p, q, r, mat, col, sides=sides)


def ladder(m, at, h, side=(1, 0), w=0.42, step=0.3, col=STEEL, sides=5):
    """A ladder standing against a wall; `side` points away from the wall."""
    nx, ny = side
    tx, ty = -ny, nx
    for s in (-1, 1):
        m.tube((at[0] + tx * s * w / 2, at[1] + ty * s * w / 2, at[2]), (at[0] + tx * s * w / 2, at[1] + ty * s * w / 2, at[2] + h), 0.022, "metal", col, sides=sides)
    z = step
    while z < h - 0.1:
        m.tube((at[0] - tx * w / 2, at[1] - ty * w / 2, at[2] + z), (at[0] + tx * w / 2, at[1] + ty * w / 2, at[2] + z), 0.014, "metal", col, sides=3, caps=False)
        z += step
