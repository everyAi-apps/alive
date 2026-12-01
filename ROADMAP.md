# Roadmap and ideas

## Next (after 1.3)
- Two-bone IK with contact for legs with knees; pose estimation from live video feeding retarget.py (copy a dance onto any mascot).
- A small motion-matching controller for app mascots over the DNA library (pick the next segment by app state and current pose).
- Optional local bridges: AnyTop (non-human text-to-motion), ToonCrafter/LayerInbetween (hard inbetweens), LaMa (clean plates), Depth Anything V2 (depth).
- Inertialization inside dna.js character.play() so live interrupts never pop.

## Done in 1.3 (was Next)
- Motion match, part 2: character body motion onto any rig (local pose estimation, proportion-aware retargeting, missing parts like tails and ears follow with drag, face to visemes); match score on pose and timing.
- Motion match: keep touching or overlapping elements apart (mask tracking); rebuild colour, blur and glow curves; Lottie export of UI sequences.
- draw/: drawing fundamentals, style recipes as code, render-and-look loop, art_qc (including a generic-AI-look detector).
- Style library: each style's look AND motion as four dials (shape, colour, line, texture) plus a motion recipe; style filters in code; montage builder.
- Animate a still picture: cut out, inpaint, move along a path; depth parallax; cinemagraph loops; subtle life for people. All local.
- A GIF/MP4 of `engine/demo.html` (stiff vs alive) for the README.
- An original example Rive file (our own character) showing layers, blinks, idle variants and a tier-2 power-up, MIT/CC BY.
- Port `engine/alive.js` to Reanimated (React Native) and to a Godot/Unity script.
- `tools/analyze_motion.py`: per-part tracking (colour masks per part) to measure follow-through lag directly; arc detection; JSON output for CI.
- Run the `evals/` cases with and without the skill and publish the benchmark.

## Ideas
- A "critic" mode: an agent looks at a frame strip and scores it against `critique.md` with evidence.
- A library of beat sheets for common app moments (streaks, level up, first win, error, empty state, loading, onboarding hello).
- Lip-sync helper: text or audio to viseme timings for Rive number inputs.
- Personality presets: timing and spring tables for calm, eager, shy, proud, sleepy characters.
- Sound kit guidance: which sounds and haptics pair with which beats, with rising pitch ladders.
- A Lottie analyzer: read a Lottie JSON and flag hold keyframes, uniform easing and missing overlap.
- A Rive file linter using the open runtime: list animations with Hold keys or zero-duration transitions.

## Ideas added 0.5
- `references/sound.md`: sound design for animation (whoosh, pop, rising pitch ladders, layering, timing to contact frames, haptic pairing).
- Reference-board builder: collect owner-supplied clips/screens into a study folder with auto timing charts.
- Rive file linter via the open runtime: Hold keys, zero-length transitions, rotation wraps, keys outside the artboard.
- Style-drift checker for PNG sequences (compare colour histograms and silhouette proportions across frames).
- Personality presets and a "mascot brain" template (idle choice, reactions, mood, cooldowns) for React Native.
- Weekly self-review: re-run evals, list open lessons, promote repeats.
