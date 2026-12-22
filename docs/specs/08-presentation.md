# Layers 8-10: rendering, interface, audio, shell (C51-C75)
**Rendering.** wgpu, reversed depth, HDR scene at internal resolution, temporal upscale, cached sun shadows, half-resolution ambient occlusion, sky and fog. Everything generated in code. Road surface, markings and arrows are generated from the lane graph. Buildings and vehicles are instanced with distance levels. Budgets checked by counts: under 1.5 M triangles and 1,500 draws a frame at default settings.
**Pictures.** The examples `shot` (render) and `play` (app) draw without a window; used for look review and testing.
**Interface.** egui. Tool bar (roads, junctions, lanes, signals, tolls, buses, bulldoze, blueprints), inspectors, notices, overlays, menus, tutorial, settings. Colour-blind-safe palettes.
**Audio.** Synthesised effects; music from the owner's folder on its own thread.
**Shell.** Fixed-step simulation on a worker thread, frame loop on the main thread, autosave, adaptive quality (resolution first).
