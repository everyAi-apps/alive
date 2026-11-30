# Troubleshooting: problems we've actually hit, and the fixes

Each entry: symptom -> cause -> fix. Add new ones through `learnings/` (see SKILL.md). Grouped by area.

## Motion looks wrong

| Symptom | Cause | Fix |
|---------|-------|-----|
| "Stiff", "mechanical", "not fluid like the big app mascots" | Hold/stepped keys, or Quantize on (a coarse key-snap grid only limits key placement) | Cubic for pose keys, Linear for dense keys, Quantize off, 60 fps snapping for precise keys; re-key as poses |
| Speed pulses or stutters after "smoothing" | Ease-in-out applied to every dense key | Linear on dense tracks, or delete in-betweens |
| Character moves like a sticker | No follow-through | Offset children 3-8 frames, or springs |
| Rise stalls mid-air in a hop | Height keyed at the launch-stretch key with ease-out into it | Key height only at take-off, apex and contact (one ease per segment); squash/stretch on its own keys |
| Floaty jump | Same gravity/time up and down, no squash | Ease-out up, ease-in down, fall faster; squash before and after |
| "Too illustrated", "no life" | Swapping finished illustrations, effects moving around a still body | Rig-ready simple shapes; the body itself moves, squashes, changes |
| "Slideshow" transformation | Cross-fading two pictures | Hide the change inside a spin, flash or silhouette flicker; one continuous body |
| Too big / overwhelming | Character filled ~75% of the screen | 20-25% everyday, ~33% celebrations, 55% climax only |
| Ears/limbs fly out wildly | Spring drive too strong | Lower multipliers (e.g. 0.9 -> 0.5), raise damping |
| Head or ears clip at the top of a jump | No headroom in the artboard/view | Taller artboard with origin moved down; measure with the analyzer |
| Tail or arms clip at the sides | Artboard width equals body width | Side margins (about 10% each side) |
| Celebration feels childish | Confetti, squeaky sounds, constant bouncing | One big hit, silence before it, restrained squash (<15%), proud pose, one colour |
| Busy, nothing lands | Everything animates at once | One focal action per beat; hush the rest |

## Rive editor and files

| Symptom | Cause | Fix |
|---------|-------|-----|
| Keyboard shortcuts (Delete, Space, Ctrl+X) do nothing under remote control | Canvas/timeline doesn't receive synthetic shortcuts | Use right-click menus ("Delete Keys at Playhead"), inspector fields, clicks |
| Saved file named `mascot.rivmascot-v8.riv` | Save dialog appends to the selected name | Click the name field, Ctrl+A, type the full name |
| Lighting Mask works in the editor, invisible in the app | Masks (beta) not supported by runtimes | Use Clip with a group as the source |
| A hidden glow disc shows through the clip | Clip source group contained a hidden shape | Clip by the inner body group ([spin]), not the outer group |
| Tail colours flash or the face changes during a power-up | One-shot animation keyed Fill colours / face shapes | Never key fills in one-shot power-ups; remove those keys |
| Web looks double-lit | Lighting baked in the file and also drawn by a canvas pass | Keep one; halve or remove the canvas pass |
| `r.scrub()` doesn't change the pose | State-machine-driven rig in the web runtime | Test with view-model triggers and real-time capture |
| Marketplace/Community opens a browser instead of the editor | Desktop app opens web pages | Use the browser (signed in) to remix, then open in the editor |
| Agent credits run out mid-edit | The Rive Agent spends credits per request | Do edits by hand (clicks, fields); credits are bought by the owner only |
| Character spins backwards a full turn after smoothing keys | A rotation wrap (360 -> 0) that Hold keys used to hide | Make rotation continuous (360 -> 360); also check opacity/visibility toggles |
| Artboard width became a percentage | Clicked the unit toggle next to the field | Click the number; confirm the unit reads Px |
| Keys made by the Rive Agent look stepped | It created Hold keys | Select all keys, set interpolation; set Cubic as default |

## React Native / Expo integration

| Symptom | Cause | Fix |
|---------|-------|-----|
| `.riv` not found by Metro | Metro doesn't bundle the extension | `metro.config.js`: `assetExts.push('riv')` |
| App crashes where the native Rive view isn't built in | Native module missing in that build | Load the runtime lazily behind a check (`UIManager.getViewManagerConfig('RiveReactNativeView')`) |
| Package deprecation warnings | `rive-react-native` is deprecated | Plan migration to `@rive-app/react-native` |
| Metro "JavaScript heap out of memory" | Large bundle | `NODE_OPTIONS=--max-old-space-size=8192` |
| Emulator frozen, ANR, black screen | Emulator state corrupted | Cold boot or `-wipe-data -no-snapshot`, wait for `sys.boot_completed`, then run |
| Debug build won't install on the owner's phone | Different signature from the store app | Use the emulator, or back up and uninstall first (wipes app data) |
| Off switches invisible in a light theme | Track colour same as background | Use a disabled token for the off track |
| Character drawn slightly off after the artboard was resized | App kept the old aspect ratio | One shared artboard constant for the view and the overlay; a test that checks it |
| Glow shows hard grey discs on dark backgrounds | Layered opaque circles, or CSS `radial-gradient(circle, ...)` sized to the farthest corner on a round element | SVG RadialGradient (r 50% on a circle of the same radius) or CSS `circle closest-side` |
| Celebration covers or shifts layout | Absolute overlay sized to the screen | Put the stage in the layout flow with an explicit height |

## Pages, builds, files

| Symptom | Cause | Fix |
|---------|-------|-----|
| Base64 injection breaks the page | Placeholder text also appears inside the data | Unique placeholders (e.g. `@@G@@`), replace with a regex on long base64 runs |
| Edits applied to the published copy but not the source | Edited the output file | Edit the source, rebuild, then publish |
| Git leaves `.lock` files on a synced folder | The folder doesn't allow deletes | Rename stale locks (`mv -n .git/index.lock .git/stale-...`) or allow deletion |
| Captured frames show nothing moving | Captured before the runtime loaded, or wrong trigger | Wait for load, list the view-model properties, fire the right trigger |
| Analyzer says "no anticipation" on a move that has one | Frames sampled too slowly (70 ms) | Capture at 16-33 ms around the start of the move |

## Process

| Symptom | Cause | Fix |
|---------|-------|-----|
| Owner says it still doesn't feel right after fixes | Fixing details while the root cause remains | Diagnose with the critique table first; measure before and after |
| Big redraw rejected ("I prefer our drawing") | Changed the art when the motion was the problem | Keep the art, change the motion; ask before redesigns |
| Answers tell users to run internal tools | Skill tools leaked into replies | Run tools yourself; report in plain words |
