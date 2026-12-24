# Tools

What the Draugh film and short were made with. Models change, so check for newer ones before copying a name.

| Part | Tool | In the final cut? |
|---|---|---|
| Scenes, camera, type, motion blur | three.js in headless Chromium, driven by Playwright | Yes, most of the film |
| Logo landing | Blender 5.3 through Baku, see [blender.md](blender.md) | Yes |
| Product shots | Playwright captures of the real app | Yes |
| Terminal shot | The real Claude Code interface in tmux, repainted with xterm.js | Yes |
| The person | Painted first and last frames, then Gemini Omni video between them | Yes |
| Fingertip tracking, so the drawn line follows the hand | MediaPipe hand landmarks, OpenCV | Yes |
| Pictures | Gemini image models | Yes |
| Image edits and variants | gpt-image-2 | Mostly tests |
| Film score | Lyria 4, recut to the beat grid | Yes |
| Short's score | CC0 VSCO 2 piano samples, played from Python | Yes |
| Narrator | MiniMax Speech 2.8 HD | Yes |
| The "you" voice | ElevenLabs Multilingual v2 | Yes |
| Film effects | Synthesised with numpy and scipy | Yes |
| Short's effects | Audio from Seedance 2.0 clips | Yes |
| Encoding, loudness, contact sheets | ffmpeg | Yes |
| Checking spoken words | Whisper | Check only |
| Beat and chord analysis | librosa | Check only |
| Reference clips for study | yt-dlp | Study only |
| 3D person, page curl | Astra in Blender through Baku | Cut |

Paid models went through Composio, see [sourcing.md](sourcing.md). Who ran what is in [crew.md](crew.md).

## Filming a terminal

Run the real command-line app in `tmux` at a small size (about 60x24, so its text is large) with a clean home folder and a made-up user. Record `tmux capture-pane -p -e` about 20 times a second, then repaint the recording in xterm.js at film resolution. For a repeatable take, point the app at a local server with scripted replies. That stages the replies, so tell the user, and script only what the product really does.

## Filming a person

Paint the first and last frame of the shot, then have a video model fill between them with a locked camera. Several takes per shot, keep one. Leave drawn lines and text out of the prompt and add them in three.js along the tracked fingertip. Use an invented person.
