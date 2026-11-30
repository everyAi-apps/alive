# Secondary motion: follow-through, overlap, springs

## By hand (keyframes)

- Animate the root (body) first. Then copy its timing to each child and shift it later: 3-8 frames per link, more for floppier parts (tail > ears > arms > head).
- Reduce amplitude down the chain only for stiff parts; floppy parts (tail tip, hair) swing *more* than their parent, then settle.
- A child overshoots when the parent stops: add one key past the rest pose (10-30% of the swing) and one small key back.
- Drag: when the body moves up, ears/tail point down for a few frames, and the reverse on the way down.

## By simulation (springs)

Drive each appendage with a damped spring whose target is the body's motion. The cleanest model is **second-order dynamics** with three readable parameters:

- **f** (frequency, Hz): how fast it responds and oscillates. 1-2 slow and floppy, 3-5 lively, 6+ stiff.
- **z** (damping): 0 rings forever, 0.3-0.6 bouncy and cartoony, 1 settles with no overshoot, >1 sluggish.
- **r** (initial response): 0 eases in, 1 follows immediately, >1 overshoots at the start, <0 moves backwards first (built-in anticipation).

Constants: `k1 = z / (PI*f)`, `k2 = 1 / (2*PI*f)^2`, `k3 = r*z / (2*PI*f)`.
Per frame with step T (seconds), target x and its velocity xd:

```
k2s = max(k2, T*T/2 + T*k1/2, T*k1)   // keeps it stable at low frame rates
y  += T * yd
yd += T * (x + k3*xd - y - k1*yd) / k2s
```

`engine/alive.js` implements this (`Second(f, z, r)`).

## Starting values per part

| Part | f | z | r | Drive |
|------|---|---|---|-------|
| Head nod | 2.5 | 0.5 | 1 | body vertical speed |
| Ears | 3 | 0.35 | 0 | body vertical speed (inverted) |
| Tail | 1.6 | 0.3 | 0 | body speed + slow wag |
| Arms | 2.8 | 0.45 | 0.5 | body vertical speed |
| Cheeks/belly jiggle | 4 | 0.25 | 0 | landing impulse |
| Eyes (look-at) | 6 | 0.9 | 1 | target position |
| Head (look-at) | 3 | 0.7 | 0.5 | eyes |

## In Rive

- Hand-offset keys (marquee the child rows, drag 3-8 frames later) or build a bone chain and use constraints.
- Translation constraints at different strengths fake 2.5D: nose 100%, eyes 80%, ears -20%.
- Distance constraints keep pupils inside eyes and a look-at target within range.
- For true springs at runtime, drive a number input (or data-bound value) from app code using the spring above.
