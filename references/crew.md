# Who does what

You direct: story, shot list, scene code, final cut and final say. Hand out pieces that need a different skill, or an eye that hasn't seen the film.

| Job | Give it to | Why |
|---|---|---|
| Narration lines and their rhythm | Astra | Wrote tighter, funnier lines than the director's drafts, then fitted them to the beat |
| Pacing review from timecoded contact sheets | Astra | A second editor from another model family |
| Pictures made from a reference: restyles, exact variants | Astra | Its image editing holds character and layout between versions |
| Blender shots of objects: paper, light, cloth | Astra | Real materials and physical light, scripted through Baku ([blender.md](blender.md)) |
| Foley, cut and synced | Astra | 12 generated takes placed within 2 ms of their cue frames |
| Judging voices and takes, checking the mix | a model that opens audio natively, such as Gemini | You can't hear |
| Studying reference films | one research agent per studio or film | Returns cut times and rules, keeps the frames out of your context |
| Cold viewing and critique | a fresh agent with no context | Anyone who has read the script can't be confused by the film |

Astra is `gpt-6.3-astra`, run through Codex. If it isn't available, tell the user before giving its work to another model.

## Where Astra didn't pay off

- **A 3D human.** At its highest effort it rebuilt the character with 27,000 hair strands, and the earlier generated footage still had better hair, skin and acting. Prefer hands, objects and the product.
- **A whole soundtrack.** Asked for score and effects together, it returned good effects and a silent music track. Ask for effects only, and write or source the music separately.
- **What the product already does.** Its page curl looked real, and the product's own animation still won. Check the product first.
- **Scene code for the main film.** Two authors on one timeline drift apart. Give it whole shots that come back as frames.

## Briefing a shot

1. Make the target first: a still or paint-over of the look. "Ten times better" gives nothing to aim at.
2. Write a `brief.md` in its own folder: what the viewer must understand, frame-by-frame timing, inputs, exact deliverables (size, frame range, alpha), spend limit, CPU limit.
3. Ask for three test frames before the full render, and look at them. Too-fast motion turns to blur, and that was the brief's fault both times it happened.
4. Have it render transparent frames and export any tracked point, such as a fingertip, as JSON so your scene can line up with it.
5. Compare its shot beside the current one and keep the better one, whatever it cost.

Effort: high for shots, extra high for sound. Highest effort took hours and rarely changed which take won.

Start it with the host's delegate tool, or directly:

```bash
codex exec -m gpt-6.3-astra -c model_reasoning_effort='"high"' -s workspace-write \
  -c sandbox_workspace_write.network_access=true -i target.jpg -o report.md \
  "Read brief.md in this folder and do it. Work only in this folder."
```

Long sessions with many images can hit the request size limit. Start a fresh one that points at the files.

Before trusting a listener, have it tell you the first words and the kind of voice in a clip you know.
