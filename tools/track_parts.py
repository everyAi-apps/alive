#!/usr/bin/env python3
"""Per-part motion copy: track every part of a character frame by frame (head, wings, arms, tail...).

motion_transfer.py copies how the whole body moves. This copies how each PART moves, so a wing
flap is copied as a wing flap and a head turn as a head turn, ready for a rig with the same parts.

  1. Parts come from a rig of the FIRST frame: tools/auto_rig.py frame0.png --out rig/ (or your own
     rig.json with the same part names, sized to the frames).
  2. Each part is aligned to every frame with ECC image alignment (robust on flat colours),
     starting from the previous frame's pose. Parts ECC loses (3D renders, moving cameras) are
     re-tracked with features + Lucas-Kanade + RANSAC (--method auto|ecc|lk).
  3. Output per part: pivot position, rotation, scale, and rotation relative to its parent
     (what you key on a rig), then simplified to pose keys with fitted eases.

Usage:
  python3 tools/track_parts.py frames/ --rig rig/rig.json --fps 30 --out parts/
  python3 tools/track_parts.py clip.mp4 --start 1 --end 3 --fps 30 --auto-rig --out parts/

Outputs: parts-tracks.json (every frame), parts-keys.json (simplified, per part), report.md
Retarget: apply each part's rot_local at your rig's matching part pivot; root part gets x/y too.
Use the motion only on your own character; see references/replicate.md for what may be copied.
"""
import argparse, json, math, os, subprocess, sys
import numpy as np
import cv2
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from motion_transfer import load_frames, simplify  # noqa: E402


def part_masks(rig, shape):
    h, w = shape
    sx, sy = w / rig['artboard'][0], h / rig['artboard'][1]
    masks = {}
    for p in rig['parts']:
        m = np.zeros((h, w), np.uint8)
        for s in p['shapes']:
            pts = np.array([[x * sx, y * sy] for x, y in s['points']], np.int32)
            cv2.fillPoly(m, [pts], 1)
        masks[p['name']] = m.astype(bool)
    return masks, sx, sy


SCALE = 1.0


def gray(path):
    im = Image.open(path).convert('L')
    if SCALE != 1.0:
        im = im.resize((round(im.width * SCALE), round(im.height * SCALE)), Image.BILINEAR)
    return cv2.GaussianBlur(np.asarray(im).astype(np.float32), (0, 0), 1.0)


def ecc(tpl, img, mask, warp, ref=None, max_jump=None):
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-5)
    try:
        cc, w = cv2.findTransformECC(tpl, img, warp.copy(), cv2.MOTION_AFFINE, crit, mask.astype(np.uint8), 5)
    except cv2.error:
        return warp, -1.0
    # reject diverged fits: silly scale/shear, or a jump far from the last pose
    a, b, c, d = w[0, 0], w[0, 1], w[1, 0], w[1, 1]
    det = a * d - b * c
    if not (0.4 < det < 2.5) or abs(a - d) > 0.5 or abs(b + c) > 0.5:
        return warp, -1.0
    if ref is not None and max_jump and np.abs(w[:, 2] - ref[:, 2]).max() > max_jump:
        return warp, -1.0
    return w, cc


def decompose(w, pivot):
    a, b, tx = w[0]
    c, d, ty = w[1]
    rot = math.degrees(math.atan2(c, a))
    s = math.sqrt(abs(a * d - b * c))
    px = a * pivot[0] + b * pivot[1] + tx
    py = c * pivot[0] + d * pivot[1] + ty
    return px, py, rot, s


def lk_track(paths, mask, pivot, fps, scale):
    """Feature tracking for one part: corners + pyramidal Lucas-Kanade with a forward-backward check and a
    RANSAC similarity per frame. Works where ECC fails: 3D renders, moving cameras, busy backgrounds."""
    load = lambda p: cv2.resize(cv2.imread(p, 0), None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale != 1 else cv2.imread(p, 0)
    prev = load(paths[0])
    m8 = (mask > 0).astype(np.uint8) * 255
    pts = cv2.goodFeaturesToTrack(prev, 200, 0.01, 3, mask=m8)
    rows, flags = [], 0
    if pts is None or len(pts) < 6:
        return None, len(paths)
    ref = pts.copy()
    acc = np.eye(3)
    lk = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    for i, pth in enumerate(paths):
        if i:
            cur = load(pth)
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, **lk)
            pb, st2, _ = cv2.calcOpticalFlowPyrLK(cur, prev, p1, None, **lk)
            ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((pb - pts).reshape(-1, 2), axis=1) < 0.8)
            pts, ref = p1[ok], ref[ok]
            if len(pts) < 30:  # re-seed inside the part's current footprint
                warped = cv2.warpAffine(m8, acc[:2], (cur.shape[1], cur.shape[0]))
                new = cv2.goodFeaturesToTrack(cur, 200, 0.01, 3, mask=warped)
                if new is not None:
                    inv = np.linalg.inv(acc)
                    back = (inv @ np.c_[new.reshape(-1, 2), np.ones(len(new))].T).T[:, :2].reshape(-1, 1, 2).astype(np.float32)
                    pts, ref = np.vstack([pts, new]), np.vstack([ref, back])
            prev = cur
        M, inl = cv2.estimateAffinePartial2D(ref, pts, method=cv2.RANSAC, ransacReprojThreshold=2.0) if len(pts) >= 3 else (None, None)
        if M is None or inl is None or inl.sum() < 8:
            flags += 1
        else:
            acc = np.vstack([M, [0, 0, 1]])
        q = acc @ np.array([pivot[0], pivot[1], 1.0])
        rows.append({'t': round(i / fps, 4), 'x': round(float(q[0] - pivot[0]) / scale, 2), 'y': round(float(q[1] - pivot[1]) / scale, 2),
                     'rot': round(float(np.degrees(np.arctan2(acc[1, 0], acc[0, 0]))), 2), 's': round(float(np.hypot(acc[0, 0], acc[1, 0])), 4)})
    return rows, flags


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input')
    ap.add_argument('--rig')
    ap.add_argument('--auto-rig', action='store_true', help='rig the first frame automatically')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--start', type=float, default=0)
    ap.add_argument('--end', type=float, default=None)
    ap.add_argument('--tolerance', type=float, default=0.03)
    ap.add_argument('--min-cc', type=float, default=0.6, help='alignment quality below this is flagged (occlusion, motion blur)')
    ap.add_argument('--method', default='auto', choices=['auto', 'ecc', 'lk'], help='ecc: image alignment (flat art); lk: feature tracking (3D renders, moving cameras); auto: ecc, then lk for parts ecc loses')
    ap.add_argument('--track-size', type=int, default=360, help='frames are tracked at this size (px, longest side) for speed')
    ap.add_argument('--out', default='parts')
    o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True)
    paths = load_frames(o.input, o.fps, o.start, o.end) if not os.path.isdir(o.input) else \
        sorted(os.path.join(o.input, f) for f in os.listdir(o.input) if f.lower().endswith(('.png', '.jpg')))
    if not paths:
        sys.exit('no frames')
    if o.auto_rig or not o.rig:
        rd = os.path.join(o.out, 'rig')
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'auto_rig.py'), paths[0], '--out', rd,
                        '--max-size', '100000'], check=True, stdout=subprocess.DEVNULL)
        o.rig = os.path.join(rd, 'rig.json')
    rig = json.load(open(o.rig))
    global SCALE
    w0, h0 = Image.open(paths[0]).size
    SCALE = min(1.0, o.track_size / max(w0, h0))
    g0 = gray(paths[0])
    masks, sx, sy = part_masks(rig, g0.shape)
    parts = {p['name']: p for p in rig['parts']}
    warps = {n: np.eye(2, 3, dtype=np.float32) for n in parts}
    rows = {n: [] for n in parts}
    flags = {n: 0 for n in parts}
    # include a thin band around each part: flat-colour parts only have texture at their edges
    band = max(3, int(min(g0.shape) * 0.008))
    tmask = {n: cv2.dilate(m.astype(np.uint8), np.ones((2 * band + 1, 2 * band + 1), np.uint8)) for n, m in masks.items()}
    prev = {n: np.eye(2, 3, dtype=np.float32) for n in parts}
    jump = 0.25 * max(g0.shape)  # most a part's warp may change in one frame
    for i, pth in enumerate(paths):
        g = gray(pth) if i else g0
        for n, p in parts.items():
            if tmask[n].sum() < 30:
                continue
            if i:
                guess = (warps[n] + (warps[n] - prev[n]) * 0.8).astype(np.float32)  # constant-velocity guess
                w1, cc1 = ecc(g0, g, tmask[n], guess, warps[n], jump)
                w2, cc2 = ecc(g0, g, tmask[n], warps[n], warps[n], jump) if cc1 < 0.9 else (w1, cc1)
                w, cc = (w1, cc1) if cc1 >= cc2 else (w2, cc2)
                if cc < 0.9:  # fast or ambiguous move: search rotations around the pivot
                    pvx, pvy = p['pivot'][0] * sx, p['pivot'][1] * sy
                    for dr in (-16, -8, 8, 16):
                        R = cv2.getRotationMatrix2D((pvx, pvy), -dr, 1.0)
                        W = np.vstack([warps[n], [0, 0, 1]]) @ np.vstack([R, [0, 0, 1]])
                        wt, ct = ecc(g0, g, tmask[n], W[:2].astype(np.float32), warps[n], jump)
                        if ct > cc:
                            w, cc = wt, ct
                prev[n] = warps[n]
                if cc < o.min_cc:
                    cc_hold = True  # keep the last good pose instead of a bad fit
                else:
                    warps[n] = w
                if cc < o.min_cc:
                    flags[n] += 1
            pv = (p['pivot'][0] * sx, p['pivot'][1] * sy)
            px, py, rot, s = decompose(warps[n], pv)
            rows[n].append({'t': round(i / o.fps, 4), 'x': round(float(px - pv[0]) / SCALE, 2), 'y': round(float(py - pv[1]) / SCALE, 2),
                            'rot': round(float(rot), 2), 's': round(float(s), 4)})
    # feature tracking where alignment lost the part (or everywhere with --method lk)
    for n, p in parts.items():
        if tmask[n].sum() < 30:
            continue
        if o.method == 'lk' or (o.method == 'auto' and flags[n] > 0.3 * len(paths)):
            pv = (p['pivot'][0] * sx, p['pivot'][1] * sy)
            r2, f2 = lk_track(paths, masks[n].astype(np.uint8), pv, o.fps, SCALE)
            if r2 is not None and (o.method == 'lk' or f2 < flags[n]):
                rows[n], flags[n] = r2, f2
                print(f'{n}: feature tracking ({f2} low-quality frames)')
    # local rotation relative to parent (what a rig keys)
    for n, p in parts.items():
        par = p.get('parent')
        for k, r in enumerate(rows[n]):
            pr = rows[par][k]['rot'] if par in rows and rows[par] else 0.0
            r['rot_local'] = round(r['rot'] - pr, 2)
    # parts that could not be followed most of the time are held still instead of jittering
    held = []
    for n in parts:
        if rows[n] and flags[n] > 0.3 * len(rows[n]):
            for r in rows[n]:
                r['rot'] = rows[parts[n]['parent']][rows[n].index(r)]['rot'] if parts[n].get('parent') in rows else 0.0
                r['rot_local'] = 0.0
                r['s'] = 1.0
            held.append(n)
    keys, report = {}, ['# Per-part motion', '', f'{len(paths)} frames at {o.fps} fps; rig {o.rig}', '',
                        '| part | parent | rot range (local) | keys | low-quality frames |', '|---|---|---|---|---|']
    for n, p in parts.items():
        tr = rows[n]
        if not tr:
            continue
        props = ['x', 'y', 'rot', 's'] if not p.get('parent') else ['rot_local', 's']
        k, err = simplify(tr, props, o.tolerance)
        keys[n] = {'parent': p.get('parent'), 'pivot': p['pivot'], 'keys': k}
        rl = [r['rot_local'] for r in tr]
        report.append(f"| {n} | {p.get('parent') or '-'} | {min(rl):.1f} to {max(rl):.1f} deg | {len(k)} | {flags[n]} |")
    json.dump(rows, open(os.path.join(o.out, 'parts-tracks.json'), 'w'))
    json.dump(keys, open(os.path.join(o.out, 'parts-keys.json'), 'w'), indent=1)
    if held:
        report += ['', f"Held still (could not be followed in over 30% of frames: too small, hidden or merged with a neighbour): {', '.join(held)}"]
    report += ['', 'Low-quality frames mean the part was hidden, blurred or changed shape; check those frames by eye.']
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(report) + '\n')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
