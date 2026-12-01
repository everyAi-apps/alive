#!/usr/bin/env python3
"""Motion DNA: a library of art-free motion recipes any rigged character can wear, at any intensity.

A recipe (dna/<group>/<name>.json) holds only motion: per-role tracks (root, head, limb, leg, tail,
ear) over normalised time, distances in HEAD UNITS, angles in degrees, squash as multipliers, plus
sound/haptic cues and an effect tier. No art, no copied frames: safe to share and remix.

One recipe becomes a whole spectrum of reactions with one dial, intensity (0.2 = a polite nod of
the idea, 1 = as designed, 1.5 = over the top):
    travel (jumps, leans)    x intensity^1.2
    angles (spins, tilts)    x intensity^0.9
    squash and stretch       x intensity^0.6   (small reactions still feel springy)
    duration                 x (1 + time * (intensity - 1))   (big moves take a little longer)
    effect tier              none < 0.4 <= small < 0.8 <= medium < 1.15 <= big
Other dials: --dir -1/1 (mirror: lean or point left/right), --speed, --seed (micro-variation so
repeats never look identical).

  python3 tools/dna.py list
  python3 tools/dna.py apply celebrate/streak --rig fox/rig.json --intensity 0.6 --out fox-small/
  python3 tools/dna.py sheet --rig fox/rig.json --out sheet.png          (every recipe on your rig)
  python3 tools/dna.py spectrum celebrate/streak --rig fox/rig.json --out spectrum.png
Then export with tools/export_lottie.py / export_code.py (--parts out/parts-keys.json), or play the
recipe live with engine/dna.js (same maths, runs in a browser or React Native).
"""
import argparse, glob, json, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import PROPS, head_units, load_json, parts_by_name, save_json, write_keys  # noqa: E402
from retarget import role  # noqa: E402

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DNA = os.path.join(R, 'dna')
EASE = {'lin': (0, 0, 1, 1), 'in': (0.55, 0, 1, 0.45), 'out': (0, 0.55, 0.45, 1), 'io': (0.45, 0, 0.55, 1),
        'back': (0.34, 1.56, 0.64, 1), 'snap': (0.1, 0.9, 0.2, 1), 'anticip': (0.36, 0, 0.66, -0.56), 'soft': (0.25, 0.1, 0.25, 1)}
ROLE_OF = {'arm': 'limb', 'wing': 'limb', 'hand': 'limb', 'paw': 'limb', 'fin': 'limb', 'leg': 'leg', 'foot': 'leg',
           'tail': 'tail', 'ear': 'ear', 'head': 'head', 'body': 'root'}
TRAVEL, ANGLE, SQUASH = ('x', 'y'), ('rot',), ('s', 'sx', 'sy')


def recipes():
    out = {}
    for p in sorted(glob.glob(os.path.join(DNA, '*', '*.json'))):
        key = os.path.relpath(p, DNA)[:-5].replace(os.sep, '/')
        out[key] = p
    return out


def load(name):
    rs = recipes()
    if name in rs:
        return load_json(rs[name])
    if os.path.exists(name):
        return load_json(name)
    raise SystemExit(f'no recipe {name}; try: tools/dna.py list')


def from_bez(b, u):
    from alive_core import bez_y
    return bez_y(b, u)


def track_value(track, u):
    """track: [[u, value, ease], ...] with ease easing INTO that point."""
    if u <= track[0][0]:
        return track[0][1]
    for a, b in zip(track, track[1:]):
        if a[0] <= u <= b[0]:
            w = (u - a[0]) / ((b[0] - a[0]) or 1)
            e = EASE.get(b[2] if len(b) > 2 else 'io', EASE['io'])
            return a[1] + (b[1] - a[1]) * from_bez(e, w)
    return track[-1][1]


def dials(recipe, intensity):
    i = max(0.0, intensity)
    k = recipe.get('intensity', {})
    return {'travel': i ** k.get('travel', 1.2), 'angle': i ** k.get('angle', 0.9), 'squash': i ** k.get('squash', 0.6),
            'time': max(0.4, 1 + k.get('time', 0.12) * (i - 1))}


def angle_scale(track, angle_dial):
    """Angles scale with the dial, except full spins: a 360 stays a whole number of turns (1.3 x 360 would
    end the move tilted 108 degrees), so intensity adds turns only once it rounds to more of them."""
    end = track[-1][1]
    if abs(end) >= 359.5 and abs(end) % 360 < 0.5:
        turns = round(abs(end) / 360)
        return max(1, round(turns * angle_dial)) / turns
    return angle_dial


def tier(intensity):
    return 'none' if intensity < 0.4 else 'small' if intensity < 0.8 else 'medium' if intensity < 1.15 else 'big'


def roles_of(rig):
    out = {}
    for p in rig['parts']:
        base, side, idx = role(p['name'])
        r = 'root' if not p.get('parent') else ROLE_OF.get(base, base)
        out[p['name']] = (r, side or ('L' if p['pivot'][0] < rig['artboard'][0] / 2 else 'R'), idx)
    return out


def apply(recipe, rig, intensity=1.0, direction=1, fps=30, speed=1.0, seed=0):
    """-> (frames, duration, cues, fx) on this rig."""
    d = dials(recipe, intensity)
    dur = recipe['duration'] * d['time'] / speed
    hu = head_units(rig)
    rng = np.random.default_rng(seed)
    jitter = {r: 1 + (rng.uniform(-0.06, 0.06) if seed else 0) for r in ('root', 'head', 'limb', 'leg', 'tail', 'ear')}
    rl = roles_of(rig)
    n = max(2, int(round(dur * fps)) + 1)
    frames = []
    for i in range(n):
        u = i / (n - 1)
        f = {}
        for nm, (r, side, idx) in rl.items():
            q = {p: (1.0 if p in SQUASH else 0.0) for p in PROPS}
            tr = recipe['tracks'].get(r, {})
            one = recipe.get('one_side')
            if one and r == 'limb':
                want = one if direction == 1 else {'L': 'R', 'R': 'L'}[one]
                if side != want:
                    tr = {}
            # chain segments: the tip follows a little less, a little later
            for prop, track in tr.items():
                v = track_value(track, max(0.0, u - (idx - 1) * 0.04))
                if prop in TRAVEL:
                    v = v * hu * d['travel'] * jitter[r]
                    if prop == 'x':
                        v *= direction
                elif prop in ANGLE:
                    v = v * angle_scale(track, d['angle']) * jitter[r] * (0.6 if idx > 1 else 1.0)
                    if r in ('limb', 'leg', 'ear') and side == 'R' and not recipe.get('same_side', False):
                        v = -v  # mirrored pair: both arms go up, not both clockwise
                    if r in ('root', 'head', 'tail'):
                        v *= direction
                elif prop in SQUASH:
                    v = 1 + (v - 1) * d['squash']
                q[prop] = v
            if r != 'root':
                q['x'] = q['y'] = 0.0
            f[nm] = q
        frames.append(f)
    t = tier(intensity)
    cues = [dict(c, t=round(c['t'] * dur, 3)) for c in recipe.get('cues', []) if intensity >= c.get('min_intensity', 0)]
    fx = [dict(e, t=round(e['t'] * dur, 3), tier=t) for e in recipe.get('fx', []) if t != 'none']
    return frames, dur, cues, fx


def sheet(rig, items, out, cols=6, th=150):
    from PIL import Image, ImageDraw
    from alive_core import motion_view, render
    tiles = []
    for label, frames in items:
        v = motion_view(rig, frames)
        W, H = v[2] - v[0], v[3] - v[1]
        idx = [int(round(k * (len(frames) - 1) / 4)) for k in range(5)]
        ims = [render(rig, frames[j], size=(max(1, int(th * W / H)), th), view=v) for j in idx]
        tile = Image.new('RGB', (sum(i.width for i in ims), th + 20), 'white')
        x = 0
        for im in ims:
            tile.paste(im, (x, 20))
            x += im.width
        ImageDraw.Draw(tile).text((4, 3), label, fill=(30, 30, 30))
        tiles.append(tile)
    Wt = max(t.width for t in tiles)
    S = Image.new('RGB', (Wt, sum(t.height for t in tiles)), 'white')
    y = 0
    for t in tiles:
        S.paste(t, (0, y))
        y += t.height
    S.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['list', 'show', 'apply', 'sheet', 'spectrum'])
    ap.add_argument('recipe', nargs='?')
    ap.add_argument('--rig')
    ap.add_argument('--intensity', type=float, default=1.0)
    ap.add_argument('--dir', type=int, default=1, choices=[-1, 1])
    ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--out')
    o = ap.parse_args(argv)
    if o.cmd == 'list':
        for k, p in recipes().items():
            r = load_json(p)
            print(f'{k:28s} {r["duration"]:.2f}s  {r.get("summary", "")}')
        return
    if o.cmd == 'show':
        print(json.dumps(load(o.recipe), indent=1))
        return
    rig = load_json(o.rig)
    if o.cmd == 'apply':
        r = load(o.recipe)
        frames, dur, cues, fx = apply(r, rig, o.intensity, o.dir, o.fps, o.speed, o.seed)
        os.makedirs(o.out, exist_ok=True)
        save_json(os.path.join(o.out, 'parts-keys.json'), write_keys(rig, frames, o.fps))
        save_json(os.path.join(o.out, 'cues.json'), {'recipe': o.recipe, 'intensity': o.intensity, 'duration': round(dur, 3),
                                                    'tier': tier(o.intensity), 'cues': cues, 'fx': fx})
        print(f'{o.recipe} at intensity {o.intensity}: {dur:.2f} s, tier {tier(o.intensity)}, {len(cues)} cues -> {o.out}')
        return
    if o.cmd == 'sheet':
        items = [(k, apply(load(k), rig, o.intensity, o.dir, o.fps)[0]) for k in recipes()]
        sheet(rig, items, o.out)
        print(o.out)
        return
    if o.cmd == 'spectrum':
        r = load(o.recipe)
        items = [(f'{o.recipe} @ {i}', apply(r, rig, i, o.dir, o.fps)[0]) for i in (0.25, 0.6, 1.0, 1.4)]
        sheet(rig, items, o.out)
        print(o.out)


if __name__ == '__main__':
    main()
