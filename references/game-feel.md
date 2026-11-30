# Game feel and readability (interactive characters)

When a user drives the character (tap, swipe, game input), responsiveness beats cinematic anticipation.

## Responsiveness
- The character must react on the next frame. Put the squash/anticipation *while* it already moves (e.g. a jump leaves the ground immediately with a squash frame), not as a delay before it.
- Keep long anticipation for things the user must read or dodge (enemies, bosses, a reward the app is presenting).
- Keep follow-through short on player actions; let the next input cancel it (cancel window) and snap to the next move's first pose.
- Slow-out on very short moves makes them feel quicker.

## Readability (from fighting games and Riot's clarity rules)
- Silhouette first: the key pose must read as a solid shape at a glance.
- Hierarchy of attention: the most important event gets the most motion, light and sound; noise stays low elsewhere.
- Few frames? Favour strong key poses; even one anticipation frame helps; one overshoot frame that pulls back adds power; combine with a smear.
- Cosmetic variants (skins, costumes) must stay at least as readable as the base and never change the primary silhouette feature.

## Attack / impact anatomy (60 fps)
Standby -> windup (1-3 frames to the windup pose) -> strike (key pose around frame 6-7, smear on the fastest frame) -> follow-through (from about frame 12; longer than the strike) -> recovery (often half the move or more). Hit-stop of a few frames on contact.

## Idle and states
- Idles reflect state and personality (different idles per mode, sleepy after inactivity, suppressed while busy).
- Use state machines and parametric blends (speed, direction) rather than many one-off clips.
