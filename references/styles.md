# Style library: look + motion

A style is four look dials - SHAPE, COLOUR, LINE, TEXTURE - plus a MOTION rule. Mixing styles means
mixing dials. Describe styles by technique, never by naming living artists. Rule for any style:
one clear action and one camera move per shot (effects_collins).

| Style | Shape | Colour | Line | Texture | Motion |
|---|---|---|---|---|---|
| cutout (paper) | flat, cut edges | 5-7 posterised | none | paper grain, drop shadow | 12 fps steps, 1 px jitter per step |
| riso | flat | 2 fluorescent inks (pink, blue) | none | halftone, misregistration, grain | 12 fps, the pink plate drifts out of register |
| halftone (pop) | flat, bold | flat fills | bold outline | dots | 12 fps |
| cel (anime/cartoon) | clean | flat + one shadow band | ink outline | none | on twos (12 fps), smears on fast moves, held anticipations |
| watercolor | soft | many, washed | none | bleed, pooled edges, paper | edges boil every 3 frames |
| noir | hard | black/white/one grey | none | grain, vignette | smooth, slow light sweeps |
| neon | lines | glowing on black | glow | flicker | smooth, flicker |
| lineart | outline only | ink | variable width | none | line boil on twos |
| pixel | blocky | 8-16 palette | none | none | 8-12 fps, snap to pixels |
| clay | rounded | soft shading | none | fingerprints, soft highlight | 12 fps stop-motion jitter |

`tools/stylize.py frames/ --style all --out styles/ --sheet styles.png` renders any animation in every
style with its motion rule (frames are held for the style's step, so cut-out and cel move on twos);
override dials with `--colours --line --grain --step`. Use `tools/art_qc.py` on a styled frame before
committing to a look.

Anti-plastic (the "AI gloss" look): it comes from soft gradients everywhere, specular highlights and
no line or texture. Fix with a clear light and flat shapes, real line, grain, and fewer highlights;
art_qc's plastic check measures it.
