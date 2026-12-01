#!/usr/bin/env python3
"""Plug in any character: put a motion copied from one character onto another, whatever its shape.

Input is a per-part motion (parts-keys.json from track_parts.py, dna.py or another retarget) on its
own rig, and the rig of YOUR character (auto_rig.py or hand-made, same rig.json format). The tool:

  1. Maps parts by role (head, body, arm/wing, leg, tail, ear; left/right; chain segment), or by
     --map target=source pairs. Arms and wings stand in for each other.
  2. Copies joint rotations and squash; scales travel (jumps, steps, sways) in HEAD UNITS, so a
     hop two heads high on a tall bird is two heads high on a chibi fox (silhouette solver).
  3. Ground contact: finds the frames the character stands on the ground, pins its lowest point to
     the floor (squash goes INTO the ground, never floats or sinks) and removes foot sliding by
     holding x through each contact (what game engines make you set up by hand per leg).
  4. Head clearance: a raised arm, wing or prop that would cross the face is bent around the head
     (smallest change that clears it, eased over neighbouring frames so nothing pops).
  5. Missing parts get life instead of freezing: a tail drags behind the hips' movement with
     overlap, ears trail the head with a spring, extra source parts are ignored (reported).
  6. Writes parts-keys.json for the new rig (every Alive exporter reads it), a side-by-side preview
     and report.md listing every mapping and every fix (nothing is changed silently).

  python3 tools/retarget.py --src-rig bird/rig.json --motion hop.parts-keys.json --rig fox/rig.json --out fox-hop/
  python3 tools/retarget.py ... --map wingL=armL,wingR=armR --no-pin --clearance 1.1

Then: tools/export_lottie.py --rig fox/rig.json --parts fox-hop/parts-keys.json --out fox-hop.json
"""
import argparse, math, os, re, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import (PROPS, apply, depth_order, duration, head_units, load_json, part_points, parts_by_name,  # noqa: E402
                        motion_view, pose_at, render, save_json, world, write_keys)

LIMB = {'arm': 'limb', 'wing': 'limb', 'hand': 'limb', 'fin': 'limb', 'paw': 'limb'}


def role(name):
    """('arm'|'leg'|..., side 'L'|'R'|'', chain index)."""
    m = re.match(r'([a-zA-Z]+?)([LR])?(?:-(\d+))?$', name)
    if not m:
        return name.lower(), '', 1
    base, side, idx = m.group(1).lower(), m.group(2) or '', int(m.group(3) or 1)
    return base, side, idx


def side_of(part, rig):
    b = role(part['name'])[1]
    if b:
        return b
    W = rig['artboard'][0]
    return 'L' if part['pivot'][0] < W / 2 - 1 else 'R' if part['pivot'][0] > W / 2 + 1 else ''


def auto_map(src, dst, manual):
    """target part -> source part name (or None = fallback)."""
    sp = parts_by_name(src)
    out = {}
    for p in dst['parts']:
        n = p['name']
        if n in manual:
            out[n] = manual[n]
            continue
        if n in sp:
            out[n] = n
            continue
        b, s, i = role(n)
        s = s or side_of(p, dst)
        best = None
        for q in src['parts']:
            qb, qs, qi = role(q['name'])
            qs = qs or side_of(q, src)
            same = qb == b or (LIMB.get(qb) and LIMB.get(qb) == LIMB.get(b))
            if same and qs == s and qi == i:
                best = q['name']
                break
        if best is None and not p.get('parent'):
            best = next((q['name'] for q in src['parts'] if not q.get('parent')), None)
        out[n] = best
    return out


def spring_follow(drive, fps, k=120.0, c=11.0):
    """Damped spring chasing a target signal (degrees) - overlap / drag for fallback parts."""
    x, v, out, dt = 0.0, 0.0, [], 1.0 / fps
    for target in drive:
        for _ in range(4):
            a = k * (target - x) - c * v
            v += a * dt / 4
            x += v * dt / 4
        out.append(x)
    return out


def head_ellipse(rig, M, pad):
    by = parts_by_name(rig)
    if 'head' not in by:
        return None
    pts = apply(M['head'], part_points(by['head']))
    if len(pts) < 3:
        return None
    cx, cy = (pts[:, 0].min() + pts[:, 0].max()) / 2, (pts[:, 1].min() + pts[:, 1].max()) / 2
    rx, ry = (pts[:, 0].max() - pts[:, 0].min()) / 2 * pad, (pts[:, 1].max() - pts[:, 1].min()) / 2 * pad
    return cx, cy, rx, ry


def inside(pts, e):
    cx, cy, rx, ry = e
    return ((pts[:, 0] - cx) / rx) ** 2 + ((pts[:, 1] - cy) / ry) ** 2 < 1.0


def limb_parts(rig):
    return [p['name'] for p in rig['parts'] if LIMB.get(role(p['name'])[0]) and p.get('parent')]


def clear_limbs(rig, f, pad=1.06):
    """Bend every limb that crosses the face just enough to clear it (its own joint first, then its
    parent's for chain tips). Changes f in place; returns the parts changed."""
    by = parts_by_name(rig)
    changed = []
    for nm in limb_parts(rig):
        M = world(rig, f)
        e = head_ellipse(rig, M, pad)
        if e is None or not inside(apply(M[nm], part_points(by[nm])), e).any():
            continue
        for joint in [nm] + ([by[nm]['parent']] if by[nm].get('parent') in f and by[nm]['parent'] in limb_parts(rig) else []):
            base = f[joint]['rot']
            ok = False
            for step in range(2, 92, 2):
                for sg in (1, -1):
                    f[joint]['rot'] = base + sg * step
                    M2 = world(rig, f)
                    if not inside(apply(M2[nm], part_points(by[nm])), head_ellipse(rig, M2, pad)).any():
                        ok = True
                        break
                if ok:
                    break
            if ok:
                changed.append(joint)
                break
            f[joint]['rot'] = base
    return changed


def lowest_y(rig, pose):
    M, by = world(rig, pose), parts_by_name(rig)
    return max(apply(M[n], part_points(by[n]))[:, 1].max() for n in by if by[n]['shapes'])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src-rig', required=True)
    ap.add_argument('--motion', required=True, help='parts-keys.json on the source rig')
    ap.add_argument('--rig', required=True, help='your character (rig.json)')
    ap.add_argument('--map', default='', help='target=source pairs, comma separated')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--no-pin', action='store_true', help='skip ground contact pinning and foot-slide removal')
    ap.add_argument('--contact', type=float, default=0.04, help='how close to the floor counts as standing, in head units')
    ap.add_argument('--clearance', type=float, default=1.08, help='head ellipse padding (1 = exact outline)')
    ap.add_argument('--no-clearance', action='store_true')
    ap.add_argument('--travel', choices=['head', 'height', 'none'], default='head', help='scale jumps and steps by head units, by overall height, or not at all')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)

    src, dst, motion = load_json(o.src_rig), load_json(o.rig), load_json(o.motion)
    manual = dict(kv.split('=') for kv in o.map.split(',') if '=' in kv)
    mp = auto_map(src, dst, manual)
    by_s, by_d = parts_by_name(src), parts_by_name(dst)
    dur = duration(motion)
    n = max(2, int(round(dur * o.fps)) + 1)
    src_frames = [pose_at(src, motion, i / o.fps) for i in range(n)]

    if o.travel == 'head':
        k_travel = head_units(dst) / head_units(src)
    elif o.travel == 'height':
        hs = src['artboard'][1]
        from alive_core import rest_bbox
        k_travel = (rest_bbox(dst)[3] - rest_bbox(dst)[1]) / max(1e-6, rest_bbox(src)[3] - rest_bbox(src)[1])
        del hs
    else:
        k_travel = 1.0

    report = {'mapping': [], 'fallbacks': [], 'ignored': [], 'contacts': [], 'clearance': [], 'travel_scale': round(k_travel, 3)}
    used = set(v for v in mp.values() if v)
    report['ignored'] = [q for q in by_s if q not in used]

    # 1-2. copy rotations and squash; travel in head units
    frames = []
    for f in src_frames:
        pose = {}
        for p in dst['parts']:
            nm, sname = p['name'], mp.get(p['name'])
            q = dict(f[sname]) if sname in f else {k: (1.0 if k in ('s', 'sx', 'sy') else 0.0) for k in PROPS}
            if p.get('parent'):
                q['x'] = q['y'] = 0.0
            else:
                q['x'] *= k_travel
                q['y'] *= k_travel
            # crossing sides (a left arm driving a right wing) mirrors the rotation
            if sname and p.get('parent'):
                ds, ss = side_of(p, dst), side_of(by_s[sname], src)
                if ds and ss and ds != ss:
                    q['rot'] = -q['rot']
            pose[nm] = q
        frames.append(pose)
    for p in dst['parts']:
        report['mapping'].append((p['name'], mp.get(p['name']) or '(life added)'))

    # 5. fallbacks: tails drag behind the root's movement, ears trail the head
    root = next(p['name'] for p in dst['parts'] if not p.get('parent'))
    for p in dst['parts']:
        nm = p['name']
        if mp.get(nm) or not p.get('parent'):
            continue
        b = role(nm)[0]
        if b == 'tail':
            vx = np.gradient([fr[root]['x'] for fr in frames]) * o.fps
            vr = np.gradient([fr[root]['rot'] for fr in frames]) * o.fps
            vy = np.gradient([fr[root]['y'] for fr in frames]) * o.fps
            drive = np.clip(-0.03 * vx - 0.2 * vr + 0.02 * vy, -20, 20)
            rot = spring_follow(drive, o.fps, k=90, c=12)
            kind = 'tail drags behind the body'
        else:
            par = p['parent']
            pr = [fr[par]['rot'] for fr in frames]
            dpr = np.gradient(pr) * o.fps
            rot = spring_follow(np.clip(-0.12 * dpr, -25, 25), o.fps, k=140, c=10)
            kind = f'follows {par} with overlap'
        for fr, r in zip(frames, rot):
            fr[nm]['rot'] = float(r)
        report['fallbacks'].append((nm, kind, round(float(np.ptp(rot)), 1)))

    # 3. ground contact: pin the lowest point to the floor, hold x while standing
    if not o.no_pin:
        rest = {nm: {k: (1.0 if k in ('s', 'sx', 'sy') else 0.0) for k in PROPS} for nm in by_d}
        floor = lowest_y(dst, rest)
        hu = head_units(dst)
        lows = [lowest_y(dst, fr) for fr in frames]
        on = [lo >= floor - o.contact * hu for lo in lows]
        # never through the floor
        for fr, lo in zip(frames, lows):
            if lo > floor:
                fr[root]['y'] -= (lo - floor)
        # contact segments: hold x while standing (offset carried forward), lowest point on the floor
        from alive_core import remove_slide
        for i, j, slide in remove_slide(frames, root, on):
            for k in range(i, j + 1):
                lo = lowest_y(dst, frames[k])
                frames[k][root]['y'] += floor - lo
            report['contacts'].append((round(i / o.fps, 3), round(j / o.fps, 3), round(slide, 1)))

    # 4. head clearance
    if not o.no_clearance and 'head' in by_d:
        limbs = limb_parts(dst)
        deltas = {nm: np.zeros(len(frames)) for nm in limbs}
        for fi, fr in enumerate(frames):
            before = {nm: fr[nm]['rot'] for nm in limbs}
            clear_limbs(dst, fr, o.clearance)
            for nm in limbs:
                deltas[nm][fi] = fr[nm]['rot'] - before[nm]
                fr[nm]['rot'] = before[nm]
        for nm, dl in deltas.items():
            if not np.abs(dl).max() > 1e-6:
                continue
            # ease the correction in and out over neighbouring frames (no pops), never below what clears
            sm = dl.copy()
            for fi in np.nonzero(dl)[0]:
                for off in range(1, 4):
                    for j in (fi - off, fi + off):
                        if 0 <= j < len(sm) and dl[j] == 0:
                            v = dl[fi] * (1 - off / 4)
                            if abs(v) > abs(sm[j]):
                                sm[j] = v
            for fi, fr in enumerate(frames):
                fr[nm]['rot'] += float(sm[fi])
            hit = np.nonzero(dl)[0]
            report['clearance'].append((nm, len(hit), round(float(np.abs(dl).max()), 1), round(hit[0] / o.fps, 3), round(hit[-1] / o.fps, 3)))

    os.makedirs(o.out, exist_ok=True)
    pk = write_keys(dst, frames, o.fps)
    save_json(os.path.join(o.out, 'parts-keys.json'), pk)

    # preview: source on top, your character underneath, 6 moments
    try:
        from PIL import Image
        ts = np.linspace(0, dur, 6)
        th = 180
        rows = []
        for rig, frs in ((src, src_frames), (dst, frames)):
            v = motion_view(rig, frs)
            W, H = v[2] - v[0], v[3] - v[1]
            ims = [render(rig, frs[min(len(frs) - 1, int(round(t * o.fps)))], size=(int(th * W / H), th), view=v) for t in ts]
            row = Image.new('RGBA', (sum(i.width for i in ims), th), 'white')
            x = 0
            for im in ims:
                row.paste(im, (x, 0))
                x += im.width
            rows.append(row)
        sheet = Image.new('RGB', (max(r.width for r in rows), th * 2), 'white')
        for i, r in enumerate(rows):
            sheet.paste(r, (0, i * th))
        sheet.save(os.path.join(o.out, 'retarget-preview.png'))
    except Exception as ex:  # preview is a nicety
        report['preview_error'] = str(ex)

    md = ['# Retarget report', '', f'Source rig: `{o.src_rig}`  motion: `{o.motion}`  target: `{o.rig}`',
          f'Duration {dur:.2f} s at {o.fps:g} fps. Travel scaled x{report["travel_scale"]} ({o.travel}).', '',
          '## Part mapping', '| your part | driven by |', '|---|---|']
    md += [f'| {a} | {b} |' for a, b in report['mapping']]
    if report['ignored']:
        md += ['', 'Source parts with no match (not used): ' + ', '.join(report['ignored'])]
    md += ['', '## Life added to parts the source does not have']
    md += [f'- {a}: {b} (swing {c} deg)' for a, b, c in report['fallbacks']] or ['- none']
    md += ['', '## Ground contact (pinned to the floor, sliding removed)']
    md += [f'- {a}-{b} s: held still on the ground (removed {c} px of sliding)' for a, b, c in report['contacts']] or ['- no contact frames found (or --no-pin)']
    md += ['', '## Head clearance (limbs bent around the face)']
    md += [f'- {a}: {b} frames corrected, up to {c} deg, {d}-{e} s' for a, b, c, d, e in report['clearance']] or ['- nothing crossed the face']
    md += ['', 'Check retarget-preview.png (source on top). Motion only: use it on your own art; see references/replicate.md.']
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    save_json(os.path.join(o.out, 'retarget-report.json'), report)
    print('\n'.join(md))
    return report


if __name__ == '__main__':
    main()
