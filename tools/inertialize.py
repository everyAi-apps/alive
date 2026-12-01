#!/usr/bin/env python3
"""Inertialization + pose-matched entry: switch from any motion to any other at any moment with no
pop and no mushy crossfade - the transition technique modern game animation uses (Gears of War /
Bollo GDC 2016-18, motion matching, Holden's "dead blending"), for app characters and state machines.

A crossfade blends two motions for 0.2-0.5 s and both look wrong in between (sliding, floaty).
Inertialization plays the NEW motion right away and adds the difference (position and velocity)
between the old and new pose as an offset that dies away on a critically damped spring: the body
keeps its momentum for a few frames, then is fully on the new motion. Before that, pose matching
picks the best frame of the new clip to enter at (closest pose and velocity), the core idea of
motion matching, so even the offset is small.

  python3 tools/inertialize.py --rig rig.json --a idle.parts-keys.json --b tap.parts-keys.json --at 1.37 --out mixed/
  python3 tools/inertialize.py ... --halflife 0.08 --no-match         (enter B at its start)
Outputs mixed parts-keys.json (A until --at, then B with the decaying offset) and report.md
(entry frame chosen, pose distance, offsets). engine/inertia.js does the same live.
"""
import argparse, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import PROPS, duration, head_units, load_json, pose_at, save_json, write_keys  # noqa: E402

WEIGHT = {'x': 1.0, 'y': 1.0, 'rot': 1.0, 's': 60.0, 'sx': 60.0, 'sy': 60.0}


def decay(x0, v0, halflife, t):
    """Critically damped spring decay of an offset x0 with velocity v0 (Holden 2021)."""
    y = 4 * math.log(2) / max(1e-4, halflife) / 2
    j1 = v0 + x0 * y
    e = math.exp(-y * t)
    return e * (x0 + j1 * t)


def pose_vec(rig, pose, hu):
    v = []
    for p in rig['parts']:
        q = pose[p['name']]
        for k in PROPS:
            w = WEIGHT[k] * (1 / hu * 30 if k in ('x', 'y') else 1)
            v.append(q[k] * w)
    return np.array(v)


def best_entry(rig, pk_b, pose_a, pose_a_prev, fps, search=None):
    hu = head_units(rig)
    dur = duration(pk_b)
    n = max(2, int(round(dur * fps)) + 1)
    end = n - 2 if search is None else min(n - 2, int(search * fps))
    va = pose_vec(rig, pose_a, hu)
    vela = va - pose_vec(rig, pose_a_prev, hu)
    best = (1e18, 0)
    prev = pose_vec(rig, pose_at(rig, pk_b, 0), hu)
    for i in range(1, end + 1):
        cur = pose_vec(rig, pose_at(rig, pk_b, i / fps), hu)
        cost = np.linalg.norm(cur - va) + 0.5 * np.linalg.norm((cur - prev) - vela) * 3
        if cost < best[0]:
            best = (cost, i)
        prev = cur
    first = pose_vec(rig, pose_at(rig, pk_b, 0), hu)
    c0 = np.linalg.norm(first - va)
    if c0 <= best[0]:
        return 0, float(c0)
    return best[1] - 0, float(best[0])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--a', required=True, help='motion playing now')
    ap.add_argument('--b', required=True, help='motion to switch to')
    ap.add_argument('--at', type=float, required=True, help='switch time in A (s)')
    ap.add_argument('--halflife', type=float, default=0.1, help='how long the leftover takes to halve (s)')
    ap.add_argument('--no-match', action='store_true')
    ap.add_argument('--search', type=float, default=0.5, help='search only the first N seconds of B for the entry')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig, A, B = load_json(o.rig), load_json(o.a), load_json(o.b)
    fps = o.fps
    na = int(round(o.at * fps))
    pa = pose_at(rig, A, na / fps)
    pa_prev = pose_at(rig, A, max(0, na - 1) / fps)
    entry, cost = (0, 0.0) if o.no_match else best_entry(rig, B, pa, pa_prev, fps, o.search)
    nb = int(round(duration(B) * fps)) + 1
    pb0, pb1 = pose_at(rig, B, entry / fps), pose_at(rig, B, (entry + 1) / fps)
    frames = [pose_at(rig, A, i / fps) for i in range(na + 1)]
    offs = {}
    for p in rig['parts']:
        n = p['name']
        for k in PROPS:
            x0 = pa[n][k] - pb0[n][k]
            v0 = ((pa[n][k] - pa_prev[n][k]) - (pb1[n][k] - pb0[n][k])) * fps
            offs[(n, k)] = (x0, v0)
    biggest = max(offs.items(), key=lambda kv: abs(kv[1][0]) * (1 if kv[0][1] in ('x', 'y', 'rot') else 100))
    for j in range(1, nb - entry):
        t = j / fps
        pb = pose_at(rig, B, (entry + j) / fps)
        f = {}
        for p in rig['parts']:
            n = p['name']
            q = {}
            for k in PROPS:
                x0, v0 = offs[(n, k)]
                q[k] = pb[n][k] + decay(x0, v0, o.halflife, t)
            f[n] = q
        frames.append(f)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'parts-keys.json'), write_keys(rig, frames, fps, tol=0.002))
    md = ['# Inertialized transition', '', f'A until {na / fps:.3f} s (frame {na}), then B from frame {entry} ({entry / fps:.3f} s)'
          + (' chosen by pose matching' if not o.no_match and entry else ''), f'Pose distance at the switch: {cost:.2f}.',
          f'Largest offset: {biggest[0][0]}.{biggest[0][1]} = {biggest[1][0]:.2f} (velocity {biggest[1][1]:.1f}/s), decays with half-life {o.halflife:.3f} s '
          f'(gone to 5% in about {o.halflife * 4.3:.2f} s).', '', 'No crossfade: B plays at full weight from the first frame; only the leftover momentum fades.']
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return entry


if __name__ == '__main__':
    main()
