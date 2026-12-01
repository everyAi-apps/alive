#!/usr/bin/env python3
"""Motion matching over Motion DNA: ask for an intent ("celebrate", "feedback/nod_yes", "hop"),
and the character picks the clip AND the frame inside it that best continues what it is doing now,
then blends in with inertialization. No state machine to draw, no transitions to author.

This is the game-industry technique (Clavet, "Motion Matching", GDC 2016; Ubisoft's Learned Motion
Matching 2020; Holden's dead blending 2023) cut down to app characters:

  database   every DNA recipe on YOUR rig, at several intensities, sampled per frame. Each frame has
             a feature vector: the pose (root height, every angle, squash) and its velocity.
  search     when the intent changes, every frame in the first half of every clip that matches the
             intent is scored against the current pose + velocity; the cheapest wins (later entry
             points cost a little more so clips usually start near their beginning)
  blend      the jump is inertialized: the old-minus-new difference in value and velocity decays on
             a critically damped spring (halflife 0.1 s), so there is no pop and no floaty crossfade
  idle       when a clip ends with no new intent, the character settles back to rest the same way

  python3 tools/dna_match.py run --rig rig.json --script "0:mood/sleepy_yawn,0.6:feedback/tap_react@1.3,1.2:celebrate" --out mm/
  python3 tools/dna_match.py db --rig rig.json --out db-summary.md
Writes parts-keys.json (export with export_lottie/export_code) and timeline.md (every switch: when,
which clip, which frame it entered at, the match cost). engine/matcher.js is the same controller
live in a browser / React Native (built from the same recipes with engine/dna.js; same choices).
"""
import argparse, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import PROPS, head_units, load_json, save_json, write_keys  # noqa: E402
import dna  # noqa: E402

INTENSITIES = (0.6, 1.0, 1.4)


def features(rig, frames, hu):
    """Pose (root x dropped: where it stands doesn't matter, how it moves does) + velocity."""
    names = [p['name'] for p in rig['parts']]
    rows = []
    for f in frames:
        v = []
        for n in names:
            q = f[n]
            v += [q['y'] / hu * 4, q['rot'] / 45, (q['s'] - 1) * 4, (q['sx'] - 1) * 4, (q['sy'] - 1) * 4]
        rows.append(v)
    P = np.array(rows, float)
    xs = np.array([[f[n]['x'] / hu * 4 for n in names] for f in frames], float)
    full = np.concatenate([P, xs], 1)
    V = np.diff(full, axis=0, prepend=full[:1]) * 3
    if len(V) > 1:
        V[0] = V[1]
    return np.concatenate([P, V], 1)


def rest(rig):
    return {p['name']: {k: (1.0 if k in ('s', 'sx', 'sy') else 0.0) for k in PROPS} for p in rig['parts']}


def build(rig, names=None, intensities=INTENSITIES, fps=30):
    hu = head_units(rig)
    names = names or sorted(dna.recipes())
    clips = [{'name': 'idle', 'group': 'idle', 'intensity': 1.0, 'frames': [rest(rig)]}]
    for nm in names:
        r = dna.load(nm)
        for i in intensities:
            fr, _, _, _ = dna.apply(r, rig, intensity=i, fps=fps)
            clips.append({'name': nm, 'group': nm.split('/')[0], 'intensity': i, 'frames': fr})
    for c in clips:
        c['feat'] = features(rig, c['frames'], hu)
    return {'rig': rig, 'fps': fps, 'clips': clips}


def matches(c, intent):
    return intent in (c['name'], c['group'], c['name'].split('/')[-1])


def decay(x0, v0, hl, t):
    y = 4 * math.log(2) / max(1e-4, hl) / 2
    return math.exp(-y * t) * (x0 + (v0 + x0 * y) * t)


class Controller:
    def __init__(self, db, halflife=0.1):
        self.db, self.hl, self.fps = db, halflife, db['fps']
        self.rig = db['rig']
        self.hu = head_units(self.rig)
        self.ci, self.fi = 0, 0
        self.off, self.t_off = {}, 0.0
        self.out = self.prev = rest(self.rig)
        self.switches = []
        self.t = 0.0

    def search(self, intent, intensity=None):
        cand = [i for i, c in enumerate(self.db['clips']) if matches(c, intent)]
        if not cand:
            raise KeyError('no clip for intent %r' % intent)
        if intensity is not None:
            best_i = min(abs(self.db['clips'][i]['intensity'] - intensity) for i in cand)
            cand = [i for i in cand if abs(self.db['clips'][i]['intensity'] - intensity) < best_i + 1e-6]
        cur = features(self.rig, [self.prev, self.out], self.hu)[1]
        best = None
        for i in cand:
            F = self.db['clips'][i]['feat']
            m = max(1, (len(F) - 1) // 2)
            cost = np.linalg.norm(F[:m] - cur, axis=1) + 0.08 * np.arange(m)
            j = int(np.argmin(cost))
            if best is None or cost[j] < best[0] - 1e-9:
                best = (float(cost[j]), i, j)
        return best

    def jump(self, ci, fi, cost, why):
        fr = self.db['clips'][ci]['frames']
        dst = fr[fi]
        dprev = fr[fi - 1] if fi > 0 else (fr[1] if len(fr) > 1 else fr[0])
        sgn = 1 if fi > 0 else -1
        self.off = {}
        for n, q in dst.items():
            for k in PROPS:
                x0 = self.out[n][k] - q[k]
                if k == 'rot':
                    x0 = (x0 + 180) % 360 - 180   # a finished spin (360) is the same pose as 0: don't unwind it
                v_src = (self.out[n][k] - self.prev[n][k]) * self.fps
                v_dst = sgn * (q[k] - dprev[n][k]) * self.fps if len(fr) > 1 else 0.0
                if abs(x0) > 1e-9 or abs(v_src - v_dst) > 1e-9:
                    self.off[(n, k)] = (x0, v_src - v_dst)
        self.t_off = 0.0
        self.ci, self.fi = ci, fi
        c = self.db['clips'][ci]
        self.switches.append({'t': round(self.t, 4), 'clip': c['name'], 'intensity': c['intensity'], 'frame': fi, 'cost': round(cost, 4), 'why': why})

    def want(self, intent, intensity=None):
        cost, ci, fi = self.search(intent, intensity)
        self.jump(ci, fi, cost, 'intent')

    def step(self):
        """Return the blended pose for this frame, then advance."""
        clip = self.db['clips'][self.ci]
        if self.fi >= len(clip['frames']):
            if self.ci != 0:
                self.jump(0, 0, 0.0, 'ended')
            else:
                self.fi = 0
            clip = self.db['clips'][self.ci]
        base = clip['frames'][self.fi]
        pose = {n: dict(q) for n, q in base.items()}
        for (n, k), (x0, v0) in self.off.items():
            pose[n][k] += decay(x0, v0, self.hl, self.t_off)
        self.t_off += 1.0 / self.fps
        self.fi += 1
        self.prev, self.out = self.out, pose
        self.t += 1.0 / self.fps
        return pose


def parse_script(s):
    out = []
    for item in [x for x in s.split(',') if x.strip()]:
        t, rest_ = item.split(':', 1)
        inten = None
        if '@' in rest_:
            rest_, inten = rest_.split('@')
            inten = float(inten)
        out.append((float(t), rest_.strip(), inten))
    return sorted(out)


def run(db, script, dur=None, halflife=0.1):
    ctl = Controller(db, halflife)
    fps = db['fps']
    if dur is None:
        last = script[-1] if script else (0, None, None)
        longest = max(len(c['frames']) for c in db['clips']) / fps
        dur = last[0] + longest + 0.5
    n = int(round(dur * fps)) + 1
    frames, si = [], 0
    for k in range(n):
        t = k / fps
        while si < len(script) and script[si][0] <= t + 1e-9:
            ctl.want(script[si][1], script[si][2])
            si += 1
        frames.append(ctl.step())
    return frames, ctl.switches


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--rig', required=True)
    r.add_argument('--script', required=True, help='"t:intent[@intensity],..." e.g. "0:hop,0.5:celebrate@1.3"')
    r.add_argument('--recipes', default='', help='limit the database (comma list); default every DNA recipe')
    r.add_argument('--halflife', type=float, default=0.1)
    r.add_argument('--fps', type=float, default=30)
    r.add_argument('--out', required=True)
    d = sub.add_parser('db')
    d.add_argument('--rig', required=True)
    d.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig = load_json(o.rig)
    if o.cmd == 'db':
        db = build(rig)
        md = ['# Motion database', '', '%d clips, %d frames' % (len(db['clips']), sum(len(c['frames']) for c in db['clips'])), '']
        md += ['- %s @%.1f: %d frames' % (c['name'], c['intensity'], len(c['frames'])) for c in db['clips']]
        open(o.out, 'w').write('\n'.join(md) + '\n')
        print(md[2])
        return db
    db = build(rig, [x for x in o.recipes.split(',') if x] or None, fps=o.fps)
    frames, sw = run(db, parse_script(o.script), halflife=o.halflife)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'parts-keys.json'), write_keys(rig, frames, o.fps, tol=0.002))
    md = ['# Motion matching timeline', '', '| time | clip | intensity | entered at frame | cost | why |', '|---|---|---|---|---|---|']
    md += ['| %.2f s | %s | %.1f | %d | %.3f | %s |' % (s['t'], s['clip'], s['intensity'], s['frame'], s['cost'], s['why']) for s in sw]
    open(os.path.join(o.out, 'timeline.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return frames, sw


if __name__ == '__main__':
    main()
