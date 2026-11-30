# Motion systems: springs and tokens across platforms

Use these when a character or reward lives inside an app, so its motion matches the platform and the rest of the UI.

## Three ways to describe the same spring

| System | Parameters | Notes |
|--------|------------|-------|
| Apple (SwiftUI, WWDC23 "Animate with springs") | duration (perceptual), bounce (-1..1) | Pick duration first, then bounce. 0 = no bounce (good default); ~0.15 brisk; ~0.3 clearly bouncy; above ~0.4 usually too much for UI. Don't wait for the spring to fully settle before continuing. |
| Physics (Motion, react-spring, Reanimated, Android) | stiffness k, damping c, mass m | e.g. stiffness 200, damping 18, mass 1 |
| Second-order dynamics (`engine/alive.js`) | frequency f (Hz), damping z, response r | r < 0 anticipates, r > 1 overshoots at the start |

Conversions (mass = 1):
- Apple -> physics: `k = (2*PI/duration)^2`; `c = 4*PI*(1-bounce)/duration` for bounce >= 0, `c = 4*PI/(duration*(1+bounce))` for bounce < 0.
- Physics -> f, z: `f = sqrt(k/m) / (2*PI)`, `z = c / (2*sqrt(k*m))`.
- Apple -> f, z: `f = 1/duration`, `z = 1 - bounce` (bounce >= 0) or `1/(1+bounce)` (bounce < 0).

`tools/springs.py` does these conversions.

## Material 3 motion tokens (Android / web)

Easing (cubic-bezier):
- standard (0.2, 0, 0, 1); standard decelerate (0, 0, 0, 1); standard accelerate (0.3, 0, 1, 1)
- emphasized (0.2, 0, 0, 1) as a single curve (the official emphasized curve is a two-part path; approximate with this); emphasized decelerate (0.05, 0.7, 0.1, 1); emphasized accelerate (0.3, 0, 0.8, 0.15)

Durations: short 50/100/150/200 ms, medium 250/300/350/400 ms, long 450/500/550/600 ms, extra long 700/800/900/1000 ms.
Use emphasized decelerate for things entering, emphasized accelerate for things leaving; short for small changes, medium for most transitions, long/extra long for large, expressive moves.
(Values cross-checked against the open bevy_material_ui token source; the official site is m3.material.io/styles/motion.)

## Mapping to character work

| Character need | Spring |
|----------------|--------|
| Snappy UI reaction to a tap | Apple duration 0.3, bounce 0.15 (f ~3.3, z ~0.85) |
| Mascot pop-in | duration 0.45, bounce 0.3 (f ~2.2, z 0.7) |
| Ears / tail follow-through | f 1.6-3, z 0.3-0.45 |
| Eyes look-at | f 6, z 0.9 |
| Settle after landing | f 3, z 0.35-0.5 |
