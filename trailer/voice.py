"""Speaks the words of timeline.py with Kokoro (Apache 2.0). `python voice.py <folder with kokoro-v1.0.onnx and voices-v1.0.bin>`"""
import os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from timeline import WORDS
here = os.path.dirname(os.path.abspath(__file__)); out = f'{here}/work/sound'; os.makedirs(out, exist_ok=True)
k = Kokoro(f'{sys.argv[1]}/kokoro-v1.0.onnx', f'{sys.argv[1]}/voices-v1.0.bin')
last = 0
for (v, s), n, at, t in WORDS:
    x, r = k.create(t, voice=v, speed=s, lang='en-gb')
    i = np.where(np.abs(x) > .01)[0]; x = x[max(0, i[0] - 500):i[-1] + 2400]
    sf.write(f'{out}/{n}.wav', x, r)
    print(f'{at:6.2f} to {at + len(x) / r:6.2f}  {"OVERLAP" if at < last + .1 else ""}  {t}'); last = at + len(x) / r
