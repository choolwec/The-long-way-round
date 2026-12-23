"""A young thorn tree: small, thin and open, its pads at different heights like a vase of flowers."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from acacia import *

acacia("acacia_4", 11, [(0.2, 0.1, 4.0, 0.95), (1.2, 0.6, 3.7, 0.85), (-0.9, 0.9, 3.55, 0.9), (-0.7, -1.0, 3.8, 0.85), (0.9, -1.1, 3.35, 0.75), (-1.7, 0.0, 3.1, 0.6), (0.4, 1.7, 3.1, 0.6)],
       look=(0x7c9152, 0x4b5b31, 0xaebb6c), fork=1.0, lean=0.18, sag=0.45, sprays=(1700, 410), foot=0.1)
