#!/usr/bin/env python3
"""motion_transfer.py - copy the MOTION of any animation frame by frame and put it on your own character.

It measures how the subject moves in every frame (position, squash/stretch, rotation, size, brightness),
simplifies that into pose keys with fitted easing, and exports them so your character (your art, your
colours) performs the same timing, spacing and style. The reference's drawings are never copied.

  python3 tools/motion_transfer.py clip.mp4 --start 0.5 --end 2.0 --fps 60 --out transfers/hop
  python3 tools/motion_transfer.py frames_dir/ --fps 30 --bg 31 --roi 100,50,400,500 --out transfers/x
     [--target-height 300] [--exaggerate 1.15] [--retime 0.9] [--tolerance 0.02]

Outputs in --out:
  tracks.json        every frame: t, x, y, sx, sy, rot, size, glow (screen brightness), subject brightness
  keys.json          simplified pose keys with ease names + cubic-bezier, ready for engine/alive.js MOVES
  keys.css           CSS @keyframes using transform-origin at the feet (bottom centre)
  rive-keys.md       a table of frame (60 fps) -> values -> curve to type into Rive
  report.md          what was measured, key count, fit error, and what to improve next
Measures the subject as the pixels that differ from the background (--bg grey level, or 'first' frame).
Use --roi to limit to the subject when other things move. Runs offline (ffmpeg for video, numpy, Pillow).
MIT License. Part of the "alive" animation skill.
"""
import argparse, json, math, os, subprocess, tempfile
import numpy as np
from PIL import Image

EASES = {  # name: cubic-bezier
    'linear': (0, 0, 1, 1), 'inOut': (.42, 0, .58, 1), 'out': (.2, .7, .4, 1), 'in': (.55, 0, .85, .45),
    'outStrong': (.05, .7, .1, 1), 'inStrong': (.7, 0, .84, 0), 'snap': (.3, 1.4, .5, 1),
}


def bez(p):
    x1, y1, x2, y2 = p
    def f(x):
        if x <= 0: return 0.0
        if x >= 1: return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(40):
            t = (lo + hi) / 2
            xt = 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3
            if xt < x: lo = t
            else: hi = t
        t = (lo + hi) / 2
        return 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3
    return f


def load_frames(inp, fps, start, end):
    if os.path.isdir(inp):
        fs = sorted(f for f in os.listdir(inp) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
        return [os.path.join(inp, f) for f in fs]
    tmp = tempfile.mkdtemp()
    cmd = ['ffmpeg', '-loglevel', 'error', '-y']
    if start is not None: cmd += ['-ss', str(start)]
    if end is not None: cmd += ['-t', str(end - (start or 0))]
    cmd += ['-i', inp, '-vf', f'fps={fps},scale=480:-2', os.path.join(tmp, 'f_%05d.png')]
    subprocess.run(cmd, check=True)
    return [os.path.join(tmp, f) for f in sorted(os.listdir(tmp))]


def measure(paths, bg, roi, thresh, color=None, ctol=40):
    first = None
    rows = []
    for i, p in enumerate(paths):
        rgbim = np.asarray(Image.open(p).convert('RGB'), dtype=np.float32)
        im = rgbim.mean(axis=2)
        full_glow = float(im.mean())
        if roi:
            x, y, w, h = roi
            im = im[y:y + h, x:x + w]; rgbim = rgbim[y:y + h, x:x + w]
        if first is None:
            first = im.copy()
        ref = first if bg == 'first' else np.full_like(im, float(bg))
        m = np.abs(im - ref) > thresh
        if color is not None:
            m = np.sqrt(((rgbim - np.array(color, dtype=np.float32)) ** 2).sum(axis=2)) < ctol
        if bg == 'first' and i == 0 and color is None:
            rows.append(None); continue
        ys, xs = np.nonzero(m)
        if len(xs) < 20:
            rows.append(None); continue
        cx, cy = xs.mean(), ys.mean()
        mu20, mu02, mu11 = ((xs - cx) ** 2).mean(), ((ys - cy) ** 2).mean(), ((xs - cx) * (ys - cy)).mean()
        ang = 0.5 * math.degrees(math.atan2(2 * mu11, mu20 - mu02))
        rows.append({'i': i, 'cx': float(cx), 'bottom': float(ys.max()), 'top': float(ys.min()),
                     'w': float(xs.max() - xs.min() + 1), 'h': float(ys.max() - ys.min() + 1),
                     'area': float(len(xs)), 'ang': ang, 'glow': full_glow, 'sdx': math.sqrt(mu20), 'sdy': math.sqrt(mu02),
                     'lum': float(im[m].mean())})
    return rows


def tracks_from(rows, fps, target_h, exaggerate, retime, scale_mode='moments'):
    rows = [r for r in rows if r]
    if len(rows) < 4:
        raise SystemExit('subject not found in enough frames; adjust --bg, --roi or --thresh')
    r0 = rows[0]
    H0 = r0['h']; k = target_h / H0
    # unwrap angle (moments give -90..90)
    angs, prev = [], r0['ang']
    acc = 0.0
    for r in rows:
        d = r['ang'] - prev
        while d > 90: d -= 180
        while d < -90: d += 180
        acc += d; prev = r['ang']; angs.append(acc)
    out = []
    for r, a in zip(rows, angs):
        e = lambda v, base: base + (v - base) * exaggerate
        out.append({
            't': round((r['i'] - r0['i']) / fps * retime, 4),
            'x': round(e((r['cx'] - r0['cx']) * k, 0), 2),
            'y': round(e((r['bottom'] - r0['bottom']) * k, 0), 2),   # feet position; negative = up
            'sx': round(e((r['sdx'] / r0['sdx']) if scale_mode == 'moments' else r['w'] / r0['w'], 1), 4),
            'sy': round(e((r['sdy'] / r0['sdy']) if scale_mode == 'moments' else r['h'] / r0['h'], 1), 4),
            'rot': round(e(a, 0), 2),
            'size': round(math.sqrt(r['area'] / r0['area']), 4),
            'glow': round((r['glow'] - r0['glow']) / 255, 4),
            'lum': round((r['lum'] - r0['lum']) / 255, 4),
        })
    return out


def rdp(pts, eps):
    if len(pts) < 3: return [0, len(pts) - 1]
    (t0, v0), (t1, v1) = pts[0], pts[-1]
    best, idx = -1, 0
    for i in range(1, len(pts) - 1):
        t, v = pts[i]
        u = (t - t0) / ((t1 - t0) or 1)
        d = abs(v - (v0 + (v1 - v0) * u))
        if d > best: best, idx = d, i
    if best <= eps: return [0, len(pts) - 1]
    a = rdp(pts[:idx + 1], eps); b = rdp(pts[idx:], eps)
    return a[:-1] + [i + idx for i in b]


def fit_ease(seg):
    (t0, v0), (t1, v1) = seg[0], seg[-1]
    if abs(v1 - v0) < 1e-9 or len(seg) < 3: return 'linear', 0.0
    best = None
    for name, p in EASES.items():
        f = bez(p); err = 0.0
        for t, v in seg[1:-1]:
            u = (t - t0) / (t1 - t0); pv = v0 + (v1 - v0) * f(u)
            err += ((pv - v) / (abs(v1 - v0))) ** 2
        err = math.sqrt(err / max(1, len(seg) - 2))
        if best is None or err < best[1]: best = (name, err)
    return best


def smooth(tr, props, n=1):
    out = [dict(r) for r in tr]
    for p in props:
        for i in range(1, len(tr) - 1):
            lo, hi = max(0, i - n), min(len(tr), i + n + 1)
            out[i][p] = round(sum(tr[j][p] for j in range(lo, hi)) / (hi - lo), 4)
    return out


def simplify(tr, props, tol):
    span = {p: (max(r[p] for r in tr) - min(r[p] for r in tr)) or 1e-9 for p in props}
    keep = {0, len(tr) - 1}
    for p in props:
        if span[p] < 1e-6: continue
        pts = [(r['t'], r[p] / span[p]) for r in tr]
        keep.update(rdp(pts, tol))
    idx = sorted(keep)
    keys, errs = [], []
    for n, i in enumerate(idx):
        k = {'t': tr[i]['t']}
        for p in props: k[p] = tr[i][p]
        if n > 0:
            seg_i = range(idx[n - 1], i + 1)
            # one ease per key segment: fit on the property that moves most in this segment
            moving = max(props, key=lambda p: abs(tr[i][p] - tr[idx[n - 1]][p]) / span[p])
            name, err = fit_ease([(tr[j]['t'], tr[j][moving]) for j in seg_i])
            k['ease'] = name; k['bezier'] = EASES[name]; errs.append(err)
        keys.append(k)
    return keys, (sum(errs) / len(errs) if errs else 0.0)


def css(keys, name):
    T = keys[-1]['t'] or 1
    lines = [f'/* generated by alive motion_transfer: motion only, apply to your own art */',
             f'.{name} {{ transform-origin: 50% 100%; animation: {name} {T:.3f}s both; }}', f'@keyframes {name} {{']
    for i, k in enumerate(keys):
        pct = 100 * k['t'] / T
        nxt = keys[i + 1]['bezier'] if i + 1 < len(keys) else (0, 0, 1, 1)
        lines.append(f"  {pct:.2f}% {{ transform: translate({k['x']:.1f}px, {k['y']:.1f}px) rotate({k['rot']:.1f}deg) scale({k['sx']:.3f}, {k['sy']:.3f}); "
                     f"animation-timing-function: cubic-bezier({nxt[0]}, {nxt[1]}, {nxt[2]}, {nxt[3]}); }}")
    lines.append('}')
    return '\n'.join(lines) + '\n'


def rive_table(keys):
    rows = ['| frame @60 | x | y (feet) | scale x % | scale y % | rotation | curve into this key |', '|---|---|---|---|---|---|---|']
    for k in keys:
        b = k.get('bezier')
        rows.append(f"| {round(k['t'] * 60)} | {k['x']:.1f} | {k['y']:.1f} | {k['sx'] * 100:.0f} | {k['sy'] * 100:.0f} | {k['rot']:.1f} | "
                    f"{', '.join(str(v) for v in b) if b else '-'} |")
    return '\n'.join(rows) + '\n\nAdd y to your rest Y (y is up-negative). Pivot at the feet. Set each key\'s curve as listed (Rive: Cubic, editable curve text).\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input'); ap.add_argument('--out', required=True)
    ap.add_argument('--fps', type=float, default=60); ap.add_argument('--start', type=float); ap.add_argument('--end', type=float)
    ap.add_argument('--bg', default='first'); ap.add_argument('--roi', default=None); ap.add_argument('--thresh', type=float, default=28)
    ap.add_argument('--target-height', type=float, default=300, help='your character height in px/units')
    ap.add_argument('--exaggerate', type=float, default=1.0, help='push every value away from rest (1.0 = exact)')
    ap.add_argument('--retime', type=float, default=1.0, help='multiply all times (0.9 = 10%% faster)')
    ap.add_argument('--tolerance', type=float, default=0.04, help='key simplification tolerance (fraction of each track range)')
    ap.add_argument('--name', default='transfer')
    ap.add_argument('--color', default=None, help='track only pixels near this hex (e.g. the body colour) to ignore ears, props, effects')
    ap.add_argument('--color-tol', type=float, default=40)
    ap.add_argument('--scale', choices=['moments', 'box'], default='moments', help='squash/stretch from shape spread (robust) or bounding box')
    ap.add_argument('--smooth', type=int, default=1, help='smooth tracks before picking keys (0 = off)')
    a = ap.parse_args()
    roi = tuple(int(v) for v in a.roi.split(',')) if a.roi else None
    paths = load_frames(a.input, a.fps, a.start, a.end)
    col = tuple(int(a.color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)) if a.color else None
    rows = measure(paths, a.bg, roi, a.thresh, col, a.color_tol)
    tr = tracks_from(rows, a.fps, a.target_height, a.exaggerate, a.retime, a.scale)
    props = ['x', 'y', 'sx', 'sy', 'rot']
    keys, err = simplify(smooth(tr, props) if a.smooth else tr, props, a.tolerance)
    os.makedirs(a.out, exist_ok=True)
    json.dump(tr, open(os.path.join(a.out, 'tracks.json'), 'w'), indent=1)
    json.dump([{kk: vv for kk, vv in k.items()} for k in keys], open(os.path.join(a.out, 'keys.json'), 'w'), indent=1)
    open(os.path.join(a.out, 'keys.css'), 'w').write(css(keys, a.name))
    open(os.path.join(a.out, 'rive-keys.md'), 'w').write(rive_table(keys))
    glow_peak = max(tr, key=lambda r: r['glow'])
    rep = [f'# Motion transfer report: {os.path.basename(a.input.rstrip("/"))}', '',
           f'frames measured: {len(tr)} at {a.fps} fps ({tr[-1]["t"]:.2f}s after retime {a.retime})',
           f'pose keys: {len(keys)}  (tolerance {a.tolerance}); mean ease fit error {err:.3f} (under 0.08 is a close match)',
           f'ranges: y {min(r["y"] for r in tr):.1f}..{max(r["y"] for r in tr):.1f}, sy {min(r["sy"] for r in tr):.2f}..{max(r["sy"] for r in tr):.2f}, '
           f'rot {min(r["rot"] for r in tr):.1f}..{max(r["rot"] for r in tr):.1f}',
           f'brightest screen moment (flash/glow timing): t={glow_peak["t"]:.2f}s (+{glow_peak["glow"]:.2f})', '',
           'Next: put keys on YOUR character, recolour with tools/palette_map.py, then improve: add overlap (springs on ears/tail),',
           'material-specific touches, sound/haptics on contact frames; capture and run analyze_motion.py; compare strips.']
    open(os.path.join(a.out, 'report.md'), 'w').write('\n'.join(rep) + '\n')
    try:
        print('\n'.join(rep[2:7]))
    except BrokenPipeError:
        pass


if __name__ == '__main__':
    main()
