# Idle and life

A character is judged most of the time while it is doing nothing. Make doing nothing interesting.

## Always-on layers (never stop)

- **Breathing:** body scale Y 1.5-2.5% on a sine, 3-4 s per breath; chest/shoulders lead, head follows 3-5 frames later. Speed up when excited, slow down when sleepy.
- **Blinking:** close 3f, hold 2-4f, open 4f. Trigger blinks on events (a look/gaze change, a pose change, a big move) AND on a random timer (2-6 s, with an occasional double blink). Timer-only blinking looks robotic; event-only blinking stops in long static poses.
- **Micro drift:** 1-2 px of slow noise on head position or rotation (layer two or three sines of different periods and amplitudes; never one pure sine).

## Idle variants ("considered randomness")

- Keep 4-8 short idle actions tied to the personality: look around, ear flick, tail swish, stretch, small hop, scratch, glance at the user, yawn.
- Pick the next one after a random wait of 1.6-4 s, never the same one twice in a row, weight the subtle ones higher (about 70% subtle, 30% big).
- Variation should still read as intentional: a look should go to something (the user's tap, new content), not a random point.
- Head x body combinations multiply cheaply: 8 head idles x 8 body idles on separate layers give 64 combinations.
- **Long inactivity:** after 30-60 s of no input, drift into a sleepy state (slower breath, droopy pose, eventually sleep). Wake with a startle (big anticipation, eyes wide) on the next input.
- Suppress idles while the character is "busy" (holding a prize, mid-celebration).

## Reactive life

- Look-at: eyes lead (2-3f), head follows (6-10f), body follows last (15f+), each on a spring.
- Respond to touch within 100 ms (a squash or a look), even if the full reaction comes later.
- Mood shifts body language, not only the face: posture, breathing speed and idle choice all change with mood.

## In Rive

- Breathing and blink on their own layers (or a reusable blink timeline triggered from many layers).
- Idle variants as animations on an "idle" layer; a random number input or a timer in the app picks them.
- Lower layers in the list win when two layers key the same property, so put overrides (reactions) below idles.
