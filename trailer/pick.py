"""Puts the chosen takes where the edit looks for them: work/sound/<voice>/<line>.wav. Run after `voice.py cut`."""
import os, shutil
from timeline import WORDS
here = os.path.dirname(os.path.abspath(__file__))
TAKE = {'N3': dict(n5=1, n7=1, n9=1), 'N1': dict(n3=3, n7=4), 'M': dict(m3=1)}          # every other scene uses take 2, the calmer one
for who, best in TAKE.items():
    os.makedirs(f'{here}/work/sound/{who}', exist_ok=True)
    for v, n, *_ in WORDS:
        f = f'{here}/work/voice/{who}/take{best.get(n[:2], 2)}/{n}.wav'
        if v == who[0] and os.path.exists(f): shutil.copy(f, f'{here}/work/sound/{who}/{n}.wav')
