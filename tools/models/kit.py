"""Building blocks for the game's models. The rules are in docs/models/STANDARD.md.

    from kit import *
    m = Kit()
    m.box((0, 0, 0.5), (1, 1, 1), "concrete", 0xc8c2b4, bevel=0.03)
    save("street", "block", close=m, near=m, far=far)

Metres; x forward, y left, z up. Colours are 0xRRGGBB as seen on a screen.
"""
import json, math, os, struct, sys
import bpy  # before bmesh, which comes with it
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MATS = "asphalt paving paint grass concrete dirt metal glass lamp leaf body matte headlamp taillamp indicatorleft indicatorright bark signal roof siren".split()
LIMITS = {"vehicles": (14000, 2500, 300), "trees": (9000, 1500, 160), "life": (5000, 900, 120), "street": (5000, 900, 120), "buildings": (5000, 1000, 120), "landmarks": (90000, 25000, 3000)}


def rgb(c):
    """0xRRGGBB to three numbers from 0 to 1, as seen on a screen."""
    return ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255) if isinstance(c, int) else tuple(c[:3])


def shade(c, k):
    return tuple(min(1.0, x * k) for x in rgb(c))


class Kit:
    """One level of detail of one model."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new("col")
        self.uv = self.bm.loops.layers.uv.new("uv")

    # --- solids ---
    def _take(self, bm, mat, col, at=(0, 0, 0), turn=(0, 0, 0), bevel=0.0, steps=2):
        """Adds another bmesh, painted in one colour."""
        assert mat in MATS, f"unknown material {mat}"
        if bevel:
            edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.5]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=steps, profile=0.5, affect="EDGES", clamp_overlap=True)
        bm.transform(Matrix.Translation(at) @ Euler(turn).to_matrix().to_4x4())
        c = (*rgb(col), 1.0)
        new = {v: self.bm.verts.new(v.co) for v in bm.verts}
        for f in bm.faces:
            g = self.bm.faces.new([new[v] for v in f.verts])
            g.material_index = MATS.index(mat)
            for l in g.loops:
                l[self.col] = c
        bm.free()
        return self

    def box(self, at, size, mat, col, turn=(0, 0, 0), bevel=0.0, steps=2, top=(1, 1)):
        """A box with its middle at `at`. `top` narrows its upper face along x and y."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            k = top if v.co.z > 0 else (1, 1)
            v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], v.co.z * size[2]))
        return self._take(bm, mat, col, at, turn, bevel, steps)

    def tube(self, a, b, r, mat, col, sides=12, r2=None, caps=True):
        """A round bar from `a` to `b`."""
        a, b = Vector(a), Vector(b)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=caps, segments=sides, radius1=r, radius2=r if r2 is None else r2, depth=(b - a).length)
        q = (b - a).to_track_quat("Z", "Y").to_euler()
        return self._take(bm, mat, col, (a + b) / 2, q)

    def lathe(self, profile, mat, col, at=(0, 0, 0), turn=(0, 0, 0), sides=16):
        """Turns (radius, height) points about the z axis, from the bottom up on the outside."""
        bm = bmesh.new()
        rings = []
        for r, z in profile:
            if r < 1e-5:
                rings.append([bm.verts.new((0, 0, z))] * sides)
            else:
                rings.append([bm.verts.new((r * math.cos(i / sides * math.tau), r * math.sin(i / sides * math.tau), z)) for i in range(sides)])
        for a, b in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                vs = list(dict.fromkeys([a[i], a[j], b[j], b[i]]))
                if len(vs) > 2:
                    bm.faces.new(vs)
        return self._take(bm, mat, col, at, turn)

    def loft(self, rings, mat, col, closed=True, caps=True, bevel=0.0):
        """Skin over rings of points, all with the same count, counter-clockwise seen from the end. For car bodies and the like."""
        bm = bmesh.new()
        vs = [[bm.verts.new(p) for p in r] for r in rings]
        n = len(rings[0])
        for a, b in zip(vs, vs[1:]):
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                bm.faces.new([a[i], a[j], b[j], b[i]])
        if caps and closed:
            bm.faces.new(list(reversed(vs[0])))
            bm.faces.new(vs[-1])
        if closed and caps:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._take(bm, mat, col, bevel=bevel)

    def sweep(self, path, r, mat, col, sides=8):
        """A round tube along a path of points, for rails, branches and cables. `r` is one radius or one for each point."""
        ps = [Vector(p) for p in path]
        rs = [r] * len(ps) if isinstance(r, (int, float)) else r
        up = Vector((0, 0, 1)) if abs((ps[1] - ps[0]).normalized().z) < 0.9 else Vector((1, 0, 0))
        rings = []
        for i, p in enumerate(ps):
            d = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
            s = up.cross(d).normalized()
            up = d.cross(s).normalized()
            rings.append([p + (s * math.cos(k / sides * math.tau) + up * math.sin(k / sides * math.tau)) * rs[i] for k in range(sides)])
        return self.loft(rings, mat, col)

    def face(self, pts, mat, col, both=False):
        """One flat face, seen from the side where its points run counter-clockwise."""
        for q in [pts, pts[::-1]] if both else [pts]:
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(p) for p in q])
            self._take(bm, mat, col)
        return self

    def object(self, ob, mat, col, at=(0, 0, 0), turn=(0, 0, 0)):
        """Anything made with Blender's own tools, with its modifiers applied (subdivision, boolean, array, skin...)."""
        bm = bmesh.new()
        dg = bpy.context.evaluated_depsgraph_get()
        bm.from_object(ob, dg)
        bm.transform(ob.matrix_world)
        return self._take(bm, mat, col, at, turn)

    # --- whole model ---
    def join(self, other, at=(0, 0, 0), turn=(0, 0, 0), size=(1, 1, 1)):
        """Adds a copy of another Kit, with its colours and materials. Mirrored copies (a negative size) keep their faces outwards."""
        t = Matrix.Translation(at) @ Euler(turn).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        flip = size[0] * size[1] * size[2] < 0
        new = {v: self.bm.verts.new(t @ v.co) for v in other.bm.verts}
        for f in other.bm.faces:
            ls = list(f.loops)[:: -1 if flip else 1]
            g = self.bm.faces.new([new[l.vert] for l in ls])
            g.material_index = f.material_index
            for a, b in zip(g.loops, ls):
                a[self.col] = b[other.col]
        return self

    def copy(self):
        return Kit().join(self)

    def paint(self, fn):
        """Repaints every corner: fn(place, normal, colour, material) gives the new colour. For dirt, fading and patterns."""
        self.bm.normal_update()
        for f in self.bm.faces:
            for l in f.loops:
                c = fn(l.vert.co, f.normal, tuple(l[self.col])[:3], MATS[f.material_index])
                l[self.col] = (*rgb(c), 1.0)
        return self

    def occlude(self, strength=0.65, reach=None, rays=32, ground=True):
        """Darkens corners and undersides. Adds a lot to the look and costs the game nothing."""
        self.bm.normal_update()
        self.bm.verts.ensure_lookup_table()
        size = max((v.co.length for v in self.bm.verts), default=1)
        reach = reach or min(3.0, max(0.25, size * 0.5))
        tree = BVHTree.FromBMesh(self.bm, epsilon=0.0)
        dirs = []
        for i in range(rays):
            z = 1 - (i + 0.5) / rays
            a = i * 2.399963
            r = math.sqrt(1 - z * z)
            dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
        for f in self.bm.faces:
            if MATS[f.material_index] in ("lamp", "headlamp", "taillamp", "signal", "siren", "indicatorleft", "indicatorright"):
                continue
            q = f.normal.to_track_quat("Z", "Y")
            mid = f.calc_center_median()
            for l in f.loops:
                p = l.vert.co.lerp(mid, 0.08) + f.normal * 0.004
                hid = 0.0
                for d in dirs:
                    w = q @ d
                    hit = tree.ray_cast(p, w, reach)
                    far = hit[3]
                    if ground and w.z < -0.01 and p.z >= 0 and (far is None or -p.z / w.z < far):
                        far = -p.z / w.z if -p.z / w.z < reach else far
                    if far is not None:
                        hid += 1 - far / reach
                k = 1 - strength * min(1.0, hid / rays * 1.3)
                c = l[self.col]
                l[self.col] = (c[0] * k, c[1] * k, c[2] * k, 1.0)
        return self

    def thin(self, most):
        """A copy with at most about `most` triangles. Good for near; build far by hand from a few boxes."""
        n = self.count()
        me = self._mesh()
        ob = bpy.data.objects.new("thin", me)
        bpy.context.collection.objects.link(ob)
        ob.modifiers.new("d", "DECIMATE").ratio = min(1.0, most / max(n, 1))
        out = Kit()
        bm = bmesh.new()
        bm.from_object(ob, bpy.context.evaluated_depsgraph_get())
        col = bm.loops.layers.float_color["col"]
        for f in bm.faces:
            g = out.bm.faces.new([out.bm.verts.new(l.vert.co) for l in f.loops])
            g.material_index = f.material_index
            for a, b in zip(g.loops, f.loops):
                a[out.col] = b[col]
        bm.free()
        bmesh.ops.remove_doubles(out.bm, verts=out.bm.verts, dist=1e-5)
        bpy.data.objects.remove(ob)
        return out

    def count(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def _mesh(self):
        me = bpy.data.meshes.new("m")
        self.bm.to_mesh(me)
        for m in MATS:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        return me

    def _arrays(self, smooth):
        """Corners as rows of place, normal, colour and texture place, and triangles by material."""
        bm = self.bm.copy()
        bmesh.ops.triangulate(bm, faces=bm.faces)
        me = bpy.data.meshes.new("m")
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(smooth))
        n = len(me.loops)
        vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        no = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", no)
        c = np.empty(n * 4, np.float32); me.color_attributes["col"].data.foreach_get("color", c)
        mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi)
        fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", fn)
        pos, no, c = co.reshape(-1, 3)[vi], no.reshape(-1, 3), c.reshape(-1, 4)[:, :3]
        # Texture places in metres, laid on from the side each face looks to.
        side = np.repeat(np.abs(fn.reshape(-1, 3)).argmax(1), 3)
        uv = np.where((side == 0)[:, None], pos[:, [1, 2]], np.where((side == 1)[:, None], pos[:, [0, 2]], pos[:, [0, 1]]))
        lin = np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4).clip(0, 1)
        bpy.data.meshes.remove(me)
        return pos, no, lin, uv, mi


def save(group, name, near, far, close=None, smooth=35):
    """Writes crates/render/assets/models/<group>/<name>.glb. `smooth`: edges sharper than this many degrees stay sharp."""
    blob, views, accs, nodes, meshes = bytearray(), [], [], [], []
    used = []

    def put(a, kind, comp, target, norm=False, ends=False):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        blob.extend(a.tobytes())
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": kind}
        if norm:
            acc["normalized"] = True
        if ends:
            acc["min"], acc["max"] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(acc)
        return len(accs) - 1

    counts = []
    for word, kit, most in zip(("close", "near", "far"), (close, near, far), LIMITS[group]):
        if kit is None:
            continue
        pos, no, col, uv, mi = kit._arrays(smooth)
        counts.append(f"{word} {len(mi)}")
        if len(mi) > most:
            print(f"  TOO MANY: {group}/{name} {word} has {len(mi)} triangles, over {most}")
        prims = []
        for m in np.unique(mi):
            if m not in used:
                used.append(m)
            pick = np.repeat(mi == m, 3)
            rows = np.hstack([pos[pick].round(4), no[pick].round(3), col[pick].round(4), uv[pick].round(3)]).astype(np.float32)
            rows, ix = np.unique(rows, axis=0, return_inverse=True)
            c4 = np.hstack([rows[:, 6:9], np.ones((len(rows), 1), np.float32)])
            prims.append({"material": used.index(m), "attributes": {
                "POSITION": put(rows[:, :3].copy(), "VEC3", 5126, 34962, ends=True),
                "NORMAL": put(rows[:, 3:6].copy(), "VEC3", 5126, 34962),
                "COLOR_0": put((c4 * 65535).round().astype(np.uint16), "VEC4", 5123, 34962, norm=True),
                "TEXCOORD_0": put(rows[:, 9:11].copy(), "VEC2", 5126, 34962)},
                "indices": put(ix.reshape(-1).astype(np.uint32), "SCALAR", 5125, 34963)})
        meshes.append({"name": word, "primitives": prims})
        nodes.append({"name": word, "mesh": len(meshes) - 1})
    while len(blob) % 4:
        blob.append(0)
    doc = {"asset": {"version": "2.0", "generator": "tools/models/kit.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
           "materials": [{"name": MATS[m]} for m in used], "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    path = os.path.join(ROOT, "crates/render/assets/models", group, name + ".glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(blob)))
        f.write(struct.pack("<I4s", len(j), b"JSON") + j)
        f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    print(f"{group}/{name}: {', '.join(counts)} triangles, {(28 + len(j) + len(blob)) // 1024} kB")
