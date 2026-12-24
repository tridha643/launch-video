# launch-video

An agent skill for making software launch videos: a 60-second film or a short clip, from story to finished MP4 with sound.

Your coding agent films your real product, builds 3D scenes from the captures in three.js, times a soundtrack to the cuts, and checks the result with a viewer who has never seen the product. It came out of making the launch film for [Draugh](https://github.com/tridha643/draugh).

## Made with it

**The film (60 s).** Highlights below. [Watch it with sound](https://github.com/tridha643/launch-video/blob/media/film.mp4).

[![Highlights of the Draugh launch film: click what's wrong, say what you want, your agent fixes it](https://raw.githubusercontent.com/tridha643/launch-video/media/film.webp)](https://github.com/tridha643/launch-video/blob/media/film.mp4)

**The short (17 s).** One red circle stays still while the world changes around it. [Watch it with sound](https://github.com/tridha643/launch-video/blob/media/short.mp4).

[![The Draugh short: a red circle stays in place as every cut changes what it's drawn on](https://raw.githubusercontent.com/tridha643/launch-video/media/short.webp)](https://github.com/tridha643/launch-video/blob/media/short.mp4)

## Install

```bash
npx skills add tridha643/launch-video
```

Then ask your agent: "Make a launch video for this product."

You need Node 20+, Python 3 and ffmpeg. A GPU isn't required.

## What's inside

| Path | What it is |
|---|---|
| `SKILL.md` | The process: story, capture, scenes, sound, checks |
| `references/crew.md` | Which jobs to give another model, such as Astra, and where that didn't pay off |
| `references/tools.md` | Every tool behind the Draugh film, and what each one did |
| `references/blender.md` | Blender shots through Baku |
| `references/engine.md` | How the renderer works, and its traps |
| `references/sound.md` | Timing, voice and mixing |
| `references/sourcing.md` | Generated pictures, voice and effects, and what they need checked |
| `starter/` | A small working project: render, preview, encode, check |
| `examples/` | Two finished soundtrack scripts to borrow from |

## Try the starter

```bash
cp -r starter my-video && cd my-video
npm i && npx playwright install chromium-headless-shell
bash sheet.sh look "10,30,50,110"    # writes out/look.jpg
```

The example scripts need audio files that aren't included. The piano in `score_piano.py` is VSCO 2 Community Edition (CC0).

## License

MIT
