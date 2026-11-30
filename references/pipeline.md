# Bring your own character: from a picture to a finished animation

The whole path, with the tool for each step. Every step was tested end to end on a known animation (numbers below).

| Step | Tool | What you get |
|------|------|--------------|
| 0. Clean the reference (screen recordings loop, start mid-clip and carry icons) | `tools/clean_reference.py clip.mp4 --crop ... --mask ...` | the longest clean run, UI painted out, a report of cuts |
| 1. Rig the character from one picture (PNG, transparent or plain background) | `tools/auto_rig.py char.png --out rig/ [--sprites] [--carve ...] [--pivot ...] [--parent ...] [--merge ...]` | `rig.svg` (one group per part with `data-pivot`), `rig.json` (parts, parents, pivots, vector shapes), `rig-preview.png` to check by eye |
| 2. Copy the motion of a reference | whole body: `tools/motion_transfer.py`; each part: `tools/track_parts.py frames/ --auto-rig [--method auto|ecc|lk]` (ECC for flat art, features + Lucas-Kanade for 3D renders and moving cameras) | pose keys with fitted eases; per part: rotation relative to its parent (what a rig keys) |
| 3. Check what may be copied | `references/replicate.md` (three modes), `tools/originality_check.py` | full copy only for owned/licensed/open work; otherwise same feel, new art |
| 4. Improve | `engine/alive.js` springs, `references/secondary-motion.md`, `engine/fx.js` effects | follow-through, volume-kept squash, breathing, the effect on the strongest frame |
| 5. Sound and haptics | `tools/sfx.py make|cues` | CC0 sounds made here; `haptics.json` (Expo), `.ahap` (iOS), Android waveform; hits within 150 ms merged |
| 6. Export | `tools/export_lottie.py`, `tools/export_code.py --target web|reanimated|godot|all`, `tools/export_spine.py` (skeleton JSON + atlas) | Lottie (also imports into Rive), web page (Web Animations), React Native component, Godot 4 scene |
| 7. Check the export | `tools/render_lottie.mjs`, `tools/render_video.mjs` | frames from the real Lottie player; MP4 and GIF for reviews and store previews |

## Measured accuracy (examples/bird)
- Auto-rig: found body, head, both wings, both legs and their pivots from one picture; vectors redraw the picture with a mean colour error of 5.8/255 (fox mascot test).
- Per-part tracking on a known flap (wings 30 deg at 1.5 Hz, head 12 deg, body bob 40 px): wings correlation 0.99 (mean error 2-4 deg), head 0.999 (0.7 deg), body 0.9999 (0.2 px).
- Lottie export played in lottie-web, and the web export, against the original: silhouette overlap 0.94 mean.
- Godot 4.3 loads the exported scene and plays it (13 tracks; wing at 0.25 s: 19.7 deg vs 21.2 deg truth).
- The React Native export type-checks against a real Expo app (Reanimated 4, react-native-svg).

## Limits and fixes
- Auto-rig is geometric: it works best on flat, cartoon or vector art. For painted art or busy backgrounds, cut the character out first (open-source rembg). Rename parts with `--names`; turn off symmetry completion with `--no-mirror`.
- Parts with no joint of their own (an ear drawn into the head) are found by opening each lobe and cutting along the line between its two concave corners.
- Tiny parts (feet, tips) that cannot be followed in over 30% of frames are held still and reported, instead of jittering.
- Tracking speed: about 1.5 s per frame for 6 parts at 360 px on 2 CPUs; lower `--track-size` for speed.

## Art direction flags (when the geometry can't know)
- `--sprites`: PNG cut-outs per part. Use for painted, textured or photographic art; polygons are for flat art.
- `--carve FROM:NEW:SHAPE:PARAMS[:inside|outside]`: split a prop that overlaps with no joint (umbrella over a head: `head:umbrella:ellipse:cx,cy,rx,ry:outside`).
- `--merge A,B`: join segments you want rigid. `--pivot NAME:x,y` and `--parent NAME:PARENT`: put joints where the story needs them (the umbrella turns in the hand, not at the head).

## Ideas taken from other projects (credited)
- Spine export and per-part sprites: from the Spine-rigging agent skill by Genielabs (spine-animation-ai, PolyForm Noncommercial; no code copied).
- Optional AI segmentation for painted art: img2rig (Apache-2.0) uses Segment Anything for part masks; Alive keeps geometry as the default and accepts hand carves; an AI-mask hook is on the roadmap.
- Pose-driven humanoids: Meta's Animated Drawings (MIT, archived 2025) retargets motion capture onto drawings; Alive copies motion from any clip and any body shape instead.
- Motion design guidance: LottieFiles motion-design-skill (MIT); Alive's references cover the same principles with measured numbers and tools.

## Real-world test: night float (30 Nov 2026)
A screen-recorded 3D cartoon clip (9.5 s loop, UI icons, mid-clip start) and a paper-cut character from one picture:
- clean_reference found the cuts (frames 6, 8, 292) and kept frames 8-291 automatically.
- ECC lost the 3D subject (232/284 frames); features + LK + RANSAC tracked a 9.5 s float (about 4% of height), a 2.4 s sway and 0 to -4 deg tilt.
- auto_rig split the character in one pass except the umbrella over the head (fixed with one --carve); sprites kept the paper texture.
- The improved take added springs (bag pendulum, trailing legs, umbrella sway, head lag), a seamless loop and a new paper-cut night; private test only (the art belongs to its owner).
