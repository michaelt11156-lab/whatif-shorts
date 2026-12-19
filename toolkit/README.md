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

## Growth playbook (Dec 18, 2026 research). These rules OVERRIDE older wording in a task prompt where they conflict
**Why videos stall near 1k views:** every Short is shown to a small test audience first, and YouTube only widens reach if that audience watches instead of swiping ("the audience is the algorithm", YouTube Shorts lead Todd Sherman). Since March 31, 2025 a public view counts every start, so ~1k public views is the default test batch. A typical new channel's 1st, 5th and 10th Shorts all get about 1.3k views (vidIQ study of 367k channels), so posting more does NOT ramp up reach on its own: only a stronger video breaks out.
**Our numbers (episodes 01–03, Dec 18):** engaged views were only 46–54% of views (half the audience swiped away early), average viewed 65–74%, 0 comments, 0 shares, 1–2 subscribers per video. 97% of views came from the Shorts feed. The retention curve drops ~15 points at 4–6 s (the slow setup), then slides steadily, and loses half the remaining viewers in the last 10% (the spoken "Follow for..." closer).

### Rules for every episode
1. **Hook in the first second.** Frame 0 must already show the strangest, most visual moment of the episode (mid-action, not a wide establishing shot). The first spoken line is the question with its stake, under 2 s, e.g. "What if everybody piloted a sixty-foot robot?" The town framing may follow it ("In this town, ..."), but it may not come first. Use `fx.hook_text()` for 3–6 words of on-screen text from frame 0 to about 2.8 s that ADD a stake or a number rather than repeating the voice (e.g. "HIS LEGS WOULD SNAP").
2. **Tease the payoff early.** Within the first 5 s, hint that the science twist is coming ("...and physics has bad news"), so viewers stay for it.
3. **Shorter and denser: 28–38 s in total** (qa.py now accepts 24–46 s). Use 6–8 scene lines, and cut any line that only repeats the joke. Change something on screen every 1–2 s.
4. **No spoken "Follow for a new what if, every day!"** End on the payoff, then a short debatable question that loops back into the first line, so the restart sounds natural. Example: last line "So... would YOU still pilot one?", then the first line "What if everybody piloted a sixty-foot robot?". Keep the final shot at 2 s or less, and match its framing and colors to frame 0 so the loop is seamless. A small on-screen "new what if every day" caption is fine.
5. **Fight the template look.** YouTube limits "mass-produced, repetitious" and "templated storyline" content (monetization policy since July 2025; reach systems since 2026). Every episode must differ from the last few in at least 3 of these: the opening location, the time of day or palette, the camera style, the music (`audio.music(total, path, seed=<episode number>)`), the reveal phrase (don't always say "But here's the plot twist": use "Plot twist:", "Here's the problem:", "Science says no:", "Bad news:"), the running-gag sound, and the structure (countdown, before/after, a day in the life, a versus, one person's ruined day). Keep the approved look, voice blend, captions and hero.
6. **Pacing of the voice:** `narrate(LINES, speed=1.08)` (same approved blend, a little brisker).
7. **Make it comment-worthy:** pick premises with personal stakes, lead with one surprising number, and end on a question people can argue about ("would you survive?", "which is worse?"). Put the same question in the description.
8. **Titles: 4–7 words, keyword first, a curiosity question, NO hashtags in the title** (hashtagged Shorts got about 10% fewer views in a Metricool study). Example: "What If Giant Anime Robots Were Real?". Description: about 50–60 words, opening with the hook and ending with the question to viewers and the source names, then 3 hashtags (#whatif #shorts plus one topic tag). Tags: 8–12 relevant generic tags.
9. **Never delete and re-upload a Short that flopped** (YouTube treats that as spam).
10. **Learn from the numbers.** Each run first reads the last 14 days per video with the Windsor connector (fields: video, video_title, views, engaged_views, average_view_percentage, likes, comments, shares, subscribers_gained) and appends one line per new video to `analytics/log.md` (date, episode, engaged/views %, avg % viewed, shares, comments). Copy what the best episode did (topic type, hook, length) and avoid what the worst did.

### Posting times
Timing matters much less than the hook (YouTube: publish time isn't known to affect long-term performance). Afternoon and evening beat early morning (Buffer, SocialPilot, Adobe, Metricool), with Thursday–Saturday evenings strongest. Two Shorts a day is fine, but space them at least 3–4 hours apart (Shorts posted under 3 h apart got about 18% fewer views). The schedule is now about **2:40 pm CT** (superpowers) and **6:40 pm CT** (anime tropes). Once the channel has data, YouTube Studio's "When your viewers are on YouTube" chart overrides this.

Sources: YouTube Help (Shorts views 12220281, viewed vs swiped 12942217, publish time 141805); Search Engine Journal on how the Shorts algorithm works (Creator Insider with Todd Sherman) and the inauthentic-content update; vidIQ first-10-videos study; TechCrunch on the March 2025 view count; Buffer, SocialPilot, Adobe Express and Metricool posting studies; OverseerOS Shorts-gap study; Social Media Examiner on Shorts hooks.

## Versus episodes (the daily morning slot): fictional-character power scaling
The format is "Who would win: CHARACTER A vs CHARACTER B?", mainly anime and manga characters (other fiction occasionally), judged on canon feats.
- **Names in words only.** Character and series names may appear in the narration, captions, title, description and the fx.py cards (`vs_title`, `tale_of_tape`, `power_ladder`, `health_bars`). They must NEVER be drawn. The fighters on screen are the original corner stand-ins `fx.CORNER_A` (red) and `fx.CORNER_B` (blue) in plain sparring gear. Do not give them a character's hair, outfit, colors, marks, weapons, transformation look, signature pose or signature attack visuals. Use generic effects instead: glows, auras in the corner colour, speed lines, bursts, dust and craters. No logos, official art, clips, theme music or quoted catchphrases. The orange-hoodie hero can appear as the ring announcer or referee.
- **Accurate power scaling.** Base every claim on canon feats (the manga or anime episode or chapter where it happens), checked on the series' wiki. Use the VS Battles Wiki tiers and calculations as the scaling reference, and say "fans rate" or "by his best feat" for estimates. Compare like with like: attack potency, speed, durability, stamina, abilities (hax) and fighting skill/intelligence. State which version of each character (arc or form) is fighting, and use their strongest canon form unless the premise says otherwise. Don't invent feats, and don't call a contested scaling settled. If the wiki and the canon disagree, follow the canon feat and say so in the log.
- **Pick matchups people argue about:** close or famous debates, or a surprising mismatch with a twist (hax beats raw power). Avoid repeating a matchup or reusing the same character within 14 days (keep a list in `analytics/versus.md`).
- **Structure (28–38 s, Growth playbook rules apply):** frame 0 is `vs_title` with both fighters already squaring off. Then the strongest feat of each (with a counter or the ladder), the stat card, then the twist that decides it ("Here's the problem: ..."). Give the verdict with one line of why, and finish with the loop question ("...or do YOU think A takes it?"). The shout gag fits fights ("BOOM!", "CLASH!").
