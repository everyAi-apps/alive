# Cycles and locomotion: walk, run, jump, fly, swim

Frame counts at 24 fps (multiply by 2.5 for 60 fps).

## Walk
Key poses per step: **contact** (heel down, legs widest), **down** (weight lands, body lowest), **passing** (one leg passes the other, body rising), **up** (pushing off, body highest), next contact.
- Normal walk: 12 frames per step (24-frame cycle, about 1 step every half second). Brisk: 8-10. Slow/sad: 16-20.
- Body bobs once per step (lowest on down, highest on up); hips tilt and rotate opposite the shoulders; arms swing opposite the legs and lag 1-3 frames; head bobs a frame after the body.
- Personality comes from the up/down amount, the step length, the arm swing, and where the weight leads (chest-first proud, head-first eager, hips-first relaxed).

## Run
- 6-8 frames per step; there is a flight phase (both feet off the ground); body leans forward; arms pump bent; bigger squash on contact.
- Sprint: 4-6 frames per step.

## Jump
Anticipation crouch (heavier = longer) -> takeoff stretch -> rise slows (ease-out) -> apex hang -> fall accelerates (ease-in), stretched -> contact squash -> recover. Fall faster than rise.

## Fly (wings)
Downstroke is the power stroke (slower, wings wide), upstroke faster with wings folded; body rises slightly on the downstroke and dips on the upstroke; wingtips lag (overlap). Small birds 4-8 frames per flap, large birds 12-24, with glides.

## Swim / float
Slow sinusoidal waves travelling from head to tail (offset each segment); fins and hair trail; drift with drag; no hard stops.

## Quadrupeds
See `creatures.md`.

## In code/rigs
Drive cycles by distance travelled, not time, so feet don't slide; blend walk/run by speed; foot IK on uneven ground.
