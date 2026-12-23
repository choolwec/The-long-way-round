"""A mango: low, wide and dense, dark green, with some new leaves in copper."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from broadleaf import *

broadleaf("broadleaf_3", 40, count=22, middle=(0, 0, 4.2), size=(3.0, 2.85, 2.6), r=(1.05, 1.4), low=-0.6, fork=1.0, heart=0.6, foot=0.25, lean=0.1,
          look=(0x558048, 0x344f2e, 0x86b066), old=0xb0804e, leaf=(0.33, 0.17), sprays=(1550, 640), sides=6, parts=4, tone=1.08, fit=(0.8, 0.1, 1.08))
