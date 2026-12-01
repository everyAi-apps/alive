# Alive

> **Status: open source (MIT).** Built and battle-tested on Everycraft's own apps.

**An AI skill for animation and motion that feels alive.** Give it to Claude, Hermes or any coding agent and it will animate like a good animator: characters and mascots, app UI, websites, 2D and 3D games, motion graphics, film shorts, effects, typography, charts, AI video and AR/VR, with anticipation, squash and stretch, follow-through, acting, and rewards that build, change and land.

It came from one problem: an agent-built mascot looked stiff and mechanical next to the best-known app mascots. The fix was craft, not art: eased keys instead of stepped ones, poses instead of dense keys, parts that lag the body, a character that never fully freezes, and celebrations built as beats.

## What's inside

| Path | What |
|------|------|
| `SKILL.md` | The skill: five rules that fix most stiff animation, the workflow, and an index |
| `references/domains/` | One guide per field: app UI, web, 2D games, 3D games, motion graphics and video, film, VFX, cycles, creatures, typography, data viz, procedural and physics, 3D/Blender, AI video, Lottie, AR/VR |
| `references/` | Principles with numbers; timing and size tables; power-up and transformation patterns; acting; idles; springs; juice; platform motion systems; game feel; style and frame rate; accessibility; Rive workflow; lessons from the big studios; open-source films and tools; critique checklist; sources |
| `engine/alive.js` | Tiny dependency-free motion engine: bezier easing, pose-to-pose moves, volume-keeping squash/stretch, second-order springs, breathing, blinks, idle scheduler |
| `engine/demo.html` | Same character side by side: stiff vs alive |
| `tools/` | `analyze_motion.py` flags stepped motion, dead holds, missing anticipation, missing squash and clipping; `capture_rive.mjs` renders a Rive trigger to frames; `strip.py` makes before/after strips; `springs.py` converts Apple, physics and f/z springs; `motion_transfer.py` copies motion frame by frame; `palette_map.py` recolours by role; `style_profile.py` measures a look; `originality_check.py` checks a rebuild isn't a copy of the artwork; `motion_match.py` copies a whole screen's motion with springs, staggers and particles and proves the match |
| `tools/` (1.3) | `retarget.py` puts a motion on any body (head-unit travel, feet pinned, no sliding, limbs around the face, life for missing tails/ears); `secondary.py` follow-through; `inertialize.py` pop-free switches; `beats.py` beat graph + idle + dotLottie state machine; `expressions.py` expression cuts; `audio_sync.py` sound/haptics from the clip's audio; `smear.py` smear frames; `dna.py` motion recipes with an intensity dial; `critic.py` director-style review with auto-fix; `motion_spec.py` developer handoff; `lottie_slim.py` smaller Lottie + lint; `reduce_motion.py` accessibility; `art_qc.py` drawing checks; `stylize.py` 10 styles; `inbetween.py` inbetweening; `animate_photo.py` moving stills; (1.4) `ik.py` planted feet, `dna_match.py` + `engine/matcher.js` motion matching, `pose_video.py` act it out on camera |
| `dna/` | 17 art-free motion recipes (hop, streak celebration, gasp, nudge, wave, point, peek, yawn, dizzy, entrances...) |
| `engine/dna.js`, `engine/inertia.js`, `engine/cheats.js` | Live recipes with intensity and gaze, inertialized transitions, velocity-triggered smears |
| `examples/bird/` | A character rigged from one picture, its flap copied part by part, exported to Lottie, web, React Native and Godot |
| `playground/` | One page to try it: a motion (sample or your video) on your character, exact and improved, with effects and exports |
| `engine/fx.js` | Effects kit: bursts, rings, confetti, floods, wings, sparks, smoke, foxfire; tiers by rarity; reduced motion |
| `tests/` | `python3 -m pytest tests -q` |
| `evals/` | Test cases for the skill (`claude plugin eval`) |
| `ROADMAP.md`, `CONTRIBUTING.md`, `CHANGELOG.md` | Plans, rules for contributors, history |

## Use it

- **Copy a whole animation and prove it:** `python3 tools/motion_match.py extract clip.mp4 --fps 60 --out mm/` measures every moving element (springs, beziers, staggers, particles), rebuilds it from the fitted curves and writes a match score, a side-by-side video and every deviation. Then put the motion on your own art with `retarget`. See `references/motion-match.md`.
- **Plug in any character (1.3):** `tools/retarget.py --src-rig bird/rig.json --motion hop.parts-keys.json --rig fox/rig.json --out fox/`, then `tools/beats.py` for an interactive state machine, `tools/critic.py --fix` for a director's review, `tools/lottie_slim.py slim` before shipping. Or skip copying: `tools/dna.py apply celebrate/streak --rig fox/rig.json --intensity 0.6`. See `references/plug-in-any-character.md`, `references/beat-graph.md`, `references/motion-dna.md`.
- **Let it choose (1.4):** `tools/dna_match.py run --rig fox/rig.json --script "0:hop,0.6:celebrate@1.3" --out mm/` (or `engine/matcher.js` live); `tools/ik.py plant` for feet that stick; `tools/pose_video.py --video me.mp4` to act a move out yourself. See `references/bridges.md`.
- **Bring your own character:** `python3 tools/auto_rig.py me.png --out rig/`, then `tools/track_parts.py` or `tools/motion_transfer.py` on a reference, then `tools/export_lottie.py` / `tools/export_code.py`. See `references/pipeline.md`.

- **As an agent skill:** copy the folder into your agent's skills directory (for Claude: a folder with `SKILL.md` at the top). The agent reads `SKILL.md` and opens references as needed.
- **The engine:** open `engine/demo.html`, or `const Alive = require('./engine/alive.js')` and call `Alive.Character({ apply: state => { /* set your transforms */ } }).start()`.
- **The analyzer:** `python3 tools/analyze_motion.py frames/ --dt 0.0167` or `python3 tools/analyze_motion.py trace.json --key y` (needs Pillow for frames).

## Principles

Study structure and timing from anything; never copy another studio's characters, poses or footage.

## Copying other people's animation

Alive can copy any animation's motion frame by frame and rebuild it on your own character. How much it copies depends on who owns the original:
- **Yours, licensed, or open-licensed:** everything (art, colours, effects), with your character swapped in.
- **Anyone else's:** the motion, timing and effect structure, with the art redrawn in your style. `tools/originality_check.py` checks the result is not a recolour of their artwork.
- **Always first:** it looks for a free, open-licensed version of the same effect and offers it.

**Disclaimer.** Characters, artwork, logos and brand designs belong to their owners. Alive measures motion and style traits; it is not a licence to copy anyone's work. You are responsible for what you publish. For commercial work that closely follows a recognisable sequence, ask a lawyer.

## License

MIT. See `LICENSE`.
