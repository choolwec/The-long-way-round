"""Puts the film together. `python trailer/cut.py draft|final [output] [from-to]`, the last in seconds, to see only a part.
Each shot is made on its own, a picture at a time (so that moves are smooth to a fraction of a pixel), and all are then joined and encoded once.
Clips are read from trailer/work/<mode>, or from the folder in CLIPS. A missing clip becomes black with its name on it. JOBS: how many shots at a time."""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
from shots import SHOTS
import titles
here = os.path.dirname(os.path.abspath(__file__)); mode = sys.argv[1] if len(sys.argv) > 1 else 'draft'; draft = mode == 'draft'; WORK = f'{here}/work/{mode}'; CLIPS = os.environ.get('CLIPS', WORK)
FPS = 15 if draft else 60; w, h = (960, 540) if draft else (1920, 1080); titles.size(w); clamp, inout = titles.clamp, titles.inout
UI = {n for n, s in SHOTS.items() if s.get('ui')}

# ---- Colour ----
# Cool and low towards the night in the middle of the film; from the open road on, warm.
GOLD = 'colorbalance=rs=.02:bs=-.03:rm=.05:gm=.012:bm=-.05:rh=.05:gh=.015:bh=-.05,eq=saturation=1.08:contrast=1.03:gamma=1.05'
SUN = GOLD.replace('gamma=1.05', 'gamma=1.18').replace('saturation=1.08', 'saturation=1.02')
LOOK = {
 '02-bumper': 'eq=contrast=1.05:saturation=1.05', '04-rise': 'eq=contrast=1.05:saturation=1.08', '05-early': 'colorbalance=rs=-.02:bs=.03:bm=.02,eq=gamma=1.1:saturation=1.05', '06-engineer': 'eq=contrast=1.05:saturation=1.06',
 '13-light': 'eq=contrast=1.05:saturation=1.05', '14-turn': 'eq=gamma=1.12:contrast=1.05:saturation=1.05', '16-jam': 'eq=contrast=1.08:saturation=1.05', '17-inside': 'colorbalance=rm=-.015:bm=.02,eq=saturation=.95:contrast=1.03',
 '18-still': 'colorbalance=rm=-.02:bm=.02,eq=contrast=1.06', '19-works': 'colorbalance=rm=-.015:bm=.015,eq=contrast=1.08:saturation=.96', '20-river': 'colorbalance=rm=-.03:bm=.02,eq=contrast=1.1:saturation=.92',
 '22-cup': 'eq=gamma=1.08:contrast=1.03:saturation=1.05', '23-quick': 'colorbalance=rm=.04:rh=.03,eq=gamma=1.1:contrast=1.1:saturation=1.12', '24-quick': 'eq=gamma=1.1:contrast=1.1',
 '25-night': 'colorbalance=rs=-.03:gs=0:bs=.045:rm=-.035:bm=.035:rh=.01,eq=gamma=1.22:contrast=1.04:saturation=.9',
 '26-again': 'colorbalance=rm=.015:bm=-.01', '27-open': GOLD, '28-flow': SUN, '29-circle': SUN, '30-bridge': GOLD, **dict.fromkeys(('31-home', '32-name'), 'eq=saturation=1.06:contrast=1.04')}   # 31 and 32 are one take, so they look the same
GLOW = {'05-early': .3, '22-cup': .34, '23-quick': .4, '24-quick': .34, '25-night': .4, '27-open': .16, '31-home': .28, '32-name': .28}

# ---- Movement ----
FAST = {n: 1.7 for n in ('12-lanes', '13-light', '14-turn', '16-jam', '18-still', '19-works', '20-river', '28-flow', '29-circle', '30-bridge')}   # how much faster these shots begin; they settle in .4 s
KICK = {'07-bridge': .03, '08-roundabout': .03, '09-interchange': .03, '10-roads': .03, '11-junctions': .03, '12-lanes': .07, '13-light': .07, '14-turn': .07, '18-still': .05, '19-works': .05, '21-mayor': .03, '22-cup': .05, '23-quick': .12, '24-quick': .12, '27-open': .05, '28-flow': .04, '29-circle': .04}
FLASH = {'23-quick': ((255, 70, 40), .5, .1), '24-quick': ((255, 90, 50), .5, .1), '27-open': ((255, 214, 150), .5, .3), '16-jam': ((255, 240, 220), .3, .08)}     # colour, strength, seconds
WHIP = {('19-works', '20-river')}; DIVE = {('15-lost', '16-jam')}     # a swing to the side, and a fall into the picture
IN = {'01-click': .3, '26-again': .5}; OUT = {'32-name': .7}          # from black, to black
# The pointer picks a car 1.05 s into 01-click, and the person's panel opens at the right.
OPEN, TOP, ROW = 1.3, (.474, .092, .526), (.683, .56, .31)            # when; then left, top and width of the picture seen, as parts of the whole
at = {q[1]: q[2] for q in WORDS}
def punch(t, row):
    """What is seen of 01-click at t: left, top, width."""
    def go(a, z, u):
        u = inout(u); wide = a[2] * (z[2] / a[2]) ** u; k = (a[2] - wide) / (a[2] - z[2]); return a[0] + (z[0] - a[0]) * k, a[1] + (z[1] - a[1]) * k, wide
    c = at['n1c']; q = go((0, 0, 1), TOP, (t - OPEN) / 1.1)
    if t > c - .75: q = go(TOP, row, (t - c + .75) / .95)
    d = .012 * clamp((t - OPEN) / 1.1) * max(0, t - OPEN) / 4 if t < c - .75 else .012 * (c - .75 - OPEN) / 4 + .01 * (t - c + .75) / 3      # never quite still
    return q[0] + q[2] * d / 2, q[1] + q[2] * d / 2, q[2] * (1 - d)
def find_row(im):
    """Finds the row under 'Character' in the panel, by its amber heading, in case the panel is laid out anew."""
    a = np.asarray(im).astype(int); H, W = a.shape[:2]; q = a[int(H * .1):int(H * .9), int(W * .69):int(W * .8)]; r, g, l = q[..., 0], q[..., 1], q[..., 2]
    rows = np.nonzero(((r > 200) & (abs(g - r * .73) < 28) & (l < 115)).sum(1) > W * .002)[0]; heads = []
    for y in rows:
        if heads and y - heads[-1][1] <= H * .008: heads[-1][1] = y
        else: heads.append([y, y])
    heads = [q for q in heads if .006 < (q[1] - q[0]) / H < .03]
    if len(heads) != 2: return ROW
    y = .1 + heads[1][0] / H + .044; return ROW[0], min(1 - ROW[2], max(0, y - ROW[2] * .5)), ROW[2]

def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.split(',')
    return int(r[0]), int(r[1])
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
def source(n, skip):
    """The filmed pictures of a shot, graded, one after another. The last one stays."""
    p = f'{CLIPS}/{n}.mp4'; sw, sh = probe(p)
    if n != '01-click' or draft: sw, sh = w, h                 # the click is cropped, so it keeps every pixel it has
    crop = 'crop=iw*.92:ih*.92:iw*.04:0,' if n == '25-night' else ''      # a roof rack passes through the bottom corner
    f = f'fps={FPS},{crop}scale={sw}:{sh}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709'
    if n in LOOK: f += ',' + LOOK[n].replace('eq=', 'format=yuv420p,eq=')
    f += ',scale=out_color_matrix=bt709,format=yuv420p'
    if n in GLOW: f += f",split[a][g];[g]scale={w//4}:{h//4},lutyuv=y='clip((val-105)*1.7+16,16,235)',gblur=sigma={w/210:.1f},scale={sw}:{sh}[h];[a][h]blend=c0_mode=screen:c0_opacity={GLOW[n]}:c1_mode=normal:c1_opacity=1:c2_mode=normal:c2_opacity=1"
    if n not in UI: f += ',vignette=angle=PI/13'
    c = ['ffmpeg', '-loglevel', 'error', '-ss', str(skip), '-i', p, '-an', '-vf', f + ',scale=in_color_matrix=bt709,format=rgb24', '-f', 'rawvideo', '-']
    q = subprocess.Popen(c, stdout=subprocess.PIPE); last = None; size = sw * sh * 3; k = 0
    try:
        while True:
            d = q.stdout.read(size) if q else b''
            if len(d) < size:
                if last is None: raise RuntimeError(f'{n}: no pictures in {p}')
                if q: q.wait(); q = None; print(f'WARNING: {n} is only {k/FPS:.2f} s long; its last picture stays', flush=True)
            else: last = Image.frombuffer('RGB', (sw, sh), d); k += 1
            yield last
    finally:
        if q: q.kill(); q.stdout.close(); q.wait()
def missing(n):
    print(f'WARNING: no clip {CLIPS}/{n}.mp4; black instead', flush=True); im = Image.new('RGB', (w, h)); ImageDraw.Draw(im).text((w / 2, h / 2), n, font=titles.inter(60), fill=(120, 126, 134), anchor='mm')
    while True: yield im
def smear(im, n, axis):
    """Blurred along one direction, as in a fast swing."""
    n = max(1, int(n)); s = (max(8, w // n), h) if axis == 0 else (w, max(8, h // n)); return im.resize(s, Image.BOX).resize((w, h), Image.BILINEAR)
def zoomed(im, z):
    if z < 1.0002: return im
    W, H = im.size; a, b_ = W / z, H / z; return im.resize((w, h), Image.BICUBIC, ((W - a) / 2, (H - b_) / 2, (W + a) / 2, (H + b_) / 2))
frame = lambda t: round(t * FPS)
def shot(i, a, z, out):
    """Makes the pictures a to z (counted in the whole film) of cut i."""
    n, bar, skip = CUTS[i]; first = frame(b(bar)); end = frame(b(CUTS[i + 1][1]) if i + 1 < len(CUTS) else END); prev = CUTS[i - 1][0] if i else None; nxt = CUTS[i + 1][0] if i + 1 < len(CUTS) else None
    made = n in ('BLACK', 'TITLE', 'PS'); src = None if made else source(n, skip) if os.path.exists(f'{CLIPS}/{n}.mp4') else missing(n)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '8', '-threads', '2'] + TAGS + [out], stdin=subprocess.PIPE)
    seen = -1; im = None; row = None; D = 6 if not draft else 2; quick = FAST.get(n, 0)
    for f in range(first, z):
        t = f / FPS; u = (f - first) / FPS
        if not made:
            extra = quick * .4 / 3 * (1 - (1 - clamp(u / .4)) ** 3) if quick else 0; want = int(round((u + extra) * FPS)); got = []
            while seen < want: im = next(src); seen += 1; got.append(im)
        if f < a: continue
        if made: pic = titles.clip(n, t)
        else:
            pic = im
            if len(got) > 1 and seen: pic = got[0] if len(got) < 2 else Image.blend(got[-2], got[-1], .5)      # two source pictures in one: a natural blur
            if n == '01-click':
                if row is None and u > at['n1c'] - 2 and im.width > 1000 and os.path.exists(f'{CLIPS}/{n}.mp4'): row = find_row(im)
                x, y, s = punch(u, row or ROW); W, H = pic.size
                pic = pic.resize((w, h), Image.LANCZOS, (max(0, x) * W, max(0, y) * H, min(1, x + s) * W, min(1, y + s) * H)) if s < 1 or W != w else pic
            z_ = 1 + KICK.get(n, 0) * (1 - clamp(u / .32)) ** 3
            for hit in titles.HITS:
                if 0 <= t - hit < .3 and u > .3: z_ += .022 * (1 - (t - hit) / .3) ** 3
            left = end - f; q = u * 60
            if (n, nxt) in DIVE and left <= 2 * D: k = 1 - left / (2 * D); z_ *= 1 + 1.6 * k ** 2.5
            if (prev, n) in DIVE and f - first < D: z_ *= 1 + .35 * (1 - (f - first) / D) ** 2
            pic = zoomed(pic, z_)
            if (n, nxt) in DIVE and left <= D: pic = Image.blend(pic, zoomed(pic, 1.12), .4)
            k = None
            if (n, nxt) in WHIP and left <= D: k = (1 - (left - 1) / D) ** 2; sign = 1
            if (prev, n) in WHIP and f - first < D + D // 2: k = (1 - (f - first) / (D + D // 2)) ** 2; sign = -1
            if k: pic = smear(ImageChops.offset(ImageChops.offset(pic, -int(sign * k * w * .5), 0), 0, 0) if k < 1 else pic, 1 + 26 * k, 0)
            if n in FLASH:
                c, p, d = FLASH[n]; k = p * (1 - clamp(u / d)) ** 2
                if k > .01: pic = Image.blend(pic, ImageChops.screen(pic, Image.new('RGB', (w, h), c)), k)
            k = clamp((f - first + 1) / FPS / IN[n]) if n in IN else 1
            if n in OUT: k *= clamp((left - 1) / FPS / OUT[n])
            if k < 1: pic = Image.blend(Image.new('RGB', (w, h)), pic, k ** 1.4)
        pic = pic.copy() if pic is im or pic is None else pic
        pic = titles.over(pic, t)
        if n in OUT and k < 1: pic = Image.blend(Image.new('RGB', (w, h)), pic, k)
        enc.stdin.write(pic.tobytes())
    enc.stdin.close(); enc.wait()
    if src: src.close()
    if enc.returncode: raise RuntimeError(f'{n}: could not be written')
    return out
def main():
    out = f'{WORK}/trailer.mp4'; part = (0, END)
    for v in sys.argv[2:]:
        q = v.split('-')
        if len(q) == 2 and all(c.replace('.', '', 1).isdigit() for c in q): part = float(q[0]), min(END, float(q[1]))
        else: out = v
    same = os.environ.get('PICTURE')                          # a finished film whose picture is kept: only the sound is new
    os.makedirs(WORK, exist_ok=True); A, Z = map(frame, part); jobs = []; tmp = tempfile.mkdtemp(prefix='cut-', dir=WORK)
    try:
        with ProcessPoolExecutor(int(os.environ.get('JOBS', 3))) as pool:
            for i, (n, bar, _) in enumerate(CUTS):
                a = max(A, frame(b(bar))); z = min(Z, frame(b(CUTS[i + 1][1]) if i + 1 < len(CUTS) else END))
                if z > a and not same: jobs.append(pool.submit(shot, i, a, z, f'{tmp}/{i:02}.mp4'))
            files = [j.result() for j in jobs]
        open(f'{tmp}/list', 'w').write(''.join(f"file '{f}'\n" for f in files)); mix = f"{here}/work/sound/mix-{os.environ.get('NARRATOR', 'N3')}.wav"; c = ['ffmpeg', '-y', '-loglevel', 'error', '-r', str(FPS), '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list'] if not same else ['ffmpeg', '-y', '-loglevel', 'error', '-i', same]
        if os.path.exists(mix):
            # Measure the loudness, then set it to -14 LUFS, as film sites expect.
            r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mix, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
            loud = float(r[r.rindex('I:') + 2:].split()[0]); gain = -14 - loud; print(f'loudness {loud} LUFS, raised by {gain:.1f} dB')
            c += ['-ss', str(part[0]), '-i', mix, '-map', '0:v', '-map', '1:a', '-af', f'volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=80:level=0,aresample=48000,apad', '-c:a', 'aac', '-b:a', '256k']
        else: print('WARNING: no sound: run music.py, voice.py and sound.py')
        enc = ['-preset', 'veryfast', '-crf', '20'] if draft else ['-preset', 'medium', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M', '-profile:v', 'high']
        c += (['-c:v', 'copy'] if same else ['-c:v', 'libx264'] + enc + ['-pix_fmt', 'yuv420p', '-g', str(FPS * 2)] + TAGS) + ['-frames:v', str(Z - A), '-t', str((Z - A) / FPS), '-movflags', '+faststart', out]
        return subprocess.run(c).returncode
    finally: shutil.rmtree(tmp, ignore_errors=True)
if __name__ == '__main__': sys.exit(main())
