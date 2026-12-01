# Beat graph: from one clip to an interactive character

A copied celebration is one linear clip. A character in an app needs entry, idle while it waits,
a reaction when tapped, and back to idle, with the face and sound landing on the beats.

| Tool | Gives you |
|---|---|
| `tools/beats.py` | Cuts the clip where the whole character comes to rest into beats (anticipation, action, settle), finds take-off, apex and land from the root's height, synthesises a seamless idle loop that starts exactly on the last pose (breathing with volume kept, head drift, limbs/ears/tails lagging by depth), and exports: `graph.json`, a Lottie with markers, a **dotLottie 2 package with a state machine** (intro once -> idle loop; PointerDown fires `tap` -> react -> idle; spec keys: PlaybackState, Transition, Event guards, OnComplete), `useBeatGraph.ts` for React Native/web, and `rive-plan.md` (timelines, inputs and transitions to build in Rive's editor; Rive files are made in the editor). |
| `tools/expressions.py` | Finds the eyes in the rig (small dark shapes inside the head) and builds an expression atlas from YOUR eye shapes: neutral, squint, joy (^ ^), shock, blink, smug. Schedules cuts on the beats (squint in the anticipation, joy before the apex, blink on landing, smug settle, uneven idle blinks) and adds them to the Lottie as hold-keyed groups, frame-exact on every player. |
| `tools/audio_sync.py` | Reads the reference clip's audio: onsets (SuperFlux-style, so a chime under a whoosh is still found), loudness, brightness, decay, pitch; names each hit (whoosh, chime, thud, pop, tap...); lines them up with the motion events (land, apex, take-off, squash, speed peaks) and writes `cues.json`, our own pitch-matched synthesised sounds (sfx.py, CC0) and haptics (Expo, iOS .ahap, Android waveform). Lists motion hits with no sound and sounds with no motion. |
| `tools/smear.py`, `engine/cheats.js` | The 1-2 frame cartoon cheat: on the fastest frames, ghost copies of the part (with everything attached to it) where it was 1 and 2 frames ago, at falling opacity, only on those frames. Live version: velocity-triggered echoes and a one-frame overshoot snap. |

Measured: on a synthetic clip with whoosh/chime/thud/pop at known times, all four are found and
named, the thud locks to the land frame, the pop is reported as off-beat (the motion had nothing
there). The dotLottie state machine passes the spec's validation rules (initial exists, every
toState exists, guards reference declared inputs).
