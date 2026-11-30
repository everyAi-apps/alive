# Critique: checklist and diagnosis

Run this before showing any animation. Render a frame strip (8-12 frames across the move) and a live loop; check both. Capture at 33 ms or faster when checking anticipation: a 5-frame squash falls between 70 ms samples. Start every capture from the rest pose before the input. Crop inside rounded stages before measuring (page corners can match light characters). When stepping a page with a fake clock, pause timers too (Playwright `clock.install()` + `clock.pauseAt()`), or effects removed by `setTimeout` vanish mid-capture.

## Checklist

- [ ] No stepped/Hold interpolation on character motion (except deliberate flicker/flash).
- [ ] Every main action has anticipation; size matches the action.
- [ ] Squash on take-off and landing, stretch in fast motion, volume kept.
- [ ] Appendages lag the body and overshoot when it stops (no part starts and stops in the same frame as the body).
- [ ] Motion travels on arcs.
- [ ] Timing varies: fast snaps and short holds, no evenly spaced beats.
- [ ] Never fully still: breathing and blinks run; holds are moving holds.
- [ ] Left and right sides are not twins.
- [ ] One focal action per beat; background hushed during the big moment.
- [ ] Key poses read as silhouettes.
- [ ] Nothing clips at the view edge at the top of a jump or stretch.
- [ ] Size on screen fits the context (`timing.md`).
- [ ] Transitions between states blend (no snaps unless deliberate).
- [ ] Juice scaled to rarity; one big hit; silence before it.
- [ ] Skippable/interruptible; reduced-motion fallback exists.
- [ ] Flashes stay at three or fewer per second; reduced-motion version exists (`accessibility.md`).
- [ ] `tools/analyze_motion.py` shows no stepped segments, dead holds or clipping.

## "It feels stiff / mechanical" - diagnosis

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Jerky, slideshow motion | Hold keys or 12 fps snapping | Cubic/Linear keys, 60 fps |
| Stutter, pulsing speed | Ease-in-out on every one of many dense keys | Linear for dense tracks, or re-key as fewer poses |
| Moves like a sticker | No follow-through; everything moves together | Offset children 3-8 frames, or springs |
| Floaty, no weight | No anticipation, no squash on landing, symmetric up/down timing | Squash before and after; ease-out up, ease-in down; fall faster than rise |
| Robotic | Same timing every time, pure sine idles, timer-only blinks | Vary durations, layered noise, event-driven blinks, idle variants |
| "Too illustrated" | Detailed art swapped between poses; effects around a still body | Simpler shapes that can deform; make the body itself move and change |
| Busy, nothing lands | Everything animates at once | One focal element per beat; hush the rest |
| Weak climax | No silence or hit-stop before it, no flash | 0.3-0.6 s hush, hit-stop, one flash frame |
| Too big / overwhelming | Character fills the screen | Sizes from `timing.md` |
