# Procedural and physics-based animation

Code can animate from rules instead of keys. Good when motion must react to input, data or the world.

## Building blocks
- **Springs (second-order dynamics):** follow-through, smoothing, overshoot (`../secondary-motion.md`, `engine/alive.js`).
- **Noise:** layered sines or Perlin/simplex noise for idle sway, hover, flicker (2-3 octaves, different speeds).
- **Verlet chains / rope:** tails, hair, scarves, cables: points with distance constraints, gravity and damping, solved a few iterations per frame.
- **IK (inverse kinematics):** two-bone IK for limbs, FABRIK/CCD for chains; foot placement on terrain; procedural legs that step when the body moves too far from the foot (spiders, robots).
- **Look-at:** eyes then head then body, each a spring with lower frequency.
- **Ragdoll and active ragdoll:** physics bodies following animation targets with limited strength; blend back to animation to get up.
- **Steering and flocking:** seek/flee/arrive, separation/alignment/cohesion for crowds, fish, birds, particles.
- **Inertialization:** on a state change, keep the old pose's velocity and decay it, so transitions never pop.

## Rules
- Procedural motion still needs the principles: anticipation (spring with negative response), arcs, overlap, and variation.
- Clamp everything (angles, distances, speeds) so physics never breaks the silhouette.
- Mix with keyframes: keys for the intent, procedural layers for reaction and life.
- Fixed timestep for physics (e.g. 60 or 120 Hz) with interpolation for rendering.
