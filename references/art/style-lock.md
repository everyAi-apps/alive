# Style lock: capture an art style and keep it consistent

Every new drawing, pose, form, costume or effect must look like it came from the same hand as the original. Do this before drawing anything new.

## 1. Extract the style from the original (one page, numbers not adjectives)
- **Palette with roles:** every colour as hex with its job (base, shade, deep shade, highlight, accent, eye, mouth, blush, glow) and its share of the image. Run `tools/style_check.py extract original.png` to measure the palette.
- **Shape language:** the dominant shapes (folded triangles and facets, round blobs, long tapered strokes), corner treatment (sharp, rounded radius in px), symmetry rules.
- **Line:** none / outline / inner lines; weight in px at the reference size; colour (darker shade of the fill, never pure black unless the style uses it); taper.
- **Proportions:** head-to-body ratio, eye size and spacing relative to head width, limb length, ear/tail size; measure them.
- **Light:** direction (e.g. top-left key), how shading is drawn (flat facets, cel bands, gradients), rim light, contact shadow.
- **Detail level:** how many facets/shapes per part; what is never drawn (no pupils highlights? no outlines?).
- **Texture/material:** paper, clay, ink, flat; grain amount.
- **Face kit:** eye shapes per emotion, mouth shapes, brows; what changes and what never does.

Save as `style/<name>/STYLE.md` plus a reference sheet image (turnaround front/3-4/side/back, expressions, palette swatches).

## 2. Draw with the lock open
- Build new art from the same parts (copy the original's shapes and modify) rather than redrawing from scratch.
- Use only palette hexes. A new colour needs a role and a reason, and gets added to the lock.
- Match line weight and detail density at the size it will be shown.
- Keep proportions; exaggerate poses, not the design.

## 3. Check before shipping
- `tools/style_check.py check new.svg --lock style/<name>/palette.json` flags off-palette colours, stroke weights outside the lock, and gradients/effects the style forbids.
- Put the new art next to the original at the same size; squint (blur) test: silhouettes and value pattern should match the family.
- A person who knows the character should not be able to tell which piece is new.

## 4. Improve without drifting
Improvements (cleaner shapes, better facets, richer light) go into the lock first, are applied to the original too, and then become the rule. Never let one new drawing silently change the style.

## AI image tools
When generating art with image models: always pass the original as a reference, repeat the locked style description verbatim, specify palette hexes, and redraw the result as clean vectors before it enters the project (generated images drift and can't be rigged).
