# 2D games (sprites, pixel art, skeletal 2D)

## Frame budgets (sprite animation at 12-15 fps of drawings, game at 60 fps)
| Action | Drawings | Notes |
|--------|----------|-------|
| Idle (breathing) | 4-8 | loop 0.6-1.2 s; offset hair/cloth by 1 frame |
| Walk | 6-8 | per full cycle; contact, down, passing, up |
| Run | 6-8 | one foot always off the ground at some point; lean forward |
| Jump | 3 parts | takeoff (1-2), rising/apex loop (1-2), falling loop (1-2), land (1-2) |
| Attack | 3-6 | windup 1-2 frames, strike 1 frame (with smear), recovery 2-3 frames |
| Hit / hurt | 1-3 | plus hit-stop and flash white 1-2 frames |
| Death | 6-12 | readable silhouette, settles |

## Rules
- **Responsiveness:** player input changes the pose on the next frame. Put anticipation inside the action (squash frame while leaving the ground), not before it.
- **Readability:** silhouettes distinct per state; strongest pose on the hit frame; smear frame for speed.
- **Pixel art:** animate on whole pixels; avoid sub-pixel jitter; use 1-pixel secondary motion (hair, scarf) for life; palette swaps for flashes.
- **Juice:** hit-stop 3-8 frames, screen shake on big hits only (decaying, 4-10 px), dust on land, flash on damage, knockback, sound on contact frame. See "Juice it or lose it" and "The Art of Screenshake" (sources).
- **Feel of jumping:** fall faster than rise (gravity 1.5-2.5x when falling), coyote time ~100 ms, jump buffering ~100 ms, variable jump height on release.
- **Skeletal 2D** (Spine, DragonBones, Godot Skeleton2D, Rive): mesh deformation for squash; IK for feet; blend between states in 0.05-0.15 s.

## State machine
idle <-> walk <-> run by speed; jump/fall by vertical velocity; attacks interrupt with cancel windows; hurt overrides everything.
