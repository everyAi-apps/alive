"""Tests for the 1.3 tools: retarget, beats, dna, audio_sync, smear, expressions, critic, motion_spec,
reduce_motion, lottie_slim, art_qc, stylize, animate_photo, inertialize, inbetween, secondary, and
the JS engines (dna.js agrees with dna.py). Run: python3 -m pytest tests -q"""
import copy, json, math, os, shutil, subprocess, sys, zipfile
import numpy as np
import pytest
from PIL import Image, ImageDraw

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(R, 'tools')
sys.path.insert(0, T)
BIRD = os.path.join(R, 'examples', 'bird', 'rig.json')

from alive_core import apply, load_json, part_points, parts_by_name, pose_at, render, save_json, world, duration  # noqa: E402


def run(*a):
    return subprocess.run([sys.executable, *a], check=True, capture_output=True, text=True)


def chibi(path, k=1.6):
    """The bird with a big head and a tail it never had: a different body to plug motion into."""
    r = load_json(BIRD)
    h = next(p for p in r['parts'] if p['name'] == 'head')
    px, py = h['pivot']
    for s in h['shapes']:
        s['points'] = [[px + (x - px) * k, py + (y - py) * k] for x, y in s['points']]
    b = h['bbox']
    h['bbox'] = [px + (b[0] - px) * k, py + (b[1] - py) * k, px + (b[2] - px) * k, py + (b[3] - py) * k]
    r['parts'].append({'name': 'tail', 'parent': 'body', 'pivot': [440, 470], 'bbox': [440, 400, 560, 480],
                       'shapes': [{'points': [[440, 460], [560, 400], [540, 450], [440, 480]], 'fill': '#e76f51'}]})
    r['order'] = ['tail'] + r['order']
    save_json(path, r)
    return r


def hop(path):
    K = lambda t, **kw: dict(t=t, **kw)  # noqa: E731
    pk = {'body': {'parent': None, 'pivot': [299, 518], 'keys': [K(0, x=0, y=0, rot=0, s=1), K(0.2, x=30, y=0, rot=0, s=0.9, bezier=[.4, 0, .2, 1]),
                                                                   K(0.5, x=40, y=-150, rot=0, s=1.05, bezier=[.2, .8, .4, 1]), K(0.8, x=50, y=0, rot=0, s=0.92, bezier=[.6, 0, 1, 1]),
                                                                   K(1.1, x=90, y=0, rot=0, s=1, bezier=[.3, 0, .3, 1])]},
          'armL': {'parent': 'body', 'pivot': [150, 333], 'keys': [K(0, rot_local=0, s=1), K(0.5, rot_local=75, s=1, bezier=[.3, 0, .3, 1]), K(1.1, rot_local=0, s=1, bezier=[.3, 0, .3, 1])]},
          'armR': {'parent': 'body', 'pivot': [449, 334], 'keys': [K(0, rot_local=0, s=1), K(0.5, rot_local=-75, s=1, bezier=[.3, 0, .3, 1]), K(1.1, rot_local=0, s=1, bezier=[.3, 0, .3, 1])]}}
    save_json(path, pk)
    return pk


@pytest.fixture
def world_(tmp_path):
    c, m = tmp_path / 'chibi.json', tmp_path / 'hop.json'
    chibi(c)
    hop(m)
    return tmp_path, str(c), str(m)


def floor_and_poses(rig, pk, fps=30):
    from retarget import lowest_y
    from alive_core import PROPS
    rest = {p['name']: {k: (1.0 if k in ('s', 'sx', 'sy') else 0.0) for k in PROPS} for p in rig['parts']}
    n = int(round(duration(pk) * fps)) + 1
    return lowest_y(rig, rest), [pose_at(rig, pk, i / fps) for i in range(n)]


# ---------- 1. retarget ----------
def test_retarget_pins_feet_clears_face_scales_travel_and_adds_a_tail(world_):
    tmp, c, m = world_
    out = tmp / 'rt'
    run(os.path.join(T, 'retarget.py'), '--src-rig', BIRD, '--motion', m, '--rig', c, '--out', str(out))
    rig, pk = load_json(c), load_json(out / 'parts-keys.json')
    from retarget import head_ellipse, inside, limb_parts, lowest_y
    floor, frames = floor_and_poses(rig, pk)
    by = parts_by_name(rig)
    for f in frames:
        assert lowest_y(rig, f) <= floor + 1.0, 'never through the floor'
        M = world(rig, f)
        e = head_ellipse(rig, M, 1.0)
        for nm in limb_parts(rig):
            assert not inside(apply(M[nm], part_points(by[nm])), e).any(), f'{nm} crosses the face'
    # no sliding while standing: x is constant over each contact
    stand = [abs(lowest_y(rig, f) - floor) < 2 for f in frames]
    xs = [f['body']['x'] for f in frames]
    run_x = [x for x, s in zip(xs[:6], stand[:6]) if s]
    assert np.ptp(run_x) < 1.0
    # jump height in head units: 150 px on the bird = 1.6x on the chibi
    ys = [f['body']['y'] for f in frames]
    assert abs(-min(ys) / 150 - 1.6) < 0.12
    # the tail moves although the source has no tail
    tr = [f['tail']['rot'] for f in frames]
    assert np.ptp(tr) > 3
    rep = (out / 'report.md').read_text()
    assert 'tail' in rep and 'sliding' in rep and (out / 'retarget-preview.png').exists()


# ---------- 2. beats ----------
def test_beats_finds_the_action_apex_land_and_writes_a_valid_dotlottie(world_):
    tmp, c, m = world_
    run(os.path.join(T, 'retarget.py'), '--src-rig', BIRD, '--motion', m, '--rig', c, '--out', str(tmp / 'rt'))
    out = tmp / 'bg'
    run(os.path.join(T, 'beats.py'), '--rig', c, '--parts', str(tmp / 'rt' / 'parts-keys.json'), '--out', str(out), '--name', 'hop')
    g = json.load(open(out / 'graph.json'))
    names = [b['name'] for b in g['beats']]
    assert 'action' in names
    assert abs(g['events']['apex'] - 0.5) < 0.07 and abs(g['events']['land'] - 0.8) < 0.07
    z = zipfile.ZipFile(out / 'hop.lottie')
    man = json.loads(z.read('manifest.json'))
    sm = json.loads(z.read(f's/{man["stateMachines"][0]["id"]}.json'))
    states = {s['name'] for s in sm['states']}
    assert sm['initial'] in states
    inputs = {i['name'] for i in sm['inputs']}
    for s in sm['states']:
        for tr in s['transitions']:
            assert tr['toState'] in states
            for gd in tr.get('guards', []):
                assert gd['inputName'] in inputs
    anim = json.loads(z.read('a/hop.json'))
    marks = {mk['cm'] for mk in anim['markers']}
    assert {'intro', 'idle', 'react'} <= marks
    # the idle loop closes on itself
    idle = g['segments']['idle']
    rig, pk = load_json(c), load_json(out / 'timeline.parts-keys.json')
    a, b = pose_at(rig, pk, idle['from'] / 30), pose_at(rig, pk, idle['to'] / 30)
    assert all(abs(a[n][k] - b[n][k]) < 0.02 for n in a for k in ('rot', 'sx', 'sy'))
    assert 'useBeatGraph' in (out / 'useBeatGraph.ts').read_text()


# ---------- 3. dna ----------
def test_dna_recipes_apply_to_any_rig_and_intensity_scales_the_reaction(world_):
    tmp, c, m = world_
    import dna
    rig = load_json(c)
    rs = dna.recipes()
    assert len(rs) >= 15
    for k in rs:
        frames, dur, cues, fx = dna.apply(dna.load(k), rig, 1.0)
        assert len(frames) > 5 and dur > 0.3, k
    r = dna.load('celebrate/streak')
    lo, _, _, fxl = dna.apply(r, rig, 0.3)
    hi, dhi, _, fxh = dna.apply(r, rig, 1.4)
    jump = lambda fr: -min(f['body']['y'] for f in fr)  # noqa: E731
    assert jump(hi) > 4 * jump(lo)
    assert not fxl and fxh and fxh[0]['tier'] == 'big'
    # mirrored: dir=-1 flips the lean
    a, _, _, _ = dna.apply(dna.load('feedback/gentle_nudge'), rig, 1, 1)
    b, _, _, _ = dna.apply(dna.load('feedback/gentle_nudge'), rig, 1, -1)
    i = len(a) // 2
    assert a[i]['body']['x'] * b[i]['body']['x'] < 0
    out = tmp / 'dn'
    run(os.path.join(T, 'dna.py'), 'apply', 'locomotion/hop', '--rig', c, '--intensity', '0.6', '--out', str(out))
    assert json.load(open(out / 'cues.json'))['tier'] == 'small'


def test_dna_js_matches_python():
    if not shutil.which('node'):
        pytest.skip('node not installed')
    import dna
    rig = load_json(BIRD)
    r = dna.load('celebrate/streak')
    fr, _, _, _ = dna.apply(r, rig, 0.7)
    i = 20
    u = i / (len(fr) - 1)
    js = subprocess.run(['node', '-e', f'''const D=require({json.dumps(os.path.join(R, "engine", "dna.js"))});
const rig={json.dumps(rig)};const r={json.dumps(r)};console.log(JSON.stringify(D.poseAt(r,rig,{u},{{intensity:0.7}})))'''],
                        check=True, capture_output=True, text=True).stdout
    p = json.loads(js)
    assert max(abs(p[n][k] - fr[i][n][k]) for n in p for k in p[n]) < 1e-3


# ---------- 4. audio ----------
def test_audio_sync_hears_hits_names_them_and_locks_them_to_motion(world_, tmp_path):
    tmp, c, m = world_
    import sfx
    mix = np.zeros(int(1.6 * sfx.SR))
    for t, nm, g in [(0.2, 'whoosh', 0.5), (0.5, 'chime', 1.0), (0.82, 'thud', 1), (1.1, 'pop', 1)]:
        s = sfx.make(nm) * g
        a = int(t * sfx.SR)
        mix[a:a + len(s)] += s[:len(mix) - a]
    mix += np.random.default_rng(1).normal(0, 0.003, len(mix))
    wav = tmp / 'clip.wav'
    sfx.write_wav(str(wav), mix)
    run(os.path.join(T, 'retarget.py'), '--src-rig', BIRD, '--motion', m, '--rig', c, '--out', str(tmp / 'rt'))
    out = tmp / 'cues'
    run(os.path.join(T, 'audio_sync.py'), '--audio', str(wav), '--rig', c, '--parts', str(tmp / 'rt' / 'parts-keys.json'), '--out', str(out))
    cs = json.load(open(out / 'cues.json'))['cues']
    kinds = [x['kind'] for x in cs]
    assert kinds[:4] == ['whoosh', 'chime', 'thud', 'pop'], kinds
    thud = next(x for x in cs if x['kind'] == 'thud')
    assert thud['locked_to'] == 'land' and thud['haptic'] in ('medium', 'heavy')
    assert (out / 'cues.wav').exists() and (out / 'haptics.ahap').exists()


# ---------- 5. smear + expressions ----------
def test_smear_ghosts_and_expression_cuts(tmp_path):
    out = tmp_path
    run(os.path.join(T, 'dna.py'), 'apply', 'celebrate/streak', '--rig', BIRD, '--out', str(out / 's'))
    pk = str(out / 's' / 'parts-keys.json')
    run(os.path.join(T, 'export_lottie.py'), '--rig', BIRD, '--parts', pk, '--out', str(out / 'a.json'))
    run(os.path.join(T, 'smear.py'), '--rig', BIRD, '--parts', pk, '--lottie', str(out / 'a.json'), '--out', str(out / 'b.json'))
    b = json.load(open(out / 'b.json'))
    ghosts = [L for L in b['layers'] if '-smear' in L['nm']]
    assert ghosts and all(L['op'] - L['ip'] <= 3 and L['st'] >= 1 for L in ghosts)
    sm = json.load(open(out / 'b.smear.json'))
    runs = {}
    for s in sm['smears']:
        runs.setdefault(s['part'], []).append(s['frame'])
    assert all(len(v) <= 6 for v in runs.values()), 'smears are 1-2 frame cheats'
    run(os.path.join(T, 'beats.py'), '--rig', BIRD, '--parts', pk, '--out', str(out / 'g'), '--name', 's')
    run(os.path.join(T, 'expressions.py'), '--rig', BIRD, '--graph', str(out / 'g' / 'graph.json'), '--lottie', str(out / 'g' / 's.json'),
        '--lottie-out', str(out / 'face.json'), '--out', str(out / 'f'))
    at = json.load(open(out / 'f' / 'expressions.json'))
    assert len(at['eyes']) == 2 and set(at['variants']) >= {'neutral', 'squint', 'joy', 'shock', 'blink', 'smug'}
    cuts = [c['expression'] for c in json.load(open(out / 'f' / 'cuts.json'))]
    assert 'joy' in cuts and 'blink' in cuts
    face = json.load(open(out / 'face.json'))
    head = next(L for L in face['layers'] if L['nm'] == 'head')
    assert any(g['nm'].startswith('expression-') for g in head['shapes'])


# ---------- 6. critic ----------
def test_critic_finds_the_flaws_and_fix_raises_the_score(world_):
    tmp, c, m = world_
    raw = tmp / 'raw'
    run(os.path.join(T, 'retarget.py'), '--src-rig', BIRD, '--motion', m, '--rig', c, '--no-pin', '--no-clearance', '--out', str(raw))
    out = tmp / 'cr'
    run(os.path.join(T, 'critic.py'), '--rig', c, '--parts', str(raw / 'parts-keys.json'), '--fix', '--out', str(out))
    f = json.load(open(out / 'findings.json'))
    first = f['history'][0]
    assert first['score'] < 60
    assert f['score'] >= 85, f['history']
    checks0 = (out / 'critique.md').read_text()
    assert (out / 'critic-sheet.png').exists() and 'vision model' in checks0
    assert 'Geometry already found' in (out / 'critic-prompt.md').read_text()


# ---------- new: spec, reduced motion, slim ----------
def test_motion_spec_reduce_motion_and_lottie_slim(tmp_path):
    out = tmp_path
    run(os.path.join(T, 'dna.py'), 'apply', 'celebrate/streak', '--rig', BIRD, '--out', str(out / 's'))
    pk = str(out / 's' / 'parts-keys.json')
    run(os.path.join(T, 'motion_spec.py'), '--parts', pk, '--name', 'Streak', '--out', str(out / 'spec'))
    page = (out / 'spec' / 'spec.html').read_text()
    for needle in ('cubic-bezier', 'CAMediaTimingFunction', 'CubicBezierEasing', 'Easing.bezier', 'PathInterpolator'):
        assert needle in page
    from motion_spec import spring_numbers
    s = spring_numbers(300, 20)
    assert 0.5 < s['damping_ratio'] < 0.65 and s['overshoot_pct'] > 5
    run(os.path.join(T, 'reduce_motion.py'), '--rig', BIRD, '--parts', pk, '--out', str(out / 'red'))
    au = json.load(open(out / 'red' / 'audit.json'))
    assert {'travel', 'spin'} <= {f['check'] for f in au['findings']}
    run(os.path.join(T, 'reduce_motion.py'), '--rig', BIRD, '--parts', str(out / 'red' / 'reduced.parts-keys.json'), '--out', str(out / 'red2'))
    assert not json.load(open(out / 'red2' / 'audit.json'))['findings'], 'the reduced variant passes its own audit'
    # baked Lottie (a key every frame) -> slim
    from alive_core import sample_frames
    rig, keys = load_json(BIRD), load_json(pk)
    fr = sample_frames(rig, keys, 30)
    baked = {}
    for p in rig['parts']:
        n = p['name']
        root = not p.get('parent')
        ks = []
        for i, f in enumerate(fr):
            q = f[n]
            k = {'t': round(i / 30, 4), 's': q['s'], 'sx': q['sx'], 'sy': q['sy']}
            k.update({'x': q['x'], 'y': q['y'], 'rot': q['rot']} if root else {'rot_local': q['rot']})
            ks.append(k)
        baked[n] = {'parent': p.get('parent'), 'pivot': p['pivot'], 'keys': ks}
    save_json(str(out / 'baked.json'), baked)
    run(os.path.join(T, 'export_lottie.py'), '--rig', BIRD, '--parts', str(out / 'baked.json'), '--out', str(out / 'baked.lottie.json'))
    import lottie_slim
    st = lottie_slim.main(['slim', str(out / 'baked.lottie.json'), '--out', str(out / 'min.json')])
    assert st['bytes_after'] < 0.6 * st['bytes_before'] and st['keys_after'] < 0.4 * st['keys_before']
    assert st['worst_rel_error'] <= 0.0045
    # same motion: sample both at every frame
    A, B = json.load(open(out / 'baked.lottie.json')), json.load(open(out / 'min.json'))
    for La, Lb in zip(A['layers'], B['layers']):
        for name in ('r', 'p', 's'):
            pa, pb = La['ks'][name], Lb['ks'][name]
            if pa.get('a') == 1 and pb.get('a') == 1:
                va = lottie_slim.sample_prop(pa, 0, A['op'] - 1)
                vb = lottie_slim.sample_prop(pb, 0, A['op'] - 1)
                rng = np.ptp(va, axis=0).max() or 1
                assert np.abs(va - vb).max() / rng < 0.02
    bad = {'layers': [{'nm': 'glowy', 'ef': [{'ty': 5}], 'bm': 3, 'ddd': 1, 'ks': {}}], 'op': 30, 'fr': 30, 'ip': 0}
    found = {n for n, _, _ in lottie_slim.lint(bad, 1000)}
    assert {'effects', 'blend mode', '3D layer'} <= found


# ---------- 7. drawing kit, styles, still photos ----------
def test_art_qc_and_styles(tmp_path):
    rig = load_json(BIRD)
    p = tmp_path / 'bird.png'
    render(rig, pose_at(rig, {}, 0)).save(p)
    import art_qc
    res = art_qc.main([str(p), '--out', str(tmp_path / 'qc')])
    assert res['score'] >= 75 and res['silhouette']['pass']
    # a low-contrast, glossy blob fails value and plastic
    im = Image.new('RGB', (300, 300), (200, 200, 205))
    arr = np.asarray(im).astype(float).copy()
    yy, xx = np.mgrid[0:300, 0:300]
    disk = (xx - 150) ** 2 + (yy - 150) ** 2 < 100 ** 2
    shade = np.clip(1.25 - np.hypot(xx - 120, yy - 110) / 140, 0, 1)
    arr[disk] = (np.stack([shade * 240 + 10] * 3, -1))[disk] * [1, 1, 1.02]
    Image.fromarray(arr.clip(0, 255).astype(np.uint8)).save(tmp_path / 'blob.png')
    bad = art_qc.main([str(tmp_path / 'blob.png'), '--out', str(tmp_path / 'qc2')])
    assert not bad['plastic']['pass'] or not bad['value']['pass']
    fr = tmp_path / 'frames'
    fr.mkdir()
    keys = load_json(os.path.join(R, 'examples', 'bird', 'bird-flap.parts-keys.json'))
    for i in range(6):
        render(rig, pose_at(rig, keys, i / 10), scale=0.3).convert('RGB').save(fr / f'f_{i:04d}.png')
    run(os.path.join(T, 'stylize.py'), str(fr), '--style', 'all', '--out', str(tmp_path / 'st'), '--sheet', str(tmp_path / 'sheet.png'))
    import stylize
    for n in stylize.STYLES:
        files = sorted((tmp_path / 'st' / n).glob('*.png'))
        assert len(files) == 6, n
    # stepped styles hold frames (on twos / 12 fps)
    cut = [np.asarray(Image.open(f)) for f in sorted((tmp_path / 'st' / 'cutout').glob('*.png'))]
    assert np.array_equal(cut[0], cut[1])


def test_animate_photo_moves_an_object_and_loops_a_region(tmp_path):
    im = Image.new('RGB', (320, 180), (150, 190, 230))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 120, 320, 180], fill=(90, 140, 70))
    d.rectangle([40, 90, 150, 123], fill=(200, 40, 40))
    d.rectangle([0, 140, 320, 180], fill=(60, 110, 170))
    p = tmp_path / 'photo.png'
    im.save(p)
    out = tmp_path / 'move'
    run(os.path.join(T, 'animate_photo.py'), str(p), '--action', 'move', '--box', '35,85,122,42', '--to', '120,0', '--seconds', '1', '--fps', '12', '--out', str(out))
    f0, f9 = np.asarray(Image.open(out / 'f_0000.png')), np.asarray(Image.open(out / 'f_0009.png'))
    red = lambda a: np.nonzero(((a[..., 0] > 160) & (a[..., 1] < 90)).any(0))[0]  # noqa: E731
    assert red(f9).mean() - red(f0).mean() > 70, 'the object moved right'
    mask = np.asarray(Image.open(out / 'mask.png')) > 127
    assert mask[100:115, 60:130].mean() > 0.8
    out2 = tmp_path / 'flow'
    run(os.path.join(T, 'animate_photo.py'), str(p), '--action', 'flow', '--rect', '0,140,320,40', '--flow', '20,0', '--seconds', '1', '--fps', '12', '--out', str(out2))
    a, b = np.asarray(Image.open(out2 / 'f_0000.png')).astype(int), np.asarray(Image.open(out2 / 'f_0006.png')).astype(int)
    assert np.abs(a[:100] - b[:100]).max() < 3, 'outside the region nothing moves'


# ---------- research-driven: inertialization, inbetweening, follow-through ----------
def test_inertialize_is_continuous_and_settles_on_the_new_motion(tmp_path):
    for k in ('gesture/wave', 'feedback/tap_react'):
        run(os.path.join(T, 'dna.py'), 'apply', k, '--rig', BIRD, '--out', str(tmp_path / k.split('/')[1]))
    out = tmp_path / 'in'
    run(os.path.join(T, 'inertialize.py'), '--rig', BIRD, '--a', str(tmp_path / 'wave' / 'parts-keys.json'), '--b', str(tmp_path / 'tap_react' / 'parts-keys.json'),
        '--at', '0.5', '--out', str(out))
    rig, pk = load_json(BIRD), load_json(out / 'parts-keys.json')
    A = load_json(tmp_path / 'wave' / 'parts-keys.json')
    B = load_json(tmp_path / 'tap_react' / 'parts-keys.json')
    a = [pose_at(rig, pk, i / 30)['armL']['rot'] for i in range(10, 30)]
    assert max(abs(x - y) for x, y in zip(a, a[1:])) < 12, 'no pop at the switch'
    assert abs(pose_at(rig, pk, 15 / 30)['armL']['rot'] - pose_at(rig, A, 0.5)['armL']['rot']) < 2
    end = duration(pk)
    assert abs(pose_at(rig, pk, end)['armL']['rot'] - pose_at(rig, B, duration(B))['armL']['rot']) < 1.5, 'ends on the new motion'
    from inertialize import decay
    assert abs(decay(10, 0, 0.1, 0.1) - 10 * math.exp(-math.log(2) * 2) * (1 + math.log(2) * 2)) < 1e-6


def test_inbetween_strip_doubles_frames_and_inbetween_lies_between(tmp_path):
    W = 128
    strip = Image.new('RGBA', (W * 2, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(strip)
    d.ellipse([20, 40, 60, 80], fill=(220, 80, 60, 255))
    d.ellipse([W + 60, 40, W + 100, 80], fill=(220, 80, 60, 255))
    p = tmp_path / 's.png'
    strip.save(p)
    out = tmp_path / 's2.png'
    run(os.path.join(T, 'inbetween.py'), 'strip', str(p), '--frames', '2', '--insert', '1', '--out', str(out))
    s2 = np.asarray(Image.open(out))
    assert s2.shape[1] == W * 3
    mid = s2[:, W:2 * W, 3] > 128
    xs = np.nonzero(mid.any(0))[0]
    assert 50 < xs.mean() < 70, xs.mean()
    assert mid.sum() > 0.7 * (np.pi * 20 ** 2), 'one ball, not two ghosts'


def test_secondary_motion_adds_lag_and_settles(world_):
    tmp, c, m = world_
    run(os.path.join(T, 'dna.py'), 'apply', 'locomotion/hop', '--rig', c, '--out', str(tmp / 'h'))
    out = tmp / 'sec'
    run(os.path.join(T, 'secondary.py'), '--rig', c, '--parts', str(tmp / 'h' / 'parts-keys.json'), '--out', str(out))
    rig = load_json(c)
    a, b = load_json(tmp / 'h' / 'parts-keys.json'), load_json(out / 'parts-keys.json')
    d = np.array([pose_at(rig, b, i / 30)['tail']['rot'] - pose_at(rig, a, i / 30)['tail']['rot'] for i in range(25)])
    assert np.ptp(d) > 8 and np.abs(np.diff(d, 2)).max() < 8, 'a smooth swing, not jitter'
