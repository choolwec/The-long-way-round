# Decision log
One line per decision. "Delegated" means the owner asked for decisions to be made without waiting (21/12/2026).

1. Delegated: specifications are one file per layer (docs/specs), with a section per component, not 74 separate files. Same content, less repetition.
2. Delegated: components are modules inside eight crates (core, world, people, traffic, city, render, audio, app). Crate dependencies enforce the build order in design section 2.5.
3. Libraries, checked on crates.io 21/12/2026: wgpu 30, winit 0.30, egui 0.38, rodio 0.23, glam, serde, postcard, lz4_flex, rayon, rfd. wgpu is 30, not 31, because egui 0.38 needs 30.
4. Windows builds are cross-compiled from Linux (x86_64-pc-windows-gnu). Pictures are rendered in software with Mesa llvmpipe.
5. World axes: x east, y north, z up, metres. Renderer uses the same axes.
6. Two clocks. The calendar clock runs one day in 240 s of play (design 3.3). Vehicles move in real seconds ("drive time"). A drive is therefore reported in drive minutes, and lateness is drive time lost against the plan.
7. The two traffic levels share the same per-lane ordered vehicle lists. The simplified level uses a queue-and-flow speed rule and no lane changes, so handover needs no conversion.
8. A roundabout or interchange is a group of ordinary nodes and one-way segments created by a template, so "convert to free-form" needs no conversion.
9. The game is kept under 200 MB installed.
10. Local streets are made when a cell first becomes urban and are kept when its type changes later; only buildings are replaced. Regenerating streets under live traffic and player roads would break connections.
