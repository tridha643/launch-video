# Sound

Everything reads its time from one `cues.json` (`{"seconds", "cues": [{"what", "frame"}]}`), so a recut moves picture and sound together. The two scripts in `../examples/` are finished soundtracks from real films. They need their own samples to run, so borrow functions rather than running them.

- `examples/mix_narrated.py`: 60 s with voice, music and effects synthesised in numpy (key, click, snap, thud, whoosh, bell, impact, pen).
- `examples/score_piano.py`: 17 s of sampled felt piano plus foley, with no voice.

## Shape

- Every picture cut gets a sound with a clear start on that exact frame. `check.py film.mp4 cues.json` flags a cut with no hit.
- Silence is the strongest effect: about 0.1 s of nothing before a big landing, or a hard stop to black for about 1.3 s before the product.
- For a short: sparse single notes, a build as the cuts speed up, the hard stop, then one full chord on the logo.
- Give each side its own voice, such as a low note for the user's turn and a high one for the agent's.

## Voice

- Two voices at most: a warm, understated narrator and, if needed, a grounded adult "you". A cute or childlike read gets rejected.
- Lines are two to six words and land on the beat with the picture. Generate several takes, then cut lines from the best ones.
- Spell names the way they sound in the script given to text to speech.

## Mix

- Voice clears music and effects by about 9 dB in 300-4000 Hz. Duck the bed and open a pocket in that band.
- Music under effects: dip it for about 40 ms before each fast cut so the hit still lands. A wash of reverb over fast cuts buries everything.
- Master to -14 LUFS with peak below -1 dBFS.
- Compare band levels between sections to catch a dull or boomy mix, since you can't hear it.
