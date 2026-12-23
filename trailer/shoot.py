"""Films the trailer's shots. `python trailer/shoot.py final|draft [shot ...]`. Drafts are small and at 10 pictures a second."""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'trailer'))
from shots import SHOTS
def film(mode, name):
    s = SHOTS[name]; draft = mode == 'draft'; fps = 10 if draft else 60
    out = f'{ROOT}/trailer/work/{mode}'; os.makedirs(out, exist_ok=True)
    home = f'{ROOT}/trailer/work/home-{name}'; os.makedirs(home, exist_ok=True)
    env = dict(os.environ, FILM=out, LWR_HOME=home, TEMP=home, TMP=home, TMPDIR=home, SIZE='960x540' if draft else '2560x1440')
    env['TEXT'] = str(s.get('text', 1.3) * (0.5 if draft else 1.333))
    if draft: env['VF'] = 'format=yuv420p'
    pre = [f'load:docs/testing/saves/{s["city"]}.lwr', 'settle', 'speed:0'] + (['cash:64250000'] if s['city'] == 'two-years' else []) + ['hide:%d' % (not s.get('ui'))] + s.get('before', [])
    if 'until' in s: pre.append(f'until:{s["until"]}')
    cmds = pre + [f'rec:{name},{fps}', 'speed:1'] + s['film'] + ['cut']
    if draft: cmds = [scale(c) for c in cmds]
    t = time.time()
    r = subprocess.run([os.environ.get('CAMERA', f'{ROOT}/target/release/examples/film')] + cmds, cwd=ROOT, env=env, capture_output=True, text=True)
    lines = [l for l in (r.stdout + r.stderr[-900:]).splitlines() if 'slow frame' not in l]
    open(f'{out}/{name}.log', 'w').write('\n'.join(lines))
    return f'== {name}: {time.time()-t:.0f} s\n' + '\n'.join(lines)
def scale(c):
    """Screen places are written for 2560x1440."""
    k, _, v = c.partition(':')
    if k in ('glide', 'click', 'right', 'move'):
        n = [float(x) for x in v.split(',')]; n[0] *= .375; n[1] *= .375
        return f'{k}:' + ','.join(f'{x:g}' for x in n)
    return c
if __name__ == '__main__':
    mode, want = sys.argv[1], sys.argv[2:] or list(SHOTS)
    with ThreadPoolExecutor(3 if mode == 'draft' else 2) as p:
        for r in p.map(lambda n: film(mode, n), want): print(r, flush=True)
