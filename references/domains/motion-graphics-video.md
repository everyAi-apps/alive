# Motion graphics, explainers, social video, logo reveals

## Rhythm
- Cut or change something every 1-3 s on social; explainers 3-5 s per idea.
- Time motion to music: find the BPM; at 120 BPM a beat is 0.5 s (15 frames at 30 fps). Hits land on beats; anticipation starts a few frames before.
- Hold important text long enough to read twice: ~0.3 s per word + 0.5 s.

## Easing
Default to custom eases, never linear for objects that start or stop. Strong ease-out (fast in, long settle) feels modern; overshoot 5-10% for playful brands; exponential ease for "snap" transitions.

## Patterns
- **Logo reveal:** build (shapes assemble or draw on 0.6-1.2 s) -> lock-up hold 1-2 s -> tagline 0.3 s later. One flourish, not five.
- **Kinetic type:** see `typography.md`.
- **Transitions:** match cuts (shape continues into the next scene), whip pans with motion blur, masks/wipes following the action direction; keep direction consistent through a sequence.
- **Character explainers:** limited animation is fine (on twos), but keep a breathing hold and blinking; lip-sync to the voiceover.
- **Camera:** slow push-ins (2-5% scale over a shot) keep stills alive; parallax layers at different speeds.
- **Motion blur:** on in video (180-degree shutter equivalent), off for pixel-crisp UI captures.

## Delivery
Vertical 9:16 for shorts; safe areas for captions and platform buttons; 30 fps for most social, 60 fps for UI/game capture; render each scene separately and concat.
