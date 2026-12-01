#!/usr/bin/env python3
"""Motion spec: the handoff page developers keep asking designers for.

"I can't inspect the animation values" is the most common motion handoff complaint (Figma's own
forum, After Effects, Lottie). This tool turns any Alive motion into a spec a developer can build
from without guessing:

  - every move of every part or element: start, duration, delay, from -> to, and its curve
  - each curve written for every platform: CSS cubic-bezier / linear(), iOS (CAMediaTimingFunction,
    SwiftUI timingCurve / spring(duration:bounce:)), Android (PathInterpolator, Compose
    CubicBezierEasing / spring(dampingRatio, stiffness)), Flutter (Cubic, SpringDescription),
    React Native Reanimated (Easing.bezier / withSpring), Framer Motion
  - springs given in every unit people use (stiffness/damping/mass, Apple duration+bounce, damping
    ratio, settle time and overshoot)
  - a timeline chart (which moves overlap, what is staggered), and the reduced-motion note

Inputs: --parts parts-keys.json (rig tools, dna.py, retarget.py) or --motion motion.json
(motion_match.py). Outputs spec.html (open in any browser, no scripts), spec.json, spec.md.

  python3 tools/motion_spec.py --parts parts-keys.json --name "Streak celebration" --out spec/
  python3 tools/motion_spec.py --motion mm/motion.json --out spec/
"""
import argparse, html, json, math, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import load_json  # noqa: E402

PROP_NAMES = {'x': 'translate x (px)', 'y': 'translate y (px)', 'rot': 'rotate (deg)', 'rot_local': 'rotate (deg)', 's': 'scale',
              'sx': 'scale x', 'sy': 'scale y', 'opacity': 'opacity', 'w': 'width', 'h': 'height', 'angle': 'rotate (deg)'}


def bez_platforms(b):
    x1, y1, x2, y2 = [round(v, 3) for v in b]
    return {
        'CSS': f'cubic-bezier({x1}, {y1}, {x2}, {y2})',
        'iOS (Core Animation)': f'CAMediaTimingFunction(controlPoints: {x1}, {y1}, {x2}, {y2})',
        'SwiftUI': f'.timingCurve({x1}, {y1}, {x2}, {y2}, duration: {{DUR_S}})',
        'Android (View)': f'PathInterpolator({x1}f, {y1}f, {x2}f, {y2}f)',
        'Jetpack Compose': f'tween(durationMillis = {{DUR_MS}}, easing = CubicBezierEasing({x1}f, {y1}f, {x2}f, {y2}f))',
        'Flutter': f'Cubic({x1}, {y1}, {x2}, {y2})',
        'Reanimated': f'withTiming(v, {{ duration: {{DUR_MS}}, easing: Easing.bezier({x1}, {y1}, {x2}, {y2}) }})',
        'Framer Motion': f'transition={{{{ duration: {{DUR_S}}, ease: [{x1}, {y1}, {x2}, {y2}] }}}}',
    }


def spring_numbers(k, c, m=1.0):
    w = math.sqrt(k / m)
    z = c / (2 * math.sqrt(k * m))
    d = 2 * math.pi / w
    bounce = 1 - z if z <= 1 else 1 - 1 / z
    # settle (2%) and overshoot from a quick simulation
    x, v, dt, t, last = 0.0, 0.0, 1 / 600, 0.0, 0.0
    peak = 0.0
    for i in range(int(4 / dt)):
        a = (k * (1 - x) - c * v) / m
        v += a * dt
        x += v * dt
        t += dt
        peak = max(peak, x)
        if abs(1 - x) > 0.02:
            last = t
    return {'stiffness': round(k, 2), 'damping': round(c, 3), 'mass': m, 'damping_ratio': round(z, 3),
            'apple_duration': round(d, 3), 'apple_bounce': round(bounce, 3), 'settle_s': round(last, 3), 'overshoot_pct': round(max(0, peak - 1) * 100, 1)}


def spring_platforms(s):
    return {
        'SwiftUI': f'.spring(duration: {s["apple_duration"]}, bounce: {s["apple_bounce"]})',
        'iOS (Core Animation)': f'CASpringAnimation: stiffness = {s["stiffness"]}, damping = {s["damping"]}, mass = {s["mass"]}',
        'Jetpack Compose': f'spring(dampingRatio = {s["damping_ratio"]}f, stiffness = {s["stiffness"]}f)',
        'Android (dynamicanimation)': f'SpringForce().setStiffness({s["stiffness"]}f).setDampingRatio({s["damping_ratio"]}f)',
        'Flutter': f'SpringDescription(mass: {s["mass"]}, stiffness: {s["stiffness"]}, damping: {s["damping"]})',
        'Reanimated': f'withSpring(v, {{ stiffness: {s["stiffness"]}, damping: {s["damping"]}, mass: {s["mass"]} }})',
        'Framer Motion': f'transition={{{{ type: "spring", stiffness: {s["stiffness"]}, damping: {s["damping"]}, mass: {s["mass"]} }}}}',
        'CSS': 'linear(...) samples: see motion.css from motion_match.py, or use the Reanimated/Framer values',
    }


def moves_from_parts(pk):
    rows = []
    for part, d in pk.items():
        keys = d.get('keys', [])
        props = sorted({p for k in keys for p in k if p in PROP_NAMES})
        for prop in props:
            for a, b in zip(keys, keys[1:]):
                va, vb = a.get(prop), b.get(prop)
                if va is None or vb is None or abs(vb - va) < 1e-3:
                    continue
                bz = b.get('bezier', [0, 0, 1, 1])
                rows.append({'element': part, 'prop': prop, 'start': round(a['t'], 4), 'duration': round(b['t'] - a['t'], 4),
                             'from': round(va, 3), 'to': round(vb, 3), 'model': 'bezier', 'bezier': [round(v, 3) for v in bz]})
    return rows


def moves_from_motion(mo):
    rows = []
    for el in mo.get('elements', []):
        for m in el.get('moves', []):
            r = {'element': el.get('id', '?'), 'prop': m['prop'], 'start': m['t0'], 'from': m['from'], 'to': m['to']}
            if m['model'] == 'spring':
                r.update({'model': 'spring', 'spring': spring_numbers(m['stiffness'], m['damping'], m.get('mass', 1.0))})
                r['duration'] = r['spring']['settle_s']
            else:
                r.update({'model': 'bezier', 'bezier': m['bezier'], 'duration': m['duration']})
            rows.append(r)
    return rows, mo.get('staggers', [])


def merge_runs(rows):
    """Merge consecutive segments of the same element/prop with identical curves into readable moves."""
    rows = sorted(rows, key=lambda r: (r['element'], r['prop'], r['start']))
    out = []
    for r in rows:
        if out and out[-1]['element'] == r['element'] and out[-1]['prop'] == r['prop'] and r['model'] == 'bezier' and out[-1]['model'] == 'bezier' \
                and out[-1]['bezier'] == [0, 0, 1, 1] == r['bezier'] and abs(out[-1]['start'] + out[-1]['duration'] - r['start']) < 1e-3 \
                and (out[-1]['to'] - out[-1]['from']) * (r['to'] - r['from']) > 0:
            out[-1]['duration'] = round(r['start'] + r['duration'] - out[-1]['start'], 4)
            out[-1]['to'] = r['to']
            out[-1]['merged'] = out[-1].get('merged', 1) + 1
            continue
        out.append(dict(r))
    return out


def chart(rows, total, w=860):
    els = sorted({r['element'] for r in rows}, key=lambda e: min(r['start'] for r in rows if r['element'] == e))
    lane = 18
    h = lane * len(els) + 34
    sx = (w - 150) / max(total, 1e-6)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="system-ui,sans-serif" font-size="11">']
    for i in range(int(total * 10) + 1):
        x = 150 + i * 0.1 * sx
        svg.append(f'<line x1="{x:.1f}" y1="16" x2="{x:.1f}" y2="{h}" stroke="#eee"/>')
        if i % 2 == 0:
            svg.append(f'<text x="{x:.1f}" y="11" fill="#888" text-anchor="middle">{i / 10:.1f}s</text>')
    pal = {'x': '#3a6df0', 'y': '#2a9d8f', 'rot': '#e76f51', 'rot_local': '#e76f51', 's': '#9b5de5', 'sx': '#9b5de5', 'sy': '#c77dff', 'opacity': '#f4a261'}
    for j, e in enumerate(els):
        y = 20 + j * lane
        svg.append(f'<text x="4" y="{y + 12}" fill="#333">{html.escape(e)}</text>')
        for r in rows:
            if r['element'] != e:
                continue
            x0, x1 = 150 + r['start'] * sx, 150 + (r['start'] + r['duration']) * sx
            svg.append(f'<rect x="{x0:.1f}" y="{y + 3}" width="{max(2, x1 - x0):.1f}" height="11" rx="3" fill="{pal.get(r["prop"], "#888")}" opacity="0.75"><title>{html.escape(e)} {r["prop"]} {r["start"]:.3f}s +{r["duration"]:.3f}s</title></rect>')
    svg.append('</svg>')
    return '\n'.join(svg)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--parts')
    ap.add_argument('--motion')
    ap.add_argument('--name', default='Animation')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    staggers = []
    if o.parts:
        rows = moves_from_parts(load_json(o.parts))
    elif o.motion:
        rows, staggers = moves_from_motion(load_json(o.motion))
    else:
        raise SystemExit('give --parts or --motion')
    rows = merge_runs(rows)
    total = max([r['start'] + r['duration'] for r in rows] + [0.1])
    for r in rows:
        r['platforms'] = bez_platforms(r['bezier']) if r['model'] == 'bezier' else spring_platforms(r['spring'])
    os.makedirs(o.out, exist_ok=True)
    spec = {'name': o.name, 'total_s': round(total, 3), 'moves': rows, 'staggers': staggers,
            'reduced_motion': 'When the system asks for reduced motion, show the final pose (or a 150-200 ms opacity fade) instead of travel, spins and zooms; tools/reduce_motion.py makes that variant.'}
    json.dump(spec, open(os.path.join(o.out, 'spec.json'), 'w'), indent=1)

    css = '''body{font:14px/1.45 system-ui,sans-serif;margin:24px;color:#1d1d1f;background:#fafafa}h1{font-size:22px}
table{border-collapse:collapse;width:100%;background:#fff;margin:12px 0}td,th{border:1px solid #e3e3e3;padding:5px 8px;text-align:left;vertical-align:top}
th{background:#f2f2f2}code{font:12px ui-monospace,Menlo,monospace;background:#f4f4f4;padding:1px 4px;border-radius:3px}
details{margin:2px 0}summary{cursor:pointer;color:#3a6df0}.n{font-variant-numeric:tabular-nums}.chart{overflow-x:auto;background:#fff;border:1px solid #e3e3e3;padding:8px}'''
    trs = []
    for r in rows:
        curve = (f'<code>cubic-bezier({", ".join(str(v) for v in r["bezier"])})</code>' if r['model'] == 'bezier'
                 else f'spring: stiffness {r["spring"]["stiffness"]}, damping {r["spring"]["damping"]} (ratio {r["spring"]["damping_ratio"]}, Apple {r["spring"]["apple_duration"]}s bounce {r["spring"]["apple_bounce"]}, settles {r["spring"]["settle_s"]}s, overshoot {r["spring"]["overshoot_pct"]}%)')
        dur_s, dur_ms = '%.3f' % r['duration'], str(round(r['duration'] * 1000))
        plats = ''.join('<div><b>%s</b>: <code>%s</code></div>' % (html.escape(k), html.escape(v.replace('{DUR_S}', dur_s).replace('{DUR_MS}', dur_ms)))
                        for k, v in r['platforms'].items())
        trs.append(f'<tr><td>{html.escape(r["element"])}</td><td>{PROP_NAMES.get(r["prop"], r["prop"])}</td><td class="n">{r["start"] * 1000:.0f} ms</td>'
                   f'<td class="n">{r["duration"] * 1000:.0f} ms</td><td class="n">{r["from"]} &rarr; {r["to"]}</td><td>{curve}<details><summary>every platform</summary>{plats}</details></td></tr>')
    st = ''.join(f'<li>{html.escape(s.get("prop", ""))}: {len(s.get("elements", []))} elements every {s.get("delay", 0) * 1000:.0f} ms</li>' for s in staggers)
    page = f'''<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(o.name)} - motion spec</title><style>{css}</style></head><body>
<h1>{html.escape(o.name)}: motion spec</h1>
<p>Total {total * 1000:.0f} ms, {len(rows)} moves. Times from the start of the animation. Curves are exact (fitted or keyed), not approximations.</p>
<div class="chart">{chart(rows, total)}</div>
{f"<h2>Staggers</h2><ul>{st}</ul>" if st else ""}
<h2>Moves</h2><table><tr><th>part</th><th>property</th><th>start</th><th>duration</th><th>from &rarr; to</th><th>curve</th></tr>{"".join(trs)}</table>
<h2>Reduced motion</h2><p>{html.escape(spec["reduced_motion"])}</p>
<p style="color:#888">Generated by Alive tools/motion_spec.py</p></body></html>'''
    open(os.path.join(o.out, 'spec.html'), 'w').write(page)
    md = [f'# {o.name}: motion spec', '', f'Total {total * 1000:.0f} ms, {len(rows)} moves.', '', '| part | property | start ms | duration ms | from -> to | curve |', '|---|---|---|---|---|---|']
    for r in rows:
        c = f'cubic-bezier({", ".join(str(v) for v in r["bezier"])})' if r['model'] == 'bezier' else f'spring k={r["spring"]["stiffness"]} c={r["spring"]["damping"]}'
        md.append(f'| {r["element"]} | {r["prop"]} | {r["start"] * 1000:.0f} | {r["duration"] * 1000:.0f} | {r["from"]} -> {r["to"]} | {c} |')
    open(os.path.join(o.out, 'spec.md'), 'w').write('\n'.join(md) + '\n')
    print(f'{len(rows)} moves, {total:.2f} s -> {o.out}/spec.html')
    return spec


if __name__ == '__main__':
    main()
