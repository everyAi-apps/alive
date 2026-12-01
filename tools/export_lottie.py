#!/usr/bin/env python3
"""Export a rig + motion to a Lottie animation (.json) that plays on web, iOS, Android and React Native,
and imports into Rive (Rive: Import > Lottie).

Inputs
  --rig        rig.json from tools/auto_rig.py (parts, pivots, parents, vector shapes)
  --parts      parts-keys.json from tools/track_parts.py (per-part rotation/scale; root x/y)   [optional]
  --body       keys.json from tools/motion_transfer.py (whole-body x, y, sx, sy, rot)          [optional]
  --target-height  scale --body distances to this rig (reference height in px -> rig height)

Each part becomes a shape layer parented like the rig, with its anchor at the pivot, so rotations
happen at the joints. Easing per key is written as Lottie bezier handles (same curves as the keys).

  python3 tools/export_lottie.py --rig rig/rig.json --parts parts/parts-keys.json --fps 30 --out hop.json
  python3 tools/export_lottie.py --rig rig/rig.json --body transfer/keys.json --fps 60 --out hop.json
"""
import argparse, json, math, os


def hex_rgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]


def static(v):
    return {'a': 0, 'k': v}


def animated(keys, fn, fps, dims):
    """keys: list of dicts with 't' and 'bezier' (on the key that ENDS a segment). fn(key) -> value list."""
    if len(keys) < 2:
        return static(fn(keys[0]) if keys else [0] * dims)
    out = []
    for n, k in enumerate(keys):
        kf = {'t': round(k['t'] * fps, 3), 's': fn(k)}
        if n + 1 < len(keys):
            x1, y1, x2, y2 = keys[n + 1].get('bezier', (0, 0, 1, 1))
            kf['o'] = {'x': [x1] * dims, 'y': [y1] * dims}
            kf['i'] = {'x': [x2] * dims, 'y': [y2] * dims}
        out.append(kf)
    return {'a': 1, 'k': out}


def shape_group(shape, name):
    pts = shape['points']
    return {'ty': 'gr', 'nm': name, 'it': [
        {'ty': 'sh', 'ks': {'a': 0, 'k': {'c': True, 'v': pts, 'i': [[0, 0]] * len(pts), 'o': [[0, 0]] * len(pts)}}},
        {'ty': 'fl', 'c': static(hex_rgb(shape['fill'])), 'o': static(100), 'r': 1},
        {'ty': 'tr', 'p': static([0, 0]), 'a': static([0, 0]), 's': static([100, 100]), 'r': static(0), 'o': static(100)}]}


def build(rig, parts_keys, body_keys, fps, target_scale, name):
    W, H = rig['artboard']
    parts = {p['name']: p for p in rig['parts']}
    order = rig.get('order') or list(parts)
    ind = {n: i + 1 for i, n in enumerate(parts)}
    dur = 0.0
    for pk in (parts_keys or {}).values():
        dur = max(dur, pk['keys'][-1]['t'])
    if body_keys:
        dur = max(dur, body_keys[-1]['t'])
    op = max(1, round(dur * fps)) + 1
    layers = []
    for n in reversed(order):  # Lottie draws the first layer on top
        p = parts[n]
        par = p.get('parent')
        px, py = p['pivot']
        if par:
            # child position lives in the parent's space; parent anchor == parent position == its pivot
            pos = static([px, py, 0])
        else:
            pos = static([px, py, 0])
        rot = static(0)
        scl = static([100, 100, 100])
        pk = (parts_keys or {}).get(n)
        if pk:
            ks = pk['keys']
            if par:
                rot = animated(ks, lambda k: [k.get('rot_local', 0)], fps, 1)
            else:
                rot = animated(ks, lambda k: [k.get('rot', 0)], fps, 1)
                pos = animated(ks, lambda k: [px + k.get('x', 0), py + k.get('y', 0), 0], fps, 3)
            if any(abs(k.get('s', 1) - 1) > 1e-3 or abs(k.get('sx', 1) - 1) > 1e-3 or abs(k.get('sy', 1) - 1) > 1e-3 for k in ks):
                scl = animated(ks, lambda k: [k.get('s', 1) * k.get('sx', 1) * 100, k.get('s', 1) * k.get('sy', 1) * 100, 100], fps, 3)
        if not par and body_keys:
            ks = body_keys
            pos = animated(ks, lambda k: [px + k.get('x', 0) * target_scale, py + k.get('y', 0) * target_scale, 0], fps, 3)
            scl = animated(ks, lambda k: [k.get('sx', 1) * 100, k.get('sy', 1) * 100, 100], fps, 3)
            if any(abs(k.get('rot', 0)) > 0.5 for k in ks):
                rot = animated(ks, lambda k: [k.get('rot', 0)], fps, 1)
        layer = {'ddd': 0, 'ind': ind[n], 'ty': 4, 'nm': n, 'sr': 1, 'ip': 0, 'op': op, 'st': 0, 'bm': 0, 'ao': 0,
                 'ks': {'o': static(100), 'r': rot, 'p': pos, 'a': static([px, py, 0]), 's': scl},
                 'shapes': [shape_group(s, f'{n}-{i}') for i, s in enumerate(reversed(p['shapes']))]}
        if par:
            layer['parent'] = ind[par]
        layers.append(layer)
    return {'v': '5.7.4', 'fr': fps, 'ip': 0, 'op': op, 'w': W, 'h': H, 'nm': name, 'ddd': 0, 'assets': [], 'layers': layers}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rig', required=True)
    a.add_argument('--parts')
    a.add_argument('--body')
    a.add_argument('--fps', type=float, default=30)
    a.add_argument('--target-scale', type=float, default=1.0, help='multiply --body distances (rig px per reference px)')
    a.add_argument('--out', default='animation.json')
    o = a.parse_args()
    rig = json.load(open(o.rig))
    pk = json.load(open(o.parts)) if o.parts else None
    bk = json.load(open(o.body)) if o.body else None
    if isinstance(bk, dict):
        bk = bk.get('keys', bk)
    lot = build(rig, pk, bk, o.fps, o.target_scale, os.path.splitext(os.path.basename(o.out))[0])
    json.dump(lot, open(o.out, 'w'), separators=(',', ':'))
    print(f"wrote {o.out}: {len(lot['layers'])} layers, {lot['op']} frames at {o.fps} fps, {os.path.getsize(o.out) // 1024} KB")


if __name__ == '__main__':
    main()
