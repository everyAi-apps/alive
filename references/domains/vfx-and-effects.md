# Effects animation (VFX): fire, water, smoke, magic, impacts

Effects are characters too: they anticipate, act and dissipate.

## Shape of every effect
**Anticipation** (gather, 10-20% of the time) -> **burst/peak** (fast, 1-4 frames to the biggest shape) -> **dissipation** (long, 50-70% of the time, slowing, breaking into smaller pieces, fading). Big to small, fast to slow, bright to dark.

## Elements
| Element | Motion |
|---------|--------|
| Fire | rises, licks in S-curves, tips break off and vanish; loops of 8-16 drawings; never symmetric |
| Smoke / dust | billows out fast then drifts slowly, expands as it fades; lingers |
| Water splash | crown rises, droplets on arcs (gravity), splash falls back; ripples expand and fade |
| Electricity / magic | snappy, hold-and-jump (stepped is right here), branches flicker 1-2 frames |
| Explosion | flash frame -> fireball expands with ease-out -> smoke takes over -> debris on arcs -> dust settles |
| Sparkles / stars | pop in scale 0 -> 1.2 -> 1 in 6-8 frames, twinkle, fade; staggered |
| Shockwave ring | expands with strong ease-out, thins and fades over 10-20 frames |
| Trails / smears | follow the arc; vanish on impact |

## Particles
Emit in a burst with random speed (+/-30%), size and rotation; gravity and drag; colour over life (hot to cool); size over life (grow then shrink); 8-40 particles for UI, more for games; always randomize so no two bursts match.

## Stretch along motion
For anything flying (coins, sparks, projectiles), stretch along the velocity: ease the stretch toward its target each frame (`s += (target - s) * (1 - exp(-22*dt))`), use a soft cap (`1 + 0.4*tanh(speed/2200)`), and rotate the stretch axis the short way round. Hard caps and instant switches look frozen or jumpy.

## Style
Shape language matches the art: hard-edged cel shapes for anime/cartoon styles, soft gradients for realism, flat geometric shapes for UI. Colour hierarchy: the most important effect is the brightest and most saturated.

## Real-time tech (apps, web, games)
| Need | Tool |
|------|------|
| Particles in React Native | Skia (`@shopify/react-native-skia`) with Reanimated-driven values; or Lottie for pre-made bursts |
| Glow, bloom, light rays, dissolve, ripple | Shaders: Skia RuntimeEffect (SkSL), WebGL/GLSL, Godot/Unity shaders; additive blending for light |
| Web particles | canvas 2D for <500 particles, WebGL beyond; pause when off-screen |
| Sprite-sheet effects (games) | 8-16 frame flipbooks, often on twos, additive blending |
| Rive | effects inside the file (shapes, clipping, blend modes) for character-bound effects; app-side particles for screen-wide ones |

Shader tricks worth knowing: noise-scrolled masks for fire/smoke; radial gradients with a moving threshold for shockwaves and dissolves; a sweeping highlight band for "shine" on badges; chromatic offset only for 1-2 frames on impact.
