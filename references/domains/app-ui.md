# App UI motion (iOS, Android, React Native, Flutter)

Motion in apps explains change: where something came from, where it went, what caused it. It must feel fast and never block.

## Durations
| Change | Duration |
|--------|----------|
| Press feedback (scale/opacity) | 50-100 ms in, release with a spring |
| Small state change (toggle, checkbox, icon morph) | 100-200 ms |
| Element enter/exit, expand/collapse | 200-300 ms |
| Screen / sheet transition | 300-450 ms |
| Large expressive move, onboarding hero | 450-700 ms |
| Celebration / reward | earned: 0.8-8 s by tier (`../timing.md`), skippable |
Exits are ~20-30% shorter than entrances. Larger distance = slightly longer. Phones faster than tablets.

## Easing
Entrances decelerate (ease-out, Material emphasized decelerate), exits accelerate (ease-in), moves within the screen use standard ease-in-out. Prefer springs for anything the finger touches: they keep the gesture's velocity and can be interrupted (Apple duration+bounce, Reanimated/Motion stiffness+damping; `../motion-systems.md`).

## Patterns
- **Gesture-driven:** the element tracks the finger 1:1, then releases into a spring using the finger's velocity. Rubber-band at edges (resistance ~0.55 of the overdrag).
- **Shared element / container transform:** the tapped item becomes the next screen; keep one continuous object.
- **Stagger:** list items 30-50 ms apart, max ~6-8 staggered then the rest together.
- **Feedback states:** pressed (scale 0.96-0.98), disabled, loading (skeleton shimmer 1.2-1.6 s loop), success (check draw 300-400 ms + light haptic), error (shake 3 oscillations, 6-8 px, ~400 ms + error haptic).
- **Empty states and loading:** a small looping character or illustration; loop seams invisible; no loop faster than 1 s.
- **Numbers:** count up with ease-out over 400-800 ms; odometer for milestones.
- **Haptics:** light on selection, medium on success, heavy only on big moments; pair with the frame of contact.
- **Mascots in apps:** 20-25% of screen width everyday; Rive or Lottie for vector characters; idle must be cheap (pause when off-screen).

## Performance
Animate transform and opacity on the UI/native thread (Reanimated worklets, Core Animation, RenderThread). Avoid animating layout/size of many views. Target 60/120 Hz; drop decorative motion on low-end devices.

## Don't
Animate on every scroll pixel, delay the user for decoration, use bounce on serious flows (payments, errors), or animate more than one focal thing at once.
