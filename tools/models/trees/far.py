"""The far level: few loose triangles, moved about until they look like the near tree from every side.
The near tree is drawn small from many places, as a player far away sees it. Then one triangle after another is moved a little,
and stays where the two pictures have come closer. So the far crown keeps the outline, the gaps and the light and dark parts."""
from wood import *

PITCH = ((8, 7), (25, 8), (46, 6), (72, 3))  # degrees down, and how many ways round
WIDE, STEP = 44, 0.2  # the pictures: points across, and metres for each
COLOUR, LIGHT = 5.0, 0.3  # what a wrong colour and a wrong slope count, against 1 for a wrong outline

LONG, THICK, OFF = 2.2, 0.3, 0.3  # no longer side, no thinner triangle, and no corner further from the near leaves, in metres


class Eyes:
    def __init__(self, middle):
        self.c = np.array(middle)
        r, u, f = [], [], []
        for i, (p, n) in enumerate(PITCH):
            for k in range(n):
                a, q = (k + i / 3) / n * math.tau, math.radians(p)
                f.append((math.cos(a) * math.cos(q), math.sin(a) * math.cos(q), -math.sin(q)))
                r.append((math.sin(a), -math.cos(a), 0))
                u.append((math.cos(a) * math.sin(q), math.sin(a) * math.sin(q), math.cos(q)))
        self.r, self.u, self.f = np.array(r), np.array(u), np.array(f)
        g = (np.arange(WIDE) + 0.5 - WIDE / 2) * STEP
        self.x, self.y = g[None, None, :], g[None, :, None]
        self.n = len(f) * WIDE * WIDE

    def see(self, t):
        """Where one triangle is seen, from in front: places in all pictures, how far away, and the shares of its corners."""
        q = t - self.c
        x, y, z = q @ self.r.T, q @ self.u.T, q @ self.f.T
        area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        ok = area > 1e-4
        k = [v[:, :, None, None] for v in (x, y)]
        area = np.where(ok, area, 1.0)[:, None, None]
        edge = lambda a, b: ((k[0][b] - k[0][a]) * (self.y - k[1][a]) - (k[1][b] - k[1][a]) * (self.x - k[0][a])) / area
        w0, w1 = edge(1, 2), edge(2, 0)
        w2 = 1 - w0 - w1
        at = np.flatnonzero((w0 >= 0) & (w1 >= 0) & (w2 >= 0) & ok[:, None, None])
        w = np.stack([w0.ravel()[at], w1.ravel()[at], w2.ravel()[at]], 1)
        view = at // (WIDE * WIDE)
        return at, (w * z.T[view]).sum(1).astype(np.float32), w


def faces(kit):
    """Corners, and colour with slope at each corner, of every triangle; and whether it is a leaf."""
    bm = kit.bm.copy()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    col, nrm = bm.loops.layers.float_color.active or bm.loops.layers.float_color[0], bm.loops.layers.float_vector["nrm"]
    out = []
    for f in bm.faces:
        ns = [l[nrm] if l[nrm].length > 0.5 else f.normal for l in f.loops]
        out.append((np.array([l.vert.co for l in f.loops]), np.array([[*l[col][:3], *n.normalized()] for l, n in zip(f.loops, ns)]), f.material_index == LEAF))
    bm.free()
    return out


def draw(eyes, tris):
    seen, z = np.zeros((eyes.n, 6)), np.full(eyes.n, np.inf, np.float32)
    for t, c, _ in tris:
        at, d, w = eyes.see(t)
        k = d < z[at]
        z[at[k]], seen[at[k]] = d[k], w[k] @ c
    return seen, z < np.inf


def scatter(tris, count, size, rnd):
    """Where to begin: triangles lying on the crown, far from one another."""
    mid = np.array([t.mean(0) for t, _, _ in tris])
    nrm = np.array([c[:, 3:].mean(0) for _, c, _ in tris])
    heart = mid.mean(0)
    pick = [int(np.argmax(mid[:, 2]))]
    gap = np.full(len(mid), np.inf)
    out = []
    while len(out) < count:
        i = pick[-1]
        gap = np.minimum(gap, ((mid - mid[i]) ** 2).sum(1))
        n = Vector(nrm[i] * 0.4 + (mid[i] - heart) / np.linalg.norm(mid[i] - heart)).normalized()
        s = n.orthogonal().normalized()
        s = Matrix.Rotation(rnd.uniform(0, math.tau), 3, n) @ s
        t = n.cross(s)
        out.append(np.array([mid[i] + np.array(s * math.cos(a) + t * math.sin(a)) * size * rnd.uniform(0.8, 1.2) for a in (0, math.tau / 3, 2 * math.tau / 3)]))
        pick.append(int(np.argmax(gap)))
    return out


def far_crown(out, near, count, size=0.9, rounds=40000, seed=1, bright=1.0, contrast=1.5, fleck=0.38, low=0.0):
    """Adds `count` triangles of leaf to `out`, which has its trunk already. `low`: the crown begins at this height, if the trunk is of leaf too."""
    rnd, gen = random.Random(seed), np.random.default_rng(seed)
    want = faces(near)
    crown = [f for f in want if f[2] and f[0][:, 2].mean() > low]
    pts = np.concatenate([f[0] for f in crown])
    leaves = KDTree(len(pts))
    for i, p in enumerate(pts):
        leaves.insert(p, i)
    leaves.balance()
    eyes = Eyes((pts.min(0) + pts.max(0)) / 2)
    goal, full = draw(eyes, want)
    weigh = np.array([COLOUR] * 3 + [LIGHT] * 3)
    still = faces(out)
    tris, all_ = scatter(crown, count, size, rnd), count + len(still)
    deep = np.full((all_, eyes.n), np.inf, np.float32)
    at = []
    for i, t in enumerate(tris + [s[0] for s in still]):
        a, d, _ = eyes.see(t)
        at.append(a)
        deep[i, a] = d
    look = np.zeros((all_, 6))
    for i, s in enumerate(still):
        look[count + i] = s[1].mean(0)

    def wrong(who, hit, px, look):
        f = full[px]
        e = (((look[who] - goal[px]) ** 2) * weigh).sum(1)
        return np.where(hit & f, np.minimum(e, 1.5), np.where(hit, 1.2, 1.0) * (hit != f))

    def settle():
        who = deep.argmin(0)
        hit = deep[who, np.arange(eyes.n)] < np.inf
        for i in range(count):
            k = (who == i) & hit & full
            if k.any():
                look[i] = goal[k].mean(0)
        return who, hit, wrong(who, hit, slice(None), look)

    who, hit, err = settle()
    first = err.sum()
    for n in range(rounds):
        if n % 800 == 799:
            who, hit, err = settle()
        i = int(gen.integers(count))
        s = 0.5 * (1 - n / rounds) ** 1.5 + 0.05
        t = tris[i].copy()
        kind = gen.random()
        if kind < 0.6:
            t[gen.integers(3)] += gen.normal(0, s, 3)
        elif kind < 0.9:
            t += gen.normal(0, s * 0.7, 3)
        else:
            t = t.mean(0) + (t - t.mean(0)) * gen.uniform(0.7, 1.4)
        e = [np.linalg.norm(t[k] - t[k - 1]) for k in range(3)]
        if max(e) > LONG or np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) < THICK * max(e) or max(leaves.find(p)[2] for p in t) > max(OFF, max(leaves.find(p)[2] for p in tris[i]) - 0.01):
            continue
        a, d, _ = eyes.see(t)
        px = np.union1d(a, at[i])
        if not len(px):
            continue
        sub = deep[:, px]
        sub[i] = np.inf
        sub[i, np.searchsorted(px, a)] = d
        w = sub.argmin(0)
        h = sub[w, np.arange(len(px))] < np.inf
        k = (w == i) & h & full[px]
        old = look[i].copy()
        if k.any():
            look[i] = goal[px[k]].mean(0)
        e = wrong(w, h, px, look)
        if e.sum() < err[px].sum() - 1e-6:
            tris[i], at[i] = t, a
            deep[i, px] = sub[i]
            who[px], hit[px], err[px] = w, h, e
        else:
            look[i] = old
    who, hit, err = settle()
    print(f"  far crown: {count} triangles, wrong {first / full.sum():.2f} -> {err.sum() / full.sum():.2f}, area {hit.sum() / full.sum():.2f}")
    mean = goal[full].mean(0)
    # A colour and a slope for each corner: the ones that repeat the near picture best, held near the middle of the face.
    for i, t in enumerate(tris):
        a, _, w = eyes.see(t)
        k = (who[a] == i) & full[a]
        c = np.repeat(look[i][None], 3, 0)
        if k.sum() > 3:
            w, g = w[k], goal[a[k]] - look[i]
            c = c + np.linalg.solve(w.T @ w + np.eye(3) * (2 + 0.05 * len(w)), w.T @ g)
        # Large faces average the light and dark leaves away; give some of it back.
        c = mean + (c - mean) * np.array([contrast] * 3 + [1.0] * 3)
        c[:, :3] *= 1 + fleck * gen.permutation([-1.2, 0.5, 0.7])[:, None]
        out.poly([Vector(p) for p in t], [tuple(np.clip(x[:3] * bright, 0.01, 1)) for x in c], [Vector(x[3:]).normalized() for x in c])
