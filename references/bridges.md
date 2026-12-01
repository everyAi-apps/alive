# Optional local bridges (big models, your computer, your choice)

Alive's tools run anywhere with numpy, Pillow and OpenCV. Some jobs are better with a large research
model. None of these are required, none are bundled, and all of them run on your own machine: no
upload. Check each project's licence before shipping its output commercially.

| Job | Bridge | How it plugs in | Licence notes |
|---|---|---|---|
| Act a motion out on camera | MediaPipe Pose (Google) | `tools/pose_video.py --video` (built in when `pip install mediapipe`) | Apache-2.0 |
| Same, higher accuracy / multi-person | RTMPose (OpenMMLab), Apple Vision, ML Kit | run it, save keypoints JSON, `tools/pose_video.py --keypoints` | Apache-2.0 / platform terms |
| Text to motion for non-human bodies (quadrupeds, birds, dragons) | AnyTop (SIGGRAPH 2025) | export its joint rotations per frame, map joints to rig parts, then `tools/dna.py`-style keys via `alive_core.write_keys` | research code: check |
| Hard inbetweens (turns, new parts appearing) | ToonCrafter, LayerInbetween (SIGGRAPH 2026), TPS line inbetweening | try `tools/inbetween.py` first; when it reports disagreement above ~3 px, generate that gap with the model and run `tools/art_qc.py` on the result | research / non-commercial in places |
| Clean plates (remove the subject from a photo before moving it) | LaMa, MI-GAN | use the inpainted plate as the background layer and the cut-out as `--mask` in `tools/animate_photo.py` | Apache-2.0 / MIT |
| Depth for parallax | Depth Anything V2 (small is Apache-2.0) | save a 16-bit depth PNG, pass `--depth` to `tools/animate_photo.py` | small: Apache-2.0; larger: non-commercial |
| Learned motion matching | Holden et al. 2020 (Ubisoft La Forge) | `tools/dna_match.py` is the classical version; a learned decompressor only pays off past thousands of clips | paper |

Rule of thumb: try the built-in tool, read its report, reach for a bridge only for the frames the
report flags. Keep the model's output inside the same checks (critic.py, art_qc.py) as hand work.
