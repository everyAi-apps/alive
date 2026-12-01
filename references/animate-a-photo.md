# Animate a still photo

`tools/animate_photo.py` makes one thing in a still move, plus one camera move, all locally.

| Action | How | Good for |
|---|---|---|
| move | cut the object out (`--mask` or `--box` + GrabCut), fill the hole (OpenCV inpainting), move it along a path with bob and motion blur | a train, car, plane, a walking person or animal |
| flow | two phase-shifted displaced copies of a region crossfade, so the loop never jumps | water, waterfalls, smoke, clouds, flags |
| breathe | rise and fall from the base of a region with soft edges | people, animals, plants |
| camera | pan, dolly or orbit using a depth map (`--depth` from any depth model you run, or the built-in estimate) | parallax, a slow push in |

Check `mask.png`, `clean-plate.png` and `depth.png`. The built-in inpainting leaves a smudge on busy
backgrounds: for hero shots fill the clean plate with a better inpainter you run yourself (LaMa) and
pass it back by replacing clean-plate.png, or keep the object's path over plain areas. Use photos you
own or may use, and ask before animating real people.
