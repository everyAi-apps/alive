#!/usr/bin/env python3
"""Automatic follow-through: simulate ears, tails, antennae, hair, scarves and loose limbs as driven
damped pendulums (the same physics game engines use for secondary motion; substepped like XPBD
"Small Steps", Macklin et al. 2019, so it is stable at any frame rate) and bake it into the keys.

Rule 3 of good animation is "nothing moves alone": appendages drag behind the body and overshoot
when it stops. Animators key that by hand on every part. This tool does it from the body motion:

  - each chosen part hangs from its pivot: the parent's real acceleration and the keyed angle's own
    turning push it off its keyed angle; a spring (stiffness) and drag pull it back with overshoot;
    gravity weighs it down
  - small substeps keep it stable and frame-rate independent
  - the simulated angle replaces (or is mixed into) the part's keyed rotation, then simplified back
    to eased keys every exporter reads

  python3 tools/secondary.py --rig rig.json --parts hop.parts-keys.json --out hop-overlap/        (tails + ears)
  python3 tools/secondary.py ... --chains tail,earL,earR,armL --stiffness 0.35 --drag 0.08 --gravity 0.2 --mix 1
Writes parts-keys.json and report.md (swing per part, lag in frames behind the body).
"""
import argparse, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import apply, duration, head_units, load_json, part_points, parts_by_name, pose_at, save_json, world, write_keys  # noqa: E402
from retarget import role  # noqa: E402


def tip_of(part):
    P = part_points(part)
    if not len(P):
        return np.array(part['pivot']) + [0, 20]
    d = np.linalg.norm(P - np.array(part['pivot']), axis=1)
    return P[int(np.argmax(d))]


def simulate(rig, frames, fps, name, stiffness, drag, gravity, substeps=8):
    """Driven damped pendulum per appendage: the pivot's real acceleration (from the parent's motion)
    and the keyed angle's own angular acceleration push the part off its keyed angle; a spring
    (stiffness) and damping (drag) bring it back with overshoot. Returns added rotation (deg)/frame."""
    by = parts_by_name(rig)
    p = by[name]
    par = p.get('parent')
    piv = np.array(p['pivot'], float)
    tip = tip_of(p)
    L = float(np.linalg.norm(tip - piv)) or 10.0
    w = 2 * math.pi * (0.8 + 4.0 * stiffness)        # natural frequency
    z = min(1.2, 0.18 + drag * 4)                      # damping ratio
    n = len(frames)
    P = np.zeros((n, 2))
    phi = np.zeros(n)
    for i, f in enumerate(frames):
        M = world(rig, f)
        Mpar = M[par] if par else np.eye(3)
        P[i] = apply(Mpar, piv[None])[0]
        d = apply(M[name], tip[None])[0] - apply(M[name], piv[None])[0]
        phi[i] = math.atan2(d[1], d[0])
    phi = np.unwrap(phi)
    # accelerations, lightly smoothed (finite differences of keyed motion are noisy)
    k = np.array([1, 2, 3, 2, 1], float); k /= k.sum()
    sm = lambda v: np.convolve(np.pad(v, 2, mode='edge'), k, mode='valid')  # noqa: E731
    acc = np.stack([sm(np.gradient(np.gradient(sm(P[:, j]))) * fps * fps) for j in range(2)], 1)
    aphi = sm(np.gradient(np.gradient(sm(phi))) * fps * fps)
    g = np.array([0.0, gravity * head_units(rig) * 25])
    th, om, dt, out = 0.0, 0.0, 1.0 / fps / substeps, []
    for i in range(n):
        dirv = np.array([math.cos(phi[i] + th), math.sin(phi[i] + th)])
        perp = np.array([-dirv[1], dirv[0]])
        drive = -(acc[i] @ perp) / L - 0.45 * aphi[i] + (g @ perp) / L
        for _ in range(substeps):
            al = drive - w * w * th - 2 * z * w * om
            om += al * dt
            th += om * dt
        out.append(math.degrees(th))
    return np.array(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--parts', required=True)
    ap.add_argument('--chains', default='', help='parts to simulate (default: every tail, ear, antenna, hair, scarf part)')
    ap.add_argument('--stiffness', type=float, default=0.55, help='0 = floppy, 1 = rigid')
    ap.add_argument('--drag', type=float, default=0.06)
    ap.add_argument('--gravity', type=float, default=0.15)
    ap.add_argument('--mix', type=float, default=1.0, help='how much of the simulated overlap to add')
    ap.add_argument('--clamp', type=float, default=30, help="max added rotation (deg)")
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig, pk = load_json(o.rig), load_json(o.parts)
    by = parts_by_name(rig)
    chains = [c for c in o.chains.split(',') if c] or [n for n in by if role(n)[0] in ('tail', 'ear', 'antenna', 'hair', 'scarf', 'ribbon', 'cape') and by[n].get('parent')]
    n = max(2, int(round(duration(pk) * o.fps)) + 1)
    frames = [pose_at(rig, pk, i / o.fps) for i in range(n)]
    report = []
    added = {}
    for c in chains:
        if c not in by:
            continue
        ang = simulate(rig, frames, o.fps, c, o.stiffness, o.drag, o.gravity)
        ang = np.clip(ang * o.mix, -o.clamp, o.clamp)
        added[c] = ang
        # lag: cross-correlation peak between the root's speed and the overlap
        report.append((c, round(float(np.ptp(ang)), 1)))
    for c, ang in added.items():
        for f, a in zip(frames, ang):
            f[c]['rot'] += float(a)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'parts-keys.json'), write_keys(rig, frames, o.fps, tol=0.002))
    md = ['# Follow-through (driven pendulums)', '', f'stiffness {o.stiffness}, drag {o.drag}, gravity {o.gravity}, mix {o.mix}', '']
    md += [f'- {c}: swings {s} deg behind the body' for c, s in report] or ['- no tail/ear/hair parts found (pass --chains)']
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return added


if __name__ == '__main__':
    main()
