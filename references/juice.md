# Juice: impact, flash, shake, particles, sound, haptics

Juice makes a moment feel earned. Add it last, and scale it to rarity: the more common the moment, the less juice.

| Technique | What | Numbers |
|-----------|------|---------|
| Hit-stop | Freeze the character (and world) for a few frames at impact or at the instant of change | 3-6 frames for a hit; 6-12 frames for a power-up moment |
| Flash frame | One full-screen colour or white frame at the burst | 1-3 frames, then fade 6-10 frames; never more than 3 flashes per second (see `accessibility.md`) |
| Background flood | Background switches to one hot colour at the climax | hard cut at the burst, hold through the reveal |
| Screen shake | Translate the camera/root with decaying noise | 4-10 px, 6-10 Hz, decays over 0.2-0.4 s; never on everyday actions |
| Smear | One stretched or blurred frame along a fast arc | 1-2 frames on the fastest part of the move |
| Particles | Sparks, shards, dust | Burst outward on ease-out, gravity, fade; 8-20 pieces; dust on landing scales with fall speed |
| Trails | Streak behind a fast object | Use sparingly; remove on impact |
| Pulse | Scale pop on arrival | 1.0 -> 1.12 -> 0.97 -> 1.0 over 0.3 s |
| Sound | Every hit, pop, whoosh and the fanfare | Sync to the frame of contact; rising pitch through a charge; tier fanfares by value |
| Haptics | Light on ticks, medium on pops, heavy on the burst | A ladder of rising taps through a charge, one strong hit at the change |

Rules

- One big hit per moment. Two equal peaks cancel each other out.
- A short silence (0.3-0.6 s) before the biggest hit makes it land.
- Wobble and dust scale with force: a bigger jump lands harder.
- Effects around a still character read as mechanical; the character must move with the effect.
- Respect reduced-motion settings: replace shake, flashes and spins with fades.
