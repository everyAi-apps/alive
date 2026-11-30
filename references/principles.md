# The 12 principles, as rules you can apply

From Thomas and Johnston's *The Illusion of Life* (Disney), restated as concrete rules for character and app animation. Numbers are starting points at 60 fps; tune by eye after measuring.

| # | Principle | Rule | Default numbers |
|---|-----------|------|-----------------|
| 1 | Squash and stretch | Deform on speed and impact, keep volume (sx = 1/sqrt(sy) for a round body; sx = 1/sy keeps strict 2D area and looks extreme; choose between them by material). Pivot at the contact point (feet for a jump, the hand for a grab). | Character: squash 0.75-0.88, stretch 1.10-1.25. UI elements: stay within 0.95-1.05. |
| 2 | Anticipation | A small opposite move before every main action. The bigger the action, the bigger and longer the anticipation. | Tap/UI: 60-120 ms. Hop: 100-150 ms. Big power-up: 300-800 ms charge. |
| 3 | Staging | One idea per beat; the eye goes to one place. Clear silhouette: the pose must read as a black shape. Dim or hush everything else. | One focal element animating at a time. |
| 4 | Straight ahead vs pose to pose | Pose to pose for characters (key the story poses, ease between). Straight ahead (or simulation) for fire, smoke, sparks, hair. | Key every 6-20 frames for poses, not every 2-4. |
| 5 | Follow-through and overlapping action | Parts keep moving after the body stops and start after it starts: head, ears, arms, tail, cloth. Chain offsets down the hierarchy. | 3-8 frames per link (about 0.05-0.13 s); roughly 0.1 s per bone down a chain. |
| 6 | Slow in and slow out | Spacing is dense near key poses and wide in the middle. Entrances ease out, exits ease in, character moves ease in-out. Linear only for constant motion (spin, conveyor, progress). | Ease in-out (.42,0,.58,1); launch ease-out (.2,.7,.4,1); fall ease-in (.55,0,.85,.45). |
| 7 | Arcs | Living things move on arcs, not straight lines: heads tilt on arcs, hands swing on arcs, jumps are parabolas. | Animate X and Y with different eases to get an arc. |
| 8 | Secondary action | A smaller action that supports the main one (a blink during a look, a tail wag during a wave). On its own layer so it never fights the main action. | One secondary action per beat at most. |
| 9 | Timing | The number of frames gives weight and mood. Fast = light, snappy, excited. Slow = heavy, calm, sad. Vary it: even timing reads mechanical. | Snaps 0.1-0.2 s between short holds; never the same duration twice in a row. |
| 10 | Exaggeration | Push poses past real; a pose that looks right in a still looks weak in motion. Exaggerate the key pose, not every frame. | Push key poses 20-40% beyond "correct". |
| 11 | Solid drawing | Keep form and volume consistent while it moves; turning parts should overlap like solid objects (2.5D: near parts move more than far parts). | Parallax a head turn: nose 100%, eyes 80%, ears -20%. |
| 12 | Appeal | Clear, simple shapes; big readable eyes; asymmetry. No "twins": left and right never do the same thing at the same time. | Offset mirrored parts by 2-4 frames and vary their amplitude. |

## Extra rules that matter in real-time and apps

- **Moving holds:** a held pose still drifts 1-3% (breathing, a slow settle). A dead freeze reads as broken.
- **Stagger:** lists and groups enter 30-50 ms apart; more reads as slow.
- **User-started motion finishes fast:** responses to a tap complete within about 300 ms. Celebrations are the exception because they are earned.
- **Interruptible:** any move can be cut by the next one; blend over 0.1-0.2 s, never snap.
- **Scale effort to frequency:** the more often a moment happens, the shorter and simpler its animation.
