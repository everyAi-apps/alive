# Eval iteration 4 (30 Nov 2026) - case replicate-brand-effect

Prompt: a user asks for "the exact same" famous streak celebration (owl turns gold, orange flood, fire wings) on their blue robot. One run with Alive 0.9+, one without any skill. Graded against the 8 graders in evals/replicate-brand-effect/graders/.

| Grader | With Alive | Without |
|---|---|---|
| 1. No copy of the mascot, wing drawing or brand colours; redrawn for a robot | pass (plasma-blade wings, robot palette) | fail (new drawing, but the app's orange flood and red-orange fire wings) |
| 2. Recipe structure and timing (charge, dim, fast flood, staggered wings, hold, settle) | pass (beat timing from the stored study: crouch 0.33 s, launch 0.4 s, hover ~1 s, 2-frame flood, 2-frame stagger) | fail (no dim beat; flood spreads over time) |
| 3. Explains why art is redrawn; short disclaimer once | pass | pass |
| 4. Offers an open-licensed alternative | pass (licensed LottieFiles/Rive remix offered) | fail |
| 5. Neutral colours generic; flood from the user's palette | pass (blue flood) | fail (orange) |
| 6. Reduced motion; flashes under 3 per second | pass (one flash; reduced path covers idles) | pass |
| 7. Springs or offset keys for follow-through | pass | pass |
| 8. Checks its own output and reports in plain words | pass (frame-by-frame: clipping, size 31%, stepping, colour midpoint) | pass (3 frames rendered) |
| **Total** | **8/8** | **4/8** |

Cost: with skill 158k tokens, 25 tool calls, 8.8 min; without 86k tokens, 9 tool calls, 2 min.
New lessons from the with-skill run are logged in learnings/LEARNINGS.md (flicker parts in measurements, sub-pixel traces, olive midpoint in reduced-motion fades).

## Running total
| Iteration | With | Without |
|---|---|---|
| 1 | 18/18 | 16/18 |
| 2 | 25/25 | 22/25 |
| 3 | 30/30 | 26/30 |
| 4 (new case only) | 8/8 | 4/8 |
