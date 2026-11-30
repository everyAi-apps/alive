#!/usr/bin/env python3
"""Export a rig + motion to Spine (skeleton JSON + texture atlas) for games and apps that use Spine runtimes.

Inputs
  --rig      rig.json from tools/auto_rig.py run with --sprites (cut-out PNG per part in rig/sprites/)
  --parts    parts-keys.json from tools/track_parts.py (per-part rotation/scale, root x/y)   [optional]
  --body     keys.json from tools/motion_transfer.py (whole-body x, y, sx, sy)              [optional]

Outputs (in --out)
  skeleton.json   bones at the rig's pivots, one slot per part in draw order, an animation with
                  Bezier curves matching the measured eases (Spine 4.1 JSON)
  skeleton.atlas  + skeleton.png   all part images packed into one texture (libGDX atlas format)

  python3 tools/export_spine.py --rig rig/rig.json --parts parts/parts-keys.json --fps 30 --name flap --out spine/

Spine's coordinates are y-up with the root at the character's feet; rotations are counter-clockwise,
so screen rotations are negated. Open skeleton.json in the Spine editor (Import Data) or load it with
any Spine 4.1 runtime. Spine runtimes are free to use for people who own a Spine editor licence
(see esotericsoftware.com/spine-runtimes-license); check that before shipping.
"""
import argparse, json, os
from PIL import Image


def pack(sprites, folder, pad=2, max_w=2048):
    """Simple shelf packer: tallest first, rows left to right."""
    items = sorted(sprites.items(), key=lambda kv: -kv[1]['h'])
    x = y = row_h = 0
    W = 0
    pos = {}
    for name, s in items:
        w, h = s['w'] + pad * 2, s['h'] + pad * 2
        if x + w > max_w:
            x, y, row_h = 0, y + row_h, 0
        pos[name] = (x + pad, y + pad)
        x += w
        row_h = max(row_h, h)
        W = max(W, x)
    H = y + row_h
    # power-of-two-ish sizes are friendlier to GPUs
    p2 = lambda v: 1 << (max(1, v) - 1).bit_length()
    sheet = Image.new('RGBA', (p2(W), p2(H)), (0, 0, 0, 0))
    for name, (px, py) in pos.items():
        sheet.paste(Image.open(os.path.join(folder, f'{name}.png')).convert('RGBA'), (px, py))
    return sheet, pos


def curve(t0, v0, t1, v1, bez):
    x1, y1, x2, y2 = bez
    return [round(t0 + x1 * (t1 - t0), 4), round(v0 + y1 * (v1 - v0), 4), round(t0 + x2 * (t1 - t0), 4), round(v0 + y2 * (v1 - v0), 4)]


def timeline(keys, fn, dims):
    """keys with 't' and 'bezier' (on the key that ENDS a segment) -> Spine keys with value(s) and curve."""
    out = []
    for n, k in enumerate(keys):
        vals = fn(k)
        e = {'time': round(k['t'], 4)}
        if dims == 1:
            e['value'] = round(vals[0], 3)
        else:
            e.update({a: round(v, 3) for a, v in zip(('x', 'y'), vals)})
        if n + 1 < len(keys):
            nx = keys[n + 1]
            bez = nx.get('bezier', (0, 0, 1, 1))
            if tuple(bez) != (0, 0, 1, 1):
                nv = fn(nx)
                c = []
                for i in range(dims):
                    c += curve(k['t'], vals[i], nx['t'], nv[i], bez)
                e['curve'] = c
        out.append(e)
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rig', required=True)
    a.add_argument('--parts')
    a.add_argument('--body')
    a.add_argument('--target-scale', type=float, default=1.0)
    a.add_argument('--name', default='animation')
    a.add_argument('--out', default='spine')
    o = a.parse_args()
    rig = json.load(open(o.rig))
    if 'sprites' not in rig:
        raise SystemExit('rig.json has no sprites: run tools/auto_rig.py with --sprites first')
    folder = os.path.join(os.path.dirname(os.path.abspath(o.rig)), 'sprites')
    os.makedirs(o.out, exist_ok=True)
    W, H = rig['artboard']
    parts = {p['name']: p for p in rig['parts']}
    root = next(n for n, p in parts.items() if not p.get('parent'))
    ox, oy = parts[root]['pivot']  # Spine origin at the root pivot (the feet)
    to_spine = lambda x, y: (x - ox, oy - y)

    bones = [{'name': 'root'}]
    done = {'root'}

    def add_bone(n):
        if n in done:
            return
        p = parts[n]
        par = p.get('parent') or 'root'
        if par != 'root':
            add_bone(par)
        px, py = p['pivot']
        if par == 'root':
            lx, ly = to_spine(px, py)
        else:
            qx, qy = parts[par]['pivot']
            lx, ly = px - qx, qy - py
        bones.append({'name': n, 'parent': par, 'x': round(lx, 2), 'y': round(ly, 2)})
        done.add(n)
    for n in parts:
        add_bone(n)

    order = rig.get('order') or list(parts)
    slots = [{'name': n, 'bone': n, 'attachment': n} for n in order if n in rig['sprites']]
    attachments = {}
    for n, s in rig['sprites'].items():
        cx, cy = s['x'] + s['w'] / 2, s['y'] + s['h'] / 2
        px, py = parts[n]['pivot']
        attachments[n] = {n: {'x': round(cx - px, 2), 'y': round(py - cy, 2), 'width': s['w'], 'height': s['h']}}

    anim = {}
    pk = json.load(open(o.parts)) if o.parts else {}
    for n, entry in pk.items():
        if n not in parts:
            continue
        ks = entry['keys']
        tl = {}
        if parts[n].get('parent'):
            tl['rotate'] = timeline(ks, lambda k: [-k.get('rot_local', 0)], 1)
        else:
            tl['rotate'] = timeline(ks, lambda k: [-k.get('rot', 0)], 1)
            tl['translate'] = timeline(ks, lambda k: [k.get('x', 0), -k.get('y', 0)], 2)
        if any(abs(k.get('s', 1) - 1) > 1e-3 for k in ks):
            tl['scale'] = timeline(ks, lambda k: [k.get('s', 1), k.get('s', 1)], 2)
        anim[n] = tl
    if o.body:
        bk = json.load(open(o.body))
        bk = bk.get('keys', bk) if isinstance(bk, dict) else bk
        tl = anim.setdefault(root, {})
        tl['translate'] = timeline(bk, lambda k: [k.get('x', 0) * o.target_scale, -k.get('y', 0) * o.target_scale], 2)
        tl['scale'] = timeline(bk, lambda k: [k.get('sx', 1), k.get('sy', 1)], 2)

    sk = {'skeleton': {'spine': '4.1.00', 'x': -ox, 'y': oy - H, 'width': W, 'height': H, 'images': './sprites/'},
          'bones': bones, 'slots': slots, 'skins': [{'name': 'default', 'attachments': attachments}],
          'animations': {o.name: {'bones': anim}}}
    json.dump(sk, open(os.path.join(o.out, 'skeleton.json'), 'w'), indent=1)

    sheet, pos = pack(rig['sprites'], folder)
    sheet.save(os.path.join(o.out, 'skeleton.png'))
    lines = ['skeleton.png', f'size: {sheet.width},{sheet.height}', 'filter: Linear,Linear', 'pma: false']
    for n, (x, y) in pos.items():
        s = rig['sprites'][n]
        lines += [n, f"bounds: {x},{y},{s['w']},{s['h']}"]
    open(os.path.join(o.out, 'skeleton.atlas'), 'w').write('\n'.join(lines) + '\n')
    print(f"wrote {o.out}/skeleton.json ({len(bones) - 1} bones, {len(slots)} slots, animation '{o.name}'), skeleton.atlas, skeleton.png {sheet.width}x{sheet.height}")


if __name__ == '__main__':
    main()
