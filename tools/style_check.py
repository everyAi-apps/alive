#!/usr/bin/env python3
"""style_check.py - keep new art on-style.

  python3 tools/style_check.py extract original.png --out style/<name>/palette.json [--colors 16]
  python3 tools/style_check.py extract original.svg --out style/<name>/palette.json
  python3 tools/style_check.py check new.svg --lock style/<name>/palette.json [--tolerance 18]
  python3 tools/style_check.py check new.png --lock style/<name>/palette.json

extract: measures the palette (hex + share) from a PNG (k-means-lite) or collects fills/strokes from an SVG,
         plus stroke widths and whether gradients/filters are used. Edit the JSON to add roles.
check:   flags colours not within --tolerance (RGB distance) of a locked colour, stroke widths outside the
         locked range, and gradients/filters if the lock forbids them. Exit code 1 on findings.
Runs offline. Needs Pillow for PNGs.
MIT License. Part of the "alive" animation skill.
"""
import argparse, collections, json, re, sys

HEX = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')


def norm(h):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return '#' + h.upper()


def rgb(h):
    h = norm(h)[1:]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b))) ** .5


def svg_info(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    cols = collections.Counter(norm(m.group(0)) for m in HEX.finditer(s))
    widths = [float(w) for w in re.findall(r'stroke-width\s*[:=]\s*"?([0-9.]+)', s)]
    return {'colors': cols, 'stroke_widths': widths,
            'gradients': bool(re.search(r'<(linear|radial)Gradient', s)), 'filters': bool(re.search(r'<filter', s))}


def png_info(path, k):
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    im.thumbnail((256, 256))
    data = im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata()
    px = [p[:3] for p in data if p[3] > 128]
    if not px:
        sys.exit('no opaque pixels')
    q = Image.new('RGB', (len(px), 1)); q.putdata(px)
    pal = q.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    counts = sorted(pal.getcolors(), reverse=True)
    p = pal.getpalette()
    cols = collections.Counter()
    for n, idx in counts:
        cols['#%02X%02X%02X' % tuple(p[idx * 3: idx * 3 + 3])] += n
    return {'colors': cols, 'stroke_widths': [], 'gradients': None, 'filters': None}


def info(path, k=16):
    return svg_info(path) if path.lower().endswith('.svg') else png_info(path, k)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['extract', 'check'])
    ap.add_argument('file')
    ap.add_argument('--out'); ap.add_argument('--lock')
    ap.add_argument('--colors', type=int, default=16)
    ap.add_argument('--tolerance', type=float, default=18)
    a = ap.parse_args()
    d = info(a.file, a.colors)
    tot = sum(d['colors'].values()) or 1
    if a.mode == 'extract':
        lock = {'palette': [{'hex': h, 'share': round(n / tot, 4), 'role': ''} for h, n in d['colors'].most_common()],
                'stroke_width_range': [min(d['stroke_widths']), max(d['stroke_widths'])] if d['stroke_widths'] else None,
                'allow_gradients': bool(d['gradients']), 'allow_filters': bool(d['filters'])}
        txt = json.dumps(lock, indent=1)
        if a.out:
            import os
            os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
            open(a.out, 'w').write(txt); print('wrote', a.out, len(lock['palette']), 'colours')
        else:
            print(txt)
        return
    lock = json.load(open(a.lock))
    pal = [c['hex'] for c in lock['palette']]
    find = []
    for h, n in d['colors'].most_common():
        best = min(pal, key=lambda p: dist(h, p))
        if dist(h, best) > a.tolerance:
            find.append(f'off-palette colour {h} ({n / tot:.1%} of colour uses), nearest locked {best} (distance {dist(h, best):.0f})')
    rngw = lock.get('stroke_width_range')
    if rngw and d['stroke_widths']:
        bad = [w for w in d['stroke_widths'] if not (rngw[0] * .8 <= w <= rngw[1] * 1.2)]
        if bad:
            find.append(f'stroke widths {sorted(set(bad))} outside locked range {rngw}')
    if d['gradients'] and not lock.get('allow_gradients', True):
        find.append('uses gradients; the style lock forbids them')
    if d['filters'] and not lock.get('allow_filters', True):
        find.append('uses SVG filters; the style lock forbids them')
    if not find:
        print('OK: on-style (palette, strokes, effects)')
    for f in find:
        print('[STYLE]', f)
    sys.exit(1 if find else 0)


if __name__ == '__main__':
    main()
