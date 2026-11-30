# Rive: workflow and pitfalls

## Interpolation per track

Rive keys have Hold, Linear, Cubic (custom bezier, default .42,0,.58,1), Cubic Value and Elastic.

| Track type | Use |
|------------|-----|
| Sparse pose keys (6-20 frames apart) | Cubic, with custom curves where needed: launch ease-out (.2,.7,.4,1), fall ease-in (.55,0,.85,.45) |
| Dense baked keys (2-5 frames apart) | Linear. Cubic on every key stops the motion at each key and stutters. Better: delete in-betweens and re-key as poses. |
| Alternating extremes (wiggle, wave) | Cubic (eases at each extreme, like a pendulum) |
| Opacity swaps, silhouette flicker, flash frames | Hold (the only place for it) |
| Settle after impact | Elastic, or 2-3 cubic keys of decreasing overshoot |

Set Cubic as the default ("Set as default" under the curve) so new keys aren't Hold. Check the animation's time settings: **Quantize must be off** (when on, playback steps at the timeline fps). The key-snap fps only affects where keys can be placed; the runtime still interpolates between keys at the display rate, so 60 fps snapping is about precise key placement (short squashes need it), not smoothness.

## Re-keying a stiff move (pose to pose)

1. Read the existing keys' values at each frame.
2. Delete in-between keys, keeping only story poses (put the playhead on the key, right-click it, "Delete Keys at Playhead": removes only that property's key).
3. Set values at the playhead by selecting the object in the hierarchy, then typing in the field (creates a key).
4. Give each key its curve: the curve text (e.g. ".42, 0, .58, 1") is editable.
5. Offset children: marquee the child rows starting just right of frame 0 (to leave the rest keys), drag one selected key 3-8 frames later; all selected keys move.
6. Test in the runtime, not only the editor.

## Structure

- Root group pivot at the feet (or a root bone) so scale squashes from the ground.
- Separate layers in the state machine: body moves, face (eyes/mouth/visemes), breathing, blink, idle variants, mood. Layers run in parallel; on conflicts the lower layer in the list wins.
- Inputs: Trigger for one-shots, Boolean for persistent states, Number for blends (1D: 0 idle, 50 walk, 100 run; 2D for look direction). Prefer data binding (view model) in new files.
- Transitions: set a duration (0.1-0.2 s gestures, 0.25-0.4 s moods); default 0 snaps. Use exit time for one-shots that must finish; allow exit during transition for interruptible moves.
- Blinks as a reusable timeline triggered from any layer.
- Name inputs by scope so layers never fight over the same property.
- Events on timeline frames fire sounds and haptics frame-synced.

## Art and headroom

- Leave headroom inside the artboard (or make the artboard taller and move the origin) so jumps and stretches don't clip at the view edge.
- Lighting baked into the file: a gradient rectangle clipped by the character group. Masks (beta) may not render in runtimes; Clip does.
- Keep vertex counts reasonable (a main character under ~5,000) and hide unused layers.

## Testing in the web runtime

```js
const r = new rive.Rive({ src, canvas, stateMachines: 'Main', autoplay: true, autoBind: true,
  onLoad: () => { r.resizeDrawingSurfaceToCanvas(); window.VM = r.viewModelInstance; } });
VM.trigger('hop').trigger();   // fire a view-model trigger
```

Capture frames every 50-70 ms with a headless browser and run `tools/analyze_motion.py`. `r.scrub()` may not pose a state-machine-driven rig; test through triggers.

## Driving the Rive desktop editor by remote clicks (agents)

- Clicks, typing into fields and Ctrl+A inside fields work; canvas/timeline keyboard shortcuts (Delete, Space, Ctrl+X) may not reach the canvas. Use right-click menus instead.
- Select every key of an animation: marquee the "All Keys" row from right to left.
- Save dialog: click the file name field, Ctrl+A, type the name (otherwise it appends).
- Export: menu > Export > For Runtime.

## Integrating

- Web: `@rive-app/canvas` (or webgl2 for heavy files). React Native: `@rive-app/react-native` (the older `rive-react-native` is deprecated). Fit Contain, align bottom-centre for characters standing on something.
- Lazy-load the runtime and the file; preload the WASM.
