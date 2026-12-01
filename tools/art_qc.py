#!/usr/bin/env python3
"""Art QC: the checks an art director runs on a drawing before it gets animated - for pictures made
by people, by image models or by code. Part of Alive's drawing kit (references/art/drawing.md).

  silhouette  fill the character black: is it still readable? (solidity, holes, thin bits that
              vanish at small sizes)
  small size  does it survive at 64, 40 and 24 px (app icons, list rows, notifications)?
  value       squint test: does it read in grey alone? value range and how much the subject stands
              apart from the background (contrast ratio)
  palette     how many colours it really uses, the dominant ones, saturation spread
  plastic     the "glossy AI look": large smooth gradients with no texture or line plus specular
              hotspots (effects_collins' point: it's art direction, not the AI) -> suggests line,
              texture or flat shapes
  focus       where the eye lands first (strongest contrast) vs the rule of thirds

Writes qc-sheet.png (original, silhouette, squint, 64/40/24 px) and qc.md with a score per check and
what to change. Run it in the draw -> check -> fix loop until every check passes.

  python3 tools/art_qc.py character.png --out qc/
  python3 tools/art_qc.py frames/f_0001.png --bg "#ffffff" --out qc/
"""
import argparse, json, math, os, sys

import numpy as np
import cv2
from PIL import Image, ImageDraw


def load(path, bg):
    im = Image.open(path)
    rgba = np.asarray(im.convert('RGBA'))
    if (im.mode in ('RGBA', 'LA') or 'transparency' in im.info) and (rgba[..., 3] < 250).mean() > 0.01:
        fg = rgba[..., 3] > 40
        # judge the art against white (where it will usually sit) unless told otherwise
        a_ = rgba[..., 3:4] / 255.0
        bgc = np.array([int((bg or '#ffffff').lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)])
        rgb = (rgba[..., :3] * a_ + bgc * (1 - a_)).astype(np.uint8)
    else:
        rgb = np.asarray(im.convert('RGB'))
        if bg:
            c = np.array([int(bg.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)])
        else:
            edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
            c = np.median(edge, axis=0)
        fg = np.linalg.norm(rgb.astype(float) - c, axis=2) > 28
        fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    return rgb, fg


def rel_lum(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def check(rgb, fg):
    res = {}
    H, W = fg.shape
    m = fg.astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    big = st[1:, cv2.CC_STAT_AREA].max() if n > 1 else 0
    pieces = int(((st[1:, cv2.CC_STAT_AREA] > 0.01 * big)).sum()) if n > 1 else 0
    cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    holes = sum(1 for c, h in zip(cnts, hier[0] if hier is not None else []) if h[3] >= 0 and cv2.contourArea(c) > 0.002 * m.sum())
    area = m.sum()
    hull = cv2.convexHull(np.concatenate(cnts)) if cnts else None
    solidity = float(area / max(1, cv2.contourArea(hull))) if hull is not None else 0
    # thin bits: what a 40 px version loses
    ys, xs = np.nonzero(m)
    crop = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if len(ys) else m
    s = 40 / max(crop.shape)
    small = cv2.resize(crop * 255, (max(1, int(crop.shape[1] * s)), max(1, int(crop.shape[0] * s))), interpolation=cv2.INTER_AREA) > 127
    opened = cv2.morphologyEx(small.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    lost = float(1 - opened.sum() / max(1, small.sum()))
    res['silhouette'] = {'pieces': pieces, 'holes': holes, 'solidity': round(solidity, 3), 'lost_at_40px': round(lost, 3),
                         'pass': pieces <= 3 and lost < 0.12 and solidity > 0.45}
    # value / squint
    L = rel_lum(rgb.astype(float))
    if fg.any() and (~fg).any():
        lf, lb = float(np.median(L[fg])), float(np.median(L[~fg]))
        ratio = (max(lf, lb) + 0.05) / (min(lf, lb) + 0.05)
    else:
        ratio = 1.0
    g = (L[fg] if fg.any() else L.ravel())
    vrange = float(np.percentile(g, 95) - np.percentile(g, 5))
    res['value'] = {'subject_vs_background_contrast': round(ratio, 2), 'value_range': round(vrange, 3),
                    'pass': ratio >= 1.6 and vrange >= 0.12}
    # palette
    px = rgb[fg] if fg.any() else rgb.reshape(-1, 3)
    if len(px) > 20000:
        px = px[np.random.default_rng(0).choice(len(px), 20000, replace=False)]
    lab_px = cv2.cvtColor(px.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    K = min(12, max(2, len(np.unique(px, axis=0))))
    _, labels, centers = cv2.kmeans(lab_px, K, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=K) / len(labels)
    # merge clusters closer than dE 12
    keep = []
    for i in np.argsort(-counts):
        if all(np.linalg.norm(centers[i] - centers[j]) > 12 for j in keep):
            keep.append(i)
    used = [i for i in keep if counts[i] > 0.01]
    rgbc = cv2.cvtColor(centers[used].reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_LAB2RGB).reshape(-1, 3)
    hsv = cv2.cvtColor(px.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV).reshape(-1, 3)
    res['palette'] = {'colours': len(used), 'dominant': ['#%02x%02x%02x' % tuple(c) for c in rgbc[:6]],
                      'saturation_spread': round(float(np.std(hsv[:, 1]) / 255), 3), 'pass': 2 <= len(used) <= 9}
    # plastic: smooth large gradients without texture or line + specular hotspots
    gray = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(float)
    lap = np.abs(cv2.Laplacian(gray, cv2.CV_64F))
    gx = np.abs(cv2.Sobel(gray, cv2.CV_64F, 1, 0)) + np.abs(cv2.Sobel(gray, cv2.CV_64F, 0, 1))
    inner = cv2.erode(m, np.ones((5, 5), np.uint8)).astype(bool)
    if inner.sum() > 100:
        smooth_grad = float(((gx[inner] > 4) & (gx[inner] < 40) & (lap[inner] < 6)).mean())
        v = hsv[:, 2].astype(float) / 255
        sat = hsv[:, 1].astype(float) / 255
        spec = float(((v > 0.92) & (sat < 0.15)).mean())
        edges = cv2.Canny(gray.astype(np.uint8), 60, 140) > 0
        line = float(edges[inner].mean())
    else:
        smooth_grad, spec, line = 0.0, 0.0, 0.0
    plastic = smooth_grad * 1.4 + spec * 3 - line * 2
    res['plastic'] = {'smooth_gradient_share': round(smooth_grad, 3), 'specular_share': round(spec, 3), 'line_share': round(line, 3),
                      'score': round(plastic, 3), 'pass': plastic < 0.35}
    # focus
    if fg.any():
        e = cv2.Canny(gray.astype(np.uint8), 80, 160).astype(float)
        e = cv2.GaussianBlur(e, (0, 0), max(2, W / 40))
        y, x = np.unravel_index(np.argmax(e), e.shape)
        thirds = [(W / 3, H / 3), (2 * W / 3, H / 3), (W / 3, 2 * H / 3), (2 * W / 3, 2 * H / 3)]
        d = min(math.hypot(x - a, y - b) for a, b in thirds) / math.hypot(W, H)
        res['focus'] = {'strongest_contrast_at': [int(x), int(y)], 'distance_to_thirds': round(d, 3)}
    score = sum(25 for k in ('silhouette', 'value', 'palette', 'plastic') if res[k]['pass'])
    res['score'] = score
    return res


ADVICE = {
    'silhouette': 'Simplify the outline: merge small pieces, thicken thin parts, open up the pose so limbs read outside the body.',
    'value': 'Separate the subject from the background in value (lighter or darker), and give it a light side and a shadow side.',
    'palette': 'Use 3-7 colours with clear roles (base, shadow, accent); merge near-duplicates.',
    'plastic': 'Kill the glossy look: flat shapes or a clear light, real line, paper/grain texture, fewer soft gradients and highlights.',
}


def sheet(rgb, fg, out):
    H, W = fg.shape
    h = 220
    w = int(W * h / H)
    tiles = [Image.fromarray(rgb.astype(np.uint8)).resize((w, h))]
    sil = np.where(fg, 0, 255).astype(np.uint8)
    tiles.append(Image.fromarray(sil).convert('RGB').resize((w, h)))
    sq = cv2.GaussianBlur(cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY), (0, 0), max(2, W / 60))
    tiles.append(Image.fromarray(sq).convert('RGB').resize((w, h)))
    for s in (64, 40, 24):
        im = Image.fromarray(rgb.astype(np.uint8)).resize((max(1, int(s * W / H)), s), Image.LANCZOS)
        t = Image.new('RGB', (max(im.width, 70), h), 'white')
        t.paste(im, (0, 0))
        tiles.append(t)
    S = Image.new('RGB', (sum(t.width for t in tiles) + 10 * len(tiles), h + 18), 'white')
    d = ImageDraw.Draw(S)
    x = 0
    for t, lab in zip(tiles, ['original', 'silhouette', 'squint', '64 px', '40 px', '24 px']):
        S.paste(t, (x, 18))
        d.text((x + 2, 2), lab, fill=(40, 40, 40))
        x += t.width + 10
    S.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('image')
    ap.add_argument('--bg', help='background colour if the image has no transparency (default: from the edges)')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rgb, fg = load(o.image, o.bg)
    res = check(rgb, fg)
    os.makedirs(o.out, exist_ok=True)
    sheet(rgb, fg, os.path.join(o.out, 'qc-sheet.png'))
    json.dump(res, open(os.path.join(o.out, 'qc.json'), 'w'), indent=1)
    md = [f'# Art QC: {res["score"]}/100', '', f'Image: {o.image}. Sheet: qc-sheet.png', '']
    for k in ('silhouette', 'value', 'palette', 'plastic'):
        r = res[k]
        md.append(f'- **{k}** {"pass" if r["pass"] else "FIX"}: ' + ', '.join(f'{a} {b}' for a, b in r.items() if a != 'pass') + ('' if r['pass'] else f'. {ADVICE[k]}'))
    if 'focus' in res:
        md.append(f'- **focus**: eye lands at {res["focus"]["strongest_contrast_at"]} ({res["focus"]["distance_to_thirds"]:.2f} from a thirds point)')
    open(os.path.join(o.out, 'qc.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return res


if __name__ == '__main__':
    main()
