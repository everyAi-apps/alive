#!/usr/bin/env python3
"""Reduced motion, done properly: audit an animation for motion sickness and flash risk, then make
the gentle version people who turn on Reduce Motion actually want.

Most apps either ignore the setting or switch everything off. The guidance (WCAG 2.3.3, Apple HIG,
Android "remove animations", web.dev) is narrower: remove what triggers vestibular discomfort -
large travel across the view, spins, zooms and depth, long continuous motion - and keep small,
meaningful feedback (a fade, a gentle scale, a colour change). This tool:

  Audit (audit.md, audit.json), each finding with frames and the guideline:
    travel     the character crosses more than a third of its height (vestibular trigger)
    spin       more than 90 degrees of whole-body rotation
    zoom       scale changes beyond +-20%
    flash      more than 3 large brightness swings in any second (WCAG 2.3.1, seizures)
    duration   auto-playing motion longer than 5 s with no stop (WCAG 2.2.2)
  Variant (reduced.parts-keys.json): travel x0.12, spins removed, squash capped to +-5%, limb and
  head gestures kept at half size, timing kept - the meaning survives, the motion is calm.
  It also writes reduced-motion.md with code for each platform to switch to the variant.

  python3 tools/reduce_motion.py --rig rig.json --parts parts-keys.json --out reduced/
"""
import argparse, json, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import PROPS, duration, head_units, load_json, motion_view, pose_at, render, rest_bbox, save_json, write_keys  # noqa: E402
from retarget import role  # noqa: E402

SNIPPETS = '''## Switching to the reduced variant

- **Web**: `const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;` (listen for `change`); CSS `@media (prefers-reduced-motion: reduce) { ... }`.
- **React Native**: `AccessibilityInfo.isReduceMotionEnabled()` + `addEventListener('reduceMotionChanged', ...)`; Reanimated: `useReducedMotion()` and `ReduceMotion.System` on animations.
- **iOS / SwiftUI**: `@Environment(\\.accessibilityReduceMotion) var reduceMotion`; UIKit `UIAccessibility.isReduceMotionEnabled`.
- **Android**: `Settings.Global.ANIMATOR_DURATION_SCALE == 0f` means "remove animations"; Compose: check it once and pick the variant.
- **Lottie / dotLottie**: load the reduced export (or show the last frame) when the setting is on.
- Keep: state changes, a 150-200 ms fade, small scale (<5%), colour. Remove: travel across the view, spins, zooms, parallax, auto-playing loops longer than 5 s (or give a pause control).
'''


def flashes(rig, frames, fps):
    v = motion_view(rig, frames)
    lum = []
    for f in frames:
        im = np.asarray(render(rig, f, size=(96, 96), view=v).convert('L'), float) / 255
        lum.append(im)
    events = []
    for i in range(1, len(lum)):
        d = np.abs(lum[i] - lum[i - 1])
        if (d > 0.1).mean() > 0.25:
            events.append(i)
    worst = 0
    for i in range(len(lum)):
        worst = max(worst, sum(1 for e in events if i <= e < i + fps) / 2)  # a flash = a pair of opposing changes
    return events, worst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--parts', required=True)
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--loops', action='store_true', help='the animation loops forever (adds the 5 s rule)')
    ap.add_argument('--travel', type=float, default=0.12, help='share of travel kept in the reduced variant')
    ap.add_argument('--gesture', type=float, default=0.5, help='share of head/limb gestures kept')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig, pk = load_json(o.rig), load_json(o.parts)
    dur = duration(pk)
    n = max(2, int(round(dur * o.fps)) + 1)
    frames = [pose_at(rig, pk, i / o.fps) for i in range(n)]
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    x0, y0, x1, y1 = rest_bbox(rig)
    H = y1 - y0
    find = []

    def add(kind, frs, msg, rule):
        find.append({'check': kind, 'frames': [int(frs[0]), int(frs[-1])], 'message': msg, 'guideline': rule})
    xs = np.array([f[root]['x'] for f in frames])
    ys = np.array([f[root]['y'] for f in frames])
    travel = float(np.hypot(np.ptp(xs), np.ptp(ys)))
    if travel > H / 3:
        add('travel', [0, n - 1], f'moves {travel:.0f} px ({travel / H:.0%} of its height)', 'WCAG 2.3.3 / vestibular: large travel')
    rr = np.array([f[root]['rot'] for f in frames])
    if np.ptp(rr) > 90:
        add('spin', [int(np.argmin(rr)), int(np.argmax(rr))], f'spins {np.ptp(rr):.0f} degrees', 'WCAG 2.3.3 / vestibular: spinning')
    sc = np.array([f[root]['s'] * max(f[root]['sx'], f[root]['sy']) for f in frames])
    if sc.max() > 1.2 or sc.min() < 0.8:
        add('zoom', [int(np.argmax(np.abs(sc - 1)))] * 2, f'scales {sc.min():.2f}-{sc.max():.2f}', 'vestibular: zooming')
    ev, worst = flashes(rig, frames, o.fps)
    if worst > 3:
        add('flash', ev[:1] + ev[-1:], f'{worst:.0f} flashes in one second', 'WCAG 2.3.1: no more than three flashes per second')
    if o.loops or dur > 5:
        add('duration', [0, n - 1], f'{"loops forever" if o.loops else f"runs {dur:.1f} s"}', 'WCAG 2.2.2: motion over 5 s needs pause/stop (or stop by itself)')

    spinning = np.ptp(rr) > 90
    red = []
    for f in frames:
        g = {}
        for nm, q in f.items():
            q = dict(q)
            if nm == root:
                q['x'] *= o.travel
                q['y'] *= o.travel
                q['rot'] = 0.0 if spinning else q['rot'] * o.gesture
                for s in ('s', 'sx', 'sy'):
                    q[s] = 1 + float(np.clip(q[s] - 1, -0.05, 0.05))
            else:
                q['rot'] *= o.gesture
                q['s'] = 1 + float(np.clip(q['s'] - 1, -0.05, 0.05))
            g[nm] = q
        red.append(g)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'reduced.parts-keys.json'), write_keys(rig, red, o.fps))
    save_json(os.path.join(o.out, 'audit.json'), {'findings': find, 'duration': round(dur, 3)})
    md = ['# Motion accessibility audit', '', f'{dur:.2f} s at {o.fps:g} fps.', '']
    md += ['| check | frames | finding | guideline |', '|---|---|---|---|']
    md += [f'| {f["check"]} | {f["frames"][0]}-{f["frames"][1]} | {f["message"]} | {f["guideline"]} |' for f in find] or ['| - | - | nothing risky found | - |']
    md += ['', f'Reduced variant: reduced.parts-keys.json (travel x{o.travel}, spins removed, squash within 5%, gestures x{o.gesture}, same timing).', '', SNIPPETS]
    open(os.path.join(o.out, 'audit.md'), 'w').write('\n'.join(md) + '\n')
    open(os.path.join(o.out, 'reduced-motion.md'), 'w').write(SNIPPETS)
    print('\n'.join(md[:6 + len(find)]))
    return find


if __name__ == '__main__':
    main()
