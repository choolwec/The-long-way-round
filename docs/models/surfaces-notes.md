# Notes on surfaces and light

For whoever merges this work and measures it on the laptop. The pictures were drawn in software, so there are **no frame times here**, only counts.

## The laptop, and what was changed for it

The first version was measured on the laptop with an integrated Radeon: drawing the city took about twice as long as before, and roughly half of that was work on pixels. This is the second version. The pictures look the same but for small things: paths run elsewhere, washing has other colours, and grass between 120 and 400 m is smoother.

- Depth of windows, rooms, shutters, sills, grilles, grain, cracks, tufts and seams end at **120 m**, and grain at 60 m. They fade out before that, and what they turn into is the same as what stands further off, so nothing jumps.
- Pieces of the map with nothing inside 160 m are drawn with **shorter shaders** (`fs_far` in `facade.wgsl` and `scene.wgsl`), which do not contain the near parts at all. Vehicles, trees and props have their own (`fs_thing`), without the ground.
- A bare wall ends early: the pane, the room and the sun in the opening are only worked out inside an opening.
- What is the same for the whole picture (light in the shade, thickness of the air) is worked out once by the processor, in `G.shade` and `G.fine`.
- The size of a pixel on the ground comes from the distance and the angle, and not from derivatives.

## The third round, from pictures on the laptop

- **Paving in town**: bare places are rare and small, in dull olive and grey-brown. Weeds and dust follow the joints between slabs. The strip behind a pavement is trodden grey between offices and works (`town` in `Wear::segment`), and red dust beside other roads is weaker.
- **Open country**: rows are gone from the land. Only a dozen metres around a real field show turned soil in faint rows, that end at 0.25 m to a pixel, and nothing of it comes near a road or between two fields. The rest is dry grass, thin soil, scrub in clumps and the footpaths.
- **Lawns**: a quieter green with straw and worn places a few metres wide, parks included. Between small houses grass now holds on in patches.
- **Red skies**: light in the shade is nearly neutral and a quarter brighter while the horizon is red, sunlight is a little yellower, and land and dirt roads give up some red. `red` in `Renderer::draw` says how red the horizon or the sunlight is: 1 at sunset, a little at eight in the morning, 0 in the middle of the day and in the night. The sky itself has not changed.

## The switch

- `G.fine.x` in the shaders is 1 when the fine parts are drawn. `Renderer::fine()` decides: **on** when at least one detailed model is loaded **and** ambient occlusion is on.
- So "Detailed models" off, `LWR_DETAIL=0`, or a build without model files draws the old picture. Compared with the build before this work, it was the same to the last pixel in 13 views, by day, in the evening, at night, in rain and with an overlay.
- The watch over frame times turns ambient occlusion off at its step 4, and the fine parts go with it. The change can be seen, but it happens once and not back and forth. If the laptop gets there often, a smaller step to try first is to keep occlusion and drop only the fine parts.
- The graphics choice "Feel first" is also the default, so it does not turn anything off by itself. To make it do so, `Watch::apply` in `shell.rs` would set one more field of `Quality`, read in `Renderer::fine()`.
- `G.fine.y` is the width of a pixel one metre away, `G.fine.z` how low the sun is (0 to 1), `G.fine.w` 1 in clear air and 0 in fog. `G.jitter.w` is how red the sky is (0 to 1).

## Cost on a Radeon, without having one

Mesa can compile shaders for a Radeon that is not there. These are its estimates for the "Renoir" chip, for one kind of surface at a time, in cycles for a group of points: lower is better, and only the proportions mean anything. The driver on Windows is another one, so measure.

| Surface | Before this work | First version | Now, far | Now, near |
|---|---|---|---|---|
| Tar | 921 | 1,499 | 906 | 1,018 |
| Paving | 998 | 1,765 | 1,127 | 1,215 |
| Open country | 1,256 | 2,911, more in rows | 1,326 | 1,838 |
| Lawns, earth between houses | 1,256 | 2,911 | 1,343 | 1,888 |
| Open ground in the middle of town | 1,256 | 3,761 | 1,277 | 1,572 |
| Wall of a house, away from a window | 2,062 | 4,946 | 1,889 | 1,103 |
| Window of a house, at most | 2,062 | 4,946 | 1,889 | 3,058 |
| Window of an office, at most | 1,826 | 3,573 | 1,804 | 2,472 |
| Glass tower, at most | 1,695 | 3,862 | 1,633 | 2,293 |
| Tiled roof | 870 | 1,832 | 1,064 | 1,363 |
| Flat roof | 765 | 2,390 | 875 to 1,260 | 1,447 to 1,829 |
| Vehicle | 1,175 | 1,592 | 1,113 | |
| Leaves | 888 | 1,152 | 823 | |
| Water | 1,344 | 2,140 | 1,733 | |
| Sky | 549 | 890 | 806 | |
| Wear on a road, on top of the tar | none | 1,458 | none | 925 |

"At most" adds up every kind of opening in the shader, of which a point takes one.

How many points the chip can work on at once depends on the registers that a shader needs, whichever way it takes. This mattered as much as the sums:

| Shader | Before | First version | Now, near | Now, far |
|---|---|---|---|---|
| Buildings: registers, groups at once | 48, 5 | 84, 3 | 64, 4 | 48, 5 |
| Ground: registers, groups at once | 40, 6 | 64, 4 | 40, 6 | 40, 6 |

The steps are at 40, 48, 64 and 84. Buildings now need 60 and 46, so **a few more values kept alive in `fine_front` push it over**. That is why `Open` is packed into whole numbers and why the order in `fine_front` is as it is.

To repeat this: a small Vulkan program that makes the pipelines and asks for `VK_KHR_pipeline_executable_properties`, run with `RADV_FORCE_FAMILY=RENOIR` and `VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json`. `ACO_DEBUG=liveinfo RADV_DEBUG=shaders` shows where registers run out.

## Passes

No new full-screen passes and no new render targets. One new draw inside the scene pass: **wear** (wheel tracks, oil, mended trenches, drain lids, dust along the edges), one call for each piece of the map within 190 m, none to 4 in the views tried. It multiplies what is there, so it needs no lighting and no shadow reads, and covers only roads and about 2.5 m beside them. Two more pipelines are made at the start, for the far pieces.

## Texture reads for each point drawn

Shadow reads are the comparisons made for points that face the sun: four from the close map as before, and now two instead of four from the wide one.

| What is drawn | Before | Far | Within 120 m | Within 60 m |
|---|---|---|---|---|
| Walls | 1 | 1 | 2 | 3 |
| Tiled roofs, seats | 1 | 1 | 1 | 1 |
| Other roofs, yards | 1 | 1 | 2 | 2 |
| Pools in yards | 1 | 2 | 2 | 2 |
| Tar | 4 | 1 | 2, in the wet 3 | 3, in the wet 4 |
| Grass | 4 | 1 to 2 | 3 | 4 |
| Paving, dirt, paint | 3 | 1 | 2 | 2 |
| Concrete | 3 | 1 | 2 to 3 | 2 to 3 |
| Stone on props | 3 | 1 | 1 | 1 |
| Vehicles, people, signs | 3 | **0** | **0** | **0** |
| Leaves | 4 | 1 | 1 | 1 |
| Water | 2 | 2 | 4 within 180 m | 4 |
| Sky | 2 | 2 where it is clear, 4 in a cloud | | |
| Wear, on top of roads | none | none | 1, to 190 m | 1 |

- The saving on vehicles and leaves is there with the fine parts off as well, and does not change the picture. Steep banks read one more.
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
2. The opening view, mostly walls and land in the middle distance. This should now cost about the same as before the work.
3. The first in rain, for the ripples on wet roads.
4. Building a road while the game runs, for the time to make a piece of road again.

To tell pixels from shapes, make the window small: what does not get faster is not the work of these shaders.

## If it is still too slow, take these out first

1. The near parts of walls sooner: the 75 and 120 m in `fine_front`. The 160 m in `renderer.rs` is for the longest of the distances and stays 40 m above it.
2. `goods` and `room` in `facade.wgsl`: a flat dark colour in their place.
3. The reads by `close` in `fine_land`, `fine_front` and the tar of `fine_ground`.
4. Wear: the fade at the start of `fs_wear`, and the 190 m where it is drawn.

## Things to know when changing the look

- `ground::turned` puts two things in the unused texture coordinates of the ground mesh: how near the closest field is (40 at its edge, 0 from 40 m away) and the place across its rows. Fields are the yards with a floor of `yards::CROPS` and more than 24 m deep. So the pieces of ground are made after the yards, and again when a field near them comes or goes.
- `fine_land` treats built-up shares below 0.24 as open country, about 0.3 as gardens and lawns, about 0.5 as earth between small houses and from 0.6 as paved. They are the numbers in `ground::land`.
- The numbers of `ground::Mark` are the cases in `fs_wear`.
- Doors and windows stand where the plain ones do. A new facade number needs a case in `plain_front` and in `opening`, or it is drawn as bare wall.
- The far branch of `fine_front` and the near one must give the same picture where `near` is 0. To check, let the near one run everywhere and compare a view from far away.
- `textureSample` works out its own level of detail and may only be used where all four neighbouring points take the same way through the shader. Inside a branch on distance, use `grit` or `broad`, which are given the size of a pixel as a logarithm.
- Overlays: marks on the road fade to two fifths, and the greying of the city is unchanged.
