# Replicate and improve any animation or effect

Goal: see an animation or effect you love (an app, a video, a game, a cartoon, real life), get the **same motion, timing, feel and style** on **your own character, art and colours**, and then make it better. The output must never be a copy of someone else's artwork.

## What gets copied and what doesn't
| Copied (measured, then rebuilt) | Never copied |
|---------------------------------|--------------|
| Timing, spacing, key poses, easing curves | The other studio's character, drawings, logo, frames or footage |
| Squash/stretch amounts, arcs, overlap lags, holds | Their exact brand colours (mapped to yours; generic white/black/grey kept) |
| Effect structure: burst shape, particle counts and lifetimes, flash timing, ring speed | Distinctive signature artwork (a recognisable logo animation, a mascot's look) |
| Camera moves and transition structure | Music, sound files, text |

Motion and timing are measured and re-applied to art you own, which makes the result yours. Copying frames and only recolouring them is still a copy, so don't do that (see the three copy modes below). If a sequence is famous and distinctive (an iconic logo sting, a signature character move), change it more: retime it, combine it with other references, or redesign the beats. For commercial work that closely follows a recognisable sequence, check with a lawyer.

## Three copy modes: pick one before measuring
Ask (or work out) who owns the reference. The mode decides how much is copied.

| Mode | When | What is copied | What is rebuilt |
|------|------|----------------|-----------------|
| **1. Full copy** | The user owns it (their own animation), has a licence for it, or it is open-licensed (CC0, CC BY, MIT rigs, licensed Lottie/Rive files) and the licence allows changes | Everything: motion, timing, art, style, colours, effects; swap in the user's character | Only the character (and attribution if the licence asks) |
| **2. Same feel, new art** (default for anything else: brand animations, apps, films, games) | Someone else owns it | Motion, timing, beats, effect structure (counts, sizes, lifetimes, flood/flash timing), the *kind* of effect (fire wings, ring, burst), and measured style traits | The art: drawn new in the user's style lock and palette, with a different shape language for signature elements |
| **3. Free version first** | Before 1 or 2, always | - | Search for an open equivalent and offer it (below) |

**Never** recolour someone else's frames or redraw their signature designs (a mascot's look, a brand's feathered wings, a logo sting) with only the character swapped. Recolouring alone keeps their drawing; `tools/originality_check.py` catches it (edge-map correlation ~0.99).

### Mode 2 in practice: measure the style, then draw your own
1. `tools/style_profile.py <frames> --roi ...` measures the look: number of main colours, flat fills vs gradients, outlines or not, hard vs soft edges, saturation, contrast, warm share, hue families. These are traits, not artwork: reuse the traits ("flat vector, no outlines, 6-8 colours, saturated warm burst").
2. Write the effect recipe from frames (`tools/study_video.py` plus frame-stepping): when each layer starts, how many frames it takes, how big it gets, how long it holds. Example (1000-day streak): body colour charge in 4 frames; scene dims 7 frames; full-screen flood in 2 frames; wings burst from behind the body with a radial sunburst; ~1.5 s hold.
3. Redraw each element in your material and palette with a new shape language: paper-fold flame petals with facets and a crease instead of feathered flames; foxfire spirit flames instead of a sun disc; a lantern-lit sky instead of a flat brand colour. Keep the recipe's timing and scale. For wings: anchor at the back (shoulder blades, not the neck), fan from slightly below horizontal to about 65 degrees up, stagger each feather or petal by 2 frames with overshoot, make petals wide (width about a fifth of length), and keep them lighter than the flood (darken the flood toward its edges) so they read.
4. Run `tools/originality_check.py --ref <their frames> --ours <your frames>` at matching moments. Aim for "original" on every pair; fix anything flagged.

### Find a free version first
Before rebuilding anything, look for an open equivalent and offer it with its licence:
- **LottieFiles free animations** (check each file's licence; "free" is not always "free to modify"), **Rive community** (licence per file; many remixable), **Kenney** (CC0 effects, particles, UI), **OpenGameArt** (licence per asset; CC0/CC BY common), **Blender Studio** (CC BY), **itch.io free asset packs** (licence per pack), **Google Material motion / Lottie samples** (Apache 2.0 where stated).
- Report: what it is, how close it is to the reference, the licence, and the attribution line. If the user takes it, use Mode 1 on it.

### Disclaimer (show it once when a user starts a copy of someone else's work)
"Motion and timing are measured and rebuilt as your own animation. Characters, artwork, logos and brand designs belong to their owners: don't ship copies of them. You are responsible for what you publish; for commercial work that follows a recognisable sequence closely, ask a lawyer."

## The pipeline
1. **Get the reference** at the highest frame rate available: owner-supplied screen recordings, your own recordings, open-licence films, or public clips for study only. Trim to the moment.
2. **Measure frame by frame:** `tools/motion_transfer.py` measures every frame (position, squash/stretch, rotation, size, screen brightness for flashes), simplifies to pose keys, fits an ease to each segment and exports keys for code (`keys.json` for engine/alive.js, `keys.css`) and Rive (`rive-keys.md`).
   - Isolate the subject: `--roi` to crop, `--color <hex>` to track only a body colour (ignores ears, props, effects), `--bg` for the background.
   - Measured squash is the *visible* silhouette stretch (includes appendages); track a rigid part with `--color` for body-only values.
   - Start from the first frame where the subject is fully visible and at rest; ignore rotation for near-symmetric subjects; mask frames where UI (captions, buttons) covers the subject, since covered parts read as fake squash.
   - Sanity-check the copied numbers against the frames: they are measurements, not truth.
   - For effects (bursts, flashes, rings), run `tools/study_video.py` too: the brightness and area curves give flash timing and burst expansion.
3. **Write the study sheet** (`study.md` template): intent, key poses, timing chart, overlap, arcs, holds, what to keep.
4. **Retarget to your character:** apply keys to your rig with the pivot at the contact point; scale distances with `--target-height`. Map parts by role (body -> body, head -> head); add parts the reference lacks with springs.
5. **Recolour by role:** `tools/palette_map.py plan <reference> --to <your style lock>` keeps generic colours (white, black, greys, near-white paper, near-black UI) and maps each brand colour family to yours, keeping relative lightness so shading and glows still read. `apply` rewrites SVG, CSS, HTML and Lottie JSON (and makes recoloured previews of raster frames). Force-keep any colour with `--keep`.
6. **Match first, then improve.** Capture your version, compare timing charts and strips side by side with the reference until they match (`tools/strip.py`, `tools/analyze_motion.py`). Then improve:
   - **Overlap and life:** springs on ears/tail/hair, breathing in holds, blinks on thought changes.
   - **Your material:** paper flutters, clay boils, metal clanks; adjust settles to the material.
   - **Your tier:** retime to the moment's rarity (`--retime`), push or soften it (`--exaggerate`).
   - **Juice:** sound and haptics on contact frames, one flash within 3 per second, reduced-motion version.
   - **Colour shifts:** if the reference shifts between two colours, keep your shift within one hue family or check the midpoint (teal or blue to gold passes through olive); pass through a light midpoint instead, in reduced-motion fades too.
   - **Variation:** vary each play a little (height, squash, timing), so repeats never look identical.
   - **Blend references:** combine timing from two or three sources (average key intervals); the result is more original and often better.
   - **Move hidden motion onto your parts:** if the reference holds its body still while wings or fire move, a faithful copy holds still on your character; put that energy into your character's own secondary parts (paper flutter, ears, tail).
   - **Fix the reference's weaknesses:** if the analyzer flags stiffness or a dead hold in the reference, don't copy that part.
7. **Log it:** the study and what improved it go into `studies/` and `learnings/`.

## Recreating effects (not characters)
- Measure the effect's **timeline**: anticipation (gather), burst frame, peak size, dissipation length, flash frames. Count particles and their lifetimes by frame-stepping.
- Rebuild with your shapes (paper confetti instead of circles, lantern light instead of fire) and your palette; keep the timing.
- Common recipes are in `domains/vfx-and-effects.md` and `proven-patterns.md`.
