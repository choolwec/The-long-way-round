# Notes on surfaces and light

For whoever merges this work and measures it on the laptop. The pictures were drawn in software, so there are **no frame times here**, only counts.

## The switch

- `G.fine.x` in the shaders is 1 when the fine parts are drawn. `Renderer::fine()` decides: **on** when at least one detailed model is loaded **and** ambient occlusion is on.
- So "Detailed models" off, `LWR_DETAIL=0`, or a build without model files draws the old picture. Compared with the build before this work, it was the same to the last pixel in seven views, by day, in the evening and with an overlay.
- The watch over frame times turns ambient occlusion off at its step 4, and the fine parts go with it. The change can be seen, but it happens once and not back and forth. If the laptop gets there often, a smaller step to try first is to keep occlusion and drop only the fine parts.
- The graphics choice "Feel first" is also the default, so it does not turn anything off by itself. To make it do so, `Watch::apply` in `shell.rs` would set one more field of `Quality`, read in `Renderer::fine()`.
- `G.fine.y` is `quality.reach`, `G.fine.z` is how low the sun is (0 to 1).

## Passes

No new full-screen passes and no new render targets. One new draw inside the scene pass: **wear** (wheel tracks, oil, mended trenches, drain lids, dust along the edges), one call for each piece of the map within 560 m, 4 to 7 in the views tried. It multiplies what is there, so it needs no lighting and no shadow reads, and covers only roads and about 2.5 m beside them.

## Texture reads for each point drawn

Shadow reads are the comparisons made for points that face the sun. "Near" means within roughly 120 m, "middle" within 420 m, "far" beyond.

| What is drawn | Before | Now, far | Now, middle | Now, near | Shadow, before / now |
|---|---|---|---|---|---|
| Walls | 1 | 1 | 2 | 3 | 4 / 5 |
| Tiled, thatched and flat roofs, yards | 1 | 1 | 1 to 2 | 2 to 3 | 4 / 5 |
| Ribbed sheet roofs | 1 | 2 | 2 | 3 | 4 / 5 |
| Tar | 4 | 3 | 4 | 5, in the wet 7 | 4 / 5 |
| Grass and open ground | 4 | 3 | 4 | 5 | 4 / 5 |
| Paving, concrete, dirt | 3 | 2 | 2 to 3 | 3 to 4 | 4 / 5 |
| Road paint | 3 | 3 | 3 | 3 | 4 / 5 |
| Vehicles, people, signs: paint, metal, glass, lamps | 3 | **0** | **0** | **0** | 4 / 5 |
| Leaves | 4 | 1 | 1 | 1 | 4 / 5 |
| Water | 2 | 3 | 3 | 5 | 4 / 5 |
| Sky | 2 | 5 | | | none |
| Wear, on top of roads | none | none | 2 | 3 | none |

- The saving on vehicles and leaves is there with the fine parts off as well, and does not change the picture.
- Distances are not cut off hard: each part fades out before its reads stop.
- Rooms behind windows, goods in shops, shutters and curtains are arithmetic only. They are the longest piece of shader, and are worked out only for glass within 130 m.
- With the overlay for areas on, the ground reads one more texture, as before.

## Memory and starting up

| | |
|---|---|
| New texture `grit`: 512 by 512, four channels, with smaller copies | 1.4 MB |
| Wear, for the whole map: `two-years.lwr` / `twenty-years-busy.lwr` | 17 MB / 19 MB |
| For comparison, the road meshes of the same maps | 38 MB / 43 MB |

Wear is made with the road pieces, in the same threads, and only for pieces that changed.

## What to measure, in this order

1. `two-years.lwr`, camera low in the centre, detailed models on and off. Most of the screen is then walls near by.
2. The same in rain, for the extra reads on wet roads.
3. The opening view, mostly walls and land in the middle distance.
4. Building a road while the game runs, for the time to make a piece of road again.

## If it is too slow, take these out first

1. `goods` and `room` in `facade.wgsl`: lower the 130 m in `fine_front` to 60.
2. The fifth shadow read in `shadow_at`: remove the block that adds it, and divide by 4 again.
3. The reads by `near` in `fine_land` and in the tar of `fine_ground`.
4. Wear beyond 250 m: the fade at the end of `fs_wear`, and the 560 m where it is drawn.

## Things to know when changing the look

- `ground::land` puts the share of ploughed land in the unused texture coordinate of the ground mesh. `fine_land` draws rows on the same 210 by 130 m patches as `ground::field`: change both together.
- The numbers of `ground::Mark` are the cases in `fs_wear`.
- The fine layout of windows follows the plain one, so that doors and windows stay where they were. A new facade number needs a case in both `plain_front` and `fine_front`, or it is drawn as bare wall.
- `textureSample` works out its own level of detail and may only be used where all four neighbouring points take the same way through the shader. Inside a branch on distance, use `grit` or `broad`, which are given the size of a pixel.
- Overlays: marks on the road fade to two fifths, and the greying of the city is unchanged.
