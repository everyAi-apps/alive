# Changelog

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
