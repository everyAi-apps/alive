#!/usr/bin/env python3
"""motion_match.py - copy the motion of a whole screen (every element, every effect) from a video or
screen recording, rebuild it from fitted curves, and PROVE the rebuild matches.

motion_transfer.py copies one subject and track_parts.py copies the parts of one character. This one
copies a whole UI or effect sequence: cards sliding in on springs, a staggered list, a button pop, a
fade, a particle burst. Every moving element is tracked, every move is fitted with a spring
(stiffness, damping, mass) or a cubic-bezier, staggers and particle systems are measured, and the
result is saved as a character-free MOTION FILE that you can play on any art.

  python3 tools/motion_match.py extract clip.mp4 --fps 60 --out mm/            # measure + fit + verify
  python3 tools/motion_match.py extract frames/ --fps 30 --roi 0,80,390,700 --out mm/
  python3 tools/motion_match.py verify mm/motion.json --out mm/                 # re-run the proof
  python3 tools/motion_match.py retarget mm/motion.json --sprites e1=card.png,e2=star.png --out mm/mine/

Outputs (in --out):
  motion.json     the motion file: elements, fitted moves per property, staggers, particles, notice
  match.md        the proof: match score, per-element path and timing error, and every deviation
  compare.mp4     source | rebuild | difference, side by side (rebuild drawn from the FITTED curves)
  motion.css      CSS @keyframes per element (cubic-bezier, or linear() samples for springs)
  motion.reanimated.ts   React Native Reanimated configs (withSpring / withTiming + Easing.bezier)
  sprites/        each element cut from the source at its fullest frame (for study and Mode 1 only)
  NOTICE.txt      what may and may not be shipped

Rebuild modes for verify/retarget (see references/motion-match.md):
  --look source    draw with sprites cut from the source: only for footage you own or may copy (Mode 1)
  --look boxes     draw each element as a box in its measured colour: proves the motion alone (default)
  --look sprites   draw with YOUR art (--sprites id=file.png,...): the motion on your character
Nothing is uploaded anywhere; needs ffmpeg, numpy, Pillow, opencv-python (scikit-image optional for SSIM).
MIT License. Part of the "alive" animation skill.
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

try:
    import cv2
except ImportError:  # pragma: no cover
    sys.exit('motion_match needs opencv-python: pip install opencv-python')

NOTICE = """Alive motion match - notice
This file describes MOTION measured from a video: timing, paths, springs, easing, staggers and effect
structure. Motion and timing are measured and rebuilt as your own animation.
The source video, and any characters, artwork, logos, sounds and brand designs in it, belong to their
owners and may be protected by copyright, trademark or a licence. The sprites/ folder and --look source
rebuilds contain the source's pixels: use them only for study, or for footage you own or are licensed to
copy. Ship the motion on your own art (--look sprites). You are responsible for what you publish; for
commercial work that closely follows a recognisable sequence, ask a lawyer. Provided as is, without
warranty; the makers of Alive are not liable for how it is used. Educational and research use.
"""

PROPS = ('x', 'y', 'sx', 'sy', 'opacity', 'rot')


# ---------------------------------------------------------------- frames
def load_frames(inp, fps, start, end, width):
    if os.path.isdir(inp):
        fs = sorted(f for f in os.listdir(inp) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
        if not fs:
            sys.exit('no frames in ' + inp)
        ims = [np.asarray(Image.open(os.path.join(inp, f)).convert('RGB')) for f in fs]
        if width and ims[0].shape[1] != width:
            h = round(ims[0].shape[0] * width / ims[0].shape[1])
            ims = [np.asarray(Image.fromarray(i).resize((width, h), Image.LANCZOS)) for i in ims]
        return ims
    tmp = tempfile.mkdtemp()
    cmd = ['ffmpeg', '-loglevel', 'error', '-y']
    if start is not None:
        cmd += ['-ss', str(start)]
    if end is not None:
        cmd += ['-t', str(end - (start or 0))]
    vf = f'fps={fps}' + (f',scale={width}:-2' if width else '')
    cmd += ['-i', inp, '-vf', vf, os.path.join(tmp, 'f_%05d.png')]
    subprocess.run(cmd, check=True)
    ims = [np.asarray(Image.open(os.path.join(tmp, f)).convert('RGB')) for f in sorted(os.listdir(tmp))]
    shutil.rmtree(tmp, ignore_errors=True)
    return ims


def background(frames, mode):
    st = np.stack(frames).astype(np.float32)
    if mode == 'auto':  # the emptiest plate: first, last or median frame with the least edge energy
        cands = {'first': st[0], 'last': st[-1], 'median': np.median(st, axis=0)}
        def edges(im):
            g = im.mean(axis=2)
            return float(np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean())
        name = min(cands, key=lambda k: edges(cands[k]))
        print('background:', name)
        return cands[name]
    if mode == 'first':
        return st[0]
    if mode == 'last':
        return st[-1]
    if mode == 'median':
        return np.median(st, axis=0)
    if mode == 'mode':  # most common colour per pixel over time (robust when things sit still a long time)
        q = (st // 8).astype(np.int32)
        key = q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]
        out = np.empty(st.shape[1:], np.float32)
        for y in range(st.shape[1]):
            for x in range(st.shape[2]):
                vals, cnt = np.unique(key[:, y, x], return_counts=True)
                k = vals[cnt.argmax()]
                sel = key[:, y, x] == k
                out[y, x] = st[sel, y, x].mean(axis=0)
        return out
    g = float(mode)
    return np.full(st.shape[1:], g, np.float32)


# ---------------------------------------------------------------- detection + tracking
def detect(frame, bg, thresh, min_area, roi):
    d = np.abs(frame.astype(np.float32) - bg).max(axis=2)
    m = (d > thresh).astype(np.uint8)
    if roi:
        x, y, w, h = roi
        keep = np.zeros_like(m); keep[y:y + h, x:x + w] = 1; m &= keep
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a < min_area:
            continue
        mask = lab[y:y + h, x:x + w] == i
        pix = frame[y:y + h, x:x + w][mask].astype(np.float32)
        contrast = float(d[y:y + h, x:x + w][mask].mean())
        ys, xs = np.nonzero(mask)
        ang = 0.0
        if len(xs) > 30:
            cx, cy = xs.mean(), ys.mean()
            mu20, mu02, mu11 = ((xs - cx) ** 2).mean(), ((ys - cy) ** 2).mean(), ((xs - cx) * (ys - cy)).mean()
            if abs(mu20 - mu02) > 0.08 * (mu20 + mu02):  # only meaningful for elongated shapes
                ang = 0.5 * math.degrees(math.atan2(2 * mu11, mu20 - mu02))
        out.append({'cx': float(cents[i][0]), 'cy': float(cents[i][1]), 'x0': int(x), 'y0': int(y), 'w': int(w), 'h': int(h),
                    'area': int(a), 'color': [round(float(c)) for c in pix.mean(axis=0)], 'contrast': contrast, 'ang': ang})
    return out


def track(dets_per_frame, max_jump, max_gap):
    tracks, active = [], []
    for fi, dets in enumerate(dets_per_frame):
        used = set()
        pairs = []
        for ti, tr in enumerate(active):
            last = tr['obs'][-1]
            # predict with the last velocity
            vx = vy = 0.0
            if len(tr['obs']) >= 2:
                p = tr['obs'][-2]; g = max(1, last['f'] - p['f'])
                vx, vy = (last['cx'] - p['cx']) / g, (last['cy'] - p['cy']) / g
            gap = fi - last['f']
            px, py = last['cx'] + vx * gap, last['cy'] + vy * gap
            for di, d in enumerate(dets):
                dist = math.hypot(d['cx'] - px, d['cy'] - py)
                sz = abs(math.log((d['area'] + 1) / (last['area'] + 1)))
                col = sum(abs(a - b) for a, b in zip(d['color'], last['color'])) / 3
                cost = dist + 25 * sz + 0.3 * col
                lim = max_jump + 0.5 * math.hypot(vx, vy) * gap + 0.35 * max(last['w'], last['h'])
                if dist <= lim:
                    pairs.append((cost, ti, di))
        pairs.sort()
        took = set()
        for cost, ti, di in pairs:
            if ti in took or di in used:
                continue
            took.add(ti); used.add(di)
            o = dict(dets[di]); o['f'] = fi
            active[ti]['obs'].append(o)
        for di, d in enumerate(dets):
            if di not in used:
                o = dict(d); o['f'] = fi
                tr = {'obs': [o]}
                active.append(tr); tracks.append(tr)
        active = [t for t in active if fi - t['obs'][-1]['f'] <= max_gap]
    return tracks


# ---------------------------------------------------------------- curve models
def bez_eval(p, x):
    x1, y1, x2, y2 = p
    x = np.clip(np.asarray(x, dtype=np.float64), 0, 1)
    t = x.copy()
    for _ in range(8):  # Newton on x(t)
        xt = 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3
        dx = 3 * x1 * (1 - t) ** 2 + 6 * (x2 - x1) * t * (1 - t) + 3 * (1 - x2) * t * t
        t = np.clip(t - (xt - x) / np.where(np.abs(dx) < 1e-6, 1e-6, dx), 0, 1)
    return 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3


def spring_eval(omega, zeta, t):
    """Unit step response of a damped spring starting at rest (0 -> 1). t in seconds."""
    t = np.asarray(t, dtype=np.float64)
    if zeta < 1:
        wd = omega * math.sqrt(1 - zeta * zeta)
        return 1 - np.exp(-zeta * omega * t) * (np.cos(wd * t) + zeta * omega / wd * np.sin(wd * t))
    if abs(zeta - 1) < 1e-6:
        return 1 - np.exp(-omega * t) * (1 + omega * t)
    r1 = -omega * (zeta - math.sqrt(zeta * zeta - 1)); r2 = -omega * (zeta + math.sqrt(zeta * zeta - 1))
    return 1 - (r2 * np.exp(r1 * t) - r1 * np.exp(r2 * t)) / (r2 - r1)


def nelder_mead(f, x0, step, iters=400):
    n = len(x0)
    pts = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * step[i] for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = np.argsort(vals); pts = [pts[i] for i in order]; vals = [vals[i] for i in order]
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1]); fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1]); fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c); fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0] + 0.5 * (p - pts[0]) for p in pts]; vals = [f(p) for p in pts]
        if abs(vals[-1] - vals[0]) < 1e-10:
            break
    i = int(np.argmin(vals))
    return pts[i], vals[i]


def fit_curves(t, s, b, entrance, fps):
    """Fit a spring and a cubic-bezier to samples s at times t (seconds) settling at b.
    entrance=True: the move began before the element could be seen (it faded or flew in), so the
    start time (up to 4 frames earlier) and the start value are fitted too."""
    span = max(abs(b - s[0]), abs(np.ptp(s)), 1e-6)
    t = np.asarray(t, float); s = np.asarray(s, float)
    T1 = t[-1]

    def unpack(q, k):
        if entrance:
            tau = min(t[0], max(t[0] - 4 / fps, q[k])); a = q[k + 1]
        else:
            tau, a = t[0], s[0]
        return tau, a

    def e_spring(q):
        w, z = q[0], q[1]
        if w <= 0.5 or z <= 0.05 or z > 3:
            return 10.0
        tau, a = unpack(q, 2)
        v = a + (b - a) * spring_eval(w, z, t - tau)
        return float(np.sqrt(np.mean((v - s) ** 2))) / span

    def e_bez(q):
        x1, y1, x2, y2 = q[:4]
        pen = 0.0
        if not (0 <= x1 <= 1 and 0 <= x2 <= 1):
            pen += 1 + abs(min(x1, x2, 0)) + max(x1 - 1, x2 - 1, 0)
        if not (-1 <= y1 <= 2.5 and -1 <= y2 <= 2.5):
            pen += 1
        tau, a = unpack(q, 4)
        dur = max(T1 - tau, 1e-6)
        v = a + (b - a) * bez_eval((min(max(x1, 0), 1), y1, min(max(x2, 0), 1), y2), (t - tau) / dur)
        return float(np.sqrt(np.mean((v - s) ** 2))) / span + pen

    extra0 = [t[0] - 1 / fps, s[0]] if entrance else []
    extra_step = [1 / fps, 0.1 * span] if entrance else []
    dur = max(T1 - t[0], 1e-3)
    bs = None
    for z0 in (0.3, 0.55, 0.8, 1.0):
        w0 = 4.5 / (z0 * dur) if z0 < 1 else 6.0 / dur
        q, e = nelder_mead(e_spring, [w0, z0] + extra0, [w0 * 0.3, 0.15] + extra_step, 500)
        if bs is None or e < bs[1]:
            bs = (q, e)
    bb = None
    for st in ((.42, 0, .58, 1), (.2, .7, .4, 1), (.55, 0, .85, .45), (.3, 1.3, .5, 1), (0, 0, 1, 1)):
        q, e = nelder_mead(e_bez, list(st) + extra0, [.1, .1, .1, .1] + extra_step, 500)
        if bb is None or e < bb[1]:
            bb = (q, e)
    sp = {'omega': float(bs[0][0]), 'zeta': float(bs[0][1]), 'err': bs[1]}
    sp['tau'], sp['from'] = unpack(bs[0], 2)
    bz = {'bezier': [round(float(min(max(bb[0][0], 0), 1)), 3), round(float(bb[0][1]), 3), round(float(min(max(bb[0][2], 0), 1)), 3), round(float(bb[0][3]), 3)], 'err': bb[1]}
    bz['tau'], bz['from'] = unpack(bb[0], 4)
    bz['duration'] = float(T1 - bz['tau'])
    return sp, bz


def apple_from(omega, zeta):
    d = 2 * math.pi / omega
    bounce = 1 - zeta if zeta <= 1 else 1 / zeta - 1  # inverse of tools/springs.py from_apple
    return round(d, 3), round(bounce, 3)


# ---------------------------------------------------------------- segments
def series(obs, n_frames, prop, rest):
    """Per-frame value of one property (NaN where the element is not seen)."""
    v = np.full(n_frames, np.nan)
    for o in obs:
        if prop == 'x': v[o['f']] = o['cx']
        elif prop == 'y': v[o['f']] = o['cy']
        elif prop == 'sx': v[o['f']] = o['w'] / rest['w']
        elif prop == 'sy': v[o['f']] = o['h'] / rest['h']
        elif prop == 'opacity': v[o['f']] = min(1.0, o['contrast'] / max(rest['contrast'], 1e-6))
        elif prop == 'rot': v[o['f']] = o['ang']
    return v


def find_moves(v, fps, eps, min_frames=3):
    """Split a series into moves: runs where it changes, each ending once it has settled (a quiet run of
    0.12 s, so the slow turn at a spring's overshoot does not end the move early)."""
    idx = np.nonzero(~np.isnan(v))[0]
    if len(idx) < min_frames + 2:
        return []
    vv = v[idx]
    if np.nanmax(vv) - np.nanmin(vv) < eps:
        return []
    sm = np.convolve(vv, np.ones(3) / 3, mode='same'); sm[0], sm[-1] = vv[0], vv[-1]
    moving = np.abs(np.gradient(sm)) > eps * 0.12
    need = max(4, int(round(0.12 * fps)))
    moves, i = [], 0
    while i < len(vv):
        if not moving[i]:
            i += 1; continue
        j, quiet = i, 0
        while j < len(vv) - 1:
            j += 1
            quiet = quiet + 1 if not moving[j] else 0
            if quiet >= need:
                break
        a, b = max(0, i - 1), j - max(0, quiet - 2)
        b = max(b, a + 1)
        if abs(vv[b] - vv[a]) >= eps and b - a + 1 >= min_frames:
            moves.append((int(idx[a]), int(idx[b])))
        i = j + 1
    return moves


def fit_move(v, f0, f1, fps, prop, entrance=False):
    seg = v[f0:f1 + 1]
    ok = ~np.isnan(seg)
    if ok.sum() < 3:
        return None
    t = (f0 + np.arange(len(seg))[ok]) / fps
    s = seg[ok]
    b = float(np.median(s[-max(2, len(s) // 6):]))
    if abs(b - s[0]) < 1e-9 and np.ptp(s) < 1e-9:
        return None
    sp, bz = fit_curves(t, s, b, entrance, fps)
    over = float(max(0.0, ((s - s[0]) / (b - s[0]) if abs(b - s[0]) > 1e-9 else np.zeros_like(s)).max() - 1))
    use_spring = sp['err'] < bz['err'] * 0.9 or (over > 0.03 and sp['err'] <= bz['err'] * 1.3)
    best = sp if use_spring else bz
    m = {'prop': prop, 't0': round(best['tau'], 4), 't1': round(f1 / fps, 4), 'from': round(best['from'], 4), 'to': round(b, 4),
         'overshoot': round(over, 4), 'fit_err_bezier': round(bz['err'], 4), 'fit_err_spring': round(sp['err'], 4), 'entrance': bool(entrance)}
    if use_spring:
        w, z = sp['omega'], sp['zeta']
        d, bounce = apple_from(w, z)
        m.update({'model': 'spring', 'stiffness': round(w * w, 2), 'damping': round(2 * z * w, 3), 'mass': 1.0,
                  'zeta': round(z, 3), 'omega': round(w, 3), 'apple': {'duration': d, 'bounce': bounce}})
    else:
        m.update({'model': 'bezier', 'bezier': bz['bezier'], 'duration': round(bz['duration'], 4)})
    return m


def eval_move(m, t):
    """Value of one fitted move at time t (seconds, absolute)."""
    if t <= m['t0']:
        return m['from']
    dt = t - m['t0']
    if m['model'] == 'spring':
        p = float(spring_eval(m['omega'], m['zeta'], dt))
    else:
        p = float(bez_eval(m['bezier'], min(1.0, dt / max(m['duration'], 1e-6))))
    return m['from'] + (m['to'] - m['from']) * p


def eval_prop(el, prop, t):
    ms = [m for m in el['moves'] if m['prop'] == prop]
    rest = el['rest'][prop]
    if not ms:
        return rest
    val = ms[0]['from']
    for m in ms:
        if t >= m['t0']:
            val = eval_move(m, t)
    return val


# ---------------------------------------------------------------- staggers + particles
def find_staggers(elements):
    groups = {}
    for e in elements:
        for m in e['moves']:
            if m['t0'] <= 0:
                continue
            key = (m['prop'], 1 if m['to'] >= m['from'] else -1)
            groups.setdefault(key, []).append((m['t0'], e['id'], m))
    out = []
    for (prop, sign), items in groups.items():
        if len(items) < 3:
            continue
        items.sort(key=lambda i: i[0])
        best = None
        for i in range(len(items)):  # longest run of evenly spaced starts
            for j in range(i + 3, len(items) + 1):
                st = np.array([q[0] for q in items[i:j]]); g = np.diff(st)
                if g.mean() > 0.005 and g.std() <= max(0.012, 0.25 * g.mean()) and (best is None or j - i > best[1] - best[0]):
                    best = (i, j, g)
        if best:
            run = items[best[0]:best[1]]; g = best[2]
            models = sorted(set(q[2]['model'] for q in run))
            out.append({'prop': prop, 'model': '/'.join(models), 'elements': [q[1] for q in run],
                        'delay': round(float(g.mean()), 4), 'delay_sd': round(float(g.std()), 4)})
    return out


def particle_stats(tracks, fps, small_area):
    ps = [t for t in tracks if np.median([o['area'] for o in t['obs']]) <= small_area and len(t['obs']) >= 3]
    if len(ps) < 6:
        return None
    births = np.array([t['obs'][0]['f'] for t in ps]) / fps
    life = np.array([(t['obs'][-1]['f'] - t['obs'][0]['f']) for t in ps]) / fps
    v0, ang, acc = [], [], []
    for t in ps:
        o = t['obs']
        f = np.array([x['f'] for x in o]) / fps; x = np.array([q['cx'] for q in o]); y = np.array([q['cy'] for q in o])
        k = min(len(o), 4)
        vx, vy = np.polyfit(f[:k], x[:k], 1)[0], np.polyfit(f[:k], y[:k], 1)[0]
        v0.append(math.hypot(vx, vy)); ang.append(math.degrees(math.atan2(-vy, vx)))
        if len(o) >= 5:
            acc.append(np.polyfit(f, y, 2)[0] * 2)
    origin = (float(np.median([t['obs'][0]['cx'] for t in ps])), float(np.median([t['obs'][0]['cy'] for t in ps])))
    ang = np.array(ang)
    return {'count': len(ps), 'origin': [round(origin[0], 1), round(origin[1], 1)],
            'spawn': {'first': round(float(births.min()), 3), 'last': round(float(births.max()), 3)},
            'lifetime': {'mean': round(float(life.mean()), 3), 'sd': round(float(life.std()), 3)},
            'speed_px_s': {'mean': round(float(np.mean(v0)), 1), 'sd': round(float(np.std(v0)), 1)},
            'direction_deg': {'min': round(float(ang.min()), 1), 'max': round(float(ang.max()), 1), 'spread': round(float(np.ptp(ang)), 1)},
            'gravity_px_s2': round(float(np.median(acc)), 1) if acc else None,
            'size_px': round(float(np.median([math.sqrt(o['area']) for t in ps for o in t['obs']])), 1),
            'ids': [t['id'] for t in ps]}


# ---------------------------------------------------------------- extract
def extract(o):
    frames = load_frames(o.input, o.fps, o.start, o.end, o.width)
    H, W = frames[0].shape[:2]
    bg = background(frames, o.bg)
    roi = tuple(int(v) for v in o.roi.split(',')) if o.roi else None
    dets = [detect(f, bg, o.thresh, o.min_area, roi) for f in frames]
    tracks = track(dets, o.max_jump, o.max_gap)
    tracks = [t for t in tracks if len(t['obs']) >= o.min_frames]
    for i, t in enumerate(tracks):
        t['id'] = f'e{i + 1}'
    n = len(frames)
    elements = []
    os.makedirs(o.out, exist_ok=True)
    spr_dir = os.path.join(o.out, 'sprites'); os.makedirs(spr_dir, exist_ok=True)
    for t in tracks:
        obs = t['obs']
        full = max(obs, key=lambda q: (q['contrast'], q['area']))
        last = obs[-1]
        tail = obs[-5:]
        rest = {'w': max(1.0, float(np.median([q['w'] for q in tail]))), 'h': max(1.0, float(np.median([q['h'] for q in tail]))),
                'contrast': max(q['contrast'] for q in obs)}
        el = {'id': t['id'], 'first_frame': obs[0]['f'], 'last_frame': last['f'],
              'appears': round(obs[0]['f'] / o.fps, 4), 'disappears': round(last['f'] / o.fps, 4),
              'size': [round(rest['w'], 1), round(rest['h'], 1)], 'color': full['color'], 'moves': []}
        el['rest'] = {'x': last['cx'], 'y': last['cy'], 'sx': last['w'] / rest['w'], 'sy': last['h'] / rest['h'],
                      'opacity': min(1.0, last['contrast'] / max(rest['contrast'], 1e-6)), 'rot': last['ang']}
        eps = {'x': o.eps_px, 'y': o.eps_px, 'sx': 0.04, 'sy': 0.04, 'opacity': 0.08, 'rot': 3.0}
        for prop in PROPS:
            if prop == 'rot' and not o.rotation:
                continue
            v = series(obs, n, prop, rest)
            for f0, f1 in find_moves(v, o.fps, eps[prop]):
                m = fit_move(v, f0, f1, o.fps, prop, entrance=(f0 == obs[0]['f'] and obs[0]['f'] > 0))
                if m:
                    el['moves'].append(m)
        # the value before its first move = the start value (elements that fly in start off their rest)
        el['appears'] = min([el['appears']] + [m['t0'] for m in el['moves'] if m.get('entrance')])
        el['start'] = {p: (next((m['from'] for m in el['moves'] if m['prop'] == p), el['rest'][p])) for p in el['rest']}
        el['track'] = [{'f': q['f'], 'cx': round(q['cx'], 2), 'cy': round(q['cy'], 2), 'w': q['w'], 'h': q['h'],
                        'c': round(q['contrast'], 1), 'ang': round(q['ang'], 1)} for q in obs]
        # sprite at its fullest frame (alpha from the difference mask)
        fr = frames[full['f']]
        x0, y0, w, h = full['x0'], full['y0'], full['w'], full['h']
        crop = fr[y0:y0 + h, x0:x0 + w]
        alpha = (np.abs(crop.astype(np.float32) - bg[y0:y0 + h, x0:x0 + w]).max(axis=2) > o.thresh).astype(np.uint8) * 255
        Image.fromarray(np.dstack([crop, alpha])).save(os.path.join(spr_dir, el['id'] + '.png'))
        el['sprite'] = 'sprites/' + el['id'] + '.png'
        elements.append(el)
    parts = particle_stats(tracks, o.fps, o.particle_area)
    if parts:
        pid = set(parts['ids'])
        for e in elements:
            e['role'] = 'particle' if e['id'] in pid else 'element'
    else:
        for e in elements:
            e['role'] = 'element'
    Image.fromarray(bg.clip(0, 255).astype(np.uint8)).save(os.path.join(o.out, 'background.png'))
    motion = {'alive_motion': 1, 'notice': NOTICE.strip().splitlines()[1:4],
              'source': {'input': os.path.basename(o.input), 'fps': o.fps, 'frames': n, 'size': [W, H],
                         'duration': round(n / o.fps, 4), 'background': 'background.png', 'bg_mode': o.bg},
              'elements': elements, 'staggers': find_staggers([e for e in elements if e['role'] == 'element']),
              'particles': parts}
    json.dump(motion, open(os.path.join(o.out, 'motion.json'), 'w'), indent=1)
    open(os.path.join(o.out, 'NOTICE.txt'), 'w').write(NOTICE)
    write_css(motion, os.path.join(o.out, 'motion.css'))
    write_reanimated(motion, os.path.join(o.out, 'motion.reanimated.ts'))
    print(f'{len(elements)} elements, {sum(len(e["moves"]) for e in elements)} moves, '
          f'{len(motion["staggers"])} staggers, particles: {parts["count"] if parts else 0}')
    if not o.no_verify:
        verify_motion(motion, frames, o.out, o.look, {}, o.video)
    return motion


# ---------------------------------------------------------------- render + verify
def load_sprites(motion, base, look, sprites):
    out = {}
    for e in motion['elements']:
        p = None
        if look == 'sprites' and e['id'] in sprites:
            p = sprites[e['id']]
        elif look == 'source':
            p = os.path.join(base, e['sprite'])
        if p and os.path.exists(p):
            out[e['id']] = Image.open(p).convert('RGBA')
    return out


def state_at(e, t):
    return {p: eval_prop(e, p, t) if p in e['rest'] else 0 for p in ('x', 'y', 'sx', 'sy', 'opacity', 'rot')}


def render_frame(motion, t, bg_img, sprites, look):
    im = bg_img.copy() if bg_img is not None else Image.new('RGBA', tuple(motion['source']['size']), (255, 255, 255, 255))
    for e in motion['elements']:
        if t < e['appears'] - 1e-6 or t > e['disappears'] + 1e-6:
            continue
        s = state_at(e, t)
        w = max(1, round(e['size'][0] * s['sx'])); h = max(1, round(e['size'][1] * s['sy']))
        op = max(0.0, min(1.0, s['opacity']))
        if e['id'] in sprites:
            sp = sprites[e['id']].resize((w, h), Image.LANCZOS)
            if abs(s.get('rot', 0)) > 0.5:
                sp = sp.rotate(-s['rot'], expand=True, resample=Image.BICUBIC)
        else:
            sp = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(sp).rounded_rectangle([0, 0, w - 1, h - 1], radius=min(w, h) // 6, fill=tuple(e['color']) + (255,))
        if op < 1:
            a = sp.getchannel('A').point(lambda v: int(v * op)); sp.putalpha(a)
        im.alpha_composite(sp, (round(s['x'] - sp.width / 2), round(s['y'] - sp.height / 2)))
    return im


def ssim(a, b):
    try:
        from skimage.metrics import structural_similarity
        return float(structural_similarity(a, b, channel_axis=2, data_range=255))
    except Exception:
        return float(1 - np.abs(a.astype(np.float32) - b.astype(np.float32)).mean() / 255)


def verify_motion(motion, frames, out, look, sprites, video=True):
    fps = motion['source']['fps']; n = len(frames)
    bgp = os.path.join(out, motion['source'].get('background', 'background.png'))
    bg_img = Image.open(bgp).convert('RGBA') if os.path.exists(bgp) else None
    spr = load_sprites(motion, out, look, sprites)
    rows = []
    for e in motion['elements']:
        errs, terr = [], []
        for q in e['track']:
            t = q['f'] / fps
            s = state_at(e, t)
            errs.append(math.hypot(s['x'] - q['cx'], s['y'] - q['cy']))
        # timing error: shift that best aligns the fitted path to the tracked path (ms)
        fs = np.array([q['f'] for q in e['track']]); xs = np.array([q['cx'] for q in e['track']]); ys = np.array([q['cy'] for q in e['track']])
        best = (1e18, 0)
        for sh in range(-6, 7):
            ex = [state_at(e, (f + sh) / fps) for f in fs]
            err = float(np.mean([(s['x'] - x) ** 2 + (s['y'] - y) ** 2 for s, x, y in zip(ex, xs, ys)]))
            if err < best[0]:
                best = (err, sh)
        span = max(1.0, float(np.ptp(xs) + np.ptp(ys)))
        rows.append({'id': e['id'], 'role': e.get('role', 'element'), 'path_err_px': round(float(np.mean(errs)), 2),
                     'path_err_max': round(float(np.max(errs)), 2), 'timing_ms': round(best[1] * 1000 / fps, 1),
                     'span_px': round(span, 1), 'moves': len(e['moves'])})
    sims = []
    tmp = tempfile.mkdtemp()
    stride = 1 if n <= 240 else max(1, n // 240)
    for i in range(0, n, stride):
        ours = np.asarray(render_frame(motion, i / fps, bg_img, spr, look).convert('RGB'))
        src = frames[i]
        if look != 'sprites':
            sims.append(ssim(src, ours))
        if video:
            diff = np.abs(src.astype(np.int16) - ours.astype(np.int16)).astype(np.uint8)
            diff = (255 - np.clip(diff.astype(np.float32) * 2, 0, 255)).astype(np.uint8)
            Image.fromarray(np.hstack([src, ours, diff])).save(os.path.join(tmp, f'c_{i:05d}.png'))
    # score: motion (path error relative to how far things travel) and, when the look is comparable, the picture
    el = [r for r in rows if r['role'] == 'element' and r['moves'] > 0]
    if el:
        rel = np.mean([min(1.0, r['path_err_px'] / max(4.0, 0.08 * r['span_px'] + 2)) for r in el])
        motion_score = 100 * (1 - rel)
    else:
        motion_score = 0.0
    tr = [r for r in el if r['span_px'] > 6]
    timing_score = 100 * (1 - min(1.0, np.mean([abs(r['timing_ms']) for r in tr]) / 100)) if tr else 100.0
    pic = float(np.mean(sims)) * 100 if sims else None
    score = 0.6 * motion_score + 0.4 * timing_score if pic is None or look == 'boxes' else 0.45 * motion_score + 0.25 * timing_score + 0.3 * pic
    dev = deviations(motion, rows, look)
    lines = ['# Motion match: proof', '', f'Source: {motion["source"]["input"]}  {motion["source"]["frames"]} frames at {fps} fps, '
             f'{motion["source"]["size"][0]}x{motion["source"]["size"][1]}', f'Rebuild look: {look} (drawn from the fitted curves, not the tracks)', '',
             f'**Match score: {score:.0f} / 100**  (motion {motion_score:.0f}, timing {timing_score:.0f}' + (f', picture SSIM {pic:.0f}' if pic is not None else '') + ')', '',
             '| element | role | moves | mean path error px | max px | timing offset ms | travel px |', '|---|---|---|---|---|---|---|']
    for r in rows:
        tm = r['timing_ms'] if r['span_px'] > 6 else '-'
        lines.append(f'| {r["id"]} | {r["role"]} | {r["moves"]} | {r["path_err_px"]} | {r["path_err_max"]} | {tm} | {r["span_px"]} |')
    lines += ['', '## Fitted moves', '']
    for e in motion['elements']:
        for m in e['moves']:
            if m['model'] == 'spring':
                desc = f'spring stiffness {m["stiffness"]} damping {m["damping"]} mass 1 (zeta {m["zeta"]}; Apple duration {m["apple"]["duration"]} s, bounce {m["apple"]["bounce"]})'
            else:
                desc = f'cubic-bezier({", ".join(str(v) for v in m["bezier"])}) over {m["duration"]} s'
            lines.append(f'- {e["id"]} {m["prop"]}: {m["from"]} -> {m["to"]} at {m["t0"]} s, {desc}, overshoot {round(m["overshoot"] * 100, 1)}%')
    for s in motion.get('staggers', []):
        lines.append(f'- stagger on {s["prop"]}: {", ".join(s["elements"])} every {round(s["delay"] * 1000)} ms ({s["model"]})')
    p = motion.get('particles')
    if p:
        lines.append(f'- particles: {p["count"]} from {p["origin"]}, spawn {p["spawn"]["first"]}-{p["spawn"]["last"]} s, life {p["lifetime"]["mean"]} s '
                     f'(sd {p["lifetime"]["sd"]}), speed {p["speed_px_s"]["mean"]} px/s, spread {p["direction_deg"]["spread"]} deg, gravity {p["gravity_px_s2"]} px/s2')
    lines += ['', '## Deviations (everything the rebuild does not reproduce)', ''] + (['- none found'] if not dev else [f'- {d}' for d in dev])
    lines += ['', '## Notice', '', NOTICE]
    open(os.path.join(out, 'match.md'), 'w').write('\n'.join(lines) + '\n')
    if video and os.listdir(tmp):
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps / stride), '-pattern_type', 'glob', '-i', os.path.join(tmp, 'c_*.png'),
                        '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', os.path.join(out, 'compare.mp4')], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'match score {score:.0f}/100 (motion {motion_score:.0f}, timing {timing_score:.0f}' + (f', picture {pic:.0f}' if pic is not None else '') + f'); {len(dev)} deviations -> {os.path.join(out, "match.md")}')
    return score, rows, dev


def deviations(motion, rows, look):
    dev = []
    for r in rows:
        if r['role'] != 'element' or r['moves'] == 0:
            continue
        lim = max(4.0, 0.08 * r['span_px'] + 2)
        if r['path_err_px'] > lim:
            dev.append(f'{r["id"]}: path off by {r["path_err_px"]} px on average (limit {round(lim, 1)}); a move may be missing or two moves overlap')
        if abs(r['timing_ms']) > 34 and r['span_px'] > 6:
            dev.append(f'{r["id"]}: timing shifted {r["timing_ms"]} ms')
    for e in motion['elements']:
        for m in e['moves']:
            err = m['fit_err_spring'] if m['model'] == 'spring' else m['fit_err_bezier']
            if err > 0.06:
                dev.append(f'{e["id"]} {m["prop"]} at {m["t0"]} s: curve fit error {err} (shape not a single spring or bezier: split it or key it by hand)')
    dev.append('colour changes inside an element, gradients, blur, glow and shadows are not rebuilt; only position, scale, opacity'
               + (' and rotation' if any(m['prop'] == 'rot' for e in motion['elements'] for m in e['moves']) else ' (rotation off: --rotation to measure it)'))
    if motion.get('particles'):
        dev.append('particles are rebuilt one by one from their tracks; for new art, spawn them from the particle stats instead')
    if look == 'boxes':
        dev.append('look = boxes: the picture is placeholders by design; the score measures motion and timing')
    return dev


# ---------------------------------------------------------------- exporters
def css_linear_spring(m, steps=24):
    T = settle_time(m)
    pts = [float(spring_eval(m['omega'], m['zeta'], T * k / steps)) for k in range(steps + 1)]
    return T, 'linear(' + ', '.join(f'{p:.3f}' for p in pts) + ')'


def settle_time(m):
    if m['model'] != 'spring':
        return m['duration']
    t = 0.0
    while t < 5:
        t += 0.01
        if all(abs(float(spring_eval(m['omega'], m['zeta'], t + k * 0.01)) - 1) < 0.005 for k in range(10)):
            return round(t, 3)
    return 5.0


def write_css(motion, path):
    out = ['/* Alive motion match: one @keyframes per element move. Transforms are relative to the element\'s rest',
           '   position; set transform-origin: center. Motion only: the art is yours. */']
    for e in motion['elements']:
        if e.get('role') == 'particle':
            continue
        for k, m in enumerate(e['moves']):
            name = f'{e["id"]}-{m["prop"]}-{k}'
            rest = e['rest'][m['prop']]
            def tf(v):
                if m['prop'] == 'x': return f'transform: translateX({v - rest:.1f}px)'
                if m['prop'] == 'y': return f'transform: translateY({v - rest:.1f}px)'
                if m['prop'] in ('sx', 'sy'): return f'transform: scale{m["prop"][1].upper()}({v:.3f})'
                if m['prop'] == 'rot': return f'transform: rotate({v:.1f}deg)'
                return f'opacity: {max(0, min(1, v)):.3f}'
            if m['model'] == 'spring':
                dur, ease = css_linear_spring(m)
            else:
                dur, ease = m['duration'], 'cubic-bezier(' + ', '.join(str(v) for v in m['bezier']) + ')'
            out += [f'@keyframes {name} {{ from {{ {tf(m["from"])} }} to {{ {tf(m["to"])} }} }}',
                    f'.{e["id"]}.play-{m["prop"]}-{k} {{ animation: {name} {dur}s {ease} {m["t0"]}s both; }}']
    open(path, 'w').write('\n'.join(out) + '\n')


def write_reanimated(motion, path):
    out = ["// Alive motion match: React Native Reanimated configs per element move.",
           "// Usage: sv.value = withDelay(delayMs, MOVES.e1[0].anim(toValue)). Motion only: the art is yours.",
           "import { withDelay, withSpring, withTiming, Easing } from 'react-native-reanimated';", '', 'export const MOVES = {']
    for e in motion['elements']:
        if e.get('role') == 'particle':
            continue
        items = []
        for m in e['moves']:
            if m['model'] == 'spring':
                anim = f"(to: number) => withSpring(to, {{ stiffness: {m['stiffness']}, damping: {m['damping']}, mass: 1 }})"
            else:
                b = ', '.join(str(v) for v in m['bezier'])
                anim = f"(to: number) => withTiming(to, {{ duration: {round(m['duration'] * 1000)}, easing: Easing.bezier({b}) }})"
            items.append(f"    {{ prop: '{m['prop']}', delayMs: {round(m['t0'] * 1000)}, from: {m['from']}, to: {m['to']}, anim: {anim} }},")
        out += [f'  {e["id"]}: ['] + items + ['  ],']
    out += ['};', '']
    st = motion.get('staggers') or []
    if st:
        out += ['export const STAGGERS = ' + json.dumps(st) + ';', '']
    open(path, 'w').write('\n'.join(out))


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('extract')
    e.add_argument('input'); e.add_argument('--out', required=True)
    e.add_argument('--fps', type=float, default=30); e.add_argument('--start', type=float); e.add_argument('--end', type=float)
    e.add_argument('--width', type=int, default=480, help='analysis width in px (0 = keep)')
    e.add_argument('--bg', default='auto', help='auto (emptiest of first/last/median) | median | mode | first | last | grey level')
    e.add_argument('--roi', help='x,y,w,h: only measure inside this box (crop out status bars, captions)')
    e.add_argument('--thresh', type=float, default=28); e.add_argument('--min-area', type=int, default=12)
    e.add_argument('--min-frames', type=int, default=4); e.add_argument('--max-jump', type=float, default=60)
    e.add_argument('--max-gap', type=int, default=2); e.add_argument('--eps-px', type=float, default=3)
    e.add_argument('--particle-area', type=int, default=150, help='elements smaller than this (px area) may be particles')
    e.add_argument('--rotation', action='store_true', help='also measure rotation of elongated elements')
    e.add_argument('--look', default='boxes', choices=['boxes', 'source']); e.add_argument('--no-verify', action='store_true')
    e.add_argument('--no-video', dest='video', action='store_false')
    v = sub.add_parser('verify')
    v.add_argument('motion'); v.add_argument('--source', help='the same clip/frames (default: the input saved in motion.json, next to it)')
    v.add_argument('--out'); v.add_argument('--look', default='boxes', choices=['boxes', 'source', 'sprites']); v.add_argument('--sprites', default='')
    v.add_argument('--no-video', dest='video', action='store_false')
    r = sub.add_parser('retarget')
    r.add_argument('motion'); r.add_argument('--sprites', required=True, help='id=file.png,... (your art per element)')
    r.add_argument('--out', required=True); r.add_argument('--bg', help='your background image (default: plain white)')
    r.add_argument('--scale', type=float, default=1.0, help='scale your sprites relative to the measured element size')
    o = ap.parse_args()
    if o.cmd == 'extract':
        o.width = o.width or None
        extract(o)
    elif o.cmd == 'verify':
        motion = json.load(open(o.motion)); base = os.path.dirname(os.path.abspath(o.motion)); out = o.out or base
        src = o.source or os.path.join(base, motion['source']['input'])
        frames = load_frames(src, motion['source']['fps'], None, None, motion['source']['size'][0])
        sp = dict(kv.split('=', 1) for kv in o.sprites.split(',') if '=' in kv)
        if out != base:
            os.makedirs(out, exist_ok=True)
            for f in ('background.png',):
                if os.path.exists(os.path.join(base, f)):
                    shutil.copy(os.path.join(base, f), out)
            if os.path.isdir(os.path.join(base, 'sprites')) and not os.path.isdir(os.path.join(out, 'sprites')):
                shutil.copytree(os.path.join(base, 'sprites'), os.path.join(out, 'sprites'))
        verify_motion(motion, frames, out, o.look, sp, o.video)
    else:
        retarget(o)


def retarget(o):
    motion = json.load(open(o.motion))
    sp = dict(kv.split('=', 1) for kv in o.sprites.split(',') if '=' in kv)
    os.makedirs(o.out, exist_ok=True)
    sprites = {k: Image.open(p).convert('RGBA') for k, p in sp.items()}
    if o.scale != 1.0:
        for e in motion['elements']:
            e['size'] = [max(1, round(e['size'][0] * o.scale)), max(1, round(e['size'][1] * o.scale))]
    W, H = motion['source']['size']
    bg = Image.open(o.bg).convert('RGBA').resize((W, H)) if o.bg else Image.new('RGBA', (W, H), (255, 255, 255, 255))
    fps = motion['source']['fps']; n = motion['source']['frames']
    tmp = tempfile.mkdtemp()
    for i in range(n):
        render_frame(motion, i / fps, bg, sprites, 'sprites').convert('RGB').save(os.path.join(tmp, f'r_{i:05d}.png'))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-pattern_type', 'glob', '-i', os.path.join(tmp, 'r_*.png'),
                    '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', os.path.join(o.out, 'retarget.mp4')], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump(motion, open(os.path.join(o.out, 'motion.json'), 'w'), indent=1)
    write_css(motion, os.path.join(o.out, 'motion.css')); write_reanimated(motion, os.path.join(o.out, 'motion.reanimated.ts'))
    open(os.path.join(o.out, 'NOTICE.txt'), 'w').write(NOTICE)
    print('retargeted to your art ->', os.path.join(o.out, 'retarget.mp4'))


if __name__ == '__main__':
    main()
