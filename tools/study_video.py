#!/usr/bin/env python3
"""study_video.py - study a motion from a video you are allowed to use.

  python3 tools/study_video.py clip.mp4 --start 1.2 --end 3.0 --fps 30 --out studies/hop-reference
  python3 tools/study_video.py frames_dir/ --fps 60 --out studies/x         # already-extracted frames

Extracts frames (ffmpeg), traces the moving subject (difference from the first frame, or from --bg),
finds key poses (where speed is lowest/highest), and writes:
  study.md      timing chart + key poses in frames and seconds, ready to fill into a study sheet
  sheet.jpg     contact sheet of the key poses (for your own review; don't commit footage you can't share)
  trace.json    per-frame bounding box (usable with analyze_motion.py)
Runs offline. Needs ffmpeg for video input and Pillow.
MIT License. Part of the "alive" animation skill.
"""
import argparse, json, os, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw


def extract(video, start, end, fps, tmp):
    cmd = ['ffmpeg', '-loglevel', 'error', '-y']
    if start is not None:
        cmd += ['-ss', str(start)]
    if end is not None:
        cmd += ['-to', str(end)] if start is None else ['-t', str(end - start)]
    cmd += ['-i', video, '-vf', f'fps={fps},scale=480:-2', os.path.join(tmp, 'f_%04d.png')]
    subprocess.run(cmd, check=True)
    return tmp


def trace_frames(folder, bg_mode):
    fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
    ims = [Image.open(os.path.join(folder, f)).convert('L') for f in fs]
    ref = ims[0] if bg_mode == 'first' else Image.new('L', ims[0].size, int(bg_mode))
    out = []
    for i, im in enumerate(ims):
        d = ImageChops.difference(im, ref).point(lambda v: 255 if v > 28 else 0)
        box = d.getbbox()
        if bg_mode == 'first' and i == 0:
            box = None
        out.append({'i': i, 'file': fs[i], 'box': box})
    # first frame: reuse the second frame's box shape if subject didn't move yet
    return out, ims


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input')
    ap.add_argument('--start', type=float); ap.add_argument('--end', type=float)
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--bg', default='first', help="'first' (difference from first frame) or a grey level 0-255")
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    folder = a.input if os.path.isdir(a.input) else extract(a.input, a.start, a.end, a.fps, tempfile.mkdtemp())
    tr, ims = trace_frames(folder, a.bg)
    pts = []
    for t in tr:
        if t['box']:
            x0, y0, x1, y1 = t['box']
            pts.append({'i': t['i'], 't': round(t['i'] / a.fps, 4), 'cx': (x0 + x1) / 2, 'cy': (y0 + y1) / 2, 'w': x1 - x0, 'h': y1 - y0, 'top': y0, 'bottom': y1})
    if len(pts) < 4:
        sys.exit('subject not found; try --bg <grey level> or a tighter --start/--end')
    sp = [0.0] + [((pts[k]['cx'] - pts[k - 1]['cx']) ** 2 + (pts[k]['cy'] - pts[k - 1]['cy']) ** 2) ** .5 for k in range(1, len(pts))]
    keys = [0]
    for k in range(1, len(pts) - 1):
        if (sp[k] <= sp[k - 1] and sp[k] <= sp[k + 1]) or (sp[k] >= sp[k - 1] and sp[k] >= sp[k + 1] and sp[k] > max(sp) * .5):
            stop = sp[k] < max(sp) * .1
            prev_stop = sp[keys[-1]] < max(sp) * .1 if keys[-1] else False
            if k - keys[-1] >= 2 and not (stop and prev_stop):
                keys.append(k)
    if keys[-1] != len(pts) - 1 and not (sp[-1] < max(sp) * .1 and sp[keys[-1]] < max(sp) * .1):
        keys.append(len(pts) - 1)
    json.dump(pts, open(os.path.join(a.out, 'trace.json'), 'w'), indent=1)
    lines = [f'# Study (auto): {os.path.basename(a.input)}', '', f'fps: {a.fps}  frames: {len(pts)}  duration: {len(pts) / a.fps:.2f}s', '',
             '| key | frame | time (s) | speed (px/frame) | box w x h | note |', '|---|---|---|---|---|---|']
    for n, k in enumerate(keys):
        p = pts[k]
        note = 'stop/hold' if sp[k] < max(sp) * .1 else ('fastest' if sp[k] == max(sp) else '')
        lines.append(f"| {n} | {p['i']} | {p['t']} | {sp[k]:.1f} | {p['w']}x{p['h']} | {note} |")
    lines += ['', 'intervals between key poses (frames): ' + ', '.join(str(pts[keys[i + 1]]['i'] - pts[keys[i]]['i']) for i in range(len(keys) - 1)),
              f"squash/stretch range (h/w vs first): {min(p['h'] / max(p['w'], 1) for p in pts) / (pts[0]['h'] / max(pts[0]['w'], 1)):.2f} - {max(p['h'] / max(p['w'], 1) for p in pts) / (pts[0]['h'] / max(pts[0]['w'], 1)):.2f}",
              '', 'Fill in by eye: intent, overlap (which parts lag, by how many frames), arcs, holds, what to steal (in our own words), apply to.']
    open(os.path.join(a.out, 'study.md'), 'w').write('\n'.join(lines) + '\n')
    th = 160
    sel = [ims[pts[k]['i']] for k in keys]
    w = round(sel[0].width * th / sel[0].height)
    sheet = Image.new('RGB', (w * len(sel), th + 16), (20, 20, 24))
    dr = ImageDraw.Draw(sheet)
    for n, im in enumerate(sel):
        sheet.paste(im.convert('RGB').resize((w, th)), (n * w, 16))
        dr.text((n * w + 4, 2), f"f{pts[keys[n]]['i']}", fill=(230, 230, 230))
    sheet.save(os.path.join(a.out, 'sheet.jpg'), quality=85)
    print('wrote', a.out, '| key poses at frames', [pts[k]['i'] for k in keys])


if __name__ == '__main__':
    main()
