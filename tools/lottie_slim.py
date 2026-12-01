#!/usr/bin/env python3
"""Lottie slim + lint: smaller files that play the same everywhere, and a warning list before you ship.

Developers' top Lottie complaints: files that grow with every second and every baked keyframe
(exporters write a key per frame), and features that silently don't survive on some players.

  slim  - rounds numbers to what the eye can see, turns animated-but-constant properties static,
          drops hidden and zero-length layers, and REFITS baked keyframes: per property it finds the
          fewest cubic-bezier segments that reproduce the original within --tol (default 0.4% of the
          property's range), so a 60-key bounce becomes 4-6 keys that move the same. Reports the size
          before/after and the largest error introduced (it is measured, never assumed).
  lint  - lists what often fails or differs between players: expressions, layer effects, blend
          modes, mattes, merge paths, 3D layers, time remapping, text layers (fonts), embedded
          images, huge frame counts - with what to do instead. Guidance, not a guarantee: always
          check the export on the players you ship (tools/render_lottie.mjs renders frames).

  python3 tools/lottie_slim.py slim anim.json --out anim.min.json [--tol 0.004] [--precision 2]
  python3 tools/lottie_slim.py lint anim.json
"""
import argparse, copy, itertools, json, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import bez_y  # noqa: E402

GRID = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
YGRID = [-0.4, 0.0, 0.25, 0.5, 0.75, 1.0, 1.4]


def handles(v, d):
    v = v if isinstance(v, list) else [v]
    return v + [v[-1]] * (d - len(v))


def sample_prop(prop, f0, f1):
    """Values per frame (f0..f1) of an animated Lottie property (list of dims)."""
    ks = prop['k']
    d = len(ks[0]['s']) if isinstance(ks[0].get('s'), list) else 1
    out = []
    for f in range(f0, f1 + 1):
        if f <= ks[0]['t']:
            out.append(list(ks[0]['s']))
            continue
        if f >= ks[-1]['t']:
            last = ks[-1].get('s', ks[-2].get('e', ks[-2]['s']))
            out.append(list(last))
            continue
        for a, b in zip(ks, ks[1:]):
            if a['t'] <= f <= b['t']:
                sa = a['s']
                sb = b.get('s', a.get('e', sa))
                if a.get('h') == 1:
                    out.append(list(sa))
                    break
                u = (f - a['t']) / ((b['t'] - a['t']) or 1)
                ox, oy = handles(a.get('o', {}).get('x', 0), d), handles(a.get('o', {}).get('y', 0), d)
                ix, iy = handles(a.get('i', {}).get('x', 1), d), handles(a.get('i', {}).get('y', 1), d)
                out.append([sa[j] + (sb[j] - sa[j]) * bez_y((ox[j], oy[j], ix[j], iy[j]), u) for j in range(d)])
                break
    return np.array(out, float)


_TABLE = None


def table(n):
    """Precomputed eased curves for the handle grid, sampled at n points."""
    global _TABLE
    if _TABLE is None or _TABLE[0] != n:
        combos = [c for c in itertools.product(GRID, YGRID, GRID, YGRID) if c[0] <= 1 and c[2] <= 1]
        u = np.linspace(0, 1, n)
        vals = np.array([[bez_y(c, x) for x in u] for c in combos])
        _TABLE = (n, combos, vals)
    return _TABLE


def fit_segment(vals, tol_abs):
    """Best single cubic-bezier for vals[0]->vals[-1] (all dims share it). -> (handles, max error)."""
    n = len(vals)
    a, b = vals[0], vals[-1]
    span = b - a
    if n <= 2:
        return (0, 0, 1, 1), 0.0
    _, combos, curves = table(n)
    pred = a[None, None, :] + curves[:, :, None] * span[None, None, :]
    err = np.abs(pred - vals[None, :, :]).max(axis=(1, 2))
    i = int(np.argmin(err))
    return combos[i], float(err[i])


def refit(prop, f0, f1, rel_tol):
    vals = sample_prop(prop, f0, f1)
    rng = np.ptp(vals, axis=0).max()
    if rng < 1e-9:
        return {'a': 0, 'k': [round(v, 3) for v in vals[0]] if len(vals[0]) > 1 else round(float(vals[0][0]), 3)}, 0.0, 0
    tol = max(rel_tol * rng, 1e-3)
    keys, i, worst = [], 0, 0.0
    n = len(vals)
    while i < n - 1:
        best = None
        lo, hi = i + 1, n - 1
        # longest segment from i that one curve can carry (binary search on the end, then verify)
        j = i + 1
        while j <= hi:
            h, e = fit_segment(vals[i:j + 1], tol)
            if e <= tol:
                best = (j, h, e)
                j = j + max(1, (j - i) // 2) if j < hi else hi + 1
            else:
                break
        if best is None:
            best = (i + 1, (0, 0, 1, 1), 0.0)
        # step back from the overshoot to the furthest end that still fits
        jj, h, e = best
        for k in range(min(hi, jj + max(1, (jj - i) // 2) - 1), jj, -1):
            h2, e2 = fit_segment(vals[i:k + 1], tol)
            if e2 <= tol:
                jj, h, e = k, h2, e2
                break
        d = vals.shape[1]
        keys.append({'t': f0 + i, 's': [round(float(v), 3) for v in vals[i]],
                     'o': {'x': [h[0]] * d, 'y': [h[1]] * d}, 'i': {'x': [h[2]] * d, 'y': [h[3]] * d}})
        worst = max(worst, e)
        i = jj
    keys.append({'t': f0 + n - 1, 's': [round(float(v), 3) for v in vals[-1]]})
    return {'a': 1, 'k': keys}, worst / (rng or 1), len(prop['k'])


def rnd(x, p):
    if isinstance(x, float):
        return round(x, p)
    if isinstance(x, list):
        return [rnd(v, p) for v in x]
    if isinstance(x, dict):
        return {k: rnd(v, p) for k, v in x.items()}
    return x


def slim(anim, tol, precision):
    a = copy.deepcopy(anim)
    ip, op = int(a.get('ip', 0)), int(a.get('op', 1))
    stats = {'layers_dropped': 0, 'props_made_static': 0, 'props_refit': 0, 'keys_before': 0, 'keys_after': 0, 'worst_rel_error': 0.0}
    keep = []
    for L in a.get('layers', []):
        if L.get('hd') or L.get('op', op) <= L.get('ip', ip):
            stats['layers_dropped'] += 1
            continue
        keep.append(L)
    a['layers'] = keep
    for L in keep:
        ks = L.get('ks', {})
        for name in ('p', 'a', 's', 'r', 'o'):
            pr = ks.get(name)
            if not isinstance(pr, dict) or pr.get('a') != 1 or not isinstance(pr.get('k'), list) or not pr['k']:
                continue
            if any('ti' in k or 'to' in k for k in pr['k']) and name == 'p':
                continue  # curved motion paths: leave them alone
            if not all(isinstance(k.get('s'), list) for k in pr['k'][:-1]):
                continue
            stats['keys_before'] += len(pr['k'])
            f0 = int(max(ip, pr['k'][0]['t']))
            f1 = int(min(op, pr['k'][-1]['t']))
            if f1 <= f0:
                continue
            new, err, _ = refit(pr, f0, f1, tol)
            if new['a'] == 0:
                stats['props_made_static'] += 1
                stats['keys_after'] += 1
            else:
                stats['props_refit'] += 1
                stats['keys_after'] += len(new['k'])
            stats['worst_rel_error'] = max(stats['worst_rel_error'], err)
            ks[name] = new
    a = rnd(a, precision)
    return a, stats


LINT = [
    ('expressions', lambda L: _has(L, 'x'), 'After Effects expressions are ignored by mobile players and some web ones: bake them to keyframes before export.'),
    ('effects', lambda L: bool(L.get('ef')), 'Layer effects (glow, blur, drop shadow, fill, tint...) are mostly not rendered: draw the look with shapes or bake it.'),
    ('blend mode', lambda L: L.get('bm', 0) not in (0, None), 'Blend modes render differently or not at all on some players: avoid or test each platform.'),
    ('matte', lambda L: L.get('tt') is not None or L.get('td') is not None, 'Track mattes work but are expensive (offscreen pass per frame): fine for one hero element, not for many.'),
    ('mask', lambda L: bool(L.get('masksProperties')), 'Masks cost an offscreen pass; heavy on low-end Android.'),
    ('merge paths', lambda L: _has_ty(L, 'mm'), 'Merge paths need enableMergePaths on Android and are not supported everywhere: combine the shapes in the source.'),
    ('3D layer', lambda L: L.get('ddd') == 1, '3D layers are not supported by most players: flatten to 2D.'),
    ('time remap', lambda L: 'tm' in L, 'Time remapping is inconsistent across players: pre-compose or bake.'),
    ('text layer', lambda L: L.get('ty') == 5, 'Text layers need fonts on every platform and are not readable by screen readers: convert to shapes and give the view an accessibility label.'),
    ('image layer', lambda L: L.get('ty') == 2, 'Image layers embed bitmaps (size, blur when scaled): prefer vector shapes.'),
    ('repeater', lambda L: _has_ty(L, 'rp'), 'Repeaters multiply draw cost; check frame rate on low-end devices.'),
    ('gradient stroke', lambda L: _has_ty(L, 'gs'), 'Gradient strokes are slow and differ on some players.'),
]


def _has(L, key):
    s = json.dumps(L)
    return f'"{key}": "' in s or f'"{key}":"' in s


def _has_ty(L, ty):
    s = json.dumps(L.get('shapes', []))
    return f'"ty": "{ty}"' in s or f'"ty":"{ty}"' in s


def lint(anim, size_bytes):
    out = []
    layers = list(anim.get('layers', []))
    for asset in anim.get('assets', []):
        layers += asset.get('layers', []) or []
        if asset.get('p', '').startswith('data:') and len(asset['p']) > 50_000:
            out.append(('embedded image', asset.get('id', '?'), f'{len(asset["p"]) // 1024} KB inline image: big files parse slowly; use vectors or a hosted image.'))
    for name, test, advice in LINT:
        hit = [L.get('nm', '?') for L in layers if test(L)]
        if hit:
            out.append((name, ', '.join(hit[:6]) + (f' (+{len(hit) - 6})' if len(hit) > 6 else ''), advice))
    frames = anim.get('op', 0) - anim.get('ip', 0)
    if frames / max(1, anim.get('fr', 30)) > 10:
        out.append(('long', f'{frames} frames', 'Over 10 s: consider a loop segment, or a state machine with short segments (tools/beats.py).'))
    if size_bytes > 300_000:
        out.append(('size', f'{size_bytes // 1024} KB', 'Large for a UI animation: run slim, remove hidden layers, simplify paths.'))
    if anim.get('fr', 30) > 60:
        out.append(('frame rate', str(anim['fr']), 'Above 60 fps adds keys without a visible gain on most screens.'))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['slim', 'lint'])
    ap.add_argument('lottie')
    ap.add_argument('--out')
    ap.add_argument('--tol', type=float, default=0.004)
    ap.add_argument('--precision', type=int, default=2)
    o = ap.parse_args(argv)
    raw = open(o.lottie).read()
    anim = json.loads(raw)
    if o.cmd == 'lint':
        items = lint(anim, len(raw.encode()))
        for n, where, adv in items:
            print(f'- {n} [{where}]: {adv}')
        if not items:
            print('nothing risky found (still render it on each target player)')
        return items
    new, st = slim(anim, o.tol, o.precision)
    s = json.dumps(new, separators=(',', ':'))
    out = o.out or os.path.splitext(o.lottie)[0] + '.min.json'
    open(out, 'w').write(s)
    b0, b1 = len(raw.encode()), len(s.encode())
    st.update({'bytes_before': b0, 'bytes_after': b1})
    print(f'{b0 / 1024:.1f} KB -> {b1 / 1024:.1f} KB ({(1 - b1 / b0) * 100:.0f}% smaller); keys {st["keys_before"]} -> {st["keys_after"]}; '
          f'{st["props_refit"]} refit, {st["props_made_static"]} made static, {st["layers_dropped"]} layers dropped; worst error {st["worst_rel_error"] * 100:.2f}% of range -> {out}')
    return st


if __name__ == '__main__':
    main()
