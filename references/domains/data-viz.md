# Animating data and charts

Animation in charts should show what changed, never decorate.

- **Object constancy:** each data item keeps its identity (same mark, same colour) across states, so the eye can follow it; key marks by id, not by index.
- **Staged transitions:** change one thing at a time: axes rescale first, then marks move, then new marks enter (each 300-500 ms, 100 ms apart).
- **Enter/update/exit:** new bars grow from the baseline, removed ones shrink to it; lines draw left to right (500-1000 ms) only on first load.
- **Easing:** ease-in-out for updates; never bounce on values (it shows wrong numbers mid-motion).
- **Counting:** numbers interpolate with the marks so the label always matches the visual.
- **Time series playback:** constant speed (linear time), with a visible time indicator and pause control.
- **Speed:** total transition under ~1 s for dashboards; storytelling (scrollytelling) can be longer, driven by scroll.
- **Reduced motion:** swap transitions for instant updates with a brief highlight.
