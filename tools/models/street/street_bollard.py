"""A cast bollard. The band takes the colour of the prop, so that a row can change between red and white."""
from street_common import *


def bollard(close):
    m = Kit()
    s = 16 if close else 7
    iron = 0x3b3d40
    m.lathe([(0.14, 0), (0.14, 0.05), (0.115, 0.09), (0.1, 0.12), (0.095, 0.5)] if close else [(0.14, 0), (0.1, 0.1), (0.095, 0.5)], "matte", iron, sides=s)
    m.lathe([(0.098, 0.5), (0.098, 0.68)], "body", 0xffffff, sides=s)
    m.lathe([(0.095, 0.68), (0.092, 0.72), (0.108, 0.735), (0.108, 0.765), (0.085, 0.78), (0.1, 0.82), (0.085, 0.875), (0.045, 0.905), (0, 0.912)] if close else [(0.095, 0.68), (0.108, 0.75), (0.098, 0.83), (0, 0.912)], "matte", iron, sides=s)
    return finish(m, earth=0.6, high=0.3)


far = Kit().lathe([(0.12, 0), (0.095, 0.5)], "matte", 0x3b3d40, sides=4).lathe([(0.095, 0.5), (0.095, 0.7)], "body", 0xffffff, sides=4).lathe([(0.095, 0.7), (0, 0.9)], "matte", 0x3b3d40, sides=4)
save("street", "street_bollard", close=bollard(True), near=bollard(False), far=far)
