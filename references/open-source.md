# Open-source studios, projects and tools

These are open, so you can study them deeply, open their files, and (within each licence) reuse them. Always check the licence on the specific file or asset; keep attribution.

## Open films and art

| Project | Licence | What to learn / use | Attribution |
|---------|---------|---------------------|-------------|
| **Blender Studio open movies** (*Big Buck Bunny*, *Sintel*, *Cosmos Laundromat*, *Spring*, *Sprite Fright*, *Charge*, *Wing It!*, and others) - studio.blender.org | Creative Commons Attribution (CC BY) for published content; logos and trademarks excluded; some edits marked copyrighted until a film is finished. Each asset page shows its own licence. | Production character rigs, shot files, animation blocking-to-polish breakdowns, production logs, training courses (Animation Fundamentals: bouncing ball to acting, with step files), music stems for remixing | "(CC) Blender Foundation \| studio.blender.org" unless an asset says otherwise |
| **Pepper&Carrot** by David Revoy - peppercarrot.com | Artwork CC BY 4.0; the Episode 6 motion-comic film CC BY-SA 4.0 (check the site; sources differ) | A real open pipeline: comic layers split in Krita, cut-out animation in Blender (COA Tools), reproducible renders with RenderChan. Characters can be reused for new stories. | Credit David Revoy (art) and the film's makers; keep the licence |

## Open tools

| Tool | Licence | Why it matters |
|------|---------|----------------|
| **Blender** + Grease Pencil | GPL | Full 3D and 2D animation; graph editor, NLA, stepped preview, Grease Pencil smears. Industry-grade and scriptable (Python). |
| **OpenToonz** | BSD | Open version of Toonz, the software Studio Ghibli helped develop; bone/mesh deformation, scripting. Forks: Tahoma2D, Morevna build. |
| **Krita** | GPL | Frame-by-frame animation and painting; used in the Pepper&Carrot pipeline. |
| **Synfig**, **Pencil2D** | GPL | Vector tweening with bones (Synfig) and simple hand-drawn animation (Pencil2D). |
| **Godot** | MIT | AnimationPlayer, AnimationTree, state machines and blend spaces; good for interactive characters and games. |
| **Rive runtimes** | MIT (runtime code) | Play `.riv` state machines anywhere for free. The editor is not open source. |
| **Lottie** | Open JSON format, governed by the Lottie Animation Community (Linux Foundation); Airbnb's players are open source | Vector animation export from After Effects and other tools; keyframes and easing curves are readable JSON. |
| **Motion** (formerly Framer Motion), **react-spring**, **Reanimated** | MIT | Spring-based UI motion on web and React Native. Motion springs use stiffness, damping, mass. |
| **GSAP** | Free to use (own licence, not OSI) | Timelines and eases for web; used in our web prototypes. |
| **Rive community files** | Per-file licence on each file's page | Open rigs to remix and study (e.g. the Interactive Character Rig with bones, joysticks, data binding). |

## Open asset sources (for "find a free version first")

| Source | Licence | Good for |
|--------|---------|----------|
| **Kenney** (kenney.nl) | CC0 | Particles, effects, UI, game sprites; no attribution needed |
| **OpenGameArt** (opengameart.org) | Per asset (CC0, CC BY, CC BY-SA, GPL) | Sprites, effects, sound |
| **LottieFiles** free animations | Per file / LottieFiles terms | UI celebrations, loaders, icons; check modification rights |
| **Rive community** | Per file | Rigs and interactive effects to remix |
| **Blender Studio** | CC BY | Rigs, shots, effects in Blender |
| **itch.io** free asset packs | Per pack | 2D effects, VFX sheets |

## How an agent should use them

- To learn a technique, open a real file: a Blender Studio shot or rig, a Rive community remix, a Lottie JSON. Read the keys and curves, not just the video.
- To ship, prefer MIT/BSD runtimes and your own art. Use CC BY assets only with attribution, and check share-alike (BY-SA) before mixing into closed products.
- Never treat "free to download" as "free to reuse": LottieFiles free animations, for example, have their own terms.

## Sound sources that worked (30 Nov 2026)
- Kenney audio packs (kenney.nl, CC0): the site is blocked for the agent's network; open it in the owner's Chrome. Each pack: Download, then "Continue without donating". Chrome may hold repeat downloads from one site behind its "download multiple files" prompt.
- OpenGameArt (CC0 filter: art type Sound, licence CC0): file links are direct (/sites/default/files/...). Good finds: "100 CC0 SFX" (real paper_01-04, spring, wooden, bell), "Level up, power up, Coin get" (Rise01-07 arpeggio risers), "Bell dings/chimes" (warm bells).
- Meta-open-sound: Oculus Audio Pack is CC BY 4.0 (credit), instruments CC0.
