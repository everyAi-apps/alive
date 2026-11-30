#!/usr/bin/env python3
"""analyze_motion.py - catch stiff animation with numbers instead of eyeballing.

Input, one of:
  * a folder of frames (PNG/JPG) captured at a fixed interval (--dt seconds, default 1/60)
  * a JSON trace: [{"t":0,"y":0,"sy":1,...}, ...] (e.g. from engine/demo.html window.record('hop'))

For frames, the character is found as the pixels that differ from the background colour
(taken from the top-left corner, or --bg r,g,b); its bounding box gives a trace of
top, bottom, centre x, width and height.

Reports: stepped motion, dead holds, missing anticipation, missing squash/stretch,
speed spikes, and clipping at the frame edge. Exit code 1 if any HIGH finding.

MIT License. Part of the "alive" animation skill.
"""
import argparse, json, os, sys, statistics


def frames_trace(folder, dt, bg, thresh, color=None, ctol=40):
    from PIL import Image
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
    if not files:
        sys.exit('no frames in ' + folder)
    trace = []
    for i, f in enumerate(files):
        im = Image.open(os.path.join(folder, f)).convert('RGB')
        W, H = im.size
        px = im.load()
        b = bg or px[0, 0]
        step = max(1, min(W, H) // 300)
        xs, ys = [], []
        for y in range(0, H, step):
            for x in range(0, W, step):
                p = px[x, y]
                hit = (abs(p[0] - color[0]) + abs(p[1] - color[1]) + abs(p[2] - color[2]) < ctol) if color else (abs(p[0] - b[0]) + abs(p[1] - b[1]) + abs(p[2] - b[2]) > thresh)
                if hit:
                    xs.append(x); ys.append(y)
        if not xs:
            trace.append(None); continue
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        trace.append({'t': i * dt, 'top': y0, 'bottom': y1, 'cx': (x0 + x1) / 2, 'w': x1 - x0, 'h': y1 - y0,
                      'clip': y0 <= step or x0 <= step or x1 >= W - 1 - step or y1 >= H - 1 - step, 'W': W, 'H': H,
                      'edges': [e for e, c in (('top', y0 <= step), ('left', x0 <= step), ('right', x1 >= W - 1 - step), ('bottom', y1 >= H - 1 - step)) if c]})
    return [t for t in trace if t]


def analyze(trace, dt, main_key):
    find = []
    n = len(trace)
    if n < 6:
        return [('HIGH', 'too few samples (%d); capture at least 8 frames across the move' % n)]
    keys = [k for k in trace[0] if isinstance(trace[0][k], (int, float)) and not isinstance(trace[0][k], bool) and k not in ('t', 'W', 'H')]
    span = {k: (max(r[k] for r in trace) - min(r[k] for r in trace)) for k in keys}
    mk = main_key or max(keys, key=lambda k: span[k] / (abs(statistics.mean(r[k] for r in trace)) + 1e-9) if k in ('h', 'sy') else span[k])
    v = [trace[i + 1][mk] - trace[i][mk] for i in range(n - 1)]
    rng = span[mk] or 1e-9
    eps = rng * 0.004
    moving = [abs(x) > eps for x in v]

    # stepped: frozen frames inside the active span of the move (Hold keys / low-fps snapping)
    idx = [i for i, m in enumerate(moving) if m]
    stepped, inside = 0, 0
    if idx:
        a, b = idx[0], idx[-1]
        inside = b - a + 1
        stepped = sum(1 for i in range(a, b + 1) if not moving[i])
    active = sum(moving)
    if inside >= 4 and stepped / inside > 0.3:
        find.append(('HIGH', f'stepped motion on "{mk}": {stepped} of {inside} frames inside the move are frozen, then it jumps. Use eased/linear keys at 60 fps, not Hold or 12 fps snapping.'))

    # dead holds: long runs where nothing at all changes (no breathing)
    run, longest = 0, 0
    for i in range(n - 1):
        same = all(abs(trace[i + 1][k] - trace[i][k]) <= max(span[k] * 0.002, 1e-9) for k in keys)
        run = run + 1 if same else 0
        longest = max(longest, run)
    if longest * dt >= 0.5:
        find.append(('MED', f'dead hold of {longest * dt:.2f}s with no change at all. Keep breathing/micro drift running (moving hold).'))

    # speed spikes: velocity jumps much larger than typical
    av = [abs(x) for x in v if abs(x) > eps]
    if len(av) > 4:
        med = statistics.median(av)
        acc = [abs(v[i + 1] - v[i]) for i in range(len(v) - 1)]
        spikes = sum(1 for a in acc if a > med * 2.5 and a > rng * 0.12)
        if spikes > max(2, len(acc) * 0.12):
            find.append(('MED', f'{spikes} sudden speed changes on "{mk}". Ease into and out of key poses, or thin out dense keys.'))

    # anticipation: before the largest excursion, a small move the other way on the main key,
    # or a squash (sy / height drop) before the stretch
    vals = [r[mk] for r in trace]
    base = vals[0]
    peak_i = max(range(n), key=lambda i: abs(vals[i] - base))
    direction = 1 if vals[peak_i] > base else -1
    opp = max([(base - x) * direction for x in vals[:peak_i]] or [0])
    has = opp >= abs(vals[peak_i] - base) * 0.03
    for k in ('sy', 'h'):
        if k in keys and k != mk and peak_i > 1:
            kb = trace[0][k]
            if min(r[k] for r in trace[:peak_i]) < kb - max(span[k] * 0.15, abs(kb) * 0.03):
                has = True
    if peak_i > 2 and not has:
        find.append(('MED', f'no anticipation before the main move on "{mk}" (peak at {trace[peak_i]["t"]:.2f}s). Add a small opposite move (squash/crouch) first.'))

    # squash/stretch present?
    if 'sy' in keys:
        lo, hi = min(r['sy'] for r in trace), max(r['sy'] for r in trace)
    elif 'h' in keys and 'w' in keys:
        ratios = [r['h'] / max(r['w'], 1) for r in trace]
        lo, hi = min(ratios) / ratios[0], max(ratios) / ratios[0]
    else:
        lo = hi = 1
    if hi - lo < 0.06 and span[mk] > 0:
        find.append(('LOW', f'little squash/stretch (range {lo:.2f}-{hi:.2f}). Squash on take-off and landing, stretch in fast motion.'))

    if any(r.get('clip') for r in trace):
        ts = [r['t'] for r in trace if r.get('clip')]
        edges = sorted({e for r in trace if r.get('clip') for e in r.get('edges', [])})
        find.append(('HIGH', f'character touches the frame edge ({", ".join(edges) or "edge"}) at {ts[0]:.2f}s-{ts[-1]:.2f}s. Add headroom or margin.'))

    summary = f'samples={n} dt={dt:.4f}s main="{mk}" range={rng:.2f} moving_frames={active} longest_hold={longest * dt:.2f}s'
    return find, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input', help='folder of frames or a JSON trace file')
    ap.add_argument('--dt', type=float, default=None, help='seconds between frames (default 1/60, or from trace t)')
    ap.add_argument('--key', default=None, help='trace field to treat as the main motion (default: auto)')
    ap.add_argument('--bg', default=None, help='background colour r,g,b for frames (default: top-left pixel)')
    ap.add_argument('--thresh', type=int, default=60, help='colour difference threshold for frames')
    ap.add_argument('--color', default=None, help='track only pixels near this colour (hex or r,g,b), ignoring shadows, dust and effects')
    ap.add_argument('--color-tol', type=int, default=40)
    a = ap.parse_args()
    if os.path.isdir(a.input):
        dt = a.dt or 1 / 60
        bg = tuple(int(x) for x in a.bg.split(',')) if a.bg else None
        col = (tuple(int(v) for v in a.color.split(',')) if ',' in a.color else tuple(int(a.color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))) if a.color else None
        trace = frames_trace(a.input, dt, bg, a.thresh, col, a.color_tol)
        key = a.key or 'bottom'
    else:
        trace = json.load(open(a.input))
        dt = a.dt or ((trace[1]['t'] - trace[0]['t']) if len(trace) > 1 else 1 / 60)
        key = a.key
    res = analyze(trace, dt, key)
    if os.path.isdir(a.input) and not isinstance(res, list):
        # confirm 'stepped' with a whole-frame pixel diff: bounding boxes measured in whole pixels can look frozen
        # while the picture is still changing (slow ends of eases, nested effects)
        find, summary = res
        if any(m.startswith('stepped') for _, m in find):
            from PIL import Image, ImageChops
            fs = sorted(f for f in os.listdir(a.input) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
            frozen = 0
            for x, y in zip(fs, fs[1:]):
                d = ImageChops.difference(Image.open(os.path.join(a.input, x)).convert('L'), Image.open(os.path.join(a.input, y)).convert('L'))
                if (d.getbbox() is None) or max(d.get_flattened_data() if hasattr(d, 'get_flattened_data') else d.getdata()) < 6:
                    frozen += 1
            # information only: idle motion elsewhere keeps whole frames changing, so this can't overrule the finding
            find = [(sv, (m + f' [whole-frame pixel diff: {frozen} identical frame pairs; if the subject is an effect with slow eased ends, check the frames by eye before trusting this]' if m.startswith('stepped') else m)) for sv, m in find]
        res = (find, summary)
    if isinstance(res, list):
        find, summary = res, ''
    else:
        find, summary = res
    print(summary)
    if not find:
        print('OK: no stiffness findings')
    for sev, msg in find:
        print(f'[{sev}] {msg}')
    sys.exit(1 if any(s == 'HIGH' for s, _ in find) else 0)


if __name__ == '__main__':
    main()
