#!/usr/bin/env python3
"""Beat graph: turn one copied clip into an interactive character that never freezes.

A celebration in a real app is not one clip: it is entry -> anticipation -> action -> settle ->
idle (waiting for you) -> reaction when tapped -> idle again. This tool:

  1. Measures how much the whole character moves every frame and cuts the clip where it comes to
     rest (velocity near zero, pose settled) into beats, labelled anticipation, action (the
     biggest one), settle, and the apex (where the action peaks or hangs).
  2. Synthesises an idle loop from the final pose so the character is never a statue: breathing
     with volume kept (sy up while sx narrows), a head that drifts, limbs, ears and tails that
     sway a few frames behind it. Every period divides the loop, so it loops seamlessly.
  3. Writes one timeline (clip + idle) with named segments and exports it as:
       - graph.json: nodes, segments (seconds and frames), events, transitions
       - <name>.json: Lottie with markers (intro, action, settle, idle, react)
       - <name>.lottie: dotLottie 2 package with a state machine (intro plays once, then the idle
         loops; a tap fires the reaction and returns to idle) - plays in dotLottie players
       - useBeatGraph.ts: the same graph as a React Native / web hook (Reanimated or any clock)
       - rive-plan.md: the states, segments and inputs to build in Rive's editor
  4. report.md with every beat, its timing and what was synthesised.

  python3 tools/beats.py --rig rig.json --parts celebrate.parts-keys.json --out graph/ --name celebrate
  python3 tools/beats.py ... --idle 4.0 --rest 0.1 --no-react
"""
import argparse, json, math, os, subprocess, sys, zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import (PROPS, apply, depth_order, duration, load_json, part_points, parts_by_name, pose_at,  # noqa: E402
                        save_json, world, write_keys)
from retarget import role  # noqa: E402

T = os.path.dirname(os.path.abspath(__file__))


def energy(rig, frames, fps):
    """Per-frame movement of the whole character: mean speed of every part's points (px/s)."""
    by = parts_by_name(rig)
    prev, out = None, []
    for f in frames:
        M = world(rig, f)
        pts = np.concatenate([apply(M[n], part_points(p)) for n, p in by.items() if p['shapes']])
        out.append(0.0 if prev is None else float(np.linalg.norm(pts - prev, axis=1).mean() * fps))
        prev = pts
    out[0] = out[1] if len(out) > 1 else 0.0
    return np.array(out)


def segments(e, fps, rest_frac):
    """Cut where the character rests. Returns list of (start, end) frame indices and the rest mask."""
    k = max(1, int(fps * 0.05))
    sm = np.convolve(e, np.ones(2 * k + 1) / (2 * k + 1), mode='same')
    thr = max(sm.max() * rest_frac, 1e-6)
    rest = sm < thr
    cuts = [0]
    i = 0
    n = len(sm)
    while i < n:
        if rest[i]:
            j = i
            while j + 1 < n and rest[j + 1]:
                j += 1
            mid = (i + j) // 2
            if 0 < mid < n - 1:
                cuts.append(mid)
            i = j + 1
        else:
            i += 1
    cuts.append(n - 1)
    cuts = sorted(set(cuts))
    segs = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a >= 2]
    # also split a long moving stretch at its deepest slowdown (a velocity zero crossing between two moves)
    out = []
    for a, b in segs:
        inner = sm[a + 2:b - 2]
        if len(inner) > fps * 0.3:
            m = a + 2 + int(np.argmin(inner))
            if sm[m] < 0.35 * sm[a:b].max() and sm[a:m].max() > thr and sm[m:b].max() > thr:
                out += [(a, m), (m, b)]
                continue
        out.append((a, b))
    return out, rest, sm


def label(segs, sm):
    peak = max(range(len(segs)), key=lambda i: sm[segs[i][0]:segs[i][1] + 1].max())
    names = []
    for i, (a, b) in enumerate(segs):
        if i == peak:
            names.append('action')
        elif i < peak:
            names.append('anticipation' if i == peak - 1 else 'intro')
        else:
            names.append('settle' if i == peak + 1 else 'outro')
    # make names unique
    seen = {}
    for i, n in enumerate(names):
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[i] = f'{n}{seen[n]}'
    return names, peak


def idle_loop(rig, rest_pose, fps, length, seed=7):
    """Seamless idle frames from a rest pose: breathing, drifting head, lagged sway."""
    rng = np.random.default_rng(seed)
    n = int(round(length * fps))
    by = parts_by_name(rig)
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    t = np.arange(n) / fps
    w1 = 2 * math.pi / length          # one breath per loop... (or two)
    breaths = max(1, int(round(length / 3.4)))
    wb = w1 * breaths
    frames = []
    lag = {}
    for nm in depth_order(rig):
        d = 0
        p = by[nm]
        while p.get('parent'):
            d += 1
            p = by[p['parent']]
        lag[nm] = d
    for i in range(n):
        f = {k: dict(v) for k, v in rest_pose.items()}
        b = math.sin(wb * t[i])
        f[root]['sy'] = rest_pose[root].get('sy', 1.0) * (1 + 0.014 * b)
        f[root]['sx'] = rest_pose[root].get('sx', 1.0) * (1 - 0.007 * b)
        for nm in by:
            if nm == root:
                continue
            base, _, _ = role(nm)
            amp = {'head': 1.6, 'tail': 6.0, 'ear': 3.0, 'arm': 2.0, 'wing': 2.5, 'hand': 2.0, 'leg': 0.0}.get(base, 1.0)
            ph = lag[nm] * 0.55 + (0.3 if nm.endswith('R') else 0.0)
            wave = lambda tt: amp * math.sin(w1 * tt - ph) + 0.35 * amp * math.sin(2 * w1 * tt - ph * 1.7)  # noqa: E731
            f[nm]['rot'] = rest_pose[nm]['rot'] + wave(t[i]) - wave(0.0)  # starts exactly on the rest pose, still loops
        frames.append(f)
    return frames


def concat_keys(a, b, offset):
    out = {}
    for n in a:
        ka = a[n]['keys']
        kb = [dict(k, t=round(k['t'] + offset, 4)) for k in b[n]['keys']]
        if kb and ka and abs(kb[0]['t'] - ka[-1]['t']) < 1e-6:
            kb = kb[1:]
        out[n] = dict(a[n], keys=ka + kb)
    return out


def state_machine(name, segs, react, has_intro):
    states = []
    first = 'intro' if has_intro else 'idle'
    if has_intro:
        states.append({'name': 'intro', 'type': 'PlaybackState', 'animation': name, 'autoplay': True, 'loop': False, 'segment': 'intro',
                       'transitions': [{'type': 'Transition', 'toState': 'idle', 'guards': [{'type': 'Event', 'inputName': 'finished'}]}]})
    idle_tr = [{'type': 'Transition', 'toState': 'react', 'guards': [{'type': 'Event', 'inputName': 'tap'}]}] if react else []
    states.append({'name': 'idle', 'type': 'PlaybackState', 'animation': name, 'autoplay': True, 'loop': True, 'segment': 'idle', 'transitions': idle_tr})
    inter = [{'type': 'OnComplete', 'stateName': 'intro', 'actions': [{'type': 'Fire', 'inputName': 'finished'}]}] if has_intro else []
    inputs = [{'type': 'Event', 'name': 'finished'}]
    if react:
        states.append({'name': 'react', 'type': 'PlaybackState', 'animation': name, 'autoplay': True, 'loop': False, 'segment': 'react',
                       'transitions': [{'type': 'Transition', 'toState': 'idle', 'guards': [{'type': 'Event', 'inputName': 'finished'}]}]})
        inter.append({'type': 'PointerDown', 'actions': [{'type': 'Fire', 'inputName': 'tap'}]})
        inter.append({'type': 'OnComplete', 'stateName': 'react', 'actions': [{'type': 'Fire', 'inputName': 'finished'}]})
        inputs.append({'type': 'Event', 'name': 'tap'})
    return {'initial': first, 'states': states, 'interactions': inter, 'inputs': inputs}


HOOK = '''// Generated by Alive tools/beats.py: the beat graph of "{name}" as a hook.
// Drive any player with it: Reanimated (useSharedValue + withTiming on `progress`), lottie-react-native
// (ref.play(from, to)), dotLottie (setSegment), or the web (Web Animations currentTime).
import {{ useCallback, useEffect, useRef, useState }} from 'react';

export const SEGMENTS = {segments} as const;
export type BeatState = keyof typeof SEGMENTS;
export const FPS = {fps};

/** Plays intro once, then loops idle; tap() plays the reaction and returns to idle. */
export function useBeatGraph(play: (fromFrame: number, toFrame: number, loop: boolean, done: () => void) => void, reduceMotion = false) {{
  const [state, setState] = useState<BeatState>({first});
  const busy = useRef(false);
  const go = useCallback((s: BeatState) => {{
    setState(s);
    const seg = SEGMENTS[s];
    const loop = s === 'idle';
    busy.current = !loop;
    play(seg.from, seg.to, loop && !reduceMotion, () => {{ busy.current = false; if (s !== 'idle') go('idle'); }});
  }}, [play, reduceMotion]);
  useEffect(() => {{ go(reduceMotion ? 'idle' : {first}); }}, [go, reduceMotion]);
  const tap = useCallback(() => {{ if ({has_react} && !busy.current && !reduceMotion) go('react' as BeatState); }}, [go, reduceMotion]);
  return {{ state, tap }};
}}
'''


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--parts', required=True)
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--idle', type=float, default=3.4, help='idle loop length in seconds')
    ap.add_argument('--rest', type=float, default=0.08, help='rest threshold as a share of peak movement')
    ap.add_argument('--no-react', action='store_true', help='no tap reaction state')
    ap.add_argument('--name', default='character')
    ap.add_argument('--no-lottie', action='store_true')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)

    rig, pk = load_json(o.rig), load_json(o.parts)
    dur = duration(pk)
    nf = max(3, int(round(dur * o.fps)) + 1)
    frames = [pose_at(rig, pk, i / o.fps) for i in range(nf)]
    e = energy(rig, frames, o.fps)
    segs, rest, sm = segments(e, o.fps, o.rest)
    names, peak = label(segs, sm)
    a, b = segs[peak]
    apex = a + int(np.argmin(sm[a + 1:b])) + 1 if b - a > 3 else (a + b) // 2
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    ys = [f[root]['y'] for f in frames[a:b + 1]]
    if ys and min(ys) < -1:
        apex = a + int(np.argmin(ys))

    # contact events from the root's height (when it leaves and meets the ground)
    ally = [fr[root]['y'] for fr in frames]
    events = {'apex': round(apex / o.fps, 3)}
    if min(ally) < -1:
        ap_i = int(np.argmin(ally))
        to = max([i for i in range(ap_i) if ally[i] >= -1] or [0])
        ld = min([i for i in range(ap_i, nf) if ally[i] >= -1] or [nf - 1])
        events.update({'takeoff': round(to / o.fps, 3), 'land': round(ld / o.fps, 3)})
    else:
        events['land'] = round(segs[peak][1] / o.fps, 3)

    # idle loop from the last pose
    idle = idle_loop(rig, frames[-1], o.fps, o.idle)
    idle.append({k: dict(v) for k, v in idle[0].items()})  # close the loop exactly
    idle_pk = write_keys(rig, idle, o.fps, tol=0.002)
    clip_end = (nf - 1) / o.fps
    full = concat_keys(pk, idle_pk, clip_end)
    total = clip_end + o.idle

    f = lambda s: int(round(s * o.fps))  # noqa: E731
    segdefs = {}
    for nm, (s0, s1) in zip(names, segs):
        segdefs[nm] = {'from': s0, 'to': s1}
    react_from = segs[max(0, peak - 1)][0]
    react_to = segs[min(len(segs) - 1, peak + 1)][1]
    segdefs['intro'] = {'from': 0, 'to': nf - 1}
    segdefs['react'] = {'from': react_from, 'to': react_to}
    segdefs['idle'] = {'from': f(clip_end), 'to': f(total)}
    graph = {
        'name': o.name, 'fps': o.fps, 'duration': round(total, 4),
        'beats': [{'name': nm, 'from': s0, 'to': s1, 'start': round(s0 / o.fps, 3), 'end': round(s1 / o.fps, 3),
                   'peak_speed': round(float(sm[s0:s1 + 1].max()), 1)} for nm, (s0, s1) in zip(names, segs)],
        'apex': {'frame': int(apex), 't': round(apex / o.fps, 3)},
        'segments': segdefs,
        'states': ['intro', 'idle'] + ([] if o.no_react else ['react']),
        'transitions': [{'from': 'intro', 'to': 'idle', 'on': 'finished'}] + ([] if o.no_react else [{'from': 'idle', 'to': 'react', 'on': 'tap'}, {'from': 'react', 'to': 'idle', 'on': 'finished'}]),
        'events': events,
    }
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'graph.json'), graph)
    save_json(os.path.join(o.out, 'timeline.parts-keys.json'), full)

    seg_ts = {k: {'from': v['from'], 'to': v['to']} for k, v in segdefs.items() if k in ('intro', 'idle', 'react')}
    first = "'intro'"
    open(os.path.join(o.out, 'useBeatGraph.ts'), 'w').write(HOOK.format(name=o.name, segments=json.dumps(seg_ts, indent=2), fps=int(o.fps) if o.fps == int(o.fps) else o.fps,
                                                                        first=first, has_react='true' if not o.no_react else 'false'))

    if not o.no_lottie:
        lj = os.path.join(o.out, f'{o.name}.json')
        subprocess.run([sys.executable, os.path.join(T, 'export_lottie.py'), '--rig', o.rig, '--parts', os.path.join(o.out, 'timeline.parts-keys.json'),
                        '--fps', str(o.fps), '--out', lj], check=True, capture_output=True)
        anim = load_json(lj)
        anim['op'] = max(anim.get('op', 0), f(total))
        for L in anim.get('layers', []):
            L['op'] = anim['op']
        anim['markers'] = [{'tm': v['from'], 'cm': k, 'dr': max(1, v['to'] - v['from'])} for k, v in segdefs.items()]
        save_json(lj, anim)
        sm_json = state_machine(o.name, segdefs, not o.no_react, True)
        manifest = {'version': '2', 'generator': 'Alive tools/beats.py', 'animations': [{'id': o.name}],
                    'stateMachines': [{'id': f'{o.name}-graph', 'name': f'{o.name} beat graph'}],
                    'initial': {'stateMachine': f'{o.name}-graph'}}
        with zipfile.ZipFile(os.path.join(o.out, f'{o.name}.lottie'), 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('manifest.json', json.dumps(manifest, indent=1))
            z.writestr(f'a/{o.name}.json', json.dumps(anim))
            z.writestr(f's/{o.name}-graph.json', json.dumps(sm_json, indent=1))
        save_json(os.path.join(o.out, f'{o.name}-graph.statemachine.json'), sm_json)

    plan = [f'# Build "{o.name}" in Rive', '', 'Rive files are made in its editor; import the Lottie (Import > Lottie) or rebuild the rig, then:', '',
            '1. Timelines (one per segment, frames at %g fps):' % o.fps]
    plan += [f'   - {k}: frames {v["from"]}-{v["to"]} ({v["from"] / o.fps:.2f}-{v["to"] / o.fps:.2f} s){" - loop" if k == "idle" else ""}' for k, v in segdefs.items()]
    plan += ['2. State machine: Entry -> intro -> (exit time 100%) -> idle (loop).']
    if not o.no_react:
        plan += ['3. Trigger input `tap`: idle -> react (no exit time) -> idle (exit time 100%).', '4. Listener: Pointer Down on the character fires `tap`.']
    plan += [f'Apex (for a sound or haptic): frame {apex} ({apex / o.fps:.2f} s).']
    open(os.path.join(o.out, 'rive-plan.md'), 'w').write('\n'.join(plan) + '\n')

    md = [f'# Beat graph: {o.name}', '', f'Clip {clip_end:.2f} s at {o.fps:g} fps + idle loop {o.idle:.2f} s (synthesised, seamless).', '',
          '| beat | frames | seconds | peak speed (px/s) |', '|---|---|---|---|']
    md += [f'| {g["name"]} | {g["from"]}-{g["to"]} | {g["start"]:.2f}-{g["end"]:.2f} | {g["peak_speed"]} |' for g in graph['beats']]
    md += ['', 'Events (seconds): ' + ', '.join(f'{k} {v:.2f}' for k, v in graph['events'].items()),
           f'Reaction (tap): frames {react_from}-{react_to}.' if not o.no_react else 'No tap reaction.', '',
           'Idle: breathing (sy +1.4%, sx -0.7%, volume kept), head drift 1.6 deg, limbs/ears/tail sway with lag by depth.',
           'Files: graph.json, timeline.parts-keys.json, ' + ('' if o.no_lottie else f'{o.name}.json (markers), {o.name}.lottie (state machine), ') + 'useBeatGraph.ts, rive-plan.md']
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return graph


if __name__ == '__main__':
    main()
