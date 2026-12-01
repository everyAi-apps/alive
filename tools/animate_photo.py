#!/usr/bin/env python3
"""Animate a still picture: make the train in the photo move, the water flow, the people breathe,
and the camera drift through it - locally, nothing uploaded.

One clear action plus one camera move (the rule from effects_collins' reel) is what makes a moving
still look intentional instead of melted. Actions:

  move     cut an object out (--mask image, or --box x,y,w,h and GrabCut finds its outline), fill the
           hole behind it (OpenCV inpainting), and move it along a path with a bob and motion blur
           (--to dx,dy, --arc, --bob). A train, a car, a plane, a walking person, a cat.
  flow     a seamless cinemagraph loop in a region: water, waterfalls, smoke, clouds, flags
           (--region mask or --rect, --flow dx,dy px/s). Two phase-shifted copies crossfade, so the
           loop never jumps.
  breathe  a subtle idle for people or animals: rise and fall from the base of the region with soft
           edges (--region/--rect, --amount).
  still    no action (only the camera).
Camera (any action): --camera pan|dolly|orbit|none with --cam-amount. Uses a depth map: --depth
image (from any depth model you run yourself, e.g. Depth Anything V2), or a built-in estimate
(lower in the frame = nearer, sharper = nearer, the moving object nearest).

  python3 tools/animate_photo.py photo.jpg --action move --box 120,300,420,180 --to 380,0 --bob 2 --out train/ --video train.mp4
  python3 tools/animate_photo.py lake.jpg --action flow --rect 0,420,1024,340 --flow 0,-18 --camera dolly --out lake/ --video lake.mp4
Outputs PNG frames (+ MP4/GIF), mask.png and depth.png so you can check what was cut and how deep.
Use photos you own or may use; keep people's likeness consent in mind.
"""
import argparse, math, os, subprocess, sys

import numpy as np
import cv2
from PIL import Image


def parse(s, n):
    v = [float(x) for x in s.split(',')]
    assert len(v) == n, s
    return v


def object_mask(img, o):
    h, w = img.shape[:2]
    if o.mask:
        m = np.asarray(Image.open(o.mask).convert('L').resize((w, h))) > 127
        return m
    if o.box:
        x, y, bw, bh = map(int, parse(o.box, 4))
        m = np.zeros((h, w), np.uint8)
        bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(cv2.cvtColor(img, cv2.COLOR_RGB2BGR), m, (x, y, bw, bh), bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
        mm = (m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)
        mm = cv2.morphologyEx(mm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
        n, lab, st, _ = cv2.connectedComponentsWithStats(mm.astype(np.uint8))
        if n > 1:
            mm = lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        return mm
    raise SystemExit('move needs --mask or --box')


def region_mask(img, o):
    h, w = img.shape[:2]
    if o.region:
        return np.asarray(Image.open(o.region).convert('L').resize((w, h))) > 127
    if o.rect:
        x, y, rw, rh = map(int, parse(o.rect, 4))
        m = np.zeros((h, w), bool)
        m[y:y + rh, x:x + rw] = True
        return m
    raise SystemExit('this action needs --region or --rect')


def estimate_depth(img, near_mask=None):
    """0 = far, 1 = near. Lower in frame and sharper = nearer; the moving object is nearest."""
    h, w = img.shape[:2]
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(float)
    sharp = cv2.GaussianBlur(np.abs(cv2.Laplacian(g, cv2.CV_64F)), (0, 0), max(3, w / 60))
    sharp = sharp / (sharp.max() + 1e-9)
    d = 0.75 * yy ** 1.3 + 0.25 * sharp
    d = cv2.GaussianBlur(d, (0, 0), max(4, w / 50))
    if near_mask is not None:
        d = np.maximum(d, cv2.GaussianBlur(near_mask.astype(float), (0, 0), 3) * 0.95)
    return (d - d.min()) / (np.ptp(d) + 1e-9)


def motion_blur(rgba, dx, dy):
    L = int(min(40, math.hypot(dx, dy)))
    if L < 2:
        return rgba
    k = np.zeros((L * 2 + 1, L * 2 + 1), np.float32)
    ang = math.atan2(dy, dx)
    for t in np.linspace(-L / 2, L / 2, L * 3):
        k[int(round(L + t * math.sin(ang))), int(round(L + t * math.cos(ang)))] = 1
    k /= k.sum()
    pre = rgba.astype(np.float32)
    a = pre[..., 3:4] / 255
    pre[..., :3] *= a
    out = cv2.filter2D(pre, -1, k)
    a2 = out[..., 3:4] / 255
    out[..., :3] = np.where(a2 > 1e-3, out[..., :3] / np.maximum(a2, 1e-3), 0)
    return np.clip(out, 0, 255).astype(np.uint8)


def camera_warp(frame, depth, t, mode, amt):
    if mode == 'none' or amt == 0:
        return frame
    h, w = frame.shape[:2]
    xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    s = math.sin(2 * math.pi * t)
    if mode == 'pan':
        dx = depth * amt * s
        mapx, mapy = xx - dx.astype(np.float32), yy
    elif mode == 'orbit':
        dx = depth * amt * s
        dy = depth * amt * 0.35 * math.cos(2 * math.pi * t)
        mapx, mapy = xx - dx.astype(np.float32), yy - dy.astype(np.float32)
    else:  # dolly: near things grow faster than far ones
        z = 1 + (amt / 100.0) * (0.5 - 0.5 * math.cos(2 * math.pi * t)) * (0.3 + depth)
        cx, cy = w / 2, h / 2
        mapx = (cx + (xx - cx) / z).astype(np.float32)
        mapy = (cy + (yy - cy) / z).astype(np.float32)
    return cv2.remap(frame, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('image')
    ap.add_argument('--action', choices=['move', 'flow', 'breathe', 'still'], default='move')
    ap.add_argument('--mask')
    ap.add_argument('--box')
    ap.add_argument('--region')
    ap.add_argument('--rect')
    ap.add_argument('--to', default='200,0', help='move: total travel dx,dy in px')
    ap.add_argument('--arc', type=float, default=0, help='move: height of an arc in px (a jump or a flight)')
    ap.add_argument('--bob', type=float, default=0, help='move: bob amplitude in px (wheels on rails ~1-2, a walk ~4-8)')
    ap.add_argument('--bob-hz', type=float, default=3)
    ap.add_argument('--ease', choices=['linear', 'inout'], default='linear')
    ap.add_argument('--flow', default='0,-15', help='flow: px per second')
    ap.add_argument('--amount', type=float, default=0.012, help='breathe: rise as a share of the region height')
    ap.add_argument('--camera', choices=['none', 'pan', 'dolly', 'orbit'], default='none')
    ap.add_argument('--cam-amount', type=float, default=8, help='px of parallax (pan/orbit) or % zoom (dolly)')
    ap.add_argument('--depth', help='your own depth map image (white = near)')
    ap.add_argument('--seconds', type=float, default=4)
    ap.add_argument('--fps', type=float, default=24)
    ap.add_argument('--max-width', type=int, default=1280)
    ap.add_argument('--video')
    ap.add_argument('--gif')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    im = Image.open(o.image).convert('RGB')
    if im.width > o.max_width:
        im = im.resize((o.max_width, int(im.height * o.max_width / im.width)), Image.LANCZOS)
    img = np.asarray(im).copy()
    h, w = img.shape[:2]
    os.makedirs(o.out, exist_ok=True)
    n = int(round(o.seconds * o.fps))
    obj = None
    if o.action == 'move':
        obj = object_mask(img, o)
        Image.fromarray((obj * 255).astype(np.uint8)).save(os.path.join(o.out, 'mask.png'))
        hole = cv2.dilate(obj.astype(np.uint8), np.ones((9, 9), np.uint8))
        plate = cv2.inpaint(img, hole, max(5, int(w / 120)), cv2.INPAINT_TELEA)
        Image.fromarray(plate).save(os.path.join(o.out, 'clean-plate.png'))
        soft = cv2.GaussianBlur(obj.astype(np.float32), (0, 0), 1.2)
        cut = np.dstack([img, (soft * 255).astype(np.uint8)])
        ys, xs = np.nonzero(obj)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        cut = cut[y0:y1, x0:x1]
        dxt, dyt = parse(o.to, 2)
    elif o.action in ('flow', 'breathe'):
        reg = region_mask(img, o)
        Image.fromarray((reg * 255).astype(np.uint8)).save(os.path.join(o.out, 'mask.png'))
        feather = cv2.GaussianBlur(reg.astype(np.float32), (0, 0), max(2, w / 200))[..., None]
    if o.depth:
        depth = np.asarray(Image.open(o.depth).convert('L').resize((w, h))).astype(float) / 255
    else:
        depth = estimate_depth(img, obj)
    Image.fromarray((depth * 255).astype(np.uint8)).save(os.path.join(o.out, 'depth.png'))
    xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    prev = None
    for i in range(n):
        t = i / n
        if o.action == 'move':
            u = t if o.ease == 'linear' else 0.5 - 0.5 * math.cos(math.pi * t)
            ox = x0 + dxt * u
            oy = y0 + dyt * u - o.arc * math.sin(math.pi * u) + o.bob * math.sin(2 * math.pi * o.bob_hz * i / o.fps)
            frame = plate.copy()
            vx = (dxt / n) if prev is None else ox - prev[0]
            vy = 0 if prev is None else oy - prev[1]
            prev = (ox, oy)
            sprite = motion_blur(cut, vx * 1.5, vy * 1.5)
            base = Image.fromarray(frame).convert('RGBA')
            sp = Image.fromarray(sprite)
            base.paste(sp, (int(round(ox)), int(round(oy))), sp)  # paste handles parts off the edge
            frame = np.asarray(base.convert('RGB'))
        elif o.action == 'flow':
            fx, fy = parse(o.flow, 2)
            period = o.seconds
            a = []
            for ph in (t, (t + 0.5) % 1):
                sx, sy = fx * period * ph, fy * period * ph
                a.append(cv2.remap(img, xx - sx, yy - sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))
            wgt = 1 - abs(2 * t - 1)  # copy A fades out as it reaches the end of its travel
            moving = (a[0] * (1 - wgt) + a[1] * wgt)
            frame = np.clip(img * (1 - feather) + moving * feather, 0, 255).astype(np.uint8)
        elif o.action == 'breathe':
            ys = np.nonzero(reg.any(1))[0]
            base_y = ys.max()
            s = 1 + o.amount * math.sin(2 * math.pi * t * max(1, round(o.seconds / 3.5)))
            mapy = (base_y + (yy - base_y) / s).astype(np.float32)
            moved = cv2.remap(img, xx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            frame = np.clip(img * (1 - feather) + moved * feather, 0, 255).astype(np.uint8)
        else:
            frame = img
        frame = camera_warp(frame, depth.astype(np.float32), t, o.camera, o.cam_amount)
        Image.fromarray(frame).save(os.path.join(o.out, f'f_{i:04d}.png'))
    if o.video:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(o.fps), '-i', os.path.join(o.out, 'f_%04d.png'),
                        '-pix_fmt', 'yuv420p', '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-crf', '18', o.video], check=True)
    if o.gif:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(o.fps), '-i', os.path.join(o.out, 'f_%04d.png'),
                        '-vf', 'scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse', o.gif], check=True)
    print(f'{n} frames ({o.action}{", camera " + o.camera if o.camera != "none" else ""}) -> {o.out}')


if __name__ == '__main__':
    main()
