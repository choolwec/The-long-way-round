"""A young tree, small and lopsided, with a thin trunk."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from broadleaf import *

broadleaf("broadleaf_5", 27, count=11, middle=(0.35, -0.15, 3.35), size=(1.9, 1.65, 1.5), r=(0.7, 1.0), low=-0.6, fork=1.25, heart=0.45, foot=0.12, lean=0.3,
          look=(0x6d9250, 0x44602f, 0xa8c872), old=0xa8a052, leaf=(0.25, 0.13), sprays=(1310, 395), stems=2)
