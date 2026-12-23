"""A tall, upright tree with a crown like an egg on its end."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from broadleaf import *

broadleaf("broadleaf_4", 9, count=20, middle=(0, 0, 5.35), size=(2.05, 1.95, 3.0), r=(0.85, 1.2), low=-0.75, fork=1.7, heart=0.6, foot=0.2, lean=0.08,
          look=(0x5b8446, 0x38522d, 0x8db45f), old=0x9c944a, leaf=(0.27, 0.14), sprays=(1230, 440))
