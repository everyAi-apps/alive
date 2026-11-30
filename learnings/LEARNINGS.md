# Lessons log

Every use of the skill adds what it learned here. Format (one block per lesson, newest last):

```
## YYYY-MM-DD | domain | tool
problem: what went wrong or surprised
fix: what fixed it (with numbers)
evidence: measurement, strip, test result or user words
status: open | promoted: <reference file>
```

## 2026-11-29 | character | rive
problem: An agent-built Rive mascot looked stiff and "mechanical"; every key was Hold, keyed every 4-5 frames.
fix: Cubic for sparse pose keys, Linear for dense keys; re-keyed the hop as 9 poses with launch ease-out (.2,.7,.4,1) and fall ease-in (.55,0,.85,.45).
evidence: analyze_motion flagged v11 "stepped: 7 of 13 frames frozen"; v12 clean. Owner: "doesn't feel fluid like the big app mascots... mechanical".
status: promoted: references/rive.md, references/critique.md

## 2026-11-29 | character | rive
problem: Switching every dense key to ease-in-out made speed drop at each key (stutter).
fix: Linear for keys 2-5 frames apart, or delete in-betweens and re-key as poses.
evidence: reasoning from curve shape, confirmed by eval diagnose-stiff-rive (baseline missed it).
status: promoted: SKILL.md rule 2, references/rive.md

## 2026-11-29 | character | rive
problem: A bigger hop clipped the ears at the top of the view and the tail at the sides.
fix: Taller artboard with the origin moved down (960x1160 -> 960x1400, origin Y 17%); still clips at the sides at apex, needs side margin too.
evidence: analyze_motion "touches the frame edge (left, right, top)".
status: promoted: references/timing.md (headroom), references/critique.md

## 2026-11-29 | character | rive
problem: rive.scrub() did not pose a state-machine rig in @rive-app/canvas 2.31.2.
fix: Test through view-model triggers and capture real-time frames.
evidence: bounding boxes identical across 12 scrubbed frames.
status: promoted: references/rive.md

## 2026-11-30 | any | skill
problem: Answers told users to run the skill's internal tools (analyze_motion.py, springs.py) they don't have.
fix: Use tools yourself; report findings in plain words.
evidence: grader of eval iteration 1 found it in 3 of 4 with-skill answers.
status: promoted: SKILL.md "Talking to the user"

## 2026-11-30 | web | engine
problem: Demo ears flew out sideways on the hop (spring drive too strong).
fix: Ear rotation multiplier 0.9 -> 0.45-0.55, keep left/right different.
evidence: screenshot at apex.
status: open

## 2026-11-30 | study | study_video
problem: Auto key-pose finder listed every rest frame as a separate hold
fix: Merge consecutive stop frames into one hold
evidence: the fox mascot hop study listed 4 trailing holds
status: promoted: tools/study_video.py

## 2026-11-30 | character | rive
problem: After converting Hold keys to smooth interpolation, a spin key going 360 to 0 made the character spin backwards a full turn in 5 frames
fix: Search every rotation track for wrap jumps (360->0) and visibility/opacity toggles that Hold had hidden; make values continuous (360 -> 360)
evidence: the fox mascot celebrate spin f50 360, f55 0; found by reading keys before export
status: promoted: references/troubleshooting.md

## 2026-11-30 | character | rive
problem: Width field click toggled the unit to percent
fix: Click the number itself, check the unit reads Px before typing
evidence: the fox mascot artboard W showed 960 %
status: promoted: references/troubleshooting.md

## 2026-11-30 | replicate | motion_transfer
problem: Bounding-box measurement included the ground shadow and appendages, distorting y and squash
fix: Threshold above the shadow's contrast, measure scale from shape moments, or track only the body colour with --color
evidence: y error fell from 15.8 px mean to 0.3% of jump height on the demo hop
status: promoted: references/replicate.md

## 2026-11-30 | replicate | palette_map
problem: Near-white page tints and a grey shadow were treated as brand colours and turned pink; a vivid orange was mapped to a dull tan
fix: Treat low-chroma tints as generic (chroma < 0.09); match brand colours on lightness and saturation, not lightness alone
evidence: demo recolour preview
status: promoted: tools/palette_map.py

## 2026-11-30 | mascot-in-app | react-native
problem: Glow built from three stacked opaque circles showed hard-edged grey discs on a dark background
fix: Use a true radial gradient (react-native-svg RadialGradient) and animate the container's opacity/scale
evidence: web preview frames of the fox mascot's celebrate
status: promoted: references/domains/mascot-in-app.md

## 2026-11-30 | mascot-in-app | react-native
problem: App stage kept the old artboard aspect ratio after the Rive artboard was resized, drawing the character off
fix: Keep the artboard size in one constant shared by the Rive view and the effects overlay; test that it matches
evidence: the app's stage component 960/1160 vs v13 1200x1520
status: promoted: references/troubleshooting.md

## 2026-11-30 | vfx | react-native
problem: Paper confetti at 26-48 units read as specks at phone size
fix: 34-60 units wide (about 14-24 px at 380 px tall), 14 pieces, drag 1.6/s, gravity 1400 units/s^2, flips 1-3.5 per second
evidence: preview strip
status: promoted: references/domains/mascot-in-app.md

## 2026-11-30 | engine | alive.js
problem: Built-in hop keyed height at the launch-stretch key; two ease-outs in series stalled the rise mid-air
fix: Per-property tracks in sample(); height keyed only at take-off, apex and contact
evidence: eval iteration 2 web run measured speed -38.4 -> near zero -> -45.8 px/frame; after fix rise is one smooth ease-out
status: promoted: engine/alive.js, references/troubleshooting.md

## 2026-11-30 | principles | docs
problem: Docs called sx = 1/sqrt(sy) 'keep area'; it keeps a round body's volume, strict 2D area is sx = 1/sy
fix: Corrected wording; choose between them by material
evidence: eval iteration 2 Godot run
status: promoted: SKILL.md, references/principles.md

## 2026-11-30 | rive | docs
problem: Answer implied 12 fps key snapping alone causes stepped playback
fix: Runtimes interpolate at display rate; stepping comes from Hold keys or Quantize; snap fps only limits key placement
evidence: eval iteration 2 grader; baseline was more accurate
status: promoted: SKILL.md rule 1, references/rive.md

## 2026-11-30 | any | replies
problem: Reply mentioned 'an agent'; springs given only as f/z; reduced motion left idle loops running
fix: Reply rules in SKILL.md: no agent/skill wording, platform units for springs, reduced motion covers idles
evidence: eval iteration 2 grader
status: promoted: SKILL.md

## 2026-11-30 | web | svg
problem: Landing squash plus tail swing pushed past the side of the drawing area (round body widens 1/sqrt(0.78)=1.13x)
fix: Leave about 15% side margin, not only headroom
evidence: analyzer flagged right edge at 0.60-0.62 s; clean after widening the viewBox
status: promoted: references/timing.md

## 2026-11-30 | vfx | canvas
problem: Stretch along the travel direction jumped and then froze at a hard cap
fix: Ease stretch toward the target each frame (1-exp(-22 dt)), soft cap 1+0.4*tanh(v/2200), rotate the stretch axis the short way
evidence: analyzer 13/36 frozen + 7 spikes before, clean after
status: promoted: references/domains/vfx-and-effects.md

## 2026-11-30 | analyzer | capture
problem: A trace without the rest pose at t=0 hides a 1-2 frame anticipation dip
fix: Always record from the rest pose before the input
evidence: coin pickup trace
status: promoted: references/critique.md

## 2026-11-30 | web | playwright
problem: Stepping a page with page.clock without pausing timers lost setTimeout-driven effects mid-capture
fix: clock.install() plus clock.pauseAt(); or trust the in-page trace for timing
evidence: save-button capture
status: promoted: references/critique.md

## 2026-11-30 | replicate | colour
problem: Mapping a reference colour shift (red to purple) onto teal-to-gold made olive at the midpoint
fix: Keep colour transitions within one hue family or check the midpoint colour
evidence: measured rgb 142,154,87 at the blend midpoint
status: promoted: references/replicate.md

## 2026-11-30 | engine | alive.js
problem: Hop-to-hop variation came only from leftover springs; every hop was otherwise identical
fix: play(name, keys, vary) scales amplitude, squash and timing per play
evidence: eval iteration 3 grader
status: promoted: engine/alive.js

## 2026-11-30 | analyzer | analyze_motion
problem: Using a whole-frame pixel diff to overrule 'stepped' findings hid real Hold-key stepping, because idle motion elsewhere keeps frames changing
fix: Report the pixel diff as information only; judge effects with slow eased ends by eye
evidence: the fox mascot v11 frames downgraded from HIGH to LOW in a test before the change was reverted
status: promoted: tools/analyze_motion.py

## 2026-11-30 | web | css
problem: A preview glow showed a hard-edged disc: CSS radial-gradient(circle, ...) sizes to the farthest corner, so the 100% stop lies outside a round element and the edge stays visible
fix: Use radial-gradient(circle closest-side, ...) (or SVG RadialGradient r=50% on a circle of the same radius); when a preview disagrees with the app, render the original file alone before blaming it
evidence: the fox mascot lit lantern rendered alone was clean; the disc came from the preview's glow
status: promoted: references/troubleshooting.md

## 2026-11-30 | replicate | motion_transfer
problem: Starting the transfer while the character was still entering gave a bad baseline (nonsense first values)
fix: Start from the first frame where the character is fully visible and at rest
evidence: 1000-day streak reference run 1 vs run 2
status: promoted: references/replicate.md

## 2026-11-30 | replicate | motion_transfer
problem: Rotation from shape moments was meaningless on a near-symmetric character whose wings change shape
fix: Ignore or zero rotation for symmetric subjects; measure rotation from a marked asymmetric part if needed
evidence: Reference rot range -85..167 deg while visibly upright
status: promoted: references/replicate.md

## 2026-11-30 | replicate | motion_transfer
problem: On-screen captions covered the top of the character during the hover, so the 'squash' measured there was occlusion, not deformation
fix: Mask frames or regions where UI overlaps the subject, or trust only the feet/bottom track there; treat copied values as data to sanity-check
evidence: Reference hover sy 0.84 while his head was behind caption text
status: promoted: references/replicate.md

## 2026-11-30 | replicate | motion_transfer
problem: A faithful copy also copies holds the reference hides with its own parts (the reference's body holds still while wings flap); on our character those became 14 identical frame pairs
fix: Move the reference's secondary motion onto our parts (paper flutter on ears/tail/arms) and keep the body volume rule instead of copying width flicker
evidence: exact copy 14 identical pairs, improved 0
status: promoted: references/replicate.md

## 2026-11-30 | analyzer | capture
problem: Element screenshots of a rounded stage include page-background corners that match a light character colour
fix: Crop inside the stage (--roi) before measuring
evidence: the fox mascot copy test: mask covered the whole frame until cropped
status: promoted: references/critique.md

## 2026-11-30 | replicate | originality_check
problem: Recolouring someone else's frames looks different but keeps their drawing
fix: Treat edge-map correlation above ~0.55 plus silhouette IoU above ~0.8 as a copy; redraw instead
evidence: hue-rotated reference: palette dE 49.7, drawing 0.99, silhouette 0.95 -> too close
status: promoted: references/replicate.md

## 2026-11-30 | replicate | originality_check
problem: UI overlays (captions, counters) shared between two frames inflate the drawing score
fix: Crop or mask UI before comparing; calibrate with an unrelated pair
evidence: two different moments of the same recording: drawing 0.84 from captions alone; the fox mascot at rest vs burst 0.23
status: promoted: tools/originality_check.py docstring

## 2026-11-30 | vfx | style_profile
problem: First flame wings drawn as thin shards from the neck read as a crown, and gold petals vanished into a gold flood
fix: Anchor wings at the back (shoulder blades), fan them from slightly below horizontal to ~65 deg up, make petals wide (w about L/5), and push the flood darker at the edges so cream wings contrast
evidence: the fox mascot flame wings v1 vs v3 frames
status: promoted: references/replicate.md

## 2026-11-30 | analyzer | analyze_motion
problem: Flickering secondary parts (thruster flames) on the silhouette made the analyzer report false speed spikes
fix: Hide flicker-only parts (flames, sparkles) before measuring body motion, or track a body colour with --color
evidence: eval 4 robot: 42 false spikes before, 0 after hiding thrusters
status: open

## 2026-11-30 | analyzer | analyze_motion
problem: Integer bounding boxes flagged slow breathing as stepped
fix: Use a sub-pixel centre-of-mass trace for slow, small motions before calling them stepped
evidence: eval 4 robot: bbox trace flagged stepping; centroid trace showed 5 still frames, all intended
status: open

## 2026-11-30 | colour | fx
problem: The muddy olive midpoint of a blue-to-gold shift also appears in reduced-motion cross-fades
fix: Pass through a light (white-hot or pale) midpoint, in reduced-motion paths too
evidence: eval 4 robot reduced-motion fade
status: promoted: references/replicate.md (colour shifts)

## 2026-11-30 | rigging | auto_rig
problem: Watershed lobes merged by joint width alone swallowed ears and legs attached along their full width
fix: Merge two lobes only if their union is about as convex as the more convex piece (solidity ratio >= 0.985); cut jointless protrusions by opening + a chord between concave corners
evidence: the fox mascot: earR, legs kept; bird: head, wings, legs kept; fox head-only: both ears found
status: promoted: references/pipeline.md

## 2026-11-30 | tracking | track_parts
problem: ECC on eroded masks lost flat single-colour parts (texture only at their edges) and accepted diverged warps
fix: Track with a thin band around each part, a constant-velocity guess, a rotation search when fit is poor, and reject warps with bad scale/shear or big jumps
evidence: wing correlation -0.02 -> 0.99
status: promoted: references/pipeline.md

## 2026-11-30 | tracking | track_parts
problem: ECC lost a 3D-rendered character under a moving camera and drifting clouds (232 of 284 frames below quality)
fix: Use corner features + LK optical flow with forward-backward check and RANSAC similarity; re-seed features when they run low
evidence: night-float test: ECC failed, LK+RANSAC tracked bob 9.5 s, sway 2.4 s, tilt 0..-4 deg
status: open

## 2026-11-30 | replicate | motion_transfer
problem: Screen recordings of feeds start mid-clip and loop (time jumps), and UI icons sit on the subject
fix: Find the loop by the frame-difference spike, keep one clean loop, mask UI icons
evidence: night-float reference: jumps at frames 6 and 292; pause icon over the legs
status: open

## 2026-11-30 | rigging | auto_rig
problem: A prop that overlaps the head (umbrella) has no joint, so auto-rig merged it with the head; painted art loses texture as 8-colour polygons
fix: Split overlapping props by hand (an ellipse around the head) and export painted parts as sprite cut-outs with alpha instead of polygons
evidence: night-float: umbrella split manually; sprites kept the paper texture
status: open

## 2026-11-30 | phone | fx
problem: Cream wings and foxfire vanished against the bright centre of the lantern flood on the emulator
fix: Keep the flood mid-orange around the character (smaller bright core) and give petals deeper shadow facets; size petals ~1.5x
evidence: emulator recording of the 1,000-hour moment
status: promoted: references/replicate.md (wings)

## Sound without ears (mascot sound set, Nov 2026)
- An agent can't listen, so pick and fix sounds by numbers and pictures: tools/sound_qc.py (lead, attack, peak, RMS, centroid, energy above 6 kHz, energy below 150 Hz, tail) plus a spectrogram sheet. Read the sheet before choosing.
- Phone speakers: high-pass library sounds at 150-300 Hz (many "power-up"/"magic" sounds are 60-80% sub-bass the phone can't play) and keep >6 kHz energy under ~0.35 or it turns shrill.
- Alive's own fold/crinkle/sparkle are differentiated noise: bright by design; low-pass them (~4.5 kHz) for small UI moments.
- sfx.write_wav re-normalises every file to the same peak, undoing a loudness match; write the matched set with a plain writer.
- Time swells by their peak, not their start: start a sound (peak_ms) early so the loudest point lands on the visual beat.
- Meta-open-sound: instruments CC0, Oculus Audio Pack CC BY 4.0 (credit required); searchable index/*.json with summaries; clone sparse and blob-less. kenney.nl and opengameart.org were blocked by the proxy.
