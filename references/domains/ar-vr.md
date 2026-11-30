# AR and VR motion

- Never move the user's camera without their input; no artificial acceleration, bobbing or roll (motion sickness). Use teleport or snap turns (30-45 degree steps) as options.
- World-locked content over head-locked; UI follows the head lazily (spring with ~0.3-0.5 s lag) if it must follow.
- Characters and objects: real-world scale and timing (gravity at 9.8 m/s^2 reads as true); contact shadows and grounding matter more than on screens.
- Hands: show hand presence and anticipation of grabs (hover highlight before contact); haptic on contact.
- Keep 72-120 Hz; dropped frames feel physically bad, so simplify animation before lowering frame rate.
- Comfort settings: reduce or disable vection-heavy effects (fast parallax, tunnels, shakes).
