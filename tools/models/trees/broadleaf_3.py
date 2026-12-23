"""A mango: low, wide and dense, dark green, with some new leaves in copper."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from broadleaf import *

broadleaf("broadleaf_3", 40, count=22, middle=(0.1, 0, 3.85), size=(3.4, 3.15, 2.15), r=(1.05, 1.4), low=-0.6, fork=1.0, heart=0.6, foot=0.25, lean=0.1,
          look=(0x558048, 0x344f2e, 0x86b066), old=0xb0804e, leaf=(0.3, 0.155), sprays=(1150, 420))
