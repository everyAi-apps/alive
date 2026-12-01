---
name: alive-animation
description: Use for any animation or motion work - characters, mascots, app UI and micro-interactions, website motion and scroll effects, game animation (2D, 3D, procedural), motion graphics and video, film shorts, VFX, kinetic type, animated charts, AI-generated video, AR/VR - or whenever motion looks stiff, choppy, mechanical or lifeless. Gives studio principles, numbers, tools and measurable checks.
license: MIT
metadata:
  version: 1.4.0
  author: Everycraft (MIT)
---

# Alive: character animation that feels alive

An AI can move things. This skill is about moving them the way a good animator would: with weight, intent, timing and a thought behind every move. Read it before animating any character or celebration, and run the checklist before showing anything. The references hold the details and numbers; open only the ones the task needs.

## The five rules that fix most "stiff" animation

1. **No accidental stepping.** Hold/step keys, and players or settings that sample at a low rate (Rive's Quantize, After Effects posterize, sprite fps) make motion a slideshow; a low key-snap grid alone doesn't, because runtimes interpolate between keys at the display rate. Use eased keys at 60 fps. Stepped motion is a style only when chosen on purpose and applied consistently (`references/style-and-frame-rate.md`).
2. **Pose to pose, few keys.** Key the story poses (anticipation, action, extreme, contact, settle) and let curves do the in-betweens. Dense baked keys get Linear; sparse pose keys get ease-in-out or custom curves. Easing every dense key makes the speed drop to zero at each key, which stutters.
3. **Nothing moves alone.** The body leads; head, ears, arms, tail, hair and cloth follow 3-8 frames later (offset keys or springs) and overshoot when it stops. Parts that start and stop together look like one rigid sticker.
4. **Squash and stretch with volume kept.** Squash before a jump, stretch in the air, squash on contact, settle with a small overshoot. Keep the body's volume: sx = 1/sqrt(sy) (a round body squashing in 3D); strict 2D area would be sx = 1/sy, which reads extreme, so most cartoon squash sits between the two. Pivot at the contact point.
5. **Never fully still, and give it a thought.** Breathing, blinks and idle variants run all the time. Before each action the character notices, thinks (a short pause, *ma*), decides, acts, reacts (`references/acting.md`).

## Pick your domain

Read the core rules above, then open the guide for the job:

| Job | Open |
|-----|------|
| App UI, micro-interactions, gestures | `references/domains/app-ui.md` |
| A mascot inside an app, built to feel amazing | `references/domains/mascot-in-app.md` |
| Websites: hero, scroll, hover, page transitions | `references/domains/web.md` |
| 2D games: sprites, pixel art, skeletal 2D, jump feel | `references/domains/games-2d.md` |
| 3D games: blend spaces, IK, root motion, motion matching | `references/domains/games-3d.md` |
| Motion graphics, explainers, social video, logo reveals | `references/domains/motion-graphics-video.md` |
| Film and shorts: pipeline, staging, camera | `references/domains/film-and-shorts.md` |
| Effects: fire, smoke, water, magic, impacts, particles | `references/domains/vfx-and-effects.md` |
| Walk, run, jump, fly, swim cycles | `references/domains/cycles-and-locomotion.md` |
| Animals, creatures, vehicles, objects | `references/domains/creatures.md` |
| Kinetic typography | `references/domains/typography.md` |
| Animated charts and data | `references/domains/data-viz.md` |
| Procedural and physics animation (springs, IK, ropes, flocking) | `references/domains/procedural-and-physics.md` |
| 3D in Blender/Maya | `references/domains/3d-and-blender.md` |
| AI text/image-to-video | `references/domains/ai-video.md` |
| Lottie and After Effects | `references/domains/lottie-and-after-effects.md` |
| AR and VR | `references/domains/ar-vr.md` |
| Rive | `references/rive.md` |
| Rewards, power-ups, transformations | `references/beats.md` |
| Drawing new art that matches an existing style; style locks | `references/art/style-lock.md` |
| Turning art into rig-ready vectors with physics-ready parts | `references/art/vector-craft.md` |
| Copy an animation or effect frame by frame onto your own character and colours, then improve it (three modes: full copy for owned/licensed work, same feel with new art for anyone else's, free version first) | `references/replicate.md` |
| Copy a whole screen's motion (every element, springs, staggers, particles) from a video, rebuild it from fitted curves and get a match score, side-by-side video and deviations list | `references/motion-match.md`, `tools/motion_match.py` |
| Bring your own character: picture to rig, per-part motion copy, export anywhere | `references/pipeline.md` |
| Put a motion on ANY body: head-unit travel, feet pinned to the floor, no sliding, limbs bent around the face, missing tails/ears given life; automatic follow-through; pop-free switches between motions | `references/plug-in-any-character.md`, `tools/retarget.py`, `tools/secondary.py`, `tools/inertialize.py` |
| Turn a clip into an interactive character: beats, synthesised idle loop, dotLottie state machine, hook, Rive plan; expression cuts on the beats; sound + haptics locked to frames from the clip's audio; smear frames | `references/beat-graph.md`, `tools/beats.py`, `tools/expressions.py`, `tools/audio_sync.py`, `tools/smear.py` |
| Ready-made motion recipes any rig can wear, with an intensity dial (nod -> full celebration) and live playback with gaze | `references/motion-dna.md`, `dna/`, `tools/dna.py`, `engine/dna.js` |
| Review like a director: onion-skin sheet, 11 craft checks with frames, auto-fix loop, rubric for a vision model | `tools/critic.py`, `references/critique.md` |
| Hand off and ship: platform-ready motion spec, Lottie slimming + lint, reduced-motion audit and variant | `references/handoff-and-shipping.md`, `tools/motion_spec.py`, `tools/lottie_slim.py`, `tools/reduce_motion.py` |
| Draw well and check it (silhouette, 40 px, value, palette, plastic look); one animation in 10 styles with each style's motion rule | `references/art/drawing.md`, `tools/art_qc.py`, `references/styles.md`, `tools/stylize.py` |
| Inbetween drawn frames (4-frame strip -> 8 or 12) | `tools/inbetween.py` |
| Feet that stay planted (two-bone IK on legs with knees) | `tools/ik.py` |
| A character that picks its own next move: motion matching over the DNA library, by intent and intensity, with pop-free switches (Python and live JS) | `tools/dna_match.py`, `engine/matcher.js` |
| Act a motion out on camera and put it on your rig | `tools/pose_video.py`, `references/bridges.md` |
| Optional big local models (pose, text-to-motion, hard inbetweens, inpainting, depth) | `references/bridges.md` |
| Animate a still photo: move an object, loop water/smoke, breathe, camera parallax | `references/animate-a-photo.md`, `tools/animate_photo.py` |
| What's new in research and what people complain about | `references/research-2026.md`, `references/pain-points.md` |
| Ready-made effects (burst, ring, confetti, flood, wings, sparks, smoke, foxfire, charge) and sound/haptics | `engine/fx.js`, `tools/sfx.py`, `references/pipeline.md` |
| Proven effects and transitions from popular apps and videos | `references/proven-patterns.md` |
| Something is wrong (stiff, clipping, Rive/Expo/emulator issues) | `references/troubleshooting.md` |
| Learning a motion from real life, cartoons, open projects or other art | `references/study.md` |

## Workflow (any tool)

0. **Lock the style first** if new art is involved: extract the original's palette, shapes, line, proportions and light into a style lock and check every new drawing against it (`references/art/style-lock.md`, `tools/style_check.py`). **Study first when it matters.** For any new kind of motion, study a real reference (the living world, an open project, a cartoon the user supplies, dance or other art) and turn it into a timing chart (`references/study.md`, `tools/study_video.py`). Check `references/troubleshooting.md` and `learnings/` for known pitfalls.
1. **Beats first.** Write a beat sheet (`references/beats.md`, `examples/`): each beat = pose + duration + ease + follow-through + light + sound/haptic. One focal thing per beat; alternate fast and slow; a pause before the biggest hit.
2. **Numbers from tables,** not guesses: durations, sizes and tiers in `references/timing.md`; springs and platform tokens in `references/motion-systems.md` (convert with `tools/springs.py`).
3. **Block** the key poses (stepped preview is fine here, and only here), check silhouettes and timing, then switch to curves.
4. **Overlap:** offset or spring every appendage (`references/secondary-motion.md`; `engine/alive.js` for code).
5. **Life and acting:** breathing, event-driven blinks, idle variants with considered randomness (`references/idle-and-life.md`), thought beats (`references/acting.md`).
6. **Juice last,** scaled to rarity (`references/juice.md`), within the flash and reduced-motion rules (`references/accessibility.md`).
7. **Sound and haptics** on the 1-3 frames that matter (`tools/sfx.py cues`), never on idles.
8. **Measure:** capture frames (`tools/capture_rive.mjs` for Rive, any headless browser for web), run `tools/analyze_motion.py`, make a before/after with `tools/strip.py`. Don't eyeball.
9. **Critique** with `references/critique.md`; fix the worst finding first, then measure again.

## Learn from the masters

`references/studios.md` condenses what Disney, Pixar, Warner Bros, Studio Ghibli, Sony's Spider-Verse team, LAIKA, Aardman, game studios, Blender Studio and big app-mascot teams teach, each with a "do" line. `references/open-source.md` lists open films, rigs and tools (Blender Studio open movies, Pepper&Carrot, OpenToonz, Godot, Rive runtimes, Lottie, Motion) you can open, study and, within their licences, reuse. When stuck, open a real open-source rig or shot file and read its keys.

## Power-ups, transformations and rewards

Shape: **hush -> trigger -> charge -> the change (short, hidden in light, a spin or a silhouette flicker) -> reveal hold -> payoff -> settle home.** Tier by rarity; repeats get shorter and skippable. Patterns from cartoons, anime and games in `references/beats.md`.

## Tools by medium

- **Rive:** `references/rive.md` (interpolation per track, re-keying by clicks, layers, transitions, data binding, headroom, runtime testing).
- **Code (web, React Native, games):** `engine/alive.js` (bezier easing, pose-to-pose moves, volume-keeping squash, second-order springs with `fromApple`/`fromPhysics`, breathing, blinks, idle scheduler). Port to Reanimated, Unity or Godot as needed.
- **Interactive/game characters:** `references/game-feel.md` (responsiveness over anticipation for player input, readability, cancel windows).
- **Lottie/After Effects/Blender:** the same rules; graph editor for spacing, offset layers for overlap.

## Get better every time you use it

This skill improves itself through use. It is part of the job, not optional:

1. **Before starting,** skim `learnings/LEARNINGS.md` for lessons that match the task (search by domain or tool).
2. **While working,** note anything that failed, surprised you or needed a fix, with the measured numbers (before/after analyzer findings, frame strips, user feedback).
3. **After finishing,** append each lesson with `python3 tools/log_lesson.py --domain <domain> --tool <tool> --problem "..." --fix "..." --evidence "..."` (or edit the file by hand in the same format). Only real, measured or user-confirmed lessons; no guesses.
4. **Promote:** when a lesson appears twice, or once with strong evidence, fold it into the right reference (numbers, rule or checklist item), mark the lesson `promoted: <file>`, and add a test case or assertion in `evals/` that would have caught it.
5. **Prove it:** after changing the skill, re-run the evals with and without the skill (or against the previous version) and keep the change only if results hold or improve. Note the result in `CHANGELOG.md`.
6. **Feedback from people beats your own judgment:** when the user says it feels stiff, too much, childish, slow, log it verbatim as evidence.

## Talking to the user

The tools in this skill (analyzer, capture, springs, strip, engine) are for you. Run them yourself and report what you found in plain words ("I measured the hop frame by frame: no frozen frames, no clipping"). Don't tell the user to run them or name internal files unless they are working inside this repo, and don't mention agents, skills or how the work was produced. Give numbers in the user's platform units (springs as stiffness/damping for Reanimated or Motion, duration/bounce for SwiftUI, alongside f/z only if useful). Every reduced-motion path covers idle loops too.

## Never

- Copy another studio's characters, artwork, frames or text, or only recolour them. Copy their motion and timing, measure their style traits, and draw your own (`references/replicate.md`, `tools/originality_check.py`). Full copies only of work the user owns or has a licence for. Check each open asset's licence and keep attribution.
- Animate everything at once, or move effects around a still character.
- Ship flashing above three per second, or without a reduced-motion path.
- Show work before the checklist and the analyzer pass.

## Files

- `references/domains/`: one guide per field (table above)
- `references/`: principles, timing, beats, acting, idle-and-life, secondary-motion, juice, motion-systems, game-feel, style-and-frame-rate, accessibility, rive, studios, open-source, critique, sources
- `engine/alive.js`, `engine/demo.html`: motion engine and stiff-vs-alive demo
- `engine/fx.js`, `engine/fx-demo.html`: effects kit (pure functions of time, palette-aware, tiered, reduced-motion safe)
- `playground/`: one-page playground (reference, exact copy, improved, effects, exports); `python3 playground/build.py`
- `tests/`: `python3 -m pytest tests -q`
- `tools/`: clean_reference.py, auto_rig.py, track_parts.py, export_spine.py, motion_transfer.py, export_lottie.py, export_code.py, render_lottie.mjs, render_video.mjs, sfx.py, analyze_motion.py, capture_rive.mjs, strip.py, springs.py, study_video.py, style_check.py, palette_map.py, style_profile.py, originality_check.py, log_lesson.py
- `studies/`: study sheets (timing charts from references), one per motion studied
- `learnings/LEARNINGS.md`: the lesson log that makes the skill improve with use; `tools/log_lesson.py` appends to it
- `evals/`: test cases for this skill (runnable with `claude plugin eval`)
