# How a big language-learning app animates its cast (study notes, Nov 2026)

Sources: the company's public engineering blog post on character lip sync (2022) and its 2023 conference talk on animating its characters (read via the transcript). Notes in our words; no art or files copied.

## The system
- Two Rive systems run at the same time on one character:
  1. Mouths only: viseme states that code calls in any order, laid over everything else.
  2. The character: idle, then a correct or incorrect reaction, chosen by the lesson result.
  Running both at once lets the mouth move without breaking or resetting the body animation.
- Lip sync is data, not video: speech recognition + pronunciation models give a time for every phoneme; each phoneme maps to a viseme; the app plays the audio and fires the mouth states on those times. Tiny downloads; stops cleanly if the learner moves on.
- 20+ mouth shapes per character, drawn in each character's personality; the test is "does it look believable in motion", not the still.
- Idle layer on top: blinks, nods, brows.
- its radio-show lessons: one Rive file where engineers choose the host, reveal time, expression and which caller avatars appear, so thousands of episode variants come from a few animations.

## What to take for your own character
- Layer by job: body state machine + independent face/mouth layer + idle layer. Give the mascot separate inputs (mood, props, extras); add a mouth layer only when it speaks.
- Drive speech from timings (phoneme -> viseme table + times from the on-device voice), never baked video.
- Reactions as states (correct/incorrect, or hop/celebrate/transform), chosen by data.
- One compact file, many combinations: expose inputs, let code compose.
