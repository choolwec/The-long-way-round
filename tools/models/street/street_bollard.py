"""A cast bollard. The band takes the colour of the prop, so that a row can change between red and white."""
from street_common import *


def bollard():
    m = Kit()
    s = 16
    iron = 0x3b3d40
    m.lathe([(0.14, 0), (0.14, 0.05), (0.115, 0.09), (0.1, 0.12), (0.095, 0.5)], "matte", iron, sides=s)
    m.lathe([(0.098, 0.5), (0.098, 0.68)], "body", 0xffffff, sides=s)
    m.lathe([(0.095, 0.68), (0.092, 0.72), (0.108, 0.735), (0.108, 0.765), (0.085, 0.78), (0.1, 0.82), (0.085, 0.875), (0.045, 0.905), (0, 0.912)], "matte", iron, sides=s)
    return finish(m, earth=0.6, high=0.3)


def light(n):
    m = Kit()
    m.lathe([(0.135, 0), (0.096, 0.5)], "matte", 0x3b3d40, sides=n)
    m.lathe([(0.1, 0.5), (0.1, 0.68)], "body", 0xffffff, sides=n)
    return m.lathe([(0.105, 0.68), (0.095, 0.83), (0, 0.912)] if n > 4 else [(0.1, 0.68), (0, 0.9)], "matte", 0x3b3d40, sides=n)


save("street", "street_bollard", close=bollard(), near=lite(light(5)), far=light(4))
