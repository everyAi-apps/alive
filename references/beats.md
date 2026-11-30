# Power-ups, transformations, rewards: the patterns

Studied from cartoons, anime, games and apps (sources in `sources.md`). These are structures and timing ideas, free to use. The characters, designs and footage belong to their owners: never copy them.

## The universal shape

1. **Hush** - the world quiets: dim or darken the background, drop the music, 0.3-0.8 s of near-stillness (the character still breathes).
2. **Trigger** - a token, word, tap or number that starts it (a jewel raised, a counter rolling over, the user's double-tap).
3. **Charge** - energy builds: crouch/anticipation, shaking, light gathering, rising sound and haptics. The user can take part (tap to crack an egg).
4. **The change** - short and hidden: inside a flash, a spin, a silhouette or a cloud of light. Show the result, not every in-between.
5. **Reveal hold** - the new form in a strong, exaggerated, character-specific pose, held (as a moving hold) long enough to read: 0.5-1.2 s.
6. **Payoff** - the reward made concrete: number, badge, row of milestones filling, fanfare.
7. **Settle home** - the character lands, relaxes and returns to idle or to the screen it came from.

The on-screen moment is always longer than the in-story change. The change is a flash; the feeling lives in the charge and the hold.

## Patterns worth stealing (structure only)

| Pattern | Seen in | What it does | How to use it |
|---------|---------|--------------|---------------|
| **Silhouette flicker** | Creature-evolution games | The sprite goes to a flat glowing silhouette and alternates between the old and new outline, faster and faster, then a flash shows the new form | Swap two shapes at increasing rate (8f, 6f, 4f, 3f, 2f), white flash 2-3f, reveal. Cheap in Rive: two groups' opacity toggled with Hold keys (the one place Hold is right). |
| **Wrapped in light** | Creature-evolution anime | The body is covered in bright light while the shape changes underneath; the colour of the light is a series signature | Light layer clipped to the body, scale/shape change happens under it |
| **Lift, spin, assemble** | Magical-girl transformations | The character is lifted off the ground and spun, background revolves with light patterns, costume pieces form from ribbons or energy one by one, ends in a signature pose and is set back down | Lift 20-40 px on ease-out, slow spin with the background rotating the other way, pieces pop on in a stagger, signature pose, drop with a squash |
| **Grow flicker with time freeze** | Platformer power-ups | Gameplay freezes while the character alternates small/big sizes a few times, then continues | Freeze everything else (hit-stop), 3-4 size alternations over ~0.6 s, resume. Great for "level up" in an app. |
| **Spreads from a point** | Alien-watch transformations | The change ripples outward from where the power is (wrist, chest) | Radial wipe or growing mask from the source point |
| **Item overhead + fanfare** | Adventure games | Character holds the prize above the head in a fixed pose while a short fanfare plays; fanfare length is tiered by value; grand items get a grander pose | Tier the pose and sound: 3 tiers is enough. The pose is the reward. |
| **Absorb** | Action games | After the fanfare, energy flies from the world into the character | Particles travel on curved paths into the body; last one causes a pulse/squash |
| **Ember to phoenix** | Language-app streaks | A small flame squashes flat (anticipation), springs, bursts into a winged fire form, settles as a powered-up mascot; the background floods with one hot colour | Anticipation squash before every burst; one-frame full-screen colour change at the burst |
| **Odometer** | Streak apps | Grey old number rolls to the new glowing number; the number is its own beat | Roll digits on ease-out with a small overshoot; colour change on the last digit |
| **Payoff row** | Streak apps | Week markers fill one by one, the last one stamps with something flying into it | Stagger 80-120 ms, last item squash + pop + haptic |
| **Hatch** | Pet apps, egg rewards | Cracks spread (user taps), light leaks through cracks, burst, flash, creature pops out with a squash | Cracks as staged reveals, light leaking = shapes behind the shell brightening |
| **Interruptible change** | Anime evolution | The transformation can be cancelled; it has a vulnerable window | In apps: let a tap skip after the first time; skipping jumps to the reveal hold, not the end |
| **Stock footage, shortened** | Magical-girl and robot shows | The same sequence reused every episode, condensed later in the season | First time: full length. Later times: cut to charge -> flash -> hold (about 40%). |

## Tiering a power-up

- **Tier 1 (common):** trigger -> pop -> hold 0.3 s -> settle. 0.8-1.5 s.
- **Tier 2 (weekly):** hush 0.3 s -> charge 0.5 s -> change (flash) -> reveal hold 0.6 s -> payoff -> settle. 2-4 s.
- **Tier 3 (rare):** all seven beats, user participation in the charge, signature pose, payoff row, sound and haptic ladder. 5-8 s, skippable after first view.

## Writing a beat sheet

One row per beat:

```
beat | start (s) | dur (s) | character pose / action | ease | follow-through | camera/world | light/colour | sound | haptic
```

Rules: one focal thing per beat; alternate fast and slow beats; put a short silence before the biggest hit; end on the character, not on the effect.
