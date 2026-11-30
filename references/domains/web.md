# Websites and web apps

## Tools
CSS transitions/animations and the Web Animations API for simple states; View Transitions API for page and state transitions; GSAP (timelines, ScrollTrigger) or Motion (springs, layout animations) for choreography; Rive/Lottie for illustrated characters; Three.js/WebGL for 3D; canvas for particles.

## Performance rules
- Animate `transform` and `opacity` (compositor-only). Avoid animating `width/height/top/left`, box-shadow blur and filters on large areas; fake them with transforms or pseudo-elements.
- `will-change` only on elements about to animate; remove after.
- Pause loops when off-screen (IntersectionObserver) or the tab is hidden.
- Lazy-load heavy runtimes (Rive WASM, Lottie, Three.js) below the fold.
- Keep main-thread JS per frame under ~4 ms; prefer CSS/WAAPI for simple motion so it runs off the main thread.

## Patterns
- **Hero entrance:** headline words or lines stagger 40-80 ms, rise 12-24 px with ease-out over 500-800 ms; one hero motion, not five.
- **Scroll-driven:** reveal on enter (fade + 16-32 px rise, 400-600 ms, once); parallax depth 0.1-0.3x; scrubbed sequences pinned with ScrollTrigger or CSS scroll-driven animations; never hijack scroll speed.
- **Hover/press:** 150-200 ms ease-out; lift 2-4 px or scale 1.02; press 0.98.
- **Page transitions:** 250-400 ms; cross-fade plus a shared element (View Transitions).
- **Cursor and magnetic effects:** subtle (pull 10-20% of distance), only on desktop pointers.
- **Loading:** skeletons over spinners; progress that moves at least every 100 ms.
- **Mascots and illustrations:** respond to the cursor (look-at with eyes leading), idle when untouched, celebrate on conversion.

## Accessibility
Honour `prefers-reduced-motion` (replace movement with opacity), no auto-playing motion longer than 5 s without a pause control (WCAG 2.2.2), no more than 3 flashes per second, keep focus states visible during transitions.
