"""A pied cow, grazing."""
from cattle import *

HOW = dict(poll=(1.13, 0, 0.47), pitch=1.10, spread=0.85)
save("life", "cow_2", close=cow(True, pied=7, step=-0.10, points=0.8, hump=0.09, **HOW).occlude(0.45, reach=0.5), near=cow(False, pied=7, step=-0.10, points=0.8, hump=0.09, **HOW).occlude(0.42, reach=0.5),
     far=far_cow(pied=True, points=0.8, **HOW), smooth=70)
