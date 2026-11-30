# Proven patterns from apps and videos

Effects and transitions that huge audiences have used and rated for years. Each entry is the *structure and timing* as observed, in our own words; build your own version with your own art. Numbers are approximate starting points: study the real thing frame by frame (`study.md`) before relying on them, and log what you measure.

## App micro-moments
| Pattern | Seen in | Structure | Why it works |
|---------|---------|-----------|--------------|
| **Like burst** | social apps (heart/like buttons) | icon shrinks slightly on press -> pops past full size with a ring that expands and fades -> a few dots burst outward -> settles; ~0.6-0.8 s total; colour flips at the pop | instant, rewarding, tiny; one tap = one burst |
| **Double-tap heart** | photo apps | large heart scales in over the photo with overshoot, holds ~0.3 s, fades/flies up; light haptic | feedback where the finger is |
| **Pull to refresh** | most feed apps | rubber-band resistance, indicator rotates with pull distance, snaps to a spinner at threshold, springs back | the gesture drives the animation |
| **Success check** | payment and checkout flows | circle draws or fills -> check stroke draws (~300-400 ms) -> small scale pop + success haptic -> brief hold before moving on | certainty; the hold lets it register |
| **Rings closing** | fitness trackers | ring fills along its arc with ease-out; on completion a sparkle burst and the ring spins once; big milestone gets a full-screen celebration | progress you can see; the completion moment is tiered |
| **Island / pill morph** | system status areas | one shape morphs (size, corner radius) between states with a spring; content cross-fades inside | continuity: one object changes, never swaps |
| **App open zoom** | phone home screens | the icon expands into the app with a spring from its position; closing reverses into the icon | spatial memory |
| **Container transform** | Material apps | a card grows into the full screen it represents, shared elements stay put | the tapped thing becomes the next screen |
| **Streak flame / milestone** | language apps | hush, number rolls, mascot transforms, payoff row fills (see `beats.md`) | earned, tiered, rare |
| **Confetti** | many apps | burst from a point or fall from the top, physics + spin + flutter, 1.5-3 s | joyful, but see the caution below |
| **Skeleton shimmer** | content apps | grey blocks with a highlight sweep ~1.2-1.6 s loop | perceived speed |
| **Sticker / emoji reactions** | messaging apps (Lottie stickers) | short looping character animations, 1-3 s, 60 fps, small files | expressive, cheap |

**Caution, also learned from users and regulators:** a trading app removed its confetti after criticism that it made risky trades feel like games. Celebrate the user's real progress, never risky or financial actions.

## Video transitions and effects
| Pattern | Seen in | Structure |
|---------|---------|-----------|
| **Match cut** | films, ads, trailers | a shape or motion in shot A continues as a similar shape or motion in shot B |
| **Whip pan** | vlogs, music videos | fast camera swing with motion blur out of A, into B in the same direction, 6-10 frames each side |
| **Speed ramp** | action edits, sports | normal -> slow at the key moment -> fast out; ramps eased, not cut |
| **Zoom punch-in** | creator videos | quick 10-20% scale-in on a key word or reaction, 3-6 frames, often with a sound hit |
| **J-cut / L-cut** | documentaries, podcasts | sound of the next shot starts before the picture (J) or continues after (L); smooths every cut |
| **Kinetic captions** | short-form video | words pop in on the beat of speech, key words coloured/scaled, 2-4 words on screen at a time |
| **Light leak / flash transition** | music videos, promos | a bright warm flash bridges two shots, 4-8 frames |
| **Mask reveal** | product films, logo reveals | an object passing the camera wipes to the next shot |
| **Parallax photo (2.5D)** | documentaries, explainers | a still split into layers, slow camera push with depth |
| **Explainer motion** | educational channels with flat vector style | simple shapes with strong ease-out, constant gentle motion, staggered builds, music-synced cuts |
| **Product orbit** | tech product videos | slow continuous rotation with eased starts, macro close-ups, light sweeps across materials |

## How to use this library
1. Pick the pattern by job (feedback, progress, celebration, transition), not by looks.
2. Study the original yourself (frame-step it with `tools/study_video.py` on footage you're allowed to use) and write a study sheet; fix the numbers here if they're off.
3. Rebuild it with your own art, brand colour and character, at the tier the moment deserves.
4. Test it with real people; log what they say in `learnings/`.
