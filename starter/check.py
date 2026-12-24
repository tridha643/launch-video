#!/usr/bin/env python3
"""check.py film.mp4 [cues.json] : needs numpy. cues = {"seconds":17,"cues":[...]} or just the list [{"what":"name","frame":45}, ...]
Reports size, loudness, one-frame glitches, black runs, and whether each cue has an audible hit."""

import json, re, subprocess, sys
import numpy as np

f = sys.argv[1]
run = lambda *c: subprocess.run(c, capture_output=True)
print(
    run(
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,width,height,nb_frames:format=duration,size",
        "-of",
        "compact",
        f,
    ).stdout.decode()
)
s = run("ffmpeg", "-hide_banner", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-").stderr.decode()
s = s[s.rindex("Summary") :]
g = lambda k: float(re.search(k, s).group(1))
print(f"loudness {g(r'I:\s+(-?[\d.]+)')} LUFS (want -14), peak {g(r'Peak:\s+(-?[\d.]+)')} dBFS (want < -1)")
v = (
    np.frombuffer(
        run("ffmpeg", "-v", "error", "-i", f, "-vf", "scale=96:54", "-pix_fmt", "gray", "-f", "rawvideo", "-").stdout,
        np.uint8,
    )
    .reshape(-1, 54, 96)
    .astype(float)
)
d = lambda a, b: np.abs(a - b).mean((1, 2))
near, skip = d(v[1:], v[:-1]), d(v[2:], v[:-2])
print(
    "one-frame glitches at",
    [i + 1 for i in range(len(skip)) if min(near[i], near[i + 1]) > 6 and skip[i] < 0.35 * min(near[i], near[i + 1])]
    or "none",
)
print("black frames at", [i for i, m in enumerate(v.mean((1, 2))) if m < 3] or "none")
if len(sys.argv) > 2:
    SR = 48000
    x = np.frombuffer(
        run("ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-").stdout, np.float32
    )
    e = np.sqrt(np.convolve(np.diff(x, prepend=0) ** 2, np.ones(144) / 144, "same"))
    q = json.load(open(sys.argv[2]))
    for c in q["cues"] if isinstance(q, dict) else q:
        i = int(c["frame"] / 30 * SR)
        a, b = e[max(0, i - 1440) : max(1, i - 192)], e[i : i + 1440]
        if len(a) and len(b):
            r = 20 * np.log10((b.max() + 1e-9) / (np.percentile(a, 80) + 1e-9))
            print(f"{c['what']:16s} {r:6.1f} dB{'  <- cut has no hit' if r < 3 else ''}")
