#!/usr/bin/env python3
"""palette_map.py - recolour a copied effect/animation into YOUR palette, keeping generic colours.

Generic colours (white, black, greys, and near-neutral tints) are kept as they are. Every brand/chromatic
colour of the reference is mapped by role to your palette: the reference's dominant chromatic colour goes
to your dominant brand colour, and so on, while each pixel/colour keeps its relative lightness so shading,
glows and gradients still read the same.

  python3 tools/palette_map.py plan reference.(png|svg|json|css|dir) --to style/<name>/palette.json --out map.json
  python3 tools/palette_map.py apply map.json input.svg|input.css|lottie.json --out recoloured.ext
  python3 tools/palette_map.py apply map.json frames_dir/ --out recoloured_frames/      (preview of raster frames)

Options for plan: --neutral-sat 0.12 (saturation below this = generic), --keep "#FF0000,#00FF00" (force-keep),
  --colors 12 (how many reference colours to consider for images).
Runs offline. Needs Pillow and numpy for images.
MIT License. Part of the "alive" animation skill.
"""
import argparse, colorsys, json, os, re, sys

HEX = re.compile(r'#([0-9a-fA-F]{6})\b')


def h2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2h(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def hls(h):
    r, g, b = (v / 255 for v in h2rgb(h)); return colorsys.rgb_to_hls(r, g, b)


def is_neutral(h, sat):
    hh, l, s = hls(h)
    # true greys, and near-white / near-black tints (paper, page backgrounds, dark UI) count as generic
    chroma = s * (1 - abs(2 * l - 1))
    return s < sat or chroma < 0.09 or l < 0.06 or l > 0.96


def collect(path, k):
    from collections import Counter
    cols = Counter()
    if os.path.isdir(path):
        fs = sorted(f for f in os.listdir(path) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
        step = max(1, len(fs) // 8)
        for f in fs[::step]:
            cols.update(collect(os.path.join(path, f), k))
        return cols
    low = path.lower()
    if low.endswith(('.svg', '.css', '.html')):
        cols.update('#' + m.group(1).upper() for m in HEX.finditer(open(path, encoding='utf-8', errors='ignore').read()))
        return cols
    if low.endswith('.json'):
        txt = open(path).read()
        cols.update('#' + m.group(1).upper() for m in HEX.finditer(txt))
        # Lottie colours: "k":[r,g,b,a] with 0..1 floats under "c"
        for m in re.finditer(r'"c"\s*:\s*\{[^{}]*?"k"\s*:\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)', txt):
            cols[rgb2h([float(v) * 255 for v in m.groups()])] += 1
        return cols
    from PIL import Image
    im = Image.open(path).convert('RGB'); im.thumbnail((200, 200))
    q = im.quantize(colors=k, method=Image.Quantize.MEDIANCUT); p = q.getpalette()
    for n, idx in q.getcolors():
        cols[rgb2h(p[idx * 3: idx * 3 + 3])] += n
    return cols


def plan(a):
    ref = collect(a.ref, a.colors)
    lock = json.load(open(a.to))
    ours = [c['hex'].upper() for c in lock['palette'] if not is_neutral(c['hex'], a.neutral_sat)]
    keep = {k.strip().upper() for k in a.keep.split(',') if k.strip()}
    chrom = [(h, n) for h, n in ref.most_common() if not is_neutral(h, a.neutral_sat) and h not in keep]
    neutral = [h for h, n in ref.most_common() if is_neutral(h, a.neutral_sat) or h in keep]
    if not ours:
        sys.exit('your palette has no chromatic colours to map to')
    # group reference chromatic colours into hue families, biggest family -> our main brand hue, etc.
    fams = []
    for h, n in chrom:
        hh = hls(h)[0]
        for f in fams:
            if min(abs(hh - f['hue']), 1 - abs(hh - f['hue'])) < 0.06:
                f['cols'].append((h, n)); f['n'] += n; break
        else:
            fams.append({'hue': hh, 'cols': [(h, n)], 'n': n})
    fams.sort(key=lambda f: -f['n'])
    # our hue families, ordered by share in the lock
    share = {c['hex'].upper(): c.get('share', 0) for c in lock['palette']}
    ofams = []
    for h in sorted(ours, key=lambda x: -share.get(x, 0)):
        hh = hls(h)[0]
        for f in ofams:
            if min(abs(hh - f['hue']), 1 - abs(hh - f['hue'])) < 0.06:
                f['cols'].append(h); break
        else:
            ofams.append({'hue': hh, 'cols': [h]})
    mapping = {}
    for i, f in enumerate(fams):
        target = ofams[i % len(ofams)]['cols']
        tl = sorted(target, key=lambda x: hls(x)[1])
        for h, n in f['cols']:
            l = hls(h)[1]
            # pick our colour with the closest lightness, then nudge lightness to match the reference
            sref = hls(h)[2]
            best = min(tl, key=lambda x: abs(hls(x)[1] - l) + 0.6 * abs(hls(x)[2] - sref))
            bh, bl, bs = hls(best)
            r, g, b = colorsys.hls_to_rgb(bh, max(0, min(1, (l + bl) / 2)), bs)
            mapping[h] = {'to': rgb2h((r * 255, g * 255, b * 255)), 'base': best, 'family': i}
    out = {'keep': neutral, 'map': mapping, 'note': 'generic colours kept; chromatic colours mapped by family and lightness'}
    json.dump(out, open(a.out, 'w'), indent=1)
    print(f'kept {len(neutral)} generic colours, mapped {len(mapping)} brand colours in {len(fams)} families -> {a.out}')
    for h, m in list(mapping.items())[:12]:
        print(f'  {h} -> {m["to"]}  (from your {m["base"]})')


def nearest_map(c, mp, tol=36):
    best, bd = None, 1e9
    for h, m in mp.items():
        d = sum((x - y) ** 2 for x, y in zip(c, h2rgb(h))) ** .5
        if d < bd: best, bd = m, d
    return best if bd <= tol else None


def apply(a):
    m = json.load(open(a.map)); mp = m['map']
    src = a.input
    if os.path.isdir(src) or src.lower().endswith(('.png', '.jpg', '.jpeg')):
        import numpy as np
        from PIL import Image
        files = [os.path.join(src, f) for f in sorted(os.listdir(src)) if f.lower().endswith(('.png', '.jpg', '.jpeg'))] if os.path.isdir(src) else [src]
        os.makedirs(a.out, exist_ok=True) if os.path.isdir(src) else None
        refs = np.array([h2rgb(h) for h in mp], dtype=np.float32)
        tos = np.array([h2rgb(v['to']) for v in mp.values()], dtype=np.float32)
        for f in files:
            im = np.asarray(Image.open(f).convert('RGB'), dtype=np.float32)
            d = np.sqrt(((im[:, :, None, :] - refs[None, None]) ** 2).sum(-1))
            idx = d.argmin(-1); dm = d.min(-1)
            shift = im - refs[idx]                     # keep the pixel's offset from its reference colour (shading)
            new = np.clip(tos[idx] + shift, 0, 255)
            out = np.where((dm < 40)[..., None], new, im)
            dst = os.path.join(a.out, os.path.basename(f)) if os.path.isdir(src) else a.out
            Image.fromarray(out.astype('uint8')).save(dst)
        print('recoloured', len(files), 'image(s) ->', a.out); return
    txt = open(src, encoding='utf-8', errors='ignore').read()
    n = 0
    def rep(mo):
        nonlocal n
        h = '#' + mo.group(1).upper()
        if h in mp: n += 1; return mp[h]['to']
        mm = nearest_map(h2rgb(h), mp, 12)
        if mm: n += 1; return mm['to']
        return mo.group(0)
    txt = HEX.sub(rep, txt)
    if src.lower().endswith('.json'):
        def lrep(mo):
            nonlocal n
            c = [float(v) * 255 for v in mo.group(2, 3, 4)]
            mm = nearest_map(c, mp, 12)
            if not mm: return mo.group(0)
            n += 1; r, g, b = (v / 255 for v in h2rgb(mm['to']))
            return f'{mo.group(1)}{r:.4f},{g:.4f},{b:.4f}'
        txt = re.sub(r'("c"\s*:\s*\{[^{}]*?"k"\s*:\s*\[\s*)([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)', lrep, txt)
    open(a.out, 'w').write(txt)
    print(f'replaced {n} colour uses -> {a.out}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan'); p.add_argument('ref'); p.add_argument('--to', required=True); p.add_argument('--out', default='map.json')
    p.add_argument('--neutral-sat', type=float, default=0.12); p.add_argument('--keep', default=''); p.add_argument('--colors', type=int, default=12)
    q = sub.add_parser('apply'); q.add_argument('map'); q.add_argument('input'); q.add_argument('--out', required=True)
    a = ap.parse_args()
    plan(a) if a.cmd == 'plan' else apply(a)


if __name__ == '__main__':
    main()
