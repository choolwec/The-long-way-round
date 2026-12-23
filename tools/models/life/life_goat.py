"""A goat, with its hide in the colour the game gives it and a dark saddle. A prop for yards and roadsides."""
from beasts import *

HORN, HOOF = 0x6e6250, 0x2a2420


def goat(full):
    m = Kit()
    trunk = [(-0.41, 0, 0.545, 0.030, 0.045), (-0.33, 0, 0.515, 0.092, 0.110), (-0.14, 0, 0.465, 0.142, 0.162), (0.05, 0, 0.468, 0.128, 0.160), (0.22, 0, 0.500, 0.092, 0.142), (0.32, 0, 0.525, 0.035, 0.070)]
    face = join(0.02, ball((0.012, 0, -0.030), (0.058, 0.046, 0.046)), cone((0.03, 0, -0.032), (0.160, 0, -0.044), 0.041, 0.027), ball((0.165, 0, -0.045), (0.026, 0.028, 0.026)))
    fore = [(0.215, 0.070, 0.43), (0.215, 0.078, 0.30), (0.232, 0.072, 0.175), (0.225, 0.072, 0.052)]
    hind = [(-0.285, 0.070, 0.48), (-0.235, 0.085, 0.345), (-0.345, 0.074, 0.205), (-0.320, 0.072, 0.052)]
    poll = (0.430, 0, 0.775)

    def colour(p, n, q):
        k = 0.84 + 0.24 * grain(p, 0.06) - 0.12 * max(0, -n.z)
        # A dark line down the back, over the shoulders and on the legs.
        dark = max(max(0, 1 - abs(p.y) / 0.035) * (n.z > 0.3) * (p.x < 0.40), max(0, 1 - abs(p.x - 0.20) / 0.05) * (p.z > 0.40) * (p.x < 0.33), max(0, 1 - abs(p.z - 0.17) / 0.07), 0.8 * max(0, 1 - abs(abs(q.y) - 0.030) / 0.012) * (0.02 < q.x < 0.15) * (p.x > 0.40))
        # Dark patches over the rump and the neck.
        dark = max(dark, max(0, min(1, (grain((p.x, p.y * 0.5, p.z * 0.7), 0.17, 11) - 0.50) / 0.05)) * (p.z > 0.24))
        return shade(mix(0xffffff, 0x4c3a2c, 0.85 * dark), k)
    at, turn, inv = beast(m, full, trunk, [(0.21, 0, 0.545), (0.33, 0, 0.655), (0.425, 0, 0.745)], [0.098, 0.074, 0.053], face, poll, 0.62, (fore, hind, [0.062, 0.037, 0.0235, 0.0165], [0.090, 0.052, 0.0235, 0.0170]), 0.035, 0.021,
                          2100 if full else 380, colour, ((-0.5, -0.17, 0.0), (0.66, 0.17, 0.92)))
    recolour(m, lambda c, n: HOOF if c.z < 0.034 else 0x3a2d28 if (inv @ (c - Vector(poll))).x > 0.176 and c.x > 0.5 else None)
    for s in (1, -1):
        horn = [at(v) for v in ([(-0.012, s * 0.022, 0.005), (-0.052, s * 0.034, 0.050), (-0.108, s * 0.050, 0.075), (-0.160, s * 0.072, 0.068), (-0.196, s * 0.092, 0.040)])]
        m.sweep(horn if full else horn[::2], [0.0165, 0.0150, 0.0115, 0.0075, 0.002] if full else [0.017, 0.012, 0.002], "matte", HORN, sides=7 if full else 3)
        axis = turn @ Vector((-0.10, s, -0.42))
        ear = placed(ball((0, 0, 0), (0.060, 0.022, 0.009) if full else (0.062, 0.026, 0.013)), tuple(at((-0.012, s * 0.042, -0.018)) + axis.normalized() * 0.050), frame(axis, (1, 0, 0.4)))
        c = at((0, s * 0.08, -0.03))
        skin(m, ear, c - Vector((0.1, 0.1, 0.1)), c + Vector((0.1, 0.1, 0.1)), 0.005 if full else 0.008, 60 if full else 10, "body", 0xc9beb2)
        if full:
            egg(m, at((0.048, s * 0.041, -0.014)), (0.011, 0.006, 0.009), "matte", 0x14100c, turn=(0, 0.62, 0), sides=7, rings=4)
    m.sweep([(-0.395, 0, 0.585), (-0.440, 0, 0.625), (-0.470, 0.008, 0.675)], [0.022, 0.019, 0.006], "body", 0x6a5546, sides=6 if full else 3)
    m.sweep([at((0.120, 0, -0.066)), at((0.118, 0, -0.105)), at((0.088, 0, -0.150))], [0.014, 0.012, 0.002], "body", 0xb8ab9e, sides=5 if full else 3)
    return m


far = Kit()
ring = lambda x, z, b, h: [(x, 0, z + h), (x, b, z), (x, 0, z - h), (x, -b, z)]
far.loft([ring(-0.40, 0.53, 0.05, 0.08), ring(-0.22, 0.49, 0.13, 0.15)], "body", 0xd9d4cc)
far.loft([ring(-0.22, 0.49, 0.13, 0.15), ring(0.02, 0.48, 0.135, 0.16)], "body", 0x7a6a5c, caps=False)
far.loft([ring(0.02, 0.48, 0.135, 0.16), ring(0.24, 0.51, 0.10, 0.15)], "body", 0xd0c9c0)
far.tube((0.20, 0, 0.54), (0.41, 0, 0.76), 0.09, "body", 0xd0cac2, sides=3, r2=0.05, caps=False)
far.tube((0.39, 0, 0.78), (0.56, 0, 0.64), 0.055, "body", 0xb5aca2, sides=3, r2=0.03)
for x, y in ((0.25, 0.07), (0.19, -0.07), (-0.35, 0.07), (-0.28, -0.07)):
    far.tube((x * 0.95, y, 0.42), (x, y, 0), 0.032, "matte", 0x5a4a3c, sides=3, r2=0.02, caps=False)
for s in (1, -1):
    far.face([(0.42, s * 0.02, 0.78), (0.43, s * 0.04, 0.81), (0.29, s * 0.09, 0.88)], "matte", HORN, both=True)
save("life", "life_goat", close=goat(True).occlude(0.45, reach=0.25), near=goat(False).occlude(0.42, reach=0.25), far=far, smooth=70)
