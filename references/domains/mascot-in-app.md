# Building a mascot into an app so it feels amazing

A mascot becomes memorable when it is alive everywhere, reacts to what the user does, and saves its big performance for moments that matter. Build it as layers that each do one job.

## The stack (bottom to top)
1. **Character file** (Rive preferred: state machine, data binding, small files). Holds the drawing, rig, poses, face, idle variants, mood, power-up forms. Eased keys, layers, transitions (`../rive.md`).
2. **App-driven body motion** (Reanimated / Core Animation / Motion on the view that hosts the character): squash and stretch from the feet, hop, size, position, follow the finger. Springs here react to real input velocity and are interruptible, which a baked timeline can't do.
3. **Effects layer** (Skia / Canvas / shaders / native particles) behind and in front of the character: glow, light rays, shockwaves, sparks, paper confetti, dust, a background colour flood (`vfx-and-effects.md`).
4. **Light** baked into the character (a gradient clipped to the body) plus a moving highlight or rim during power-ups; a soft contact shadow that shrinks when it jumps.
5. **Sound** (short, tiered, synced to contact frames) and **haptics** (ladder through a charge, one strong hit).
6. **Brain**: a small controller in app code that decides what the mascot does: idle choice, reactions to user actions, mood from progress, cooldowns so it never repeats itself, reduced-motion and low-power fallbacks.

## Behaviour that makes it feel alive
- **Always on, never needy:** breathing, blinks and idles run while visible; pause when off-screen.
- **Reacts to the user:** looks at what was tapped (eyes lead, head follows), flinches at errors, leans toward progress, sleeps after inactivity and startles awake.
- **Remembers:** streaks, last celebration, mood carry over; it greets differently after a long absence.
- **Tiers:** tick (counter bump), small win (hop, nod), weekly (power-up 2-4 s), milestone (full transformation 5-8 s, first time only full length).
- **Sizes:** 20-25% of screen width everyday, about 33% centred for celebrations, up to 55% at a climax (`../timing.md`). Headroom so jumps never clip.
- **Never blocks:** tap to skip after first view; never covers the action the user needs.

## Performance
Keep the character file small (vertices under ~5,000), one Rive instance per screen, effects on the GPU (Skia/shaders), particle counts scaled to the device, 60/120 Hz with a low-end mode (fewer particles, no blur). Lazy-load the runtime.

## Quality bar before shipping
Every move passes the critique checklist and the analyzer; frame strips compared to the reference (top-app mascot fluidity) at real size on a real device; flashes within 3 per second; reduced-motion version; a person outside the team watches it and says it feels alive, not childish or slow. Log what they say in `learnings/`.

## Reference build: a paper fox mascot in a React Native app
- One constant holds the artboard size (1200 x 1520) and anchor points (feet, body centre); the Rive view and the effects overlay both use it, with the same Contain + bottom-centre fit maths.
- Effects fire on the Rive file's own cue triggers (pop -> paper burst + ring, glow -> lantern glow, whoosh -> dust, fold -> paper flutter), so they land on the exact frame; haptics on the same frames.
- Paper confetti physics: 14 seeded pieces, launch 900-1600 units/s mostly upward, drag 1.6/s, gravity 1400 units/s^2, flutter 18-48 units at 1.5-3 Hz, flip (scaleX = cos) 1-3.5/s, spin 180-600 deg/s, life 1.5 s with the last 35% fading.
- Glow: a radial gradient (no hard-edged layered circles), fade up 0.42 s, breathe, fade out 0.9 s; the only effect kept with Reduce Motion.
- Arrival: squash 0.82 from the feet, spring to 1 (stiffness 260, damping 11), volume kept.
- Verified with a web preview that runs the same maths on the real .riv and listens to the same cues.
