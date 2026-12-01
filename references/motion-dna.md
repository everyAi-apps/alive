# Motion DNA: one recipe, any character, any intensity

`dna/` holds art-free motion recipes: per-role tracks (root, head, limb, leg, tail, ear) over
normalised time, distances in head units, angles in degrees, squash as multipliers, cues and an
effect tier. Any rig (auto_rig or hand-made) can wear any recipe. They are ours (MIT), so sharing
them copies nobody.

Recipes (17): locomotion/hop, celebrate/streak (deep crouch, corkscrew leap, apex hang, bouncy land),
celebrate/proud_puff, feedback/gentle_nudge (lean toward what needs attention), feedback/dramatic_gasp,
feedback/nod_yes, feedback/shake_no, feedback/tap_react, feedback/sad_droop, gesture/wave,
gesture/point, gesture/peek, mood/sleepy_yawn, mood/dizzy, mood/jelly_wobble,
transition/page_entrance, transition/exit_jump.

Intensity (one dial, from app state: streak length, score, how rare the moment is):
travel x i^1.2, angles x i^0.9, squash x i^0.6, duration x (1 + 0.12 (i - 1)), effect tier none/small/medium/big.
At 0.3 the streak celebration is a hop of the idea; at 1.4 it leaves the screen. `--dir -1` mirrors
leans, points and one-armed gestures; `--seed` adds +-6% micro-variation so repeats never look identical.

```bash
python3 tools/dna.py list
python3 tools/dna.py apply celebrate/streak --rig fox/rig.json --intensity 0.6 --out small/
python3 tools/dna.py sheet --rig fox/rig.json --out all.png
python3 tools/dna.py spectrum celebrate/streak --rig fox/rig.json --out spectrum.png
```
Live: `engine/dna.js` runs the same maths (tested to agree with dna.py within 0.001) on an SVG rig,
adds `lookAt(x, y)` (the head turns toward a touch or a button on a spring) and reduced motion
(travel and spins drop out, gestures stay at half size).

Writing a recipe: keys are `[u, value, ease]` with ease into that key (lin, in, out, io, back = overshoot,
snap, anticip, soft). Positive limb angle = raise (mirrored for the right side automatically).
Squash keys are sy/sx pairs that keep volume (sx ~ 1/sqrt(sy)). Put the anticipation before 0.25,
the hit between 0.3 and 0.6, and leave at least 25% for the settle.
