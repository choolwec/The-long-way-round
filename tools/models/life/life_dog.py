"""A lean village dog with a curled tail, its coat in the colour the game gives it. A prop."""
from beasts import *


def dog(full):
    m = Kit()
    trunk = [(-0.345, 0, 0.475, 0.028, 0.045), (-0.28, 0, 0.460, 0.066, 0.078), (-0.13, 0, 0.440, 0.062, 0.070), (0.05, 0, 0.415, 0.080, 0.108), (0.17, 0, 0.430, 0.074, 0.110), (0.26, 0, 0.450, 0.030, 0.062)]
    face = join(0.014, ball((0.010, 0, -0.008), (0.060, 0.047, 0.042)), cone((0.045, 0, -0.018), (0.140, 0, -0.030), 0.029, 0.0175), ball((0.146, 0, -0.020), 0.013))
    fore = [(0.165, 0.055, 0.40), (0.150, 0.062, 0.28), (0.172, 0.056, 0.15), (0.178, 0.056, 0.038)]
    hind = [(-0.255, 0.050, 0.44), (-0.195, 0.066, 0.315), (-0.325, 0.056, 0.175), (-0.300, 0.056, 0.038)]
    poll = (0.325, 0, 0.640)

    def colour(p, n, q):
        k = 0.86 + 0.22 * grain(p, 0.05) + 0.06 * max(0, n.z)
        muzzle = max(0, min(1, (q.x - 0.055) / 0.05)) if p.x > 0.34 and p.z > 0.5 else 0
        return shade(mix(0xffffff, 0x3a2c22, 0.75 * muzzle), k)
    at, turn, inv = beast(m, full, trunk, [(0.17, 0, 0.480), (0.25, 0, 0.550), (0.320, 0, 0.620)], [0.074, 0.054, 0.044], face, poll, 0.30, (fore, hind, [0.052, 0.030, 0.019, 0.0145], [0.070, 0.042, 0.018, 0.0145]), 0.040, 0.021,
                          1900 if full else 340, colour, ((-0.42, -0.12, 0.0), (0.50, 0.12, 0.72)))
    # White feet, chest and belly; a black nose.
    def pick(c, n):
        q = inv @ (c - Vector(poll))
        if c.x > 0.42 and q.x > 0.142:
            return 0x14100e
        if c.z < 0.10 and full or c.z < 0.06 or (c.x > 0.18 and 0.36 < c.z < 0.54 and n.x > 0.45 and abs(c.y) < 0.05):
            return shade(0xe6dccb, 0.92 + 0.1 * grain(c, 0.05))
    recolour(m, pick)
    for s in (1, -1):
        # Ears half up, their tips bent forward.
        a, b, c = at((-0.020, s * 0.030, 0.020)), at((-0.022, s * 0.046, 0.070)), at((0.012, s * 0.058, 0.082))
        ear = common(limb([a, b, c], [0.020, 0.017, 0.004], 0.004), placed(slab((0, 0, 0), (0.008 if full else 0.012, 0.1, 0.1)), tuple(b), Euler((0, 0.1, s * 0.5))))
        skin(m, ear, a - Vector((0.05, 0.06, 0.04)), a + Vector((0.08, 0.07, 0.11)), 0.004 if full else 0.007, 60 if full else 10, "body", 0xa89c90)
        if full:
            egg(m, at((0.048, s * 0.030, 0.008)), (0.008, 0.006, 0.007), "matte", 0x100c0a, sides=6, rings=4)
    tail = [(-0.330, 0, 0.500), (-0.400, 0.004, 0.535), (-0.452, 0.012, 0.605), (-0.440, 0.022, 0.685), (-0.375, 0.032, 0.712), (-0.325, 0.038, 0.680)]
    m.sweep(tail if full else tail[::1], [0.018, 0.016, 0.0145, 0.013, 0.011, 0.005], "body", 0xf0ebe4, sides=6 if full else 3)
    return m


far = Kit()
ring = lambda x, z, b, h: [(x, 0, z + h), (x, b, z), (x, 0, z - h), (x, -b, z)]
far.loft([ring(-0.33, 0.47, 0.05, 0.07), ring(-0.10, 0.44, 0.07, 0.08), ring(0.20, 0.43, 0.08, 0.12)], "body", 0xe4dfd8)
far.tube((0.18, 0, 0.48), (0.32, 0, 0.63), 0.07, "body", 0xe0dad2, sides=3, r2=0.045, caps=False)
far.tube((0.29, 0, 0.66), (0.47, 0, 0.60), 0.055, "body", 0xb9aca0, sides=3, r2=0.02)
for x, y in ((0.21, 0.055), (0.14, -0.055), (-0.34, 0.055), (-0.26, -0.055)):
    far.tube((x * 0.92, y, 0.40), (x, y, 0), 0.028, "body", 0xcfc6bc, sides=3, r2=0.016, caps=False)
far.face([(-0.32, 0, 0.47), (-0.32, 0, 0.51), (-0.45, 0.01, 0.62)], "body", 0xe0dad2, both=True)
far.face([(-0.45, 0.01, 0.60), (-0.42, 0.01, 0.63), (-0.38, 0.03, 0.72)], "body", 0xe0dad2, both=True)
save("life", "life_dog", close=dog(True).occlude(0.45, reach=0.22), near=dog(False).occlude(0.42, reach=0.22), far=far, smooth=70)
