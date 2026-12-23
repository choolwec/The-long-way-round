"""A cow with long lyre horns, head a little down."""
from cattle import *

save("life", "cow", close=cow(True).occlude(0.45, reach=0.5), near=cow(False).occlude(0.42, reach=0.5), far=far_cow(), smooth=70)
