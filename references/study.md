# How to study motion: open projects, cartoons, the living world, other art

Great animators steal timing, not drawings. This is the method for learning a motion from any source and turning it into numbers you can use.

## 1. Pick the right source
| Source | Best for | Access |
|--------|----------|--------|
| **The living world** | weight, timing, believable physics, animals, nature | film it yourself (phone slow-mo 120/240 fps), public-domain or CC footage |
| **Open projects** (Blender Studio films and rigs, Rive community files, open-source games, Pepper&Carrot) | exact keys, curves, rig setups | download and open the files; check each licence |
| **Cartoons, anime, games, apps** | stylisation, comedy timing, staging, power-ups | watch and frame-step what the user owns or supplies, or public trailers; take notes and numbers only |
| **Other arts** | rhythm and expression: dance, mime, theatre, puppetry, martial arts, music, origami/paper folding, sports | live or recorded performance; your own recordings |

## 2. Observe like an animator
1. Watch at full speed three times. Write one sentence: what is the motion *about* (the intent)?
2. Frame-step it. Mark the key poses (start, anticipation, extreme, contact, settle) and their frame numbers.
3. Write a **timing chart**: frames between key poses, where spacing is dense (slow) or wide (fast).
4. Note **overlap**: which parts lead, which follow, by how many frames.
5. Note **arcs**: trace a point (head, hand, tail tip) across frames.
6. Note **squash/stretch** amounts and where they happen.
7. Note **holds and pauses** (ma), and what moves during them.
8. Note sound and camera timing if present.

`tools/study_video.py` does the measurable parts: extracts frames from a video you're allowed to use, traces the moving subject's bounding box, finds key poses (velocity extremes and stops), and writes a timing chart and a contact sheet to a study folder.

## 3. Turn it into a reusable note
Write a **study sheet** in `studies/` (one file per study):

```
# Study: <motion> from <source> (<licence or "owner-supplied, notes only">)
intent: what the motion is about
fps / duration:
key poses: frame -> pose
timing chart: intervals in frames, spacing notes
overlap: part -> lag in frames
arcs:
squash/stretch:
holds:
what to steal: 3 bullet rules in our own words with numbers
apply to: where we'll use it (e.g. mascot hop, button press)
```

Store measurements and rules, never the source frames or footage, unless the licence allows it (CC BY open movies, your own recordings).

## 4. Apply and verify
Animate your own character using the stolen *timing* (not the drawing). Capture frames, compare timing charts side by side, and run the analyzer. If it still feels different, the difference is usually overlap or a missing hold.

## 5. Feed it back
Log what the study taught in `learnings/LEARNINGS.md`; when a pattern repeats across studies, promote it into the references (timing tables, beats, domains).

## Living-world quick facts (good starting numbers)
- Gravity: a drop of 1 m takes ~0.45 s; 0.5 m ~0.32 s. At 60 fps, 27 and 19 frames.
- Human walk: ~2 steps per second; run ~3 steps per second.
- Blink: ~100-150 ms; saccade (eye jump): ~30-50 ms.
- Heartbeat at rest ~1 s; calm breathing 3-5 s per breath.
- Bird wingbeat: small birds 10-20 Hz, pigeons ~5-8 Hz, large birds 1-3 Hz.
- Leaves fall in swaying zigzags at ~1-2 m/s; paper flutters and tumbles, never falls straight.
- Water splash crown rises then falls in ~0.2-0.4 s for a small drop.
