"""Speaks the words of timeline.py with Qwen3-TTS (Apache 2.0).
`python voice.py speak N1|N3|M [takes=2] [n1 m3 ...]` reads whole scenes, so that the lines belong together, into work/voice/<voice>/take1/n1-whole.wav and so on.
`python voice.py cut [N1|N3|M]` finds the lines in them with faster-whisper, and writes one file a line; it says when a word was not heard.
The voices were made from a description by the VoiceDesign model (trailer/voices/): N1 and N3 are the two narrators, M is Mulenga Zulu. Nobody real is copied."""
import glob, os, re, sys
from difflib import SequenceMatcher
import numpy as np, soundfile as sf
from timeline import WORDS
here = os.path.dirname(os.path.abspath(__file__)); out = f'{here}/work/voice'
# A passage is every line of one scene: n1, n1b, n1c...
PASS = {}
for v, n, at, t in WORDS: PASS.setdefault(n[:2], []).append((n, t))
def speak(who, only, takes):
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(4)
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.bfloat16)
    p = m.create_voice_clone_prompt(ref_audio=f'{here}/voices/{who}.wav', ref_text=open(f'{here}/voices/{who}.txt').read().strip())
    for take in range(1, takes + 1):
        os.makedirs(f'{out}/{who}/take{take}', exist_ok=True)
        for key, lines in PASS.items():
            if key[0] != who[0].lower() or only and key not in only: continue
            torch.manual_seed(100 * take + 7); w, r = m.generate_voice_clone(text=' '.join(t for _, t in lines), language='English', voice_clone_prompt=p)
            sf.write(f'{out}/{who}/take{take}/{key}-whole.wav', w[0], r); print(who, take, key, f'{len(w[0]) / r:.1f} s', flush=True)
NUM = {'58': 'fifty eight', '38': 'thirty eight', '47': 'forty seven', '40': 'forty', '22': 'twenty two', '10': 'ten', '20': 'twenty'}
def plain(t): return ' '.join(NUM.get(w, w) for w in re.sub(r"[^a-z0-9' ]", ' ', t.lower().replace('p.s.', 'ps')).split()).split()
def cut():
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    ear = WhisperModel('small.en', compute_type='int8')
    for f in sorted(glob.glob(f'{out}/{sys.argv[2] if len(sys.argv) > 2 else "*"}/take*/*-whole.wav')):
        key = os.path.basename(f)[:2]; lines = PASS[key]; x, r = sf.read(f, dtype='float32'); said = ' '.join(t for _, t in lines)
        s, _ = ear.transcribe(resample_poly(x, 2, 3).astype('float32'), language='en', beam_size=4, word_timestamps=True, initial_prompt='Mulenga Zulu.')
        heard = [(q, w.start, w.end) for g in s for w in g.words for q in plain(w.word)]
        want = [(q, i) for i, (_, t) in enumerate(lines) for q in plain(t)]
        same = SequenceMatcher(None, [q for q, _ in want], [q for q, *_ in heard], False); pair = {a + k: j + k for a, j, n in same.get_matching_blocks() for k in range(n)}
        w = int(.01 * r); e = np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)); on = np.where(e > .012)[0]; edge = [on[0]]
        for i in range(1, len(lines)):
            last = max((heard[pair[k]][2] for k, (_, j) in enumerate(want) if j < i and k in pair), default=0); first = min((heard[pair[k]][1] for k, (_, j) in enumerate(want) if j == i and k in pair), default=last)
            a, z = int(min(last, first) * 100) - 25, int(max(last, first) * 100) + 30; a = min(max(a, edge[-1] + 15), on[-1] - 20); z = max(z, a + 20); q = np.convolve(e[a:z], np.ones(8) / 8, 'same'); edge.append(a + int(q.argmin()))
        edge.append(on[-1] + 1); score = same.ratio(); part = []
        for (n, t), s, z in zip(lines, edge, edge[1:]):
            o = np.where(e[s:z] > .012)[0]; s, z = s + o[0], s + o[-1] + 1; q = x[max(0, (s - 4) * w):(z + 8) * w].copy(); k = min(len(q), int(.06 * r)); q[-k:] *= np.linspace(1, 0, k)
            sf.write(f'{os.path.dirname(f)}/{n}.wav', q, r); part.append(f'{n} {(z - s) / 100:.2f}')
        print(f'{score:.2f}', f[len(out) + 1:-10], '|', ', '.join(part), '' if score == 1 else '| heard: ' + ' '.join(q for q, *_ in heard), flush=True)
if sys.argv[1] == 'cut': cut()
else: speak(sys.argv[2], [a for a in sys.argv[3:] if '=' not in a], int(next((a[6:] for a in sys.argv if a.startswith('takes=')), 2)))
