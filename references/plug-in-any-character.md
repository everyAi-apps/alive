# Plug in any character: motion onto any body, without the artifacts

Copying a motion is half the job. Putting it on a body with other proportions is where it breaks:
feet slide, a hop floats, raised arms go through a giant head, a tail the source never had stays
frozen, and switching between two motions pops. These tools fix that, in this order.

| Step | Tool | What it does |
|---|---|---|
| 1 | `tools/retarget.py` | Maps parts by role (arm and wing stand in for each other, left/right, chain segment), copies joint rotations and squash, scales travel in **head units** (a two-heads-high hop stays two heads high on a chibi), pins the lowest point to the floor and removes foot sliding by holding x through each contact (the removed slide is carried forward, so nothing jumps), bends limbs around the face, and gives missing parts life (tails drag behind the hips, ears trail the head). Report lists every mapping and fix. |
| 2 | `tools/secondary.py` | Follow-through for ears, tails, hair, scarves: each hangs from its pivot as a driven damped pendulum (the parent's real acceleration and the keyed turn push it; a spring and drag bring it back with overshoot; substepped, so it is stable at any fps). |
| 3 | `tools/critic.py --fix` | Checks the result (see `critique.md`) and repairs what geometry can: clipping, floor, sliding, twinning, dead stops, frozen holds, volume. |
| 4 | `tools/inertialize.py`, `engine/inertia.js` | Switch to another motion at any moment: the new motion plays at full weight immediately; the leftover difference in pose and velocity dies away on a critically damped spring (inertialization, Bollo GDC 2016/18; Holden's dead blending). Pose matching picks the best entry frame of the new clip first (the core of motion matching). |

```bash
python3 tools/retarget.py --src-rig bird/rig.json --motion hop.parts-keys.json --rig fox/rig.json --out fox-hop/
python3 tools/secondary.py --rig fox/rig.json --parts fox-hop/parts-keys.json --out fox-hop2/
python3 tools/critic.py --rig fox/rig.json --parts fox-hop2/parts-keys.json --fix --out review/
python3 tools/export_lottie.py --rig fox/rig.json --parts review/fixed.parts-keys.json --out fox-hop.json
```

Measured (tests/test_v13.py): a 150 px hop on the bird becomes 1.6x on a chibi with a 1.6x head;
48 px and 64 px of sliding removed; no limb crosses the face on any frame; a tail the source does not
have swings; critic raises a deliberately broken copy from below 60 to at least 85.

Limits: 2D rigs (rotation per joint, squash on the root). Full-body IK for legs with knees is the
next step (two-bone IK on contact), as is pose estimation from live-action video (body keypoints ->
joint angles) for "copy this dance onto my mascot".
