"""Everything heard: the voices, the music lowered beneath them, and the city's own sounds, all made here. `python trailer/sound.py draft|final` writes work/sound/mix.wav.
The sounds are played like a second set of drums: something lands on every cut. The tools and drums come from music.py."""
import os, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
from music import SR, BEAT, BREATH, T, db, hz, lp, hp, bp, ends, saw, sweep, boom, taiko, kalimba, marimba, reverb, limit
from shots import SHOTS
here = os.path.dirname(os.path.abspath(__file__)); W = f'{here}/work'; mode = sys.argv[1] if len(sys.argv) > 1 else 'final'
N_ = int(END * SR); rng = np.random.default_rng(3)
at = {n: b(k) for n, k, _ in CUTS}; till = {n: (b(CUTS[i + 1][1]) if i + 1 < len(CUTS) else END) for i, (n, _, _) in enumerate(CUTS)}; into = {n: s for n, _, s in CUTS}
word = {n: t for _, n, t, _ in WORDS}
fx, dry, air = (np.zeros((2, N_)) for _ in range(3))      # the city, the sounds that never give way, and what is sent to the room
def put(to, when, x, gain=1.0, pan=0.0, wet=0.0):
    """A sound at a moment. wet is how much of the street answers back."""
    x = np.asarray(x); x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)]) * 1.41 if x.ndim == 1 else x * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]])
    i = int(round(when * SR)); j = max(0, -i); i = max(0, i); e = min(x.shape[1] - j, N_ - i)
    if e > 0:
        to[:, i:i + e] += x[:, j:j + e] * gain
        if wet: air[:, i:i + e] += x[:, j:j + e] * gain * wet
def bed(make, a, z, gain, up=.03, down=.03, wet=0.0, pan=0.0):
    """A steady sound from a to z, with a rise and a fall."""
    n = int((z - a) * SR); t = np.arange(n) / SR; x = make(n); x = np.stack([x, x]) if x.ndim == 1 else x; put(fx, a, x * np.minimum(1, t / up) * np.minimum(1, (n / SR - t) / down), gain, pan, wet)
def under(name, make, gain, up=.03, down=.03, **k): bed(make, at[name] - (up if up > .1 else 0), till[name] + (down if down > .1 else 0), gain, up, down, **k)
def slow(n, rate, r=rng):
    """Something that wanders between -1 and 1."""
    k = int(n / SR * rate) + 4; x = r.uniform(-1, 1, k); return np.interp(np.arange(n) / SR * rate, np.arange(k), x)
noise = lambda n: rng.normal(size=n)
two = lambda n: rng.normal(size=(2, n))
# ---------------------------------------------------------------- the city
def crickets(n):
    t = np.arange(n) / SR; o = np.zeros((2, n))
    for k in range(6):
        f = 3900 + 240 * k + 60 * rng.random(); r = 1.7 + .6 * rng.random(); p = (t * r + rng.random()) % 1
        s = np.sin(2 * np.pi * f * t) * np.sin(np.pi * np.clip(p / .32, 0, 1)) * (.5 + .5 * np.sin(2 * np.pi * (40 + 2 * k) * t)) ** 2 * (.3 + .4 * rng.random()) * (.7 + .3 * slow(n, .5)); a = rng.random() * np.pi / 2; o[0] += s * np.cos(a); o[1] += s * np.sin(a)
    return o * .5
def birds(n):
    o = np.zeros((2, n))
    for _ in range(max(1, int(n / SR * 1.9))):
        f = 2300 + 1900 * rng.random(); i = int(rng.random() * n); a = rng.random() * np.pi / 2; far = .3 + .7 * rng.random(); kind = rng.integers(3); gap = .1 + .07 * rng.random()
        for j in range(rng.integers(2, 7)):
            l = int(SR * (.04 + .07 * rng.random())); t = np.arange(l) / l; q = i + int(j * SR * gap)
            if q + l >= n: break
            bend = (1 + .18 * np.sin(np.pi * t * (1 + j % 2)), 1.25 - .4 * t, .9 + .25 * t ** 2)[kind]; s = np.sin(2 * np.pi * np.cumsum(f * bend) / SR) * np.sin(np.pi * t) ** 2 * .4 * far; o[0, q:q + l] += s * np.cos(a); o[1, q:q + l] += s * np.sin(a)
    return o
def engine(rate, rough=.3, load=0.0):
    """A small car with some years behind it. rate is firings a second; load climbs as it pulls away."""
    def f(n):
        t = np.arange(n) / SR; r = rate * (1 + load * np.minimum(1, t / 3)) * (1 + .02 * slow(n, 2) + .012 * slow(n, 9)); p = np.cumsum(r) / SR; beat = 1 + .25 * np.sin(np.pi * p + .4) + .15 * np.sin(np.pi * p / 2)
        s = lp(saw(r), 900) * beat; s = s * .5 + 1.1 * bp(s, 70, 130, 1) + .8 * bp(s, 210, 330, 1) + .3 * bp(s, 600, 900, 1); puff = bp(noise(n), 250, 1500, 1) * np.clip(1 - (p % 1) * 1.6, 0, 1) ** 2 * rough * beat
        o = np.tanh(s + puff); return np.stack([o, np.roll(o, 17) * .95 + lp(noise(n), 500) * .1]) * .5
    return f
def tyres(n):
    x = two(n); return (lp(x, 420, 1) * 1.3 + bp(x, 600, 1900, 1) * .30) * (1 + .12 * slow(n, 3))
def street(n):
    """A great many engines, none of them yours."""
    o = lp(two(n), 210, 1) * 1.6 + bp(two(n), 350, 1300, 1) * .16; t = np.arange(n) / SR
    for k in range(6): r = 21 + 17 * rng.random(); a = rng.random() * np.pi / 2; s = lp(saw(r * (1 + .03 * slow(n, 1.5))), 420) * (.7 + .3 * slow(n, .7)) * .22; o[0] += s * np.cos(a); o[1] += s * np.sin(a)
    return o * (1 + .15 * slow(n, .6))
def rain(n):
    x = two(n); s = hp(x, 1600, 1) * .16 + bp(x, 300, 1100, 1) * .24; d = np.zeros((2, n))
    for c in range(2): k = rng.integers(0, n, n // 420); np.add.at(d[c], k, rng.random(len(k)) ** 3 * 2.2)
    return lp(s + bp(d, 1400, 6500, 1) * 2.6, 9000) * (1 + .1 * slow(n, .5))
def roof(n):
    """Drops on the roof of the car."""
    d = np.zeros((2, n))
    for c in range(2): k = rng.integers(0, n, n // 2600); np.add.at(d[c], k, .3 + rng.random(len(k)) * 2)
    return bp(d, 260, 900, 1) * 9
def river(n): return sum(bp(two(n), f * .7, f * 1.4, 1) * (.6 + .4 * slow(n, 5 + k)) * g for k, (f, g) in enumerate(((180, 1.2), (420, .6), (900, .4), (1900, .2))))
def crowd(n):
    t = np.arange(n) / SR; x = two(n); o = sum(bp(x, f * .8, f * 1.25, 1) * g * (1 + .35 * slow(n, 1.2 + k)) for k, (f, g) in enumerate(((420, 1), (780, .9), (1250, .5), (2400, .18))))
    for k in range(14):                                       # those who sing, more or less together
        f = hz(rng.choice((57, 60, 64, 69))) * (1 + .006 * rng.normal()); s = saw(f * (1 + .012 * slow(n, 4)), rng.random()); s = bp(s, 550, 1200, 1) * (.5 + .5 * np.sin(2 * np.pi * t / (2 * BEAT) + .5 * rng.normal())); o[k % 2] += s * .16
    return o * (.35 + .65 * np.linspace(0, 1, n) ** 1.4) * .7
def wind(n): return bp(two(n), 200, 900, 1) * (1 + .5 * slow(n, .5)) * .5
def works(n):
    """A pump, a hammer, a beeper going backwards."""
    t = np.arange(n) / SR; o = np.stack([lp(saw(np.full(n, 13.0)), 300)] * 2) * .6
    for k in range(int(n / SR / (BEAT / 2))):
        if k % 4 != 3: i = int(k * BEAT / 2 * SR); x = hammer(k % 3); e = min(len(x), n - i); o[:, i:i + e] += x[:e] * np.array([[.5], [.9]])
    return o + np.stack([.09 * np.sin(2 * np.pi * 1046.5 * t) * ((t / BEAT) % 1 < .5)] * 2) * np.array([[.9], [.3]])
def hammer(k): t = T(.22); return (sum(np.sin(2 * np.pi * f * (1 + .01 * k) * t) * np.exp(-t / d) for f, d in ((523, .05), (1410, .035), (2630, .018))) * .3 + bp(noise(len(t)), 900, 4000) * np.exp(-t / .006) * .6)
# ---------------------------------------------------------------- single sounds
def horn(l, notes=(67.9, 72.1), body=1.0, bright=2700):
    """Two trumpets under a bonnet, a little out with each other. notes as in music."""
    t = T(l); o = np.zeros(len(t)); warm = 1 - .02 * np.exp(-t / .02)
    for m in notes: p = 2 * np.pi * np.cumsum(hz(m) * warm * (1 + .0015 * np.sin(2 * np.pi * 7 * t + m))) / SR; o += np.tanh(2.2 * np.sin(p) + .9 * np.sin(2 * p + .6))
    o = bp(o, 260, bright, 1) + .5 * bp(o, 900, 1700, 1); return ends(o, .007, .025) * .42 * body
def click():
    t = T(.06); return ends(np.sin(2 * np.pi * 1500 * t) * np.exp(-t / .004) * .7 + np.sin(2 * np.pi * 420 * t) * np.exp(-t / .009) * .5 + bp(noise(len(t)), 1200, 5500) * np.exp(-t / .0025) * .6, .0004, .01)
def pop(k): return marimba(int((60, 62, 64, 67, 69, 72, 74, 76)[min(k, 7)]) + 12, k % 3)
def thump(size=1.0):
    """Something heavy set down on open ground: weight, wood, dust."""
    t = T(1.1); w = two(len(t)); s = np.tanh(2 * np.sin(2 * np.pi * (44 / size ** .3 * t + 3 * (1 - np.exp(-t / .03))))) * np.exp(-t / (.17 * size)) + .5 * np.sin(2 * np.pi * 131 * t) * np.exp(-t / .05)
    return ends(s + lp(w, 900) * np.exp(-t / .045) * 1.2 + bp(w, 1200, 5000, 1) * (np.exp(-t / .004) * .5 + .07 * np.exp(-t / .25)), .0006, .3)
def whoosh(l=1.0, peak=.6, top=3800, turn=1):
    """Air going past. It is loudest at peak, a part of l."""
    n = int(SR * l); u = np.arange(n) / n; e = np.where(u < peak, (u / peak) ** 2.6, ((1 - u) / (1 - peak)) ** 2); x = two(n); h = np.clip(u / peak, 0, 1) * np.where(u > peak, 1 - .7 * (u - peak) / (1 - peak), 1)
    o = bp(x, 180, 700, 1) * (1 - h * .6) + bp(x, 700, top, 1) * h * .5; pan = np.clip((u - peak) * 2.2 * turn, -.8, .8); return o * e * np.stack([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.2
def suck(l): x = sweep(l, 300, 4500, 3.0, r=rng); return x * .8                                                       # pulls into a cut
def fall(l): x = sweep(l, 120, 2600, .8, True, rng); t = T(l); s = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (-1.6 * t / l)) / SR) * np.exp(-t / (l * .4)) * .5; return ends(x[:, :len(t)] * .5 + s, .004, l * .3)
def drive_by(l=2.0, turn=1, rate=62):
    """A car goes past, and its note drops as it does."""
    n = int(SR * l); t = np.linspace(-l / 2, l / 2, n); d = np.sqrt(1 + (t * 5) ** 2); v = -.045 * t * 5 / d; r = rate * (1 + v); s = lp(saw(r) + .4 * saw(r * 2.01), 1100) * .4; x = tyres(n) * .9 + s; pan = np.clip(turn * t * 5 / d, -.85, .85)
    return x / d ** 1.5 * np.stack([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.3 * np.minimum(1, (l / 2 - np.abs(t)) / .15)
def wiper(back=False): n = int(SR * .5); u = np.arange(n) / n; x = bp(noise(n), 700, 2100, 1) * np.sin(np.pi * u) ** .7 * .5; k = T(.12); x[-len(k):] += np.sin(2 * np.pi * 92 * k) * np.exp(-k / .02) * .5; p = u if back else 1 - u; return np.stack([x * np.cos(p * np.pi / 2), x * np.sin(p * np.pi / 2)])
def tapes(name):
    """When the button is pressed in a shot, from its log, or else from its orders in shots.py. Seconds into the shot."""
    p = f'{W}/{mode}/{name}.log'
    if os.path.exists(p):
        k = [int(l.split()[-1]) / (10 if mode == 'draft' else 60) for l in open(p) if l.startswith('tap at')]
        if k: return k
    return [t for t, c in orders(name) if c == 'tap']
def orders(name):
    t = 0.0; o = []
    for c in SHOTS.get(name, {}).get('film', []):
        k, _, v = c.partition(':')
        if k in ('aim', 'to', 'glide'): t += float(v.split(',')[-1]); o.append((t, 'there'))
        elif k in ('hold', 'fly', 'ride'): t += float(v.split(';')[0])
        elif k == 'tap': o.append((t, 'tap')); t += 2 / (10 if mode == 'draft' else 60)
    return o
WHO = os.environ.get('NARRATOR', 'N3')
if __name__ == '__main__':
    A, Z = at, till
    # The queue: engines going nowhere, and one horn with something to say
    for n in ('01-click', '02-bumper', '03-names'): bed(street, A[n], Z[n], {'01-click': .10, '02-bumper': .17, '03-names': .10}[n], .5 if n == '01-click' else .02, .04)
    under('01-click', birds, .06, .8); under('01-click', engine(24), .07, .6); under('02-bumper', engine(23, .5), .30); under('02-bumper', engine(27.5, .4), .13, pan=.6)
    put(fx, .9, horn(.16, (69, 73.2)), .05, -.6, .8); put(fx, 5.0, horn(.22, (65, 69.1)), .045, .7, .8)
    put(fx, A['02-bumper'] - .4, whoosh(.7, .57), .12); put(fx, A['02-bumper'], thump(.6), .28); put(fx, A['02-bumper'] + .16, horn(.42), .62, .12, .25); put(fx, A['02-bumper'] + 1.9, horn(.12, (62, 66.2)), .10, -.7, .7)
    put(fx, A['03-names'] - .25, whoosh(.5, .5), .10)
    names = [0.0]
    for t, _ in orders('03-names'):
        if t - names[-1] > .3: names.append(t)
    for i, t in enumerate(names):
        if A['03-names'] + t < Z['03-names']: put(fx, A['03-names'] + t, pop(i), .16, -.5 + .25 * i, .3)
    # Up, over everybody
    under('04-rise', street, .09, .02, .5); under('04-rise', wind, .22, .8, .4); put(fx, A['04-rise'] - .2, whoosh(1.6, .5), .26)
    # Before dawn, one car
    under('05-early', crickets, .11, .5, .4); under('05-early', engine(38, .25), .13, .25, .1); under('05-early', tyres, .06, .25, .1); under('05-early', birds, .035, .03, .3)
    # The engineer's table, then black
    under('06-engineer', wind, .16, .3); under('06-engineer', street, .06); put(fx, A['06-engineer'], thump(.5), .13, 0, .4); put(fx, A['BLACK'] - 1.1, suck(1.1), .30)
    # The title: the blow, then a car draws the road from left to right
    put(fx, A['TITLE'], boom(3.6, 31), .34); put(fx, A['TITLE'], thump(1.5), .32, 0, .7); put(fx, A['TITLE'] - .1, drive_by(1.7, 1, 74), .30); put(fx, A['TITLE'] + .95, taiko(66), .16, 0, .5); put(fx, A['TITLE'] + .2, fall(2.8), .13); put(fx, A['07-bridge'] - .8, suck(.8), .20)
    # The job. Clicks play a tune; what is built has weight.
    for n in ('07-bridge', '08-roundabout', '09-interchange', '10-roads', '11-junctions', '21-mayor', '26-again'): under(n, birds, .04); under(n, street, .035)
    for n in ('07-bridge', '08-roundabout', '09-interchange', '10-roads', '11-junctions', '01-click', '21-mayor', '26-again'):
        k = [t - into[n] for t in tapes(n) if A[n] + t - into[n] < Z[n] - .02]
        for i, t in enumerate(k):
            w = A[n] + t
            if n[:2] not in ('10', '11'): put(fx, w, click(), .34 if n != '26-again' else .22, .1)
            if n[:2] in ('10', '11'): put(fx, w, pop(i + (0 if n[:2] == '10' else 2)), .22, -.4 + .2 * i, .3); put(fx, w, taiko(74), .10); put(fx, w, thump(.45), .16, 0, .3)
            if n[:2] in ('07', '08', '09', '26') and i == len(k) - 1: big = {'07': 1.2, '08': 1.0, '09': 2.0, '26': 1.2}[n[:2]]; put(fx, w + .05, thump(big), .50 if n[:2] != '26' else .34, 0, .5); put(fx, w - .3, whoosh(.45, .75), .12); put(fx, w + .08, kalimba(84), .10, .2, .6)
            if n[:2] == '01': put(fx, w + .03, kalimba(79), .22, .15, .5)
    under('12-lanes', street, .09); under('12-lanes', tyres, .05); put(fx, A['12-lanes'] + .35, drive_by(1.2, -1, 58), .16); under('13-light', street, .07)
    for i in range(2): put(fx, A['13-light'] + i * BEAT, pop(3 + 2 * i), .16, .3, .3)
    under('14-turn', engine(47, .3, .5), .20); under('14-turn', tyres, .07); under('15-lost', wind, .20); put(fx, A['15-lost'] - .15, whoosh(1.3, .3, turn=-1), .16)
    for t in tapes('15-lost')[:1]: put(fx, A['15-lost'] + t, thump(.9), .22, 0, .5); put(fx, A['15-lost'] + t, pop(0), .18, 0, .5)
    # The record runs down, and every horn in the city joins in. It is very nearly a chord, and then very nearly the tune.
    j = A['16-jam']; under('16-jam', street, .24, .02, .3); put(fx, j - 1.2, fall(1.3), .10)
    for i, m in enumerate((48, 55, 60, 64, 67, 72, 74, 76)):
        off = rng.normal() * .22; put(fx, j + (0 if i < 4 else .03 + .09 * i), horn(.95 - .05 * i + .2 * rng.random(), (m + off, m + off + (4.1, 3.9, 7.05)[i % 3]) if m > 50 else (m + 12 + off, m + 19.1)), .15, -.8 + 1.6 * (i * 3 % 8) / 7, .35)
    for i, (p, m, l) in enumerate(((2, 64, .28), (2.5, 67, .13), (2.75, 69, .28), (3.25, 67, .13), (3.5, 64, .22))):
        if j + p * BEAT < Z['16-jam']: put(fx, j + p * BEAT, horn(l, (m + (.25, -.2, .3, -.25, -.5)[i], m + 12.1)), .30, (-.5, .3, .6, -.2, .1)[i], .4)
    put(fx, j, thump(1.0), .35)
    # In the queue with Mulenga
    under('17-inside', engine(22, .5), .13, .02, .05); under('17-inside', lambda n: lp(street(n), 500), .06); put(fx, A['17-inside'], thump(.4), .18); put(fx, A['17-inside'] + 1.35, horn(.10, (64, 68)), .035, .6, .9)
    for i in range(int((Z['17-inside'] - A['17-inside']) / BEAT)): put(fx, A['17-inside'] + i * BEAT, click(), .035, .5 if i % 2 else .4)                      # an indicator, on the beat
    # The city pushes back
    for n in ('18-still', '19-works', '20-river', '21-mayor', '22-cup', '23-quick', '24-quick'): put(fx, A[n] - .45, suck(.45), .13 if n != '21-mayor' else .06)
    under('18-still', birds, .04); under('18-still', street, .16); put(fx, A['18-still'] + 1.3, horn(.5, (62, 68.2)), .08, .5, .7)
    under('19-works', works, .15); under('19-works', street, .09); under('20-river', river, .20); under('20-river', rain, .17)
    put(fx, A['21-mayor'] + .02, pop(6), .10, 0, .5); put(fx, A['21-mayor'] + BEAT, thump(.7), .24, 0, .4); put(fx, A['21-mayor'] + BEAT, hammer(0), .06, .1, .5)                         # the stamp
    under('22-cup', crowd, .26, .03, .02); under('23-quick', street, .3); under('24-quick', street, .3)
    for n, m in (('23-quick', (60, 66.2)), ('24-quick', (63, 69.1))): put(fx, A[n], thump(1.1), .36); put(fx, A[n] + .02, horn(.5, m), .22, -.4 if n[1] == '3' else .4, .4)
    # Night. Rain on the roof, the wipers, the engine turning over.
    n = '25-night'; bed(rain, A[n], Z[n] + 1.2, .10, .02, 1.5); bed(roof, A[n], Z[n] + .2, .055, .3, .4); under(n, engine(21, .4), .09, .02, .5); put(fx, A[n], fall(3.0), .13, 0, .4); put(fx, A[n] + 1.0, horn(.7, (60, 63.9), 1, 1100), .035, -.7, 2.5)
    i = 0; t = A[n] + BEAT
    while t < Z[n] - .6: put(fx, t, wiper(i % 2), .11); t += BEAT * (1 if i % 2 == 0 else 3); i += 1
    # Again
    n = '26-again'; bed(birds, A[n], Z[n], .11, 1.0, .1); under(n, wind, .10, .5, .1); put(fx, A[n], thump(.5), .10, 0, .5)
    # The road is open
    n = '27-open'; put(fx, A[n], boom(3.2, 31), .28); put(fx, A[n], thump(1.6), .28, 0, .7); put(fx, A[n], whoosh(2.0, .06), .22); under(n, engine(46, .2, .3), .13); under(n, tyres, .10); under(n, wind, .16)
    for t, p in ((.75, -1), (3.2, 1), (5.0, -1)):
        if A[n] + t < Z[n]: put(fx, A[n] + t - .3, drive_by(1.6, p, 66), .20)
    under('28-flow', tyres, .10); under('28-flow', street, .06); put(fx, A['28-flow'] - .2, drive_by(1.2, 1, 70), .22); put(fx, A['28-flow'] + .8, drive_by(1.2, -1, 60), .18)
    under('29-circle', tyres, .09); under('29-circle', street, .06); put(fx, A['29-circle'] - .3, whoosh(1.4, .3, turn=-1), .20); under('30-bridge', wind, .16); under('30-bridge', river, .06); put(fx, A['30-bridge'] - .1, drive_by(1.4, 1, 55), .16)
    # Everybody home
    n = '31-home'; put(fx, A[n] - .9, suck(.9), .16); put(fx, A[n], whoosh(2.8, .15), .22); under(n, wind, .18, .03, 1.0); under(n, street, .07, .03, 1.5); bed(crickets, A[n] + 5, Z['32-name'], .05, 4, 1.5); put(fx, A['32-name'] - 1.0, suck(1.0), .14); put(fx, A['32-name'], boom(4.4, 33), .30); put(fx, A['32-name'], thump(1.5), .34, 0, .8); under('32-name', wind, .10, .02, 1.5)
    # A blow under every card, wherever it lands
    for k, _, w in CARDS: soft = b(k) > A['31-home']; put(fx, b(k), boom(1.5 if soft else 1.0, 38), .30 if soft else .24); put(fx, b(k) - .22, whoosh(.45, .49), .09); put(fx, b(k), click(), .05)
    # The postscript: a room at night
    p = A['PS']; bed(lambda n: lp(two(n), 320, 1) + hp(two(n), 2000, 1) * .02, p - 1.0, END, .006, 1.0, .06); bed(crickets, p - .5, END, .007, 1.0, .06)
    put(dry, HONK, horn(.11, (67, 71)), .46, .1, .25); put(dry, HONK + .19, horn(.24, (67, 71)), .46, .1, .25)
    # Dead stops: the black before the title, and the breath before the road opens. The room is silent with them.
    room = reverb(hp(air, 180), .6, 21) * 1.1; fx = hp(fx + room, 28); stop = np.ones(N_)
    for a, z in ((A['BLACK'], A['TITLE']), (A['27-open'] - BREATH + .03, A['27-open'])): i, j = int(a * SR), int(z * SR); k = int(.006 * SR); stop[i:j] = 0; stop[i - k:i] *= np.linspace(1, 0, k)
    fx *= stop
    # The voices, kept as they were spoken: rumble out, evened a little, and a small room for the narrator. The letters are close to the ear.
    voice = np.zeros((2, N_)); send = np.zeros((2, N_)); lengths = {}; LOUD = db(-16.5)
    for v, n, when, w in WORDS:
        f = f'{W}/sound/{WHO if v == N else M}/{n}.wav'
        if not os.path.exists(f): print(f'WARNING: no recording {n}.wav: "{w}"'); continue
        x, r = sf.read(f, always_2d=True); x = x.mean(1)
        if r != SR: g = np.gcd(int(r), SR); x = resample_poly(x, SR // g, int(r) // g)
        lengths[n] = len(x) / SR; x = hp(x, 70 if v == M else 80); x = ends(x, .004, .012)
        talk = lambda y: np.sqrt(np.mean(y[uniform_filter1d(y ** 2, int(.05 * SR)) > .06 * np.mean(y ** 2)] ** 2) + 1e-12)
        x *= LOUD / talk(x); e = 10 * np.log10(uniform_filter1d(x ** 2, int(.025 * SR)) + 1e-9); x *= db(uniform_filter1d(-np.maximum(0, e + 17) * .4, int(.03 * SR)))            # light compression
        s = bp(x, 5000, 10500, 1); q = np.sqrt(uniform_filter1d(s ** 2, int(.006 * SR))); over = np.minimum(1, LOUD * .55 / (q + 1e-6)); x = x - s * (1 - uniform_filter1d(over, int(.004 * SR))) * .8      # only the sharpest consonants
        if v == M: x = x + .12 * bp(x, 110, 240, 1)
        x *= LOUD / talk(x) * (1.3 if n == 'n4c' else 1); put(voice, when, np.stack([x, x]) * .5 ** .5 * 1.41); put(send, when, np.stack([x, x]), .10 if v == N else .035)
    voice += reverb(send, .22, 31, 1.3, .008)
    # The music gives way where the voice lives, and stays where it does not.
    f = f'{W}/sound/music.wav'
    if os.path.exists(f): m, r = sf.read(f, always_2d=True); m = m.T[:, :N_]; m = np.pad(m, ((0, 0), (0, N_ - m.shape[1])))
    else: print('WARNING: no music.wav; run music.py first'); m = np.zeros((2, N_))
    e = maximum_filter1d(np.abs(voice).max(0), int(.36 * SR)); duck = uniform_filter1d(uniform_filter1d(np.clip(e / .13, 0, 1), int(.16 * SR)), int(.12 * SR))
    loud = 10 * np.log10(uniform_filter1d((hp(m, 120, 1) ** 2).mean(0), int(.8 * SR)) + 1e-9); need = np.clip((loud + 31) / 13, 0, 1.15)                                   # quiet music need not move
    k = duck * need; mid = bp(m, 420, 3000, 1); m = (m - mid * .88 * k) * (1 - .5 * k)
    fx = (fx - bp(fx, 420, 3000, 1) * .75 * duck) * (1 - .25 * duck)
    rest = m * .92 + fx * .85 + dry; fade = np.clip((END - .02 - np.arange(N_) / SR) / .12, 0, 1); before = np.abs(rest + voice).max(); mix = limit(rest + voice, .93) * fade
    print(f'highest point {np.abs(mix).max():.2f} (before the limiter {before:.2f})'); sf.write(f'{W}/sound/mix-{WHO}.wav', mix.T, SR, subtype='FLOAT')
    if os.environ.get('STEMS'): sf.write(f'{W}/sound/fx.wav', (fx * .85 + dry).T, SR, subtype='FLOAT'); sf.write(f'{W}/sound/voice.wav', voice.T, SR, subtype='FLOAT')
    d = lambda x: 10 * np.log10((x ** 2).mean() + 1e-9); near = lambda x: bp(x, 300, 3500, 1); print('voice above the rest where words are heard (300 Hz to 3.5 kHz), while it speaks:')
    for v, n, when, w in WORDS:
        if n in lengths: i = int(when * SR); j = i + int(lengths[n] * SR); q = d(near(voice[:, i:j])) - d(near(rest[:, i:j])); print(f'  {when:6.2f} to {when + lengths[n]:6.2f} {q:5.1f} dB{"  LOW" if q < 7 else ""}  {w}')
