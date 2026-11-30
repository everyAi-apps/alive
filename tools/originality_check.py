#!/usr/bin/env python3
"""Check that a rebuilt animation keeps the reference's FEEL but not its ARTWORK.

Compares your frames with the reference's frames at matching moments on four
measures and warns when the result is too close to someone else's work:

  palette     how close your main colours are to theirs (CIE Lab distance, lower = closer)
  hues        overlap of the colourful hue histograms (0..1, higher = closer)
  drawing     correlation of the edge maps (0..1, higher = same lines/shapes in the same places)
  silhouette  overlap of the foreground masks (IoU 0..1)

Motion and timing are SUPPOSED to match; this check is about the picture.
Verdict per pair: "too close" when two or more measures cross their line,
"check" when one does, "original" otherwise. Exit code 2 if any pair is too close.

Usage:
  python3 tools/originality_check.py --ref ref_frames/ --ours our_frames/ \
      --ref-roi 0,40,360,360 --pairs 148:89,160:100,180:120 --ref-fps 30 --ours-fps 30
  (pairs are ref_index:ours_index into the sorted frame lists; or use --times with --ref-t0)
"""
import argparse, glob, json, os, sys
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
from style_profile import srgb_to_lab, kmeans  # noqa: E402

LINES = {'palette_dE': 14.0, 'hue_overlap': 0.75, 'drawing_corr': 0.55, 'silhouette_iou': 0.8}


def frames(p):
    return sorted(glob.glob(os.path.join(p, '*.png')) + glob.glob(os.path.join(p, '*.jpg'))) if os.path.isdir(p) else [p]


def prep(f, roi, size=(120, 150)):
    im = Image.open(f).convert('RGB')
    if roi:
        x, y, w, h = roi
        im = im.crop((x, y, x + w, y + h))
    return im.resize(size)


def main_colours(im, k=6):
    lab = srgb_to_lab(np.asarray(im).reshape(-1, 3).astype(float))
    c, w = kmeans(lab, k)
    return c, w


def palette_distance(a, b):
    ca, wa = main_colours(a)
    cb, wb = main_colours(b)
    d = np.sqrt(((ca[:, None] - cb[None]) ** 2).sum(-1))
    # symmetric weighted nearest-colour distance
    return float(0.5 * ((d.min(1) * wa).sum() + (d.min(0) * wb).sum()))


def hue_overlap(a, b):
    def h(im):
        hsv = np.asarray(im.convert('HSV')).reshape(-1, 3).astype(float) / 255
        m = hsv[:, 1] > 0.25
        if not m.any():
            return np.zeros(24)
        x = np.histogram(hsv[m, 0], bins=24, range=(0, 1), weights=hsv[m, 1])[0]
        return x / x.sum()
    return float(np.minimum(h(a), h(b)).sum())


def edges(im):
    g = im.convert('L').filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(2))
    x = np.asarray(g).astype(float)
    return (x - x.mean()) / (x.std() + 1e-6)


def drawing_corr(a, b):
    return float(max(0.0, (edges(a) * edges(b)).mean()))


def mask(im):
    x = np.asarray(im).astype(float)
    border = np.concatenate([x[0], x[-1], x[:, 0], x[:, -1]])
    bg = np.median(border, 0)
    return np.sqrt(((x - bg) ** 2).sum(-1)) > 40


def iou(a, b):
    ma, mb = mask(a), mask(b)
    u = (ma | mb).sum()
    return float((ma & mb).sum() / u) if u else 0.0


def compare(a, b):
    r = {'palette_dE': round(palette_distance(a, b), 1), 'hue_overlap': round(hue_overlap(a, b), 2),
         'drawing_corr': round(drawing_corr(a, b), 2), 'silhouette_iou': round(iou(a, b), 2)}
    hits = [k for k, v in r.items() if (v < LINES[k] if k == 'palette_dE' else v > LINES[k])]
    r['close_on'] = hits
    r['verdict'] = 'too close' if len(hits) >= 2 else 'check' if hits else 'original'
    return r


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--ref', required=True)
    a.add_argument('--ours', required=True)
    a.add_argument('--ref-roi')
    a.add_argument('--ours-roi')
    a.add_argument('--pairs', help='ref_i:ours_i,... (indices into sorted frame lists)')
    a.add_argument('--json')
    o = a.parse_args()
    R, O = frames(o.ref), frames(o.ours)
    rr = [int(v) for v in o.ref_roi.split(',')] if o.ref_roi else None
    orr = [int(v) for v in o.ours_roi.split(',')] if o.ours_roi else None
    if o.pairs:
        pairs = [tuple(int(v) for v in p.split(':')) for p in o.pairs.split(',')]
    else:
        n = min(len(R), len(O))
        pairs = [(int(i * len(R) / 8), int(i * len(O) / 8)) for i in range(8)] if n > 8 else [(i, i) for i in range(n)]
    out = []
    for ri, oi in pairs:
        r = compare(prep(R[ri], rr), prep(O[oi], orr))
        r.update(ref=os.path.basename(R[ri]), ours=os.path.basename(O[oi]))
        out.append(r)
        print(f"{r['ref']:>14} vs {r['ours']:<14} palette dE {r['palette_dE']:5.1f}  hues {r['hue_overlap']:.2f}  "
              f"drawing {r['drawing_corr']:.2f}  silhouette {r['silhouette_iou']:.2f}  -> {r['verdict']}"
              + (f" ({', '.join(r['close_on'])})" if r['close_on'] else ''))
    worst = max(out, key=lambda r: len(r['close_on']))
    summary = {'pairs': out, 'lines': LINES, 'overall': worst['verdict']}
    print('overall:', worst['verdict'])
    if o.json:
        open(o.json, 'w').write(json.dumps(summary, indent=2))
    sys.exit(2 if worst['verdict'] == 'too close' else 0)


if __name__ == '__main__':
    main()
