#!/usr/bin/env python3
"""Smear frames: the 1-2 frame cartoon cheat that rigs can't do on their own.

Hand animators break the drawing on very fast moves: the limb is drawn two or three times along its
path (multiples) or stretched into a wedge, for one or two frames, and the eye reads speed instead
of a strobe. A rig at 30-60 fps just jumps between poses. This tool:

  1. Measures how fast every part's farthest point travels each frame (px/frame) on your rig.
  2. Marks the frames above a threshold (default 12% of the character's height per frame) as
     smear frames for that part.
  3. Adds the cheat to a Lottie: ghost copies of the part showing where it was 1 and 2 frames ago
     (multiples), visible only on those frames, at falling opacity, with optional stretch along the
     motion, and nothing else changed. Plays anywhere Lottie plays (and imports into Rive).
  4. smear.json lists every smear (part, frames, speed) for code players; engine/cheats.js does the
     same live in a browser (velocity-triggered echoes, 1-frame overshoot snap).

  python3 tools/smear.py --rig rig.json --parts parts-keys.json --lottie anim.json --out anim-smear.json
  python3 tools/smear.py ... --threshold 0.08 --ghosts 3 --report smears.md
"""
import argparse, copy, json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import apply, duration, load_json, part_points, parts_by_name, pose_at, rest_bbox, save_json, world  # noqa: E402


def speeds(rig, pk, fps):
    by = parts_by_name(rig)
    dur = duration(pk)
    n = max(2, int(round(dur * fps)) + 1)
    prev, out = None, {nm: np.zeros(n) for nm in by}
    for i in range(n):
        M = world(rig, pose_at(rig, pk, i / fps))
        cur = {nm: apply(M[nm], part_points(p)) for nm, p in by.items() if p['shapes']}
        if prev is not None:
            for nm in cur:
                out[nm][i] = float(np.linalg.norm(cur[nm] - prev[nm], axis=1).max())
        prev = cur
    return out, n


def find_smears(rig, pk, fps, threshold):
    x0, y0, x1, y1 = rest_bbox(rig)
    limit = threshold * (y1 - y0)
    sp, n = speeds(rig, pk, fps)
    by = parts_by_name(rig)
    out = []
    for nm, v in sp.items():
        # a parent moving fast carries its children: smear the highest part that is fast, not every child
        par = by[nm].get('parent')
        for f in np.nonzero(v > limit)[0]:
            if par and sp[par][f] > limit * 0.85:
                continue
            out.append({'part': nm, 'frame': int(f), 'speed': round(float(v[f]), 1)})
    # a smear is a 1-2 frame cheat: in each run of fast frames keep only the fastest two (the peak)
    trimmed = []
    for nm in {s['part'] for s in out}:
        fr = sorted((s for s in out if s['part'] == nm), key=lambda s: s['frame'])
        run = [fr[0]]
        for s in fr[1:] + [None]:
            if s is not None and s['frame'] == run[-1]['frame'] + 1:
                run.append(s)
                continue
            pk = max(range(len(run)), key=lambda i: run[i]['speed'])
            keep = run[pk:pk + 2] if pk + 1 < len(run) and (pk == 0 or run[pk + 1]['speed'] >= run[pk - 1]['speed']) else run[max(0, pk - 1):pk + 1]
            trimmed += keep
            run = [s] if s else []
    return sorted(trimmed, key=lambda s: (s['frame'], s['part'])), limit


def add_ghosts(anim, smears, ghosts=2, base_opacity=45):
    layers = anim['layers']
    by_nm = {L['nm']: L for L in layers}
    extra = []
    next_ind = max(L['ind'] for L in layers) + 1
    by_part = {}
    for s in smears:
        by_part.setdefault(s['part'], []).append(s['frame'])
    for part, frames in by_part.items():
        L = by_nm.get(part)
        if not L:
            continue
        # contiguous runs of smear frames
        frames = sorted(frames)
        runs, a = [], frames[0]
        for p, q in zip(frames, frames[1:] + [None]):
            if q is None or q != p + 1:
                runs.append((a, p))
                a = q
        # the part and everything attached to it (a smeared body carries its head and arms)
        kids = {}
        for Lc in layers:
            kids.setdefault(Lc.get('parent'), []).append(Lc)
        subtree, stack = [], [L]
        while stack:
            c = stack.pop()
            subtree.append(c)
            stack += kids.get(c['ind'], [])
        for (f0, f1) in runs:
            for g in range(1, ghosts + 1):
                remap = {}
                copies = []
                for c in subtree:
                    G = copy.deepcopy(c)
                    remap[c['ind']] = next_ind
                    G['ind'] = next_ind
                    next_ind += 1
                    G['nm'] = f'{c["nm"]}-smear{g}-{f0}'
                    G['st'] = c.get('st', 0) + g      # shows the part as it was g frames ago
                    G['ip'] = f0
                    G['op'] = f1 + 1
                    if c is L:
                        G['ks']['o'] = {'a': 0, 'k': round(base_opacity / g)}
                    else:
                        G['ks']['o'] = {'a': 0, 'k': round(base_opacity / g)}
                    copies.append(G)
                for G, c in zip(copies, subtree):
                    if c is not L and c.get('parent') in remap:
                        G['parent'] = remap[c['parent']]
                for G in copies:
                    extra.append((L, G))
    # ghosts draw behind the whole character (Lottie draws the first layer on top)
    for L, G in extra:
        layers.append(G)
    return anim, len(extra)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--parts', required=True)
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--threshold', type=float, default=0.12, help='px per frame as a share of character height')
    ap.add_argument('--ghosts', type=int, default=2)
    ap.add_argument('--lottie', help='Lottie exported from the same rig + parts (export_lottie.py)')
    ap.add_argument('--out', help='Lottie with smears')
    ap.add_argument('--json', default=None, help='where to write smear.json (default next to --out)')
    o = ap.parse_args(argv)
    rig, pk = load_json(o.rig), load_json(o.parts)
    sm, limit = find_smears(rig, pk, o.fps, o.threshold)
    info = {'fps': o.fps, 'threshold_px_per_frame': round(limit, 1), 'smears': sm}
    added = 0
    if o.lottie and o.out:
        anim = load_json(o.lottie)
        anim, added = add_ghosts(anim, sm, o.ghosts)
        save_json(o.out, anim)
    jp = o.json or (os.path.splitext(o.out)[0] + '.smear.json' if o.out else 'smear.json')
    info['ghost_layers_added'] = added
    save_json(jp, info)
    parts = sorted({s['part'] for s in sm})
    print(f'{len(sm)} smear frames over {len(parts)} parts ({", ".join(parts) or "none"}), limit {limit:.1f} px/frame; {added} ghost layers -> {o.out or "-"}')
    return info


if __name__ == '__main__':
    main()
