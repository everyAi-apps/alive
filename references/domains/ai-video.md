# AI-generated video and animation (text/image-to-video models)

The same principles decide whether generated motion looks alive; you just direct them with words and reference frames.

## Prompting motion
- Describe **one action per shot** with timing words: "crouches, then springs up, hangs at the top, lands with a squash and a small bounce".
- Name the **camera** separately (static, slow push-in, tracking left) and keep it simple; most failures come from asking for too much camera and character motion at once.
- Ask for **follow-through** explicitly (ears and tail swing after she stops, cape settles).
- Give **weight and material** ("light paper fox", "heavy clay troll").
- Use **start and end frames** (keyframes) when the model supports them; that is pose-to-pose for AI.
- Keep shots short (3-6 s) and cut; stitch beats in the edit.

## Consistency
Lock the character with reference images and a style description reused in every prompt; keep the same lighting description; fix the seed when iterating timing.

## Review with the same checks
Frame-strip every clip and run the critique: anticipation, arcs, no morphing of the silhouette, no foot sliding, consistent volume, readable key pose. Reject clips that wobble or melt; regenerate rather than rescue.

## Ethics
Don't prompt for real people's likeness or copyrighted characters; credit and licence any reference footage.
