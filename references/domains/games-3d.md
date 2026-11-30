# 3D games (Unity, Unreal, Godot)

## Systems
- **State machines + blend spaces:** locomotion blended by speed and direction (1D/2D blend spaces); additive layers for breathing, aiming, hit reactions.
- **Root motion vs in-place:** root motion for precise moves (attacks, vaults); in-place + code velocity for responsive locomotion. Match animation speed to movement speed to avoid foot sliding.
- **IK:** foot IK to plant feet on slopes and stairs; look-at IK for head/eyes; hand IK for props.
- **Procedural layers:** springs on hair, tails, antennae, cloth-lite; lean into turns (bank angle from angular velocity); breathing additive; recoil as an additive spring.
- **Motion matching:** pick the best frame from a large mocap database each tick to match desired trajectory (Ubisoft, GDC 2016); great realism, needs lots of data.
- **Procedural animation from few keys:** a handful of poses blended by physics-like rules can produce full locomotion (Overgrowth, GDC 2014).
- **Transitions:** 0.1-0.25 s crossfades; inertialization (blend out the old pose's velocity) for snappy transitions without pops.

## Feel
- Input-to-motion latency under ~100 ms; start turns immediately with upper body, feet catch up.
- Weight: acceleration and deceleration curves on the character controller matter as much as the clips.
- Camera: follows with a damped spring (lag 0.1-0.3 s), leads slightly in the move direction, adds small shake/FOV kick on impacts.
- Hit reactions: additive flinch + hit-stop 50-120 ms + camera kick; ragdoll blend for deaths.

## Readability
Telegraph enemy attacks (anticipation 300-800 ms with a visual tell), keep the player's own attacks fast; silhouettes and VFX colour hierarchy (see `../game-feel.md`).
