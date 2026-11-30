# Vector craft: rig-ready drawings that animate with ease

The best animated characters are drawn *for* animation: simple, layered, with pivots where joints are.

## From original art to vectors
1. Start from the best original (sketch, painting, AI concept, sticker). Decide what is identity (must keep) vs noise (can simplify).
2. Trace by shapes, not by pixels: block the big masses first, then facets/shading, then face. Aim for the fewest shapes that keep the identity.
3. Snap to the style lock palette; no new colours.
4. Clean geometry: closed paths, no stray points, consistent corner rounding, integer-ish coordinates, shapes that overlap (no hairline gaps between parts).

## Build for the rig
- **One group per moving part,** named clearly: `root (feet pivot) > body > head > ears, face (eyes, brows, mouth)`, `arms`, `legs`, `tail` (segments for bending).
- **Pivots at joints:** ear base, tail base, neck, shoulders, hips, feet. Put the root pivot at the contact point so squash/stretch reads.
- **Overlap at joints:** extend each part under its neighbour so rotation never shows a gap.
- **Face as swappable states:** eyes open/closed/happy/sad, mouths for emotions and visemes, each a separate shape in the same group.
- **Shading as its own layer** clipped to the body, so light can animate (power-ups) without redrawing.
- **Forms and costumes:** same skeleton, swapped parts; keep part names identical so animations carry over.
- **Size budget:** under ~5,000 vertices for a main character; reuse shapes.

## Physics-ready parts
- Tails, ears, hair, cloth, paper flaps: split into 2-5 segments with pivots, so springs or bone chains can bend them (`../secondary-motion.md`, `../domains/procedural-and-physics.md`).
- Paper/origami: hinge on crease lines (pivots on edges), allow flutter (high-frequency, low-amplitude springs), crumple and unfold as staged shape swaps.
- Soft bodies (cheeks, belly, blob characters): mesh deformation or scale from a local pivot, driven by impact springs.

## SVG hygiene for Rive / Lottie / web
- IDs and group names meaningful; transforms applied (no nested scale weirdness); no clip paths or filters the target runtime doesn't support (check first); flat fills preferred; gradients only where the style uses them.
- Import into Rive with flat fills; rebuild gradients/lighting in Rive if needed (clip-based lighting works in runtimes; masks may not).

## Improve the drawing as you animate
When a pose looks wrong in motion, fix the drawing (better overlap, extra facet, cleaner silhouette) in the master file, update the style lock if the rule changes, and log it in `learnings/`.
