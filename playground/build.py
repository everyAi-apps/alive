#!/usr/bin/env python3
"""Build playground/alive-playground.html (one self-contained page) from the template.

  python3 playground/build.py            # writes playground/alive-playground.html
Embeds engine/fx.js, the bird rig, the sample motion (numbers only) and sounds made by tools/sfx.py.
"""
import base64, json, os, re, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(R, *a)


def inner(svg):
    s = open(svg).read()
    s = re.sub(r'^[\s\S]*?<svg[^>]*>', '', s)
    s = re.sub(r'</svg>\s*$', '', s)
    return re.sub(r'<ellipse id="shadow"[^>]*/>', '', s)


tmp = tempfile.mkdtemp()
names = ['pop', 'chime', 'whoosh', 'boom', 'sparkle', 'coin', 'level-up', 'paper-flutter', 'charge', 'thud', 'fold']
subprocess.run([sys.executable, P('tools', 'sfx.py'), 'make', *names, '--out', tmp], check=True, stdout=subprocess.DEVNULL)
snd = {}
for n in names:
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(tmp, n + '.wav'), '-ac', '1', '-ar', '32000', '-b:a', '64k', os.path.join(tmp, n + '.mp3')], check=True)
    snd[n] = 'data:audio/mpeg;base64,' + base64.b64encode(open(os.path.join(tmp, n + '.mp3'), 'rb').read()).decode()
t = open(P('playground', 'page.tpl.html')).read()
out = (t.replace('@@FXJS@@', open(P('engine', 'fx.js')).read())
        .replace('@@BIRD@@', inner(P('examples', 'bird', 'rig.svg')))
        .replace('@@STREAK@@', open(P('playground', 'samples', 'streak-launch.json')).read())
        .replace('@@SOUNDS@@', json.dumps(snd)))
assert '@@' not in out
open(P('playground', 'alive-playground.html'), 'w').write(out)
print('wrote playground/alive-playground.html', len(out) // 1024, 'KB')
