#!/usr/bin/env python3
"""Expression atlas and expression cuts: the face swaps that sell a hit.

Studio mascots don't animate the eyes smoothly through a big moment: they CUT between a handful of
expressions on the beats (squint in the anticipation, wide eyes or happy arcs at the peak, a blink
on the landing, a smug settle). This tool:

  1. Finds the eyes in your rig (small dark shapes inside the head) and makes an atlas of variants
     from them: neutral, squint (anticipation), joy (^ ^ arcs), shock (wide), blink, smug (lids
     half down) - drawn from YOUR eye shapes, so they match the art.
  2. Writes atlas.svg (all variants side by side to check) and expressions.json (the shapes).
  3. With --graph (beats.py) or --times, schedules cuts on the beats and adds them to a Lottie
     (--lottie in, --out): each expression is a group in the head layer switched on and off with
     hold keys, so cuts are frame-exact on every Lottie player.

  python3 tools/expressions.py --rig rig.json --out face/
  python3 tools/expressions.py --rig rig.json --graph graph/graph.json --lottie anim.json --out face/ --lottie-out anim-face.json
  python3 tools/expressions.py --rig rig.json --times "0:neutral,0.15:squint,0.5:joy,0.8:blink,0.9:smug,1.2:neutral" ...
"""
import argparse, copy, json, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import load_json, parts_by_name, save_json  # noqa: E402

KINDS = ['neutral', 'squint', 'joy', 'shock', 'blink', 'smug']


def luma(hexc):
    h = hexc.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b


def area(pts):
    p = np.asarray(pts, float)
    return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1)))


def find_eyes(rig, head='head'):
    by = parts_by_name(rig)
    if head not in by:
        raise SystemExit('no head part in the rig (name it "head" or pass --head)')
    hp = by[head]
    big = max(area(s['points']) for s in hp['shapes'])
    eyes = []
    for i, s in enumerate(hp['shapes']):
        a = area(s['points'])
        if a < big * 0.08 and luma(s['fill']) < 110:
            eyes.append(i)
    # the two most similar-sized dark shapes at about the same height are the eyes
    if len(eyes) > 2:
        cs = {i: np.asarray(hp['shapes'][i]['points']).mean(0) for i in eyes}
        best = min(((abs(cs[a][1] - cs[b][1]) + abs(area(hp['shapes'][a]['points']) - area(hp['shapes'][b]['points'])) ** 0.5, a, b)
                    for k, a in enumerate(eyes) for b in eyes[k + 1:]))
        eyes = [best[1], best[2]]
    return eyes


def variant(pts, kind):
    p = np.asarray(pts, float)
    c = p.mean(0)
    w, h = np.ptp(p[:, 0]) or 1, np.ptp(p[:, 1]) or 1
    if kind == 'neutral':
        return p.tolist()
    if kind == 'squint':
        q = p.copy()
        q[:, 1] = c[1] + (p[:, 1] - c[1]) * 0.32
        return q.tolist()
    if kind == 'blink':
        q = p.copy()
        q[:, 1] = c[1] + (p[:, 1] - c[1]) * 0.1
        return q.tolist()
    if kind == 'shock':
        return (c + (p - c) * 1.45).tolist()
    if kind == 'smug':
        q = p.copy()
        top = c[1] - h * 0.05
        q[:, 1] = np.maximum(q[:, 1], top)  # upper lid comes down to just above the middle
        return q.tolist()
    if kind == 'joy':
        # a happy arc (^): a thick upside-down U the width of the eye
        n = 9
        r_out, r_in = w * 0.55, w * 0.55 - max(3.0, h * 0.4)
        cy = c[1] + h * 0.18
        outer = [(c[0] + r_out * math.cos(math.pi + math.pi * k / (n - 1)), cy + r_out * 0.9 * math.sin(math.pi + math.pi * k / (n - 1))) for k in range(n)]
        inner = [(c[0] + r_in * math.cos(math.pi + math.pi * k / (n - 1)), cy + r_in * 0.9 * math.sin(math.pi + math.pi * k / (n - 1))) for k in reversed(range(n))]
        return [list(map(float, q)) for q in outer + inner]
    raise ValueError(kind)


def atlas(rig, head='head'):
    by = parts_by_name(rig)
    eyes = find_eyes(rig, head)
    out = {'head': head, 'eyes': eyes, 'variants': {}}
    for k in KINDS:
        out['variants'][k] = [{'shape': i, 'points': [[round(x, 2), round(y, 2)] for x, y in variant(by[head]['shapes'][i]['points'], k)],
                               'fill': by[head]['shapes'][i]['fill']} for i in eyes]
    return out


def atlas_svg(rig, at):
    by = parts_by_name(rig)
    hp = by[at['head']]
    x0, y0, x1, y1 = hp['bbox']
    w, h = x1 - x0, y1 - y0
    tiles = []
    for col, k in enumerate(KINDS):
        g = [f'<g transform="translate({col * (w + 20) - x0 + 10},{-y0 + 26})">']
        for i, s in enumerate(hp['shapes']):
            if i in at['eyes']:
                continue
            g.append('<polygon points="' + ' '.join(f'{a},{b}' for a, b in s['points']) + f'" fill="{s["fill"]}"/>')
        for e in at['variants'][k]:
            g.append('<polygon points="' + ' '.join(f'{a},{b}' for a, b in e['points']) + f'" fill="{e["fill"]}"/>')
        g.append(f'<text x="{x0 + w / 2}" y="{y0 - 8}" font-family="sans-serif" font-size="{max(10, w / 10):.0f}" text-anchor="middle">{k}</text></g>')
        tiles.append('\n'.join(g))
    W = len(KINDS) * (w + 20) + 20
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {h + 40:.0f}" width="{W:.0f}" height="{h + 40:.0f}"><rect width="100%" height="100%" fill="white"/>\n' + '\n'.join(tiles) + '\n</svg>\n'


def schedule_from_graph(g):
    ev, out = g.get('events', {}), [(0.0, 'neutral')]
    beats = {b['name']: b for b in g.get('beats', [])}
    if 'anticipation' in beats:
        out.append((beats['anticipation']['start'], 'squint'))
    if 'takeoff' in ev:
        out.append((ev['takeoff'], 'neutral'))
    if 'apex' in ev:
        out.append((max(0.0, ev['apex'] - 0.1), 'joy'))
    if 'land' in ev:
        out += [(ev['land'], 'blink'), (ev['land'] + 2 / g.get('fps', 30), 'smug'), (ev['land'] + 0.5, 'neutral')]
    idle = g.get('segments', {}).get('idle')
    if idle:
        # a blink every few seconds in the idle loop (uneven, like a real one)
        fps = g.get('fps', 30)
        t0, t1 = idle['from'] / fps, idle['to'] / fps
        t = t0 + 0.9
        gaps = [2.3, 3.1, 1.7, 2.8]
        k = 0
        while t < t1 - 0.2:
            out += [(t, 'blink'), (t + 3 / fps, 'neutral')]
            t += gaps[k % len(gaps)]
            k += 1
    out.sort()
    return out


def add_to_lottie(anim, rig, at, sched, fps):
    """Each expression = a group inside the head layer, shown by hold keys on its opacity; the original eyes
    are hidden while another expression shows."""
    head = next((L for L in anim['layers'] if L['nm'] == at['head']), None)
    if head is None:
        raise SystemExit('head layer not found in the Lottie (export it with export_lottie.py from the same rig)')
    nshapes = len(parts_by_name(rig)[at['head']]['shapes'])
    # export_lottie writes groups in reversed shape order named head-<i>; i = reversed index
    eye_groups = [g for g in head['shapes'] if g.get('nm') in {f'{at["head"]}-{nshapes - 1 - i}' for i in at['eyes']}]

    def op_track(active):
        ks = []
        prev = None
        for t, k in sched:
            v = 100 if active(k) else 0
            if v != prev:
                ks.append({'t': round(t * fps, 3), 's': [v], 'h': 1})
                prev = v
        if not ks:
            return {'a': 0, 'k': 0}
        if ks[0]['t'] > 0:
            ks.insert(0, {'t': 0, 's': [100 if active('neutral') else 0], 'h': 1})
        return {'a': 1, 'k': ks} if len(ks) > 1 else {'a': 0, 'k': ks[0]['s'][0]}
    for g in eye_groups:
        tr = next(it for it in g['it'] if it['ty'] == 'tr')
        tr['o'] = op_track(lambda k: k == 'neutral')
    used = {k for _, k in sched if k != 'neutral'}
    new = []
    for k in KINDS:
        if k not in used:
            continue
        items = []
        for e in at['variants'][k]:
            pts = e['points']
            h = e['fill'].lstrip('#')
            col = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]
            items.append({'ty': 'gr', 'nm': f'eye-{k}', 'it': [
                {'ty': 'sh', 'ks': {'a': 0, 'k': {'c': True, 'v': pts, 'i': [[0, 0]] * len(pts), 'o': [[0, 0]] * len(pts)}}},
                {'ty': 'fl', 'c': {'a': 0, 'k': col}, 'o': {'a': 0, 'k': 100}, 'r': 1},
                {'ty': 'tr', 'p': {'a': 0, 'k': [0, 0]}, 'a': {'a': 0, 'k': [0, 0]}, 's': {'a': 0, 'k': [100, 100]}, 'r': {'a': 0, 'k': 0}, 'o': {'a': 0, 'k': 100}}]})
        items.append({'ty': 'tr', 'p': {'a': 0, 'k': [0, 0]}, 'a': {'a': 0, 'k': [0, 0]}, 's': {'a': 0, 'k': [100, 100]}, 'r': {'a': 0, 'k': 0},
                      'o': op_track(lambda kk, k=k: kk == k)})
        new.append({'ty': 'gr', 'nm': f'expression-{k}', 'it': items})
    head['shapes'] = new + head['shapes']  # on top of the face
    return anim


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--head', default='head')
    ap.add_argument('--graph')
    ap.add_argument('--times', help='t:expression pairs, e.g. "0:neutral,0.2:squint,0.5:joy"')
    ap.add_argument('--lottie')
    ap.add_argument('--lottie-out')
    ap.add_argument('--fps', type=float, default=None)
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig = load_json(o.rig)
    at = atlas(rig, o.head)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'expressions.json'), at)
    open(os.path.join(o.out, 'atlas.svg'), 'w').write(atlas_svg(rig, at))
    sched = []
    fps = o.fps or 30
    if o.graph:
        g = load_json(o.graph)
        fps = o.fps or g.get('fps', 30)
        sched = schedule_from_graph(g)
    if o.times:
        sched = sorted((float(a), b) for a, b in (kv.split(':') for kv in o.times.split(',')))
    if sched:
        save_json(os.path.join(o.out, 'cuts.json'), [{'t': round(t, 3), 'frame': int(round(t * fps)), 'expression': k} for t, k in sched])
    if o.lottie and o.lottie_out and sched:
        anim = load_json(o.lottie)
        fps = o.fps or anim.get('fr', fps)
        save_json(o.lottie_out, add_to_lottie(anim, rig, at, sched, fps))
    print(f'eyes: shapes {at["eyes"]} of {o.head}; {len(KINDS)} expressions -> {o.out}/atlas.svg' + (f'; {len(sched)} cuts' if sched else ''))
    return at


if __name__ == '__main__':
    main()
