# What animators and developers complain about (Dec 2026), and the Alive answer

| Complaint (where) | Alive answer |
|---|---|
| Retargeted motion slides and floats on a different body; engines make you set up foot planting per leg (Unreal IK Retargeter docs, Unity issue tracker, forums) | retarget.py: automatic ground pinning, slide removal, head-unit travel |
| Developers can't inspect animation values; motion handoff is guesswork (Figma forum, A List Apart, Inspector Spacetime) | motion_spec.py: every move with curves for every platform |
| Lottie files grow with duration and baked keys; 1+ MB files, heavy players (Hacker News, LottieFiles, Rive blog) | lottie_slim.py slim (measured 64% smaller, same motion) |
| Effects, expressions, blend modes silently don't export or render differently per platform (vendor guides, HN) | lottie_slim.py lint + render_lottie.mjs checks |
| Interactivity is rebuilt in code; state machines live outside the asset (Callstack, Rive) | beats.py: dotLottie state machine + hook + Rive plan |
| AI animation drifts: hair, props, proportions change between shots; no rig, no curves, only video (2026 reviews) | Alive works on rigs and curves; style_check/originality_check; retarget instead of re-generation |
| AI output looks glossy and plastic (effects_collins) | art_qc plastic check + style library |
| Mascots freeze or pop between states | beats.py idle synthesis, inertialize.py |
| Repeated reactions look identical | dna.py intensity + seed variation |
| Reduced motion is ignored or kills all feedback (web.dev, Apple HIG, WCAG 2.3.3) | reduce_motion.py audit + gentle variant |
| Inbetweening is the most tedious 2D job (Celwork 2026, Awesome-2D-Animation) | inbetween.py |
| Secondary motion is keyed by hand on every part | secondary.py |
