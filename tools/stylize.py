#!/usr/bin/env python3
"""Style library: put one animation in many looks - and move each look the way it should move.

Each style is LOOK + MOTION (references/styles.md). The look is built from four dials (shape,
colour, line, texture); the motion rule is part of the style, because a paper cut-out that moves at
smooth 60 fps looks wrong and a risograph that doesn't boil looks digital:

  style       look                                              motion rule
  cutout      flat posterised shapes, paper grain, drop shadow  12 fps steps, 1 px jitter per step
  riso        2-3 inks, halftone, misregistration, grain        12 fps, ink misregistration drifts
  halftone    pop-art dots on flat colour, bold outline         12 fps
  cel         flat colour with one shadow band, ink outline     on twos (12 fps)
  watercolor  soft bleed, darker pooled edges, paper            line/edge boil every 3 frames
  noir        hard black and white, grain, vignette             smooth, slow
  neon        dark ground, glowing edges                        smooth with a flicker
  lineart     variable-width lines only                         line boil on twos
  pixel       low-res with a limited palette                    8-12 fps
  clay        soft shading, rounded highlights, fingerprint noise   12 fps stop-motion jitter

  python3 tools/stylize.py frames/ --style riso --out riso/ [--video riso.mp4] [--fps 30]
  python3 tools/stylize.py frames/ --style all --out styles/ --sheet styles.png    (contact sheet of every style)
  python3 tools/stylize.py hero.png --style cutout --out cutout/                    (one picture)
The dials can be overridden: --colours 5 --line 2 --grain 0.08 --step 2.
"""
import argparse, glob, os, subprocess, sys

import numpy as np
import cv2
from PIL import Image, ImageDraw

STYLES = {
    'cutout': dict(colours=6, line=0, grain=0.06, step=2.5, jitter=1.0, shadow=True),
    'riso': dict(colours=3, line=0, grain=0.10, step=2.5, misreg=3, halftone=5),
    'halftone': dict(colours=5, line=2, grain=0.0, step=2.5, halftone=6),
    'cel': dict(colours=8, line=2, grain=0.0, step=2, bands=2),
    'watercolor': dict(colours=10, line=0, grain=0.08, step=1, bleed=True, boil=3),
    'noir': dict(colours=2, line=0, grain=0.12, step=1, bw=True, vignette=True),
    'neon': dict(colours=0, line=2, grain=0.0, step=1, neon=True),
    'lineart': dict(colours=0, line=2, grain=0.0, step=2, boil=2, lineonly=True),
    'pixel': dict(colours=12, line=0, grain=0.0, step=3, pixel=6),
    'clay': dict(colours=12, line=0, grain=0.05, step=2.5, jitter=0.7, clay=True),
}


def quantize(img, k, seed=0):
    Z = img.reshape(-1, 3).astype(np.float32)
    sample = Z[np.random.default_rng(seed).choice(len(Z), min(len(Z), 20000), replace=False)]
    k = max(2, min(k, len(np.unique(sample, axis=0))))
    _, lab, cen = cv2.kmeans(Z, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    return cen[lab.ravel()].reshape(img.shape).astype(np.uint8), cen.astype(np.uint8)


def grain(img, amount, rng):
    if amount <= 0:
        return img
    n = rng.normal(0, 255 * amount, img.shape[:2])[..., None]
    paper = cv2.GaussianBlur(rng.normal(0, 1, img.shape[:2]), (0, 0), 3)[..., None] * 255 * amount * 0.6
    return np.clip(img.astype(float) + n * 0.5 + paper, 0, 255).astype(np.uint8)


def edges(img, width, boil_rng=None):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    e = cv2.Canny(g, 40, 120)
    if boil_rng is not None:
        h, w = e.shape
        dx = cv2.GaussianBlur(boil_rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 6) * 25
        dy = cv2.GaussianBlur(boil_rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 6) * 25
        xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        e = cv2.remap(e, xx + dx, yy + dy, cv2.INTER_LINEAR)
    if width > 1:
        e = cv2.dilate(e, np.ones((width, width), np.uint8))
    return e > 60


def halftone(img, cell, ink=None):
    h, w = img.shape[:2]
    out = Image.new('RGB', (w, h), (250, 247, 240))
    d = ImageDraw.Draw(out)
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(float) / 255
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            v = 1 - g[y:y + cell, x:x + cell].mean()
            r = cell * 0.62 * np.sqrt(v)
            if r > 0.4:
                col = tuple(int(c) for c in (ink if ink is not None else img[min(h - 1, y + cell // 2), min(w - 1, x + cell // 2)]))
                d.ellipse([x + cell / 2 - r, y + cell / 2 - r, x + cell / 2 + r, y + cell / 2 + r], fill=col)
    return np.asarray(out)


def style_frame(img, name, k, i, o):
    s = dict(STYLES[name])
    for key in ('colours', 'line', 'grain', 'step'):
        v = getattr(o, key, None)
        if v is not None:
            s[key] = v
    rng = np.random.default_rng(1000 + i)
    h, w = img.shape[:2]
    bgmask = (np.abs(img.astype(int) - img[0, 0].astype(int)).sum(2) < 24)
    out = img.copy()
    if s.get('pixel'):
        p = s['pixel']
        small = cv2.resize(img, (max(1, w // p), max(1, h // p)), interpolation=cv2.INTER_AREA)
        small, _ = quantize(small, s['colours'])
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    if s.get('bw'):
        g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        g = cv2.equalizeHist(g)
        g = np.where(g > 140, 235, np.where(g > 70, 90, 12)).astype(np.uint8)
        out = np.dstack([g] * 3)
    elif s.get('neon'):
        e = edges(img, 2).astype(np.uint8) * 255
        col = cv2.applyColorMap(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), cv2.COLORMAP_COOL)[..., ::-1]
        glow = cv2.GaussianBlur(e, (0, 0), 6)[..., None] / 255.0
        flick = 0.85 + 0.15 * rng.random()
        out = np.clip(np.full_like(img, 12) + col * (e[..., None] / 255.0) * flick + col * glow * 1.4 * flick, 0, 255).astype(np.uint8)
        return out
    elif s.get('lineonly'):
        e = edges(img, s['line'], np.random.default_rng(i // max(1, s.get('boil', 2))))
        out = np.full_like(img, 248)
        out[e] = (30, 28, 35)
        return out
    else:
        if s['colours']:
            out, cen = quantize(img, s['colours'])
        if s.get('bands'):
            # cel: one shadow band per colour from luminance
            g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (0, 0), 3)
            shade = (g < np.percentile(g[~bgmask] if (~bgmask).any() else g, 35))[..., None]
            out = np.where(shade, (out * 0.78).astype(np.uint8), out)
        if s.get('clay'):
            g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(float), (0, 0), 6)
            gx, gy = np.gradient(g)
            light = np.clip(0.9 - (gx - gy) * 0.02, 0.7, 1.15)[..., None]
            fp = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.5)[..., None] * 6
            out = np.clip(out * light + fp, 0, 255).astype(np.uint8)
        if s.get('bleed'):
            soft = cv2.GaussianBlur(out, (0, 0), 3)
            e = cv2.Canny(cv2.cvtColor(out, cv2.COLOR_RGB2GRAY), 20, 60)
            pool = cv2.GaussianBlur(e.astype(float), (0, 0), 2.5)[..., None] / 255
            jit = np.random.default_rng(i // max(1, s.get('boil', 3)))
            dx = cv2.GaussianBlur(jit.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 8) * 18
            xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
            soft = cv2.remap(soft, xx + dx, yy + dx * 0.6, cv2.INTER_LINEAR)
            out = np.clip(soft * (1 - pool * 0.35) + 255 * 0.08 * (1 - pool), 0, 255).astype(np.uint8)
        if s.get('halftone'):
            if s.get('misreg'):
                # two inks (fluorescent pink, blue) on off-white paper; pink drifts out of register
                paper = np.array([247, 243, 234], float)
                inks = [np.array([255, 72, 176], float), np.array([0, 120, 191], float)]
                g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(float) / 255
                hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(float)
                amounts = [np.clip(hsv[..., 1] / 255 * 1.2, 0, 1) * (g < 0.97), np.clip((0.75 - g) / 0.75, 0, 1)]
                base = np.ones_like(img, float) * paper
                for j, (ink, amt) in enumerate(zip(inks, amounts)):
                    off = int(round(s['misreg'] * np.sin(i * 0.7 + j * 2.1))) if j == 0 else 0
                    dots = halftone(np.dstack([((1 - np.roll(amt, off, axis=1)) * 255).astype(np.uint8)] * 3), s['halftone'], (0, 0, 0))
                    cov = (dots.astype(float).sum(2) < 300)[..., None] * 0.85
                    base = base * (1 - cov) + base * (ink / 255) * cov
                out = np.clip(base, 0, 255).astype(np.uint8)
            else:
                out = halftone(out, s["halftone"]).copy()
        if s['line']:
            out[edges(img, s['line'])] = (25, 22, 30)
        if s.get('shadow'):
            m = (~bgmask).astype(np.uint8)
            sh = cv2.GaussianBlur(np.roll(np.roll(m, 4, 0), 4, 1).astype(float), (0, 0), 2)[..., None]
            out = np.where((m[..., None] == 0), np.clip(out * (1 - sh * 0.35), 0, 255).astype(np.uint8), out)
    if s.get('jitter'):
        j = s['jitter']
        M = np.float32([[1, 0, rng.uniform(-j, j)], [0, 1, rng.uniform(-j, j)]])
        out = cv2.warpAffine(out, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    if s.get('vignette'):
        yy, xx = np.mgrid[0:h, 0:w]
        v = 1 - 0.55 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        out = np.clip(out * np.clip(v, 0.35, 1)[..., None], 0, 255).astype(np.uint8)
    return grain(out, s['grain'], rng)


def run(paths, name, o, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    step = getattr(o, 'step', None) or STYLES[name]['step']
    outs = []
    last, last_i = None, -1e9
    for i, p in enumerate(paths):
        img = np.array(Image.open(p).convert("RGB"))
        held = int(i // step)
        if held != last_i:
            last = style_frame(img, name, held, held, o)
            last_i = held
        q = os.path.join(out_dir, f'f_{i:04d}.png')
        Image.fromarray(last).save(q)
        outs.append(q)
    return outs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src', help='a folder of frames or one image')
    ap.add_argument('--style', default='all', help=', '.join(STYLES) + ' or all')
    ap.add_argument('--colours', type=int)
    ap.add_argument('--line', type=int)
    ap.add_argument('--grain', type=float)
    ap.add_argument('--step', type=float, help='hold each look for this many source frames (2 = on twos)')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--video', help='also write an MP4 (one style only)')
    ap.add_argument('--sheet', help='contact sheet PNG')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    paths = sorted(glob.glob(os.path.join(o.src, '*.png')) + glob.glob(os.path.join(o.src, '*.jpg'))) if os.path.isdir(o.src) else [o.src]
    names = list(STYLES) if o.style == 'all' else o.style.split(',')
    results = {}
    for n in names:
        results[n] = run(paths, n, o, os.path.join(o.out, n) if len(names) > 1 else o.out)
    if o.video and len(names) == 1:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(o.fps), '-i', os.path.join(o.out, 'f_%04d.png'),
                        '-pix_fmt', 'yuv420p', '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', o.video], check=True)
    if o.sheet:
        picks = [0, len(paths) // 2, len(paths) - 1] if len(paths) > 2 else list(range(len(paths)))
        th = 140
        im0 = Image.open(paths[0])
        tw = int(th * im0.width / im0.height)
        S = Image.new('RGB', (tw * len(picks) + 90, th * (len(names) + 1)), 'white')
        d = ImageDraw.Draw(S)
        d.text((4, th // 2), 'source', fill=(30, 30, 30))
        for c, j in enumerate(picks):
            S.paste(Image.open(paths[j]).convert('RGB').resize((tw, th)), (90 + c * tw, 0))
        for r, n in enumerate(names):
            d.text((4, (r + 1) * th + th // 2), n, fill=(30, 30, 30))
            for c, j in enumerate(picks):
                S.paste(Image.open(results[n][j]).resize((tw, th)), (90 + c * tw, (r + 1) * th))
        S.save(o.sheet)
    print(f'{len(paths)} frames x {len(names)} styles -> {o.out}' + (f'; sheet {o.sheet}' if o.sheet else ''))


if __name__ == '__main__':
    main()
