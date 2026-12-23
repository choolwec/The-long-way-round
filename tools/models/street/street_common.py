"""Shared by the street furniture: posts, sign plates, strokes for letters and figures, dust."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kit import *

STEEL, DARK, RED, WHITE, BLUE = 0xaaa295, 0x2a2c2f, 0xc4241f, 0xf0eee6, 0x1f5fa8
EARTH, RUST = 0xa06a45, 0x7d4a2c


def mix(a, b, k):
    a, b = rgb(a), rgb(b)
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def speck(p, s=7.0):
    """The same number from 0 to 1 for the same place."""
    v = math.sin(round(p[0] * s) * 12.9898 + round(p[1] * s) * 78.233 + round(p[2] * s) * 37.719) * 43758.5453
    return v - math.floor(v)


def finish(m, earth=0.5, high=0.45, uneven=0.07, strength=0.6, reach=None):
    """Shade in corners, red dust near the ground, and slightly uneven colour."""
    m.occlude(strength, reach)

    def fn(p, n, c, k):
        if k in ("lamp", "signal"):
            return c
        d = max(0.0, 1 - p.z / high) ** 1.5 * earth if high > 0 else 0
        return shade(mix(c, EARTH, d * 0.7), 1 - uneven + 2 * uneven * speck(p))
    return m.paint(fn)


# --- for near and far: few triangles, spent on the outline. A street holds hundreds of these things. ---
SIDES = {
    "X": ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), "x": ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)),
    "Y": ((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)), "y": ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)),
    "Z": ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), "z": ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)),
}


def hull(m, at, size, mat, col, faces="xXyYZ", top=(1, 1)):
    """A box without the sides that nobody sees. Capitals are the far sides: X is front, Y left, Z top."""
    for f in faces:
        m.face([tuple(at[i] + s[i] * size[i] / 2 * (top[i] if i < 2 and s[2] > 0 else 1) for i in range(3)) for s in SIDES[f]], mat, col)
    return m


def rod(m, a, b, r, mat, col, r2=None):
    """A bar with three sides and no ends."""
    return m.tube(a, b, r, mat, col, sides=3, r2=r2, caps=False)


def lite(m):
    """The finish for models with few corners, where strong shade would run along a whole side."""
    return finish(m, earth=0.22, high=0.3, strength=0.4, uneven=0.03)


def post(m, h, r0, r1=None, sides=8, mat="metal", col=STEEL, at=(0, 0), z=0.0, cap=True):
    r1 = r0 if r1 is None else r1
    r = lambda t: r0 + (r1 - r0) * t / h
    zs = [0.0, 0.18, 0.5, h] if sides > 5 and h > 1.2 else [0.0, h]
    prof = [(r(t), z + t) for t in zs] + ([(0, z + h)] if cap else [])
    return m.lathe(prof, mat, col, at=(at[0], at[1], 0), turn=(0, 0, math.pi / sides), sides=sides)


def base_plate(m, size, col=STEEL, bolts=True, ribs=0.0, r=0.06):
    m.box((0, 0, 0.012), (size, size, 0.024), "metal", shade(col, 0.85), bevel=0.004, steps=1)
    k = size * 0.36
    for sx in (1, -1):
        for sy in (1, -1):
            if bolts:
                m.lathe([(0.016, 0.02), (0.016, 0.045), (0.007, 0.045), (0.007, 0.07), (0, 0.07)], "metal", shade(col, 0.6), at=(k * sx, k * sy, 0), sides=6)
    if ribs:
        for i in range(4):
            a = i * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            t = Vector((-s, c, 0)) * 0.005
            p = [Vector((c * r * 0.8, s * r * 0.8, 0.024)), Vector((c * size * 0.46, s * size * 0.46, 0.024)), Vector((c * r * 0.8, s * r * 0.8, ribs))]
            m.face([q + t for q in p][::-1], "metal", shade(col, 0.9)).face([q - t for q in p], "metal", shade(col, 0.9))
            m.face([p[1] + t, p[1] - t, p[2] - t, p[2] + t][::-1], "metal", shade(col, 0.9))


# --- signs. A sign looks back along -x, towards the drivers who come along +x. ---
def poly(n, r, turn=0.0):
    return [(r * math.cos(turn + i / n * math.tau), r * math.sin(turn + i / n * math.tau)) for i in range(n)]


def rounded(corners, r, steps=4):
    """Rounds the corners of a flat outline that runs counter-clockwise."""
    out = []
    n = len(corners)
    for i in range(n):
        p, a, b = Vector(corners[i]), Vector(corners[i - 1]), Vector(corners[(i + 1) % n])
        u, v = (a - p).normalized(), (b - p).normalized()
        half = math.acos(max(-1, min(1, u.dot(v)))) / 2
        c = p + (u + v).normalized() * (r / math.sin(half))
        s, e = p + u * (r / math.tan(half)), p + v * (r / math.tan(half))
        for k in range(steps + 1):
            q = s.lerp(e, k / steps) - c
            out.append(tuple(c + q.normalized() * r))
    return out


def on_face(u, v, x, at):
    """Right and up, as the driver sees it."""
    return (at[0] + x, at[1] - u, at[2] + v)


def plate(m, outline, bands, at, thick=0.012, back=0x9d978c, mat="matte"):
    """A flat sign with coloured bands from the edge inwards: [(size from 0 to 1, colour), ...]."""
    n = len(outline)
    ring = lambda k, x: [on_face(u * k, v * k, x, at) for u, v in outline]
    front = [ring(k, -thick) for k, _ in bands]
    for i, (_, c) in enumerate(bands):
        if i + 1 < len(bands):
            a, b = front[i], front[i + 1]
            for j in range(n):
                q = (j + 1) % n
                m.face([a[j], a[q], b[q], b[j]], mat, c)
        else:
            m.face(front[i], mat, c)
    r = ring(1, 0)
    m.face(r[::-1], "metal", back)
    for j in range(n):
        q = (j + 1) % n
        m.face([front[0][q], front[0][j], r[j], r[q]], "metal", shade(back, 0.9))
    return m


def card(m, layers, at, back=0x9d978c):
    """A sign as flat shapes one before the other, from the back to the front: [(outline, colour), ...]."""
    m.face([on_face(u, v, 0, at) for u, v in layers[0][0]][::-1], "metal", back)
    for i, (out, c) in enumerate(layers):
        m.face([on_face(u, v, -0.012 - 0.006 * i, at) for u, v in out], "matte", c)
    return m


def scaled(outline, k):
    return [(u * k, v * k) for u, v in outline]


def stroke(m, path, width, x, at, mat, col, closed=False):
    """A flat line of even width on the face of a sign, for letters, figures and arrows."""
    p = [Vector(q) for q in path]
    n = len(p)
    L, R = [], []
    for i in range(n):
        d0 = p[i] - p[i - 1] if i or closed else p[1] - p[0]
        d1 = p[(i + 1) % n] - p[i] if i + 1 < n or closed else d0
        d0, d1 = d0.normalized(), d1.normalized()
        t = (d0 + d1).normalized() if (d0 + d1).length > 1e-4 else d0
        o = Vector((-t.y, t.x)) * (width / 2 / max(0.4, t.dot(d0)))
        L.append(p[i] + o)
        R.append(p[i] - o)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        m.face([on_face(*q, x, at) for q in (R[i], R[j], L[j], L[i])], mat, col)
    return m


def arc(cx, cy, rx, ry, a, b, n):
    """Points of an arc; angles in degrees."""
    return [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


PLAIN = {
    "0": [([(0.05, 0), (0.55, 0), (0.55, 1), (0.05, 1)], True)],
    "1": [([(0.34, 1), (0.34, 0)], False)],
    "2": [([(0, 0.85), (0.3, 1), (0.58, 0.75), (0.03, 0), (0.6, 0)], False)],
    "3": [([(0, 1), (0.56, 0.9), (0.2, 0.53), (0.58, 0.25), (0, 0)], False)],
    "4": [([(0.47, 0), (0.47, 1), (0, 0.3), (0.62, 0.3)], False)],
    "5": [([(0.55, 1), (0.08, 1), (0.06, 0.55), (0.56, 0.5), (0.5, 0), (0, 0)], False)],
    "6": [([(0.03, 0), (0.57, 0), (0.57, 0.5), (0.03, 0.5)], True), ([(0.05, 0.45), (0.45, 1)], False)],
    "7": [([(0, 1), (0.58, 1), (0.2, 0)], False)],
    "8": [([(0.03, 0), (0.57, 0), (0.57, 1), (0.03, 1)], True), ([(0.03, 0.5), (0.57, 0.5)], False)],
    "S": [([(0.56, 1), (0.05, 1), (0.05, 0.52), (0.55, 0.48), (0.55, 0), (0.02, 0)], False)],
    "T": [([(0, 1), (0.6, 1)], False), ([(0.3, 1), (0.3, 0)], False)],
    "P": [([(0.04, 0), (0.04, 1), (0.56, 1), (0.56, 0.46), (0.04, 0.46)], False)],
}
PLAIN["O"] = PLAIN["0"]


def glyph(ch, n=5):
    """Strokes in a box 0.6 wide and 1 high: a list of (points, closed). With n = 0 only straight ones."""
    if n == 0:
        return PLAIN[ch]
    g = {
        "0": [(arc(0.3, 0.7, 0.3, 0.3, 0, 180, 2 * n) + arc(0.3, 0.3, 0.3, 0.3, 180, 360, 2 * n), True)],
        "1": [([(0.1, 0.8), (0.34, 1.0), (0.34, 0.0)], False)],
        "2": [(arc(0.3, 0.7, 0.28, 0.3, 165, -30, 2 * n) + [(0.02, 0.0), (0.6, 0.0)], False)],
        "3": [(arc(0.29, 0.745, 0.255, 0.255, 155, -90, 2 * n) + arc(0.29, 0.245, 0.29, 0.245, 90, -155, 2 * n)[1:], False)],
        "4": [([(0.47, 0.0), (0.47, 1.0), (0.0, 0.3), (0.62, 0.3)], False)],
        "5": [([(0.55, 1.0), (0.12, 1.0), (0.07, 0.52)] + arc(0.28, 0.32, 0.3, 0.32, 125, -150, 2 * n), False)],
        "6": [(arc(0.3, 0.3, 0.28, 0.3, 0, 360, 3 * n)[:-1], True), ([(0.05, 0.42)] + arc(0.42, 0.42, 0.38, 0.58, 170, 85, n), False)],
        "7": [([(0.02, 1.0), (0.58, 1.0), (0.2, 0.0)], False)],
        "8": [(arc(0.3, 0.745, 0.24, 0.255, -90, 270, 3 * n)[:-1], True), (arc(0.3, 0.245, 0.29, 0.245, 90, 450, 3 * n)[:-1], True)],
        "S": [(arc(0.3, 0.75, 0.27, 0.25, 25, 270, 2 * n) + arc(0.3, 0.25, 0.27, 0.25, 90, -155, 2 * n)[1:], False)],
        "T": [([(0.0, 1.0), (0.6, 1.0)], False), ([(0.3, 1.0), (0.3, 0.0)], False)],
        "O": [(arc(0.3, 0.68, 0.29, 0.32, 0, 180, 2 * n) + arc(0.3, 0.32, 0.29, 0.32, 180, 360, 2 * n), True)],
        "P": [([(0.04, 0.0), (0.04, 1.0), (0.3, 1.0)] + arc(0.3, 0.73, 0.27, 0.27, 80, -80, n) + [(0.3, 0.46), (0.04, 0.46)], False)],
    }
    return g[ch]


def write(m, text, height, width, gap, line, x, at, col, n=5, mat="matte"):
    """Letters or figures in the middle of a sign."""
    total = len(text) * width + (len(text) - 1) * gap
    for i, ch in enumerate(text):
        for pts, closed in glyph(ch, n):
            q = [(-total / 2 + i * (width + gap) + u / 0.6 * width, (v - 0.5) * height) for u, v in pts]
            stroke(m, q, line, x, at, mat, col, closed)
    return m


def sign_post(m, top, sides=8, z_plate=None, wide=0.5):
    """A round post behind a plate, with the two rails that hold it."""
    post(m, top, 0.034, sides=sides, at=(0.045, 0))
    m.lathe([(0.12, 0), (0.11, 0.03), (0.05, 0.05)], "concrete", 0xa39c90, at=(0.045, 0, 0), sides=10)
    for dz in (0.17, -0.17):
        z = z_plate + dz
        m.box((0.006, 0, z), (0.012, wide, 0.04), "metal", shade(STEEL, 0.85))
        m.lathe([(0.037, z - 0.015), (0.044, z - 0.015), (0.044, z + 0.015), (0.037, z + 0.015)], "metal", shade(STEEL, 0.7), at=(0.045, 0, 0), sides=8)
    return m
