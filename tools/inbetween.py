#!/usr/bin/env python3
"""Inbetween drawn frames: turn a 4-frame sprite strip into 8 or 12 smooth frames, or fill the gap
between two keyframe drawings - no model, runs anywhere.

AI inbetweening (ToonCrafter, TPS line inbetweening at AAAI 2025, LayerInbetween at SIGGRAPH 2026)
is research's answer to the most tedious job in 2D. This is the dependable classical core of it:

  1. dense correspondence both ways (DIS optical flow on the drawings, alpha-aware)
  2. forward-backward consistency: where the two disagree (occlusions: a leg passing behind the
     other), each pixel comes from the frame that actually sees it, not a ghost of both
  3. each inbetween warps A forward and B backward to time t and mixes them by t, alpha included
  4. --spacing ease puts the inbetweens closer to the keys (slow in, slow out) instead of evenly

  python3 tools/inbetween.py strip walk.webp --frames 4 --insert 1 --loop --out walk8.webp
  python3 tools/inbetween.py pair key1.png key2.png --count 3 --spacing ease --out inb/
Check the output: big changes in shape (a turn, a new arm appearing) still need a drawn key; the
tool reports the frames with the largest disagreement so you know where to draw one.
"""
import argparse, os, sys

import numpy as np
import cv2
from PIL import Image


def coarse(a, b):
    """Shape-level correspondence: match the separate pieces of the two drawings (by size and colour) and
    move each by its centroid shift. Flat-colour art has no texture for optical flow to follow inside a
    shape, so big moves need this start."""
    h, w = a.shape[:2]
    init = np.zeros((h, w, 2), np.float32)
    comps = []
    for img in (a, b):
        m = (img[..., 3] > 40).astype(np.uint8)
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
        cs = []
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] < 30:
                continue
            col = img[lab == i][:, :3].mean(0)
            cs.append({'i': i, 'area': st[i, cv2.CC_STAT_AREA], 'c': cen[i], 'col': col, 'lab': lab})
        comps.append(cs)
    used = set()
    for ca in sorted(comps[0], key=lambda c: -c['area']):
        best = None
        for j, cb in enumerate(comps[1]):
            if j in used:
                continue
            cost = abs(np.log(ca['area'] / cb['area'])) * 3 + np.linalg.norm(ca['col'] - cb['col']) / 60 + np.linalg.norm(ca['c'] - cb['c']) / max(h, w)
            if best is None or cost < best[0]:
                best = (cost, j, cb)
        if best and best[0] < 2.5:
            used.add(best[1])
            d = best[2]['c'] - ca['c']
            region = cv2.dilate((ca['lab'] == ca['i']).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            init[region] = d
    return init


def flow(a, b):
    ga = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2GRAY)
    gb = cv2.cvtColor(b[..., :3], cv2.COLOR_RGB2GRAY)
    # alpha drives the match too, so shapes on a transparent background line up
    ga = cv2.addWeighted(ga, 0.6, a[..., 3], 0.4, 0)
    gb = cv2.addWeighted(gb, 0.6, b[..., 3], 0.4, 0)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    init = coarse(a, b)
    if np.abs(init).max() > 0.5:
        dis.setUseSpatialPropagation(True)
        return dis.calc(ga, gb, init.copy())
    return dis.calc(ga, gb, None)


def warp(img, fl, t):
    h, w = img.shape[:2]
    xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(img, xx - fl[..., 0] * t, yy - fl[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def inbetween(a, b, t):
    """a, b RGBA uint8 -> frame at t (0..1) and a disagreement score."""
    fab, fba = flow(a, b), flow(b, a)
    h, w = a.shape[:2]
    xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    # consistency: following A->B then B->A should come back
    back = cv2.remap(fba, xx + fab[..., 0], yy + fab[..., 1], cv2.INTER_LINEAR)
    err_a = np.linalg.norm(fab + back, axis=2)
    fwd = cv2.remap(fab, xx + fba[..., 0], yy + fba[..., 1], cv2.INTER_LINEAR)
    err_b = np.linalg.norm(fba + fwd, axis=2)
    # warp each source toward t (backward mapping with the flow at the target, a standard approximation)
    wa = warp(a.astype(np.float32), fab_target(fab, t), 1.0)
    wb = warp(b.astype(np.float32), fab_target(fba, 1 - t), 1.0)
    ea = warp(err_a.astype(np.float32), fab_target(fab, t), 1.0)
    eb = warp(err_b.astype(np.float32), fab_target(fba, 1 - t), 1.0)
    ca = np.exp(-ea / 2.0) * (1 - t)
    cb = np.exp(-eb / 2.0) * t
    s = ca + cb + 1e-6
    wa_ = (ca / s)[..., None]
    pa = wa.copy()
    pb = wb.copy()
    # premultiplied mix so edges don't halo
    for p in (pa, pb):
        p[..., :3] *= p[..., 3:4] / 255
    out = pa * wa_ + pb * (1 - wa_)
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 1, out[..., :3] / np.maximum(al, 1) * 255, 0)
    score = float(np.median(np.concatenate([err_a[a[..., 3] > 40], err_b[b[..., 3] > 40]])) if (a[..., 3] > 40).any() else 0)
    return np.clip(out, 0, 255).astype(np.uint8), score


def fab_target(f, t):
    """Flow used to pull a source image to time t: the source pixel at x - t*f(x)."""
    return f * t


def spaced(count, mode):
    ts = [(i + 1) / (count + 1) for i in range(count)]
    if mode == 'ease':
        ts = [0.5 - 0.5 * np.cos(np.pi * t) for t in ts]
    return ts


def load_rgba(p):
    return np.asarray(Image.open(p).convert('RGBA')).copy()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s1 = sub.add_parser('strip')
    s1.add_argument('strip')
    s1.add_argument('--frames', type=int, required=True, help='frames side by side in the strip')
    s1.add_argument('--insert', type=int, default=1, help='new frames between each pair')
    s1.add_argument('--loop', action='store_true', help='also inbetween last -> first')
    s1.add_argument('--out', required=True)
    s2 = sub.add_parser('pair')
    s2.add_argument('a')
    s2.add_argument('b')
    s2.add_argument('--count', type=int, default=1)
    s2.add_argument('--spacing', choices=['even', 'ease'], default='even')
    s2.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    if o.cmd == 'pair':
        a, b = load_rgba(o.a), load_rgba(o.b)
        os.makedirs(o.out, exist_ok=True)
        Image.fromarray(a).save(os.path.join(o.out, 'f_0000.png'))
        scores = []
        for i, t in enumerate(spaced(o.count, o.spacing)):
            f, sc = inbetween(a, b, t)
            scores.append(sc)
            Image.fromarray(f).save(os.path.join(o.out, f'f_{i + 1:04d}.png'))
        Image.fromarray(b).save(os.path.join(o.out, f'f_{o.count + 1:04d}.png'))
        print(f'{o.count} inbetweens -> {o.out} (disagreement {max(scores):.2f} px; above ~3 px draw a key instead)')
        return scores
    S = load_rgba(o.strip)
    w = S.shape[1] // o.frames
    keys = [S[:, i * w:(i + 1) * w] for i in range(o.frames)]
    pairs = list(zip(keys, keys[1:] + ([keys[0]] if o.loop else [])))
    out, worst = [], []
    for k, (a, b) in enumerate(pairs):
        out.append(a)
        for t in spaced(o.insert, 'even'):
            f, sc = inbetween(a, b, t)
            out.append(f)
            worst.append((sc, k))
    if not o.loop:
        out.append(keys[-1])
    strip = np.concatenate(out, axis=1)
    ext = os.path.splitext(o.out)[1].lower()
    Image.fromarray(strip).save(o.out, **({'quality': 90, 'method': 6} if ext == '.webp' else {}))
    w_ = max(worst) if worst else (0, 0)
    print(f'{o.frames} frames -> {len(out)} frames ({o.out}); hardest gap after frame {w_[1]} (disagreement {w_[0]:.2f} px)')
    return len(out)


if __name__ == '__main__':
    main()
