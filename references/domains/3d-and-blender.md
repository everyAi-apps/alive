# 3D animation (Blender, Maya, and similar)

## Workflow
1. Reference: film yourself or find real footage; thumbnail the key poses.
2. Blocking: key poses on stepped/constant interpolation (Blender: Interpolation Mode Constant), timed to audio.
3. Breakdowns: add in-between poses that define arcs and spacing.
4. Spline: switch to Bezier; fix the curves in the Graph Editor (clean tangents, no wobbles, no flat-lined accidental holds).
5. Overlap: offset curves of children by a few frames (Dope Sheet), add follow-through.
6. Polish: face, fingers, eyes, contact points (no sliding, no intersecting).

## Rig and tools
- Root/COG controls for squash/stretch; IK/FK switching for limbs; constraints set up before polish.
- Graph Editor shows spacing: steep = fast, flat = slow. Check arcs with motion paths.
- NLA/action layers for reusable cycles; drivers and modifiers (noise, cycles) for procedural layers.
- Grease Pencil for 2D in 3D, smears and effects; preview on twos when stylised.

## Rendering motion
Motion blur on for realism (shutter 0.5), off or stylised for 2D looks; check silhouettes from the camera, not the viewport.

## Open learning
Blender Studio's open movies and courses (CC BY) provide production rigs and shot files to study (`../open-source.md`).
