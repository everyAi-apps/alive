# Changelog

## 1.4.0 (Dec 2026)
The rest of the 1.3 roadmap: feet that stay planted, a character that chooses its own next move, motion acted out on camera, and live interrupts that never pop.
- tools/ik.py: two-bone IK foot planting. Finds contacts, pins each foot where it touched down, solves the leg with the law of cosines (knee keeps its bend side), blends back after lift-off. Test: a 40 px foot slide goes to 0.0 px, and stays under 2 px after the keys are simplified. Single-bone legs are reported, not faked.
- tools/dna_match.py + engine/matcher.js: motion matching over the DNA library. Every recipe at three intensities on your rig is a database of frames with pose and velocity features; an intent ("celebrate", "feedback/nod_yes", "hop@1.3") picks the clip and the entry frame that best continue the current pose, and the switch is inertialized. Python and JS make the same choices (tested) and agree on the poses within 0.01.
- engine/dna.js: play() while something is playing is now inertialized ({blend: 0.1} halflife, 0 = hard cut). Test: the jump at an interrupt is under a quarter of a hard cut's. ch.pose exposes the live pose.
- tools/pose_video.py: keypoints (MediaPipe on this computer, or any estimator's JSON) to torso, head, arm and leg angles on your rig, root travel scaled to the rig, One Euro smoothing, low-visibility frames hold. Tested against synthetic performers with known angles.
- Fix: full spins in DNA recipes stay whole turns at any intensity (celebrate/streak at 1.3 used to end tilted 108 degrees); dna.py and dna.js agree.
- references/bridges.md: optional local bridges (MediaPipe, RTMPose, AnyTop, ToonCrafter/LayerInbetween, LaMa, Depth Anything) with where each plugs in and licence notes.
- Tests: 32 pass (6 new).

## 1.3.0 (Dec 2026)
Copy animation, then make it work on any character, interactive and shippable. From the owner's ideas, a Gemini review of 1.2, research into what animators and developers complain about, and the 2025-2026 research radar.
- Plug in any character: tools/retarget.py (role mapping, head-unit travel, ground pinning, slide removal with the slide carried forward, head clearance, life for missing tails and ears), tools/secondary.py (follow-through as driven damped pendulums), tools/inertialize.py + engine/inertia.js (inertialized, pose-matched switches between motions).
- Interactive characters: tools/beats.py (beat cuts, take-off/apex/land, seamless idle synthesis, dotLottie 2 state machine, Lottie markers, useBeatGraph.ts, Rive plan), tools/expressions.py (expression atlas from the rig's own eyes, cuts on the beats, added to Lottie), tools/audio_sync.py (onsets, naming, pitch, lock to motion events; our synthesised sounds + Expo/iOS/Android haptics), tools/smear.py + engine/cheats.js (1-2 frame smear multiples).
- Motion DNA: dna/ (17 art-free recipes), tools/dna.py (apply, sheet, spectrum; intensity, mirror, seed variation), engine/dna.js (same maths live, gaze, reduced motion; matches Python within 0.001).
- tools/critic.py: onion-skin sheet, 11 craft checks with frame numbers, craft score, --fix loop, rubric for vision-model review.
- Handoff and shipping: tools/motion_spec.py (spec.html for CSS, iOS, SwiftUI, Android, Compose, Flutter, Reanimated, Framer), tools/lottie_slim.py (refit baked keys: 50 KB -> 18 KB on a test file within 0.4% error; lint for features that fail across players), tools/reduce_motion.py (vestibular/flash/duration audit + gentle variant + platform switch code).
- Drawing and styles: tools/art_qc.py (silhouette, small sizes, value, palette, plastic look, focus), tools/stylize.py (10 styles with their motion rules), references/art/drawing.md, references/styles.md.
- tools/inbetween.py (sprite strips and keyframe pairs; shape matching for flat art, occlusion-aware mixing), tools/animate_photo.py (move, flow, breathe, camera parallax).
- tools/alive_core.py: shared rig sampling, forward kinematics and a PIL renderer; export_lottie/export_code honour sx/sy on parts.
- references: plug-in-any-character, beat-graph, motion-dna, handoff-and-shipping, styles, art/drawing, animate-a-photo, research-2026, pain-points.
- Tests: 26 pass (13 new end-to-end tests with ground truth).

## 1.2.0 (Dec 2026)
- tools/motion_match.py: copy the motion of a whole screen from a video or screen recording. Tracks every moving element, fits each move with a damped spring (stiffness, damping, mass; Apple duration and bounce) or a cubic-bezier, fits the hidden start of fade-ins and fly-ins, finds staggers and summarises particle systems (count, origin, lifetime, speed, spread, gravity).
- The proof: rebuilds the sequence from the fitted curves and compares it with the source frame by frame. match.md gives a match score (motion, timing, picture SSIM), per-element path and timing error, every fitted move, and a deviations list of everything not reproduced; compare.mp4 shows source, rebuild and difference side by side.
- Character-free motion file (motion.json) with three looks: boxes (motion only), source (owned footage), sprites (your art, via retarget). Exports motion.css (springs as linear() samples) and motion.reanimated.ts (withSpring / withTiming).
- A notice on every run (NOTICE.txt and match.md): motion is rebuilt as your own; the source's art belongs to its owners; recordings only, nothing uploaded.
- references/motion-match.md. Ground-truth test: springs k 300/c 20 recovered within 3%, k 400/c 16 within 3%, gravity within 1%, stagger within one frame, match score 95. Tests: 13 pass.


## 1.1.0 public (Nov 2026)
- First public release under MIT. Brand studies kept as measurements in our own words; a private mascot's art is not included (the bird example is the demo).

## 1.1.0
- tools/clean_reference.py: cuts at loop restarts and jump cuts, keeps the longest clean run, crops, paints out UI (found the night-float clip's cuts exactly).
- auto_rig: --sprites (PNG cut-outs for painted art), --carve (split overlapping props), --merge, --pivot, --parent.
- track_parts: --method auto|ecc|lk; features + Lucas-Kanade + RANSAC for 3D renders and moving cameras, used automatically where ECC loses a part.
- tools/export_spine.py: Spine 4.1 skeleton JSON + packed atlas; verified in the official spine-player (bird flap).
- references/pipeline.md: art direction flags, credits to other projects, the night-float field test.
- Tests: 12 pass.

## 1.0.0
- Bring your own character: tools/auto_rig.py (picture -> vector parts with pivots: lobe split at joints, convexity-based merging, jointless ears by opening + chord cut, symmetry completion, appendage chains).
- Per-part motion copy: tools/track_parts.py (ECC alignment per part with velocity guess, rotation search, divergence guards, hold for untrackable parts). Ground-truth test: wings r 0.99, head 0.999, body 0.9999.
- Exporters: tools/export_lottie.py (Lottie, also Rive import), tools/export_code.py (web WAAPI, React Native Reanimated component, Godot 4 scene), tools/render_lottie.mjs (real lottie-web frames), tools/render_video.mjs (MP4 + GIF).
- Effects kit engine/fx.js (burst, ring, shockwave, confetti, flood, wings in paper/feather/flame/blade, sparks, smoke, glow, charge, flash, foxfire, trail; recipes big-transform, level-up, land, like, coin) with tiers and reduced motion.
- Sound and haptics: tools/sfx.py (17 synthesised CC0 sounds; cue sheets -> one track + Expo/iOS/Android haptics, close hits merged).
- Playground (playground/): reference, exact copy, improved with springs and effects, exposure sheet, exports; measures your own video in the browser.
- Tests: tests/test_tools.py (9 tests, all pass). Eval iteration 4 (replicate-brand-effect): with skill 8/8, without 4/8.
- references/pipeline.md: the whole path with measured accuracy.

## 0.9.0
- Three copy modes in references/replicate.md: full copy for owned, licensed or open work; same feel with new art for anyone else's; find a free version first. Disclaimer in README and replicate.md.
- tools/style_profile.py: measures a look (colours, flat vs gradient, outlines, edges, saturation, contrast, hue families).
- tools/originality_check.py: compares a rebuild with the reference at matching moments (palette, hues, edge-map drawing correlation, silhouette); flags recolour-only copies (control: drawing 0.99, too close) and passes original rebuilds (the fox mascot flame wings: original on 9/9 pairs, drawing similarity 0.32).
- Open asset sources table in references/open-source.md.
- New eval case: replicate-brand-effect.

## 0.8.1
- First real-footage replication (a 1000-day streak screen recording -> a paper fox mascot): exact copy height correlation 0.9997, squash 1.000; five lessons on baselines, symmetric rotation, UI occlusion, hidden holds and stage cropping; study sheet studies/streak-1000-day-celebration.md.

## 0.8.0
- Eval iteration 3 (4 cases incl. new vfx-coin-burst and replicate-like-burst): with skill 30/30, without 26/30.
- Engine: per-play variation (`play(name, keys, vary)`).
- analyze_motion.py: --color accepts r,g,b; reports a whole-frame pixel diff next to 'stepped' findings (information only; tested that it must not overrule real Hold stepping).
- Docs: side margins, stretch along motion, capture from the rest pose and pause timers, colour-shift midpoints, per-play variation.
- Assertions: 5 new discriminating checks; the 'how it was produced' assertion now allows describing checks in plain words.

## 0.7.0
- Engine: per-property tracks; built-in hop no longer stalls mid-rise.
- Docs: squash formula wording (volume vs 2D area); Rive Quantize vs key-snap fps; reply rules (no agent wording, platform spring units, reduced motion covers idles).
- analyze_motion.py: --color to track only the character (ignores shadow/dust).
- Eval iteration 2: with skill 25/25, without 22/25; 10 new assertions for iteration 3.

## 0.6.1
- Reference build of the mascot-in-app stack (a paper fox mascot in a React Native app) with confetti physics numbers, cue-synced effects and the glow fix; three new lessons.

## 0.6.0
- Replicate and improve: `references/replicate.md` (what is copied vs never copied, measure -> retarget -> recolour -> match -> improve), `tools/motion_transfer.py` (frame-by-frame motion measurement, pose keys with fitted eases, exports to JSON/CSS/Rive table; colour isolation, retime, exaggerate), `tools/palette_map.py` (role-based recolour that keeps generic white/black/grey; SVG, CSS, HTML, Lottie JSON, raster previews).
- Validated on a known hop: vertical motion recovered within 0.3% of the jump height.

## 0.5.0
- Art consistency: `references/art/style-lock.md` (capture and keep a style), `references/art/vector-craft.md` (rig-ready, physics-ready vectors), `tools/style_check.py` (extract palette lock, flag off-style colours, strokes, effects).
- Applied to the fox mascot v13: artboard margins (no clipping), celebrate re-keyed (deeper crouch, higher jump, wind-up spin, harder landing), fixed a hidden 360-to-0 spin wrap; verified with capture + analyzer.

## 0.4.0
- `references/proven-patterns.md`: app micro-moments and video transitions tested by large audiences (like burst, success check, rings, island morph, container transform, match cut, whip pan, speed ramp, J/L cuts, kinetic captions and more), with how to study and rebuild them.
- `references/troubleshooting.md`: every problem hit while building a mascot into a real app (motion, Rive editor and files, React Native/Expo, pages, process) with cause and fix.
- `references/study.md` and `tools/study_video.py`: method and tool to study motion from the living world, open projects, cartoons and other art, producing timing charts and study sheets in `studies/`.

## 0.3.0
- Self-improvement loop: `learnings/LEARNINGS.md`, `tools/log_lesson.py` (log, list, find repeats), rules in SKILL.md to promote lessons and prove changes with evals.
- Fix: answers no longer tell users to run the skill's internal tools (found by eval iteration 1).
- `references/domains/mascot-in-app.md` (layered mascot stack) and real-time effects tech in VFX.
- Eval iteration 1: with skill 100% (18/18), without 89% (16/18); sharper assertions added.
- Covers every animation field: `references/domains/` with 16 guides (app UI, web, 2D games, 3D games, motion graphics and video, film, VFX, cycles, creatures, typography, data viz, procedural and physics, 3D/Blender, AI video, Lottie/After Effects, AR/VR) and a router table in SKILL.md.

## 0.2.0
- Studio principles: Disney, Pixar, Warner Bros, Studio Ghibli, Spider-Verse, LAIKA, Aardman, game studios, Blender Studio, big app-mascot teams (`references/studios.md`).
- Open-source studios and tools with licences and attribution (`references/open-source.md`).
- New references: acting, motion systems (Apple springs, Material tokens, conversions), game feel, style and frame rate, accessibility.
- New tools: `capture_rive.mjs`, `strip.py`, `springs.py`. Engine: `fromApple`, `fromPhysics`.
- Evals: three test cases for the skill.

## 0.1.0
- First version: five rules, workflow, principles, timing, beats, idle, springs, juice, Rive, critique; `alive.js` engine and demo; `analyze_motion.py`.
