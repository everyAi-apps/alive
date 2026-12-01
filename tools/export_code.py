#!/usr/bin/env python3
"""Export a rig + per-part motion as ready-to-use code.

  --target web       standalone HTML: inline SVG + Web Animations API (no libraries); also the
                     input for tools/render_video.mjs (MP4/GIF)
  --target reanimated  React Native component (react-native-svg + Reanimated): AnimatedRig.tsx
  --target godot     Godot 4 scene (.tscn): Polygon2D per part, pivots as node origins, AnimationPlayer
  --target all

  python3 tools/export_code.py --rig rig/rig.json --parts parts/parts-keys.json --target all --out export/
  (--body keys.json from motion_transfer.py drives the root's x/y/squash instead of, or on top of, --parts)

Every key keeps its fitted cubic-bezier, so the code moves exactly like the measured motion.
Reduced motion: the web and React Native exports check the system setting and show the rest pose.
"""
import argparse, json, math, os


def load(o):
    rig = json.load(open(o.rig))
    pk = json.load(open(o.parts)) if o.parts else {}
    bk = json.load(open(o.body)) if o.body else None
    if isinstance(bk, dict):
        bk = bk.get('keys', bk)
    return rig, pk, bk


def tracks(rig, pk, bk, scale):
    """per part: list of (t, rot, s, x, y, sx, sy, bezier_into_this_key)"""
    out = {}
    for p in rig['parts']:
        n = p['name']
        root = not p.get('parent')
        rows = []
        if root and bk:
            for k in bk:
                rows.append({'t': k['t'], 'rot': k.get('rot', 0), 'x': k.get('x', 0) * scale, 'y': k.get('y', 0) * scale,
                             'sx': k.get('sx', 1), 'sy': k.get('sy', 1), 'bez': k.get('bezier', (0, 0, 1, 1))})
        elif n in pk:
            for k in pk[n]['keys']:
                s = k.get('s', 1)
                rows.append({'t': k['t'], 'rot': k.get('rot' if root else 'rot_local', 0), 'x': k.get('x', 0) if root else 0,
                             'y': k.get('y', 0) if root else 0, 'sx': s * k.get('sx', 1), 'sy': s * k.get('sy', 1), 'bez': k.get('bezier', (0, 0, 1, 1))})
        out[n] = rows
    dur = max([r[-1]['t'] for r in out.values() if r] + [0.001])
    return out, dur


def svg_parts(rig, wrap):
    by = {p['name']: p for p in rig['parts']}
    kids = {}
    for p in rig['parts']:
        kids.setdefault(p.get('parent'), []).append(p['name'])
    order = rig.get('order') or [p['name'] for p in rig['parts']]
    rank = {n: i for i, n in enumerate(order)}

    def emit(n, ind):
        p = by[n]
        polys = ''.join(f'{ind}  <polygon points="{" ".join(f"{x},{y}" for x, y in s["points"])}" fill="{s["fill"]}"/>\n' for s in p['shapes'])
        ch = sorted(kids.get(n, []), key=lambda c: rank.get(c, 0))
        behind = [c for c in ch if rank.get(c, 0) < rank.get(n, 0)]
        front = [c for c in ch if rank.get(c, 0) >= rank.get(n, 0)]
        inner = ''.join(emit(c, ind + '  ') for c in behind) + polys + ''.join(emit(c, ind + '  ') for c in front)
        return wrap(n, p, inner, ind)
    roots = kids.get(None, [])
    return ''.join(emit(r, '  ') for r in roots)


# ---------------- web (WAAPI) ----------------
def web(rig, tr, dur, name):
    W, H = rig['artboard']
    by = {p['name']: p for p in rig['parts']}

    def wrap(n, p, inner, ind):
        px, py = p['pivot']
        return f'{ind}<g id="{n}" style="transform-box:view-box;transform-origin:{px:.1f}px {py:.1f}px">\n{inner}{ind}</g>\n'
    body = svg_parts(rig, wrap)
    anims = {}
    for n, rows in tr.items():
        if len(rows) < 2:
            continue
        kf = []
        for i, r in enumerate(rows):
            e = rows[i + 1]['bez'] if i + 1 < len(rows) else (0, 0, 1, 1)
            kf.append({'offset': round(r['t'] / dur, 5), 'easing': 'cubic-bezier(%g,%g,%g,%g)' % tuple(e),
                       'transform': f"translate({r['x']:.2f}px,{r['y']:.2f}px) rotate({r['rot']:.2f}deg) scale({r['sx']:.4f},{r['sy']:.4f})"})
        anims[n] = kf
    return f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name}</title><style>html,body{{margin:0;background:#fff}}svg{{display:block;width:100vw;height:100vh}}</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">
{body}</svg>
<script>
const DUR={dur * 1000:.0f}, KF={json.dumps(anims)};
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
window.animations=Object.entries(KF).map(([id,kf])=>document.getElementById(id).animate(kf,{{duration:DUR,iterations:reduce?0:Infinity,fill:'both'}}));
window.renderAt=t=>window.animations.forEach(a=>{{a.pause();a.currentTime=Math.min(t*1000,DUR-0.01)}});
window.DURATION=DUR/1000;
</script></body></html>
'''


# ---------------- React Native (Reanimated + react-native-svg) ----------------
def reanimated(rig, tr, dur, name):
    W, H = rig['artboard']
    comp = ''.join(c for c in name.title() if c.isalnum()) or 'Rig'

    def wrap(n, p, inner, ind):
        if tr.get(n) and len(tr[n]) > 1:
            return f'{ind}<AG animatedProps={{props_{safe(n)}}}>\n{inner}{ind}</AG>\n'
        return f'{ind}<G>\n{inner}{ind}</G>\n'
    body = svg_parts(rig, wrap).replace('<polygon', '<Polygon').replace('/>', ' />')
    hooks = []
    for n, rows in tr.items():
        if len(rows) < 2:
            continue
        px, py = next(p['pivot'] for p in rig['parts'] if p['name'] == n)
        keys = [[round(r['t'], 4), round(r['rot'], 3), round(r['x'], 2), round(r['y'], 2), round(r['sx'], 4), round(r['sy'], 4), list(r['bez'])] for r in rows]
        hooks.append(f'''  const props_{safe(n)} = useAnimatedProps(() => {{
    const [r, x, y, sx, sy] = sample(K_{safe(n)}, clock.value);
    return {{ transform: `translate(${{x + {px:.1f}}} ${{y + {py:.1f}}}) rotate(${{r}}) scale(${{sx}} ${{sy}}) translate(${{-{px:.1f}}} ${{-{py:.1f}}})` }};
  }});''')
        hooks.insert(0, f'const K_{safe(n)} = {json.dumps(keys)};')
    consts = '\n'.join(h for h in hooks if h.startswith('const K_'))
    props = '\n'.join(h for h in hooks if not h.startswith('const K_'))
    return f'''// {comp}.tsx - generated by Alive (tools/export_code.py). Needs react-native-svg and react-native-reanimated.
import React, {{ useEffect }} from 'react';
import Svg, {{ G, Polygon }} from 'react-native-svg';
import Animated, {{ Easing, useAnimatedProps, useReducedMotion, useSharedValue, withRepeat, withTiming }} from 'react-native-reanimated';

const AG = Animated.createAnimatedComponent(G);
const DUR = {dur:.4f};
{consts}

function bezier(x1: number, y1: number, x2: number, y2: number, x: number) {{
  'worklet';
  let lo = 0, hi = 1, t = x;
  for (let i = 0; i < 24; i++) {{
    t = (lo + hi) / 2;
    const xt = 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3;
    if (xt < x) lo = t; else hi = t;
  }}
  return 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3;
}}

// keys: [t, rot, x, y, sx, sy, bezierIntoThisKey]
function sample(K: any[], t: number) {{
  'worklet';
  if (t <= K[0][0]) return K[0].slice(1, 6);
  for (let i = 1; i < K.length; i++) {{
    if (t <= K[i][0]) {{
      const a = K[i - 1], b = K[i], [x1, y1, x2, y2] = b[6];
      const u = bezier(x1, y1, x2, y2, (t - a[0]) / (b[0] - a[0] || 1));
      return [1, 2, 3, 4, 5].map(j => a[j] + (b[j] - a[j]) * u);
    }}
  }}
  return K[K.length - 1].slice(1, 6);
}}

export default function {comp}({{ size = 240, loop = true }}: {{ size?: number; loop?: boolean }}) {{
  const reduced = useReducedMotion();
  const clock = useSharedValue(0);
  useEffect(() => {{
    if (reduced) {{ clock.value = 0; return; }}
    const run = withTiming(DUR, {{ duration: DUR * 1000, easing: Easing.linear }});
    clock.value = loop ? withRepeat(run, -1, false) : run;
  }}, [reduced, loop]);
{props}
  return (
    <Svg width={{size}} height={{size * {H / W:.4f}}} viewBox="0 0 {W} {H}">
{body}    </Svg>
  );
}}
'''


def safe(n):
    return ''.join(c if c.isalnum() else '_' for c in n)


# ---------------- Godot 4 ----------------
GODOT_EASE = {'linear': 1.0, 'inOut': -2.0, 'out': 0.4, 'in': 2.4, 'outStrong': 0.2, 'inStrong': 4.0, 'snap': 0.3}


def godot(rig, tr, dur, name, pk, bk):
    by = {p['name']: p for p in rig['parts']}
    lines = ['[gd_scene load_steps=3 format=3]', '', '[sub_resource type="Animation" id="Animation_main"]',
             f'resource_name = "{name}"', f'length = {dur:.4f}', 'loop_mode = 1']
    ti = 0
    paths = {}

    def path(n):
        p = by[n]
        return (path(p['parent']) + '/' if p.get('parent') else '') + n
    ease_of = {}
    src = {n: (pk[n]['keys'] if n in pk else []) for n in by}
    if bk:
        root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
        src[root] = bk
    for n, rows in tr.items():
        if len(rows) < 2:
            continue
        eases = [GODOT_EASE.get(k.get('ease', 'linear'), 1.0) for k in src[n][1:]] + [1.0]
        times = ', '.join(f"{r['t']:.4f}" for r in rows)
        trans = ', '.join(f'{e:g}' for e in eases)
        for prop, vals in (('rotation', [math.radians(r['rot']) for r in rows]),
                           ('scale', [f"Vector2({r['sx']:.4f}, {r['sy']:.4f})" for r in rows])):
            if prop == 'scale' and all(abs(r['sx'] - 1) < 1e-3 and abs(r['sy'] - 1) < 1e-3 for r in rows):
                continue
            vs = ', '.join(f'{v:.5f}' if isinstance(v, float) else v for v in vals)
            lines += [f'tracks/{ti}/type = "value"', f'tracks/{ti}/imported = false', f'tracks/{ti}/enabled = true',
                      f'tracks/{ti}/path = NodePath("{path(n)}:{prop}")', f'tracks/{ti}/interp = 1', f'tracks/{ti}/loop_wrap = true',
                      f'tracks/{ti}/keys = {{"times": PackedFloat32Array({times}), "transitions": PackedFloat32Array({trans}), "update": 0, "values": [{vs}]}}']
            ti += 1
        if not by[n].get('parent') and any(abs(r['x']) > 0.01 or abs(r['y']) > 0.01 for r in rows):
            px, py = by[n]['pivot']
            vs = ', '.join(f"Vector2({px + r['x']:.2f}, {py + r['y']:.2f})" for r in rows)
            lines += [f'tracks/{ti}/type = "value"', f'tracks/{ti}/path = NodePath("{path(n)}:position")', f'tracks/{ti}/interp = 1',
                      f'tracks/{ti}/keys = {{"times": PackedFloat32Array({times}), "transitions": PackedFloat32Array({trans}), "update": 0, "values": [{vs}]}}']
            ti += 1
    lines += ['', '[sub_resource type="AnimationLibrary" id="AnimationLibrary_main"]', f'_data = {{"{name}": SubResource("Animation_main")}}', '',
              f'[node name="{name}" type="Node2D"]', '']
    order = rig.get('order') or list(by)
    for n in sorted(by, key=lambda n: path(n).count('/')):
        p = by[n]
        px, py = p['pivot']
        ppx, ppy = by[p['parent']]['pivot'] if p.get('parent') else (0, 0)
        parent_path = '.' if not p.get('parent') else path(p['parent'])
        lines += [f'[node name="{n}" type="Node2D" parent="{parent_path}"]', f'position = Vector2({px - ppx:.2f}, {py - ppy:.2f})',
                  f'z_index = {order.index(n) if n in order else 0}', '']
        for i, s in enumerate(p['shapes']):
            poly = ', '.join(f'{x - px:.1f}, {y - py:.1f}' for x, y in s['points'])
            h = s['fill'].lstrip('#')
            r, g, b = (int(h[k:k + 2], 16) / 255 for k in (0, 2, 4))
            lines += [f'[node name="s{i}" type="Polygon2D" parent="{path(n)}"]', f'color = Color({r:.3f}, {g:.3f}, {b:.3f}, 1)',
                      f'polygon = PackedVector2Array({poly})', '']
    lines += ['[node name="AnimationPlayer" type="AnimationPlayer" parent="."]', 'libraries = {"": SubResource("AnimationLibrary_main")}',
              f'autoplay = "{name}"', '']
    return '\n'.join(lines)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rig', required=True)
    a.add_argument('--parts')
    a.add_argument('--body')
    a.add_argument('--target-scale', type=float, default=1.0)
    a.add_argument('--target', default='all', choices=['web', 'reanimated', 'godot', 'all'])
    a.add_argument('--name', default='alive')
    a.add_argument('--out', default='export')
    o = a.parse_args()
    os.makedirs(o.out, exist_ok=True)
    rig, pk, bk = load(o)
    tr, dur = tracks(rig, pk, bk, o.target_scale)
    done = []
    if o.target in ('web', 'all'):
        f = os.path.join(o.out, f'{o.name}.html'); open(f, 'w').write(web(rig, tr, dur, o.name)); done.append(f)
    if o.target in ('reanimated', 'all'):
        comp = ''.join(c for c in o.name.title() if c.isalnum()) or 'Rig'
        f = os.path.join(o.out, f'{comp}.tsx'); open(f, 'w').write(reanimated(rig, tr, dur, o.name)); done.append(f)
    if o.target in ('godot', 'all'):
        f = os.path.join(o.out, f'{o.name}.tscn'); open(f, 'w').write(godot(rig, tr, dur, o.name, pk, bk)); done.append(f)
    print('wrote', ', '.join(done), f'({dur:.2f} s)')


if __name__ == '__main__':
    main()
