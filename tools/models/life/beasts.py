"""What goats and dogs have in common: a trunk, a neck, a head on its own axis and four legs. Facing +x."""
from flesh import *


def legs(fore, hind, fr, hr, step, foot):
    """Four legs from the places of the left ones, one of each pair a little ahead of the other. Also where the feet stand."""
    out, feet = [], []
    for s in (1, -1):
        for pts, rs, d in ((fore, fr, step * s), (hind, hr, -step * s)):
            p = [Vector((x + d * t, s * y, z)) for (x, y, z), t in zip(pts, (0, 0.2, 0.6, 1.0))]
            out.append(limb(p, rs, rs[0] * 0.5))
            feet.append(limb([p[3], p[3] + Vector((0.012, 0, -0.022)), Vector((p[3].x + 0.022, p[3].y, foot * 0.6))], [rs[3], rs[3] * 1.15, foot], 0.01))
    return join(0.0, *out), join(0.0, *feet)


def beast(m, full, trunk, neck, neck_r, face, poll, pitch, limbs, step, foot, n, colour, box, extra=()):
    """One skin over it all. `face` lies along x from the top of the head; colour gets the place, the normal and the place on the head."""
    poll = Vector(poll)
    turn = Euler((0, pitch, 0)).to_matrix()
    inv = turn.transposed()
    on, feet = legs(*limbs, step, foot)
    f = join(0.05, stack(trunk, 2.1, axis=0), limb(neck, neck_r, 0.03))
    f = join(0.035, f, on)
    f = join(0.015, f, feet, *extra)
    f = join(0.025, f, placed(face, tuple(poll), turn))
    f = common(f, beyond((0, 0, 0.0), (0, 0, 1)))
    skin(m, f, *box, 0.0065 if full else 0.011, n, "body", lambda p, nn: colour(p, nn, inv @ (p - poll)))
    return lambda v: poll + turn @ Vector(v), turn, inv


def recolour(m, pick):
    """Gives faces a colour that the game does not change, where `pick` returns one for the middle of the face."""
    for g in m.bm.faces:
        if MATS[g.material_index] != "body":
            continue
        c = pick(g.calc_center_median(), g.normal)
        if c is not None:
            g.material_index = MATS.index("matte")
            for l in g.loops:
                l[m.col] = (*rgb(c), 1.0)
