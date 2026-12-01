#!/usr/bin/env python3
"""Act it out: film yourself (or any clip you may use), and your rig does the same moves.

A pose estimator finds body keypoints in every frame (shoulders, elbows, wrists, hips, knees,
ankles, nose); this tool turns them into angles for YOUR rig's parts - torso lean, head tilt,
upper and lower arm, upper and lower leg - plus root travel scaled to the rig, smooths the jitter
with a One Euro filter (Casiez et al. 2012, the standard for live tracking), and writes eased keys
every Alive exporter reads. Retarget, plant the feet (ik.py), add follow-through (secondary.py).

Keypoints can come from:
  --video clip.mp4     MediaPipe Pose, on this computer (pip install mediapipe); nothing is uploaded
  --keypoints kp.json  any estimator (RTMPose, OpenPose, Apple Vision, ML Kit): a list of frames,
                       each {name: [x, y] or [x, y, visibility]} with the names below

  python3 tools/pose_video.py --rig rig.json --video me.mp4 --out acted/
  python3 tools/pose_video.py --rig rig.json --keypoints kp.json --fps 30 --mirror --out acted/
Names: nose, left_/right_ + shoulder, elbow, wrist, hip, knee, ankle. By default the performer
faces the camera and the rig copies what you SEE (their right arm moves the arm on screen left);
--mirror swaps sides. Parts are matched by name: body (root), head, arm/armL-2, leg/legL-2.
Low-visibility keypoints (< 0.5) hold the last good angle instead of snapping.
"""
import argparse, math, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from alive_core import DEFAULT, depth_order, head_units, load_json, part_points, parts_by_name, save_json, write_keys  # noqa: E402
from retarget import role, side_of  # noqa: E402

MP = {0: 'nose', 11: 'left_shoulder', 12: 'right_shoulder', 13: 'left_elbow', 14: 'right_elbow', 15: 'left_wrist',
      16: 'right_wrist', 23: 'left_hip', 24: 'right_hip', 25: 'left_knee', 26: 'right_knee', 27: 'left_ankle', 28: 'right_ankle'}


def tip_of(part):
    P = part_points(part)
    if not len(P):
        return np.array(part['pivot'], float) + [0, 20]
    d = np.linalg.norm(P - np.array(part['pivot']), axis=1)
    return P[int(np.argmax(d))]


def axis_end(rig, part):
    """Where the bone points at rest: its child joint in the same chain, else the middle of its box."""
    base = role(part['name'])[0]
    kid = [q for q in rig['parts'] if q.get('parent') == part['name'] and role(q['name'])[0] == base]
    if kid:
        return np.array(kid[0]['pivot'], float)
    b = part['bbox']
    c = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], float)
    return c if np.linalg.norm(c - part['pivot']) > 1 else tip_of(part)


def mid(kp, a, b):
    if a in kp and b in kp:
        return (np.array(kp[a][:2], float) + np.array(kp[b][:2], float)) / 2
    return None


def seen(kp, *names, vis=0.5):
    return all(n in kp and (len(kp[n]) < 3 or kp[n][2] >= vis) for n in names)


def segment(rig, part, kp, mirror=False):
    """(start, end) keypoint names whose direction this part should follow, or None."""
    base, _, idx = role(part['name'])
    side = side_of(part, rig)
    person = {'L': 'right', 'R': 'left'}.get(side, 'left')
    if mirror:
        person = 'left' if person == 'right' else 'right'
    has2 = any(q.get('parent') == part['name'] and role(q['name'])[0] == base for q in rig['parts'])
    if base in ('arm', 'hand', 'paw', 'wing'):
        j = ['shoulder', 'elbow', 'wrist']
    elif base in ('leg', 'foot', 'thigh', 'shin'):
        j = ['hip', 'knee', 'ankle']
    else:
        return None
    if idx == 1 and not has2:
        a, b = j[0], j[2]
    elif idx == 1:
        a, b = j[0], j[1]
    else:
        a, b = j[1], j[2]
    return person + '_' + a, person + '_' + b


def angles(rig, kp, ref, mirror=False, last=None):
    """One frame of keypoints -> pose (part -> props). ref = frame-0 values for root travel."""
    by = parts_by_name(rig)
    pose = {n: dict(DEFAULT) for n in by}
    world_rot = {}
    up = -math.pi / 2
    hip, sh = mid(kp, 'left_hip', 'right_hip'), mid(kp, 'left_shoulder', 'right_shoulder')
    for n in depth_order(rig):
        p = by[n]
        base = role(n)[0]
        par = p.get('parent')
        prot = world_rot.get(par, 0.0)
        want = None
        if not par:
            if hip is not None and sh is not None and seen(kp, 'left_hip', 'right_hip', 'left_shoulder', 'right_shoulder'):
                want = math.atan2(*(sh - hip)[::-1]) - up
                pose[n]['x'] = float((hip[0] - ref['hip'][0]) * ref['scale'])
                pose[n]['y'] = float((hip[1] - ref['hip'][1]) * ref['scale'])
        elif base == 'head':
            if sh is not None and seen(kp, 'nose', 'left_shoulder', 'right_shoulder'):
                want = math.atan2(*(np.array(kp['nose'][:2], float) - sh)[::-1]) - up
        else:
            seg = segment(rig, p, kp, mirror)
            if seg and seen(kp, *seg):
                d = np.array(kp[seg[1]][:2], float) - np.array(kp[seg[0]][:2], float)
                rest = axis_end(rig, p) - np.array(p['pivot'], float)
                want = math.atan2(d[1], d[0]) - math.atan2(rest[1], rest[0])
        if want is None:
            w = (last or {}).get(n, {}).get('_w', prot)
            if last and n in last:
                pose[n]['x'], pose[n]['y'] = last[n]['x'], last[n]['y']
        else:
            w = want
        rot = math.degrees((w - prot + math.pi) % (2 * math.pi) - math.pi)
        pose[n]['rot'] = rot
        pose[n]['_w'] = w
        world_rot[n] = w
    return pose


class OneEuro:
    """One Euro filter (Casiez, Roussel, Vogel, CHI 2012): smooth when slow, responsive when fast."""

    def __init__(self, fps, mincut=1.0, beta=0.02, dcut=1.0):
        self.fps, self.mc, self.beta, self.dc = fps, mincut, beta, dcut
        self.x = self.dx = None

    def _a(self, cut):
        tau = 1 / (2 * math.pi * cut)
        return 1 / (1 + tau * self.fps)

    def __call__(self, x):
        if self.x is None:
            self.x, self.dx = x, 0.0
            return x
        dx = (x - self.x) * self.fps
        self.dx += self._a(self.dc) * (dx - self.dx)
        cut = self.mc + self.beta * abs(self.dx)
        self.x += self._a(cut) * (x - self.x)
        return self.x


def from_keypoints(rig, frames_kp, fps=30, mirror=False, smooth=True):
    k0 = next((k for k in frames_kp if seen(k, 'left_hip', 'right_hip', 'left_shoulder', 'right_shoulder')), None)
    if k0 is None:
        raise SystemExit('no frame shows both shoulders and hips; nothing to follow')
    by = parts_by_name(rig)
    hip0, sh0 = mid(k0, 'left_hip', 'right_hip'), mid(k0, 'left_shoulder', 'right_shoulder')
    root = next(p for p in rig['parts'] if not p.get('parent'))
    head = by.get('head')
    rig_torso = np.linalg.norm(np.array(head['pivot']) - np.array(root['pivot'])) if head else head_units(rig) * 1.5
    ref = {'hip': hip0, 'scale': float(rig_torso / max(1e-6, np.linalg.norm(sh0 - hip0)))}
    out, last = [], None
    for kp in frames_kp:
        last = angles(rig, kp, ref, mirror, last)
        out.append(last)
    if smooth:
        for n in by:
            for k in ('x', 'y', 'rot'):
                f = OneEuro(fps, mincut=1.5 if k == 'rot' else 1.0, beta=0.01 if k == 'rot' else 0.05)
                vals = np.unwrap(np.radians([fr[n][k] for fr in out])) if k == 'rot' else [fr[n][k] for fr in out]
                for fr, v in zip(out, vals):
                    fr[n][k] = math.degrees(f(v)) if k == 'rot' else f(v)
    for fr in out:
        for n in fr:
            fr[n].pop('_w', None)
    return out


def keypoints_from_video(path, every=1):
    try:
        import cv2
        import mediapipe as mp
    except ImportError:
        raise SystemExit('MediaPipe is not installed. Run: pip install mediapipe  (it runs on this computer, nothing is uploaded)\n'
                         'Or pass --keypoints from any other pose estimator.')
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    frames = []
    with mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1) as pose:
        i = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            if i % every == 0:
                h, w = img.shape[:2]
                r = pose.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                kp = {}
                if r.pose_landmarks:
                    for idx, name in MP.items():
                        lm = r.pose_landmarks.landmark[idx]
                        kp[name] = [lm.x * w, lm.y * h, lm.visibility]
                frames.append(kp)
            i += 1
    return frames, fps / every


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rig', required=True)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument('--video')
    src.add_argument('--keypoints')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--every', type=int, default=1, help='use every Nth video frame')
    ap.add_argument('--mirror', action='store_true')
    ap.add_argument('--no-smooth', action='store_true')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    rig = load_json(o.rig)
    if o.video:
        kps, fps = keypoints_from_video(o.video, o.every)
    else:
        kps, fps = load_json(o.keypoints), o.fps
    frames = from_keypoints(rig, kps, fps, o.mirror, not o.no_smooth)
    os.makedirs(o.out, exist_ok=True)
    save_json(os.path.join(o.out, 'parts-keys.json'), write_keys(rig, frames, fps, tol=0.003))
    msg = '%d frames at %.0f fps -> %s (next: ik.py plant, secondary.py, critic.py)' % (len(frames), fps, os.path.join(o.out, 'parts-keys.json'))
    print(msg)
    return frames


if __name__ == '__main__':
    main()
