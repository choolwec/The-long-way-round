"""Everything heard: the voices, the music lowered beneath them, and the city's own sounds, all made here. `python trailer/sound.py draft|final` writes work/sound/mix.wav."""
import os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
here = os.path.dirname(os.path.abspath(__file__)); W = f'{here}/work'; mode = sys.argv[1]
SR = 48000; N_ = int(END * SR); rng = np.random.default_rng(3)
def band(x, a, z, o=2): return sosfilt(butter(o, [a, z], 'band', fs=SR, output='sos'), x)
def low(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def high(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
fx = np.zeros((2, N_), 'f4'); dry = np.zeros((2, N_), 'f4')
def put(to, at, x, gain=1, pan=0.0):
    x = np.asarray(x); x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)]) * 1.2 if x.ndim == 1 else x
    i = int(at * SR); e = min(x.shape[1], N_ - i)
    if e > 0: to[:, i:i + e] += (x[:, :e] * gain).astype('f4')
def bed(x, a, z, up, down, gain):
    """A steady sound from a to z, with a rise and a fall."""
    n = int((z - a) * SR); t = np.arange(n) / SR; put(fx, a, x(n) * np.minimum(1, t / up) * np.minimum(1, (z - a - t) / down), gain)
wide = lambda f: lambda n: np.stack([f(n), f(n)])
def noise(n): return rng.normal(size=n)
def crickets(n):
    t = np.arange(n) / SR; o = np.zeros((2, n))
    for k in range(5):
        f = 4100 + 260 * k + 60 * rng.random(); r = 1.7 + .5 * rng.random(); p = (t * r + rng.random()) % 1
        s = np.sin(2 * np.pi * f * t) * (p < .32) * np.sin(np.pi * np.clip(p / .32, 0, 1)) * (.5 + .5 * np.sin(2 * np.pi * 44 * t)) ** 2 * (.3 + .4 * rng.random())
        a = rng.random() * np.pi / 2; o[0] += s * np.cos(a); o[1] += s * np.sin(a)
    return o
def birds(n):
    o = np.zeros((2, n))
    for _ in range(int(n / SR * 2.2)):
        f = 2400 + 2200 * rng.random(); i = int(rng.random() * n); a = rng.random() * np.pi / 2
        for j in range(rng.integers(2, 6)):
            l = int(SR * (.05 + .07 * rng.random())); t = np.arange(l) / l; q = i + int(j * SR * .13)
            if q + l >= n: break
            s = np.sin(2 * np.pi * np.cumsum(f * (1 + .18 * np.sin(np.pi * t * (1 + j % 2)))) / SR) * np.sin(np.pi * t) ** 2 * .25
            o[0, q:q + l] += s * np.cos(a); o[1, q:q + l] += s * np.sin(a)
    return o
def engine(rate):
    def f(n):
        t = np.arange(n) / SR; w = rate * (1 + .05 * np.sin(2 * np.pi * .11 * t) + .015 * np.sin(2 * np.pi * .53 * t)); p = 2 * np.pi * np.cumsum(w) / SR
        s = sum(np.sin(h * p + h) / h ** 1.1 for h in (1, 2, 3, 4, 6, 8)); road = low(noise(n), 500) * 3 + band(noise(n), 700, 2200) * .35
        return low(s * .5, 900) + road * .55
    return f
def murmur(n): return low(noise(n), 260, 1) * 2.2 * (1 + .3 * np.sin(2 * np.pi * np.arange(n) / SR * .13)) + band(noise(n), 400, 1400) * .12
def rain(n):
    s = high(noise(n), 1500, 1) * .35 + low(noise(n), 700) * .4; d = np.zeros(n); d[rng.integers(0, n, n // 700)] = rng.random(n // 700); return s + band(d, 1800, 7000) * 5
def crowd(n):
    t = np.arange(n) / SR; return band(noise(n), 350, 1500) * (1 + .5 * np.sin(2 * np.pi * .23 * t - 1) + .2 * np.sin(2 * np.pi * .9 * t))
def horn(l, f=(415, 523)):
    t = np.arange(int(SR * l)) / SR; s = sum(np.tanh(2.5 * np.sin(2 * np.pi * q * t) + .8 * np.sin(4 * np.pi * q * t)) for q in f); return band(s, 300, 3800) * np.minimum(1, t / .008) * np.minimum(1, (l - t) / .03) * .5
def click():
    t = np.arange(int(SR * .05)) / SR; return (np.sin(2 * np.pi * 1900 * t) * np.exp(-t / .004) + band(noise(len(t)), 1500, 7000) * np.exp(-t / .003)) * .6
def thump():
    t = np.arange(int(SR * .7)) / SR; return np.sin(2 * np.pi * (58 * t + 2.4 * (1 - np.exp(-t / .03)))) * np.exp(-t / .16) + low(noise(len(t)), 1200) * np.exp(-t / .05) * .8
def whoosh(l):
    n = int(SR * l); t = np.arange(n) / n; x = noise(n); return (band(x, 250, 900) * (1 - t) + band(x, 900, 4000) * t * .6) * np.sin(np.pi * t) ** 2
at = {n: b(k) for n, k, _ in CUTS}
bed(crickets, 0, 14.5, 1.2, 3, .05); bed(engine(43), .8, b(5) + .2, 2, .25, .12)
bed(birds, 12, 19.5, 2, 2, .05); bed(wide(murmur), b(5), b(12.76), .8, .1, .10); bed(engine(24), b(5), b(7), .1, .5, .07)
put(fx, 13.9, horn(.35, (392, 494)), .035, -.6); put(fx, 23.6, horn(.28), .05, .4); put(fx, 25.5, horn(.18, (370, 466)), .035, -.5)
put(fx, b(7) - .5, whoosh(2.2), .10); put(fx, b(13) - .55, whoosh(.75), .12)
bed(wide(murmur), b(15), b(24), .3, .5, .05)
bed(wide(murmur), b(24), b(30), .3, .1, .08); bed(engine(31), b(25), b(26), .1, .3, .10)
bed(wide(rain), b(26), b(27), .15, .2, .07); bed(crowd, b(28), b(30), .5, .06, .13)
put(fx, 63.6, horn(.3), .05, .5); put(fx, 64.6, horn(.5, (370, 466)), .05, -.4)
bed(wide(rain), b(30) - .02, b(32) + 1.2, .05, 1.6, .16); bed(engine(23), b(30), b(32), .3, .8, .06); put(fx, 79.4, horn(.6, (370, 466)), .03, -.5)
bed(birds, b(32), b(36), .8, 1, .05); bed(engine(46), b(32), b(36), 1, .5, .07)
put(fx, b(36) - .9, whoosh(2), .10); bed(wide(murmur), b(36), b(43), 1, 2, .04); bed(crickets, b(40), 116, 3, 2.5, .025)
put(dry, HONK, horn(.13), .30); put(dry, HONK + .2, horn(.2), .30)
# A click for each press of the button, and a thump when something is built.
for n in at:
    p = f'{W}/{mode}/{n}.log'
    if os.path.exists(p):
        taps = [int(l.split()[-1]) / (10 if mode == 'draft' else 60) for l in open(p) if l.startswith('tap at')]
        end = min([v for v in at.values() if v > at[n]])
        for i, t in enumerate(taps):
            if at[n] + t < end:
                put(fx, at[n] + t, click(), .28)
                if n[:3] in ('06a', '06b') and i == len(taps) - 1: put(fx, at[n] + t + .05, thump(), .42)
# The voices: rumble out, a little air, evened out, and a small room around them.
voice = np.zeros((2, N_), 'f4'); L = int(.5 * SR); t = np.arange(L) / SR
rooms = {R[0]: (.16, .035), N[0]: (.42, .055)}
room = np.stack([high(np.random.default_rng(i).normal(size=L), 250) for i in (1, 2)])
for (v, _), n, when, _ in WORDS:
    x, r = sf.read(f'{W}/sound/{n}.wav'); x = resample_poly(x, SR, r); x = high(x, 75); x = x + band(x, 110, 220) * .12
    # Sharp consonants are held back, more in the resident's voice.
    body = np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)); s = sosfiltfilt(butter(2, 3800, 'high', fs=SR, output='sos'), x)
    es = np.sqrt(uniform_filter1d(maximum_filter1d(s ** 2, int(.003 * SR)), int(.004 * SR))) + 1e-6; x = x - s * (1 - np.minimum(1, body * (.32 if v == R[0] else .55) / es))
    e = np.sqrt(uniform_filter1d(x ** 2, int(.03 * SR))) + 1e-5; x = x * np.minimum(1, (.09 / e) ** .45); x *= .125 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))
    tail, wet = rooms[v]; x = np.concatenate([x, np.zeros(L)])
    ir = room * np.exp(-t / (tail / 3)); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    put(voice, when, np.stack([x + wet * 3 * fftconvolve(x, c)[:len(x)] for c in ir]))
m, _ = sf.read(f'{W}/sound/music.wav', always_2d=True); m = m.T[:, :N_]; m = np.pad(m, ((0, 0), (0, N_ - m.shape[1])))
e = maximum_filter1d(np.abs(voice).max(0), int(.35 * SR)); duck = uniform_filter1d(np.clip(e / .12, 0, 1), int(.3 * SR))
mid = np.stack([band(c, 350, 3500, 1) for c in m])
m = (m - mid * .45 * duck) * (1 - .5 * duck) * .62
fx *= 1 - .3 * duck
fade = np.clip((END - np.arange(N_) / SR) / .5, 0, 1)
mix = (m + fx + dry + voice * 1.25) * fade
print('highest point', round(float(np.abs(mix).max()), 2), 'steepest step', round(float(np.abs(np.diff(mix.mean(0))).max()), 2))
sf.write(f'{W}/sound/mix.wav', mix.T, SR, subtype='FLOAT')
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-6)
print('voice above the rest, while it speaks:')
for (_, n, when, w) in WORDS:
    i = int(when * SR); j = i + int(sf.info(f'{W}/sound/{n}.wav').duration * SR); print(f'  {when:6.2f}  {db(voice[:, i:j] * 1.25) - db((m + fx)[:, i:j]):5.1f} dB  {w}')
