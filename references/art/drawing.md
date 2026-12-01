# Drawing kit: draw like a good illustrator, then check it

## Fundamentals (check every drawing)
1. **Construction**: build from simple volumes (sphere head, bean body), then refine.
2. **Shape language**: circles read friendly, squares sturdy, triangles energetic or sharp. Pick one lead shape per character.
3. **Silhouette**: fill it black; the pose must still read. Limbs outside the body, not in front of it.
4. **Small size**: it must survive at 40 px (icons, list rows). Thin bits vanish first.
5. **Line weight**: thicker outside and where things overlap or sit in shadow; thinner inside and in light.
6. **One light**: decide where it comes from; every shadow agrees.
7. **Value before colour**: it must read in grey alone (squint test).
8. **Palette roles**: base, shadow, highlight, accent; 3-7 colours.
9. **Composition**: the strongest contrast where you want the eye; rule of thirds as a starting point.
10. **Appeal**: clear, simple, a little asymmetry; big-medium-small proportions.

## Recipes as code
- Flat vector and posterised looks: `tools/stylize.py` (cutout, cel, halftone, riso, pixel...).
- Rig-ready vectors from a picture: `tools/auto_rig.py` (parts, pivots, polygons); see `vector-craft.md`.
- Image model art: write prompts by technique (shape, colour, line, texture), give a reference image for
  consistency, ask for a plain chroma background, wide margins and nothing cut off; generate sheets in a
  grid and keep the scale fixed (see the Iwe sprite pipeline in `pipeline.md`).

## The loop
draw -> `tools/art_qc.py drawing.png --out qc/` (silhouette, 64/40/24 px, squint value, palette, plastic,
focus) -> fix the first failing check -> repeat until 100. For animation frames also run
`tools/style_check.py` against the style lock so frames don't drift.
