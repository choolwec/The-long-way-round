"""Map pin of the route planner. Replaces the built-in one. Its colour is that of the prop; the point touches the ground.
The outline stays a plain drop, so that it reads at once from high up."""
from street_common import *

TOP, R = 1.62, 0.78


def pin(sides, steps, hole):
    """A round head that runs straight down to the point where the straight side touches the ball."""
    m = Kit()
    tilt = math.asin(R / TOP)
    prof = [(0.0, 0.0), (0.05, 0.05 / math.tan(tilt))] if hole else [(0.0, 0.0)]
    for i in range(steps + 1):
        a = -tilt + (math.pi / 2 + tilt) * i / steps
        prof.append((max(0.0, R * math.cos(a)), TOP + R * math.sin(a)))
    m.lathe(prof, "body", 0xffffff, sides=sides)
    if hole:
        # A white disc with a dark edge on the front, the back and the top.
        for turn, at in (((0, math.pi / 2, 0), 1), ((0, -math.pi / 2, 0), 1), ((0, 0, 0), 1)):
            for r, d, c in ((0.44, 0.665, 0x2a2c2f), (0.385, 0.70, 0xf6f3ea)):
                m.lathe([(r, d - 0.12), (r, d - 0.02), (r - 0.03, d), (0, d + 0.012)], "matte", c, at=(0, 0, TOP), turn=turn, sides=sides)
    return m


def shaded(m):
    return m.paint(lambda p, n, c, k: shade(c, 0.72 + 0.28 * min(1, p.z / 1.5)) if k == "body" else c)


save("street", "pin", close=shaded(pin(32, 14, True)), near=shaded(pin(16, 7, True)), far=shaded(pin(8, 4, False)))
