# Engine

`renderAt(frame)` draws one frame from its number alone, so frames render in any order, on several workers, and resume.

## A scene

An async maker that returns `{scene, bg, update(t), draw(g,t), drawBack(g,t), n(t), shutter, look, free}`. `t` is seconds from the scene's own cut.

- `update(t)` sets every position from `t` and calls `setCam`. It runs once per sub-frame, so keep no state and accumulate nothing.
- `draw(g,t)` paints crisp 2D text over the finished frame. Use `rise` for captions.
- `n` is the sub-frame count: 1 for still type, 16 by default, 32 or more for fast moves.
- `look` sets `{bloom, vig, grain, expo, fade}`.
- `drawBack` paints text behind the 3D, shown through a `backText()` plate.

Blur, depth of field (`ap` in `setCam`) and antialiasing all come from averaging those sub-frames.

## Traps

- **Ghosts.** A state flip inside a sub-frame average shows both states at once. Flip on `Math.round(t*FPS)/FPS` and put cuts and flips on whole frames.
- **Stepped blur.** The sub-frame stride must share no factor with `n`. `shoot` handles this; keep it if you edit the loop.
- **Soft pictures.** Overlay an 8x crop on the 4x capture where the camera lands, and keep mipmaps and anisotropy on.
- **Order.** Pictures are transparent with no depth write, so set `renderOrder` by hand.
- **Memory.** Load textures in the maker and `drop(url)` them in `free`. Chromium dies on a full set of 8x captures.
- **Random.** Use `rnd(n)`, never `Math.random()`.

## Speed

Software WebGL runs at roughly 0.4 s a frame for a light scene and several seconds for a heavy one, per 4 workers. Judge with sheets and render the full film once. Frames are PNG, so check free disk space first: long projects have reached 19 GB.
