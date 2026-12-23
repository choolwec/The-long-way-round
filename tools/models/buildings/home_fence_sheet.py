"""One bay of a yard fence made of what there was: offcuts of roofing sheet and a few boards on a frame of poles.
4 m along y and about 1.5 m high, to be repeated and stretched a little. Some sheets take the colour the game gives."""
from home_parts import *

L = 4.0
# Width, height, material and colour of each piece.
PIECES = ((0.78, 1.46, "metal", 0x8f9492), (0.62, 1.32, "body", 0xe8e8e8), (0.82, 1.55, "matte", 0x8f7058), (0.3, 1.4, "matte", 0x86694c), (0.72, 1.38, "metal", 0xa3a49c), (0.76, 1.5, "body", 0xd0d0d0))


def fence():
    m = Kit()
    r = random.Random(8)
    y = -L / 2
    for i, (w, h, mat, c) in enumerate(PIECES):
        k = Kit()
        if w > 0.5:
            n = 14
            for j in range(n):
                y0, y1 = w * j / n - 0.02, w * (j + 1) / n - 0.02
                x0, x1 = 0.012 * (-1) ** j, 0.012 * (-1) ** (j + 1)
                k.face([(x0, y0, -0.25), (x1, y1, -0.25), (x1, y1, h), (x0, y0, h)], mat, c)
                k.face([(x0 - 0.004, y0, h), (x1 - 0.004, y1, h), (x1 - 0.004, y1, -0.25), (x0 - 0.004, y0, -0.25)], mat, shade(c, 0.8))
            sd = r.uniform(0, 40)
            # Cut into two so that rust can gather at the foot.
            bmesh.ops.bisect_plane(k.bm, geom=k.bm.verts[:] + k.bm.edges[:] + k.bm.faces[:], plane_co=(0, 0, 0.5), plane_no=(0, 0, 1))
            k.paint(lambda p, n_, cc, kk, sd=sd: mix(cc, RUST, 0.8 * max(0, n3(p, 1.6, sd) - 0.35 + 0.35 * (0.6 - p.z))))
        else:
            for j in range(2):
                k.box((0, 0.07 + 0.15 * j, h / 2 - 0.12), (0.025, 0.135, h + 0.2 - 0.09 * j), mat, shade(c, 1 - 0.14 * j), bevel=0.004, steps=1)
        m.join(k, at=(0.012 * (i % 2), y, 0), turn=(r.uniform(-0.018, 0.018), 0, 0))
        y += w
    for z in (0.35, 1.12):
        m.sweep([(-0.05, -L / 2, z), (-0.055, 0, z + 0.03), (-0.05, L / 2, z)], 0.026, "matte", 0x7a6046, sides=6)
    for q in (-L / 2 + 0.03, 0.1):
        m.sweep([(-0.1, q, -0.4), (-0.09, q + 0.02, 0.7), (-0.1, q, 1.62)], [0.05, 0.046, 0.04], "bark", 0x7a5f44, sides=7)
    return weather(m.occlude(0.35, 0.4), 0.55, 0.45, 0.06)


def plain(pieces, post):
    m = Kit()
    y = -L / 2
    for w, h, mat, c in pieces:
        plate(m, 0, y, y + w, -0.25, h, mat, shade(c, 0.92), both=True)
        y += w
    if post:
        strip(m, (-0.05, -L / 2, -0.3), (-0.05, -L / 2, 1.62), (0, 0.09, 0), "matte", 0x7a5f44)
    return weather(m, 0.5, 0.45, 0.04)


MANY = ((0.9,) + PIECES[0][1:], (0.9,) + PIECES[1][1:], (2.2,) + PIECES[2][1:])
save("buildings", "home_fence_sheet", close=fence(), near=plain(MANY, True), far=plain(((1.4, 1.45, "metal", 0x8f9492), (2.6, 1.48, "matte", 0x8a7060)), False))
