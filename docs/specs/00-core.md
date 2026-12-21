# Layer 0-1: core (C0-C7)
**C0 interfaces.** Typed ids (`NodeId`, `SegId`, `BuildingId`, `StopId`, `VehId`...), `VehClass` + `ClassMask`, `Money` (i64 ngwee, shown as ZMW 1,250,000.00), `Tuning` (every tunable constant, loaded from JSON, defaults in code). Ids are slot-map keys with a generation, so a stale id never resolves to a new object.
**C1 geometry.** Cubic Bezier, arc-length polyline (`Path`: position, tangent, sub-path, offset, nearest point, intersection). Tests: length of a line and a quarter circle within 0.5 %; offset keeps distance; nearest is exact on samples.
**C3 random.** `Rng` (splitmix/xoshiro) and stateless `hash` streams. Same seed gives same numbers on every machine. No system time, no hash-map iteration order in simulation.
**C4 spatial index.** Uniform grid of boxes; insert, remove, query box.
**C5 save.** Magic `LWR1`, version, postcard, lz4, checksum. Wrong magic, version or checksum is a clear error, never a panic.
**C7 text.** English string helpers: dates DD/MM/YYYY, 24-hour times, money, distances, speeds.
