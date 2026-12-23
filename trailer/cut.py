"""Puts the film together. `python trailer/cut.py draft|final [output]`"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
here = os.path.dirname(os.path.abspath(__file__)); mode = sys.argv[1]; draft = mode == 'draft'
W = f'{here}/work/{mode}'; out = sys.argv[2] if len(sys.argv) > 2 else f'{W}/trailer.mp4'
FPS = 15 if draft else 60; size = '960:540' if draft else '1920:1080'; w, h = map(int, size.split(':'))
# The dark shots glow a little; every shot of the city alone gets a soft edge.
GLOW = {'01-car', '09-jam', '08d-cup', '11-home', '12-name'}; UI = {'04-click', '06a-bridge', '06b-roundabout', '07a-roads', '07b-junctions', '08c-mayor'}
LOOK = {'01-car': 'eq=gamma=1.12:saturation=1.08', '09-jam': 'eq=gamma=1.14:contrast=1.04', '08-still': 'eq=contrast=1.14:brightness=-0.03:saturation=1.1', '08a-works': 'eq=contrast=1.06', '08b-river': 'eq=contrast=1.08:saturation=.95', '08d-cup': 'eq=gamma=1.08:saturation=1.05'}
inputs, chains = [], []
frame = lambda t: round(t * FPS)
for i, (n, bar, skip) in enumerate(CUTS):
    a = frame(b(bar)); z = frame(b(CUTS[i + 1][1]) if i + 1 < len(CUTS) else END); k = z - a
    if n == 'BLACK': inputs += ['-f', 'lavfi', '-i', f'color=black:s={w}x{h}:r={FPS}']; f = 'null'
    else: inputs += ['-ss', f'{skip}', '-i', f'{W}/{n}.mp4']; f = f'fps={FPS},scale={size}:flags=lanczos'
    f = f'[{i}:v]setpts=PTS-STARTPTS,{f},tpad=stop_mode=clone:stop=-1,trim=end_frame={k},setpts=PTS-STARTPTS,format=yuv420p'
    if n in LOOK: f += ',' + LOOK[n]
    if n in GLOW:
        f += f',split[a{i}][g{i}];[g{i}]scale={w//4}:{h//4},lutyuv=y=\'clip((val-105)*1.7+16,16,235)\',gblur=sigma={w/210:.1f},scale={size}[h{i}];[a{i}][h{i}]blend=c0_mode=screen:c0_opacity=.34:c1_mode=normal:c1_opacity=1:c2_mode=normal:c2_opacity=1'
        # Blending limited to brightness keeps the colours
    if n[0].isdigit() and n not in UI: f += ',vignette=angle=PI/11'
    if n == '01-car': f += ',fade=t=in:st=0.3:d=2.2'
    if n == '01-car':
        f += f'[c{i}];[{len(CUTS)+2}:v]scale={size},format=yuva420p,fade=t=in:st={LABEL[1]}:d=0.4:alpha=1,fade=t=out:st={LABEL[2]-.4}:d=0.4:alpha=1[l];[c{i}][l]overlay=format=auto:shortest=1,trim=end_frame={k}'
    if n == '10-again': f += ',fade=t=in:st=0:d=0.7'
    if n == '12-name':
        f += f',eq=brightness=-0.05[c{i}];[{len(CUTS)}:v]scale={size},format=yuva420p,fade=t=in:st=0.05:d=0.7:alpha=1[n];[c{i}][n]overlay=format=auto:shortest=1,trim=end_frame={k},fade=t=out:st={k/FPS-.7:.2f}:d=0.7'
    chains.append(f + f',setsar=1,format=yuv420p,settb=1/{FPS}[v{i}]')
inputs += ['-loop', '1', '-r', str(FPS), '-i', f'{W}/NAME.png', '-i', f'{here}/work/sound/mix.wav', '-loop', '1', '-r', str(FPS), '-i', f'{W}/LABEL.png']
m = len(CUTS) + 1
graph = ';'.join(chains) + ';' + ''.join(f'[v{i}]' for i in range(len(CUTS))) + f'concat=n={len(CUTS)}:v=1[v]'
# Measure the loudness, then set it to -14 LUFS, as film sites expect.
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{here}/work/sound/mix.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
loud = float(r[r.rindex('I:') + 2:].split()[0]); gain = -14 - loud; print(f'loudness {loud} LUFS, raised by {gain:.1f} dB')
graph += f';[{m}:a]volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=80:level=0,aresample=48000[a]'
enc = ['-preset', 'veryfast', '-crf', '20'] if draft else ['-preset', 'medium', '-crf', '19', '-maxrate', '18M', '-bufsize', '36M']
c = ['ffmpeg', '-y', '-loglevel', 'error'] + inputs + ['-filter_complex', graph, '-map', '[v]', '-map', '[a]', '-r', str(FPS), '-c:v', 'libx264'] + enc + ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-t', str(END), '-movflags', '+faststart', out]
sys.exit(subprocess.run(c).returncode)
