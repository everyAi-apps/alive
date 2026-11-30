# Sources

Studied November 2026. Facts are paraphrased; nothing here copies another studio's characters or footage.

## Animation craft
- Thomas, F. and Johnston, O., *The Illusion of Life: Disney Animation* (the 12 principles).
- Interaction Design Foundation, Disney's 12 principles applied to UI: https://ixdf.org/literature/article/ui-animation-how-to-apply-disney-s-12-principles-of-animation-to-ui-design
- raphaelsalaja/skill, "12 principles of animation" agent skill (MIT; an audit skill for UI code): https://raw.githubusercontent.com/raphaelsalaja/skill/main/skills/12-principles-of-animation/SKILL.md
- Smash Bros attack animation breakdown (standby, windup, strike, follow-through; hit pause), citing Sakurai's 2008 GDC talk: https://amara.org/subtitles/I8Bnr4dEmv1u/en/1/download/How%20to%20Animate%20a%20Smash%20Bros%20Attack%20%20LINK.en.vtt
- WiKirby, idle animations (random idle variants, sleep after inactivity, per-state idles): https://www.wikirby.com/wiki/Idle_animation

## Game feel and juice
- GameAnalytics, "Squeezing more juice out of your game design" (easing, hit-stop, trails, impact effects, layered sines): https://www.gameanalytics.com/blog/squeezing-more-juice-out-of-your-game-design
- Wikipedia, Game feel: https://en.wikipedia.org/wiki/Game_feel

## Secondary motion
- Second-order dynamics with f, z, r parameters (as popularised by "Giving Personality to Procedural Animations using Math"); summary: https://chemicalcrux.github.io/vrc-docs/docs/code/best.crux.animator-dynamics/sources/second-order-dynamics
- Wikipedia, Secondary animation: https://en.wikipedia.org/wiki/Secondary_animation

## Transformations, power-ups, rewards
- All The Tropes, Transformation Sequence (stock footage, shortening on repeats, light and assembly, protective sphere, change spreading from a point): https://allthetropes.org/wiki/Transformation_Sequence
- CBR on Sailor Moon transformation sequences (token and phrase trigger, lift and spin, silhouette, revolving background, signature end pose): https://www.cbr.com/sailor-moon-transformation-sequences-importance/
- Bulbapedia, Evolution (anime: wrapped in light while changing form; can be cancelled): https://bulbapedia.bulbagarden.net/wiki/Evolution
- TV Tropes, Item Get (prize held overhead, tiered fanfares and poses): https://www.tvtropes.org/pmwiki/pmwiki.php/Main/ItemGet
- A language-learning app's blog post on streak milestone design and animation (milestones as power-ups): https://blog.duolingo.com/streak-milestone-design-animation
- Screen recordings of well-known app celebrations (streak milestones, an egg hatch, a trophy), measured for size and timing only.

## Rive
- Rive docs and community: https://rive.app/docs ; character animation use case: https://rive.app/use-cases/character-animation
- "Procedural animation in Rive" (considered randomness, blink as a reusable function, scoped inputs): https://withloveapp.substack.com/p/procedural-animation-in-rive-how
- "The secret to real-time animation in Rive" (rig poses by beat, groups are absolute, performance): https://withloveapp.substack.com/p/the-secret-to-real-time-animation
- Interactive mascots with Rive state machines (layers, blend states, constraints for 2.5D, visemes, perf budgets): https://dev.to/uianimation/engineering-interactive-mascots-with-rives-state-machine-and-runtime-architecture-4e2h
- Rive community file "Interactive Character Rig: bones, joysticks and data binding" (studied by remixing): https://rive.app/marketplace/28370-53642-interactive-character-rig-bones-joysticks-and-data-binding/

## Licences of things studied
- Rive community files: check each file's page for its licence before reusing any part; this repo only describes techniques.
- LottieFiles free animations: covered by LottieFiles' own terms; study by watching, don't redistribute.

## Studios (added in 0.2)
- Lasseter, J., "Principles of Traditional Animation Applied to 3D Computer Animation", SIGGRAPH 1987; summaries: https://education.siggraph.org/static/HyperGraph/animation/character_animation/principles/prin_trad_anim.htm , https://www.cs.umd.edu/class/fall2022/cmsc828X/LEC/3DAnimPrinciples.pdf
- Oskarsson and Chazot, "Fitting variable rate animation into a modern feature film pipeline" (SIGGRAPH 2023): https://history.siggraph.org/learning/fitting-variable-rate-animation-into-a-modern-feature-film-pipeline-by-oskarsson-and-chazot
- befores & afters, Hobie's mixed frame rates in *Across the Spider-Verse*: https://beforesandafters.com/2023/06/17/the-across-the-spider-verse-spider-punk-character-hobie-was-animated-with-different-frame-rates-for-different-parts-of-his-own-body-and-accessories/
- Miyazaki on *ma* (Final Draft): https://www.finaldraft.com/blog/hayao-miyazaki-says-ma-is-an-essential-storytelling-tool
- Chuck Jones' experiments with smears (John Kricfalusi): https://johnkstuff.blogspot.com/2009/04/experimentation-by-chuk-jones-on-looney.html
- Milt Gray on cartoon timing and Bob Clampett: https://johnkstuff.blogspot.com/2006/08/milt-gray-on-cartoon-timing-past-and.html
- CGW, "Face Forward" (LAIKA's ParaNorman replacement faces, bodies on ones and faces on twos): https://www.cgw.com/Publications/CGW/2012/Volume-35-Issue-5-Aug-Sept-2012-/Face-Forward.aspx
- Riot Games, "Clarity in League": https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/ ; Riot Art Education, character animation: https://www.riotgames.com/en/artedu/character-animation
- Game Developer, "12 principles for game animation": https://www.gamedeveloper.com/game-platforms/12-principles-for-game-animation
- 80.lv, fluid and powerful animations (Skullgirls GDC 2014): https://80.lv/articles/tips-on-making-fluid-and-powerful-animations
- Blender Studio, Sprite Fright animation tips: https://studio.blender.org/blog/sprite-fright-animation-tips-learned-hard-way ; animating on twos and smears: https://studio.blender.org/blog/animating-sprite-fright-style-two-new-video-lessons ; Animation Fundamentals: https://studio.blender.org/training/animation-fundamentals/

## Open source (added in 0.2)
- Blender Studio licensing and remixing: https://studio.blender.org/remixing/ ; Sprite Fright about (CC licence, credit line): https://studio.blender.org/projects/sprite-fright/pages/about/
- Pepper&Carrot animation pipeline: https://opensource.com/article/17/6/web-comic-open-license
- OpenToonz / Toonz: https://en.wikipedia.org/wiki/Toonz
- Lottie: https://lottie.github.io ; Rive runtime (MIT): https://github.com/rive-app/rive-runtime ; Motion: https://motion.dev
- Apple WWDC23 "Animate with springs": https://developer.apple.com/videos/play/wwdc2023/10158/
- Material 3 motion: https://m3.material.io/styles/motion/overview (values cross-checked with https://docs.rs/crate/bevy_material_ui/latest/source/src/tokens.rs)
- WCAG 2.3.1 Three Flashes or Below Threshold: https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold

## Domains (added in 0.3)
- Nielsen Norman Group, animation duration: https://nngroup.com/articles/animation-duration
- Chrome / web.dev motion guidance and easing: https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/motion ; https://web.dev/articles/choosing-the-right-easing
- Motion, web animation performance tier list: https://motion.dev/blog/web-animation-performance-tier-list
- Jonasson and Purho, "Juice It or Lose It" (GDC 2012): https://gdcvault.com/play/1016487/Juice-It-or-Lose
- Jan Willem Nijman (Vlambeer), "The Art of Screenshake"; see Kenney's list: https://kenney.nl/learn/must-see-videos-for-indie-developers
- Simon Clavet, "Motion Matching and The Road to Next-Gen Animation" (GDC 2016): https://www.gdcvault.com/play/1022985/Motion-Matching-and-The-Road
- David Rosen, "An Indie Approach to Procedural Animation" (GDC 2014): https://discussions.unity.com/t/an-indie-approach-to-procedural-animation-gdc-video-talk/538228
- Walk cycle poses and timing: https://en.wikipedia.org/wiki/Walk_cycle ; SIGGRAPH "Learning to Walk": https://education.siggraph.hosting.acm.org/static/HyperGraph/animation/character_animation/walking/learning_to_walk.htm
- Williams, R., *The Animator's Survival Kit* (walks, runs, timing charts) - read the book; principles are restated here in our own words.
- WCAG 2.2.2 Pause, Stop, Hide: https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide
