"""Everything written on the film: big words, letters, the title card, the name over the city, the small print and the postscript.
`cut.py` calls `clip` (whole pictures) and `over` (words on a picture). `python trailer/titles.py draft|final [seconds ...]` draws stills on grey, to look at."""
import functools, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
from shots import SHOTS
here = os.path.dirname(os.path.abspath(__file__))
AMBER, WHITE, DARK, INK = (242, 176, 61), (244, 245, 240), (9, 13, 20), (255, 238, 204)
S, W, H = 1, 1920, 1080          # `size` changes these; every length below is written for 1920x1080
UNFILMED = ('BLACK', 'TITLE', 'PS', 'END')
F = 1 / 60                       # one picture of the finished film
def size(w):
    global S, W, H
    S, W, H = w / 1920, w, w * 9 // 16
px = lambda v: int(round(v * S))
clamp = lambda v: min(1.0, max(0.0, v))
out3 = lambda v: 1 - (1 - clamp(v)) ** 3
inout = lambda v: clamp(v) ** 2 * (3 - 2 * clamp(v))
STARTS = [(n, b(bar)) for n, bar, _ in CUTS] + [('END', END)]
def shot_at(t):
    """The shot seen at t: name, start, end."""
    i = max(k for k, (_, a) in enumerate(STARTS[:-1]) if a <= t + 1e-6)
    return STARTS[i][0], STARTS[i][1], STARTS[i + 1][1]
start = dict(reversed(STARTS))
inter = functools.cache(lambda s, face='SemiBold': ImageFont.truetype(f'{here}/../crates/app/assets/fonts/Inter-{face}.otf', max(4, px(s))))
@functools.cache
def hand(s, weight):
    f = ImageFont.truetype(f'{here}/Caveat.ttf', max(4, px(s))); f.set_variation_by_axes([weight]); return f

# ---- Big words ----
@functools.cache
def letter(c, cap):
    """One capital as it is painted on a road: tall, narrow and heavy, like the game's own name. `cap` is its height."""
    f = ImageFont.truetype(f'{here}/../crates/app/assets/fonts/Inter-SemiBold.otf', max(8, int(cap * S * 2 / .727)))
    l, t, r, z = f.getbbox(c, anchor='ls'); k = max(1, int(cap * S * 2 * .068)); up = int(cap * S * 2)
    im = Image.new('L', (r - l + 2 * k + 8, int(up * 1.12))); ImageDraw.Draw(im).text((k + 4 - l, int(up * 1.06)), c, font=f, fill=255, anchor='ls')
    a = np.asarray(im); o = a.copy()
    for d in range(1, k + 1): o = np.maximum(o, np.maximum(np.pad(a, ((0, 0), (d, 0)))[:, :-d], np.pad(a, ((0, 0), (0, d)))[:, d:]))
    o = gaussian_filter(o.astype('f4'), cap * S * .022); im = Image.fromarray(np.clip((o - 127.5) * max(1, cap * S * .035) + 127.5, 0, 255).astype('u1'))      # corners a little round, as paint has
    im = im.crop((im.getbbox()[0], 0, im.getbbox()[2], im.height))
    return im.resize((max(1, int(im.width * .335)), im.height // 2), Image.LANCZOS)
def line(text, cap, gap=.115):
    """A line of capitals. Returns its mask; the capitals stand between 6/112 and 106/112 of its height."""
    parts = [None if c == ' ' else letter(c, cap) for c in text]; g = cap * S * gap; x = 0; at = []
    for k, p in enumerate(parts):
        if p is None: x += cap * S * (.18 + gap * .55); at.append(0); continue
        pair = text[k - 1:k + 1]
        if pair in ('AV', 'VA', 'AY', 'YA', 'LY', 'TY', 'AT', 'TA', 'LT'): x -= cap * S * .1
        at.append(int(x)); x += p.width + g
    im = Image.new('L', (max(1, int(x - g) + 1), int(cap * S * 2 * 1.12) // 2))
    for p, a in zip(parts, at):
        if p: im.paste(ImageChops.lighter(im.crop((a, 0, a + p.width, im.height)), p.crop((0, 0, p.width, im.height))), (a, 0))
    return im
def fit(text, wide, most):
    """The height at which a line is `wide`."""
    return min(most, 100 * wide * S / line(text, 100).width)
@functools.cache
def worn():
    """Paint that has been driven over a little."""
    r = np.random.default_rng(5); a = Image.fromarray(r.integers(0, 256, (H // 2, W), 'u1'), 'L').filter(ImageFilter.GaussianBlur(1.1 * S + .3)).resize((W, H), Image.BICUBIC)
    a = np.asarray(a).astype('f4'); a = (a - a.mean()) / a.std(); return Image.fromarray((255 * (1 - .5 * np.clip(a - 1.75, 0, 1))).astype('u1'))
class Layer:
    """Painted words with what makes them readable: a close shadow, and a wide, soft darkening of the picture that follows their form. Only the part of the picture around them is touched."""
    def __init__(s, paint, far=None, dark=.54):
        """`paint`: (mask, x, y, colour), in pixels of the film. `far`: a darkening made before, to be used again."""
        x0, y0 = min(p[1] for p in paint), min(p[2] for p in paint); x1, y1 = max(p[1] + p[0].width for p in paint), max(p[2] + p[0].height for p in paint)
        mx, my = int((x1 - x0) * .18) + px(50), int((y1 - y0) * .18) + px(50); s.x, s.y = x0 - mx, y0 - my; s.left, s.wide = mx, x1 - x0; size = (x1 - x0 + 2 * mx, y1 - y0 + 2 * my)
        s.im = Image.new('RGB', size); m = Image.new('L', size)
        for q, x, y, c in paint: at = (x - s.x, y - s.y); s.im.paste(c, at, q); m.paste(255, at, q)
        s.mask = ImageChops.multiply(m, worn().crop((0, 0) + size)); s.near = ImageChops.offset(m, 0, px(5)).filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: int(v * .72)); s.far = far
        if far is None:
            whole = Image.new('L', (W, H)); whole.paste(m, (s.x, s.y)); q = np.asarray(whole.resize((W // 8, H // 8), Image.BOX)).astype('f4'); q = gaussian_filter(q, 20 * S, mode='constant')
            q = np.minimum(1, q / max(1, q.max()) * 1.2) * 255 * dark; q = np.asarray(Image.fromarray(q).resize((W, H), Image.BICUBIC)); s.far = Image.fromarray(np.clip(q + np.random.default_rng(2).random(q.shape), 0, 255).astype('u1'))
    def at(s, zoom=1.0, wipe=None, rub=None):
        """Its colours, mask, shadow, darkening and the strength of that, at one instant. `wipe`: painted from the left up to this part of its width; `rub`: rubbed out up to this part."""
        col, m, sh = s.im, s.mask, s.near; w, h = m.size; amount = 1.0
        if wipe is not None or rub is not None:
            g = np.ones(w, 'f4'); xs = np.arange(w); n = 60 * S; a = s.left - n; wide = s.wide + 2 * n
            if wipe is not None: g *= np.clip((a + wide * wipe + n - xs) / n, 0, 1); amount *= clamp(wipe)
            if rub is not None: g *= np.clip((xs - a - wide * rub) / n, 0, 1); amount *= clamp(1 - rub)
            g = Image.fromarray(np.broadcast_to((g * 255).astype('u1'), (h, w)).copy()); m = ImageChops.multiply(m, g); sh = ImageChops.multiply(sh, g)
        if abs(zoom - 1) > 1e-4:
            c = (1 / zoom, 0, w / 2 - w / 2 / zoom, 0, 1 / zoom, h / 2 - h / 2 / zoom)
            col, m, sh = (q.transform((w, h), Image.AFFINE, c, r) for q, r in ((col, Image.NEAREST), (m, Image.BICUBIC), (sh, Image.BILINEAR)))
        return s, col, m, sh, amount
def lay(im, todo):
    """Puts layers on a picture: all shadows lie under all words."""
    k = functools.reduce(ImageChops.screen, [s.far if a >= 1 else s.far.point(lambda v: int(v * a)) for s, *_, a in todo]); im.paste(DARK, (0, 0), k)
    for s, _, m, sh, _ in todo: im.paste(DARK, (s.x, s.y, s.x + m.width, s.y + m.height), sh)
    for s, col, m, *_ in todo: im.paste(col, (s.x, s.y), m)
def frame_for(shot):
    """Where words may stand: middle and greatest width and height, clear of the interface or of the subject."""
    if SHOTS.get(shot, {}).get('ui'): return 838, 315, 1060, 410       # between the tools, the briefs and the drawer at the bottom
    return {'04-rise': (960, 540, 1240, 520), '27-open': (960, 290, 900, 440), '31-home': (960, 400, 1400, 300)}.get(shot, (960, 560, 1500, 330))
def dashes(x, y, wide, t=0):
    """The broken line in the middle of a road, `wide` long, moving with t."""
    q = Image.new('L', (int(wide), px(12))); d = ImageDraw.Draw(q); step = 74 * S; k = -(t * 60 * S % step)
    while k < wide: d.rectangle((k, 0, k + 44 * S, q.height), fill=255); k += step
    return q, int(x), int(y), AMBER
class Card:
    def __init__(s, bar, bars, text):
        s.a, s.z = b(bar), b(bar + bars); s.shot, _, cut = shot_at(s.a); s.z = min(s.z, cut); s.text = text; s.lines = text.split('|'); s.keep = s.kept = False; s.roll = None
        s.fast = s.z - s.a < 1.5
    @functools.cached_property
    def layers(s):
        """(what it is, layer). They land one after another."""
        cx, cy, wide, tall = frame_for(s.shot); L = s.lines; k_ = dict(dark=.26 if s.shot in ('27-open', '31-home') else .47)      # an open sky needs less
        if L[0].isdigit():                                      # a huge number, a small line and the broken line of a road
            small = tall * .15; big = tall - small - 72; n = line(L[0], big, .1); t = line(L[1], small, .2); w = max(n.width, t.width); x = cx * S - w / 2; y = (cy - tall / 2) * S
            s.digit = (n, big, cx * S, y)
            base = y + (big * 1.06 + 22) * S
            return [('big', Layer([(n, int(cx * S - n.width / 2), int(y), WHITE)], **k_)), ('small', Layer([(t, int(cx * S - t.width / 2), int(base), AMBER), dashes(cx * S - t.width / 2, base + (small * 1.12 + 14) * S, t.width)], **k_))]
        if len(L) == 2:                                         # two lines of one width
            h = [fit(q, wide, 300) for q in L]; k = min(1, (tall - 40) / sum(h)); h = [v * k for v in h]; m = [line(q, v) for q, v in zip(L, h)]; y = (cy - (sum(h) + 40) / 2) * S
            return [('big', Layer([(m[0], int(cx * S - m[0].width / 2), int(y), WHITE)], **k_)), ('small', Layer([(m[1], int(cx * S - m[1].width / 2), int(y + (h[0] + 40) * S), AMBER)], **k_))]
        # One line: the last word in amber. Lines that begin alike stand in the same place, so that only the last word changes.
        first, last = s.text.rsplit(' ', 1); alike = [c[2] for c in CARDS if '|' not in c[2] and c[2].rsplit(' ', 1)[0] == first]
        cap = min(fit(q, wide, tall) for q in alike); most = max(line(q, cap).width for q in alike); A, B = line(first, cap), line(last, cap)
        x, y = cx * S - most / 2, (cy - cap / 2) * S
        return [('big', Layer([(A, int(x), int(y), WHITE)], **k_)), ('small', Layer([(B, int(x + A.width + cap * S * .3), int(y), AMBER)], **k_))]
    def draw(s, im, t):
        u, left = t - s.a, s.z - t; todo = []
        if u < -1e-6 or left <= 1e-6: return
        for k, (what, L) in enumerate(s.layers):
            v = u - (0 if s.kept or s.fast else (2 if k else 0) * F * 2)
            if what == 'big' and s.kept: v = 9
            if v < -1e-6: continue
            # Down in five pictures: large and fast, a little too far, and settled. Painted from the left as it comes.
            q = clamp((v + F) / (5 * F)); zoom = 1 + .32 * (1 - q) ** 2.2 - .022 * math.sin(math.pi * clamp((v - 4 * F) / .14)); w = None if v > 5 * F else .3 + .75 * q
            zoom *= 1 + .022 * u / max(1, s.z - s.a) if not (s.kept or s.keep) else 1
            r = None
            if left < 6 * F and not (what == 'big' and s.keep): r = 1.05 * (1 - left / (6 * F)) ** 1.3
            todo.append(L.at(zoom, w, r) if s.roll is None or what == 'small' else s.rolling(t, zoom, w, r))
        if todo: lay(im, todo)
    def rolling(s, t, zoom, w, r):
        """A number that runs down like the counter of a car, and lands on the beat."""
        to, at = s.roll; v0 = int(s.lines[0]); q = clamp((t - (at - .95)) / .95); q = 1 - (1 - q ** 1.5) ** 1.7; v = v0 + (to - v0) * q
        if t >= at:
            d = t - at
            if d < 5 * F: k = clamp((d + F) / (5 * F)); zoom *= 1 + .2 * (1 - k) ** 2
            else: zoom *= 1 - .02 * math.sin(math.pi * clamp((d - 4 * F) / .14))
        key = round(v, 3)
        if getattr(s, 'last', (None,))[0] != key:
            _, cap, cx, y = s.digit; cell = max(letter(c, cap).width for c in '0234'); gap = int(cap * S * .1); h = int(cap * S * 1.16); im2 = Image.new('L', (2 * cell + gap, int(cap * S * 1.12)))
            one = v % 10; ten = math.floor(v / 10) + max(0, one - 9)
            for j, p in enumerate((ten, one)):
                for n in (math.floor(p), math.floor(p) + 1):
                    g = letter(str(n % 10), cap); im2.paste(255, (j * (cell + gap) + (cell - g.width) // 2, int((p - n) * h)), g)
            speed = abs(v - getattr(s, 'last', (v,))[0])
            if speed > .08: im2 = im2.resize((im2.width, max(2, int(im2.height / (1 + min(9, speed * 9)))))).resize(im2.size, Image.BILINEAR) if speed < 1.5 else im2
            rest = min(1, abs(v - round(v)) * 6)
            if rest > 0:                                        # the drums turn away at the top and at the bottom
                e = np.minimum(np.arange(im2.height), np.arange(im2.height)[::-1]) / (im2.height * .16); im2 = ImageChops.multiply(im2, Image.fromarray(np.broadcast_to(((1 - rest * (1 - np.clip(e, 0, 1)))[:, None] * 255).astype('u1'), im2.size[::-1]).copy()))
            c = tuple(int(a + (z - a) * clamp((v0 - v - 14) / 4)) for a, z in zip(WHITE, AMBER))
            s.last = (key, Layer([(im2, int(cx - im2.width / 2), int(y), c)], s.layers[0][1].far))
        return s.last[1].at(zoom, w, r)
CARD = []
def cards():
    for c in CARDS:
        k = Card(*c); p = CARD[-1] if CARD else None
        if p and p.lines[0].isdigit() and k.lines[0].isdigit() and p.lines[1:] == k.lines[1:] and shot_at(p.a) == shot_at(k.a): p.roll = (int(k.lines[0]), k.a); p.z = k.z; continue
        if p and '|' not in k.text + p.text and p.text.rsplit(' ', 1)[0] == k.text.rsplit(' ', 1)[0] and abs(p.z - k.a) < .05: p.keep = k.kept = True
        CARD.append(k)
cards()
HITS = sorted(b(c[0]) for c in CARDS)          # the moments at which big words land

# ---- Letters from Mulenga Zulu ----
@functools.cache
def spoken(name, words):
    """How long a recording speaks, without the silence at its end."""
    p = f'{here}/work/sound/{M}/{name}.wav'
    if not os.path.exists(p): return len(words.split()) / 2.5
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-f', 's16le', '-ac', '1', '-ar', '8000', '-'], capture_output=True).stdout
    a = np.abs(np.frombuffer(r, '<i2').astype('f4')); loud = np.nonzero(a > .02 * max(1, a.max()))[0]
    return (loud[-1] / 8000) if len(loud) else len(words.split()) / 2.5
class Letter:
    """Lines of handwriting that build up as they are spoken, and go with the picture."""
    def __init__(s, group):
        s.on = [g[2] for g in group]; s.post = shot_at(s.on[0])[0] == 'PS'; s.a = s.on[0]; _, _, cut = shot_at(s.on[-1])
        end = s.on[-1] + spoken(group[-1][1], group[-1][3]); s.ends = []; s.words = [g[3] for g in group]
        # It goes with the picture. Words still being spoken carry over the cut, if nobody else speaks there and no interface is in the way.
        while end > cut + .1 and not s.post:
            n, a, z = shot_at(cut)
            if n in UNFILMED or SHOTS[n].get('ui') or any(w[0] == N and a - .1 <= w[2] < z for w in WORDS): break
            cut = z
        s.z = cut + .2 if not s.post else END - .05
        for i, g in enumerate(group):
            stop = s.on[i] + max(.5, spoken(g[1], g[3]) * .97); nxt = s.on[i + 1] if i + 1 < len(group) else s.z - .4
            s.ends.append(max(s.on[i] + .45, min(stop, nxt)))
    @functools.cached_property
    def lines(s):
        """(mask, shadow, first instant, last instant) for each written line, long ones broken in two."""
        f = hand(104, 500) if s.post else hand(82, 600); wide = 1240; rows = []
        for w, a, z in zip(s.words, s.on, s.ends):
            if f.getlength(w) > wide * S:                       # break it near the middle
                p = w.split(); k = min(range(1, len(p)), key=lambda k: abs(f.getlength(' '.join(p[:k])) - f.getlength(' '.join(p[k:])))); q = [' '.join(p[:k]), ' '.join(p[k:])]
            else: q = [w]
            n = sum(map(len, q)); t = a
            for r in q: e = t + (z - a) * len(r) / n; rows.append((r, t, e)); t = e
        step = 135 if s.post else 84; most = max(f.getlength(r[0]) for r in rows); x = 560 * S if s.post else (W - most) / 2; y = 330 * S if s.post else (1006 - step * len(rows)) * S; o = []
        for k, (r, a, z) in enumerate(rows):
            L = Image.new('L', (W, H)); ImageDraw.Draw(L).text((x, y + step * S * k), r, font=f, fill=255); L = L.rotate(1.2 if s.post else .8, Image.BICUBIC); o.append((L, L.getbbox(), a, z))
        s.top = max(0, min(q[1][1] for q in o) - px(110)); return o
    def draw(s, im, t):
        if t < s.a or t >= s.z: return
        fade = clamp((s.z - t) / (.4 if s.post else .35)); key = tuple(round(clamp((t - a) / (z - a)), 4) for *_, a, z in s.lines)
        if getattr(s, 'last', (None,))[0] != key:
            m = Image.new('L', (W, H - s.top)); n = 80 * S; xs = np.arange(W)
            for (L, q, a, z), g in zip(s.lines, key):
                if g <= 0: continue
                L = L.crop((0, s.top, W, H))
                if g < 1: edge = q[0] + (q[2] - q[0] + n) * g; r = (np.clip((edge - xs) / n, 0, 1) * 255).astype('u1'); L = ImageChops.multiply(L, Image.fromarray(np.broadcast_to(r, m.size[::-1]).copy()))
                m = ImageChops.lighter(m, L)
            sh = None
            if not s.post:
                near = ImageChops.offset(m, px(2), px(3)).filter(ImageFilter.GaussianBlur(5 * S)).point(lambda v: min(255, int(v * 1.5)))
                far = m.resize((W // 8, m.height // 8), Image.BOX).filter(ImageFilter.GaussianBlur(7 * S)).point(lambda v: min(150, int(v * 2.6))).resize(m.size, Image.BICUBIC); sh = ImageChops.lighter(near, far).point(lambda v: int(v * .8))
            s.last = (key, m, sh)
        _, m, sh = s.last; at = (0, s.top, W, H)
        if fade < 1: m = m.point(lambda v: int(v * fade)); sh = sh and sh.point(lambda v: int(v * fade))
        if sh: im.paste((14, 10, 6), at, sh)
        im.paste((240, 232, 214) if s.post else INK, at, m)
def letters():
    groups = []
    for w in WORDS:
        if w[0] != M: continue
        # A line that starts with a new picture (or after it) starts a new page.
        g = groups[-1] if groups else None; same = g and g[-1][1][:2] == w[1][:2] and shot_at(g[-1][2]) == shot_at(w[2] + .02)
        g.append(w) if same else groups.append([w])
    return [Letter(g) for g in groups]
LETTERS = letters()

# ---- The title card, the name, the small print ----
logo = Image.open(f'{here}/../docs/brand/logo.png').convert('RGBA'); Z = 1.2
def part(*q):
    p = Image.new('RGBA', logo.size); p.paste(logo.crop(q), q[:2]); return p.resize((int(1140 * Z), int(560 * Z)), Image.LANCZOS)
BADGE, LONG, WAY, HEAD, ROUND = part(0, 90, 374, 470), part(380, 50, 1140, 182), part(380, 182, 730, 356), part(996, 182, 1140, 356), part(380, 360, 1140, 540)
OX, OY = (1920 - int(1140 * Z)) // 2 + 12, (1080 - int(560 * Z)) // 2
def faded(q, a):
    if a >= 1: return q
    q = q.copy(); q.putalpha(q.getchannel('A').point(lambda v: int(v * max(0, a)))); return q
def road(d, x0, x1, run=0):
    """The road of the arrow, from x0 to x1."""
    if x1 <= x0: return
    y = lambda v: OY + v * Z
    d.rectangle((x0, y(228), x1, y(300)), fill=WHITE); d.rectangle((x0, y(233), x1, y(295)), fill=(57, 65, 77)); k = OX + 754 * Z - run % (56 * Z)
    while k > x0 - 60: k -= 56 * Z
    while k < x1:
        a, z = max(x0, k), min(x1, k + 34 * Z)
        if z > a: d.rectangle((a, y(260), z, y(268)), fill=AMBER)
        k += 56 * Z
COMING = .2                      # the arrow enters this long before the bar, in the black, and stops on its first picture
def drop(im, q, t, axis):
    """A line of the name comes down on its place in four pictures."""
    if t < 0: return
    k = clamp((t + F) / (4 * F)); z = 1 + .45 * (1 - k) ** 2 - .02 * math.sin(math.pi * clamp((t - 3 * F) / .13)); a = .35 + .65 * k
    if abs(z - 1) > .0005:
        c = (OX + 760 * Z, OY + axis * Z); q2 = Image.new('RGBA', (1920, 1080)); q2.paste(q, (OX, OY)); q = q2.transform((1920, 1080), Image.AFFINE, (1 / z, 0, c[0] - c[0] / z, 0, 1 / z, c[1] - c[1] / z), Image.BICUBIC); im.paste(q, (0, 0), faded(q, a))
    else: im.paste(q, (OX, OY), q)
def title(t):
    """t counts from the bar on which the card lands, and may be a little below 0."""
    im = Image.new('RGB', (1920, 1080), DARK if t >= 0 else (0, 0, 0)); d = ImageDraw.Draw(im); stop = OX + 996 * Z; tail = OX + 742 * Z
    if t < -COMING: return im.resize((W, H))
    x = stop if t >= 0 else -200 + (stop + 200) * (1 + t / COMING) ** 1.25; gone = out3((t - F) / .3)
    if t >= 0:                                                # a warm light where it struck
        g = math.exp(-t * 2.2) * .5 + .12; im.paste((92, 70, 34), (0, 0), glow().point(lambda v: int(v * g)))
    road(d, -20 if gone <= 0 else -20 + (tail + 20) * gone, x + 2, t * 26)
    if t < 0:                                                 # it moves fast: a smear behind it
        for k in range(5, 0, -1): im.paste(HEAD, (int(x - 996 * Z - k * 22), OY), faded(HEAD, .16))
    im.paste(HEAD, (int(x - 996 * Z), OY), HEAD)
    if gone > 0:                                              # WAY is left where the road has been
        m = Image.new('L', WAY.size); ImageDraw.Draw(m).rectangle((0, 0, max(0, int(-20 + (tail + 20) * gone) - OX - 6), 9999), fill=255); q = WAY.copy(); q.putalpha(ImageChops.multiply(q.getchannel('A'), m)); im.paste(q, (OX, OY), q)
    a = out3((t - .08) / .42)
    if a > 0: q = faded(BADGE.rotate(200 * (1 - a), Image.BICUBIC, center=(190 * Z, 280 * Z)) if a < 1 else BADGE, min(1, a * 1.6)); im.paste(q, (OX, OY), q)
    drop(im, LONG, t - BAR / 16, 118); drop(im, ROUND, t - BAR / 8, 438)   # on the next two half beats
    # Shake, a slow push in, and a flash
    if t >= 0:
        z = 1 + .035 * t / (2 * BAR) + .05 * (1 - out3(t / .22)); dx = dy = 0
        for t0, p in ((0, 13), (BAR / 16, 5), (BAR / 8, 8)):
            if t >= t0: q = p * math.exp(-(t - t0) * 15); dx += q * math.sin((t - t0) * 95 + 1.4); dy += q * math.cos((t - t0) * 78)
        w, h = 1920 / z, 1080 / z; q = Image.new('RGB', (2020, 1180), DARK); q.paste(im, (50, 50)); im = q.resize((W, H), Image.BICUBIC, (50 + (1920 - w) / 2 + dx, 50 + (1080 - h) / 2 + dy, 50 + (1920 + w) / 2 + dx, 50 + (1080 + h) / 2 + dy))
        flash = .8 * math.exp(-t * 26)
        return Image.blend(im, Image.new('RGB', (W, H), (255, 226, 170)), flash) if flash > .01 else im
    return im.resize((W, H), Image.BILINEAR)
@functools.cache
def glow():
    y, x = np.mgrid[0:135, 0:240]; r = np.hypot((x - 165) / 120, (y - 66) / 62); r = np.exp(-r * r * 1.6) * 255 + np.random.default_rng(1).random(r.shape) - .5
    return Image.fromarray(np.clip(r, 0, 255).astype('u1')).resize((1920, 1080), Image.BICUBIC)
@functools.cache
def name():
    """The whole name with its shadow, for the night over the city."""
    im = Image.new('RGBA', (1920, 1080)); whole = logo.resize((int(1140 * Z), int(560 * Z)), Image.LANCZOS); a = Image.new('L', (1920, 1080)); a.paste(whole.getchannel('A'), (OX, OY - 30))
    f = ImageFont.truetype(f'{here}/../crates/app/assets/fonts/Inter-SemiBold.otf', 46); t = 'FOR WINDOWS 11'; x = (1920 - sum(f.getlength(c) + 13 for c in t) + 13) / 2; T = Image.new('L', (1920, 1080)); d = ImageDraw.Draw(T)
    for c in t: d.text((x, 872), c, font=f, fill=255); x += f.getlength(c) + 13
    a = ImageChops.lighter(a, T); im.putalpha(a.resize((480, 270)).filter(ImageFilter.GaussianBlur(9)).resize((1920, 1080)).point(lambda v: min(235, int(v * 1.5)))); im.alpha_composite(whole, (OX, OY - 30)); im.paste((236, 239, 242, 255), (0, 0), T)
    return im
def put_name(im, t):
    """Over the city it comes up slowly, and is there when it is spoken."""
    n, a, z = shot_at(t)
    if n != '32-name': return
    said = min([w[2] for w in WORDS if a <= w[2] < z] or [a + 1.2]); u = inout((t - max(a + .1, said - .8)) / .8)
    if u <= 0: return
    k = 1.0 + .02 * (t - a) / (z - a); q = name().transform((W, H), Image.AFFINE, (1 / k / S, 0, 960 - 960 / k, 0, 1 / k / S, 540 - 540 / k), Image.BICUBIC); im.paste(q, (0, 0), faded(q, u))
@functools.cache
def small():
    q = Image.new('L', (W, H)); ImageDraw.Draw(q).text((px(74), H - px(66)), LABEL[0], font=inter(30, 'Regular'), fill=255, anchor='lm'); return q, q.filter(ImageFilter.GaussianBlur(6 * S)).point(lambda v: min(255, int(v * 1.9)))
def label(im, t):
    """Low on the left. By then the edit has moved in on the panel, and the map and the tools are out of the picture."""
    a = min(clamp((t - LABEL[1]) / .4), clamp((LABEL[2] - t) / .4))
    if a <= 0: return
    q, sh = small(); im.paste((0, 0, 0), (0, 0), sh.point(lambda v: int(v * a * .85))); im.paste((236, 239, 242), (0, 0), q.point(lambda v: int(v * a)))

def clip(shot, t):
    """A whole picture of a shot that is not filmed; t is the time in the film."""
    if shot in ('TITLE', 'BLACK'): return title(t - start['TITLE'])
    return Image.new('RGB', (W, H))
def over(im, t):
    """Writes on a picture whatever is to be read at t."""
    for c in CARD: c.draw(im, t)
    for l in LETTERS: l.draw(im, t)
    label(im, t); put_name(im, t); return im
if __name__ == '__main__':
    mode = sys.argv[1]; size(960 if mode == 'draft' else 1920); out = f'{here}/work/{mode}'; os.makedirs(out, exist_ok=True)
    for t in [float(v) for v in sys.argv[2:]] or [c.a + .6 for c in CARD]:
        n = shot_at(t)[0]; over(clip(n, t) if n in ('TITLE', 'BLACK', 'PS') else Image.new('RGB', (W, H), (150, 158, 150)), t).save(f'{out}/type-{t:.2f}.png')
