# Timing and size tables

All frame counts at 60 fps (divide by 2 for 30 fps; multiply frames by 16.7 for ms).

## Character moves

| Move | Anticipation | Action | Contact / extreme | Settle | Total |
|------|--------------|--------|-------------------|--------|-------|
| Blink | - | close 3f | closed 2-4f | open 4f | ~0.15 s |
| Ear flick / twitch | 3f opposite | 5f | - | spring 15-25f | ~0.4 s |
| Look (head turn) | 2-4f small dip | 8-12f on an arc | overshoot 3f | 8f | ~0.4 s |
| Small hop | 6-9f squash (0.8) | 12-15f up (stretch 1.1) | land squash 0.8, 3-4f | 15-25f elastic | ~0.8-1.0 s |
| Big jump | 10-14f squash (0.74) | 15-20f up, apex hang 4-8f | land 0.75, 4f | 25-35f | ~1.3 s |
| Wave | 4f lean | 3-4 swings of 8-10f each, decreasing | - | 10f | ~0.8 s |
| Cheer / arms up | 6f crouch | 8f burst up | hold 10-20f (moving) | 15f | ~0.8 s |
| Spin (celebrate) | 8-10f wind-up the other way | 20-30f, fastest in the middle | 4f overshoot | 15f | ~1.0 s |

## Attack / impact structure (fighting games, a useful template for any "hit")

Standby -> windup (anticipation, 1-3 frames to the windup pose) -> strike (key pose around frame 6-7) -> follow-through (begins around frame 12, longer than the strike) -> recovery to standby (about half the move or more). Add hit-stop on contact (see `juice.md`).

## Power-up, transformation, reward

| Tier | When | Length | Content |
|------|------|--------|---------|
| Tick | Every action | 0.15-0.4 s | Counter bump, small pop, light haptic |
| Small win | Daily | 0.8-1.5 s | Character reacts (hop, nod), one sparkle beat |
| Medium | Weekly / level | 2-4 s | Charge -> change -> reveal; one flash |
| Big milestone | Rare | 5-8 s | Full sequence with hush, charge, transformation, reveal hold, payoff row, settle |

- Cartoon transformation sequences on TV run 5 s to about a minute, and get shortened on repeats. In an app, keep the big one at 5-8 s and let a tap skip it after the first time.
- Beats: snaps of 0.1-0.2 s between short holds of 0.3-0.8 s. A beat of silence before the payoff (0.3-0.6 s) makes the payoff land.

## On-screen size (phone portrait)

| Context | Character width | Position |
|---------|-----------------|----------|
| Everyday companion | 20-25% of screen width | corner or near the content |
| Celebration (streak, level) | 28-37% | centred, about a third of the way down |
| Arms/wings out at the climax | up to ~55% | same centre |
| Rare full reveal | 50-60% | centre |

Leave headroom above the character for jumps (about 20% of its height) and about 15% margin on each side (squash widens a round body ~1.13x and tails swing out), so it never clips at the view edge.

## Transitions between states

- 0.1-0.2 s blend for gestures; 0.25-0.4 s for mood/pose changes; 0 s only for deliberate hard cuts (the flash frame of a transformation).
