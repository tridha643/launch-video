# Blender, through Baku

Use [Baku](https://github.com/anomalyco/baku) (`ba`) for shots that need real light and physical materials: a logo made of solid letters, paper, metal, cloth. It keeps headless Blender 5.3 warm and is driven by JavaScript with Blender's own API names, so a round is one script and one picture. Keep product UI in three.js, where text stays sharp and frames are cheap.

In the Draugh film, Baku made the closing shot where the logo's letters land. The rest of the film's 3D is three.js.

Install it and its own skill, which has the full guide:

```bash
curl -fsSL https://anoma.ly/release/baku/cli/stable/install | sh
cp -r ~/.local/share/baku/current/skills/baku <your skills folder>/
```

## Loop

```bash
export BAKU_RUNTIME_DIR=$PWD/.ba        # one per project; add BAKU_GPU=0 on a machine with no GPU
ba --session logo script logo.js --root "$PWD"
ba --session logo render.contact_sheet --path "$PWD/check.png" --frames '[1,15,30]' --samples 8
ba --session logo render.sequence --out_dir "$PWD/seq" --frame_start 1 --frame_end 80 --device CPU --samples 64
ba --session logo daemon stop
```

- Set the engine to `CYCLES` in the script on a machine with no GPU. The fast `workbench` preview needs one.
- Flags use underscores (`--out_dir`). Frames come out as `frame_0001.png`.
- Give each shot its own `--session`, and limit CPU with `nice` and `taskset` while the film is rendering.
- Set `film_transparent` for shots that sit over a three.js background, then load the frames as a full-frame picture sequence, one file per film frame.
- Match the film's colours in the script by converting sRGB hex to linear, and use the Khronos PBR Neutral view transform, which keeps brand colours true.
- Keyframe on whole frames at 30 fps, and keep the frame number of each hit in `cues.json`.
- Budget 7-30 s a frame on a CPU for a full character or cloth shot.
