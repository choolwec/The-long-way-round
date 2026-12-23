"""The title card, the name over the city and the postscript. `python trailer/titles.py draft|final [title name label post]`"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
here = os.path.dirname(os.path.abspath(__file__)); mode = sys.argv[1]; draft = mode == 'draft'; FPS = 15 if draft else 60; S = .5 if draft else 1
W, H = 1920, 1080; out = f'{here}/work/{mode}'; os.makedirs(out, exist_ok=True)
logo = Image.open(f'{here}/../docs/brand/logo.png').convert('RGBA'); Z = 1.2
def part(x0, y0, x1, y1):
    p = Image.new('RGBA', logo.size); p.paste(logo.crop((x0, y0, x1, y1)), (x0, y0)); return p.resize((int(1140 * Z), int(560 * Z)), Image.LANCZOS)
BADGE, LONG, WAY, HEAD, ROUND = part(0, 90, 374, 470), part(380, 50, 1140, 182), part(380, 182, 730, 356), part(996, 182, 1140, 356), part(380, 360, 1140, 540)
OX, OY = (W - int(1140 * Z)) // 2 + 12, (H - int(560 * Z)) // 2
ease = lambda t: 1 - (1 - min(1, max(0, t))) ** 3
def faded(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * max(0, a)))); return im
def road(d, x0, x1):
    """The road of the arrow, from x0 to x1."""
    if x1 <= x0: return
    y = lambda v: OY + v * Z
    d.rectangle((x0, y(228), x1, y(300)), fill=(244, 245, 240)); d.rectangle((x0, y(233), x1, y(295)), fill=(57, 65, 77))
    k = OX + 754 * Z
    while k > x0 - 60: k -= 56 * Z
    while k < x1:
        a, z = max(x0, k), min(x1, k + 34 * Z)
        if z > a: d.rectangle((a, y(260), z, y(268)), fill=(242, 176, 61))
        k += 56 * Z
def pipe(name, secs, alpha=False):
    c = ['-c:v', 'qtrle'] if alpha else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709']
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba' if alpha else 'rgb24', '-s', f'{int(W*S)}x{int(H*S)}', '-r', str(FPS), '-i', '-'] + c + [f'{out}/{name}.' + ('mov' if alpha else 'mp4')], stdin=subprocess.PIPE)
    return p, int(secs * FPS)
def send(p, im): p.stdin.write((im.resize((int(W * S), int(H * S)), Image.BILINEAR) if draft else im).tobytes())
def title():
    p, n = pipe('TITLE', 2 * BAR + .1); done = None
    for i in range(n):
        t = i / FPS
        if done and t > 2.1 and t < 4.95: send(p, done); continue
        im = Image.new('RGB', (W, H), (9, 13, 20)); d = ImageDraw.Draw(im)
        tip = ease(t / .85); x = -160 + (OX + 996 * Z + 160) * tip          # the arrow comes in from the left with its road
        tail = OX + 742 * Z; gone = ease((t - .75) / .8)
        road(d, -10 if gone <= 0 else -10 + (tail + 10) * gone, x + 2)
        im.paste(HEAD, (int(x - 996 * Z), OY), HEAD)
        # Each word shows where the road has been
        if gone > 0:
            edge = int(-10 + (tail + 10) * gone); m = Image.new('L', WAY.size, 0); ImageDraw.Draw(m).rectangle((0, 0, max(0, edge - OX - 6), 9999), fill=255)
            w = WAY.copy(); w.putalpha(ImageChops.multiply(w.getchannel('A'), m)); im.paste(w, (OX, OY), w)
        for q, t0, dy in ((LONG, 1.0, -26), (ROUND, 1.15, 26)):
            a = ease((t - t0) / .7)
            if a > 0: q = faded(q, a); im.paste(q, (OX, OY + int(dy * (1 - a))), q)
        a = ease((t - .9) / .9)
        if a > 0:
            c = (int(190 * Z), int(280 * Z)); q = faded(BADGE.rotate(170 * (1 - a), Image.BICUBIC, center=c) if a < 1 else BADGE, a); im.paste(q, (OX, OY), q)
        if t > 4.95: im = Image.blend(im, Image.new('RGB', (W, H)), min(1, (t - 4.95) / .22))
        elif t > 2.0: done = im
        send(p, im)
    p.stdin.close(); p.wait()
def name():
    # One still picture; the edit fades it in.
    im = Image.new('RGBA', (W, H)); whole = logo.resize((int(1140 * Z), int(560 * Z)), Image.LANCZOS)
    a = Image.new('L', (W, H)); a.paste(whole.getchannel('A'), (OX, OY - 30)); s = a.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(9)).resize((W, H)).point(lambda v: int(v * .75))
    im.putalpha(s); im.alpha_composite(whole, (OX, OY - 30))
    f = ImageFont.truetype(f'{here}/../crates/app/assets/fonts/Inter-SemiBold.otf', 30); t = 'FOR WINDOWS 11'; wide = sum(f.getlength(c) + 9 for c in t) - 9; x = (W - wide) / 2; d = ImageDraw.Draw(im)
    for c in t: d.text((x, 880), c, font=f, fill=(226, 231, 237, 255)); x += f.getlength(c) + 9
    im.save(f'{out}/NAME.png')
def label():
    im = Image.new('RGBA', (W, H)); f = ImageFont.truetype(f'{here}/../crates/app/assets/fonts/Inter-Regular.otf', 28); at = (W / 2, H - 64)
    ImageDraw.Draw(im).text(at, LABEL[0], font=f, fill=(0, 0, 0, 230), anchor='mm'); im = im.filter(ImageFilter.GaussianBlur(5))
    ImageDraw.Draw(im).text(at, LABEL[0], font=f, fill=(236, 239, 242, 255), anchor='mm'); im.save(f'{out}/LABEL.png')
def post():
    p, n = pipe('PS', END - b(43)); f = ImageFont.truetype(f'{here}/Caveat.ttf', 104); f.set_variation_by_axes([500])
    lines = [(w, at - b(43), k) for k, (_, m, at, w) in enumerate(x for x in WORDS if x[1].startswith('r4'))]
    how = [1.75, 1.4, 1.5]; layers = []
    for w, at, k in lines:
        L = Image.new('L', (W, H)); ImageDraw.Draw(L).text((560, 330 + 135 * k), w, font=f, fill=255); layers.append((L.rotate(1.2, Image.BICUBIC), L.getbbox(), at))
    ramp = Image.linear_gradient('L').rotate(90).resize((70, H)); ink = Image.new('RGB', (W, H), (240, 232, 214)); last = None
    for i in range(n):
        t = i / FPS; key = tuple(round(min(1, max(0, (t - at) / how[k])), 4) for k, (_, _, at) in enumerate(layers)) + (max(0, round((t - (END - b(43) - .45)) / .4, 3)),)
        if last and last[0] == key: send(p, last[1]); continue
        im = Image.new('RGB', (W, H), (0, 0, 0))
        for (L, box, at), g in zip(layers, key):
            if g <= 0: continue
            x = int(box[0] - 20 + (box[2] - box[0] + 100) * g); m = Image.new('L', (W, H)); m.paste(255, (0, 0, max(0, x - 70), H)); m.paste(ImageChops.invert(ramp) if ramp.getpixel((0, 5)) < 128 else ramp, (x - 70, 0))
            im.paste(ink, (0, 0), ImageChops.multiply(L, m))
        if key[-1] > 0: im = Image.blend(im, Image.new('RGB', (W, H)), min(1, key[-1]))
        last = (key, im); send(p, im)
    p.stdin.close(); p.wait()
only = sys.argv[2:]
for n, f in dict(title=title, name=name, label=label, post=post).items():
    if not only or n in only: f()
