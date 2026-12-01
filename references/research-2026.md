# Research radar (Dec 2026): what is new in animation, games and VFX, and what Alive took from it

Checked: SIGGRAPH 2025 and SIGGRAPH Asia 2025 paper lists, NVIDIA's SIGGRAPH 2025 research, the
Awesome-2D-Animation list (2024-2026), GDC motion matching talks and 2026 write-ups, Gaussian
splatting in production (Union VFX, Volinga), and the Lottie/Rive state of play. Code status as
published by the authors; "classical" = works without a large neural network.

## Built into Alive 1.3 (classical cores, run anywhere)
| Idea (source) | Alive tool |
|---|---|
| Inertialization / dead blending (Bollo GDC 2016-18, Holden 2023); pose-matched entry from motion matching (Clavet GDC 2016; Holden's open reference; GPU motion matching write-up 2026) | `tools/inertialize.py`, `engine/inertia.js` |
| Inbetweening (ToonCrafter 2024, TPS line inbetweening AAAI 2025, LayerInbetween SIGGRAPH 2026): flow-based core with shape-level matching for flat art and occlusion-aware mixing | `tools/inbetween.py` |
| Substepped secondary dynamics (XPBD "Small Steps", Macklin et al. 2019) | `tools/secondary.py` |
| Contact-aware kinematic retargeting (Kinematic Motion Retargeting for Contact-Rich Manipulations, SIGGRAPH 2025) and engine foot-planting pains | `tools/retarget.py` ground pinning, slide removal, head clearance |
| Onset detection that survives masking (SuperFlux, Boeck and Widmer 2013) | `tools/audio_sync.py` |
| dotLottie 2 state machines (LottieFiles, 2025) | `tools/beats.py` |

## Worth watching (neural; use through their own open code when it fits)
- **AnyTop** (SIGGRAPH 2025, code): diffusion that animates skeletons of any topology - text-to-motion for non-humans (a fox, a bird).
- **From Rigging to Waving** (SIGGRAPH Asia 2025, code): 3D-guided diffusion animating hand-drawn characters from a rig.
- **FlexiAct** (SIGGRAPH 2025, code): action transfer from a reference video onto another subject.
- **ToonComposer / LayerAnimate / FlipSketch** (2025, code): generative keyframe filling, layer-level control, text-guided sketch animation.
- **LottieGPT** (CVPR 2026, code): autoregressive generation of Lottie vector animation from text - pairs with lottie_slim and critic.
- **PARC / ADD** (NVIDIA, SIGGRAPH 2025): physics-based characters learning agile motion; adversarial differential discriminators for motion imitation.
- **Learned motion matching** (Ubisoft La Forge): the motion database compressed into small networks (590 MB -> 8.5 MB).
- **4D Gaussian splats** in production (Union VFX relightable crowds, Volinga 4D splats in Unreal, 2026): captured performances as splats; not for flat 2D mascots yet.
- Simulation solvers (SIGGRAPH 2025: Gaussian Fluids, Adaptive Phase-Field-FLIP, JGS2, StiffGIPC): real-time-friendly fluids and elastics - source of better smoke, splash and jelly effects for fx.js.

## Next for Alive from this list
1. Two-bone IK with contact (legs with knees that keep feet planted while the hips move).
2. Pose estimation from live video (body keypoints -> joint angles) feeding retarget.py: copy a dance onto any mascot.
3. A small motion-matching controller for app mascots (pick the next clip segment from the DNA library by the app's state and the current pose).
4. Optional bridges: AnyTop for non-human text-to-motion, ToonCrafter/LayerInbetween for hard inbetweens, LaMa for clean plates, Depth Anything V2 for depth - all run locally by the user, outputs fed into Alive's tools.
