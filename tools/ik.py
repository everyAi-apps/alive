#!/usr/bin/env python3
"""Foot planting with two-bone IK: feet that stay where they touch the ground.

Foot sliding is the most-reported flaw in retargeted and procedural motion (see
references/pain-points.md). retarget.py removes slide from the root; this tool fixes the feet
themselves. For every two-bone leg chain (legL + legL-2, legR + legR-2; also thigh/shin,
foot-2 names) it:

  1. finds contacts: frames where the foot tip is within --tol head units of the floor
  2. pins the foot to where it first touched down for the whole contact
  3. solves two-bone IK (law of cosines, knee keeps its own bend side) so the leg reaches the pin
  4. blends back to the animated foot over --release frames after lift-off (no pop)
Single-bone legs can't bend to reach a pin; they are reported and left alone.

  python3 tools/ik.py plant --rig rig.json --parts walk.parts-keys.json --out walk-planted/
  python3 tools/ik.py plant ... --floor 560 --tol 0.05 --release 4
  python3 tools/ik.py reach --rig rig.json --chain legL --x 250 --y 560      (one-off solve, prints angles)
Writes parts-keys.json and report.md (slide per foot before and after, in px).
"""
import argparse, copy, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import apply, duration, head_units, load_json, part_points, parts_by_name, pose_at, save_json, world, write_keys, DEFAULT  # noqa: E402
from retarget import role  # noqa: E402

LEGS = ('leg', 'foot', 'thigh', 'shin')


def tip_of(part):
    P = part_points(part)
    if not len(P):
        return np.array(part['pivot'], float) + [0, 20]
    d = np.linalg.norm(P - np.array(part['pivot']), axis=1)
    return P[int(np.argmax(d))]


def chains(rig):
    """[(upper, lower)] two-bone leg chains: a leg part whose child is also a leg part."""
    by, out = parts_by_name(rig), []
    for p in rig['parts']:
        if role(p['name'])[0] not in LEGS:
            continue
        kids = [q for q in rig['parts'] if q.get('parent') == p['name'] and role(q['name'])[0] in LEGS]
        if kids and role(by.get(p.get('parent'), {'name': ''})['name'])[0] not in LEGS:
            out.append((p['name'], kids[0]['name']))
    return out


def single_legs(rig):
    ch = {a for a, _ in chains(rig)} | {b for _, b in chains(rig)}
    return [p['name'] for p in rig['parts'] if role(p['name'])[0] in LEGS and p['name'] not in ch]


def joints(rig, pose, upper, lower):
    """World positions: hip (A), knee (B), foot tip (C)."""
    by = parts_by_name(rig)
    M = world(rig, pose)
    A = apply(M[upper], [by[upper]['pivot']])[0]
    B = apply(M[lower], [by[lower]['pivot']])[0]
    C = apply(M[lower], [tip_of(by[lower])])[0]
    return A, B, C


def ang(v):
    return math.atan2(v[1], v[0])


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def solve(rig, pose, upper, lower, target):
    """Rotate upper and lower (in place) so the foot tip reaches target. Returns the miss in px."""
    A, B, C = joints(rig, pose, upper, lower)
    T = np.asarray(target, float)
    l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B)
    d = float(np.clip(np.linalg.norm(T - A), abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3))
    cos_a = float(np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    a = math.acos(cos_a)
    # keep the knee on the side it already bends to (cross product sign); straight legs bend forward
    cr = (B - A)[0] * (C - B)[1] - (B - A)[1] * (C - B)[0]
    side = -1.0 if cr > 1e-6 else 1.0 if cr < -1e-6 else pose.get('_bend', 1.0)
    want1 = ang(T - A) + side * a
    pose[upper]['rot'] += math.degrees(wrap(want1 - ang(B - A)))
    A, B, C = joints(rig, pose, upper, lower)
    pose[lower]['rot'] += math.degrees(wrap(ang(T - B) - ang(C - B)))
    return float(np.linalg.norm(joints(rig, pose, upper, lower)[2] - T))


def plant(rig, frames, floor=None, tol=0.05, release=4):
    """frames: list of poses (edited in place). -> report rows (chain, contacts, slide before/after)."""
    hu = head_units(rig)
    rows = []
    for upper, lower in chains(rig):
        feet = np.array([joints(rig, f, upper, lower)[2] for f in frames])
        fl = float(feet[:, 1].max()) if floor is None else float(floor)
        on = feet[:, 1] >= fl - tol * hu
        before = after = 0.0
        pin, last_pin, since = None, None, 99
        spans = 0
        for i, f in enumerate(frames):
            if on[i]:
                if pin is None:
                    pin = np.array([feet[i, 0], fl])
                    spans += 1
                before = max(before, abs(feet[i, 0] - pin[0]))
                solve(rig, f, upper, lower, pin)
                after = max(after, abs(joints(rig, f, upper, lower)[2][0] - pin[0]))
                last_pin, since = pin, 0
            else:
                pin = None
                since += 1
                if last_pin is not None and since <= release:
                    w = since / (release + 1)
                    tgt = last_pin * (1 - w) + feet[i] * w
                    solve(rig, f, upper, lower, tgt)
        rows.append({'chain': f'{upper}+{lower}', 'contacts': spans, 'slide_before': round(before, 2), 'slide_after': round(after, 2)})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plant')
    p.add_argument('--rig', required=True)
    p.add_argument('--parts', required=True)
    p.add_argument('--floor', type=float, default=None, help='floor y on the artboard (default: lowest foot)')
    p.add_argument('--tol', type=float, default=0.05, help='contact height in head units')
    p.add_argument('--release', type=int, default=4, help='frames to blend back after lift-off')
    p.add_argument('--fps', type=float, default=30)
    p.add_argument('--out', required=True)
    r = sub.add_parser('reach')
    r.add_argument('--rig', required=True)
    r.add_argument('--chain', required=True, help='upper part of the chain, e.g. legL')
    r.add_argument('--x', type=float, required=True)
    r.add_argument('--y', type=float, required=True)
    o = ap.parse_args(argv)
    rig = load_json(o.rig)
    if o.cmd == 'reach':
        ch = dict(chains(rig))
        if o.chain not in ch:
            raise SystemExit(f'{o.chain} is not a two-bone chain; chains: {sorted(ch)}')
        pose = {q['name']: dict(DEFAULT) for q in rig['parts']}
        miss = solve(rig, pose, o.chain, ch[o.chain], (o.x, o.y))
        print(f"{o.chain} rot {pose[o.chain]['rot']:.2f}, {ch[o.chain]} rot {pose[ch[o.chain]]['rot']:.2f}, miss {miss:.2f} px")
        return pose
    pk = load_json(o.parts)
    n = max(2, int(round(duration(pk) * o.fps)) + 1)
    frames = [pose_at(rig, pk, i / o.fps) for i in range(n)]
    rows = plant(rig, frames, o.floor, o.tol, o.release)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'parts-keys.json'), write_keys(rig, frames, o.fps, tol=0.001))
    md = ['# Foot planting (two-bone IK)', '']
    md += ['- %s: %d contacts, slide %.1f px -> %.1f px' % (r_['chain'], r_['contacts'], r_['slide_before'], r_['slide_after']) for r_ in rows]
    for s in single_legs(rig):
        md.append('- %s: single bone, cannot bend to reach a pin (add a %s-2 part, or use retarget.py slide removal)' % (s, s))
    if not rows and not single_legs(rig):
        md.append('- no leg parts found')
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return rows


if __name__ == '__main__':
    main()
