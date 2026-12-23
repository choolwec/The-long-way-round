# Job: surfaces and light

Roads, land, walls, water and sky: the largest part of every picture, all drawn by shaders. There are no texture files.

**Yours:** `crates/render/src/shaders`, `crates/render/src/gpu.rs`, `crates/render/src/ground.rs`, and in `crates/render/src/renderer.rs` only textures, passes and settings, not the drawing of models and props.

**Speed comes first here.** The game is meant for a laptop whose graphics share the processor's memory, and what is done for every point of the screen is paid for in every picture. Prefer detail that is only worked out near the camera and fades out with distance. No new full-screen passes. Make new noise once at the start into a small texture with mipmaps, instead of working it out for every point. Everything heavier than today goes behind `G.look`-style switches that the lowest picture setting turns off. Turning detailed models off must turn the new heavy parts off as well.

**Do**, in this order, with a picture before and after each
1. Fronts of buildings (`facade.wgsl`): depth in window openings by shifting the pane with the view, frames, sills, curtains and blinds, rooms behind the glass near by, varied lit windows at night, streaks of dirt below sills, plaster that is not one flat colour. Shop fronts with goods and shutters.
2. Roads: grain, tyre marks along the lanes, oil at stop lines, patched trenches, worn paint edges, wet reflections and puddles, sand at the edges of dirt roads.
3. Land: grass with tufts and colour changes, red earth, paths; no visible repeating from high up.
4. Roofs: tiles, ribbed sheets with rust, bitumen with seams.
5. Water: moving ripples, a shallow edge, sky in it.
6. Light: warmer low sun, softer shade, better haze with distance; keep midday clear and readable.

Overlays, road paint, signals, brake lights and indicators must stay as easy to read as today. The pictures here are drawn in software, so frame times mean nothing: count texture reads and passes before and after, and write them in `docs/models/surfaces-notes.md` for measuring on the laptop.
