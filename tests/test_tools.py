"""Tests for Alive's tools. Run: python3 -m pytest tests -q   (needs numpy, Pillow, opencv-python, scikit-image;
the render tests also need node + playwright and are skipped without them)."""
import json, math, os, shutil, subprocess, sys, wave
import numpy as np
import pytest
from PIL import Image

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(R, 'tools')
sys.path.insert(0, T)
BIRD = os.path.join(R, 'examples', 'bird')


def run(*a, **k):
    return subprocess.run([sys.executable, *a], check=True, capture_output=True, text=True, **k)


def draw_bird(path, wing=0.0, head=0.0, dy=0.0, size=300):
    """A flat test character drawn with PIL so tests need no browser."""
    from PIL import ImageDraw
    im = Image.new('RGB', (size, size), 'white'); d = ImageDraw.Draw(im); s = size / 600

    def rot(pts, ang, cx, cy):
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        return [((x - cx) * c - (y - cy) * sn + cx, (x - cx) * sn + (y - cy) * c + cy) for x, y in pts]
    S = lambda pts: [(x * s, (y + dy) * s) for x, y in pts]
    d.polygon(S(rot([(150, 300), (40, 230), (70, 330), (160, 350)], -wing, 150, 332)), fill='#2a9d8f')
    d.polygon(S(rot([(450, 300), (560, 230), (530, 330), (440, 350)], wing, 449, 343)), fill='#2a9d8f')
    d.ellipse([150 * s, (230 + dy) * s, 450 * s, (490 + dy) * s], fill='#e9c46a')
    d.rectangle([250 * s, (480 + dy) * s, 272 * s, (550 + dy) * s], fill='#f4a261'); d.rectangle([328 * s, (480 + dy) * s, 350 * s, (550 + dy) * s], fill='#f4a261')
    head_pts = [(300 + 105 * math.cos(a / 20 * 2 * math.pi), 190 + 105 * math.sin(a / 20 * 2 * math.pi)) for a in range(20)]
    d.polygon(S(rot(head_pts, head, 300, 250)), fill='#e9c46a')
    for ex in (262, 338):
        d.ellipse(S(rot([(ex - 16, 169), (ex + 16, 201)], head, 300, 250)), fill='#264653')
    im.save(path)


# ---------- auto-rig ----------
def test_auto_rig_finds_parts_and_pivots(tmp_path):
    src = tmp_path / 'bird.png'; draw_bird(src, size=600)
    run(os.path.join(T, 'auto_rig.py'), str(src), '--out', str(tmp_path / 'rig'))
    rig = json.load(open(tmp_path / 'rig' / 'rig.json'))
    names = {p['name'] for p in rig['parts']}
    assert {'body', 'head'} <= names
    roots = [p['name'] for p in rig['parts'] if p['parent'] == 'body' and p['name'].startswith(('arm', 'wing'))]
    assert len(roots) == 2, names  # one per side (tips may come as chained segments)
    body = next(p for p in rig['parts'] if p['name'] == 'body')
    assert body['pivot'][1] > 450  # body pivots near the feet
    for p in rig['parts']:
        assert p['shapes'], p['name']
    assert (tmp_path / 'rig' / 'rig.svg').read_text().count('data-pivot') == len(rig['parts'])


def test_auto_rig_finds_jointless_ears(tmp_path):
    # an ear drawn flush with the head on one side only is completed by symmetry
    from PIL import ImageDraw
    im = Image.new('RGB', (400, 400), 'white'); d = ImageDraw.Draw(im)
    d.ellipse([100, 120, 300, 320], fill='#e88269')
    d.polygon([(110, 170), (95, 40), (180, 125)], fill='#e88269')   # left ear with a notch (visible joint)
    d.polygon([(290, 170), (305, 40), (220, 125)], fill='#e88269')  # right ear identical
    d.rectangle([170, 300, 230, 380], fill='#e88269')
    im.save(tmp_path / 'fox.png')
    run(os.path.join(T, 'auto_rig.py'), str(tmp_path / 'fox.png'), '--out', str(tmp_path / 'r'))
    names = {p['name'] for p in json.load(open(tmp_path / 'r' / 'rig.json'))['parts']}
    assert sum(n.startswith('ear') for n in names) == 2, names  # ears with no visible joint are found too


# ---------- per-part tracking (ground truth) ----------
def test_track_parts_recovers_wing_and_head(tmp_path):
    fr = tmp_path / 'frames'; fr.mkdir(); truth = []
    for i in range(14):
        t = i / 30; wing = 25 * math.sin(t * 2 * math.pi * 1.5); head = 10 * math.sin(t * 2 * math.pi)
        truth.append((wing, head)); draw_bird(fr / f'f_{i:03d}.png', wing=wing, head=head)
    out = tmp_path / 'p'
    run(os.path.join(T, 'track_parts.py'), str(fr), '--auto-rig', '--fps', '30', '--out', str(out), '--track-size', '300')
    tr = json.load(open(out / 'parts-tracks.json'))
    wing_name = next(n for n in tr if n in ('armR', 'wingR'))
    got = np.array([r['rot_local'] for r in tr[wing_name]]); want = np.array([w for w, _ in truth])
    assert np.corrcoef(got, want)[0, 1] > 0.97 and np.abs(got - want).mean() < 5
    got_h = np.array([r['rot_local'] for r in tr['head']]); want_h = np.array([h for _, h in truth])
    assert np.corrcoef(got_h, want_h)[0, 1] > 0.97


# ---------- exporters ----------
def test_export_lottie_structure(tmp_path):
    out = tmp_path / 'a.json'
    run(os.path.join(T, 'export_lottie.py'), '--rig', os.path.join(BIRD, 'rig.json'), '--parts', str(_bird_keys(tmp_path)), '--out', str(out))
    lot = json.load(open(out))
    assert lot['v'] and lot['op'] > 1 and lot['w'] == 600
    inds = {l['ind'] for l in lot['layers']}
    for l in lot['layers']:
        assert l['ty'] == 4 and l['shapes']
        if 'parent' in l:
            assert l['parent'] in inds
    animated = [l for l in lot['layers'] if l['ks']['r'].get('a') == 1]
    assert animated and all('o' in animated[0]['ks']['r']['k'][0] for _ in [0])


def _bird_keys(tmp_path):
    keys = {'body': {'parent': None, 'pivot': [299, 517], 'keys': [{'t': 0, 'x': 0, 'y': 0, 'rot': 0, 's': 1}, {'t': .5, 'x': 0, 'y': -40, 'rot': 0, 's': 1, 'bezier': [.2, .7, .4, 1], 'ease': 'out'}]},
            'armR': {'parent': 'body', 'pivot': [449, 334], 'keys': [{'t': 0, 'rot_local': 0, 's': 1}, {'t': .25, 'rot_local': 30, 's': 1, 'bezier': [.42, 0, .58, 1], 'ease': 'inOut'}, {'t': .5, 'rot_local': 0, 's': 1, 'bezier': [.42, 0, .58, 1], 'ease': 'inOut'}]}}
    p = tmp_path / 'keys.json'; json.dump(keys, open(p, 'w')); return p


def test_export_code_all_targets(tmp_path):
    run(os.path.join(T, 'export_code.py'), '--rig', os.path.join(BIRD, 'rig.json'), '--parts', str(_bird_keys(tmp_path)), '--target', 'all', '--name', 'bird', '--out', str(tmp_path / 'e'))
    html = (tmp_path / 'e' / 'bird.html').read_text(); tsx = (tmp_path / 'e' / 'Bird.tsx').read_text(); tscn = (tmp_path / 'e' / 'bird.tscn').read_text()
    assert 'animate(' in html and 'prefers-reduced-motion' in html and 'renderAt' in html
    assert 'useReducedMotion' in tsx and 'useAnimatedProps' in tsx and 'export default function Bird' in tsx
    assert '[node name="AnimationPlayer"' in tscn and 'NodePath("body/armR:rotation")' in tscn


# ---------- originality ----------
def test_originality_flags_recolour_and_passes_other_art(tmp_path):
    a = tmp_path / 'a.png'; draw_bird(a)
    im = Image.open(a).convert('HSV'); x = np.asarray(im).copy(); x[..., 0] = (x[..., 0].astype(int) + 90) % 256
    Image.fromarray(x, 'HSV').convert('RGB').save(tmp_path / 'recol.png')
    other = Image.new('RGB', (300, 300), '#1b1d26')
    from PIL import ImageDraw
    ImageDraw.Draw(other).polygon([(60, 250), (150, 40), (240, 250)], fill='#f2b632'); other.save(tmp_path / 'other.png')
    from originality_check import compare, prep
    assert compare(prep(str(a), None), prep(str(tmp_path / 'recol.png'), None))['verdict'] == 'too close'
    assert compare(prep(str(a), None), prep(str(tmp_path / 'other.png'), None))['verdict'] == 'original'


def test_style_profile_reads_flat_art(tmp_path):
    a = tmp_path / 'a.png'; draw_bird(a)
    from style_profile import load, profile
    p = profile(load([str(a)], None), 6)
    assert 'flat vector fills' in p['look'] and 'no outlines' in p['look'] and p['colours_used'] >= 3


# ---------- sound and haptics ----------
def test_sfx_sounds_and_haptics(tmp_path):
    run(os.path.join(T, 'sfx.py'), 'make', 'pop', 'chime', 'boom', '--out', str(tmp_path))
    for n, lo, hi in (('pop', .1, .2), ('chime', 1.0, 1.4), ('boom', .9, 1.1)):
        w = wave.open(str(tmp_path / f'{n}.wav')); d = w.getnframes() / w.getframerate()
        assert lo <= d <= hi, (n, d)
    cues = tmp_path / 'c.json'
    json.dump({'duration': 2, 'cues': [{'t': .5, 'sound': 'boom'}, {'t': .55, 'sound': 'chime'}, {'t': 1.2, 'sound': 'pop'}]}, open(cues, 'w'))
    run(os.path.join(T, 'sfx.py'), 'cues', str(cues), '--out', str(tmp_path / 'trk'))
    h = json.load(open(tmp_path / 'trk' / 'haptics.json'))
    assert [e['t'] for e in h['expo']] == [.5, 1.2]  # hits 50 ms apart are merged, strongest kept
    assert 'Heavy' in h['expo'][0]['call']
    assert json.load(open(tmp_path / 'trk' / 'haptics.ahap'))['Pattern']


# ---------- effects kit (runs in node) ----------
@pytest.mark.skipif(not shutil.which('node'), reason='node not installed')
def test_fx_effects_run_and_are_deterministic():
    js = r'''
const fx=require(process.argv[1]);let calls=0;
const ctx=new Proxy({canvas:{width:400,height:400}},{get(t,k){if(k in t)return t[k];return typeof k==='string'&&/^(create)/.test(k)?()=>({addColorStop(){}}):()=>{calls++}},set(t,k,v){t[k]=v;return true}});
const P=fx.palette();for(const n of fx.EFFECTS){if(n==='trail')continue;for(const t of [0,.1,.5,1,3,9]){fx.effects[n](ctx,t,{x:200,y:200,tier:'big',seed:3},P)}}
const alive=fx.effects.burst(ctx,99,{x:0,y:0},P);console.log(JSON.stringify({calls,alive,effects:fx.EFFECTS.length,recipes:Object.keys(fx.RECIPES)}));'''
    out = subprocess.run(['node', '-e', js, os.path.join(R, 'engine', 'fx.js')], capture_output=True, text=True, check=True).stdout
    r = json.loads(out)
    assert r['calls'] > 100 and r['alive'] is False and r['effects'] >= 12 and 'big-transform' in r['recipes']


# ---------- 1.1: sprites, carve, Spine, clean references ----------
def test_auto_rig_sprites_and_carve(tmp_path):
    src = tmp_path / 'bird.png'; draw_bird(src, size=600)
    run(os.path.join(T, 'auto_rig.py'), str(src), '--out', str(tmp_path / 'r'), '--sprites',
        '--carve', 'head:crest:above:110', '--pivot', 'crest:300,112', '--parent', 'crest:head')
    rig = json.load(open(tmp_path / 'r' / 'rig.json'))
    names = {p['name']: p for p in rig['parts']}
    assert 'crest' in names and names['crest']['parent'] == 'head' and names['crest']['pivot'] == [300.0, 112.0]
    for n in rig['sprites']:
        im = Image.open(tmp_path / 'r' / 'sprites' / f'{n}.png')
        assert im.mode == 'RGBA' and np.asarray(im)[..., 3].max() == 255


def test_export_spine(tmp_path):
    src = tmp_path / 'bird.png'; draw_bird(src, size=600)
    run(os.path.join(T, 'auto_rig.py'), str(src), '--out', str(tmp_path / 'r'), '--sprites')
    keys = {'armR': {'parent': 'body', 'pivot': [449, 343], 'keys': [{'t': 0, 'rot_local': 0, 's': 1}, {'t': .25, 'rot_local': 30, 's': 1, 'bezier': [.42, 0, .58, 1]}]}}
    json.dump(keys, open(tmp_path / 'k.json', 'w'))
    run(os.path.join(T, 'export_spine.py'), '--rig', str(tmp_path / 'r' / 'rig.json'), '--parts', str(tmp_path / 'k.json'), '--name', 'flap', '--out', str(tmp_path / 's'))
    sk = json.load(open(tmp_path / 's' / 'skeleton.json'))
    bones = {b['name']: b for b in sk['bones']}
    assert 'root' in bones and all(b.get('parent', 'root') in bones for b in sk['bones'])
    rot = sk['animations']['flap']['bones']['armR']['rotate']
    assert rot[1]['value'] == -30 and len(rot[0]['curve']) == 4, 'y-up: screen-clockwise becomes negative'
    atlas = (tmp_path / 's' / 'skeleton.atlas').read_text()
    assert atlas.startswith('skeleton.png') and all(s['name'] in atlas for s in sk['slots'])


def test_clean_reference_finds_the_loop(tmp_path):
    fr = tmp_path / 'f'; fr.mkdir()
    for i in range(60):  # a clip that restarts at frame 25 (big jump), with a white "pause" box on it
        t = i if i < 25 else i - 25
        im = np.full((200, 200, 3), 30, np.uint8)
        cv2_rect = (60 + t * 3, 80)
        im[cv2_rect[1]:cv2_rect[1] + 40, cv2_rect[0]:cv2_rect[0] + 40] = (200, 120, 60)
        im[150:180, 10:40] = 255
        Image.fromarray(im).save(fr / f'r_{i:03d}.png')
    run(os.path.join(T, 'clean_reference.py'), str(fr), '--mask', '10,150,30,30', '--min-run', '0.5', '--out', str(tmp_path / 'c'))
    rep = json.load(open(tmp_path / 'c' / 'report.json'))
    assert 25 in rep['cuts_at_frames'] and rep['kept'] == [25, 60]
    out = np.asarray(Image.open(sorted((tmp_path / 'c').glob('f_*.png'))[0]))
    assert out[160:170, 20:30].mean() < 120, 'UI box painted out'


# ---------- motion match ----------
def make_ui_clip(out, fps=60, dur=1.6, W=480, H=380):
    """Known motion: 3 cards rise on a spring (k=300, c=20), 80 ms stagger, ease-out fade; a circle pops
    on a bouncy spring (k=400, c=16); a 14-dot burst with gravity 400 px/s2."""
    from PIL import ImageDraw
    from motion_match import spring_eval, bez_eval
    os.makedirs(out, exist_ok=True)
    w1, z1 = math.sqrt(300), 20 / (2 * math.sqrt(300)); w2, z2 = math.sqrt(400), 16 / (2 * math.sqrt(400))
    rng = np.random.default_rng(3)
    parts = [(rng.uniform(20, 160), rng.normal(260, 30)) for _ in range(14)]
    for i in range(int(dur * fps)):
        t = i / fps
        im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im, 'RGBA')
        for j in range(3):
            t0 = 0.1 + j * 0.08
            if t >= t0:
                y = 80 + j * 100 + 30 * (1 - float(spring_eval(w1, z1, t - t0)))
                a = float(bez_eval((.2, .7, .4, 1), min(1, (t - t0) / 0.25)))
                d.rounded_rectangle([40, y - 28, 200, y + 28], radius=10, fill=(58, 109, 240, int(255 * a)))
        if t >= 0.6:
            r = 40 * (0.4 + 0.6 * float(spring_eval(w2, z2, t - 0.6)))
            d.ellipse([340 - r, 150 - r, 340 + r, 150 + r], fill=(240, 110, 90, 255))
        if 0.9 <= t <= 1.4:
            tt = t - 0.9
            for ang, sp in parts:
                x = 340 + math.cos(math.radians(ang)) * sp * tt; y = 150 - math.sin(math.radians(ang)) * sp * tt + 200 * tt * tt
                if math.hypot(x - 340, y - 150) > 48:
                    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(250, 190, 40, 255))
        im.save(os.path.join(out, f'f_{i:04d}.png'))


def test_motion_match_recovers_springs_stagger_and_proves_it(tmp_path):
    clip = tmp_path / 'clip'; make_ui_clip(str(clip))
    out = tmp_path / 'mm'
    run(os.path.join(T, 'motion_match.py'), 'extract', str(clip), '--fps', '60', '--width', '0', '--out', str(out), '--no-video')
    m = json.load(open(out / 'motion.json'))
    cards = [e for e in m['elements'] if e['role'] == 'element' and any(mv['prop'] == 'y' and mv['model'] == 'spring' for mv in e['moves'])]
    assert len(cards) >= 2
    for e in cards:
        mv = next(mv for mv in e['moves'] if mv['prop'] == 'y')
        assert abs(mv['stiffness'] - 300) / 300 < 0.12 and abs(mv['damping'] - 20) / 20 < 0.12
    pop = [mv for e in m['elements'] for mv in e['moves'] if mv['prop'] == 'sx' and mv['model'] == 'spring' and mv['overshoot'] > 0.15]
    assert pop and abs(pop[0]['stiffness'] - 400) / 400 < 0.12 and abs(pop[0]['damping'] - 16) / 16 < 0.15
    st = [s for s in m['staggers'] if s['prop'] in ('y', 'opacity')]
    assert st and any(abs(s['delay'] - 0.08) < 0.02 for s in st)
    assert m['particles'] and abs(m['particles']['gravity_px_s2'] - 400) < 60
    md = open(out / 'match.md').read()
    score = int(md.split('**Match score: ')[1].split(' ')[0])
    assert score >= 85 and '## Deviations' in md and 'not liable' in md
    assert os.path.exists(out / 'NOTICE.txt') and 'withSpring' in open(out / 'motion.reanimated.ts').read()
    assert '@keyframes' in open(out / 'motion.css').read()
