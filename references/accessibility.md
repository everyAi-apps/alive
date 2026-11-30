# Accessibility and safety

Big celebrations flash, shake and spin. Some people get migraines, nausea or seizures from that. Build the safe version in from the start.

- **Flashes:** no more than three flashes in any one second (WCAG 2.3.1, "Three Flashes or Below Threshold"). A transformation's flash frame is one flash; a silhouette flicker that alternates bright and dark counts every bright frame, so keep flickers low-contrast or below three per second, or tint rather than flash to white.
- **Avoid saturated red flashes** entirely.
- **Reduced motion:** honour the platform setting (`prefers-reduced-motion`, iOS Reduce Motion, Android remove animations). Replace shake, spins, parallax and large zooms with fades and small scale changes; keep the reward itself and its sound/haptic.
- **Vestibular triggers:** large camera moves, zoom-throughs and full-screen spins; keep them short and optional.
- **Skippable:** long sequences can be skipped by a tap after the first view; never block the user for more than a few seconds.
- **Don't carry meaning only in motion:** the reward text or number stays on screen.
- **Sound and haptics** follow the device's silent and haptics settings.
