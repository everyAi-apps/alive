"""Tests for the 1.4 tools: ik (foot planting), dna_match + engine/matcher.js (motion matching),
engine/dna.js inertialized interrupts, pose_video (keypoints -> rig angles, One Euro).
Run: python3 -m pytest tests -q"""
import json, math, os, subprocess, sys
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'tools'))
sys.path.insert(0, os.path.dirname(__file__))
BIRD = os.path.join(R, 'examples', 'bird', 'rig.json')

import _legrig  # noqa: E402
from alive_core import duration, load_json, pose_at, save_json, DEFAULT  # noqa: E402
import ik, dna_match, pose_video  # noqa: E402


def test_ik_reach_and_plant(tmp_path):
    rig = _legrig.rig()
    pose = {p['name']: dict(DEFAULT) for p in rig['parts']}
    for tgt in [(300, 450), (240, 470), (290, 420)]:
        assert ik.solve(rig, pose, 'legL', 'legL-2', tgt) < 0.01
    # body slides 40 px and sinks 20 px: unplanted feet slide 40 px; planted ones stay put
    save_json(tmp_path / 'r.json', rig)
    save_json(tmp_path / 'k.json', _legrig.slide())
    rows = ik.main(['plant', '--rig', str(tmp_path / 'r.json'), '--parts', str(tmp_path / 'k.json'), '--floor', '480', '--tol', '0.3', '--out', str(tmp_path / 'o')])
    assert all(r['slide_before'] > 35 and r['slide_after'] < 0.5 for r in rows)
    pk = load_json(tmp_path / 'o' / 'parts-keys.json')
    xs = [ik.joints(rig, pose_at(rig, pk, i / 30), 'legL', 'legL-2')[2][0] for i in range(31)]
    assert max(xs) - min(xs) < 2.0          # still planted after keys are simplified


def test_ik_reports_single_bone_legs(tmp_path):
    out = tmp_path / 'b'
    save_json(tmp_path / 'k.json', {'body': {'parent': None, 'pivot': [299, 518], 'keys': [{'t': 0, 'x': 0, 'y': 0, 'rot': 0, 's': 1}, {'t': 1, 'x': 30, 'y': 0, 'rot': 0, 's': 1}]}})
    ik.main(['plant', '--rig', BIRD, '--parts', str(tmp_path / 'k.json'), '--out', str(out)])
    assert 'legL: single bone' in open(out / 'report.md').read()


def test_motion_matching_and_js_parity(tmp_path):
    rig = load_json(BIRD)
    db = dna_match.build(rig)
    script = dna_match.parse_script('0:mood/sleepy_yawn,0.6:feedback/tap_react@1.3,1.2:celebrate,1.5:hop')
    frames, sw = dna_match.run(db, script)
    assert [s['clip'] for s in sw if s['why'] == 'intent'] == ['mood/sleepy_yawn', 'feedback/tap_react', 'celebrate/streak', 'locomotion/hop']
    assert sw[1]['intensity'] == 1.4 and sw[-1]['clip'] == 'idle'
    # no pop: the biggest one-frame jump at a switch is no bigger than the biggest inside the clips
    def step(a, b):
        return max(abs(a[n][k] - b[n][k]) / (45 if k == 'rot' else 40 if k in ('x', 'y') else 0.25) for n in a for k in a[n])
    steps = [step(frames[i], frames[i + 1]) for i in range(len(frames) - 1)]
    at = [int(round(s['t'] * 30)) for s in sw if s['t'] > 0]
    inside = max(st for i, st in enumerate(steps) if all(abs(i - a) > 2 for a in at))
    assert max(steps[a - 1] for a in at) <= inside * 1.05
    js = r"""
const fs=require('fs');const M=require(process.argv[1]+'/engine/matcher.js');
const rig=JSON.parse(fs.readFileSync(process.argv[2]));const rec={};
for(const g of fs.readdirSync(process.argv[1]+'/dna'))for(const f of fs.readdirSync(process.argv[1]+'/dna/'+g))rec[g+'/'+f.slice(0,-5)]=JSON.parse(fs.readFileSync(process.argv[1]+'/dna/'+g+'/'+f));
const r=M.run(M.build(rig,rec),[[0,'mood/sleepy_yawn'],[0.6,'feedback/tap_react',1.3],[1.2,'celebrate'],[1.5,'hop']]);
console.log(JSON.stringify({sw:r.switches,last:r.frames[40]}));"""
    o = json.loads(subprocess.run(['node', '-e', js, R, BIRD], check=True, capture_output=True, text=True).stdout)
    assert [(s['clip'], s['frame'], s['intensity']) for s in o['sw']] == [(s['clip'], s['frame'], s['intensity']) for s in sw]
    assert max(abs(o['last'][n][k] - frames[40][n][k]) for n in frames[40] for k in frames[40][n]) < 0.01


def test_dna_js_interrupt_is_continuous():
    js = r"""
const D=require(process.argv[1]+'/engine/dna.js');const fs=require('fs');
const rig=JSON.parse(fs.readFileSync(process.argv[2]));
let cb=null, now=0; globalThis.requestAnimationFrame=f=>{cb=f;return 1};globalThis.cancelAnimationFrame=()=>{};
globalThis.performance={now:()=>now};globalThis.CSS={escape:s=>s};
const svg={querySelector:()=>({setAttribute(){}})};
const tick=()=>{now+=1000/60;cb(now)};
const A=JSON.parse(fs.readFileSync(process.argv[1]+'/dna/celebrate/streak.json')), B=JSON.parse(fs.readFileSync(process.argv[1]+'/dna/feedback/shake_no.json'));
const rows=[];for(const blend of [0.1,0]){const ch=D.character(svg,rig,{reduce:false});
 ch.play(A,{intensity:1.3});for(let i=0;i<14;i++)tick();const before=JSON.parse(JSON.stringify(ch.pose));
 ch.play(B,{intensity:1,blend});tick();const after=ch.pose;let d=0;
 for(const n in after)d=Math.max(d,Math.abs(after[n].rot-before[n].rot)+Math.abs(after[n].y-before[n].y));rows.push(d);ch.stop();}
console.log(JSON.stringify(rows));"""
    blended, cut = json.loads(subprocess.run(['node', '-e', js, R, BIRD], check=True, capture_output=True, text=True).stdout)
    assert cut > 10 and blended < cut * 0.25


def test_pose_video_keypoints_to_rig(tmp_path):
    rig = _legrig.rig()

    def person(lean, thigh, shin, dx=0):
        hip = np.array([500.0 + dx, 400.0])
        r = lambda deg, L: np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))]) * L  # noqa: E731
        sh = hip + r(-90 + lean, 100)
        kp = {'left_hip': list(hip + [12, 0]), 'right_hip': list(hip - [12, 0]), 'left_shoulder': list(sh + [15, 0]), 'right_shoulder': list(sh - [15, 0]),
              'nose': list(sh + r(-90 + lean, 40))}
        for s in ('left', 'right'):
            h = np.array(kp[s + '_hip'])
            k = h + r(90 + thigh, 60)
            kp[s + '_knee'], kp[s + '_ankle'] = list(k), list(k + r(90 + shin, 60))
        return kp
    frames = pose_video.from_keypoints(rig, [person(10, 20, 35), person(10, 20, 35, dx=10)], fps=30, smooth=False)
    f = frames[0]
    assert abs(f['body']['rot'] - 10) < 0.5 and abs(f['head']['rot']) < 0.5
    assert abs(f['legL']['rot'] - 10) < 0.5 and abs(f['legL-2']['rot'] - 15) < 0.5
    assert abs(frames[1]['body']['x'] - 10 * 100 / 100) < 0.5     # rig torso 100 px = person torso 100 px
    # One Euro: jitter goes down, a real move still gets through
    jit = [person(10 + (3 if i % 2 else -3), 20, 35) for i in range(40)] + [person(40, 20, 35) for _ in range(20)]
    sm = pose_video.from_keypoints(rig, jit, fps=30)
    assert np.std([x['body']['rot'] for x in sm[10:40]]) < 1.5 and sm[-1]['body']['rot'] > 35
    # low visibility holds the last good angle
    bad = person(10, 60, 35)
    bad['right_knee'] = bad['right_knee'] + [0.1]
    fr = pose_video.from_keypoints(rig, [person(10, 20, 35), bad], smooth=False)
    assert abs(fr[1]['legL']['rot'] - fr[0]['legL']['rot']) < 0.5


def test_spins_stay_whole_turns_at_any_intensity():
    import dna
    rig = load_json(BIRD)
    r = dna.load('celebrate/streak')
    for i, turns in [(0.6, 1), (1.0, 1), (1.3, 1), (1.6, 2)]:
        fr, _, _, _ = dna.apply(r, rig, intensity=i)
        assert abs(fr[-1]['body']['rot'] - 360 * turns) < 1e-6
    js = "const D=require(process.argv[1]+'/engine/dna.js');const fs=require('fs');const rig=JSON.parse(fs.readFileSync(process.argv[2]));" \
         "const r=JSON.parse(fs.readFileSync(process.argv[1]+'/dna/celebrate/streak.json'));console.log(D.poseAt(r,rig,1,{intensity:1.3}).body.rot)"
    assert abs(float(subprocess.run(['node', '-e', js, R, BIRD], check=True, capture_output=True, text=True).stdout) - 360) < 1e-6
