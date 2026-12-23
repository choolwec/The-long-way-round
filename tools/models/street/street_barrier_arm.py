"""A lane barrier, raised, because the traffic does not stop in the game. The arm swings over +y; the cabinet stands at the origin."""
from street_common import *

RED = 0xc9352c


def barrier():
    m = Kit()
    m.box((0, 0, 0.03), (0.4, 0.4, 0.06), "concrete", 0xb0a99d)
    m.box((0, 0, 0.55), (0.32, 0.3, 1.0), "matte", 0xe0a92e, bevel=0.03)
    m.box((-0.162, 0, 0.6), (0.01, 0.2, 0.6), "matte", 0xc79222)
    m.lathe([(0.05, 1.05), (0.05, 1.12), (0.03, 1.15), (0, 1.15)], "lamp", 0xffa030, at=(0.05, -0.06, 0), sides=10)
    m.tube((-0.2, 0, 0.9), (0.2, 0, 0.9), 0.05, "metal", 0x77736b, sides=12)
    # The arm stands 78 degrees up, with a weight on its short end.
    a = math.radians(78)
    p = lambda t: (0.21, math.cos(a) * t, 0.9 + math.sin(a) * t)
    n = 8
    for i in range(n):
        c = RED if i % 2 == 0 else WHITE
        m.tube(p(0.1 + i * 0.36), p(0.1 + (i + 1) * 0.36), 0.045 - i * 0.002, "matte", c, sides=8, caps=i == n - 1)
    m.tube(p(-0.35), p(0.12), 0.06, "metal", 0x55534e, sides=8)
    return finish(m)


def light(n, cap):
    """The cabinet and the raised arm in n pieces."""
    m = hull(Kit(), (0, 0, 0.53), (0.34, 0.32, 1.06), "matte", 0xe0a92e)
    a = math.radians(78)
    p = lambda t: (0.21, math.cos(a) * t, 0.9 + math.sin(a) * t)
    for i in range(n):
        rod(m, p(2.98 * i / n), p(2.98 * (i + 1) / n), 0.05, "matte", RED if i % 2 == 0 else WHITE)
    if cap:
        m.lathe([(0.05, 1.06), (0, 1.15)], "lamp", 0xffa030, at=(0.05, -0.06, 0), sides=4)
        rod(m, p(-0.35), p(0), 0.075, "metal", 0x55534e)
    return lite(m)


save("street", "street_barrier_arm", close=barrier(), near=light(8, True), far=light(4, False))
