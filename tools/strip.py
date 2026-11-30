#!/usr/bin/env python3
"""strip.py - make a before/after frame strip to judge motion at a glance.

  python3 tools/strip.py out.png frames/before frames/after --count 12 --height 160 --labels before,after

Each folder becomes one row of evenly picked frames. Needs Pillow.
MIT License. Part of the "alive" animation skill.
"""
import argparse, os
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('folders', nargs='+')
    ap.add_argument('--count', type=int, default=12)
    ap.add_argument('--height', type=int, default=160)
    ap.add_argument('--labels', default='')
    a = ap.parse_args()
    labels = a.labels.split(',') if a.labels else [os.path.basename(f.rstrip('/')) for f in a.folders]
    rows = []
    for folder in a.folders:
        fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
        pick = [fs[round(i * (len(fs) - 1) / max(1, a.count - 1))] for i in range(min(a.count, len(fs)))]
        ims = [Image.open(os.path.join(folder, f)).convert('RGB') for f in pick]
        w = round(ims[0].width * a.height / ims[0].height)
        row = Image.new('RGB', (w * len(ims), a.height))
        for i, im in enumerate(ims):
            row.paste(im.resize((w, a.height)), (i * w, 0))
        rows.append(row)
    pad = 90
    W = max(r.width for r in rows) + pad
    out = Image.new('RGB', (W, a.height * len(rows)), (20, 22, 30))
    d = ImageDraw.Draw(out)
    for i, r in enumerate(rows):
        out.paste(r, (pad, i * a.height))
        d.text((8, i * a.height + a.height // 2 - 6), labels[i] if i < len(labels) else '', fill=(230, 230, 230))
    out.save(a.out)
    print('wrote', a.out, out.size)


if __name__ == '__main__':
    main()
