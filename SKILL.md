---
name: launch-video
description: >-
  Make a launch film, product trailer or short social clip for a software product, from story to finished MP4
  with sound. Use for X/Twitter launch videos, or to improve or recut one. Skip plain motion graphics.
---

# Launch video

The film is code: three.js scenes built from real captures of the product, rendered frame by frame in headless Chromium, with a soundtrack timed from the same cue list. The bar is **studio grade**: every frame could be a still on the product's homepage.

Work in a folder outside the product's repo. Capture from a temporary instance with invented data, never the user's live data.

Before giving any part to another model or agent (writing, Blender shots, foley, listening, critique), read [references/crew.md](references/crew.md).

## 1. Lock the story

Write one page: the viewer, the one sentence they should repeat afterwards, and a shot list with seconds.

- Write for a **cold viewer**: someone who has never heard of the product. Show the loop in order, for example ask, it appears, point at what's wrong, it's fixed. A feature montage looks good and explains nothing.
- Open on the pain, and make it a joke a stranger gets with the sound off. The product appears by about 14 s in a 60 s film.
- One plain everyday story carries the whole film (a train booking page worked; a whimsical lost-cat poster didn't).
- Follow the story with one breadth beat, integrations, then the name, the address and the maker's handle.
- 45-60 s for a film, 12-20 s for a short. A short gets its own single idea, not a trim of the film: one shape that stays still while every cut changes the world around it.
- Show only what the software really does.

Study two or three reference launches the user likes: note cut times, text size, and when the product first shows. Take structure and pacing; make your own pictures and music.

Done when a fresh subagent given only the shot list can say what the product does and how you use it.

## 2. Capture the real product

Drive the real app with Playwright and film real states: typing letter by letter, before and after, each kind of content. Mock UI reads as AI-made at once.

- Capture at `deviceScaleFactor` 4, and 8 for regions the camera pushes into. Soft captures are the first thing people notice.
- Save element boxes with each capture so notes, rings and cursors land exactly.
- Use the product's own motion for its big moments. Its real "working" animation beat an invented 3D page curl.
- Use official logos and colours from each brand's own press page, unaltered, in a plain "works with" line.
- If you retouch a capture, tell the user.

Terminal or person in the film? See [references/tools.md](references/tools.md), which also lists every tool used before and what for.

Need generated pictures, voice, music or effects? Read [references/sourcing.md](references/sourcing.md) first.

## 3. Build the scenes

```bash
cp -r <this skill's folder>/starter <project> && cd <project>
npm i && npx playwright install chromium-headless-shell
python3 -m venv .venv && .venv/bin/pip install numpy scipy soundfile
bash sheet.sh look "10,30,50,110"        # contact sheet of chosen frames
```

`film.js` holds the timeline and `core.js` the engine. Read [references/engine.md](references/engine.md) before writing a scene. For a shot that needs real light and materials, use Blender through Baku: [references/blender.md](references/blender.md).

Taste rules that survived feedback:

- **Readable in the feed.** At 1920x1080, captions are about 100 px or more and any UI text that matters about 50 px or more. Move the camera into the app; a whole window is unreadable. Check with a 390 px wide sheet.
- **One colour, one meaning.** Give each party a ground colour (red = your turn, blue = the agent's, green = done) and never break it.
- **One thread.** Carry one small object through every scene. A caption's full stop that hops off and becomes the next background ties the film together.
- **One change per shot.** The thing pointed at is the thing that changes. Then cut cleanly.
- **Steady cadence.** Cuts sit on the music's beat grid. Give a caption 1-2 s after it settles. Only a short may accelerate.
- **Quiet camera.** Move slowly and keep the subject fully in shot. A camera locked to a moving pen smears the text.
- Captions are two to five plain words and say what the picture shows. Use the word the user uses for the thing.
- 3D gives real objects depth, soft shadow and light. Skip 3D people unless asked: they took the most time and helped least.

Done when every scene has been looked at in a sheet at its first, middle and last frame.

## 4. Build the sound

Read [references/sound.md](references/sound.md). Sound is half the film, so start it once the cut times hold, not at the end.

## 5. Check, critique, deliver

```bash
node render.mjs --from 0 --to 1800 --out out/film --workers 4 --resume   # run in the background
bash encode.sh out/film master.wav out/film.mp4                          # encodes, then runs check.py
.venv/bin/python check.py out/film.mp4 cues.json                         # also tests each cut for a hit
```

1. `check.py` shows the right frame count, about -14 LUFS, peak below -1 dBFS, and no glitches or black runs you didn't intend.
2. View the frames on both sides of every cut, taken from the encoded file.
3. Transcribe the narration with whisper and compare it with the script.
4. Give one fresh subagent stills in order plus the transcript, with no product context. Ask what the product is, when they understood it, and the three worst shots. Fix the worst. One round.
5. Re-render only the frames that changed: delete them and use `--resume`.

You can't hear. Have a listening model check the mix if one is available, say how the sound was checked, and ask the user to listen once on headphones. Keep the previous cut beside the new one. Hand over the MP4 and leave posting to the user.

## Working with feedback

"Make it better" is a request for judgement: pick the weakest shots, fix them and show the result. When the user likes parts of two cuts, combine them. State the paid spend at handover.
