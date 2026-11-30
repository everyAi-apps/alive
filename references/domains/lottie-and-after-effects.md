# Lottie, After Effects and vector animation files

- Build in After Effects (or Figma plugins, Rive-to-Lottie, LottieFiles creator) and export with Bodymovin; Lottie stores layers, keyframes and bezier easing as JSON.
- Use shape layers, not raster effects; supported features differ by player (check the player's support table before using masks, mattes, expressions or blur).
- Easing: use the Graph Editor (speed graph) for every key; avoid default "easy ease" everywhere; give each move its own curve; offset layers for overlap.
- Loops: match first and last frame values and velocities; hide the seam inside motion, not a hold.
- File size: fewer layers and keys, round values, remove hidden layers; 30-60 fps; keep under ~100-300 KB for UI.
- Interactivity: Lottie plays segments (marker ranges) but has no state machine; for characters that react, use Rive or drive segments from code.
- Reading a Lottie for review: keyframes with `"h": 1` are hold (stepped) keys; `"i"`/`"o"` are the bezier ease handles; uniform handles on every key often mean mechanical motion.
