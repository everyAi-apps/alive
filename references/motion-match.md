# Motion match: copy a whole animation, then prove the copy matches

`tools/motion_match.py` takes a video or screen recording of an animation you like (an app screen, a
website, a game menu, a motion graphic), measures every moving element and effect frame by frame, fits
each move with the curve that made it, and rebuilds the sequence from those curves. Then it checks its
own work: the rebuild is compared with the source frame by frame, and you get a match score, a
side-by-side video and a list of everything it could not reproduce.

It is the whole-screen sibling of the other copy tools:

| Tool | Copies | Use it for |
|------|--------|-----------|
| `motion_transfer.py` | one subject's body motion (position, squash, rotation) | a character hop, a logo bounce |
| `track_parts.py` | each part of one character (head, wings, tail) | a character move onto your rig |
| `motion_match.py` | every element on screen, with springs, staggers and particles | UI transitions, list entrances, button pops, celebrations, effect bursts |

## What it measures
- **Every moving element:** found as what differs from the emptiest frame of the clip (first, last or median, picked automatically), split into connected shapes and tracked frame to frame with a velocity guess. Per frame: centre, width, height, colour, opacity (as contrast against the background) and, with `--rotation`, angle of elongated shapes.
- **Every move, fitted:** each run of change is fitted twice, as a damped spring (stiffness, damping, mass 1; also given as Apple duration and bounce) and as a cubic-bezier with duration, and the better one is kept. A spring wins when it fits clearly better or when the move overshoots. Moves that start before the element is visible (fade-ins, fly-ins) get their real start time and start value fitted too.
- **Staggers:** the longest run of elements starting the same kind of move at an even interval ("cards rise every 80 ms").
- **Particles:** many small short-lived elements are summarised as a system: count, origin, spawn window, lifetime, speed, direction spread and gravity.

Ground truth (the synthetic test in `tests/test_tools.py`): springs drawn at stiffness 300, damping 20 come back as 292-303 and 19.9-20.2; a stiffness 400, damping 16 pop comes back as 404 and 16.5; gravity 400 px/s2 as 397; an 80 ms stagger as 83 ms (one frame at 60 fps); match score 95 with a picture similarity of 98.

## The proof
`match.md` holds:
- **Match score (0-100):** motion (mean path error against how far each element travels), timing (the shift that best lines up rebuild and source) and, when the rebuild uses comparable pixels, picture similarity (SSIM). The rebuild is drawn from the **fitted curves**, not the raw tracks, so the score tests the motion file itself.
- **Per-element table:** path error (mean and max), timing offset, travel.
- **Every fitted move** in plain numbers, every stagger and the particle system.
- **Deviations:** everything that is not reproduced, always listed. Path errors over the limit, timing shifts over two frames, curves that are not a single spring or bezier (split them or key by hand), and what the tool does not rebuild at all (colour changes inside an element, gradients, blur, glow, shadows). It never changes something quietly.

`compare.mp4` shows source, rebuild and a difference panel side by side (white = identical).

## Three looks, three uses
| `--look` | Draws each element with | Use |
|----------|------------------------|-----|
| `boxes` (default) | a box in the element's measured colour | prove the motion alone; safe for any source |
| `source` | the element cut from the source (`sprites/`) | footage you own or may copy (Mode 1 in `replicate.md`) |
| `sprites` | **your** art: `--sprites e1=card.png,e2=star.png` | the motion on your own design, the normal way to ship |

`retarget` renders your art with the motion file (`retarget.mp4`) and writes the CSS and Reanimated exports for it.

## Exports
- `motion.json`: the character-free motion file. Elements with rest values and fitted moves, staggers, particles, source info, notice. Play it on anything.
- `motion.css`: one `@keyframes` per move; springs become `linear(...)` samples, beziers stay `cubic-bezier(...)`; delays included.
- `motion.reanimated.ts`: `withSpring({ stiffness, damping, mass })` and `withTiming({ duration, easing: Easing.bezier(...) })` per move, with delays and staggers.
- For a character rather than UI, continue with `track_parts.py` and the exporters (Lottie, Rive import, Spine, Godot, web).

## Rights and the notice
Every run writes `NOTICE.txt` and puts the notice at the end of `match.md`. In short: timing, paths, springs, easing, staggers and effect structure are measured and rebuilt as your own animation; the source and any characters, artwork, logos, sounds and brand designs in it belong to their owners. `sprites/` and `--look source` contain the source's pixels: only for study, or for footage you own or are licensed to copy. Ship the motion on your own art. A notice does not make copying legal: for commercial work that closely follows a recognisable sequence, ask a lawyer. The tool works from recordings only: it does not extract files from apps and does not get around any protection. Nothing is uploaded; it runs on your machine.

## Workflow
1. Record the screen at 60 fps if you can; trim to the moment (`--start/--end`). Crop away status bars and captions with `--roi x,y,w,h`.
2. `python3 tools/motion_match.py extract clip.mp4 --fps 60 --out mm/`
3. Read `match.md`. Score under 85 or a deviation you care about: adjust (`--thresh` for faint elements, `--min-area` for noise, `--max-jump` for fast moves, `--bg` if the background was guessed wrong), or split the clip so overlapping elements are measured apart.
4. Swap in your art: `python3 tools/motion_match.py retarget mm/motion.json --sprites e1=mine.png --out mm/mine/`
5. Then improve it as `replicate.md` step 6 describes (overlap, your material, tier, juice, variation).

## Limits (and the plan)
- Elements that touch or overlap merge into one shape for those frames; split the clip or crop with `--roi`. Next: mask tracking that keeps overlapping elements apart.
- Colour, gradient, blur and glow animation are reported, not rebuilt. Next: per-element colour and blur curves.
- 3D rotation and perspective are measured only as width and height changes.
- Character body motion onto any rig (pose estimation, proportion-aware retargeting, missing-part fallbacks, face to visemes): planned as the next part of this tool; until then use `track_parts.py`.
