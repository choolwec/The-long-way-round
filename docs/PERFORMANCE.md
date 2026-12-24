# Speed on the laptop

All figures are from the owner's laptop: Ryzen 5 4500U, Radeon graphics, 16 GB of memory, Windows 11, screen 1920 by 1080, on mains power. Targets: never slower than 33.3 ms a frame, and 16.7 ms in ordinary play if possible.

To repeat a measurement:

- Processor: `cargo run --release -p the-long-way-round --example pace -- docs/testing/saves/twenty-years-busy.lwr 10000`
- Graphics: `target/release/the-long-way-round.exe --bench docs/testing/saves/two-years.lwr --seconds 5`. It flies fixed paths in the real window, full screen, without waiting for the screen and without lowering the resolution. `--only night` runs the parts with that word in the name, `--size 1280x720` uses a window. The result is also written to `lwr-bench` in the temporary folder. The player's cities are not touched.

"Processor" leaves out waiting for the graphics card. "Graphics" is the mean of each drawing pass by the card's own clock.

## 23/12/2026, before any change (version 2.1.0)

Built with Rust stable for `x86_64-pc-windows-msvc`. Building took 9 min 16 s; all 83 tests pass.

### Processor

| Vehicles on the road | City step, median / 95th / worst | Frame, processor only, median / 95th / worst |
|---|---|---|
| 4,853 | 1.8 / 4.5 / 5.9 ms | 1.4 / 2.0 / 7.4 ms |
| 9,707 | 3.4 / 8.3 / 14.2 ms | 1.7 / 2.5 / 7.9 ms |

### Graphics (Vulkan, 5 s for each part)

| Part | two-years: frames a second | median / 95th / worst, ms | twenty-years-busy: frames a second | median / 95th / worst, ms |
|---|---|---|---|---|
| high | 63 | 15.8 / 17.9 / 29.7 | 56 | 17.3 / 20.7 / 29.2 |
| street | 80 | 12.4 / 13.3 / 24.1 | 77 | 12.9 / 14.1 / 25.4 |
| high, 4x | 63 | 15.7 / 18.4 / 29.4 | 58 | 17.0 / 18.6 / 28.8 |
| street, 4x | 83 | 12.0 / 12.9 / 23.5 | 75 | 13.3 / 15.0 / 25.3 |
| high, night | 61 | 16.1 / 18.3 / 27.9 | 55 | 17.8 / 20.7 / 27.5 |
| street, night | 76 | 13.0 / 14.1 / 25.7 | 75 | 13.2 / 14.7 / 25.9 |
| high, rain | 66 | 15.0 / 16.5 / 24.4 | 59 | 16.7 / 19.7 / 28.5 |
| street, rain | 83 | 12.0 / 12.9 / 24.2 | 76 | 13.0 / 14.6 / 24.9 |
| high, Balanced | 60 | 16.5 / 18.2 / 27.6 | 54 | 18.0 / 21.5 / 29.4 |
| street, Balanced | 77 | 12.9 / 13.9 / 25.8 | 74 | 13.4 / 15.5 / 24.9 |
| high, Look first | 59 | 16.8 / 18.6 / 28.8 | 51 | 19.2 / 23.0 / 32.9 |
| street, Look first | 73 | 13.5 / 14.8 / 28.1 | 69 | 14.3 / 16.2 / 26.2 |
| high, no shadows | 78 | 12.7 / 14.0 / 25.0 | 72 | 13.6 / 15.8 / 24.4 |
| street, no shadows | 95 | 10.2 / 11.2 / 121.1 | 91 | 10.7 / 12.1 / 85.8 |
| high, no occlusion | 74 | 13.2 / 15.4 / 25.5 | 64 | 15.4 / 18.7 / 31.3 |
| street, no occlusion | 87 | 11.3 / 13.2 / 22.4 | 82 | 12.0 / 13.8 / 23.7 |

In the busy city seen from high up, the graphics card spends 16.2 ms: scene 6.8, near shadow 2.9, resolve 2.9, final 1.9, shade 1.1, occlusion 0.5. The most triangles in a frame were 4.6 million by day and 5.0 million at night. The processor's part of a frame is 4 to 5 ms, so the graphics card sets the pace.

One long frame of 86 to 121 ms came in "street, no shadows" in both cities. Its cause is not known yet.

### Vulkan and Direct3D 12 (twenty-years-busy, 4x, 6 s for each part)

| Part | Vulkan, median / 95th / worst | Direct3D 12, median / 95th / worst |
|---|---|---|
| high, 4x | 16.5 / 19.9 / 25.2 ms | 17.0 / 21.8 / 37.0 ms |
| street, 4x | 13.2 / 15.3 / 24.9 ms | 12.7 / 16.5 / 28.4 ms |

Vulkan stays first.

Not measured yet: battery power, and speed and memory after 30 minutes.

## 23/12/2026, detailed models: first vehicles and trees

`twenty-years-busy.lwr`, night, 5 s for each part. A second run of the same part can differ by about a tenth.

| Part | No detailed models | With them | With them, and lighter shadows |
|---|---|---|---|
| street, night: frames a second | 75 | 58 | 71 |
| street, night: median / 95th / worst, ms | 13.1 / 15.1 / 24.1 | 16.9 / 20.8 / 27.6 | 13.9 / 16.1 / 26.7 |
| street, night: near shadow, ms | 2.7 | 5.4 | 3.0 |
| high, night: frames a second | 56 | 55 | 53 |

**Lighter shadows (kept).** Vehicles beyond 26 m and trees in blocks more than 30 m away now throw the shadow of their simplest shape. In a street picture of `two-years.lwr` this took the triangles from 3.3 to 2.4 million, with no difference to be seen.

## 23/12/2026, first drafts of all nine jobs together

`twenty-years-busy.lwr`, night, 4 s for each part. Pictures: far better than before in every view.

| Step | high: frames a second | high: graphics, ms | street: frames a second | street: graphics, ms |
|---|---|---|---|---|
| Detailed models off | 57 | 15.7 | 75 | 11.6 |
| All drafts, shadows as before this step | 48 | 19.4 | 44 | 20.8 |
| Props beyond 20 m throw the shadow of their simplest shape, small ones beyond 90 m none; trees keep theirs to 90 m, because the simple one showed corners | 45 | 20.2 | 49 | 18.6 |
| Newer drafts | 47 | 19.8 | 48 | 19.1 |
| The scene is held in half the memory (`Rg11b10Ufloat`), the past pictures as before | 48 | 19.0 | 51 | 18.0 |
| Lighter middle and far versions from seven of the nine jobs | 54 | 16.9 | 55 | 16.5 |

At half the drawing size the scene pass falls from 9.9 to 7.2 ms high up and from 9.0 to 6.1 ms in a street, so shapes cost more than pixels. The most triangles are in distant trees, then in vehicles (`TALLY=1` with `play … shot:x` lists them). The agents were asked for lighter middle and far versions, and for cheaper shaders.

Memory with the drafts in, `twenty-years-busy.lwr` after 25 s: 977 MB in use, 866 MB of its own. All 83 tests pass, the five saved cities open, and 1,500 steps of random input (`two-years.lwr`) found no fault.

## 23/12/2026, lighter models from all nine jobs and cheaper shaders

Vulkan, mains power, 4 s for each part. All 83 tests pass. The scene pass in the busy city at night fell from 8.2 to 6.4 ms high up and from 7.7 to 5.8 ms in a street.

| Part | two-years: frames a second | median / 95th / worst, ms | twenty-years-busy: frames a second | median / 95th / worst, ms | Most triangles |
|---|---|---|---|---|---|
| high | 69 | 14.1 / 18.0 / 23.9 | 65 | 15.1 / 17.4 / 28.0 | 3,934,520 |
| street | 68 | 14.6 / 16.0 / 20.5 | 66 | 15.0 / 16.8 / 27.6 | 2,804,286 |
| high, 4x | 69 | 14.4 / 16.7 / 26.8 | 63 | 15.7 / 18.8 / 22.7 | 3,937,076 |
| street, 4x | 68 | 14.6 / 16.3 / 17.7 | 65 | 15.3 / 17.2 / 32.0 | 3,051,886 |
| high, night | 66 | 14.9 / 17.8 / 27.1 | 62 | 15.8 / 19.3 / 30.8 | 4,381,899 |
| street, night | 66 | 15.1 / 16.5 / 28.0 | 64 | 15.4 / 17.4 / 27.7 | 3,070,980 |
| high, rain | 66 | 14.5 / 19.1 / 23.4 | 65 | 15.1 / 18.1 / 30.6 | 3,936,380 |
| street, rain | 67 | 14.9 / 16.4 / 26.1 | 66 | 15.2 / 16.8 / 18.7 | 2,838,590 |
| high, Balanced | 64 | 15.5 / 18.3 / 28.1 | 61 | 16.2 / 19.4 / 28.4 | 3,938,542 |
| street, Balanced | 64 | 15.3 / 17.9 / 26.9 | 62 | 15.9 / 18.1 / 26.0 | 2,696,690 |
| high, Look first | 61 | 16.2 / 18.4 / 32.2 | 58 | 17.0 / 20.4 / 28.9 | 3,925,749 |
| street, Look first | 60 | 16.6 / 18.6 / 21.1 | 59 | 16.9 / 19.0 / 30.3 | 2,903,552 |
| high, no shadows | 83 | 12.0 / 13.3 / 24.3 | 80 | 12.3 / 13.9 / 20.0 | 1,374,768 |
| street, no shadows | 83 | 11.9 / 13.6 / 24.4 | 84 | 11.9 / 13.3 / 23.3 | 1,344,048 |
| high, no occlusion | 75 | 13.1 / 14.7 / 26.0 | 70 | 14.0 / 17.2 / 25.0 | 3,927,009 |
| street, no occlusion | 80 | 12.4 / 13.9 / 23.9 | 76 | 12.9 / 14.9 / 24.2 | 2,704,549 |
| high, night, half size | 77 | 12.3 / 13.9 / 130.3 | 74 | 13.1 / 15.5 / 83.0 | 4,362,030 |
| street, night, half size | 81 | 12.2 / 13.6 / 23.8 | 79 | 12.5 / 14.2 / 21.3 | 2,919,184 |

## 23/12/2026, growth of the town

Each time the town grew, the pieces of the map were brought up to date on the thread that draws. Yards and trees of the whole city were copied and planted again. Now only the pieces near a change are. Time for one such update in `two-years.lwr`, running at speed 3:

| | Before, ms | After, ms |
|---|---|---|
| New buildings only | 31.4 to 32.9 | 11.5 to 14.9 |
| New buildings and streets | 61.9 | 28.9 |

Each partial update was compared with a full one in `fuzz:11,4000` and in 200 s of growth: 11 updates, no tree or yard differed.

Adding streets also rebuilds the network of lanes, about 45 ms in `twenty-years-busy.lwr`, while drawing waits for the city. When a frame has waited more than 12 ms, the new pieces of the map now follow in the next frame. The longest frame, which falls in the part "street, no shadows", went from 91.9 to 63.7 ms and from 83.2 to 76.1 ms. Before any change it was 86 to 121 ms.

All parts again with the final changes, 5 s each:

| Part | two-years: frames a second | median / 95th / 99th / worst, ms | twenty-years-busy: frames a second | median / 95th / 99th / worst, ms |
|---|---|---|---|---|
| high | 66 | 15.0 / 17.9 / 19.0 / 27.6 | 65 | 15.3 / 17.1 / 19.9 / 27.4 |
| street | 61 | 15.6 / 21.6 / 24.8 / 25.3 | 65 | 15.1 / 17.2 / 18.9 / 28.2 |
| high, 4x | 63 | 15.4 / 18.6 / 19.8 / 27.2 | 64 | 15.5 / 18.3 / 20.8 / 27.6 |
| street, 4x | 65 | 15.4 / 16.8 / 18.4 / 28.0 | 65 | 15.3 / 17.2 / 19.2 / 27.7 |
| high, night | 64 | 15.5 / 17.3 / 19.6 / 29.4 | 62 | 15.9 / 18.3 / 21.5 / 27.8 |
| street, night | 64 | 15.6 / 17.0 / 18.6 / 28.9 | 64 | 15.4 / 17.2 / 18.8 / 28.1 |
| high, rain | 66 | 14.9 / 17.2 / 18.7 / 28.6 | 64 | 15.4 / 17.6 / 20.0 / 27.8 |
| street, rain | 65 | 15.3 / 17.1 / 18.9 / 28.1 | 66 | 15.0 / 16.5 / 17.2 / 28.3 |
| high, Balanced | 62 | 15.9 / 17.3 / 19.7 / 30.0 | 61 | 16.1 / 18.8 / 20.5 / 30.8 |
| street, Balanced | 63 | 15.9 / 17.6 / 18.7 / 28.8 | 61 | 16.2 / 19.4 / 21.1 / 29.5 |
| high, Look first | 59 | 16.8 / 18.4 / 21.4 / 29.4 | 58 | 17.1 / 19.8 / 21.7 / 29.0 |
| street, Look first | 58 | 17.0 / 19.3 / 20.6 / 29.7 | 59 | 16.8 / 18.7 / 20.7 / 31.6 |
| high, no shadows | 80 | 12.4 / 13.3 / 14.1 / 24.5 | 79 | 12.5 / 14.1 / 16.6 / 25.4 |
| street, no shadows | 81 | 12.2 / 13.4 / 14.1 / 63.7 | 81 | 12.0 / 13.1 / 14.2 / 76.1 |
| high, no occlusion | 73 | 13.6 / 14.7 / 17.9 / 27.7 | 71 | 13.9 / 15.8 / 17.9 / 25.9 |
| street, no occlusion | 77 | 12.9 / 14.2 / 15.3 / 25.3 | 76 | 13.0 / 14.5 / 16.8 / 23.3 |
| high, night, half size | 76 | 12.9 / 14.2 / 17.5 / 24.6 | 74 | 13.3 / 16.4 / 18.7 / 25.1 |
| street, night, half size | 78 | 12.6 / 14.3 / 15.8 / 25.4 | 79 | 12.6 / 13.9 / 15.6 / 23.9 |

## 23/12/2026, 30 minutes without a break (version 2.2.0)

`twenty-years-busy.lwr` at 4x, mains power, 15 minutes high up and then 15 minutes in a street.

| | Frames a second | median / 95th / 99th / worst, ms |
|---|---|---|
| high, 4x | 62 | 15.8 / 18.2 / 22.0 / 85.4 |
| street, 4x | 66 | 15.0 / 17.7 / 21.1 / 77.4 |

These are the same as in runs of 5 s, so heat does not slow it down. Memory: 950 MB in use after one minute and 954 MB near the end; private memory 853 and 867 MB. The longest frames come when streets are added.

Not measured yet: on battery.

## Third round, 23/12/2026 (not finished)
Busy city, laptop on mains power, 5 s a view, frames a second:

| | Look first (900 lines) | Balanced (810 lines) |
|---|---|---|
| Before | 55 to 57 | 60 to 61 |
| Kept picture in 32 bits | 57 to 58 | 61 |

The final pass went from 1.7 to 1.4 ms. The resolve pass did not change (2.8 to 2.9 ms).

**After the merge of the new towers, flats, plots, far trees, gardens and ground** (commit 681aa6e, all 18 parts, both cities, default size of 720 lines unless named). Frames a second, 2.2.0 first:

| | Busy city | Two years |
|---|---|---|
| High | 65, now 61 | 66, now 62 |
| Street | 65, now 62 | 61, now 63 |
| High, 4x | 64, now 59 | 63, now 64 |
| High, night | 62, now 58 | 64, now 62 |
| Street, night | 64, now 60 | 64, now 60 |
| High, rain | 64, now 58 | 66, now 63 |
| High, Balanced | 61, now 56 | 62, now 56 |
| High, Look first | 58, now 54 | 59, now 56 |

The main drawing pass ("scene") takes about 1 ms longer (6.2 to 7.1 ms, high, busy city). That outweighs the 0.3 ms saved in the final pass. The worst frame is 24 to 34 ms, or 86 ms when the town adds streets.

So the default stays at 720 lines, and the busy city needs about 1 ms back before this is packaged: in the busy city, high at 4x, high at night and both rain views are now under 60. Look first at the ground shader, then at the small things in yards and plots. It has not been measured which of them costs the most.

**First saving, version 2.3.0** (commit f6407be, counted in the cloud and not yet timed on the laptop). Worn borders end at 1 km, small yard things at 2 km, and beds and borders throw no shadow. In five views of the busy city, triangles fell by 4 to 6 percent (high: 2.74 to 2.64 million) and draws by 6 to 10 percent (high: 2,019 to 1,892), and pictures looked the same.

Merge by merge on the laptop (busy city, one run of 5 s a view, so 0.3 ms may be chance), the main drawing pass, high / street: before the merges 6.5 / 5.9 ms; with the first towers and yards 7.0 / 6.3; with homes 7.1 / 6.6; with the ground 7.0 / not measured. So the ground shader is not the cause.

**Two more savings** (counted in the cloud, not yet timed on the laptop), each a commit of its own so that it can be measured and undone:

| Commit | What | High, busy city: triangles, draws |
|---|---|---|
| f6407be | first saving, above | 2.64 million, 1,892 |
| 244a9ec | props end where they would cover less than 2.5 points of the picture | 2.63 million, 1,857 |
| e59ecc8 | trees over 1.1 km away have about half the triangles | 2.47 million, 1,857 |

Together with the first, that is 10 percent fewer triangles and 8 percent fewer draws than 4935acb in the high view. Pictures before and after were compared in eight views, and the trees also enlarged four times; no difference was seen.

**On the laptop, 23/12/2026** (busy city, 720 lines, frames a second):

| | f6407be | f475679 |
|---|---|---|
| High | 60 | 64 |
| Street | 60 | 61 |
| High, 4x | 59 | 62 |
| Street, 4x | 60 | 61 |
| High, night | 56 | 61 |
| Street, night | 59 | 60 |
| High, rain | 60 | 62 |
| Street, rain | 61 | 62 |

At f475679 the main drawing pass takes 6.2 ms high and 6.7 ms in a street. Balanced gives 58 and Look first 52 to 55, so the default stays at 720 lines. Version 2.3.0 was built from this commit.

Two years: 56 to 61 in one full run, and 50 to 60 in the street views in a second one, where 6b82c1d gave 46 to 65. Other programs were using the processor, so these figures are not to be trusted and need a quiet run. f6407be gave 60 to 63 there earlier.

Since 6b82c1d the largest cost came from the second merges of towers, trees and yards together: about 0.65 ms high and 0.4 ms in a street.

**Two-year city at f475679, quiet run** (23/12/2026), frames a second: high 61, street 59, high at 4x 63, street at 4x 58, high at night 61, street at night 56, high in rain 61, street in rain 59. Three more runs of street at night gave 58 to 62, so one run can be out by about 5. In the street the near shadows take 3.1 to 4.0 ms and the main pass 6.6 to 6.7 ms. Version 2.3.1 changes nothing that is drawn, and moving vehicles over happens only when roads are rebuilt.

**Planning in 2.4.0** (24/12/2026, in the cloud, `cargo run --release -p lwr-city --example planning`, busy twenty-year city, 60 places each): what the game thinks about at every move of the pointer, before and after roads began to make room. A road took 0.6 ms and now takes 1.5 ms; a two-lane roundabout 0.1 and 6.7 ms, because it used to be refused at once; a diamond interchange 51 and 56 ms. Of the 60 places, 38, 4 and 0 could be built on before, and 57, 46 and 29 now. The rest are water, steep ground or landmarks.
