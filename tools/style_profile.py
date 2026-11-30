#!/usr/bin/env python3
"""Measure the *style* of a reference (not its drawings) so it can be rebuilt as original art.

Reads frames or stills and reports the things that make a look: how many colours,
how saturated and bright, how much contrast, flat fills or gradients, outlines or not,
hard or soft edges, warm or cool, and the dominant hue families. The palette is
reported so you can MAP it to your own (tools/palette_map.py), not reuse it.

Usage:
  python3 tools/style_profile.py frames/ --roi 0,40,360,360 --k 8 --out style.json
  python3 tools/style_profile.py a.png b.png
"""
import argparse, glob, json, os, sys
import numpy as np
from PIL import Image, ImageFilter


def load(paths, roi, max_frames=24):
    files = []
    for p in paths:
        files += sorted(glob.glob(os.path.join(p, '*.png')) + glob.glob(os.path.join(p, '*.jpg'))) if os.path.isdir(p) else [p]
    if not files:
        sys.exit('no images found')
    step = max(1, len(files) // max_frames)
    ims = []
    for f in files[::step]:
        im = Image.open(f).convert('RGB')
        if roi:
            x, y, w, h = roi
            im = im.crop((x, y, x + w, y + h))
        ims.append(im)
    return ims


def srgb_to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def kmeans(x, k, iters=25, seed=0):
    rng = np.random.default_rng(seed)
    c = x[rng.choice(len(x), k, replace=False)]
    for _ in range(iters):
        d = ((x[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            m = x[lab == j]
            if len(m):
                c[j] = m.mean(0)
    return c, np.bincount(lab, minlength=k) / len(x)


def palette(ims, k):
    px = np.concatenate([np.asarray(im.resize((96, int(96 * im.height / im.width)))).reshape(-1, 3) for im in ims]).astype(float)
    lab = srgb_to_lab(px)
    c, w = kmeans(lab, k)
    # representative sRGB for each cluster (mean of member pixels)
    d = ((lab[:, None, :] - c[None]) ** 2).sum(-1).argmin(1)
    rgb = [px[d == j].mean(0) if (d == j).any() else np.zeros(3) for j in range(k)]
    order = np.argsort(-w)
    return [{'hex': '#%02x%02x%02x' % tuple(int(v) for v in rgb[j]), 'lab': [round(float(v), 1) for v in c[j]], 'share': round(float(w[j]), 3)} for j in order]


def profile(ims, k=8):
    pal = palette(ims, k)
    hsv = np.concatenate([np.asarray(im.convert('HSV')).reshape(-1, 3) for im in ims]).astype(float) / 255
    L = np.concatenate([srgb_to_lab(np.asarray(im).astype(float))[..., 0].ravel() for im in ims])
    grads, edges, dark_edges = [], [], []
    for im in ims:
        g = np.asarray(im.convert('L')).astype(float)
        gx, gy = np.abs(np.diff(g, axis=1))[:-1], np.abs(np.diff(g, axis=0))[:, :-1]
        mag = np.hypot(gx, gy)
        grads.append(mag.ravel())
        e = mag > 40
        edges.append(e.mean())
        dark = g[:-1, :-1] < 50
        dark_edges.append((e & dark).sum() / max(1, e.sum()))
    mag = np.concatenate(grads)
    flat = float((mag < 2).mean())
    ramp = float(((mag >= 2) & (mag < 12)).mean())
    sharp = float((mag >= 40).mean())
    sat, val, hue = hsv[:, 1], hsv[:, 2], hsv[:, 0]
    colourful = sat > 0.25
    warm = float(((hue < 0.17) | (hue > 0.92))[colourful].mean()) if colourful.any() else 0.0
    hist = np.histogram(hue[colourful], bins=12, range=(0, 1))[0] if colourful.any() else np.zeros(12)
    names = ['red', 'orange', 'yellow', 'yellow-green', 'green', 'green-cyan', 'cyan', 'azure', 'blue', 'violet', 'magenta', 'rose']
    fam = [names[i] for i in np.argsort(-hist)[:3] if hist[i] > 0.05 * max(1, hist.sum())]
    sig = [p for p in pal if p['share'] >= 0.03]
    return {
        'colours_used': len(sig),
        'palette': pal,
        'hue_families': fam,
        'warm_share': round(warm, 2),
        'saturation_mean': round(float(sat.mean()), 2),
        'brightness_mean': round(float(val.mean()), 2),
        'contrast_L_std': round(float(L.std()), 1),
        'flat_fill_share': round(flat, 2),
        'gradient_share': round(ramp, 2),
        'hard_edge_share': round(sharp, 3),
        'outline_share_of_edges': round(float(np.mean(dark_edges)), 2),
        'look': describe(flat, ramp, float(np.mean(dark_edges)), float(sat.mean()), len(sig)),
    }


def describe(flat, ramp, outline, sat, n):
    bits = ['flat vector fills' if flat > 0.55 else 'soft painted shading' if ramp > 0.35 else 'mixed flat and shaded']
    bits.append('dark outlines' if outline > 0.35 else 'no outlines (shape-to-shape edges)')
    bits.append('saturated' if sat > 0.5 else 'muted' if sat < 0.25 else 'medium saturation')
    bits.append(f'{n} main colours')
    return ', '.join(bits)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('inputs', nargs='+')
    a.add_argument('--roi', help='x,y,w,h crop')
    a.add_argument('--k', type=int, default=8)
    a.add_argument('--out')
    o = a.parse_args()
    roi = [int(v) for v in o.roi.split(',')] if o.roi else None
    r = profile(load(o.inputs, roi), o.k)
    js = json.dumps(r, indent=2)
    if o.out:
        open(o.out, 'w').write(js)
    print(js)


if __name__ == '__main__':
    main()
