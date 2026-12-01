#!/usr/bin/env python3
"""Visual critic: see the animation the way an animation director does, find what's wrong with frame
numbers, fix what can be fixed automatically and check again.

An agent can write keys that pass every test and still look broken. This tool renders the motion
and reviews it:

  Onion-skin sheet (critic-sheet.png): poses overlaid with fading opacity, the root's path (is it an
  arc?), limb-tip trails, velocity arrows and squash boxes, frame numbers on every pose; plus a
  strip of evenly spaced frames. Made for eyes, human or model.

  Craft checks, each with frames, severity and the fix:
    clipping       a limb crosses the face
    floor          the character sinks through the floor or hovers when it should stand
    foot-slide     it slides while standing
    anticipation   a big move starts with no wind-up in the opposite direction
    settle         a big move stops dead, no overshoot or settle
    dead-hold      everything frozen for half a second or more (no breathing)
    twinning       left and right parts move as perfect mirrors at the same time
    spacing        a big move at constant speed (no ease in or out)
    arcs           a limb tip travels in a straight line on a big move
    strobing       a part jumps too far between two frames (needs a smear or more frames)
    volume         squash or stretch that loses or gains volume
  -> craft score 0-100, critique.md, findings.json and critic-prompt.md (a rubric for a vision
  model reviewing the sheet, so it can add what geometry can't see).

  --fix: repairs clipping, floor and sliding (retarget solver), twinning (offset and soften one
  side), dead holds (breathing), missing settles (overshoot), then re-checks, up to --rounds times.

  python3 tools/critic.py --rig rig.json --parts parts-keys.json --out review/
  python3 tools/critic.py --rig rig.json --parts parts-keys.json --fix --rounds 3 --out review/
"""
import argparse, json, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import (PROPS, apply, duration, head_units, load_json, motion_view, part_points, parts_by_name,  # noqa: E402
                        pose_at, render, rest_bbox, save_json, world, write_keys)
from retarget import head_ellipse, inside, limb_parts, lowest_y, role  # noqa: E402

SEV = {'clipping': 12, 'floor': 10, 'foot-slide': 10, 'anticipation': 6, 'settle': 6, 'dead-hold': 8, 'twinning': 7,
       'spacing': 5, 'arcs': 4, 'strobing': 6, 'volume': 5}


def runs(mask):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def analyse(rig, frames, fps):
    by = parts_by_name(rig)
    n = len(frames)
    hu = head_units(rig)
    x0, y0, x1, y1 = rest_bbox(rig)
    H = y1 - y0
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    Ms = [world(rig, f) for f in frames]
    pts = {nm: [apply(M[nm], part_points(p)) for M in Ms] for nm, p in by.items() if p['shapes']}
    findings = []

    def add(kind, f0, f1, msg, fix, auto=False):
        findings.append({'check': kind, 'from': int(f0), 'to': int(f1), 't': round(f0 / fps, 3), 'message': msg, 'fix': fix, 'auto_fix': auto})

    # clipping
    if 'head' in by:
        for nm in limb_parts(rig):
            hit = np.zeros(n, bool)
            for i, M in enumerate(Ms):
                e = head_ellipse(rig, M, 1.0)
                if e is not None and inside(pts[nm][i], e).any():
                    hit[i] = True
            for a, b in runs(hit):
                add('clipping', a, b, f'{nm} crosses the face on frames {a}-{b}', 'bend the limb around the head (critic --fix or retarget.py)', True)
    # floor and sliding
    rest = {nm: {k: (1.0 if k in ('s', 'sx', 'sy') else 0.0) for k in PROPS} for nm in by}
    floor = lowest_y(rig, rest)
    lows = np.array([max(p[i][:, 1].max() for p in pts.values()) for i in range(n)])
    sink = lows > floor + 0.02 * hu
    for a, b in runs(sink):
        add('floor', a, b, f'sinks {lows[a:b + 1].max() - floor:.1f} px through the floor on frames {a}-{b}', 'pin the lowest point to the floor (critic --fix)', True)
    standing = np.abs(lows - floor) <= 0.04 * hu
    rx = np.array([f[root]['x'] for f in frames])
    for a, b in runs(standing):
        if b - a >= 2:
            drift = float(np.ptp(rx[a:b + 1]))
            if drift > 0.06 * hu:
                add('foot-slide', a, b, f'slides {drift:.1f} px while standing on frames {a}-{b}', 'hold x through the contact (critic --fix)', True)
    # big moves: anticipation, settle, spacing
    ry = np.array([f[root]['y'] for f in frames])
    rr = np.array([f[root]['rot'] for f in frames])
    for name, sig, scale, big in (('height', ry, hu, 0.3), ('x', rx, hu, 0.3), ('turn', rr, 1.0, 25)):
        v = np.gradient(sig) * fps
        speed = np.abs(v)
        moving = speed > (big * scale) * 0.8
        for a, b in runs(moving):
            travel = abs(sig[min(n - 1, b + 1)] - sig[max(0, a - 1)])
            if travel < big * scale:
                continue
            d = np.sign(sig[min(n - 1, b + 1)] - sig[max(0, a - 1)])
            pre = sig[max(0, a - int(fps * 0.4)):a + 1]
            lo_ = max(0, a - int(fps * 0.4))
            crouch = min(frames[i][root]['s'] * frames[i][root]['sy'] for i in range(lo_, a + 1)) < 0.96 if name == 'height' else False
            if len(pre) > 2 and not ((pre - pre[0]) * -d > 0.03 * travel).any() and a > 1 and not crouch:
                add('anticipation', a, b, f'{name} move at frames {a}-{b} has no wind-up', 'add a small opposite move 3-6 frames before (squash down before a jump)', False)
            elif a <= 1:
                add('anticipation', a, b, f'{name} move starts on the first frame with no wind-up', 'start from a held pose and add an anticipation', False)
            post = sig[b:min(n, b + int(fps * 0.35))]
            if len(post) > 3 and not ((post - post[0]) * d > 0.015 * travel).any() and not ((post - post[0]) * -d > 0.015 * travel).any() and b < n - 2:
                if abs(v[b]) > 0.4 * speed[a:b + 1].max():
                    add('settle', b, min(n - 1, b + 3), f'{name} move stops dead at frame {b}', 'overshoot a little and settle over 4-8 frames (critic --fix)', True)
            seg = speed[a:b + 1]
            if len(seg) >= 6 and seg.std() / (seg.mean() + 1e-9) < 0.12:
                add('spacing', a, b, f'{name} move at frames {a}-{b} runs at constant speed', 'ease in and out (slow in, slow out); keep linear only for mechanical motion', False)
    # dead holds
    tot = np.zeros(n)
    for nm, P in pts.items():
        for i in range(1, n):
            tot[i] += np.linalg.norm(P[i] - P[i - 1], axis=1).mean()
    still = tot < 0.002 * H
    still[0] = still[1] if n > 1 else still[0]
    for a, b in runs(still):
        if (b - a + 1) / fps >= 0.5:
            add('dead-hold', a, b, f'frozen for {(b - a + 1) / fps:.2f} s (frames {a}-{b})', 'keep it alive: breathing, a blink, a small drift (critic --fix adds breathing)', True)
    # twinning
    names = list(by)
    for nm in names:
        b0, s, k = role(nm)
        if s != 'L':
            continue
        mate = nm.replace('L', 'R', 1) if f'{b0}R' in nm or True else None
        mate = next((q for q in names if role(q) == (b0, 'R', k)), None)
        if not mate:
            continue
        a_ = np.array([f[nm]['rot'] for f in frames])
        b_ = -np.array([f[mate]['rot'] for f in frames])
        if np.ptp(a_) > 8 and np.ptp(b_) > 8:
            c = np.corrcoef(a_, b_)[0, 1]
            if c > 0.985 and abs(np.ptp(a_) - np.ptp(b_)) / np.ptp(a_) < 0.1:
                add('twinning', 0, n - 1, f'{nm} and {mate} move as exact mirrors (r={c:.3f})', 'offset one side by 1-3 frames and change its amplitude 10-20% (critic --fix)', True)
    # arcs: limb tips on big moves
    for nm in limb_parts(rig):
        P = np.array([p[np.argmax(np.linalg.norm(p - pts[nm][0].mean(0), axis=1))] for p in pts[nm]])
        sp = np.linalg.norm(np.diff(P, axis=0), axis=1)
        for a, b in runs(sp > 0.03 * H):
            if b - a < 4:
                continue
            seg = P[a:b + 2]
            chord = np.linalg.norm(seg[-1] - seg[0]) + 1e-9
            u_, w_ = seg[-1] - seg[0], seg - seg[0]
            dev = np.abs(u_[0] * w_[:, 1] - u_[1] * w_[:, 0]) / chord
            if dev.max() < 0.03 * chord and chord > 0.25 * H:
                add('arcs', a, b, f'{nm} tip moves in a straight line on frames {a}-{b}', 'rotate from the joint so the tip travels on an arc', False)
    # strobing
    for nm, P in pts.items():
        jump = np.array([0] + [np.linalg.norm(P[i] - P[i - 1], axis=1).max() for i in range(1, n)])
        par = by[nm].get('parent')
        for a, b in runs(jump > 0.25 * H):
            add('strobing', a, b, f'{nm} jumps {jump[a:b + 1].max():.0f} px between frames {a}-{b}', 'add a smear (tools/smear.py) or a frame in between', False)
        del par
    # volume
    for nm, f in ((root, None),):
        vol = np.array([fr[nm]['s'] ** 2 * fr[nm]['sx'] * fr[nm]['sy'] for fr in frames])
        bad = np.abs(vol - 1) > 0.15
        for a, b in runs(bad):
            add('volume', a, b, f'{nm} volume off by {np.abs(vol[a:b + 1] - 1).max() * 100:.0f}% on frames {a}-{b}', 'when it squashes (sy down) widen it (sx = 1/sqrt(sy)); stretch narrows (critic --fix)', True)
    # dedupe overlapping same-check entries per part
    score = 100.0
    seen = {}
    for fd in findings:
        k = fd['check']
        seen[k] = seen.get(k, 0) + 1
        score -= SEV[k] / seen[k]  # repeats of the same problem cost less each time
    return findings, max(0, round(score)), {'pts': pts, 'Ms': Ms, 'floor': floor, 'root': root}


def sheet(rig, frames, fps, findings, out, every=None):
    from PIL import Image, ImageDraw
    n = len(frames)
    v = motion_view(rig, frames, pad=0.1)
    W, H = v[2] - v[0], v[3] - v[1]
    h = 520
    w = int(h * W / H)
    k = w / W
    base = Image.new('RGBA', (w, h), (255, 255, 255, 255))
    every = every or max(1, n // 10)
    idx = list(range(0, n, every))
    if idx[-1] != n - 1:
        idx.append(n - 1)
    for j, i in enumerate(idx):
        a = int(40 + 200 * (j + 1) / len(idx))
        im = render(rig, frames[i], size=(w, h), view=v, bg=None, alpha=a)
        base.alpha_composite(im)
    d = ImageDraw.Draw(base, 'RGBA')
    by = parts_by_name(rig)
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    cpath = []
    for f in frames:
        M = world(rig, f)
        c = apply(M[root], np.array([by[root]['pivot']]))[0]
        cpath.append(((c[0] - v[0]) * k, (c[1] - v[1]) * k))
    d.line(cpath, fill=(220, 40, 60, 220), width=3)
    for nm in limb_parts(rig):
        tr = []
        for f in frames:
            M = world(rig, f)
            P = apply(M[nm], part_points(by[nm]))
            q = P[np.argmax(np.linalg.norm(P - np.array(by[nm]['pivot']), axis=1))] if len(P) else (0, 0)
            tr.append(((q[0] - v[0]) * k, (q[1] - v[1]) * k))
        d.line(tr, fill=(40, 110, 230, 160), width=2)
    for i in idx[:-1]:
        x, y = cpath[i]
        x2, y2 = cpath[min(n - 1, i + 1)]
        d.line([(x, y), (x + (x2 - x) * 4, y + (y2 - y) * 4)], fill=(250, 150, 0, 230), width=2)
        d.text((x + 4, y - 12), str(i), fill=(20, 20, 20, 255))
    bad = {}
    for fd in findings:
        for i in range(fd['from'], fd['to'] + 1):
            bad.setdefault(i, fd['check'])
    # strip of frames under the onion skin, flagged frames outlined red
    sh = 120
    sw = max(1, int(sh * W / H))
    cols = min(12, n)
    pick = [int(round(c * (n - 1) / max(1, cols - 1))) for c in range(cols)]
    strip = Image.new('RGBA', (max(w, sw * cols), sh + 18), (255, 255, 255, 255))
    ds = ImageDraw.Draw(strip)
    for c, i in enumerate(pick):
        im = render(rig, frames[i], size=(sw, sh), view=v)
        strip.paste(im, (c * sw, 18))
        ds.text((c * sw + 3, 2), f'{i}' + (f' {bad[i]}' if i in bad else ''), fill=(200, 30, 30) if i in bad else (40, 40, 40))
        if i in bad:
            ds.rectangle([c * sw, 18, c * sw + sw - 1, 18 + sh - 1], outline=(220, 30, 30), width=2)
    S = Image.new('RGB', (max(w, strip.width), h + strip.height), 'white')
    S.paste(base.convert('RGB'), (0, 0))
    S.paste(strip.convert('RGB'), (0, h))
    S.save(out)


# ---------- fixes ----------
def fix(rig, frames, fps, findings):
    by = parts_by_name(rig)
    n = len(frames)
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    done = []
    kinds = {f['check'] for f in findings}
    hu = head_units(rig)
    if kinds & {'floor', 'foot-slide'}:
        rest = {nm: {k: (1.0 if k in ('s', 'sx', 'sy') else 0.0) for k in PROPS} for nm in by}
        floor = lowest_y(rig, rest)
        lows = [lowest_y(rig, f) for f in frames]
        for f, lo in zip(frames, lows):
            if lo > floor:
                f[root]['y'] -= lo - floor
        on = [abs(lowest_y(rig, f) - floor) <= 0.04 * hu for f in frames]
        from alive_core import remove_slide
        remove_slide(frames, root, on)
        done.append('pinned to the floor, sliding held')
    if 'clipping' in kinds and 'head' in by:
        from retarget import clear_limbs
        for f in frames:
            clear_limbs(rig, f, 1.06)
        done.append('limbs bent around the face')
    if 'twinning' in kinds:
        for fd in findings:
            if fd['check'] != 'twinning':
                continue
            mate = fd['message'].split(' and ')[1].split(' ')[0]
            src = [f[mate]['rot'] for f in frames]
            mean = float(np.mean(src))
            for i, f in enumerate(frames):
                j = max(0, i - 2)
                f[mate]['rot'] = mean + (src[j] - mean) * 0.85
        done.append('one side offset 2 frames and softened 15%')
    if 'settle' in kinds:
        for fd in findings:
            if fd['check'] != 'settle':
                continue
            b = fd['from']
            for prop in ('y', 'x', 'rot'):
                sig = [f[root][prop] for f in frames]
                v = (sig[b] - sig[max(0, b - 1)])
                if abs(v) < 1e-6:
                    continue
                for m in range(1, 9):
                    if b + m >= n:
                        break
                    frames[b + m][root][prop] += v * 1.6 * math.exp(-m / 2.2) * math.sin(m * math.pi / 3.5)
        done.append('overshoot and settle added after dead stops')
    if 'volume' in kinds:
        for f in frames:
            q = f[root]
            sy = q['s'] * q['sy']
            q['s'], q['sy'], q['sx'] = 1.0, sy, 1 / math.sqrt(max(0.2, sy))
        done.append('uniform scale turned into volume-keeping squash and stretch')
    if 'dead-hold' in kinds:
        for fd in findings:
            if fd['check'] != 'dead-hold':
                continue
            for i in range(fd['from'], fd['to'] + 1):
                ph = (i - fd['from']) / fps
                b_ = math.sin(2 * math.pi * ph / 3.2)
                frames[i][root]['sy'] *= 1 + 0.012 * b_
                frames[i][root]['sx'] *= 1 - 0.006 * b_
                if 'head' in frames[i]:
                    frames[i]['head']['rot'] += 1.2 * math.sin(2 * math.pi * ph / 3.2 - 0.6)
        done.append('breathing added to frozen holds')
    return frames, done


RUBRIC = '''# Review this animation sheet (critic-sheet.png)

You are an animation director. The top image overlays poses (lighter = earlier, frame numbers next
to the red path of the body); blue lines are limb-tip trails; orange arrows show speed. Below is a
strip of frames, flagged ones outlined in red.

Geometry already found: {found}. Do not repeat those; look for what geometry can't see:
1. Silhouette: is every key pose readable as a black shape? Which frame is muddy?
2. Line of action: does the body show one clear curve per key pose?
3. Weight: does it fall faster than it rises, land heavier than it leaves?
4. Appeal and acting: is there a thought before the action? Does the face match the beat?
5. Overlap: do ears, tail, limbs lag 2-6 frames behind the body and settle after it?
6. Staging: is the main action clear, or do parts cross the face or each other?
7. Timing contrast: fast and slow alternate? A held beat before the biggest hit?
Answer as a list: frame range, problem, the smallest fix (which part, which property, by how much).
Then a score 0-10 for appeal.
'''


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--parts', required=True)
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--fix', action='store_true')
    ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--target', type=int, default=90, help='stop fixing once the craft score reaches this')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig, pk = load_json(o.rig), load_json(o.parts)
    dur = duration(pk)
    n = max(3, int(round(dur * o.fps)) + 1)
    frames = [pose_at(rig, pk, i / o.fps) for i in range(n)]
    os.makedirs(o.out, exist_ok=True)
    findings, score, _ = analyse(rig, frames, o.fps)
    history = [{'round': 0, 'score': score, 'findings': len(findings)}]
    applied = []
    if o.fix:
        for r in range(1, o.rounds + 1):
            if score >= o.target or not any(f['auto_fix'] for f in findings):
                break
            frames, done = fix(rig, frames, o.fps, findings)
            applied += done
            findings, score, _ = analyse(rig, frames, o.fps)
            history.append({'round': r, 'score': score, 'findings': len(findings), 'fixed': done})
        save_json(os.path.join(o.out, 'fixed.parts-keys.json'), write_keys(rig, frames, o.fps))
    sheet(rig, frames, o.fps, findings, os.path.join(o.out, 'critic-sheet.png'))
    save_json(os.path.join(o.out, 'findings.json'), {'score': score, 'history': history, 'findings': findings})
    md = [f'# Critique: craft score {score}/100', '', f'{dur:.2f} s at {o.fps:g} fps, {n} frames. Sheet: critic-sheet.png', '']
    if len(history) > 1:
        md += ['Rounds: ' + ' -> '.join(f'{h["score"]}' for h in history) + ' (fixed: ' + '; '.join(dict.fromkeys(applied)) + ')', '']
    md += ['| check | frames | finding | fix |', '|---|---|---|---|']
    md += [f'| {f["check"]} | {f["from"]}-{f["to"]} | {f["message"]} | {f["fix"]} |' for f in findings] or ['| - | - | nothing found | - |']
    md += ['', 'Geometry cannot judge appeal, acting or silhouette: give critic-sheet.png and critic-prompt.md to a vision model or a person.']
    open(os.path.join(o.out, 'critique.md'), 'w').write('\n'.join(md) + '\n')
    found = ', '.join(sorted({f['check'] for f in findings})) or 'nothing'
    open(os.path.join(o.out, 'critic-prompt.md'), 'w').write(RUBRIC.format(found=found))
    print('\n'.join(md))
    return score, findings


if __name__ == '__main__':
    main()
