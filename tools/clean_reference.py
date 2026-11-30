#!/usr/bin/env python3
"""Clean a reference clip before measuring it: cut at loop restarts and jump cuts, keep the longest clean run,
crop to the picture, and paint out UI that sits on the subject (play/pause icons, captions, buttons).

Screen recordings of feeds (Pinterest, TikTok, Reels, Shorts) usually start mid-clip, loop, and carry icons;
measuring through those gives fake jumps and fake squash. Run this first, then motion_transfer / track_parts.

  python3 tools/clean_reference.py clip.mp4 --fps 30 --crop 0,150,1206,1500 --mask 520,500,140,160 --out clean/
  python3 tools/clean_reference.py frames/ --out clean/ [--min-run 1.0] [--cut-factor 5]

Outputs: clean/f_00001.png ... (the longest run between cuts), clean/report.json (cuts, kept range, masks)
"""
import argparse, glob, json, os, subprocess, sys, tempfile
import numpy as np
import cv2


def frames_from(inp, fps):
    if os.path.isdir(inp):
        return sorted(glob.glob(os.path.join(inp, '*.png')) + glob.glob(os.path.join(inp, '*.jpg')))
    tmp = tempfile.mkdtemp()
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', inp, '-vf', f'fps={fps}', os.path.join(tmp, 'r_%05d.png')], check=True)
    return sorted(glob.glob(os.path.join(tmp, '*.png')))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('input')
    a.add_argument('--fps', type=float, default=30)
    a.add_argument('--crop', help='x,y,w,h of the picture inside the screen recording')
    a.add_argument('--mask', action='append', default=[], help='x,y,w,h of UI to paint out (after crop); repeatable')
    a.add_argument('--cut-factor', type=float, default=5.0, help='a frame change this many times the median is a cut or loop restart')
    a.add_argument('--min-run', type=float, default=1.0, help='shortest clean run to consider (seconds)')
    a.add_argument('--out', default='clean')
    o = a.parse_args()
    fs = frames_from(o.input, o.fps)
    if len(fs) < 3:
        sys.exit('not enough frames')
    crop = [int(v) for v in o.crop.split(',')] if o.crop else None
    masks = [[int(v) for v in m.split(',')] for m in o.mask]

    def load(p):
        im = cv2.imread(p)
        if crop:
            x, y, w, h = crop
            im = im[y:y + h, x:x + w]
        return im
    small = [cv2.resize(cv2.cvtColor(load(f), cv2.COLOR_BGR2GRAY), (96, 96)).astype(np.float32) for f in fs]
    diff = np.array([np.abs(small[i] - small[i - 1]).mean() for i in range(1, len(small))])
    med = float(np.median(diff)) or 1e-3
    cuts = [i + 1 for i, d in enumerate(diff) if d > o.cut_factor * med and d > 4]
    # also treat a near-copy of the first clean frame far later as a loop restart point (smooth loops)
    bounds = [0] + cuts + [len(fs)]
    runs = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1) if (bounds[i + 1] - bounds[i]) / o.fps >= o.min_run]
    if not runs:
        sys.exit('no clean run long enough; lower --min-run or --cut-factor')
    s0, s1 = max(runs, key=lambda r: r[1] - r[0])
    os.makedirs(o.out, exist_ok=True)
    for k, i in enumerate(range(s0, s1)):
        im = load(fs[i])
        if masks:
            mm = np.zeros(im.shape[:2], np.uint8)
            for x, y, w, h in masks:
                mm[y:y + h, x:x + w] = 255
            im = cv2.inpaint(im, mm, 7, cv2.INPAINT_TELEA)
        cv2.imwrite(os.path.join(o.out, f'f_{k + 1:05d}.png'), im)
    rep = {'frames_in': len(fs), 'fps': o.fps, 'cuts_at_frames': cuts, 'kept': [s0, s1], 'kept_seconds': round((s1 - s0) / o.fps, 3),
           'median_change': round(med, 3), 'masks': masks, 'crop': crop}
    json.dump(rep, open(os.path.join(o.out, 'report.json'), 'w'), indent=1)
    print(f"{len(fs)} frames, cuts at {cuts}; kept frames {s0}-{s1 - 1} ({rep['kept_seconds']} s) -> {o.out}/")


if __name__ == '__main__':
    main()
