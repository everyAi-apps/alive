# What the great studios teach

Principles in our own words, with sources. No frames, passages or character designs are copied. Each section ends with what to do with it.

## Disney (Thomas and Johnston, *The Illusion of Life*, 1981)
The 12 principles (see `principles.md`). The goal of all of them is personality: the audience must believe the character thinks.
**Do:** use the principles as the checklist; judge every move by "what is the character thinking here?"

## Pixar (Lasseter, "Principles of Traditional Animation Applied to 3D Computer Animation", SIGGRAPH 1987)
- The principles carry over to computer animation, but the computer makes stiffness easy: it in-betweens evenly and moves everything at once unless told otherwise.
- Heavier and larger things take more frames to start and stop; spacing conveys mass and mood.
- Pose to pose: plan the story, key the extremes and set their size relative to each other, then in-between. Use splines for arcs.
- Overlap carries personality: parts that keep moving after the main action are where character shows.
- Exaggerate proportions to read age and role (the parent and child lamps in *Luxo Jr.* differ by scaled parts).
- Appeal: avoid mirror symmetry; a smile directs the eyes; soft parts squash.
**Do:** layer the animation (root first, then each appendage as its own pass); never trust the default in-betweens; vary scale and timing by "weight".

## Warner Bros (Chuck Jones, Bob Clampett, as discussed by Milt Gray and John Kricfalusi)
- Timing was designed before drawing: Clampett tapped rhythms onto blank film and counted frames, and music was written to those counts. Timing is music.
- Smears: stretched in-betweens carry a fast move between two poses in a couple of frames. Jones' unit varied the technique (smears in one scene, dry-brush speed lines in another) so it never became formula.
- Poses were laid out by the director; the animation lived inside strong, clear layouts.
- Comedy lives in the contrast of long holds and very fast moves, and in big "takes" (anticipate, extreme reaction pose, hold, settle).
**Do:** time to a beat (literally tap it out); use smears for the fastest frame only; build takes as anticipation -> extreme -> hold -> settle; vary your speed tricks.

## Studio Ghibli (Hayao Miyazaki on *ma*)
- *Ma* is the deliberate pause, the gap between claps. Constant action is just busyness and numbs the audience; pauses let feeling grow.
- Small, believable actions (a character settling, breathing, looking) make the big moments land.
- The world can move while the character is still (the train scene in *Spirited Away*).
- Ghibli co-developed the Toonz software for its paperless workflow; its open-source descendant is OpenToonz (see `open-source.md`).
**Do:** put a 0.3-1.0 s pause before and after the big beat; let the world or light move while the character holds; give a spirit character calm, deliberate motion between bursts.

## Sony Pictures Imageworks (*Spider-Verse* films)
- Stepped animation as a style: characters animated on twos (12 drawings per second) or more, not ones, for a comic/hand-made feel. Stepping is a choice, not a bug.
- Different rates for different parts of one character (one character's jacket on 4s, body on 3s, some parts on 2s, guitar sometimes on 6s) to give him his own attitude.
- Stepped motion "pops" and draws the eye, so it was balanced against smoother characters so one didn't dominate.
- Keep the rendering style consistent within a shot; simulation (cloth) is computed every frame and then stepped to match.
**Do:** if you step, step on purpose and consistently (a whole character or a whole part, a fixed rate per part); never mix stepped and smooth by accident (that is what made our first fox mascot look broken).

## LAIKA (stop motion, *Coraline*, *ParaNorman*)
- Faces are replacement parts: thousands of printed brows and mouths snapped together (about 8,000 face pieces for one lead), from which hundreds of thousands of expressions are possible.
- Bodies on ones, faces on twos: twos give more "pop", ones more subtlety.
- Expressions are planned in kits by phoneme and previewed before shooting.
- Fake motion blur with a physical smear (a nose printed in triplicate).
**Do:** build face shapes as a kit (eyes, brows, mouths as swappable states); consider faces on twos for punch; use smear shapes for blur in vector work.

## Aardman (claymation)
Handmade imperfection and slight frame-to-frame variation ("boil") read as warmth; poses are simple and readable; comedy from deadpan stillness and small eye movements.
**Do:** for paper/clay/craft characters, a tiny controlled boil (1-2 px wobble on twos) can sell the material. Keep it off the eyes.

## Game studios (Nintendo, Riot, Skullgirls/GDC talks)
See `game-feel.md`: readability first (silhouette, hierarchy of attention), responsiveness over anticipation for player actions, hit-stop, one-frame anticipation, overshoot frames, cancel windows.

## Blender Studio (open movies: *Sprite Fright*, *Charge*, *Wing It!* and more)
Open production: films, files and lessons are published under Creative Commons. See `open-source.md`. From their animators:
- Plan before animating: is the shot action or acting? Thumbnail the beats; film yourself for reference.
- Block with body-only, rigid poses on stepped keys to find beats and audio sync; add face and fingers later.
- Show work early (before a quarter of the time is used).
- Set up constraints and IK/FK before polishing; a timing change can force a restart.
- Preview on twos to judge poses; smears drawn with Grease Pencil.
**Do:** the same order for agents: beats -> blocking (stepped, only here) -> review -> splines -> overlap -> face -> polish.

## Language-learning app mascots (app characters in Rive)
Milestones as video-game power-ups; the character physically transforms; one beat at a time; big animation only on milestone days; mouths and faces on their own layers; many idle combinations from head x body layers. See `beats.md`.
