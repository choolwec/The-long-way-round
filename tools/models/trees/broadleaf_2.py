"""An open, upright crown whose limbs show between the masses of leaf, as in the miombo woods and in many a jacaranda."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from broadleaf import *

broadleaf("broadleaf_2", 12, count=16, middle=(0, 0, 4.75), size=(2.65, 2.65, 2.25), r=(0.8, 1.1), low=-0.42, fork=1.2, heart=0.34, follow=0.15, foot=0.19, lean=0.25,
          look=(0x6a8c48, 0x43592c, 0xa6c06a), old=0xb59c4a, boughs=10, sides=8, angles=(40, 84, 128), stems=2, swell=1.08, tone=0.85, split=1.3)
