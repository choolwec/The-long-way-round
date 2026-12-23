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
