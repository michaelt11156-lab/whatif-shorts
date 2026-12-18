# What If Shorts toolkit

This toolkit holds the approved look, voice, music and sound effects for every video on the channel. Every scheduled run copies this folder and builds its episode with it, so all the videos stay consistent.

| File | What it is |
|---|---|
| `town.py` | A pseudo-3D renderer built on cairocffi. It has a perspective `Cam`, shaded `box()` and `flat()` polygons, painter's sorting (`draw_polys`), and blocky `character()` people with face moods (`happy`, `grin`, `determined`, `shock`, `flat`). Hair styles are `swoop`, `spiky`, `bun`, `cap`, `beanie`, `chef` and `bald`. `character(..., fly=1, lift=h)` gives a flying pose (lean, trailing legs, one raised arm). It also has `caption_text()`, `caption_block()` (wrapped multi-line text) and `sparkle()`, `near_alpha()` (fades anything too close to the camera), plus a `TINT` list for night and sunset lighting. |
| `example_episode.py` | **The reference episode** ("In this town, everybody has super speed"). Copy it, keep its helpers (sky, skyline and hills, street, gable houses, trees, road, lamps, interiors, crowds, speed streaks, signs, one-word captions, the shot plan and rendering) and replace the story-specific shots. |
| `fx.py` | Reusable effects: `flyer` (flying/hovering people with a real flying pose), `fly_glow`, `air_shadows`, `wind_lines`, `dust_puff`, `burst`, `ghost` (see-through), `popup` (facts that wrap instead of shrinking), `counter` (counting numbers with a matching metric line), `thermometer`, `high_sky`, `cloud_puff` and `frost`. Import with `from fx import *` (example_episode.py already does). |
| `qa.py` | The full-video check. It checks specs, loudness, silences, black or frozen frames and shot lengths, and writes contact sheets of the finished video. |
| `audio.py` | Handles the narrator (`narrate`), the music bed (`music`), sound-effect placement (`SfxTrack`) and the approved final mix (`final_mix`). |
| `sfx/*.wav` | Original synthesized sound effects: whoosh, whoosh_short, pop, zip, ding, school_bell, impact, scratch, thud, tick, munch, sparkle, crowd and boing. Real recorded effects the owner adds here can be used too. |
| `make_sfx.py` | Rebuilds the synthesized effects. |

## Style rules (approved)
- **World:** a blocky 3D suburban town with gable-roof houses, lawns, round trees, an asphalt road with white dashes, a pastel skyline on green hills and a deep-blue sky with puffy clouds. Story locations include a bakery, a classroom, a stadium, a party house and night streets.
- **Pacing:** a hard cut to a new shot every 2–3 seconds. Use low street-level cameras, crowds marching toward the camera and close-ups.
- **Characters:** chunky blocky people with big expressive faces. The hero has brown swoop hair, an orange hoodie and jeans.
- **Captions:** ONE word at a time, white Poppins Bold with a black outline, at y ≈ 1110. Shout words pop bigger.
- **Voice:** a Kokoro blend of 50% am_michael, 25% am_adam and 25% am_fenrir at speed 1.0. Shout words are never spoken: a sound effect plays instead.
- **Sound effects:** a soft pop on every shot cut, and a whoosh (or the matching effect) on each shout or action beat. Effects fit the story: zip, ding, bell, impact, scratch, thud, tick, munch, sparkle, crowd or boing.
- **Mix:** voice −2 dB, music ×0.32 ducked under the voice then −3 dB, effects −4 dB, then +2.8 dB and a limiter of 0.84.
- **Specs:** vertical 1080×1920, 30 fps, H.264 at crf 19 with the veryfast preset, AAC at 192k.
- **Never** use real characters, franchises, game names or logos.

## Required workflow for every episode
1. **Shot plan.** List more shots in a scene's `PLAN` entry than it has sentences when a sentence runs long: `scene_cuts()` splits the longest stretch at a word, so no shot runs past about 3 s. Listing the same shot function twice in a row continues that shot across the cut.
2. **Before the full render:** `python3 episode.py sheet sheet.png` renders every shot at its start, middle and end into one labelled contact sheet. Look at it with the Read tool and fix problems first.
3. **After the final mix:** `python3 qa.py final.mp4`. Every line must PASS. Then look at every `qa_sheet_*.png` (a frame every 0.5 s) before committing or uploading. If a check fails, fix the episode and run it again.
4. `python3 episode.py cuts` prints JSON with `cuts`, `offsets`, `total` and `shots`. Use `cuts` for the pop sound effects and `offsets` for `final_mix`.

## Craft rules (learned from past episodes)
- **Nobody right in front of the lens.** `draw_chars` skips anyone closer than 1.4 m to the camera and fades them in up to 2.4 m. Keep that, and keep crowds rushing at the camera at least that far away.
- **Signs stay readable.** Draw `sign_text` AFTER `draw_chars`. Use `plate=True` when people pass in front of a sign or the background is busy.
- **On-screen facts:** use `popup()` or `caption_block()` so long text wraps instead of shrinking. Keep facts at 60 px or larger.
- **Numbers that count** use `counter()`, and the metric value goes in its `sub=` line so the US and metric values always match on every frame. Never show a fixed metric label next to a number that is still counting.
- **Trails go behind people.** Start `wind_lines` at the feet, never through the body.
- **Flying side views:** with `fly=1`, set `fly_arm` to the arm away from the camera so it doesn't cover the face.
- Poppins has no subscript glyphs. Write "O2", not "O₂".
