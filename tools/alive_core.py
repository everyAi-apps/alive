#!/usr/bin/env python3
"""Shared pieces for Alive's rig tools: load a rig and its per-part keys, sample a pose at any time,
forward kinematics (where every part and point is on the artboard), a dependency-free renderer
(PIL polygons) and turning per-frame samples back into eased pose keys.

Formats (the same ones every Alive tool reads and writes):
  rig.json        {artboard:[w,h], order:[...], parts:[{name, parent, pivot:[x,y], bbox, shapes:[{points, fill}]}]}
  parts-keys.json {part: {parent, pivot, keys:[{t, x, y, rot, rot_local, s, bezier:[x1,y1,x2,y2]}]}}
                  root parts use x, y, rot; child parts use rot_local (relative to the parent); s = uniform
                  scale; optional sx/sy on any part. 'bezier' eases the segment that ENDS at that key.
"""
import json, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

PROPS = ('x', 'y', 'rot', 's', 'sx', 'sy')
DEFAULT = {'x': 0.0, 'y': 0.0, 'rot': 0.0, 's': 1.0, 'sx': 1.0, 'sy': 1.0}


def load_json(p):
    with open(p) as f:
        return json.load(f)


def save_json(p, data):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, 'w') as f:
        json.dump(data, f, indent=1)


def parts_by_name(rig):
    return {p['name']: p for p in rig['parts']}


def children(rig):
    kids = {}
    for p in rig['parts']:
        kids.setdefault(p.get('parent'), []).append(p['name'])
    return kids


def depth_order(rig):
    """Parents before children."""
    by, kids, out = parts_by_name(rig), children(rig), []

    def walk(n):
        out.append(n)
        for c in kids.get(n, []):
            walk(c)
    for r in kids.get(None, []):
        walk(r)
    return [n for n in out if n in by]


def bez_y(b, u):
    """cubic-bezier(x1,y1,x2,y2) eased value at progress u (0..1), solved for x by Newton + bisection."""
    x1, y1, x2, y2 = b
    if (x1, y1, x2, y2) == (0, 0, 1, 1):
        return u

    def cx(s):
        return 3 * x1 * s * (1 - s) ** 2 + 3 * x2 * s * s * (1 - s) + s ** 3

    def cy(s):
        return 3 * y1 * s * (1 - s) ** 2 + 3 * y2 * s * s * (1 - s) + s ** 3
    lo, hi, s = 0.0, 1.0, u
    for _ in range(30):
        x = cx(s)
        if abs(x - u) < 1e-6:
            break
        if x < u:
            lo = s
        else:
            hi = s
        s = (lo + hi) / 2
    return cy(s)


def key_value(k, prop, root):
    if prop == 'rot':
        return k.get('rot' if root else 'rot_local', k.get('rot', 0.0) if not root else 0.0)
    if prop in ('sx', 'sy'):
        return k.get(prop, k.get('s', 1.0))
    return k.get(prop, DEFAULT[prop])


def sample_keys(keys, t, root=True):
    """Pose of one part at time t from its keys."""
    out = dict(DEFAULT)
    if not keys:
        return out
    if t <= keys[0]['t']:
        k = keys[0]
        return {p: key_value(k, p, root) for p in PROPS}
    if t >= keys[-1]['t']:
        k = keys[-1]
        return {p: key_value(k, p, root) for p in PROPS}
    for a, b in zip(keys, keys[1:]):
        if a['t'] <= t <= b['t']:
            u = (t - a['t']) / ((b['t'] - a['t']) or 1)
            e = bez_y(b.get('bezier', (0, 0, 1, 1)), u)
            return {p: key_value(a, p, root) + (key_value(b, p, root) - key_value(a, p, root)) * e for p in PROPS}
    return out


def duration(pk):
    return max([v['keys'][-1]['t'] for v in pk.values() if v.get('keys')] + [0.0])


def pose_at(rig, pk, t):
    pose = {}
    for p in rig['parts']:
        n = p['name']
        root = not p.get('parent')
        pose[n] = sample_keys(pk.get(n, {}).get('keys', []), t, root)
        if not root:
            pose[n]['x'] = pose[n]['y'] = 0.0
    return pose


def mat(a=1, b=0, c=0, d=1, e=0, f=0):
    return np.array([[a, c, e], [b, d, f], [0, 0, 1]], float)


def local_matrix(part, q):
    px, py = part['pivot']
    r = math.radians(q['rot'])
    sx, sy = q['s'] * q['sx'], q['s'] * q['sy']
    T1 = mat(e=px + q['x'], f=py + q['y'])
    R = mat(math.cos(r), math.sin(r), -math.sin(r), math.cos(r))
    S = mat(sx, 0, 0, sy)
    T0 = mat(e=-px, f=-py)
    return T1 @ R @ S @ T0


def world(rig, pose):
    """part name -> 3x3 matrix taking rest-pose artboard points to their posed position."""
    by, W = parts_by_name(rig), {}
    for n in depth_order(rig):
        p = by[n]
        L = local_matrix(p, pose.get(n, DEFAULT))
        W[n] = (W[p['parent']] @ L) if p.get('parent') in W else L
    return W


def apply(M, pts):
    a = np.asarray(pts, float)
    if a.size == 0:
        return a.reshape(0, 2)
    h = np.c_[a, np.ones(len(a))]
    return (h @ M.T)[:, :2]


def part_points(part):
    return np.concatenate([np.asarray(s['points'], float) for s in part['shapes']]) if part['shapes'] else np.zeros((0, 2))


def draw_order(rig):
    order = rig.get('order') or [p['name'] for p in rig['parts']]
    return [n for n in order if n in parts_by_name(rig)]


def render(rig, pose, size=None, bg=(255, 255, 255), scale=1.0, alpha=255, view=None):
    """Draw the posed rig with PIL. Returns an RGBA image. view=(x0, y0, x1, y1) frames a region of the artboard."""
    from PIL import Image, ImageDraw
    W, H = rig['artboard']
    x0, y0, x1, y1 = view or (0, 0, W, H)
    W, H = x1 - x0, y1 - y0
    w, h = (size or (int(W * scale), int(H * scale)))
    k = w / W
    im = Image.new('RGBA', (w, h), (*bg, 255) if bg is not None else (0, 0, 0, 0))
    d = ImageDraw.Draw(im, 'RGBA')
    by, M = parts_by_name(rig), world(rig, pose)
    for n in draw_order(rig):
        for s in by[n]['shapes']:
            pts = (apply(M[n], s['points']) - (x0, y0)) * k
            col = s.get('fill', '#888888').lstrip('#')
            rgb = tuple(int(col[i:i + 2], 16) for i in (0, 2, 4))
            if len(pts) >= 3:
                d.polygon([tuple(p) for p in pts], fill=(*rgb, alpha))
    return im


def head_units(rig):
    """Height of the head (or the tallest top part) in artboard px: the unit motion is scaled in."""
    by = parts_by_name(rig)
    if 'head' in by:
        b = by['head']['bbox']
        return float(b[3] - b[1])
    allb = np.array([p['bbox'] for p in rig['parts']], float)
    return float((allb[:, 3].max() - allb[:, 1].min()) / 3)


def rest_bbox(rig):
    allb = np.array([p['bbox'] for p in rig['parts']], float)
    return allb[:, 0].min(), allb[:, 1].min(), allb[:, 2].max(), allb[:, 3].max()


def keys_from_samples(rows, props, tol=0.004, root=True):
    """Per-frame dicts (t + props) -> simplified eased pose keys in the parts-keys format."""
    from motion_transfer import simplify
    live = [p for p in props if max(r[p] for r in rows) - min(r[p] for r in rows) > 1e-6]
    if not live:
        k0 = {'t': rows[0]['t']}
        k1 = {'t': rows[-1]['t']}
        for p in props:
            k0[p] = k1[p] = rows[0][p]
        keys = [k0, k1]
    else:
        keys, _ = simplify(rows, live, tol)
        for k in keys:
            i = min(range(len(rows)), key=lambda j: abs(rows[j]['t'] - k['t']))
            for p in props:
                k.setdefault(p, rows[i][p])
    out = []
    for k in keys:
        o = {'t': round(k['t'], 4)}
        for p in props:
            name = p if (root or p != 'rot') else 'rot_local'
            o[name] = round(float(k[p]), 4)
        if 'bezier' in k:
            o['bezier'] = list(k['bezier'])
            o['ease'] = k.get('ease', 'custom')
        out.append(o)
    return out


def write_keys(rig, frames, fps, tol=0.004):
    """frames: list of pose dicts (part -> props) at 1/fps -> parts-keys dict."""
    by, pk = parts_by_name(rig), {}
    for n, p in by.items():
        root = not p.get('parent')
        rows = [{'t': i / fps, **{q: f[n][q] for q in PROPS}} for i, f in enumerate(frames)]
        props = ['x', 'y', 'rot', 's'] if root else ['rot', 's']
        if any(abs(r['sx'] - r['sy']) > 1e-4 or abs(r['sx'] - 1) > 1e-4 for r in rows):
            props += ['sx', 'sy']
        pk[n] = {'parent': p.get('parent'), 'pivot': p['pivot'], 'keys': keys_from_samples(rows, props, tol, root)}
    return pk


def sample_frames(rig, pk, fps, dur=None):
    dur = duration(pk) if dur is None else dur
    n = max(2, int(round(dur * fps)) + 1)
    return [pose_at(rig, pk, i / fps) for i in range(n)]


def motion_view(rig, frames, pad=0.06):
    """Bounding box of the character over every frame (for previews that keep it in frame)."""
    by = parts_by_name(rig)
    lo, hi = np.array([1e9, 1e9]), np.array([-1e9, -1e9])
    for f in frames:
        M = world(rig, f)
        for n, p in by.items():
            pts = apply(M[n], part_points(p))
            if len(pts):
                lo, hi = np.minimum(lo, pts.min(0)), np.maximum(hi, pts.max(0))
    d = (hi - lo) * pad
    return (lo[0] - d[0], lo[1] - d[1], hi[0] + d[0], hi[1] + d[1])


def remove_slide(frames, root, on):
    """Feet planted: through each run of contact frames x stays where the contact began, and the
    sliding removed is carried as an offset into everything after (no jump when it lifts off).
    Returns [(start, end, px removed)]."""
    off, out, i, n = 0.0, [], 0, len(frames)
    while i < n:
        if not on[i]:
            frames[i][root]['x'] -= off
            i += 1
            continue
        j = i
        while j + 1 < n and on[j + 1]:
            j += 1
        x0 = frames[i][root]['x'] - off
        removed = 0.0
        for k in range(i, j + 1):
            removed = (frames[k][root]['x'] - off) - x0
            frames[k][root]['x'] = x0
        out.append((i, j, abs(removed)))
        off += removed
        i = j + 1
    return out
