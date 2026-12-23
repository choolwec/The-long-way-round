"""The trailer's music: the game's own theme (docs/soundtrack/compose.py), arranged for the picture with a Southern African band.
Every note is worked out here; nothing is sampled. `python trailer/music.py [folder]` writes music.wav (trailer/work/sound).
Scenes start and stop where timeline.py says, so small moves there are followed. sound.py borrows the instruments and tools."""
import os, sys
from functools import lru_cache
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, lfilter, oaconvolve
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
SR = 48000; BEAT = BAR / 4; TOTAL = int(END * SR)
rng = np.random.default_rng(5)
# ---------------------------------------------------------------- tools
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
T = lambda l: np.arange(int(SR * l)) / SR
db = lambda d: 10 ** (d / 20)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, z, o=2): return sosfilt(butter(o, [a, z], 'band', fs=SR, output='sos'), x)
def ends(x, a, r):
    """A clean start and stop, so that nothing clicks."""
    n = x.shape[-1]; t = np.arange(n) / SR; return x * np.minimum(1, t / a) * np.minimum(1, (n - 1 - np.arange(n)) / SR / r)
def seed(*k): return np.random.default_rng(abs(hash(tuple(int(q * 1000) for q in k))) % 2 ** 32)
def saw(f, ph=0.0):
    """A sawtooth without harsh folding. f holds a frequency for each moment."""
    d = f / SR; p = (np.cumsum(d) + ph) % 1; y = 2 * p - 1
    i = p < d; q = p[i] / d[i]; y[i] -= 2 * q - q * q - 1
    i = p > 1 - d; q = (p[i] - 1) / d[i]; y[i] -= q * q + 2 * q + 1
    return y
def players(m, l, n=7, cents=7, vib=.0035, r=None, slide=0):
    """Several players on one note, none quite in tune, spread from left to right."""
    r = r or seed(m, l, n); t = T(l); o = np.zeros((2, len(t))); off = r.normal(size=n) * cents; off -= off.mean()
    for k in range(n):
        f = hz(m) * 2 ** ((off[k] + slide * np.exp(-t / .05)) / 1200) * (1 + vib * np.minimum(1, t / .7) * np.sin(2 * np.pi * (4.7 + r.random()) * t + r.random() * 6))
        s = saw(f, r.random()); a = (k + .5) / n * np.pi / 2; o[0] += s * np.cos(a); o[1] += s * np.sin(a)
    return o / np.sqrt(n) * .6
def reverb(x, size, seedling=9, dark=1.0, pre=.018):
    """A room: early echoes, then a tail whose top fades before its bottom."""
    L = int(SR * size * 3.4); t = np.arange(L) / SR; o = np.zeros_like(x)
    for c in range(2):
        r = np.random.default_rng(seedling + c); w = r.normal(size=L)
        ir = sum(g * bp(w, a, z, 1) * np.exp(-t / (size * k)) for a, z, k, g in ((160, 500, .55, .9), (500, 2200, .5, 1), (2200, 7000, .3 / dark, .75)))
        ir *= np.minimum(1, t / .03); ir[:int(pre * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
        for _ in range(7): ir[int((pre * .5 + .05 * r.random()) * SR)] += r.choice((-1, 1)) * .16
        o[c] = oaconvolve(x[c], ir)[:x.shape[1]]
    return o
def level(x, w=.4):
    """How loud it seems from moment to moment, in dB: the ear hears little of the lowest notes and more of the bite."""
    y = hp(x, 70, 2); y = y + hp(x, 1800, 1) * .5; return 10 * np.log10(uniform_filter1d((y ** 2).sum(0), int(w * SR), mode='constant') + 1e-9)
def glue(x, over=-15, ratio=2.0, slow=.09):
    """A compressor for the whole band, deaf to the bass drum."""
    e = 10 * np.log10(uniform_filter1d((hp(x, 110, 1) ** 2).mean(0), int(.03 * SR)) + 1e-9); g = -np.maximum(0, e - over) * (1 - 1 / ratio); return x * db(uniform_filter1d(g, int(slow * SR)))
def limit(x, top=.9, look=.006):
    n = int(look * SR); g = np.minimum(1, top / (maximum_filter1d(np.abs(x).max(0), 2 * n + 1) + 1e-9)); return x * uniform_filter1d(uniform_filter1d(g, n), n)
def sweep(l, a=250, z=6000, curve=2.2, down=False, r=None):
    """Noise that climbs: many still bands, each heard as the climb goes past."""
    r = r or rng; t = T(l); u = t / l; u = u[::-1] if down else u; o = np.zeros((2, len(t)))
    for c in range(2):
        w = r.normal(size=len(t))
        for k in range(14):
            f = a * (z / a) ** (k / 13); o[c] += bp(w, f * .72, min(f * 1.4, 20000), 1) * np.exp(-((u * 13 - k) / 1.6) ** 2)
    return ends(lp(o, 6500) * u ** curve, .01, .012)
# ---------------------------------------------------------------- instruments, each about as loud as 1
@lru_cache(None)
def kalimba(m, rr=0, l=2.6):
    t = T(l); f = hz(m); r = seed(m, rr, 1); d = .75 * (76 / m) ** 2; o = []
    for c in (-1, 1):
        s = sum(a * np.sin(2 * np.pi * f * q * (1 + c * .0003) * t + p) * np.exp(-t / k) for q, a, k, p in ((1, 1, d, 0), (2, .30, d * .5, .3 + .3 * c), (3, .07, d * .3, c), (5.43, .15, .08, c), (8.9, .05, .03, 1)))
        s += .09 * bp(np.tanh(4 * np.sin(2 * np.pi * f * t)), 1800, 6000) * np.exp(-t / .1)                      # the bottle tops on the board
        s += .3 * np.sin(2 * np.pi * 196 * t) * np.exp(-t / .03) + bp(r.normal(size=len(t)), 700, 4200) * np.exp(-t / .007) * .3
        o.append(s)
    return ends(np.stack(o), .0012, .2) * .5
@lru_cache(None)
def marimba(m, rr=0, l=1.3):
    t = T(l); f = hz(m); r = seed(m, rr, 2); d = .34 * (60 / m) ** 1.6
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / d) + .3 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / d * 3.5) + .08 * np.sin(2 * np.pi * f * 9.4 * t) * np.exp(-t / .02) + lp(r.normal(size=len(t)), 1400) * np.exp(-t / .008) * .7
    return ends(s, .0015, .1)
@lru_cache(None)
def string(m, rr=0, l=1.7, ring=2.4, soft=.09, bite=5200, pick=.13):
    """One plucked string, exactly in tune."""
    r = seed(m, rr, 3); P = SR / hz(m); D = int(P); fr = P - D; n = int(SR * l); x = np.zeros(n); k = D
    b = lp(r.uniform(-1, 1, k + 400), bite, 1)[400:]; x[:k] = b - b.mean(); q = max(1, int(P * pick)); x[q:] -= .85 * x[:-q].copy()
    u = 1 + fr; lag = np.array([-(u - 1) * (u - 2) * (u - 3) / 6, u * (u - 2) * (u - 3) / 2, -u * (u - 1) * (u - 3) / 2, u * (u - 1) * (u - 2) / 6])
    h = np.convolve([soft, 1 - 2 * soft, soft], lag) * 10 ** (-3 * P / SR / ring)
    y = lfilter([1.0], np.concatenate([[1], np.zeros(D - 3), -h]), x); return ends(y / (np.abs(y).max() + 1e-9), .0008, .08)
@lru_cache(None)
def guitar(m, rr=0, l=1.5, mute=False):
    """The clean electric guitar of a dance band."""
    y = string(m, rr, .5 if mute else l, .32 if mute else 2.2, .12 if mute else .07); y = y + .8 * bp(y, 1700, 4200, 1) + .45 * bp(y, 180, 480, 1); y = lp(np.tanh(y * 1.3), 6500); return y / np.abs(y).max()
@lru_cache(None)
def pizz(m, rr=0):
    y = string(m, rr, .7, .42, .16, 2600, .2); y = y + .9 * bp(y, 220, 700, 1) + .4 * string(m + .07, rr + 5, .7, .36, .16, 2200, .3); return y / np.abs(y).max()
@lru_cache(None)
def bass(m, l, rr=0):
    t = T(l); f = hz(m) * 2 ** (-.5 * np.exp(-t / .012) / 12); s = saw(f); ph = 2 * np.pi * np.cumsum(f) / SR
    g = np.exp(-t / .09); y = .85 * np.sin(ph) + .35 * np.sin(2 * ph) * np.exp(-t / .5) + (lp(s, 1500) * g + lp(s, 420) * (1 - g)) * .5 + bp(seed(m, rr).normal(size=len(t)), 500, 1800) * np.exp(-t / .006) * .25
    return ends(np.tanh(y * 1.25) * np.exp(-t / 1.6), .004, .045) * .8
@lru_cache(None)
def strings(m, l, a=.4, r=.6, bright=3000, swell=False):
    x = players(m, l, 8 if m > 50 else 6, 7); t = T(l); d = lp(x, min(1100, bright * .45)); y = lp(x, bright)
    u = np.minimum(1, t / l) if swell else np.minimum(1, t / max(a, .02)) * .8 + .2
    y = d * (1 - u) + y * u; y = y + .35 * bp(y, 280, 520, 1); return ends(y, a, min(r, l * .5)) * .55
@lru_cache(None)
def choir(m, l, a=.35, r=.8):
    x = players(m, l, 9, 11, .006); y = sum(g * bp(x, f * .86, f * 1.16, 1) for f, g in ((680, 1.0), (1120, .6), (2500, .22), (3300, .1))) + .5 * lp(x, hz(m) * 1.3); return ends(y, a, min(r, l * .5)) * .8
@lru_cache(None)
def brass(m, l, a=.03, bright=2600):
    x = players(m, l, 5, 6, .002, slide=-40); t = T(l); g = np.exp(-t / .22) * .75 + .25; y = lp(x, 750) * (1 - g) + lp(x, bright) * g; return ends(np.tanh(y * 1.3), a, min(.16, l * .4)) * .7
@lru_cache(None)
def braam(m, l=2.2):
    """Low brass with its teeth showing, but not in your ears."""
    t = T(l); x = sum(g * players(m + k, l, 7, 9, .001, slide=-90) for k, g in ((0, 1), (7, .45), (12, .7))); g = np.minimum(1, t / .05) * (np.exp(-t / .5) * .85 + .15) * (1 + .12 * np.sin(2 * np.pi * 21 * t))
    y = np.tanh((lp(x, 380) * (1 - g) + lp(x, 1900) * g) * 1.6); y = y + np.sin(2 * np.pi * hz(m) * t) * .6; return ends(y * np.exp(-t / 1.3), .012, .5) * .7
@lru_cache(None)
def whistle(m, l):
    """A penny whistle, sliding up into the note."""
    t = T(l); f = hz(m) * 2 ** (-.9 * np.exp(-t / .028) / 12) * (1 + .006 * np.clip((t - .15) / .25, 0, 1) * np.sin(2 * np.pi * 5.6 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    return ends(np.sin(ph) + .14 * np.sin(2 * ph) + .06 * np.sin(3 * ph) + .05 * bp(seed(m, l).normal(size=len(t)), 1500, 6000), .022, .06)
@lru_cache(None)
def rhodes(m, l=2.4):
    t = T(l); f = hz(m); d = np.sin(2 * np.pi * f * t) * 1.0 * np.exp(-t / .6) + .22 * np.sin(2 * np.pi * f * 14 * t) * np.exp(-t / .04); s = np.sin(2 * np.pi * f * t + d) * np.exp(-t / 1.3); w = .22 * np.sin(2 * np.pi * 4.1 * t)
    return ends(np.stack([s * (1 + w), s * (1 - w)]), .004, .15)
def harmonium(notes, l, droop=0, seedling=1):
    """A tired pump organ: two reeds to a note, and bellows that leak."""
    t = T(l); r = np.random.default_rng(seedling); o = np.zeros((2, len(t))); air = 1 + .10 * np.sin(2 * np.pi * .9 * t + r.random() * 6) + .05 * np.sin(2 * np.pi * 5.3 * t)
    for m in notes:
        for c, d in ((0, -5), (1, 6)):
            f = hz(m) * 2 ** ((d + r.normal() * 4 + 6 * (air - 1) * 10) / 1200) * 2 ** (-droop * np.clip((t - l * .45) / (l * .55), 0, 1) ** 1.6 / 12); s = saw(f, r.random()); s = lp(s, 1900, 1) + .8 * bp(s, 600, 1300, 1); o[c] += s * .75; o[1 - c] += s * .35
    o += bp(r.normal(size=(2, len(t))), 500, 2600, 1) * .07 * len(notes); return ends(lp(o * air, 4200), .09, .16 if not droop else l * .35) / np.sqrt(len(notes))
# Drums. Each has a few takes, so that no two strokes in a row are alike.
@lru_cache(None)
def kick(rr=0, deep=1.0):
    t = T(.55); s = np.sin(2 * np.pi * (47 * t + 3.6 * deep * (1 - np.exp(-t / .024)))) * np.exp(-t / (.13 * deep)); return ends(np.tanh(1.5 * s) + bp(seed(rr, 7).normal(size=len(t)), 1200, 5000) * np.exp(-t / .004) * .3, .0006, .1)
@lru_cache(None)
def snare(rr=0):
    """The big one: skin, wires and four pairs of hands."""
    t = T(.7); r = seed(rr, 8); o = []
    for c in range(2):
        w = r.normal(size=len(t)); h = sum(np.where(t >= d, np.exp(-(t - d) / .011), 0) for d in (0, .009 + .002 * c, .019))
        o.append(np.sin(2 * np.pi * (182 * t + 1.1 * (1 - np.exp(-t / .02)))) * np.exp(-t / .09) * .9 + bp(w, 900, 6500, 1) * np.exp(-t / .11) * .8 + bp(w, 900, 2600) * h * .9)
    return ends(np.tanh(np.stack(o)), .0006, .15) * .8
@lru_cache(None)
def clap(rr=0):
    t = T(.3); r = seed(rr, 9); o = []
    for c in range(2): x = bp(r.normal(size=len(t)), 850, 3400); e = sum(np.where(t >= d, np.exp(-(t - d) / .009), 0) for d in (0, .009 + .004 * r.random(), .02 + .005 * r.random())) + np.where(t >= .028, np.exp(-(t - .028) / .055), 0) * .7; o.append(x * e)
    return ends(np.stack(o), .0006, .05) * .9
@lru_cache(None)
def shaker(rr=0, long=False):
    """Hosho: gourds full of seeds."""
    t = T(.16); r = seed(rr, 10); x = bp(r.normal(size=(2, len(t))), 3800, 11000, 1) * (1 + .8 * (r.random((2, len(t))) > .985)); return ends(x * np.minimum(1, t / (.022 if long else .008)) * np.exp(-t / (.036 if long else .017)), .002, .02)
@lru_cache(None)
def hand(kind, m=57, rr=0):
    """Hand drums: tone, slap, bass."""
    t = T(.5); r = seed(rr, m, 11); f = hz(m) * (1 + .002 * rr); w = r.normal(size=len(t))
    if kind == 'tone': s = sum(a * np.sin(2 * np.pi * (f * q * t + .5 * (1 - np.exp(-t / .012)))) * np.exp(-t / d) for q, a, d in ((1, 1, .12), (1.59, .35, .06), (2.3, .15, .035))) + lp(w, 2500) * np.exp(-t / .005) * .7
    elif kind == 'slap': s = np.sin(2 * np.pi * f * 1.6 * t) * np.exp(-t / .035) * .5 + bp(w, 900, 4200) * np.exp(-t / .022) * 1.5
    else: s = np.sin(2 * np.pi * (f * .5 * t + 1.0 * (1 - np.exp(-t / .02)))) * np.exp(-t / .16) + lp(w, 700) * np.exp(-t / .012)
    return ends(s, .0008, .08) * .8
@lru_cache(None)
def bell(m, rr=0):
    t = T(.35); f = hz(m); return ends(sum(a * np.sin(2 * np.pi * f * q * t) * np.exp(-t / d) for q, a, d in ((1, 1, .07), (1.48, .6, .05), (2.74, .2, .02))), .001, .05) * .6
@lru_cache(None)
def taiko(f=58, rr=0):
    t = T(1.7); r = seed(f, rr, 12); w = r.normal(size=(2, len(t))); s = np.sin(2 * np.pi * (f * t + 3.8 * (1 - np.exp(-t / .032)))) * np.exp(-t / .33) + .3 * np.sin(2 * np.pi * f * 1.59 * t) * np.exp(-t / .15) + .15 * np.sin(2 * np.pi * f * 2.3 * t) * np.exp(-t / .08)
    return ends(np.tanh((s + lp(w, 900) * np.exp(-t / .04) * 1.3 + bp(w, 1500, 4000) * np.exp(-t / .006) * .4) * 1.4), .0007, .3) * .85
@lru_cache(None)
def boom(l=4.0, f=33):
    t = T(l); s = np.sin(2 * np.pi * (f * t + 6 * (1 - np.exp(-t / .075)))); s = np.tanh(1.8 * s) * np.exp(-t / (l * .24)); w = lp(seed(l, f).normal(size=(2, len(t))), 260) * np.exp(-t / .3) * 1.8; return ends(s + w, .0008, l * .3) * .8
@lru_cache(None)
def cymbal(l=3.0, rr=0):
    t = T(l); r = seed(l, rr, 13); w = r.normal(size=(2, len(t))); s = bp(w, 3200, 9500, 1) * np.exp(-t / (l * .24)) + .7 * hp(w, 7000, 1) * np.exp(-t / .12); s += .12 * sum(np.sin(2 * np.pi * f * t + f) for f in 2400 + 5200 * r.random(14)) * np.exp(-t / .5) * .4; return ends(lp(s, 12500), .0015, l * .3) * .6
def riser(l, note=None):
    x = sweep(l, 200, 4200) * .7
    if note:
        t = T(l); u = t / l
        for k in range(6): s = saw(hz(note + (0, 7, 12)[k % 3]) * 2 ** (u ** 2 + .06 * rng.normal() / 12), rng.random()); s = lp(s, 700) * (1 - u) + lp(s, 3600) * u; x[k % 2] += s * u ** 1.6 * .28 * (1 + .5 * np.sin(2 * np.pi * np.cumsum(4 + 20 * u ** 2) / SR))
    return ends(x, .02, .006)
# ---------------------------------------------------------------- a scene of the film
BUS = dict(mel=(1.0, 170), band=(1.0, 120), strg=(1.0, 95), drum=(1.0, 28), low=(1.0, 24))
class Scene:
    """Music from bar a to bar z. Places are beats after a. It either rings on after z or stops dead there."""
    def __init__(s, a, z, loud, ring=0.0, size=.9, pump=.0):
        s.a, s.z, s.loud, s.ring, s.size, s.pump = a, z, loud, ring, size, pump; s.i0 = int((b(a) - BAR) * SR); s.n = int((b(z) - b(a) + BAR + ring) * SR); s.bus = {}; s.kicks = []; s.dips = []
        s.q = lambda bar: (bar - a) * 4
        s.len = s.q(z); s.shape = lambda q: np.ones_like(q)
    def put(s, bus, q, x, g=1.0, pan=0.0, wet=.2, human=.005, late=0.0):
        if q < -4 or q >= s.len + .01 and not s.ring: return
        i = int(round((BAR + q * BEAT + (rng.normal() * human + late)) * SR)); i = max(0, i)
        if x.ndim == 1: x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)]) * 1.41
        elif pan: x = x * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]])
        e = min(x.shape[1], s.n - i)
        if e <= 0: return
        d, w = s.bus.setdefault(bus, (np.zeros((2, s.n)), np.zeros((2, s.n)))); d[:, i:i + e] += x[:, :e] * g; w[:, i:i + e] += x[:, :e] * g * wet
    def render(s, out):
        o = np.zeros((2, s.n)); t = np.arange(s.n) / SR
        pump = np.ones(s.n)
        for q in s.kicks:
            i = int((BAR + q * BEAT) * SR); e = min(int(.3 * SR), s.n - i)
            if e > 0 and i >= 0: k = np.arange(e) / SR; pump[i:i + e] = np.minimum(pump[i:i + e], 1 - s.pump * np.minimum(1, k / .004) * np.exp(-k / .09))
        for q in s.dips:                                                                 # the band holds its breath before a blow
            i = int((BAR + q * BEAT) * SR); k = int(.075 * SR)
            if i > k: pump[i - k:i] *= 1 - .75 * np.sin(np.linspace(0, np.pi / 2, k)) ** 2
        wet = np.zeros((2, s.n))
        for n, (d, w) in s.bus.items():
            g, cut = BUS[n]; k = pump if n != 'mel' or s.dips else 1; o += hp(d, cut) * g * k; wet += hp(w, max(cut, 160)) * g
        if s.size: o += reverb(wet, s.size) * 1.5 * (1 - (1 - pump) * .7)
        q = (t - BAR) / BEAT; o *= s.shape(q); m = level(o)[int(BAR * SR):int((BAR + s.len * BEAT) * SR)]; o *= db(s.loud - np.percentile(m, 90))
        end = BAR + s.len * BEAT
        o *= np.clip((end + s.ring - t) / max(s.ring * .7, .008), 0, 1) ** (1.5 if s.ring else 1)
        o = s.after(o) if hasattr(s, 'after') else o
        i = max(0, s.i0); j = i - s.i0; e = min(s.n - j, out.shape[1] - i); out[:, i:i + e] += o[:, j:j + e]
        print(f'  bars {s.a:5.2f} to {s.z:5.2f}', flush=True)
# ---------------------------------------------------------------- the theme
CH = [(0, (0, 4, 7, 14)), (-3, (0, 3, 7, 10)), (5, (0, 4, 7, 11)), (7, (0, 4, 7, 10))]
MEL = [[(0, 2, 1), (1, 3, .5), (1.5, 4, 1), (2.5, 3, .5), (3, 2, 1)], [(0, 1, 1.5), (1.5, 0, .5), (2, 1, 1), (3, 2, 1)], [(0, 5, 1), (1, 4, .5), (1.5, 3, 1), (2.5, 4, 1.5)], [(0, 3, 1), (1, 2, .5), (1.5, 1, 2)]]
SC = (0, 2, 4, 7, 9); K, H = 60, 62
deg = lambda key, d: key + 12 + 12 * (d // 5) + SC[d % 5]
swing = lambda i: i * .25 + (.03 if i % 2 else 0)      # sixteenths lean a little, as hands do
def tones(k, key, lo):
    """The notes of chord k, laid out from lo upwards."""
    r, c = CH[k % 4]; return sorted(lo + (key + r + x - lo) % 12 for x in c)
# Highlife guitar, in steps above the key: sixteenth, note
RIFF = [[(0, 16), (2, 19), (3, 16), (5, 12), (6, 16), (8, 19), (10, 21), (11, 19), (13, 16), (14, 14)], [(0, 12), (2, 16), (3, 12), (5, 9), (6, 12), (8, 16), (10, 19), (11, 16), (13, 12), (14, 9)],
        [(0, 17), (2, 21), (3, 17), (5, 12), (6, 17), (8, 21), (10, 24), (11, 21), (13, 17), (14, 16)], [(0, 14), (2, 19), (3, 14), (5, 11), (6, 14), (8, 19), (10, 23), (11, 21), (13, 19), (14, 17)]]
UNDER = {24: 21, 23: 19, 21: 17, 19: 16, 17: 12, 16: 12, 14: 11, 12: 9, 11: 7, 9: 4}   # the second guitar, below the first
def lead(s, q, k, key, g, inst='kalimba', up=0, n=4, wet=.4):
    for p, d, l in MEL[k % 4]:
        if p >= n: continue
        m = deg(key, d) + up; l = min(l, n - p)
        if inst == 'kalimba': s.put('mel', q + p, kalimba(m, int(p * 2) % 3), g * (1 + .1 * (p % 2 == 0)), .05, wet)
        elif inst == 'whistle': s.put('mel', q + p, whistle(m, round(l * BEAT + .03, 3)), g, -.15, wet)
        elif inst == 'strings': s.put('strg', q + p, strings(m, round(l * BEAT + .28, 3), .07, .25, 4200), g, 0, wet)
        elif inst == 'brass': s.put('strg', q + p, brass(m, round(l * BEAT + .06, 3)), g, 0, wet)
        elif inst == 'choir': s.put('strg', q + p, choir(m, round(l * BEAT + .35, 3), .1, .35), g, 0, wet)
def interlock(s, q, k, key, g, n=4):
    """Two thumb pianos, one on the beat and one between, making a tune neither plays."""
    c = tones(k, key, 72); e = tones(k, key, 67)
    for i in range(16):
        if i * .25 >= n: break
        a = .75 + .25 * (i % 4 == 0) + rng.normal() * .05
        if i % 2 == 0: s.put('band', q + swing(i), kalimba(c[(0, 2, 1, 3, 0, 1, 3, 2)[i // 2]], i // 2 % 3, 1.4), g * a, -.62, .22)
        elif i not in (7, 13): s.put('band', q + swing(i), kalimba(e[(3, 1, 2, 0, 2, 3, 1, 0)[i // 2]], i // 2 % 3, 1.4), g * a * .85, .62, .22)
def wood(s, q, k, key, g, n=4):
    c = tones(k, key, 48)
    for i, j in ((0, 0), (3, 2), (4, 1), (6, 3), (8, 0), (10, 2), (11, 1), (14, 3)):
        if i * .25 < n: s.put('band', q + swing(i), marimba(c[j] + (12 if i % 3 else 0), i % 3), g * 1.5 * (1.1 if i in (0, 8) else .8), -.28, .2)
def riff(s, q, k, key, g, n=4, two=True):
    for i, x in RIFF[k % 4]:
        if i * .25 >= n: continue
        a = g * (.85 + .25 * (i % 4 == 0) + rng.normal() * .06); s.put('band', q + swing(i), guitar(key + x, i % 3), a * 1.5, .52, .18, .006, .006)
        if two: s.put('band', q + swing(i), guitar(key + UNDER[x], i % 3 + 3), a * 1.15, -.52, .18, .007, .012)
def chop(s, q, k, key, g, n=4):
    for p in (.5, 1.5, 2.5, 3.5):
        if p < n:
            for j, m in enumerate(tones(k, key, 64)[:3]): s.put('band', q + p + j * .012, guitar(m, j, .4, True), g, -.4, .15)
def run(s, q, k, key, g, n=4, half=False):
    """The bass line."""
    r = key - 24 + CH[k % 4][0]; r2 = key - 24 + CH[(k + 1) % 4][0]; r += 12 * (r < 29); r2 += 12 * (r2 < 29); third = 3 if k % 4 == 1 else 4; to = r2 - 1 if k % 4 == 3 else r2 - 2 if r2 > r else r2 + 2
    line = ((0, r, 1.6), (2, r, .7), (2.75, r + 7, .5), (3.5, to, .5)) if half else ((0, r, .8), (1, r + 7, .4), (1.5, r + 12, .4), (2, r + 9 if third == 4 else r + 10, .45), (2.5, r + 7, .5), (3, r + third, .4), (3.5, to, .5))
    for p, m, l in line:
        if p < n: s.put('low', q + p, bass(m, round(min(l, n - p) * BEAT, 3)), g * (1 if p == 0 else .85), 0, .02, .003)
def pads(s, q, k, key, g, n=4, lo=55, bright=2600, voice=0.0, a=.3):
    l = round(n * BEAT + .55, 3)
    for m in tones(k, key, lo): s.put('strg', q, strings(m, l, a, .55, bright), g, 0, .4, .01)
    if voice:
        for m in tones(k, key, lo + 5): s.put('strg', q, choir(m, l, a, .55), voice, 0, .5, .01)
def drums(s, q, g, n=4, seeds=1.0, foot='dance', skins=1.0, claps=0.0, cow=0.0, fast=False):
    for i in range(32 if fast else 16):
        p = i / 8 if fast else swing(i)
        if p >= n: break
        i4 = i // 2 if fast else i; off = i4 % 4 == 2; s.put('drum', q + p, shaker(i % 5, off), g * seeds * (.62 if off else .36 if i4 % 2 == 0 else .24) * (.62 if fast and i % 2 else 1), .45 if i % 2 else .3, .06, .003, -.004)
    foot = {'dance': ((0, 1), (1, .55), (1.75, .5), (2.5, .8)), 'half': ((0, 1.15), (.75, .5), (2.75, .75)), 'four': ((0, 1), (1, .8), (2, .9), (2.75, .45), (3, .8)), None: ()}[foot]
    for p, a in foot:
        if p < n: s.put('drum', q + p, kick(int(p * 4) % 3), g * a * .8, 0, .02, .0 if p == 0 else .002); s.kicks.append(q + p)
    for i, kind, m, a in ((0, 'bass', 50, .6), (2, 'slap', 62, .3), (3, 'tone', 60, .5), (6, 'tone', 60, .45), (7, 'tone', 60, .3), (8, 'bass', 50, .4), (10, 'slap', 62, .5), (12, 'tone', 55, .55), (13, 'tone', 55, .32), (14, 'tone', 57, .5), (15, 'slap', 62, .22)):
        if skins and i * .25 < n: s.put('drum', q + swing(i), hand(kind, m, int(rng.integers(3))), g * skins * a * .6 * (1 + rng.normal() * .08), -.38 if m == 60 else .22 if m < 58 else -.15, .2, .005)
    for p in (1, 3):
        if claps and p < n: s.put('drum', q + p, clap(p), g * claps * .5, .05, .3, .004)
    for i, m in ((0, 84), (3, 79), (6, 79), (8, 84), (11, 79), (14, 79)):
        if cow and i * .25 < n: s.put('drum', q + swing(i), bell(m, i % 2), g * cow * .16, .58, .22)
def fill(s, q, n, g, up=True):
    """Hands run down the drums into the next bar."""
    c = int(n * 4)
    for i in range(c): u = i / max(1, c - 1); s.put('drum', q + i * .25, hand('tone', int(52 + 12 * (u if up else 1 - u)), i % 3), g * (.35 + .5 * u), -.5 + u, .2, .004)
def hit(s, q, k, key, g, big=False):
    """The band lands together, on a cut or a card."""
    if q > 0: s.dips.append(q)
    s.put('drum', q, kick(1, 1.25), g * 1.0, 0, .05, 0); s.kicks.append(q); s.put('drum', q, cymbal(2.4 if big else 1.5, int(q) % 3), g * (.34 if big else .22), .25 if int(q) % 2 else -.25, .3, 0)
    s.put('drum', q, snare(int(q) % 2) if big else clap(5), g * .6, 0, .4, 0); s.put('drum', q, taiko(62, int(q) % 2), g * .5, 0, .3, 0)
    for m in tones(k, key, 55): s.put('strg', q, brass(m, .3 if not big else .6), g * .3, 0, .35, 0)
marks = lambda s: sorted({s.q(k) for _, k, _ in CUTS if s.a < k < s.z} | {s.q(c[0]) for c in CARDS if s.a < c[0] < s.z})
start = {n: k for n, k, _ in CUTS}; word = {n: t for _, n, t, _ in WORDS}
CLIMB = next(CUTS[i - 1][0] for i, q in enumerate(CUTS) if q[0] == 'BLACK')       # the shot that leads up to the title
BREATH = .30       # the silence before the great moment
LAND = b(start['27-open'])
def compose():
    out = np.zeros((2, TOTAL)); S = start
    # 1. The queue. A clock, plucked strings, a thumb piano with little to say; it stops to hear about his patience.
    s = Scene(0, S['02-bumper'], -25, 0, .55); stop = int((word['n1c'] - .12) / BEAT)
    for q, m, g in ((0, 60, .6), (1, 67, .35), (2, 64, .5), (3, 67, .35), (3.5, 69, .3), (4, 57, .6), (5, 64, .35), (6, 60, .5), (7, 64, .35), (7.5, 62, .3), (8, 53, .6), (9, 60, .35), (9.5, 64, .35), (10, 55, .65)):
        if q <= stop: s.put('band', q, pizz(m, int(q) % 3), g, -.25 if q % 2 else .15, .25)
    for q in range(stop + 1): s.put('drum', q + .5, bell(91 if q % 2 else 88), .07, .5, .25)
    for q, d in ((1.5, 2), (2.5, 3), (5.5, 4), (6.5, 2), (8.5, 5), (9, 4), (9.5, 3), (10, 1)):
        if q <= stop: s.put('mel', q, kalimba(deg(K, d), int(q) % 3), .55, .1, .3)
    late = np.ceil(((word['n1c'] + 1.45) / BEAT) * 2) / 2
    s.put('band', late, pizz(72, 1), .4, 0, .3); s.put('band', late + .25, pizz(71, 1), .3, 0, .3)                       # one eyebrow
    s.render(out)
    # 2. People. The groove walks in, and lifts with the camera until the whole city is there.
    a = S['03-names']; s = Scene(a, S['05-early'], -17.5, 1.6, .8, .35); up = s.q(S['04-rise']); land = s.q(CARDS[0][0]); fill(s, -1, 1, .7)
    for i in range(4): s.put('drum', -1 + i * .25, shaker(i, i == 2), .25, .4, .05)
    for q, k, n in ((0, 0, 4), (4, 1, up - 4)):
        drums(s, q, .9, n, foot='dance' if q else 'dance', skins=.8); run(s, q, k, K, .6, n); riff(s, q, k, K, .30, n, q > 0); interlock(s, q, k, K, .20, n)
        if q == 0: lead(s, q, k, K, .42, n=n)
    pads(s, up, 2, K, .16, land - up, bright=3800); s.put('strg', up, sweep((land - up) * BEAT, 400, 6000), .5, 0, .2, 0); fill(s, up, land - up, .8); s.put('low', up, bass(41, .55), .6)
    n1 = s.len - land; hit(s, land, 2, K, 1.0, True); s.put('low', land, boom(2.4, 38), .55, 0, .1, 0)
    for q, k, n in ((land, 2, min(3, n1)), (land + 3, 3, max(0, n1 - 3))):
        drums(s, q, 1, n, claps=.8, cow=.6); run(s, q, k, K, .66, n); riff(s, q, k, K, .30, n); interlock(s, q, k, K, .18, n); wood(s, q, k, K, .2, n); pads(s, q, k, K, .15, n, voice=.05); lead(s, q, k, K, .42, n=n); lead(s, q, k, K, .13, 'strings', n=n)
    s.shape = lambda q, up=up: np.where(q < up, .62, .62 + .38 * np.clip((q - up) / (land - up), 0, 1)); s.render(out)
    # 3. Before dawn: the letter
    s = Scene(S['05-early'], S[CLIMB], -26, 2.2, 1.5)
    for q, k, n in ((0, 0, 4), (4, 1, 4), (8, 2, s.len - 8)):
        lead(s, q, k, K, .5, n=n, wet=.6); pads(s, q, k, K, .17, n, 48, 1500, .06, .8)
        for j, m in enumerate(tones(k, K, 50)): s.put('band', q + .04 * j, rhodes(m), .16, -.3 + .2 * j, .4)
    s.render(out)
    # 4. The engineer: a climb, then black
    s = Scene(S[CLIMB], S['BLACK'], -17, 0, .7); l = s.len * BEAT; s.put('strg', 0, riser(l, 55), .8, 0, .2, 0)
    for i in range(int(s.len * 4)): u = i * .25 / s.len; s.put('drum', i * .25, taiko(66, i % 2), .10 + .5 * u ** 1.6, .4 * (-1) ** i, .2, .002); s.put('band', i * .25, guitar(67, i % 3, .4, True), .1 + .25 * u, .3, .2)
    s.shape = lambda q: .25 + .75 * np.clip(q / s.len, 0, 1) ** 1.3; s.render(out)
    # 5. The title
    s = Scene(S['TITLE'], S['07-bridge'], -11.5, 0, 1.7, .3); s.dips.append(s.len); s.put('low', 0, boom(4.6, 33), 1.15, 0, .15, 0); s.put('low', 0, bass(36, 2.2), .7, 0, 0, 0); s.put('drum', 0, cymbal(4.5), .55, 0, .5, 0); s.put('drum', 0, snare(), .6, 0, .7, 0); s.put('strg', 0, braam(36, 2.6), .42, 0, .3, 0)
    for f, p in ((55, -.3), (62, .3)): s.put('drum', 0, taiko(f), .8, p, .5, 0)
    for q, k, n in ((0, 0, 4), (4, 2, 2), (6, 3, s.len - 6)):
        pads(s, q, k, K, .24, n, 52, 3200, .13, .02 if q == 0 else .1); r = 36 + CH[k][0]; r -= 12 * (r > 40)
        if q: s.put('low', q, bass(r, n * BEAT), .7); s.put('drum', q, taiko(58), .7, 0, .4, 0); s.put('low', q, boom(1.8, 36), .35, 0, .1)
    for p, m, l in ((0, 76, 1), (1, 79, .5), (1.5, 81, 1), (2.5, 79, .5), (3, 76, 1), (4, 84, 1), (5, 81, 1), (6, 79, 1), (7, 74, 1)):
        s.put('mel', p, kalimba(m, int(p) % 3), .5, 0, .5); s.put('strg', p, strings(m, l * BEAT + .3, .06, .25, 4200), .26, 0, .4); s.put('strg', p, brass(m - 12, l * BEAT + .1), .2, 0, .4)
    for i in range(12): s.put('drum', 5 + i * .25, taiko(66 + i % 3 * 4, i % 2), .12 + .035 * i, -.5 + i / 11, .25)
    for i in range(32): s.put('drum', i * .25, shaker(i % 5, i % 4 == 2), .12 * (1 + (i % 4 == 2)), .4, .1)
    s.put('strg', 6, sweep(2 * BEAT, 300, 6000), .5, 0, .2, 0); s.render(out)
    # 6. The job: joy, a layer more every two bars, until somebody presses play and the record runs down
    s = Scene(S['07-bridge'], S['16-jam'], -14, 0, .75, .4); hit(s, 0, 0, K, 1, True); s.put('low', 0, boom(2.2, 38), .5, 0, .1, 0)
    for k in range(int(np.ceil(s.len / 4))):
        q = 4 * k; n = min(4, s.len - q); y = k // 2
        drums(s, q, 1, n, seeds=1 + .1 * y, foot='dance' if y < 2 else 'four', skins=.8 + .1 * y, claps=(0, .7, .9, 1)[min(y, 3)], cow=(0, .6, .8, 1)[min(y, 3)], fast=y >= 3); run(s, q, k, K, .72, n); riff(s, q, k, K, .30, n, y > 0); lead(s, q, k, K, .44, n=n)
        interlock(s, q, k, K, .15 + .02 * y, n)
        if y > 0: wood(s, q, k, K, .24, n); chop(s, q, k, K, .12, n)
        pads(s, q, k, K, (.08, .12, .16, .19)[min(y, 3)], n, 55, 2600 + 400 * y, .03 * y)
        if y > 1: lead(s, q, k, K, .34, 'strings', n=n)
        if y > 2: lead(s, q, k, K, .10, 'whistle', 12, n); lead(s, q, k, K, .12, 'brass', -12, n)
        if k % 2: fill(s, q + n - 1, 1, .7)
    for q in marks(s): hit(s, q, int(q // 4), K, .8 + .2 * q / s.len); s.put('low', q, boom(1.2, 41), .30, 0, .05, 0)
    s.shape = lambda q: .74 + .26 * np.clip(q / (s.len - 3), 0, 1); power = 2 * BEAT
    def rundown(x):
        a, z = int((BAR + s.len * BEAT - power) * SR), int((BAR + s.len * BEAT) * SR); u = np.arange(z - a) / (z - a); pos = a + np.cumsum((1 - u) ** 1.25); g = np.clip((1 - u) / .12, 0, 1)
        for c in range(2): y = np.interp(pos, np.arange(len(x[c])), x[c]); w = lp(y, 900); x[c, a:z] = (y * (1 - u) + w * u) * g
        x[:, z:] = 0; return x
    s.after = rundown; s.render(out)
    # 7. The hymn book, on a pump organ, as far as the queue allows. (Bar 21 belongs to the car horns, in sound.py.)
    s = Scene(S['17-inside'], S['18-still'], -25, 0, .8); hymn = [(0, 1.5, (48, 60, 64, 72)), (1.5, .5, (50, 59, 65, 74)), (2, 1, (48, 60, 67, 76)), (3, 1, (53, 60, 69, 77)), (4, 1, (55, 60, 67, 76)), (5, .5, (57, 60, 64, 72)), (5.5, .5, (53, 60, 65, 72)), (6, 1, (55, 59, 62, 71))]
    for q, l, c in hymn: s.put('mel', q, harmonium(c, l * BEAT + .05, seedling=int(q * 2) + 1), .4, 0, .3, .012)
    q = max(7.5, np.ceil((word['m2c'] + .85 - b(s.a)) / BEAT * 2) / 2); s.put('mel', q, harmonium((48, 60, 64, 72), max(.6, (s.len - q) * BEAT), 1.6, 8), .42, 0, .3)   # the bellows give up
    s.render(out)
    # 8. The city pushes back. The theme's own notes, in the minor, with weight.
    s = Scene(S['18-still'], S['25-night'], -13, 0, 1.0, .3); m = [0] + marks(s) + [s.len]; A = {0: (45, (0, 3, 7)), 1: (41, (0, 4, 7)), 2: (38, (0, 3, 7)), 3: (45, (0, 3, 7)), 4: (41, (0, 4, 7)), 5: (46, (0, 4, 7)), 6: (40, (0, 4, 10))}
    mayor = s.q(S['21-mayor']); cup = s.q(S['22-cup']); quick = s.q(S['23-quick'])
    for i, (q0, q1) in enumerate(zip(m, m[1:])):
        r, c = A[min(i, 6)]; g = .75 + .25 * q0 / s.len; joke = q0 == mayor; n = q1 - q0
        hitg = .55 if joke else g; s.put('drum', q0, taiko(55), hitg, 0, .4, 0); s.kicks.append(q0); s.put('low', q0, boom(2.0 if n > 2 else 1.0, 36), .3 * hitg, 0, .1, 0); s.put('drum', q0, cymbal(2.0, i % 3), .26 * hitg, .2 * (-1) ** i, .3, 0)
        if i in (0, 4) or q0 >= quick: s.put('strg', q0, braam(r - 12 if r > 43 else r, 2.2 if q0 < quick else .7), .8 * g, 0, .3, 0)
        if joke:                                                                                                              # an idea, on tiptoe
            for j, x in enumerate((57, 64, 60, 64, 57, 65, 62, 63)): s.put('band', q0 + j * .5, pizz(x - 12 * (j % 2 == 0), j % 3), .6, -.3 + .6 * (j % 2), .3)
            for j in range(int(n * 2)): s.put('drum', q0 + j * .5 + .25, bell(88), .06, .5, .2)
            pads(s, q0, 1, K, .06, n, 52, 1400); continue
        f = 4 if q0 < cup else 6 if q0 < quick else 8                                                                        # the notes come faster
        for j in range(int(n * f)):
            p = j / f; acc = j % f == 0; x = r + 12 + (0, 7, 12, 7, 3 if c[1] == 3 else 4, 7, 12, 14)[j % 8]; s.put('strg', q0 + p, strings(x, .22 if f == 4 else .16, .008, .07, 1900 + 1700 * q0 / s.len), 1.0 * g * (1.35 if acc else .85), -.55 if j % 2 else .55, .16, .002)
            s.put('drum', q0 + p, shaker(j % 5, acc), .16 * g * (1.4 if acc else .8), .4, .05, .002)
        for x in c: s.put('strg', q0, strings(r + 12 + x, n * BEAT + .1, .15, .1, 1700 + 1500 * g, True), 1.5 * .24 * g, 0, .4); s.put('strg', q0, choir(r + 12 + x, n * BEAT + .1, .3, .1), .18 * g, 0, .5)
        for p, a in ((.75, .5), (1.5, .7), (2.5, .75), (2.75, .4), (3.25, .5), (3.5, .6), (4.5, .7), (5, .7), (5.25, .5), (5.5, .8), (5.75, .8)):
            if p < n: s.put('drum', q0 + p, taiko(64 if p % 1 else 58, int(p * 4) % 2), a * g * .5, -.35 if p % 1 else .3, .3, .003)
        s.put('low', q0, bass(r - 12 * (r > 43), n * BEAT), .4 * g, 0, 0, 0)
        if q0 >= cup and q0 < quick:
            for p, d in ((0, 81), (1.5, 84), (3, 83), (4, 88), (5, 89)):
                if p < n: s.put('strg', q0 + p, strings(d, 1.1 * BEAT, .05, .2, 3800), .5, 0, .4); s.put('strg', q0 + p, brass(d - 24, .9 * BEAT), .4, 0, .3)
    s.put('strg', quick - 4, riser((s.len - quick + 4) * BEAT, 57), .6, 0, .2, 0); s.shape = lambda q: .8 + .2 * np.clip(q / quick, 0, 1); s.render(out)
    # 9. Night. One note a long way off, and three that nobody answers.
    s = Scene(S['25-night'], S['26-again'], -37, 2.0, 2.4); s.put('strg', .6, strings(76, s.len * BEAT, 3.0, 3.0, 1000), .16, .3, .9); s.put('strg', 4, strings(69, (s.len - 4) * BEAT, 3.0, 2.5, 800), .10, -.3, .9)
    for t, d in ((word['m3b'] - .5, 3), (word['m3c'] - .55, 2), (word['m3c'] + 1.35, 1)): s.put('mel', (t - b(s.a)) / BEAT, kalimba(deg(K, d) - 0, 1), .30, 0, .9, .01)
    s.render(out)
    # 10. Again. A pulse, daylight, a climb, a breath.
    s = Scene(S['26-again'], S['27-open'], -17.5, 0, 1.0); L = s.len
    for i in range(int(L * 4)):
        u = i * .25 / L; k = 2 if u < .5 else 3; c = tones(k, K, 67); s.put('band', swing(i), guitar(K + 7, i % 3, .4, True), .16 + .22 * u, .45, .15)
        s.put('band', swing(i), kalimba(c[(0, 2, 1, 3)[i % 4]] + (12 if u > .75 else 0), i % 3, 1.4), .16 + .22 * u, -.4 if i % 2 else .3, .3)
        if u > .25: s.put('drum', swing(i), shaker(i % 5, i % 4 == 2), .10 + .2 * u, .4, .08)
        if u > .5: s.put('drum', i * .25, hand('tone', 52 + int(16 * (u - .5)), i % 3), .8 * (u - .35), -.3, .2); s.put('drum', i * .25, snare(i % 2), .9 * (u - .5) ** 1.5, 0, .3)
    for q in range(int(L)): s.put('drum', q, kick(q % 3), .35 + .5 * q / L, 0, .1, 0)
    for q, m in ((0, 41), (L / 2, 43)):
        for x in (m, m + 12, m + 19, m + 24, m + 28): s.put('strg', q, strings(x, L / 2 * BEAT + .2, .3, .2, 2400, True), .10 if q == 0 else .16, 0, .4)
        s.put('low', q, bass(m, L / 2 * BEAT), .3 if q == 0 else .5)
    s.put('strg', L * .75, choir(74, L / 4 * BEAT, .5, .1), .14, 0, .5); s.put('strg', 1, riser((L - 1) * BEAT - BREATH, 55), .7, 0, .15, 0)
    s.shape = lambda q: (.16 + .84 * np.clip(q / L, 0, 1) ** 1.5) * np.clip((L * BEAT - BREATH - q * BEAT) / .03, 0, 1); s.render(out)
    # 11. The road is open. Everything, at last.
    def everybody(s, q, k, key, n, g=1.0, wide=1.0, foot='half'):
        drums(s, q, g, n, seeds=1.25, foot=foot, skins=1.0, claps=0, cow=.8, fast=True); run(s, q, k, key, .80, n, True); interlock(s, q, k, key, .17, n); riff(s, q, k, key, .30, n); wood(s, q, k, key, .2, n)
        pads(s, q, k, key, .24 * wide, n, 52, 4000, .16 * wide, .06); lead(s, q, k, key, .55, n=n); lead(s, q, k, key, .42 * wide, 'strings', n=n); lead(s, q, k, key, .24 * wide, 'strings', 12, n); lead(s, q, k, key, .11, 'whistle', 12, n); lead(s, q, k, key, .32, 'brass', -12, n); lead(s, q, k, key, .10 * wide, 'choir', n=n)
        if n > 2: s.put('drum', q + 2, snare(k % 2), .8 * g, 0, .45, 0)
    s = Scene(S['27-open'], S['31-home'], -8.8, .9, 1.1, .45); s.put('low', 0, boom(4.0, 33), 1.0, 0, .1, 0); s.put('drum', 0, cymbal(4.5, 1), .6, 0, .4, 0); hit(s, 0, 0, K, 1.1, True)
    for k in range(4): everybody(s, 4 * k, k, K, 4); s.put('drum', 4 * k, taiko(56, k % 2), .7, 0, .3, 0); s.put('drum', 4 * k + 2.75, taiko(66), .4, .3, .3)
    for q in marks(s): hit(s, q, min(3, int(q // 4)), K, .75); s.put('low', q, boom(1.2, 41), .28, 0, .05, 0)
    q = 16; n = s.len - q; A7 = (57, 61, 64, 67)                                                                                 # three beats that lift it a tone
    drums(s, q, 1, n, seeds=1.2, foot='four', claps=1, cow=.8, fast=True); s.put('low', q, bass(33, n * BEAT), .8); fill(s, q + n - 2, 2, 1.0); s.put('strg', q, sweep(n * BEAT, 300, 6500), .6, 0, .2, 0)
    for m in A7 + (69, 73): s.put('strg', q, strings(m, n * BEAT + .15, .05, .12, 4000, True), .17, 0, .4); s.put('strg', q, choir(m, n * BEAT + .15, .1, .12), .10, 0, .5)
    for p, m in ((0, 73), (1, 76), (2, 79)):
        if p < n: s.put('mel', q + p, kalimba(m, p), .5, 0, .4); s.put('strg', q + p, strings(m, BEAT + .2, .05, .2, 4200), .3, 0, .4); s.put('strg', q + p, brass(m - 12, BEAT), .2, 0, .4); s.put('drum', q + p, taiko(60 + 4 * p), .55, 0, .3, 0)
    s.render(out)
    # 12. Everybody home: the same tune a tone higher, wide and singing, and then the name
    s = Scene(S['31-home'], S['PS'], -9.8, 0, 1.9, .3); end = s.q(S['32-name']); s.put('low', 0, boom(4.0, 35), .8, 0, .1, 0); s.put('drum', 0, cymbal(4.5, 2), .5, 0, .5, 0); s.put('drum', 0, taiko(56), .8, 0, .4, 0)
    for k in range(int(end // 4)):
        q = 4 * k; everybody(s, q, k, H, 4, .5 + .12 * k, 1.25, 'half'); s.put('drum', q, taiko(56, k % 2), .55, 0, .4, 0)
        for m, a, l in ((tones(k, H, 74)[1], 0, 2.2), (tones(k, H, 74)[2], 2, 2.2)): s.put('strg', q + a, strings(m, l * BEAT, .4, .5, 3400), .16, 0, .5)
    for q in marks(s):
        if q < end and abs(q - round(q)) < .02: s.put('low', q, boom(1.8, 37), .35, 0, .1, 0); s.put('drum', q, taiko(60), .45, 0, .4, 0)
    q = 4 * (end // 4); n = end - q                                                                                            # one beat more than the ear expects
    if n > 0:
        for i in range(int(n * 6)): s.put('drum', q + i / 6, taiko(60 + i, i % 2), .25 + .07 * i, -.4 + .15 * i, .3, 0)
        for m in (57, 62, 64, 69, 76): s.put('strg', q, strings(m, n * BEAT + .1, .05, .1, 3600, True), .2, 0, .4)
        for i, m in enumerate((69, 71, 73, 76)): s.put('mel', q + i * n / 4, kalimba(m + 12, i % 3), .4, 0, .5)
        s.put('low', q, bass(33, n * BEAT), .7)
    s.put('low', end, boom(4.8, 36.7), 1.2, 0, .15, 0); s.put('low', end, bass(38, 4.0), .6, 0, 0, 0); s.put('drum', end, cymbal(5.0), .65, 0, .5, 0); s.put('drum', end, snare(), .6, 0, .7, 0); hit(s, end, 0, H, .9, True)
    for f, p in ((55, -.35), (64, .35)): s.put('drum', end, taiko(f), .8, p, .5, 0)
    l = (s.len - end) * BEAT
    for m in (50, 57, 62, 66, 69, 74, 76, 78): s.put('strg', end, strings(m, l, .02, l * .7, 3400), .24, 0, .6); s.put('strg', end, choir(m, l, .05, l * .7), .11, 0, .6)
    for q, d in ((1, 4), (2, 5), (3, 7), (4.5, 10)): s.put('mel', end + q, kalimba(deg(H, d), 1, 3.2), .42, -.2 + .1 * q, .8)
    fall = lambda q: np.clip((s.len - q) / 5, 0, 1) ** 1.2
    s.shape = lambda q: np.where(q < end, .86 + .14 * np.clip(q / end, 0, 1), np.where(q > s.len - 5, fall(q), 1)); s.render(out)
    return out
def master(x):
    """The whole band through one desk: joined, a little warm, never over the top."""
    x = hp(x, 27); m = x.mean(0); d = (x[0] - x[1]) / 2; d = hp(d, 130, 1) * 1.12; x = np.stack([m + d, m - d])          # the bottom in the middle, the top wide
    x = glue(x); x = x - .16 * bp(x, 2300, 5200, 1) + .3 * hp(x, 8000, 1); x = np.tanh(x * 1.15) / 1.15; return limit(x, .89)
def gaps(x):
    """Silence that is truly silent, where the film asks for it."""
    for a, z in ((b(start['BLACK']), b(start['TITLE'])), (LAND - BREATH + .02, LAND), (b(start['PS']), END)): x[:, int(round(a * SR)):int(round(z * SR))] = 0
    return x
if __name__ == '__main__':
    where = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'sound'); os.makedirs(where, exist_ok=True)
    x = gaps(master(compose())); sf.write(f'{where}/music.wav', x.T, SR, subtype='PCM_24'); print('highest point', round(float(np.abs(x).max()), 3))
    for k in range(int(np.ceil(END / BAR))): q = x[:, int(b(k) * SR):int(b(k + 1) * SR)]; print(f'{k:3d} {10 * np.log10((q ** 2).mean() + 1e-9):6.1f}', end='\n' if k % 7 == 6 else ' |')
